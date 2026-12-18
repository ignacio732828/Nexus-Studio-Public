# Arquitectura implementada

Nexus es un monolito local Python/SQLite con cliente HTML/CSS/JavaScript. Sus fronteras son contratos internos, rutas HTTP locales y adaptadores sustituibles.

| Área | Módulos | Contrato y dependencias |
|---|---|---|
| Presentación | `web/static/` | Navegación, agentes, misiones, Chat, cuentas, consumo y ajustes. Usa la API y presenta estados sin conceder permisos |
| API e infraestructura HTTP | `web/server.py` | Valida Host, Origin y JSON. Adapta rutas a servicios, sirve módulos y calcula la huella de arranque para el lanzador |
| Agentes | `core/agent_core.py` | Definición, validación del catálogo, selección de tres roles y aportes deterministas. Depende de persistencia |
| Orquestación | `core/orchestrator.py` | DIRECTA y misiones comparten un trabajador, estado efímero, cancelación y plazo. Depende de definiciones de agentes, presupuesto y adaptador sintético |
| Identidad | `core/identity.py`, `core/accounts.py` | Perfiles y CLI. Verifica identidad observada mediante el registro y persiste perfiles e historial |
| Budget Shield | `core/budget.py`, `core/settings.py` | Reserva, frescura, umbrales y denegación preventiva. Expone precondiciones, no permisos reutilizables |
| Proveedores | `providers/base.py`, `registry.py`, `codex.py`, `app_server.py`, `codex_monitor.py`, `gemini.py`, `local.py`, `synthetic.py` | Snapshots neutrales. Codex observa identidad, catálogo y cuotas por App Server. Monitor delega en Budget Shield. Gemini y local declaran indisponibilidad |
| Persistencia | `core/storage.py` | SQLite y configuración JSON de aplicación. Perfiles, historial y catálogo conservan el formato existente |
| Infraestructura local | `core/launcher.py`, `core/updates.py`, `web/server.py::diagnostic_report` | Gestiona proceso local, compara huellas, aplica revisiones Git aprobadas y diagnostica localmente |
| Calidad | `scripts/qa.sh`, `tests/`, `experiments/agent_lab/` | Unitarias, API, seguridad, Chromium y comparativo aislado. El servidor no importa experimentos |

## Flujo y admisión

```mermaid
flowchart LR
    UI[Interfaz local] --> API[API HTTP]
    API --> A[Catálogo de agentes]
    API --> O[Orquestador: plaza única]
    API --> I[Identidad]
    API --> B[Budget Shield]
    A --> DB[(SQLite local)]
    O --> B
    O --> S[Adaptador sintético]
    O --> A
    I --> R[Registro de proveedores]
    I --> DB
    B --> DB
```

`POST /api/agents` crea y `POST /api/agents/{id}` edita. El dominio valida nombre, instrucciones, roles, identidad y unicidad. El catálogo `agents.catalog.v1` vive en `app_state`. La lectura, validación y escritura de cada cambio comparten una transacción `BEGIN IMMEDIATE`, incluso entre procesos SQLite que usan el contrato. Una operación lee la selección y conserva las definiciones resueltas durante su ejecución.

`POST /api/direct` y `POST /api/missions` inician operaciones efímeras consultables y cancelables por su identificador. El orquestador controla la plaza hasta que el trabajador termina, incluso si el usuario ya canceló. La misión evalúa la admisión sintética antes de cada etapa. La propuesta pasa a la crítica y esta a la síntesis. La UI nunca aporta una autorización. Las rutas reales de inferencia permanecen bloqueadas.

`/api/health` identifica la instancia local y el bundle de arranque. El lanzador verifica ambos antes de reutilizar un proceso. Assets con MIME explícito y sin caché reducen incompatibilidades. El servidor escucha exclusivamente en loopback.

## Extensión futura

- Extiende el registro con un adaptador que entregue identidad, capacidades y cuotas por medios oficiales. Conserva la política en Budget Shield y verifica permisos, identidad, coste y frescura antes de cada futura llamada real.
- Evoluciona la selección de agentes tras el catálogo, conserva la admisión y el trabajador compartidos. Modelos, herramientas, permisos, planes configurables y trazas durables requieren contratos y autorización propios.
- Agent Lab preserva la comparación nativa, LangGraph y PydanticAI. Su ejecución es separada y no reserva la plaza del servidor. Para tres etapas, la coordinación nativa ofrece la complejidad mínima observada. Consulta [ADR-006](decisions/ADR-006-agent-lab.md) y [ADR-007](decisions/ADR-007-agent-core-and-studio.md).
