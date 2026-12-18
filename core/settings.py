import json
import os
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("NEXUS_DATA_DIR", ROOT / "data"))
FILE = DATA_DIR / "settings.json"

DEFAULTS = {
    "application": {
        "name": "Nexus Studio",
        "version": "0.1.0",
        "language": "es"
    },
    "appearance": {
        "theme": "dark",
        "sounds": False,
        "accent": "indigo",
        "sidebar": True
    },
    "workspace": {
        "default_mode": "chat",
        "efficiency": "custom",
        "max_parallel_tasks": 1
    },
    "budget": {
        "extra_spending_allowed": False,
        "automatic_topup": False,
        "automatic_reset": False,
        "warning_threshold": 60,
        "economic_threshold": 80,
        "pause_threshold": 90,
        "reserve_percent": 10,
        "max_age_seconds": 300
    },
    "security": {
        "local_only": True,
        "require_update_approval": True,
        "automatic_backups": True
    }
}
# Presets overlay the saved manual values. Safety flags always come from load().
PRESETS = {
    "saving": {"warning_threshold": 40, "economic_threshold": 60, "pause_threshold": 75,
               "reserve_percent": 25, "max_age_seconds": 180},
    "balanced": {key: value for key, value in DEFAULTS["budget"].items() if type(value) is int},
    "performance": {"warning_threshold": 70, "economic_threshold": 85, "pause_threshold": 90,
                    "reserve_percent": 10, "max_age_seconds": 300},
}
LOCK = threading.RLock()


def initialize():
    with LOCK:
        FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not FILE.exists():
            _write(DEFAULTS)
        return load()


def _write(data):
    FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="settings-", suffix=".tmp", dir=FILE.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, FILE)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def load(*, effective=True):
    try:
        value = json.loads(FILE.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Configuración inválida")
        result = json.loads(json.dumps(DEFAULTS))
        for key, section in DEFAULTS.items():
            saved = value.get(key)
            if isinstance(saved, dict):
                for field, item in saved.items():
                    if field not in section:
                        continue
                    default = section[field]
                    valid = (type(item) is type(default))
                    if isinstance(default, int) and not isinstance(default, bool):
                        valid = type(item) is int and 0 <= item <= 100
                    if field == "max_age_seconds":
                        valid = type(item) is int and 30 <= item <= 3600
                    if field == "reserve_percent":
                        valid = type(item) is int and 0 <= item <= 50
                    if field == "default_mode":
                        valid = item in ("chat", "work", "code")
                    if field == "max_parallel_tasks":
                        valid = type(item) is int and item == 1
                    if valid:
                        result[key][field] = item
        budget = result["budget"]
        if not (budget["warning_threshold"] < budget["economic_threshold"] < budget["pause_threshold"]):
            result["budget"] = dict(DEFAULTS["budget"])
        if result["budget"]["max_age_seconds"] < 30:
            result["budget"]["max_age_seconds"] = DEFAULTS["budget"]["max_age_seconds"]
        # These guardrails are policy constants. Preferences cannot relax them.
        for key in ("extra_spending_allowed", "automatic_topup", "automatic_reset"):
            result["budget"][key] = False
        for key in ("local_only", "require_update_approval", "automatic_backups"):
            result["security"][key] = DEFAULTS["security"][key]
        result["workspace"]["max_parallel_tasks"] = 1
        if result["appearance"].get("theme") not in ("dark", "light"):
            result["appearance"]["theme"] = "dark"
        preference = result["workspace"]["efficiency"]
        if preference not in PRESETS:
            result["workspace"]["efficiency"] = "custom"
        elif effective:
            result["budget"].update(PRESETS[preference])
        return result
    except (OSError, json.JSONDecodeError, ValueError):
        return json.loads(json.dumps(DEFAULTS))


def persistent_integrity():
    """Report whether persisted known settings are accepted without silent repair."""
    if not FILE.exists():
        return True
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            return False
        normalized = load(effective=False)
        for section, defaults in DEFAULTS.items():
            values = saved.get(section, {})
            if not isinstance(values, dict):
                return False
            for key, value in values.items():
                if key in defaults and normalized[section][key] != value:
                    return False
        return True
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return False


def update(section, field, value):
    with LOCK:
        data = load(effective=False)
        if (section, field) == ("appearance", "theme"):
            valid = value in ("dark", "light")
        elif (section, field) == ("appearance", "sounds"):
            valid = type(value) is bool
        elif (section, field) == ("workspace", "efficiency"):
            valid = isinstance(value, str) and value in (*PRESETS, "custom")
        else:
            valid = False
        if not valid:
            raise ValueError("Preferencia no válida")
        data[section][field] = value
        _write(data)
        return load()


def update_budget(values):
    if not isinstance(values, dict):
        raise ValueError("Configuración presupuestaria inválida")
    allowed = {"warning_threshold", "economic_threshold", "pause_threshold",
               "reserve_percent", "max_age_seconds"}
    if not set(values).issubset(allowed):
        raise ValueError("Solo se pueden ajustar umbrales, reserva y vigencia")
    with LOCK:
        data = load(effective=False)
        proposed = dict(data["budget"])
        for key, value in values.items():
            if type(value) is not int:
                raise ValueError(f"{key} debe ser un entero")
            if key == "max_age_seconds":
                if not 30 <= value <= 3600: raise ValueError("Vigencia permitida: 30 a 3600 segundos")
            elif key == "reserve_percent":
                if not 0 <= value <= 50: raise ValueError("Reserva permitida: 0 a 50 por ciento")
            elif not 1 <= value <= 100:
                raise ValueError("Umbrales permitidos: 1 a 100")
            proposed[key] = value
        if not proposed["warning_threshold"] < proposed["economic_threshold"] < proposed["pause_threshold"]:
            raise ValueError("Los umbrales deben ser ascendentes")
        data["workspace"]["efficiency"] = "custom"
        data["budget"].update({key: proposed[key] for key in allowed})
        _write(data)
        return data["budget"]


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Configuración local de Nexus Studio")
    commands = parser.add_subparsers(dest="action")
    commands.add_parser("show", help="Muestra la configuración efectiva")
    budget_parser = commands.add_parser("budget", help="Actualiza controles presupuestarios validados")
    budget_parser.add_argument("--warning-threshold", type=int)
    budget_parser.add_argument("--economic-threshold", type=int)
    budget_parser.add_argument("--pause-threshold", type=int)
    budget_parser.add_argument("--reserve-percent", type=int)
    budget_parser.add_argument("--max-age-seconds", type=int)
    args = parser.parse_args()

    try:
        if args.action == "budget":
            names = ("warning_threshold", "economic_threshold", "pause_threshold",
                     "reserve_percent", "max_age_seconds")
            values = {name: getattr(args, name) for name in names if getattr(args, name) is not None}
            if not values:
                parser.error("budget requiere al menos un valor para actualizar")
            result = update_budget(values)
        else:
            result = initialize()
    except (ValueError, OSError) as error:
        parser.exit(2, f"Nexus Settings: {error}\n")

    print("\n===== NEXUS CONFIGURATION ENGINE =====")
    print(json.dumps(result, indent=2))
    print("\nGasto adicional: NO · Recargas/canjes automáticos: NO")
    print("Solicitudes a modelos: 0")


if __name__ == "__main__":
    main()
