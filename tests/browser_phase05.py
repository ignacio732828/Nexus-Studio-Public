"""Pruebas Playwright locales para recursos, Agent Studio y regresión sintética."""
import json
import os
from pathlib import Path
from datetime import datetime, timezone, timedelta
from statistics import median
import tempfile
from threading import Thread
from time import perf_counter
from unittest.mock import patch
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

from core import identity, settings, storage
from dataclasses import replace
from providers.synthetic import SyntheticProvider
from web import server
from http.server import ThreadingHTTPServer


def main():
    with tempfile.TemporaryDirectory() as data, \
            patch.object(storage, "DB", Path(data) / "accounts.db"), \
            patch.object(settings, "FILE", Path(data) / "settings.json"), \
            ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as http:
        host = f"127.0.0.1:{http.server_port}"
        origin = f"http://{host}"
        storage.initialize()
        profile = storage.list_profiles()[0]
        storage.update_profile(profile["public_id"], name="Cuenta de prueba")
        settings.update_budget({"warning_threshold": 52, "max_age_seconds": 30})
        evidence = SyntheticProvider().inspect()
        now = int(datetime.now(timezone.utc).timestamp())
        evidence = replace(evidence, quotas={"ordinaryUsageAllowed": True, "rateLimits": {
            "primary":{"usedPercent": 23, "windowDurationMins":300, "resetsAt":now + 7200},
            "secondary":{"usedPercent": 38.5, "windowDurationMins":10080, "resetsAt":now + 86400},
            "credits":{"balance":"12.346"}, "spendControlReached":False,
            "rateLimitReachedType":None}},
            models=({"id":"example", "name":"Modelo de prueba",
                     "reasoning_efforts":["low", "medium"]},))
        storage.save_budget(profile["public_id"], profile["provider"],
                            {"rateLimits":{"primary":{"usedPercent":0, "windowDurationMins":60}}},
                            (datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
        worker = Thread(target=http.serve_forever, daemon=True)
        with patch.object(server, "ALLOWED_HOSTS", {host}), \
                patch.object(identity.adapter_for(profile["provider"]), "inspect",
                             return_value=evidence) as inspect, \
                patch.object(identity.adapter_for(profile["provider"]), "start_auth") as login:
            worker.start()
            try:
                timings = []
                for _ in range(20):
                    start = perf_counter()
                    with urlopen(origin + "/api/state") as result:
                        assert json.load(result)["budget"]["mode"] == "PAUSA PREVENTIVA"
                    timings.append((perf_counter() - start) * 1000)
                print(f"/api/state local, mediana de 20 lecturas: {median(timings):.2f} ms")
                check_browser(origin)
                assert inspect.call_count == 2, inspect.call_count
                login.assert_not_called()
            finally:
                http.shutdown()
                worker.join(timeout=2)


def check_browser(origin):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("NEXUS_CHROMIUM"))
        page = browser.new_page(viewport={"width": 1240, "height": 850})
        errors, console_errors, paths, asset_failures, http_failures = [], [], [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
        page.on("request", lambda request: paths.append(request.url.removeprefix(origin)))
        def record_response(response):
            if response.status < 400:
                return
            path = response.url.removeprefix(origin).split("?",1)[0]
            http_failures.append(path)
            if path.endswith((".js", ".css")):
                asset_failures.append(f"{response.status} {path}")
        page.on("response", record_response)
        page.set_default_timeout(3500)
        page.add_init_script("""
        window.tones = 0;
        const original = AudioContext.prototype.createOscillator;
        AudioContext.prototype.createOscillator = function() {
            window.tones++;
            return original.call(this);
        };
        """)
        capture = os.environ.get("NEXUS_CAPTURE_DIR")
        if capture:
            Path(capture).mkdir(parents=True, exist_ok=True)

        def shot(name):
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            assert page.evaluate("document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth")
            assert page.evaluate("document.querySelector('aside').scrollWidth <= document.querySelector('aside').clientWidth")
            if capture:
                page.screenshot(path=Path(capture) / f"recovery-{name}.png", animations="disabled")

        def navigate(view):
            page.locator(f'nav a[href="#{view}"]').click()
            expect(page.locator(f'nav a[href="#{view}"]')).to_have_attribute("aria-current", "page")
            expect(page.locator(".view:visible")).to_have_count(1)
            expect(page.locator("#" + view)).to_be_visible()

        page.goto(origin)
        expect(page.locator("#profile-info")).to_have_text("Sin cuenta activa")
        expect(page.locator("#overview")).to_be_visible()
        expect(page.locator("nav a[href='#overview']")).to_have_attribute("aria-current", "page")
        assert page.locator("#overview-agents svg").count() == 0
        shot("mission-control")
        navigate("agents")
        expect(page.locator("#agent-list .agent-card")).to_have_count(3)
        shot("agent-studio")
        page.locator('#agent-list [data-agent-id="atlas"] button').click()
        page.locator("#agent-name").fill("Atlas local")
        page.locator("#agent-instruction").fill("Propón pasos pequeños y comprobables.")
        page.locator("#agent-save").click()
        expect(page.locator('#agent-list [data-agent-id="atlas"]')).to_contain_text("Atlas local")
        page.locator("#agent-create").click()
        page.locator("#agent-name").fill("Planner de prueba")
        page.locator("#agent-role").select_option("proposal")
        page.locator("#agent-instruction").fill("Divide el objetivo en pasos y resultados.")
        page.locator("#agent-save").click()
        expect(page.locator("#agent-list .agent-card")).to_have_count(4)
        navigate("missions")
        page.locator("#mission-objective").fill("Planificar una revisión local")
        page.locator("#mission-proposal").select_option(label="Planner de prueba")
        page.locator("#mission-run").click()
        expect(page.locator("#mission-result")).to_be_visible()
        expect(page.locator("#mission-steps .mission-step")).to_have_count(3)
        expect(page.locator("#mission-steps .mission-step").nth(0)).to_contain_text("Propuesta sintética")
        expect(page.locator("#mission-steps .mission-step").nth(1)).to_contain_text("Propuesta revisada")
        expect(page.locator("#mission-answer")).to_contain_text("Incertidumbre pendiente")
        expect(page.locator("#mission-status")).to_contain_text("completada en modo sintético")
        page.locator("#mission-result").scroll_into_view_if_needed()
        shot("mission-result")
        cancellation = {"state": "running"}

        def mission_cancellation(route):
            url = route.request.url.removeprefix(origin)
            if url.endswith("/cancel"):
                cancellation["state"] = "cancelled"
            if route.request.method == "POST" and not url.endswith("/cancel"):
                route.fulfill(status=202, json={"id":"browser-cancel", "provider":"synthetic",
                    "model":"echo", "simulated":True, "state":"running", "response":None,
                    "error":None, "contributions":[], "current_step":1, "step_limit":3})
            else:
                route.fulfill(json={"id":"browser-cancel", "provider":"synthetic", "model":"echo",
                    "simulated":True, "state":cancellation["state"], "response":None,
                    "error":None, "contributions":[], "current_step":1, "step_limit":3})

        page.route("**/api/missions**", mission_cancellation)
        page.locator("#mission-objective").fill("Cancelar una misión local")
        page.locator("#mission-run").click()
        expect(page.locator("#mission-cancel")).to_be_enabled()
        page.locator("#mission-cancel").click()
        expect(page.locator("#mission-status")).to_have_text("Misión cancelada.")
        page.unroute("**/api/missions**")
        page.locator("#new-mission").click()
        expect(page.locator("#mission-objective")).to_be_focused()
        expect(page.locator("#mission-result")).to_be_hidden()
        navigate("chat")
        shot("chat")
        page.locator("#collapse").click()
        expect(page.locator("aside")).to_be_hidden()
        page.locator("#expand").click()
        expect(page.locator("aside")).to_be_visible()
        page.get_by_role("button", name="Estudiar", exact=True).click()
        expect(page.locator("#chat-prompt")).to_have_value("Ayúdame a estudiar ")
        page.locator("#chat-prompt").fill("<b>Objetivo sintético</b>")
        page.locator("#chat-prompt").press("Enter")
        expect(page.locator(".answer")).to_contain_text("<b>Objetivo sintético</b>")
        assert page.locator(".answer b").count() == 0
        assert page.evaluate("tones") == 0
        page.locator("#new-chat").click()
        expect(page.locator("#conversation")).to_be_hidden()
        for view in ("overview", "agents", "missions", "accounts"):
            navigate(view)
        expect(page.locator("#account-list article")).to_have_count(3)
        first = page.locator("#account-list article").first
        first.get_by_text("Seleccionar cuenta").click()
        expect(first).to_contain_text("Seleccionada")
        navigate("budget")
        expect(page.locator("#primary-window")).to_contain_text("60 min")
        expect(page.locator("#primary")).to_have_attribute("value", "100")
        expect(page.locator("#secondary-window")).to_contain_text("No disponible")
        expect(page.locator("#balance")).to_have_text("No disponible")
        expect(page.locator("#last-updated")).to_contain_text("Histórica")
        navigate("accounts")
        first.get_by_text("Conectar", exact=True).click()
        expect(first).to_contain_text("Conectada")
        expect(page.locator("#account-list article")).to_have_count(3)
        page.locator("main").evaluate("element => element.scrollTop = 0")
        shot("accounts")
        navigate("chat")
        page.locator("#picker").click()
        page.locator("#chat-provider").select_option("openai_codex")
        expect(page.locator("#availability")).to_contain_text("bloqueada")
        expect(page.locator("#chat-model")).to_have_value("")
        page.locator("#chat-model").select_option("example")
        expect(page.locator("#reasoning option")).to_have_count(3)
        page.locator("#reasoning").select_option("medium")
        if capture:
            shot("selector")
        page.locator("#done-models").click()
        expect(page.locator("#chat-send")).to_be_disabled()
        page.locator("#new-chat").click()
        navigate("budget")
        opens = paths.count("/api/state")
        page.locator("#refresh").click()
        expect(page.locator("#status")).to_have_text("Consumo actualizado.")
        assert paths.count("/api/state") == opens
        expect(page.locator("#primary-window")).to_contain_text("5 horas")
        expect(page.locator("#secondary-window")).to_contain_text("semanal")
        expect(page.locator("#primary")).to_have_attribute("value", "77")
        expect(page.locator("#secondary")).to_have_attribute("value", "61.5")
        expect(page.locator("#balance")).to_have_text("12,35")
        expect(page.locator("#last-updated")).to_contain_text("Vigente")
        shot("consumption")
        page.evaluate("window.clock = Date.now; Date.now = () => window.clock() + 40000")
        expect(page.locator("#last-updated")).to_contain_text("Desactualizada")
        expect(page.locator("#protection")).to_have_text("Pausa preventiva")
        page.evaluate("Date.now = window.clock")
        navigate("settings")
        expect(page.locator("#sounds")).not_to_be_checked()
        page.locator("#sounds").click()
        expect(page.locator("#settings-status")).to_have_text("Preferencias guardadas.")
        if capture:
            shot("settings-dark")
        page.reload()
        page.goto(origin + "#settings")
        expect(page.locator("#settings")).to_be_visible()
        expect(page.locator("nav a[href='#settings']")).to_have_attribute("aria-current", "page")
        expect(page.locator("#sounds")).to_be_checked()
        for name in ("Ahorro máximo", "Equilibrado", "Alto rendimiento", "Personalizado"):
            button = page.get_by_role("button", name=name)
            button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
        page.get_by_text("Controles avanzados").click()
        expect(page.locator("#warning_threshold")).to_have_value("52")
        page.locator("#warning_threshold").fill("54")
        page.locator("#budget-settings button").click()
        page.wait_for_function("() => tones >= 5")
        page.reload()
        expect(page.locator("#warning_threshold")).to_have_value("54")
        page.locator("#theme").click()
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        shot("settings-light")
        if capture:
            page.locator("nav a[href='#settings']").click()
            page.screenshot(path=Path(capture) / "recovery-settings-light-full.png", full_page=True,
                            animations="disabled")
        page.locator("#diagnose").click()
        expect(page.locator("#diagnostic-result")).to_contain_text("Orquestador sintético")
        expect(page.locator("#diagnostic-result")).to_contain_text("PENDIENTE · Ejecución real")
        if capture:
            page.locator("#diagnostic-result").scroll_into_view_if_needed()
            page.screenshot(path=Path(capture) / "recovery-diagnostics.png", animations="disabled")
        page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)
        page.locator("#copy-diagnostic").click()
        expect(page.locator("#settings-status")).to_contain_text("Informe sanitizado")
        page.route("**/api/diagnostics", lambda route: route.fulfill(
            status=503, json={"error":"Diagnóstico de prueba no disponible"}))
        page.locator("#diagnose").click()
        expect(page.locator("#diagnostic-result")).to_contain_text("no disponible")
        page.unroute("**/api/diagnostics")
        navigate("chat")
        page.locator("#picker").click()
        page.locator("#chat-provider").select_option("openai_codex")
        expect(page.locator("#chat-model")).to_have_value("example")
        expect(page.locator("#chat-send")).to_be_disabled()
        page.locator("#chat-provider").select_option("synthetic")
        page.locator("#done-models").click()
        page.locator("#chat-prompt").fill("Organiza mi semana de estudio")
        page.locator("#chat-send").click()
        expect(page.locator(".answer")).to_contain_text("Organiza mi semana")
        assert page.evaluate("tones") == 2
        page.locator("#new-chat").click()
        # Simulate a slower operation in the UI. The unit tests cover the worker.
        page.route("**/api/direct/*", lambda route: route.fulfill(json={"state": "cancelled"})
                   if any(path.endswith("/cancel") for path in paths)
                   else route.fulfill(json={"state": "running"}))
        page.locator("#chat-prompt").fill("Cancelar")
        page.locator("#chat-send").click()
        expect(page.locator("#chat-cancel")).to_be_enabled()
        page.locator("#chat-cancel").click()
        expect(page.locator("#chat-send")).to_be_enabled()
        expect(page.locator("#chat-status")).to_have_text("Solicitud cancelada.")
        page.unroute("**/api/direct/*")
        assert any(path.endswith("/cancel") for path in paths)
        page.set_viewport_size({"width":390, "height":844})
        page.locator("#expand").click()
        navigate("overview")
        page.locator("#expand").click()
        navigate("chat")
        page.locator("#expand").click()
        navigate("agents")
        shot("mobile")
        page.evaluate("location.hash = '#chat'")
        expect(page.locator("#chat")).to_be_visible()
        prior = page.evaluate("tones")
        page.route("**/api/direct", lambda route: route.fulfill(status=503,
                   json={"error": "Error sintético de proveedor"}))
        page.locator("#chat-prompt").fill("Prueba de error")
        page.locator("#chat-send").click()
        expect(page.locator("#chat-status")).to_have_text("Error sintético de proveedor")
        assert page.evaluate("tones") == prior + 2
        page.unroute("**/api/direct")
        page.add_init_script("window.AudioContext = undefined")
        page.reload()
        expect(page.locator("#profile-info")).to_contain_text("Conectada")
        page.locator("#chat-prompt").fill("Audio no disponible")
        page.locator("#chat-send").click()
        expect(page.locator(".answer")).to_contain_text("Audio no disponible")
        assert "/api/diagnostics" in paths
        assert "/diagnostics.js" in paths
        assert "/agents.js" in paths
        assert paths.count("/api/budget/refresh") == 1
        assert paths.count("/api/direct") == 5
        assert paths.count("/api/missions") == 2
        assert not asset_failures, asset_failures
        assert sorted(http_failures) == ["/api/diagnostics", "/api/direct"], http_failures
        assert not errors, errors
        unexpected_console_errors = [message for message in console_errors
                                     if not message.startswith("Failed to load resource:")]
        assert not unexpected_console_errors, unexpected_console_errors
        assert len(console_errors) == len(http_failures), (console_errors, http_failures)
        browser.close()


if __name__ == "__main__":
    main()
