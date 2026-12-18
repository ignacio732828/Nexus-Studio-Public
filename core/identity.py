"""Reglas de identidad y selección de perfiles; nunca gestiona secretos."""
import asyncio
import sqlite3
import threading

from core import storage
from providers.app_server import rpc
from providers.errors import LoginRequired, ProviderUnavailable
from providers.registry import ADAPTERS

_lock = threading.Lock()

PROVIDER_INFO = [
    {"id": "openai_codex", "name": "OpenAI · Codex", "state": "supported",
     "description": "Adaptador oficial implementado; cada cuenta sigue pendiente hasta confirmar identidad y cuotas."},
    {"id": "google_gemini", "name": "Google · Gemini", "state": "pending",
     "description": "La API requiere credenciales de proyecto y condiciones de facturación propias."},
    {"id": "local", "name": "Modelos locales", "state": "pending",
     "description": "Sin servidor local configurado."},
]
ALIASES = {"openai": "openai_codex", "codex": "openai_codex",
           "google": "google_gemini", "gemini": "google_gemini"}


def adapter_for(provider):
    return ADAPTERS.get(ALIASES.get(provider, provider))


def providers():
    return PROVIDER_INFO


def _profile(public_id):
    return next((item for item in storage.list_profiles() if item["public_id"] == public_id), None)


def create(provider, name):
    if not adapter_for(provider):
        raise ValueError("Proveedor no compatible")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        raise ValueError("El nombre debe tener entre 1 y 80 caracteres")
    return storage.add_profile(provider, name)


def rename(public_id, name):
    profile = _profile(public_id)
    if not profile:
        raise ValueError("Perfil no encontrado")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        raise ValueError("El nombre debe tener entre 1 y 80 caracteres")
    try:
        if not storage.update_profile(public_id, name=name.strip()):
            raise ValueError("No se pudo actualizar el perfil")
    except sqlite3.IntegrityError as exc:
        raise ValueError("Ya existe un perfil con ese proveedor y nombre") from exc
    return _profile(public_id)


def connect(public_id):
    try:
        verify(public_id)
        return {"started": False, "message": "Se verificó la sesión existente."}
    except LoginRequired:
        pass
    if not _lock.acquire(blocking=False):
        raise RuntimeError("Ya hay una operación de identidad en curso")
    try:
        profile = _profile(public_id)
        if not profile or profile["auth_state"] == "verified":
            raise ValueError("El perfil cambió. Actualiza la vista.")
        adapter = adapter_for(profile["provider"])
        result = adapter.start_auth()
        storage.update_profile(public_id, auth_state="pending", last_error="")
        return result
    finally:
        _lock.release()


def archive(public_id):
    profile = _profile(public_id)
    if not profile:
        raise ValueError("Perfil no encontrado")
    if profile["auth_state"] != "pending" or profile["external_id"]:
        raise ValueError("Solo se pueden archivar perfiles pendientes sin una identidad vinculada")
    if storage.has_budget_history(public_id):
        raise ValueError("Este perfil conserva historial presupuestario y no se puede archivar")
    storage.remove_profile(public_id)


def verify(public_id):
    profile = _profile(public_id)
    if not profile:
        raise ValueError("Perfil no encontrado")
    adapter = adapter_for(profile["provider"])
    if not adapter:
        raise ValueError("Proveedor sin adaptador disponible")
    if not _lock.acquire(blocking=False):
        raise RuntimeError("Ya hay una consulta de identidad en curso")
    try:
        result = adapter.inspect()
        result_identity = result.identity
        if not result.available or not result.authenticated or not result_identity:
            raise ProviderUnavailable("Proveedor o identidad no disponible")
        mismatch = bool(profile["external_id"] and profile["external_id"] != result_identity.external_id)
        duplicate = False
        if mismatch:
            storage.update_profile(public_id, auth_state="error", last_error="La sesión oficial corresponde a otra identidad")
        for other in storage.list_profiles():
            if (other["public_id"] == public_id or other["auth_state"] != "verified"
                    or adapter_for(other["provider"]) is not adapter):
                continue
            if other["external_id"] == result_identity.external_id:
                duplicate = True
                continue
            if not result.sessions_isolated:
                storage.update_profile(other["public_id"], auth_state="expired",
                                       last_error="La sesión oficial cambió de cuenta")
        if mismatch:
            raise ProviderUnavailable("La sesión oficial corresponde a otra identidad; no se vinculó el perfil")
        if duplicate:
            raise ProviderUnavailable("Esta identidad ya está vinculada a otro perfil")
        storage.update_profile(public_id, external_id=result_identity.external_id, auth_state="verified",
            last_verified=result.observed_at, capabilities=list(result.capabilities), models=list(result.models),
            identity_label=result_identity.label, plan=result_identity.plan,
            session_scope="shared-default" if not result.sessions_isolated else "isolated")
        quota = dict(result.quotas or {})
        quota.update({"provider_available": True, "identity_verified": True,
                      "identity_external_id": result_identity.external_id})
        storage.save_budget(public_id, profile["provider"], quota, result.observed_at)
        return _profile(public_id)
    except ProviderUnavailable as exc:
        if isinstance(exc, LoginRequired):
            for other in storage.list_profiles():
                if (other["public_id"] != public_id and other["auth_state"] == "verified"
                        and other["session_scope"] == "shared-default"
                        and adapter_for(other["provider"]) is adapter):
                    storage.update_profile(other["public_id"], auth_state="expired",
                                           last_error="La sesión compartida ya no está disponible")
        current = _profile(public_id)
        if current and current["auth_state"] == "verified":
            storage.update_profile(public_id, auth_state="expired", last_error="No se pudo verificar la sesión oficial")
        elif not current or current["auth_state"] != "error":
            storage.update_profile(public_id, auth_state="pending", last_error=str(exc)[:180])
        raise
    finally:
        _lock.release()


def disconnect(public_id):
    profile = _profile(public_id)
    if not profile:
        raise ValueError("Perfil no encontrado")
    if profile["auth_state"] != "verified":
        raise ValueError("El perfil no tiene una sesión verificada para desconectar")
    if adapter_for(profile["provider"]) is not ADAPTERS["openai_codex"]:
        raise ValueError("La desconexión no está disponible para este proveedor")
    if not _lock.acquire(blocking=False):
        raise RuntimeError("Ya hay una operación de identidad en curso")
    try:
        current = asyncio.run(rpc("account/read", {"refreshToken": False}))
        if str(current.get("userId")) != profile["external_id"]:
            storage.update_profile(public_id, auth_state="expired", last_error="La identidad activa cambió")
            raise ProviderUnavailable("La identidad activa cambió; no se cerró otra sesión")
        ADAPTERS["openai_codex"].disconnect()
        storage.update_profile(public_id, auth_state="pending", external_id="", last_verified="",
                               capabilities=[], models=[], identity_label="", plan="", last_error="", session_scope="")
    except ProviderUnavailable:
        storage.update_profile(public_id, auth_state="expired", last_error="No se pudo confirmar una desconexión segura")
        raise
    finally:
        _lock.release()


def select(public_id):
    profile = _profile(public_id)
    if not profile:
        raise ValueError("Perfil no encontrado")
    storage.select_profile(public_id)
    return profile


def status():
    profiles = storage.list_profiles()
    return {"providers": providers(), "profiles": profiles,
            "active": next((p for p in profiles if p["active"]), None),
            "session_isolation": "Codex CLI expone una sola identidad predeterminada. Nexus no cambia ni mezcla sesiones de cuentas."}
