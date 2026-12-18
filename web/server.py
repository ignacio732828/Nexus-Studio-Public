import json
import os
import logging
import sqlite3

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
import hashlib
from datetime import datetime
from time import monotonic
from pathlib import Path
from core import agent_core, settings, budget, storage, identity, updates
from core.orchestrator import Orchestrator

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web" / "static"

HOST = "127.0.0.1"
PORT = int(os.environ.get("NEXUS_PORT", "8080"))

ALLOWED_HOSTS = {
    f"127.0.0.1:{PORT}",
    f"localhost:{PORT}",
}


ORCHESTRATOR = Orchestrator()
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/chat.js": ("chat.js", "text/javascript; charset=utf-8"),
    **{f"/{name}.js": (f"{name}.js", "text/javascript; charset=utf-8")
       for name in ("ui", "icons", "navigation", "sounds", "accounts", "consumption",
                    "preferences", "diagnostics", "agents")},
    "/spaces.css": ("spaces.css", "text/css; charset=utf-8"),
    "/chat.css": ("chat.css", "text/css; charset=utf-8"),
}

def bundle_id():
    digest = hashlib.sha256()
    digest.update(Path(__file__).read_bytes())
    digest.update((WEB / "index.html").read_bytes())
    for route, (name, content_type) in sorted(ASSETS.items()):
        digest.update(route.encode())
        digest.update(content_type.encode())
        digest.update(name.encode())
        digest.update((WEB / name).read_bytes())
    return digest.hexdigest()

STARTUP_BUNDLE = bundle_id()


def instance_id():
    return hashlib.sha256(os.fsencode(storage.DB.parent.resolve())).hexdigest()


def workspace_state():
    identities = identity.status()
    config = settings.load()
    active = identities["active"]
    snapshots = budget.history(profile_id=active["public_id"] if active else None, limit=10)
    return {
        "accounts": identities["profiles"],
        "theme": config["appearance"]["theme"],
        "sounds": config["appearance"]["sounds"],
        "efficiency": config["workspace"]["efficiency"],
        "presets": settings.PRESETS,
        "identity": identities,
        "budget": budget.dashboard(active, config=config, snapshots=snapshots),
        "budget_settings": config["budget"],
        "budget_history": snapshots,
        "budget_decisions": budget.decision_history(limit=10,
            profile_id=active["public_id"] if active else None),
    }


def diagnostic_report():
    from importlib import import_module
    modules = ("core.identity", "core.budget", "core.orchestrator",
               "providers.codex", "providers.synthetic")
    report = {"generated_at": datetime.now().astimezone().isoformat(), "checks": []}
    revision = updates.installed_revision()
    report["checks"].append({"name": "Versión instalada",
                             "status": "aprobado" if revision else "pendiente",
                             "detail": f"Git HEAD: {revision}" if revision else
                             "La revisión Git de esta instalación no está disponible."})
    report["checks"].append({"name": "Servidor local", "status": "aprobado",
                             "detail": "La aplicación respondió a localhost."})
    try:
        profiles = storage.list_profiles(read_only=True)
        report["checks"].append({"name": "Almacenamiento", "status": "aprobado",
                                 "detail": "SQLite puede leer los perfiles configurados."})
    except Exception:
        profiles = []
        report["checks"].append({"name": "Almacenamiento", "status": "fallido",
                                 "detail": "No se pudo leer la base de datos."})
    config = settings.load()
    safe = (settings.persistent_integrity() and config["security"]["local_only"]
            and config["workspace"]["max_parallel_tasks"] == 1
            and not any(config["budget"][key] for key in
                        ("extra_spending_allowed", "automatic_topup", "automatic_reset")))
    report["checks"].append({"name": "Configuración", "status": "aprobado" if safe else "fallido",
                             "detail": "Configuración íntegra y restricciones locales verificadas." if safe else
                             "Configuración inválida o controles de seguridad alterados."})
    for module in modules:
        try:
            import_module(module)
            status, detail = "aprobado", "Módulo disponible."
        except Exception:
            status, detail = "fallido", "Módulo no disponible."
        report["checks"].append({"name": "Módulo", "module": module, "status": status, "detail": detail})
    for profile in profiles:
        status = "pendiente" if profile["auth_state"] != "verified" else "observado"
        report["checks"].append({"name": "Proveedor", "provider": profile["provider"],
                                 "status": status, "detail":
                                 ("Verificación previa registrada; vigencia actual no comprobada."
                                  if status == "observado" else "Requiere verificación local.")})
    started = monotonic()
    try:
        ORCHESTRATOR.check_synthetic_admission()
        ok = True
    except Exception:
        ok = False
    duration = round((monotonic() - started) * 1000, 2)
    report["checks"].append({"name": "Orquestador sintético",
                             "status": "aprobado" if ok else "fallido",
                             "detail": "Admisión local comprobada sin ejecutar una operación." if ok else
                             "La comprobación de admisión sintética falló.", "latency_ms": duration})
    report["checks"].append({"name": "Ejecución real", "status": "pendiente",
                             "detail": "Inferencia deshabilitada en esta fase."})
    return report

def save_theme(theme):
    if theme not in ("dark", "light"):
        raise ValueError("Tema no valido")

    settings.update("appearance", "theme", theme)


class Handler(BaseHTTPRequestHandler):

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def respond(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; "
            "frame-ancestors 'none'; base-uri 'none'"
        )
        try:
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, data, status=200):
        self.respond(
            json.dumps(data, default=str).encode(),
            "application/json; charset=utf-8",
            status
        )

    def valid_host(self):
        return self.headers.get("Host") in ALLOWED_HOSTS

    def do_GET(self):
        if not self.valid_host():
            return self.send_json({"error": "Acceso denegado"}, 403)

        path = urlsplit(self.path).path

        if path == "/favicon.ico":
            return self.respond(b"", "image/x-icon", 204)

        if path == "/api/dev/version":
            if os.environ.get("NEXUS_DEV") != "1":
                return self.send_json({"enabled": False})
            digest = hashlib.sha256()
            for name, _ in ASSETS.values():
                digest.update((WEB / name).read_bytes())
            return self.send_json({"enabled": True, "version": digest.hexdigest()})

        if path == "/api/state":
            try:
                return self.send_json(workspace_state())
            except Exception:
                return self.send_json(
                    {"error": "Estado no disponible"}, 503
                )

        if path == "/api/health":
            return self.send_json({"app": "nexus-studio", "instance": instance_id(), "bundle": STARTUP_BUNDLE})

        if path == "/api/agents":
            try:
                return self.send_json({"agents": agent_core.list_agents(), "mode": "synthetic"})
            except (OSError, ValueError, sqlite3.Error):
                return self.send_json({"error": "No se pudo leer la configuración local de agentes."}, 503)

        if path.startswith("/api/missions/"):
            operation_id = path.removeprefix("/api/missions/")
            if operation_id and "/" not in operation_id:
                result = ORCHESTRATOR.status(operation_id)
                return self.send_json(result or {"error": "Misión no encontrada"}, 200 if result else 404)
            return self.send_json({"error": "Misión no encontrada"}, 404)

        if path == "/api/diagnostics":
            try:
                return self.send_json(diagnostic_report())
            except Exception:
                return self.send_json({"error": "No se pudo completar el diagnóstico local."}, 503)

        if path.startswith("/api/direct/"):
            result = ORCHESTRATOR.status(path.removeprefix("/api/direct/"))
            return self.send_json(result or {"error": "Operación no encontrada"}, 200 if result else 404)

        if path in ASSETS:
            filename, content_type = ASSETS[path]
            try:
                return self.respond((WEB / filename).read_bytes(), content_type)
            except FileNotFoundError:
                return self.respond(b"Recurso de Nexus no disponible.\n", "text/plain; charset=utf-8", 404)
            except OSError:
                return self.respond(b"No se pudo leer el recurso de Nexus.\n", "text/plain; charset=utf-8", 503)

        if path == "/api/identity":
            return self.send_json(identity.status())
        if path == "/api/budget/history":
            return self.send_json({"history": budget.history(limit=40),
                                   "decisions": budget.decision_history(limit=40)})
        if path == "/api/budget":
            active = identity.status()["active"]
            return self.send_json(budget.dashboard(active))
        if path == "/api/config/budget":
            return self.send_json({"budget": settings.load()["budget"]})

        self.send_json({"error": "Ruta no encontrada"}, 404)

    def do_POST(self):
        if not self.valid_host():
            return self.send_json({"error": "Acceso denegado"}, 403)

        expected_origin = "http://" + self.headers["Host"]

        if self.headers.get("Origin") != expected_origin:
            return self.send_json({"error": "Origen no autorizado"}, 403)

        if self.headers.get_content_type() != "application/json":
            return self.send_json({"error": "Formato no permitido"}, 415)

        path = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))

            max_length = 2048
            if path == "/api/direct":
                max_length = 14000
            elif path in ("/api/agents", "/api/missions") or path.startswith("/api/agents/"):
                max_length = 12000
            if not 0 < length <= max_length:
                raise ValueError("Longitud invalida")

            body = json.loads(self.rfile.read(length))

            if not isinstance(body, dict):
                raise ValueError("Se esperaba un objeto JSON.")
            if path == "/api/agents":
                return self.send_json({"agent": agent_core.create_agent(body),
                                       "agents": agent_core.list_agents()}, 201)
            if path.startswith("/api/agents/") and path.count("/") == 3:
                agent_id = path.removeprefix("/api/agents/")
                agent = agent_core.update_agent(agent_id, body)
                return self.send_json({"agent": agent, "agents": agent_core.list_agents()})
            if path == "/api/missions":
                return self.send_json(ORCHESTRATOR.start_agents(body), 202)
            if path.startswith("/api/missions/") and path.endswith("/cancel"):
                if body:
                    raise ValueError("La cancelación no admite parámetros.")
                operation_id = path.removeprefix("/api/missions/").removesuffix("/cancel")
                result = ORCHESTRATOR.status(operation_id, cancel=True)
                return self.send_json(result or {"error": "Misión no encontrada"}, 200 if result else 404)
            if path == "/api/diagnostics":
                if set(body) == {"provider"} and isinstance(body["provider"], str):
                    profile = identity.status()["active"]
                    if not profile or identity.adapter_for(body["provider"]) is not identity.adapter_for(profile["provider"]):
                        raise ValueError("Selecciona un perfil del proveedor antes de verificar.")
                    verified = identity.verify(profile["public_id"])
                    return self.send_json({"status": "aprobado", "auth_state": verified["auth_state"],
                                           "observed_at": verified["last_verified"]})
                if body:
                    raise ValueError("El diagnóstico no admite opciones.")
                return self.send_json(diagnostic_report())
            if path == "/api/direct":
                return self.send_json(ORCHESTRATOR.start(body), 202)
            if path.startswith("/api/direct/") and path.endswith("/cancel"):
                if body:
                    raise ValueError("La cancelación no admite parámetros.")
                operation_id = path.removeprefix("/api/direct/").removesuffix("/cancel")
                result = ORCHESTRATOR.status(operation_id, cancel=True)
                return self.send_json(result or {"error": "Operación no encontrada"}, 200 if result else 404)
            if path == "/api/preferences":
                if set(body) == {"sounds"}:
                    settings.update("appearance", "sounds", body["sounds"])
                elif set(body) == {"efficiency"}:
                    settings.update("workspace", "efficiency", body["efficiency"])
                else:
                    raise ValueError("Preferencia no válida")
                return self.send_json(workspace_state())
            if path == "/api/theme":
                save_theme(body["theme"])
                return self.send_json({"ok": True})

            if path == "/api/identity/profiles":
                profile_id = identity.create(body.get("provider"), body.get("name"))
                return self.send_json({"profile_id": profile_id, "state": "pending"}, 201)

            if path == "/api/budget/settings":
                return self.send_json({"budget": settings.update_budget(body)})

            parts = path.strip("/").split("/")
            if len(parts) == 4 and parts[:2] == ["api", "identity"] and parts[2] == "profiles":
                profile_id, action = parts[3].split(":", 1) if ":" in parts[3] else (parts[3], body.get("action"))
                if action == "connect":
                    return self.send_json(identity.connect(profile_id))
                if action == "verify":
                    return self.send_json(identity.verify(profile_id))
                if action == "select":
                    return self.send_json(identity.select(profile_id))
                if action == "disconnect":
                    identity.disconnect(profile_id)
                    return self.send_json({"ok": True})
                if action == "rename":
                    return self.send_json(identity.rename(profile_id, body.get("name")))
                if action == "archive":
                    identity.archive(profile_id)
                    return self.send_json({"ok": True})

            if path == "/api/budget/refresh":
                active = identity.status()["active"]
                if not active:
                    raise ValueError("Selecciona una cuenta antes de consultar cuotas")
                profile = identity.verify(active["public_id"])
                data = workspace_state()
                latest = data["budget_history"][0] if data["budget_history"] else None
                snapshot = latest if latest and latest["profile_id"] == profile["public_id"] else None
                return self.send_json({**data, "profile": profile, "snapshot": snapshot})

            if path == "/api/authorization/check":
                state = identity.status()
                active = state["active"]
                snapshots = budget.history(active["public_id"], 1) if active else []
                decision = budget.authorization(active, snapshots[0] if snapshots else None,
                                                 body.get("operation", "short"))
                return self.send_json(decision)

            return self.send_json({"error": "Ruta no encontrada"}, 404)

        except ValueError as error:
            return self.send_json({"error": str(error)}, 400)
        except RuntimeError as error:
            return self.send_json({"error": str(error)}, 429)
        except Exception:
            return self.send_json({
                "error": "No se pudo completar la operacion"
            }, 503)


def serve():
    logging.basicConfig(level=logging.INFO)
    os.umask(0o077)
    storage.initialize()
    settings.initialize()

    print("\n===== NEXUS STUDIO =====")
    print(f"Interfaz: http://{HOST}:{PORT}")
    print("Acceso: exclusivamente local")
    print("Pulsa Ctrl+C para detener el servidor\n")

    with ThreadingHTTPServer((HOST, PORT), Handler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n[NEXUS] Servidor detenido")


if __name__ == "__main__":
    serve()
