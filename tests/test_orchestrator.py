from dataclasses import replace
from datetime import datetime, timedelta, timezone
from threading import Event
from time import monotonic, sleep
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core import agent_core, budget, storage
from core.orchestrator import DirectRequest, Orchestrator, TERMINAL
from providers.synthetic import SyntheticProvider


DEMO = {"provider": "synthetic", "model": "echo", "prompt": "Prueba local"}


class DirectTests(unittest.TestCase):
    def wait_for(self, callback):
        until = monotonic() + 2
        while monotonic() < until:
            result = callback()
            if result:
                return result
            sleep(0.005)
        self.fail("La operación no alcanzó el estado esperado")

    def terminal(self, service, operation_id):
        def check():
            current = service.status(operation_id)
            return current if current["state"] in TERMINAL else None
        return self.wait_for(check)

    def test_contract_and_simulated_response(self):
        invalid = [{}, [], {**DEMO, "prompt": " "}, {**DEMO, "prompt": "a" * 1001},
                   {**DEMO, "model": "unknown"}, {**DEMO, "provider": []},
                   {**DEMO, "execution_authorized": True}, {**DEMO, "profile_id": "other"}]
        for body in invalid:
            with self.subTest(body=body), self.assertRaises(ValueError):
                DirectRequest.parse(body)
        service = Orchestrator()
        operation = service.start(DEMO)
        result = self.terminal(service, operation["id"])
        self.assertEqual(result["state"], "completed")
        self.assertTrue(result["simulated"])
        self.assertIn("Prueba local", result["response"])

    def test_synthetic_agent_flow_reuses_the_direct_operation_and_admission(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(storage, "DB", Path(directory) / "agents.db"):
            team = agent_core.list_agents()
            service = Orchestrator(timeout=2)
            operation = service.start_agents({
                "objective":"Planificar una revisión",
                "agents":[team[2]["id"], team[0]["id"], team[1]["id"]],
            })
            result = self.terminal(service, operation["id"])
        self.assertEqual(result["state"], "completed")
        self.assertTrue(result["simulated"])
        self.assertEqual(result["step_limit"], 3)
        self.assertEqual([item["role"] for item in result["contributions"]], list(agent_core.ROLES))
        self.assertTrue(all(item["provider"] == "synthetic" for item in result["contributions"]))
        self.assertIn("Incertidumbre pendiente", result["response"])

    def test_agent_flow_denies_missing_admission_and_holds_the_shared_slot_on_cancel(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(storage, "DB", Path(directory) / "agents.db"):
            team = agent_core.list_agents()
            request = {"objective":"Objetivo sintético", "agents":[agent["id"] for agent in team]}
            denied_service = Orchestrator()
            with patch.object(denied_service, "_admit_synthetic", side_effect=PermissionError("presupuesto")):
                denied = denied_service.start_agents(request)
                result = self.terminal(denied_service, denied["id"])
            self.assertEqual(result["state"], "denied")
            self.assertEqual(result["contributions"], [])

            started, release = Event(), Event()

            def slow_contribution(agent, objective, prior):
                started.set()
                release.wait(2)
                return "aporte sintético"

            service = Orchestrator(timeout=3)
            with patch("core.orchestrator.agent_core.contribution", side_effect=slow_contribution):
                first = service.start_agents(request)
                try:
                    self.assertTrue(started.wait(1))
                    with self.assertRaises(RuntimeError):
                        service.start(DEMO)
                    service.status(first["id"], cancel=True)
                finally:
                    release.set()
                result = self.terminal(service, first["id"])
            self.assertEqual(result["state"], "cancelled")
            self.assertEqual(result["contributions"], [])

    def test_real_requests_and_forged_or_replayed_decisions_are_denied(self):
        service = Orchestrator()
        operation = service.start({**DEMO, "provider": "openai_codex"})
        self.assertEqual(self.terminal(service, operation["id"])["state"], "denied")
        with self.assertRaises(ValueError):
            service.start({**DEMO, "id": operation["id"]})
        with patch.object(budget, "EXECUTION_ENABLED", True), self.assertRaises(PermissionError):
            with budget.admitted({"preconditions_met": True, "execution_authorized": True}):
                self.fail("La evaluación no debe ser ejecutable")

    def test_admission_rechecks_identity_availability_budget_and_capabilities(self):
        provider = SyntheticProvider()
        current = provider.inspect()
        future = datetime.now(timezone.utc) + timedelta(minutes=10)
        stale = datetime.now(timezone.utc) - timedelta(hours=1)
        for evidence in [
            replace(current, identity=None),
            replace(current, identity=replace(current.identity, external_id="other")),
            replace(current, authenticated=False), replace(current, available=False),
            replace(current, capabilities=()), replace(current, models=()),
            replace(current, quotas=None),
            replace(current, observed_at=stale.isoformat()),
            replace(current, observed_at=future.isoformat()),
            replace(current, quotas={**current.quotas, "ordinaryUsageAllowed": False}),
        ]:
            with self.subTest(evidence=evidence), patch.object(provider, "inspect", return_value=evidence), \
                    patch.object(provider, "execute") as execute:
                service = Orchestrator(provider)
                operation = service.start(DEMO)
                self.assertEqual(self.terminal(service, operation["id"])["state"], "denied")
                execute.assert_not_called()

    def test_cancel_and_timeout_hold_slot_until_provider_returns(self):
        for expected in ("cancelled", "timed_out"):
            with self.subTest(expected=expected):
                started, release, cancelled = Event(), Event(), Event()
                provider = SyntheticProvider()

                def execute(model, prompt, cancel, deadline):
                    started.set()
                    if cancel.wait(2):
                        cancelled.set()
                    release.wait(2)
                    return "respuesta tardía"

                with patch.object(provider, "execute", side_effect=execute):
                    service = Orchestrator(provider, timeout=0.2 if expected == "timed_out" else 5)
                    first = service.start(DEMO)
                    try:
                        self.assertTrue(started.wait(1))
                        self.assertEqual(service.status(first["id"])["state"], "running")
                        if expected == "cancelled":
                            service.status(first["id"], cancel=True)
                        result = self.terminal(service, first["id"])
                        self.assertEqual(result["state"], expected)
                        self.assertTrue(cancelled.wait(1))
                        with self.assertRaises(RuntimeError):
                            service.start(DEMO)
                        self.assertIsNone(result["response"])
                    finally:
                        release.set()
                    self.wait_for(lambda: service._running is None)
                second = service.start(DEMO)
                self.assertEqual(self.terminal(service, second["id"])["state"], "completed")
                self.assertIsNone(service.status(first["id"])["response"])

    def test_provider_error_does_not_expose_details(self):
        adapter = SyntheticProvider()
        with patch.object(adapter, "execute", side_effect=OSError("detalle privado")):
            service = Orchestrator(adapter)
            operation = service.start(DEMO)
            result = self.terminal(service, operation["id"])
        self.assertEqual(result["state"], "failed")
        self.assertNotIn("detalle privado", result["error"])

    def test_diagnostic_checks_admission_without_creating_an_operation(self):
        started, release = Event(), Event()
        provider = SyntheticProvider()

        def execute(model, prompt, cancel, deadline):
            started.set()
            release.wait(2)
            return "respuesta de prueba"

        with patch.object(provider, "execute", side_effect=execute) as run:
            service = Orchestrator(provider)
            operation = service.start(DEMO)
            try:
                self.assertTrue(started.wait(1))
                service.check_synthetic_admission()
                with patch.object(provider, "inspect", return_value=replace(provider.inspect(), quotas=None)):
                    with self.assertRaises(PermissionError):
                        service.check_synthetic_admission()
                self.assertEqual(set(service._operations), {operation["id"]})
                self.assertEqual(service.status(operation["id"])["state"], "running")
                with self.assertRaises(RuntimeError):
                    service.start(DEMO)
                run.assert_called_once()
            finally:
                release.set()
                self.wait_for(lambda: service._running is None)
