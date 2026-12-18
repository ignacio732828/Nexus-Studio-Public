"""Configuración local y contrato del primer flujo de agentes sintéticos."""
from dataclasses import asdict, dataclass
import re
from uuid import uuid4

from core import storage

ROLES = ("proposal", "critic", "synthesis")
MAX_AGENTS = 12
MAX_STEPS = len(ROLES)
STATE_KEY = "agents.catalog.v1"
_ID = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    role: str
    instruction: str


DEFAULT_AGENTS = (
    Agent("atlas", "Atlas", "proposal",
          "Propón una solución concreta y ordénala en pasos verificables."),
    Agent("sentinel", "Sentinel", "critic",
          "Busca errores, omisiones, desacuerdos y afirmaciones sin evidencia."),
    Agent("oracle", "Oracle", "synthesis",
          "Consolida la propuesta y la crítica; conserva las incertidumbres pendientes."),
)


def _validate(agent):
    if (not isinstance(agent, Agent) or not isinstance(agent.id, str)
            or not _ID.fullmatch(agent.id)):
        raise ValueError("El identificador del agente no es válido.")
    if agent.role not in ROLES:
        raise ValueError("Selecciona un rol disponible para la demostración.")
    if (not isinstance(agent.name, str) or not agent.name.strip()
            or len(agent.name.strip()) > 80):
        raise ValueError("El nombre debe tener entre 1 y 80 caracteres.")
    if (not isinstance(agent.instruction, str) or not agent.instruction.strip()
            or len(agent.instruction.strip()) > 500):
        raise ValueError("Las instrucciones deben tener entre 1 y 500 caracteres.")
    return Agent(agent.id, agent.name.strip(), agent.role, agent.instruction.strip())


def _from_record(record):
    if not isinstance(record, dict) or set(record) != {"id", "name", "role", "instruction"}:
        raise ValueError("La configuración guardada de agentes no es válida.")
    return _validate(Agent(**record))


def _catalog(saved):
    if saved is not None and not isinstance(saved, list):
        raise ValueError("La configuración guardada de agentes no es válida.")
    agents = list(DEFAULT_AGENTS) if saved is None else [_from_record(row) for row in saved]
    if not 3 <= len(agents) <= MAX_AGENTS:
        raise ValueError("La configuración necesita entre 3 y 12 agentes.")
    ids = [agent.id for agent in agents]
    names = [agent.name.casefold() for agent in agents]
    if len(ids) != len(set(ids)) or len(names) != len(set(names)):
        raise ValueError("Hay identificadores o nombres de agentes repetidos.")
    if set(agent.role for agent in agents) != set(ROLES):
        raise ValueError("Debe existir al menos un agente para cada etapa del flujo.")
    return agents


def list_agents():
    return [asdict(agent) for agent in _catalog(storage.get_app_state(STATE_KEY))]


def create_agent(body):
    if not isinstance(body, dict) or set(body) != {"name", "role", "instruction"}:
        raise ValueError("Indica únicamente nombre, rol e instrucciones.")
    candidate = _validate(Agent(uuid4().hex, body["name"], body["role"], body["instruction"]))

    def add(saved):
        catalog = _catalog(saved)
        if len(catalog) >= MAX_AGENTS:
            raise ValueError(f"Se alcanzó el máximo de {MAX_AGENTS} agentes locales.")
        _ensure_unique(candidate, catalog)
        return [asdict(agent) for agent in (*catalog, candidate)]

    storage.update_app_state(STATE_KEY, add)
    return asdict(candidate)


def update_agent(agent_id, body):
    if not isinstance(body, dict) or set(body) != {"name", "instruction"}:
        raise ValueError("Solo se pueden editar el nombre y las instrucciones.")

    def edit(saved):
        catalog = _catalog(saved)
        current = next((agent for agent in catalog if agent.id == agent_id), None)
        if current is None:
            raise ValueError("No se encontró ese agente.")
        candidate = _validate(Agent(current.id, body["name"], current.role, body["instruction"]))
        _ensure_unique(candidate, [agent for agent in catalog if agent.id != agent_id])
        return [asdict(candidate if agent.id == agent_id else agent) for agent in catalog]

    catalog = storage.update_app_state(STATE_KEY, edit)
    return next(agent for agent in catalog if agent["id"] == agent_id)


def _ensure_unique(candidate, others):
    if any(agent.id == candidate.id or agent.name.casefold() == candidate.name.casefold()
           for agent in others):
        raise ValueError("El nombre o identificador ya está en uso.")


def prepare_mission(body):
    if not isinstance(body, dict) or set(body) != {"objective", "agents"}:
        raise ValueError("Indica el objetivo y un agente para cada etapa.")
    objective = body["objective"]
    selected = body["agents"]
    if not isinstance(objective, str) or not 1 <= len(objective.strip()) <= 500:
        raise ValueError("El objetivo debe tener entre 1 y 500 caracteres.")
    if (not isinstance(selected, list) or len(selected) != MAX_STEPS
            or any(not isinstance(agent_id, str) for agent_id in selected)
            or len(set(selected)) != MAX_STEPS):
        raise ValueError("Selecciona tres agentes distintos, uno para cada etapa.")
    catalog = {agent.id: agent for agent in _catalog(storage.get_app_state(STATE_KEY))}
    agents = [catalog.get(agent_id) for agent_id in selected]
    if any(agent is None for agent in agents):
        raise ValueError("Uno de los agentes seleccionados ya no está disponible.")
    if {agent.role for agent in agents} != set(ROLES):
        raise ValueError("El equipo debe incluir propuesta, crítica y síntesis.")
    ordered = sorted(agents, key=lambda agent: ROLES.index(agent.role))
    return objective.strip(), ordered


def contribution(agent, objective, prior):
    """Genera un aporte demostrativo local; no llama a ningún modelo."""
    if agent.role == "proposal":
        text = (f"{agent.instruction}\n\nPropuesta sintética para «{objective}»: "
                "definir un resultado, dividirlo en pasos y verificar cada requisito.")
    elif agent.role == "critic":
        text = (f"{agent.instruction}\n\nPropuesta revisada:\n{prior}\n\n"
                "Crítica sintética: faltan evidencias, recursos y criterios de éxito; "
                "las afirmaciones no verificadas deben permanecer abiertas.")
    else:
        text = (f"{agent.instruction}\n\nSíntesis sintética: usa la propuesta como punto de partida, "
                "incorpora la crítica y valida recursos y evidencias antes de actuar. "
                "Incertidumbre pendiente: el resultado no se ha contrastado con fuentes externas. "
                f"\n\nResumen del intercambio: {prior[:1200]}")
    return text
