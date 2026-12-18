# Recovery & Agent Core

> Informe de desarrollo histórico adaptado para la edición pública. Se conservan conclusiones técnicas y evidencia sintética; se han omitido enlaces e identificadores del historial privado y detalles personales. Los números de PR históricos no corresponden al repositorio público.

> Informe histórico de la entrega. El PR #10 se integró después en el commit `revisión histórica`. Para instrucciones vigentes consulta [README](../../README.md) y [HANDOVER](../HANDOVER.md).

## I. Resumen ejecutivo

La rama `recovery-agent-core` parte del commit integrado `8b04ebbb495cd248ae9747d88ee8be7e8b4756a` (merge del PR #9). PR #6–#9 están fusionados; PR #10 contiene esta entrega y sigue abierto para revisión, sin merge.

## II. Diagnóstico y recuperación del incidente

En el HEAD base, `diagnostics.js` existe y aparece en `web/server.py` como recurso JavaScript servido con MIME correcto. El HTML importa `app.js`, que importa módulos ES; un 404 en una importación impide que se evalúe el grafo y, por tanto, que navegación active la sección indicada por `#settings`. La ruta hash no permite identificar qué proceso respondió al navegador.

La incompatibilidad de servidor antiguo es una hipótesis compatible, no un hecho confirmado: Cloud no puede observar el proceso que produjo la captura original en Mint. Se añadió una huella del bundle a `/api/health`; el lanzador valida aplicación, directorio de datos y bundle antes de reutilizar su servidor. Intenta detener de forma controlada una instancia Nexus anterior gestionada y se niega a iniciar un duplicado si permanece activa. Los tests verifican respuestas antiguas sin huella, mapeo, existencia, MIME y entrega de recursos estáticos, además de navegación real en Chromium. Esto previene una clase de desajuste, pero no prueba retrospectivamente qué proceso local causó el 404.

## III. Funcionalidades y decisión arquitectónica

- Navegación principal: Inicio, Agentes, Misiones y Chat; se retiraron espacios vacíos sin función.
- Agent Studio: catálogo local, creación y edición de nombre/instrucciones; tres roles protegidos (propuesta, crítica, síntesis). No incluye borrar ni clonar.
- Misiones: objetivo y selección explícita de agentes por etapa; tres aportes sintéticos y resultado consolidado visibles por separado.
- Persistencia: estado JSON en `app_state`; sin migración y con perfiles/cuentas preservados.
- Backend: mismo `Orchestrator` y Budget Shield que DIRECTA, una operación concurrente global, admisión sintética antes de cada etapa, timeout, cancelación y trazabilidad. El frontend no envía decisiones de autorización. No se llama a proveedores ni consumen créditos.
- Chat queda disponible como modalidad secundaria.

Decisión: [ADR-007](../decisions/ADR-007-agent-core-and-studio.md). Comparación tecnológica: [informe Agent Lab](Nexus%20Agent%20Lab.md).

Se conservó el monolito modular y se eligió persistencia JSON en la tabla `app_state` existente; el flujo se integra en el `Orchestrator` singleton. Frente a duplicar el laboratorio o introducir LangGraph/PydanticAI, el flujo fijo de tres etapas no necesita grafo durable ni dependencias adicionales. La decisión queda en [ADR-007](../decisions/ADR-007-agent-core-and-studio.md). No se migró framework ni almacenamiento.

## IV. Archivos modificados y creados

- **Backend modificado:** `core/launcher.py`, `core/orchestrator.py`, `core/storage.py`, `web/server.py`.
- **Interfaz modificada:** `web/static/accounts.js`, `web/static/app.js`, `web/static/chat.css`, `web/static/chat.js`, `web/static/icons.js`, `web/static/index.html`, `web/static/navigation.js`, `web/static/spaces.css`, `web/static/style.css`.
- **Pruebas modificadas:** `tests/browser_phase05.py`, `tests/test_api_security.py`, `tests/test_launcher.py`, `tests/test_orchestrator.py`.
- **Documentación modificada:** `README.md`, `CHANGELOG.md`, `docs/PROJECT.md`, `docs/ARCHITECTURE.md`, `docs/HANDOVER.md`, `docs/ROADMAP.md`, ADR-005.
- **Creado:** `core/agent_core.py`, `web/static/agents.js`, `tests/test_agent_core.py`, ADR-007, este informe y cinco capturas en `docs/reports/evidence/`.
- No se retiraron archivos ni se migraron tablas. Se eliminaron del menú las páginas vacías Work/Code/Developer; sus capacidades no estaban implementadas.

## V. Pruebas, comandos y evidencias

`NEXUS_CHROMIUM=/usr/bin/chromium NEXUS_CAPTURE_DIR=/tmp/nexus-recovery-captures ./scripts/qa.sh` pasó: **81 pruebas en 12,176 s**, compilación Python, sintaxis JavaScript y regresión de navegador Chromium. El navegador comprobó navegación directa a `#settings`, todos los imports estáticos incluidos `diagnostics.js`/`agents.js`, cero errores JavaScript de página, flujo de creación/edición/misión, datos sintéticos, cuentas, consumo, preferencias, tema claro/oscuro, errores, cancelación y ancho móvil. Las respuestas HTTP 404/503 observadas fueron las esperadas por los casos de regresión de recurso ausente y errores forzados; ningún asset del grafo normal falló. `git diff --check` es parte de QA y pasó.

Medición disponible: mediana de 20 lecturas locales de `/api/state` **2,14 ms** en esta instancia Cloud. No representa Linux Mint/4 GB. No se midieron memoria, consumo de tokens ni tiempo de implementación. Las capturas reales del Chromium de prueba, con fixtures sintéticos y sin datos personales, se incluyen en [`evidence/`](evidence/): [Mission Control](evidence/recovery-mission-control.png), [Agent Studio](evidence/recovery-agent-studio.png), [resultado de misión](evidence/recovery-mission-result.png), [diagnóstico](evidence/recovery-diagnostics.png) y [vista móvil](evidence/recovery-mobile.png).

Cloud no sustituye la prueba de actualización, arranque y uso en Linux Mint. No se hicieron inferencias, autenticaciones nuevas ni cambios de licencia/visibilidad.

## VI. Seguridad, presupuesto y consumo

Todas las misiones de esta entrega usan resultados locales deterministas. No hubo autenticación, conexiones a proveedores, llamadas reales, compras, créditos ni gastos adicionales. El frontend no puede aportar autorizaciones o permisos; Budget Shield y la concurrencia global del orquestador existente siguen aplicándose. El servidor conserva localhost. Los fixtures de navegador no contienen datos personales.

## VII. Limitaciones y riesgos

El proceso que respondió al 404 original no está disponible para inspección desde Cloud, por lo que la hipótesis de una instancia antigua no puede confirmarse retrospectivamente. La validación del mecanismo de actualización, lanzador y pantalla en el entorno Linux Mint de prueba sigue pendiente. Las misiones son sintéticas, no IA ni Council real. CRUD limitado a crear/editar; faltan borrado/duplicado y modelos/proveedores/permisos por agente.

## VIII. Criterios de aceptación

| Criterio | Estado | Evidencia |
|---|---|---|
| Verificar PR #9 fusionado y recuperar la rama desde revisión histórica | Cumplido | PR #9 cerrado; rama local `recovery-agent-core` sobre el commit revisado |
| Diagnosticar 404 y evitar iniciar un servidor incompatible/duplicado | Parcial | `/api/health` valida la huella completa de `index.html`, servidor y assets; el proceso histórico de Mint no es observable desde Cloud |
| Agent Core comparte persistencia, Budget Shield y concurrencia de DIRECTA | Cumplido | tests sintéticos de admisión, reserva del slot, cancelación y estado |
| Agent Studio crea/edita agentes y ejecuta una misión visible | Cumplido | navegador Chromium, fixtures sintéticos y capturas enlazadas |
| Interfaz navegable, sin errores de importación/consola y adaptable | Cumplido | regresión Chromium, `#settings`, assets, móvil y modos claro/oscuro |
| Inferencias reales/gastos permanecen deshabilitados | Cumplido | guardas existentes + flujos y pruebas exclusivamente sintéticos |
| Validar en Linux Mint | Pendiente | Cloud no es el dispositivo de destino |
| PR independiente de revisión, sin fusionar | Cumplido | PR #10 abierto; no fusionado |

## IX. Control de versiones

Rama: `recovery-agent-core`; base revisada: `8b04ebbb495cd248ae9747d88ee8be7e8b4756a`. PR #6–#9 integrados. Commits: `revisión histórica` (implementación y pruebas) y `revisión histórica` (documentación/evidencia). PR #10, base `main`, está abierto y no fusionado.

## X. Continuidad y próxima validación

Una vez revisada la rama, validar en Linux Mint el instalador/actualizador, la huella de `/api/health`, el acceso directo a `#settings`, Agent Studio y una misión. Nexus Connect permanece aparte; no iniciar inferencia real hasta revisión y autorización específicas. Ver [HANDOVER](../HANDOVER.md), [ROADMAP](../ROADMAP.md), [ARCHITECTURE](../ARCHITECTURE.md) y [ADR-007](../decisions/ADR-007-agent-core-and-studio.md).
