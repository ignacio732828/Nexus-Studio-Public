"""Budget Shield: snapshots informativos, decisión fail-closed y admisión."""
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from core import settings, storage

EXECUTION_ENABLED = False


def _percent(window):
    value = window.get("usedPercent") if isinstance(window, dict) else None
    return value if type(value) in (int, float) and 0 <= value <= 100 else None


def evaluate(data, observed_at=None, *, thresholds=None):
    if not isinstance(data, dict):
        data = {}
    limits = data.get("rateLimits")
    if not isinstance(limits, dict):
        limits = {}
    primary, secondary = _percent(limits.get("primary")), _percent(limits.get("secondary"))
    credits = limits.get("credits")
    if not isinstance(credits, dict):
        credits = {}
    unlimited = credits.get("unlimited") is True
    raw_balance = credits.get("balance")
    try:
        balance = Decimal(str(raw_balance)) if raw_balance is not None else None
        if balance is not None and (not balance.is_finite() or balance < 0): balance = None
    except (InvalidOperation, ValueError):
        balance = None
    if thresholds is None:
        thresholds = settings.load()["budget"]
    present = [v for v in (primary, secondary) if v is not None]
    usage = max(present) if present else None
    if (data.get("ordinaryUsageAllowed") is not True or
        limits.get("spendControlReached") is not False or
        limits.get("rateLimitReachedType") is not None or
        primary is None or secondary is None or (balance is None and not unlimited)):
        mode, reason = "PAUSA PREVENTIVA", "Faltan datos presupuestarios o permisos verificables"
    elif usage >= thresholds["pause_threshold"]:
        mode, reason = "PAUSA PREVENTIVA", "Cuota en el umbral de pausa preventiva"
    elif usage >= thresholds["economic_threshold"]:
        mode, reason = "ECONOMICO", "Consumo elevado, solo operaciones breves"
    elif usage >= thresholds["warning_threshold"]:
        mode, reason = "OPTIMIZADO", "Consumo moderado, priorizar operaciones eficientes"
    else:
        mode, reason = "NORMAL", "Cuotas verificadas dentro del umbral normal"
    def window(name, value):
        raw = limits.get(name)
        if not isinstance(raw, dict):
            raw = {}
        return {"used_percent": value, "duration_minutes": raw.get("windowDurationMins"),
                "resets_at": raw.get("resetsAt")}
    return {"mode": mode, "reason": reason, "primary": primary, "secondary": secondary,
            "windows": {"primary": window("primary", primary), "secondary": window("secondary", secondary)},
            "balance": balance, "balance_unlimited": unlimited,
            "observed_at": observed_at, "reserve_percent": thresholds["reserve_percent"],
            "renewal": None}


def evaluate_authorization(profile, snapshot, operation, *, now=None, config=None):
    now = now or datetime.now(timezone.utc)
    config = config if config is not None else settings.load()
    thresholds = config["budget"]
    reasons = []
    if not profile or profile.get("auth_state") != "verified" or not profile.get("external_id"):
        reasons.append("Identidad no verificada")
    if profile and snapshot and snapshot.get("profile_id") != profile.get("public_id"):
        reasons.append("La lectura presupuestaria pertenece a otro perfil")
    if not profile or not profile.get("active"):
        reasons.append("El perfil no es la cuenta activa seleccionada")
    if not snapshot:
        reasons.append("No hay presupuesto consultado")
        status = None
    else:
        try:
            stamp = datetime.fromisoformat(snapshot["observed_at"].replace("Z", "+00:00"))
            age = (now - stamp).total_seconds()
            if age < 0 or age > thresholds["max_age_seconds"]:
                reasons.append("Los datos presupuestarios están desactualizados")
        except (ValueError, KeyError, TypeError):
            reasons.append("No se pudo determinar la antigüedad del presupuesto")
        payload = snapshot.get("payload")
        if not isinstance(payload, dict):
            payload = None
        status = evaluate(payload, snapshot.get("observed_at"), thresholds=thresholds) if payload else None
        if not payload or payload.get("provider_available") is not True:
            reasons.append("Disponibilidad del proveedor no verificada")
        if payload and payload.get("identity_verified") is not True:
            reasons.append("La identidad vinculada no está verificada en esta lectura")
        if profile and payload and payload.get("identity_external_id") != profile.get("external_id"):
            reasons.append("La cuota no está vinculada a la identidad verificada")
        if not status or status["mode"] == "PAUSA PREVENTIVA":
            reasons.append(status["reason"] if status else "Presupuesto no válido")
        elif status["primary"] is not None and 100-status["primary"] < status["reserve_percent"]:
            reasons.append("La cuota primaria invadiría la reserva estratégica")
        elif status["secondary"] is not None and 100-status["secondary"] < status["reserve_percent"]:
            reasons.append("La cuota secundaria invadiría la reserva estratégica")
        elif status["mode"] == "ECONOMICO" and operation not in ("short", "models.read"):
            reasons.append("El modo económico solo permite operaciones breves")
        elif operation not in ("short", "long", "background", "models.read"):
            reasons.append("Tipo de operación desconocido")
    if not config["security"]["local_only"]:
        reasons.append("El modo local seguro no está activo")
    allowed = not reasons
    reason = "; ".join(dict.fromkeys(reasons)) if reasons else "Identidad y presupuesto vigentes"
    mode = status["mode"] if allowed and snapshot and status else "PAUSA PREVENTIVA"
    return {"allowed": allowed, "preconditions_met": allowed,
            "execution_authorized": False, "mode": mode, "reason": reason,
            "checked_at": now.isoformat(), "provider_execution_enabled": EXECUTION_ENABLED}


def authorization(profile, snapshot, operation, *, now=None):
    result = evaluate_authorization(profile, snapshot, operation, now=now)
    storage.record_decision(profile.get("public_id") if profile else None, operation,
                            result["preconditions_met"], result["mode"], result["reason"])
    return result


@contextmanager
def admitted(decision):
    """Compatibilidad con comprobaciones de política de las fases anteriores."""
    raise PermissionError("La ejecución de modelos está deshabilitada para decisiones históricas")
    yield


def history(profile_id=None, limit=20):
    return storage.recent_budgets(limit, profile_id)


def decision_history(limit=20, profile_id=None):
    return storage.recent_decisions(limit, profile_id)


def dashboard(profile, *, config=None, snapshots=None):
    config = config if config is not None else settings.load()
    thresholds = config["budget"]
    now = datetime.now(timezone.utc)
    entries = (history(profile["public_id"], 1) if snapshots is None else snapshots) if profile else []
    if not entries:
        return {"mode": "PAUSA PREVENTIVA", "reason": "No existe una lectura presupuestaria verificada",
                "primary": None, "secondary": None, "balance": None,
                "reserve_percent": thresholds["reserve_percent"], "balance_unlimited": False, "observed_at": None,
                "windows": {"primary": {"used_percent": None, "duration_minutes": None, "resets_at": None},
                            "secondary": {"used_percent": None, "duration_minutes": None, "resets_at": None}},
                "fresh": False}
    entry = entries[0]
    result = evaluate(entry["payload"], entry["observed_at"], thresholds=thresholds)
    try:
        stamp = datetime.fromisoformat(entry["observed_at"].replace("Z", "+00:00"))
        age = (now - stamp).total_seconds()
    except (ValueError, TypeError):
        age = None
    fresh = age is not None and 0 <= age <= thresholds["max_age_seconds"]
    result.update({"age_seconds": int(age) if age is not None else None, "fresh": fresh})
    policy = evaluate_authorization(profile, entry, "models.read", now=now, config=config)
    result.update(mode=policy["mode"], reason=policy["reason"],
                  preconditions_met=policy["preconditions_met"],
                  execution_authorized=False)
    return result


def main():
    import argparse
    from core import identity

    parser = argparse.ArgumentParser(description="Consulta del estado de Budget Shield")
    parser.add_argument("command", nargs="?", choices=("status", "refresh"), default="status")
    args = parser.parse_args()
    try:
        active = identity.status()["active"]
        if args.command == "refresh":
            if not active:
                raise RuntimeError("Selecciona un perfil antes de consultar al proveedor")
            active = identity.verify(active["public_id"])
        status = dashboard(active)
        print("\n===== NEXUS BUDGET SHIELD =====")
        print(f"Modo operativo: {status['mode']} — {status['reason']}")
        for label, key in (("Primaria", "primary"), ("Secundaria", "secondary")):
            item = status["windows"][key]
            percent = item["used_percent"]
            print(f"Ventana {label}: {percent}%" if percent is not None else f"Ventana {label}: No disponible")
        balance = status["balance"]
        if status["balance_unlimited"]:
            balance_text = "Sin límite (informado)"
        else:
            balance_text = f"{balance:.2f}" if balance is not None else "No disponible"
        print("Saldo: " + balance_text)
        stamp = status.get("observed_at")
        print("Última consulta: " + (f"{stamp} · {status.get('age_seconds', '?')} s" if stamp else "No disponible"))
        print("Ejecución de modelos: BLOQUEADA · Solicitudes generadas: 0")
    except Exception as error:
        print(f"[NEXUS] PAUSA PREVENTIVA — {str(error)[:180] or 'No se pudo verificar el presupuesto.'}")
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
