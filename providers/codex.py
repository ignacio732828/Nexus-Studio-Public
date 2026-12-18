"""Adaptador oficial de Codex App Server para consultas sin ejecutar modelos."""
import atexit
import asyncio
import shutil
import subprocess
import threading
import time
from datetime import datetime, timezone
from providers.base import ProviderIdentity, ProviderSnapshot
from providers.errors import LoginRequired, ProviderUnavailable
from providers.app_server import rpc, rpc_many

_login_lock = threading.Lock()
_login_process = None

def _cleanup_login_process():
    global _login_process
    with _login_lock:
        process, _login_process = _login_process, None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)

atexit.register(_cleanup_login_process)

class CodexAdapter:
    provider_id = "openai_codex"
    title = "OpenAI Codex"

    def start_auth(self):
        global _login_process
        executable = shutil.which("codex")
        if not executable:
            raise ProviderUnavailable("Codex CLI no está instalado")
        with _login_lock:
            if _login_process is not None and _login_process.poll() is None:
                return {"started": True, "message": "El inicio oficial de sesión ya está abierto"}
            _login_process = subprocess.Popen([executable, "login"], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            time.sleep(0.15)
            if _login_process.poll() not in (None, 0):
                _login_process = None
                raise ProviderUnavailable("Codex CLI no pudo iniciar el flujo oficial de autenticación")
            return {"started": True, "message": "Se abrió el inicio de sesión oficial de Codex. Al terminar, verifica la identidad."}

    def inspect(self):
        identity, catalog, limits = asyncio.run(rpc_many([
            ("account/read", {"refreshToken": False}),
            ("model/list", {}),
            ("account/rateLimits/read", {})]))
        account = identity.get("account")
        if "account" in identity and account is None:
            raise LoginRequired("Inicia sesión en Codex")
        if not identity.get("userId") or not account:
            raise ProviderUnavailable("Codex no tiene una identidad autenticada")
        models = catalog.get("data", [])
        label = account.get("email") or account.get("type", "Codex")
        plan = account.get("planType")
        return ProviderSnapshot(
            identity=ProviderIdentity(external_id=str(identity["userId"]), label=label, plan=plan),
            available=True, authenticated=True, sessions_isolated=False,
            capabilities=("identity.read", "models.list", "quotas.read", "account.logout"),
            models=tuple({"id": m.get("id"), "name": m.get("displayName", m.get("id")),
                          "input_modalities": m.get("inputModalities", []),
                          "reasoning_efforts": m.get("supportedReasoningEfforts", [])}
                         for m in models if not m.get("hidden")),
            quotas=limits, observed_at=datetime.now(timezone.utc).isoformat())

    def disconnect(self):
        return asyncio.run(rpc("account/logout"))
