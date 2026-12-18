import json
import io
import sys
import tempfile
from pathlib import Path
import threading
import unittest
import os
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch
from contextlib import redirect_stdout

from web import server
from core import settings, storage, updates
from core.orchestrator import Orchestrator


class ApiSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(storage, "DB", Path(self.temp.name) / "api.db")
        self.config_patch = patch.object(settings, "FILE", Path(self.temp.name) / "settings.json")
        self.db_patch.start(); self.config_patch.start()
        self.orchestrator_patch = patch.object(server, "ORCHESTRATOR", Orchestrator())
        self.orchestrator_patch.start()
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.port = self.http.server_address[1]
        self.host = f"127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()
        self.patch = patch.object(server, "ALLOWED_HOSTS", {self.host})
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.orchestrator_patch.stop()
        self.http.shutdown()
        self.http.server_close()
        self.thread.join(timeout=2)
        self.db_patch.stop(); self.config_patch.stop(); self.temp.cleanup()

    def request(self, path, *, method="GET", body=None, host=None, origin=None):
        headers = {"Host": host or self.host}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
            headers["Origin"] = origin if origin is not None else f"http://{self.host}"
        req = Request(f"http://127.0.0.1:{self.port}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=3) as response: return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    def test_host_and_origin_checks_reject_untrusted_requests(self):
        self.assertEqual(self.request("/api/identity", host="evil.test")[0], 403)
        self.assertEqual(self.request("/api/theme", method="POST", body={"theme":"light"}, origin="http://evil.test")[0], 403)

    def test_identity_and_budget_routes_are_available(self):
        code, body = self.request("/api/identity")
        self.assertEqual(code, 200)
        result = json.loads(body)
        self.assertTrue(any(item["id"] == "openai_codex" for item in result["providers"]))
        code, body = self.request("/api/budget")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["mode"], "PAUSA PREVENTIVA")

    def test_authorization_endpoint_fails_closed_without_verified_identity(self):
        status, body = self.request("/api/authorization/check", method="POST", body={"operation": "short"})
        self.assertEqual(status, 200)
        decision = json.loads(body)
        self.assertFalse(decision["allowed"])
        self.assertFalse(decision["provider_execution_enabled"])
        self.assertEqual(decision["mode"], "PAUSA PREVENTIVA")

    def test_direct_http_only_accepts_same_origin_and_server_controlled_fields(self):
        body = {"provider": "synthetic", "model": "echo", "prompt": "<b>simulación</b>"}
        self.assertEqual(self.request("/api/direct", method="POST", body=body,
                                      origin="http://evil.test")[0], 403)
        self.assertEqual(self.request("/api/direct", method="POST",
                                      body={**body, "execution_authorized": True})[0], 400)
        status, result = self.request("/api/direct", method="POST", body=body)
        self.assertEqual(status, 202)
        operation = json.loads(result)
        path = f"/api/direct/{operation['id']}"
        status, response = self.request(path)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(response)["simulated"])
        self.assertEqual(self.request(path + "/cancel", method="POST", body={"id": "other"})[0], 400)
        self.assertEqual(self.request(path + "/cancel", method="POST", body={})[0], 200)
        self.assertEqual(self.request("/api/direct/unknown")[0], 404)

    def test_preferences_are_restricted_and_persistent(self):
        for body in ({"efficiency":"unlimited"}, {"sounds":1}, {"sounds":"true"},
                     {"efficiency":"saving", "automatic_topup":True}, {"extra_spending_allowed":True}):
            self.assertEqual(self.request("/api/preferences", method="POST", body=body)[0], 400)
        for body in ({"sounds": True}, {"efficiency": "saving"}):
            self.assertEqual(self.request("/api/preferences", method="POST", body=body)[0], 200)
        state = json.loads(self.request("/api/state")[1])
        self.assertTrue(state["sounds"])
        self.assertEqual(state["efficiency"], "saving")
        self.assertEqual(state["budget_settings"]["reserve_percent"], 25)
        self.assertFalse(state["budget_settings"]["extra_spending_allowed"])

    def test_diagnostic_report_is_sanitized_and_provider_check_requires_explicit_action(self):
        revision = "a" * 40
        with patch.object(updates, "installed_revision", return_value=revision), \
                patch.object(server.identity, "verify") as verify:
            status, body = self.request("/api/diagnostics", method="POST", body={})
            verify.assert_not_called()
        self.assertEqual(status, 200)
        report = json.loads(body)
        names = [item["name"] for item in report["checks"]]
        self.assertIn("Versión instalada", names)
        self.assertIn("Servidor local", names)
        self.assertIn("Orquestador sintético", names)
        self.assertEqual(report["checks"][0]["detail"], f"Git HEAD: {revision}")
        self.assertEqual(report["checks"][-1]["status"], "pendiente")
        serialized = json.dumps(report).lower()
        for forbidden in ("email", "token", "prompt", "password", "credential", "/home/"):
            self.assertNotIn(forbidden, serialized)
        self.assertEqual(self.request("/api/diagnostics", method="POST",
                                      body={"provider":"openai_codex"})[0], 400)

    def test_diagnostics_does_not_initialize_storage_or_expose_git_errors(self):
        with patch.object(updates, "installed_revision", return_value=None), \
                patch.object(storage, "initialize") as initialize:
            status, body = self.request("/api/diagnostics")
            initialize.assert_not_called()
        self.assertEqual(status, 200)
        checks = {check["name"]: check for check in json.loads(body)["checks"]}
        self.assertEqual(checks["Versión instalada"]["status"], "pendiente")
        self.assertEqual(checks["Almacenamiento"]["status"], "fallido")
        self.assertFalse(storage.DB.exists())

    def test_diagnostics_report_corrupted_persistent_guardrails(self):
        settings.FILE.write_text(json.dumps({"workspace":{"max_parallel_tasks":4}}),
                                 encoding="utf-8")
        status, body = self.request("/api/diagnostics", method="POST", body={})
        self.assertEqual(status, 200)
        config_check = next(check for check in json.loads(body)["checks"]
                            if check["name"] == "Configuración")
        self.assertEqual(config_check["status"], "fallido")

    def test_budget_config_endpoint_rejects_unsafe_fields(self):
        status, _ = self.request("/api/budget/settings", method="POST", body={"automatic_topup": True})
        self.assertEqual(status, 400)

    def test_budget_configuration_is_shared_between_cli_and_api(self):
        with patch.object(sys, "argv", ["nexus-settings", "budget", "--warning-threshold", "55"]), \
             redirect_stdout(io.StringIO()):
            settings.main()
        config = json.loads(self.request("/api/config/budget")[1])["budget"]
        self.assertEqual(config["warning_threshold"], 55)
        status, _ = self.request("/api/budget/settings", method="POST", body={"warning_threshold": 58})
        self.assertEqual(status, 200)
        output = io.StringIO()
        with patch.object(sys, "argv", ["nexus-settings", "show"]), redirect_stdout(output):
            settings.main()
        self.assertIn('"warning_threshold": 58', output.getvalue())

    def test_create_profile_is_pending_and_has_no_credential_fields(self):
        status, body = self.request("/api/identity/profiles", method="POST",
                                    body={"provider": "openai_codex", "name": "synthetic"})
        self.assertEqual(status, 201)
        profile_id = json.loads(body)["profile_id"]
        state = json.loads(self.request("/api/identity")[1])
        profile = next(item for item in state["profiles"] if item["public_id"] == profile_id)
        self.assertEqual(profile["auth_state"], "pending")
        self.assertFalse({"token", "api_key", "secret"} & set(profile))

    def test_live_reload_disabled_except_development_mode(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("NEXUS_DEV", None)
            status, body = self.request("/api/dev/version")
            self.assertEqual(status, 200)
            self.assertFalse(json.loads(body)["enabled"])
        with patch.dict(os.environ, {"NEXUS_DEV": "1"}):
            status, body = self.request("/api/dev/version")
            self.assertEqual(status, 200)
            self.assertTrue(json.loads(body)["enabled"])

    def test_every_registered_static_asset_exists_and_has_its_declared_mime(self):
        for route, (filename, content_type) in server.ASSETS.items():
            with self.subTest(route=route):
                self.assertTrue((server.WEB / filename).is_file(), filename)
                status, body = self.request(route)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                response = Request(f"http://127.0.0.1:{self.port}{route}",
                                   headers={"Host":self.host})
                with urlopen(response, timeout=3) as result:
                    self.assertEqual(result.headers.get_content_type(), content_type.split(";",1)[0])
                    self.assertEqual(result.headers.get("Cache-Control"), "no-store")
        self.assertEqual(self.request("/missing.js")[0], 404)

    def test_missing_registered_javascript_returns_a_clear_404(self):
        read_bytes = Path.read_bytes

        def fail_diagnostics(path):
            if path == server.WEB / "diagnostics.js":
                raise FileNotFoundError(path)
            return read_bytes(path)

        with patch.object(Path, "read_bytes", fail_diagnostics):
            status, payload = self.request("/diagnostics.js")
        self.assertEqual(status, 404)
        self.assertIn(b"Recurso de Nexus no disponible", payload)

    def test_server_bundle_fingerprint_includes_html_entry_and_registered_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            web = Path(directory)
            (web / "index.html").write_text("<script src='old.js'></script>", encoding="utf-8")
            (web / "app.js").write_text("old", encoding="utf-8")
            with patch.object(server, "WEB", web), patch.object(server, "ASSETS", {
                    "/app.js": ("app.js", "text/javascript; charset=utf-8")}):
                initial = server.bundle_id()
                (web / "index.html").write_text("<script src='new.js'></script>", encoding="utf-8")
                self.assertNotEqual(initial, server.bundle_id())
                (web / "index.html").write_text("<script src='old.js'></script>", encoding="utf-8")
                (web / "app.js").write_text("new", encoding="utf-8")
                self.assertNotEqual(initial, server.bundle_id())

    def test_agent_configuration_and_mission_routes_are_local_and_synthetic(self):
        status, payload = self.request("/api/agents")
        self.assertEqual(status, 200)
        catalog = json.loads(payload)
        self.assertEqual(catalog["mode"], "synthetic")
        self.assertEqual({agent["role"] for agent in catalog["agents"]}, {"proposal", "critic", "synthesis"})

        self.assertEqual(self.request("/api/agents", method="POST",
                                      body={"name":"Planner", "role":"proposal",
                                            "instruction":"Divide el objetivo.", "provider":"openai"})[0], 400)
        status, payload = self.request("/api/agents", method="POST",
                                       body={"name":"Planner", "role":"proposal",
                                             "instruction":"Divide el objetivo."})
        self.assertEqual(status, 201)
        created = json.loads(payload)["agent"]
        self.assertEqual(created["role"], "proposal")
        status, payload = self.request("/api/agents/" + created["id"], method="POST",
                                       body={"name":"Planner local", "instruction":"Comprueba los pasos."})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload)["agent"]["name"], "Planner local")
        self.assertEqual(self.request("/api/agents/" + created["id"], method="POST",
                                      body={"name":"Planner", "role":"critic",
                                            "instruction":"x"})[0], 400)

        ids = {agent["role"]:agent["id"] for agent in json.loads(self.request("/api/agents")[1])["agents"]}
        status, payload = self.request("/api/missions", method="POST",
                                       body={"objective":"Diseñar una validación",
                                             "agents":[ids["synthesis"],ids["proposal"],ids["critic"]]})
        self.assertEqual(status, 202)
        operation = json.loads(payload)
        self.assertTrue(operation["simulated"])
        operation_id = operation["id"]
        import time
        deadline = time.monotonic() + 2
        while operation["state"] in ("checking", "running") and time.monotonic() < deadline:
            time.sleep(0.005)
            operation = json.loads(self.request("/api/missions/" + operation_id)[1])
        self.assertEqual(operation["state"], "completed")
        self.assertEqual([step["role"] for step in operation["contributions"]],
                         ["proposal", "critic", "synthesis"])
        self.assertIn("Incertidumbre pendiente", operation["response"])
        self.assertEqual(self.request("/api/missions", method="POST",
                                      body={"objective":"x", "agents":[],
                                            "execution_authorized":True})[0], 400)

    def test_agent_mission_cancel_route_cancels_the_shared_operation(self):
        from core import agent_core

        started, release = threading.Event(), threading.Event()

        def slow_contribution(*_):
            started.set()
            release.wait(2)
            return "aporte sintético"

        agents = {agent["role"]: agent["id"] for agent in agent_core.list_agents()}
        with patch("core.agent_core.contribution", side_effect=slow_contribution):
            status, body = self.request("/api/missions", method="POST", body={
                "objective":"Objetivo de cancelación",
                "agents":[agents["proposal"], agents["critic"], agents["synthesis"]],
            })
            self.assertEqual(status, 202)
            operation_id = json.loads(body)["id"]
            try:
                self.assertTrue(started.wait(1))
                status, body = self.request(f"/api/missions/{operation_id}/cancel",
                                            method="POST", body={})
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)["state"], "cancelled")
                self.assertEqual(self.request(f"/api/missions/{operation_id}/cancel",
                                              method="POST", body={"authorization":True})[0], 400)
            finally:
                release.set()

    def test_agent_edit_and_mission_accept_unicode_within_domain_limits(self):
        instruction = "🧭" * 500
        status, response = self.request("/api/agents/atlas", method="POST", body={
            "name": "Atlas", "instruction": instruction,
        })
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(response)["agent"]["instruction"], instruction)

        request = {"objective": "🧭" * 500, "agents": ["atlas", "sentinel", "oracle"]}
        self.assertEqual(self.request("/api/missions", method="POST", body=request)[0], 202)
        request["objective"] += "🧭"
        status, response = self.request("/api/missions", method="POST", body=request)
        self.assertEqual(status, 400)
        self.assertIn("entre 1 y 500", json.loads(response)["error"])


if __name__ == "__main__": unittest.main()
