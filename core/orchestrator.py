"""Ciclo DIRECTA con admisión interna y un único trabajador activo."""
from dataclasses import dataclass, field
import logging
import threading
import time
from typing import Protocol
from uuid import uuid4

from core import agent_core, budget, settings
from providers.base import ProviderSnapshot
from providers.synthetic import SyntheticProvider

LOG = logging.getLogger(__name__)
TERMINAL = frozenset({"completed", "denied", "failed", "cancelled", "timed_out"})
CATALOG = {
    "synthetic": ("echo",),
    "openai_codex": (),
}


class ExecutionAdapter(Protocol):
    def inspect(self) -> ProviderSnapshot: ...
    def execute(self, model: str, prompt: str, cancel: threading.Event, deadline: float) -> str: ...


@dataclass(frozen=True)
class DirectRequest:
    provider: str
    model: str
    prompt: str

    @classmethod
    def parse(cls, body):
        if not isinstance(body, dict) or set(body) != {"provider", "model", "prompt"}:
            raise ValueError("Indica únicamente proveedor, modelo y solicitud.")
        provider, model, prompt = (body[key] for key in ("provider", "model", "prompt"))
        if not all(isinstance(value, str) for value in (provider, model, prompt)):
            raise ValueError("Proveedor, modelo y solicitud deben ser texto.")
        if provider not in CATALOG or not model.strip() or len(model) > 100:
            raise ValueError("Selecciona un proveedor y modelo reconocidos.")
        if provider == "synthetic" and model not in CATALOG[provider]:
            raise ValueError("Modelo incompatible con la simulación.")
        prompt = prompt.strip()
        if not 1 <= len(prompt) <= 1000:
            raise ValueError("Escribe una solicitud de 1 a 1000 caracteres.")
        return cls(provider, model, prompt)


@dataclass
class Operation:
    id: str
    provider: str
    model: str
    deadline: float
    state: str = "checking"
    response: str | None = None
    error: str | None = None
    cancel: threading.Event = field(default_factory=threading.Event)
    contributions: list[dict] = field(default_factory=list)
    current_step: int = 0
    step_limit: int = 0

    def public(self):
        return {"id": self.id, "provider": self.provider, "model": self.model,
                "simulated": self.provider == "synthetic", "state": self.state,
                "response": self.response, "error": self.error,
                "contributions": list(self.contributions),
                "current_step": self.current_step, "step_limit": self.step_limit}


def check_policy(active, evidence, request):
    """Evalúa evidencia recién leída del adaptador, sin aceptar permisos externos."""
    account = evidence.identity
    if (not active or not account or not evidence.authenticated
            or active.get("provider") != request.provider
            or active.get("external_id") != account.external_id):
        raise PermissionError("La identidad efectiva no coincide con la cuenta activa.")
    if (not evidence.available or "text.direct" not in evidence.capabilities
            or not any(model.get("id") == request.model for model in evidence.models)):
        raise PermissionError("El proveedor o el modelo solicitado no está disponible.")
    payload = dict(evidence.quotas or {})
    payload.update(provider_available=True, identity_verified=True,
                   identity_external_id=account.external_id)
    snapshot = {"profile_id": active["public_id"], "observed_at": evidence.observed_at,
                "payload": payload}
    config = settings.load()
    result = budget.evaluate_authorization(active, snapshot, "short", config=config)
    if not result["preconditions_met"]:
        raise PermissionError(result["reason"])
    if config["budget"]["extra_spending_allowed"] or config["workspace"]["max_parallel_tasks"] != 1:
        raise PermissionError("La configuración no cumple las restricciones de ejecución.")


class Orchestrator:
    def __init__(self, synthetic: ExecutionAdapter | None = None, *, timeout=10):
        self._synthetic = synthetic if synthetic is not None else SyntheticProvider()
        self._timeout = timeout
        self._lock = threading.Lock()
        self._operations = {}
        self._running = None

    def start(self, body):
        request = DirectRequest.parse(body)
        return self._start(request)

    def start_agents(self, body):
        objective, agents = agent_core.prepare_mission(body)
        request = DirectRequest("synthetic", "echo", objective)
        return self._start(request, agents)

    def _start(self, request, agents=None):
        with self._lock:
            if self._running is not None:
                raise RuntimeError("Hay una operación en curso.")
            while len(self._operations) >= 32:
                del self._operations[next(iter(self._operations))]
            operation = Operation(uuid4().hex, request.provider, request.model,
                                  time.monotonic() + self._timeout,
                                  step_limit=len(agents) if agents else 1)
            self._operations[operation.id] = operation
            self._running = operation.id
            watchdog = threading.Timer(self._timeout, self.status, args=(operation.id,))
            watchdog.daemon = True
            try:
                watchdog.start()
                threading.Thread(target=self._run, args=(operation, request, watchdog, agents),
                                 daemon=True).start()
            except RuntimeError:
                watchdog.cancel()
                del self._operations[operation.id]
                self._running = None
                raise
            return operation.public()

    def _can_continue(self, operation):
        if operation.state in TERMINAL:
            return False
        if time.monotonic() >= operation.deadline:
            operation.cancel.set()
            operation.state = "timed_out"
            operation.error = "Se agotó el tiempo de la operación."
            return False
        if operation.cancel.is_set():
            operation.state = "cancelled"
            return False
        return True

    def _admit_synthetic(self, request):
        active = {"public_id": "demo", "provider": "synthetic", "external_id": "nexus-demo",
                  "auth_state": "verified", "active": True}
        check_policy(active, self._synthetic.inspect(), request)

    def check_synthetic_admission(self):
        """Check the demo policy without starting a worker or reserving the execution slot."""
        request = DirectRequest.parse({"provider": "synthetic", "model": "echo",
                                       "prompt": "diagnóstico local"})
        self._admit_synthetic(request)

    def _run(self, operation, request, watchdog, agents=None):
        try:
            if request.provider != "synthetic":
                raise PermissionError("La ejecución real requiere validación local y autorización explícita.")
            # La identidad y el presupuesto de demostración viven fuera de las cuentas reales.
            self._admit_synthetic(request)
            with self._lock:
                if not self._can_continue(operation):
                    return
                operation.state = "running"
            if agents is None:
                response = self._synthetic.execute(request.model, request.prompt, operation.cancel,
                                                   operation.deadline)
            else:
                response = ""
                for index, agent in enumerate(agents, start=1):
                    self._admit_synthetic(request)
                    with self._lock:
                        if not self._can_continue(operation):
                            return
                        operation.current_step = index
                    response = agent_core.contribution(agent, request.prompt, response)
                    with self._lock:
                        if not self._can_continue(operation):
                            return
                        operation.contributions.append({
                            "sequence": index, "agent_id": agent.id, "name": agent.name,
                            "role": agent.role, "provider": "synthetic",
                            "state": "completed", "text": response,
                        })
            with self._lock:
                if self._can_continue(operation):
                    operation.state = "completed"
                    operation.response = response
        except PermissionError as error:
            with self._lock:
                if self._can_continue(operation):
                    operation.state, operation.error = "denied", str(error)
        except Exception:
            with self._lock:
                if self._can_continue(operation):
                    operation.state, operation.error = "failed", "El proveedor no pudo completar la operación."
        finally:
            watchdog.cancel()
            with self._lock:
                LOG.info("DIRECTA id=%s proveedor=%s estado=%s", operation.id,
                         operation.provider, operation.state)
                self._running = None

    def status(self, operation_id, *, cancel=False):
        with self._lock:
            operation = self._operations.get(operation_id)
            if operation is None:
                return None
            if self._can_continue(operation) and cancel:
                operation.cancel.set()
                operation.state = "cancelled"
            return operation.public()
