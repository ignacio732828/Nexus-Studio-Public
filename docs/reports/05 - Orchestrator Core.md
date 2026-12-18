# Fase 05 · Orchestrator Core

> Informe de desarrollo histórico adaptado para la edición pública. Se conservan conclusiones técnicas y evidencia sintética; se han omitido enlaces e identificadores del historial privado y detalles personales. Los números de PR históricos no corresponden al repositorio público.

## 1. Resumen ejecutivo

Nexus ejecuta solicitudes DIRECTA con un adaptador sintético y las muestra en Chat con una etiqueta de simulación. El lanzador permite iniciar y detener el servidor local desde Linux Mint. Codex real queda bloqueado hasta confirmar identidad, permisos y presupuesto en la instalación local y recibir autorización para la primera prueba.

## 2. Implementación y funcionalidades

- Chat ofrece proveedor y modelo compatibles, disponibilidad, estado presupuestario, envío, cancelación y respuesta literal.
- La API asigna un ID y mantiene hasta 32 resultados en memoria. El trabajador conserva la plaza hasta que retorna el adaptador. El límite de 10 s incluye admisión y ejecución sintética.
- La admisión consulta identidad, cuenta, capacidades y cuotas nuevas del adaptador sintético y aplica la política de Budget Shield. Peticiones con permisos, decisiones históricas o IDs prefabricados se rechazan.
- El lanzador crea entradas para iniciar y detener, comprueba la instancia por loopback y usa un bloqueo de proceso con cierre por PID validado. La instalación y las pruebas preservan configuración y base de datos.
- La vista presupuestaria utiliza una sola respuesta de estado. Una actualización manual devuelve el estado renovado y el panel conserva las cifras observadas si el proveedor falla.

## 3. Decisiones y justificación

- La admisión ocurre dentro del trabajador que ejecuta la operación. Se evita emitir tickets de un solo uso y gestionar su revocación. Una evaluación serializable jamás activa inferencia.
- El proveedor sintético tiene su propia identidad y cuota de prueba. El estado de una cuenta Codex real permanece independiente.
- Se reutilizó la política existente y se mantuvo el transporte oficial de Codex como transporte de lectura. Una futura interacción real necesita capturar notificaciones y confirmar la cancelación con una sesión persistente durante el turno. La decisión y la revisión del esquema oficial constan en [ADR-003](../decisions/ADR-003-direct-execution.md).
- Se eligieron Python estándar y entradas Desktop Entry, sin dependencias nuevas de ejecución. Si el escritorio dispone de Zenity, los errores aparecen en un diálogo. El registro local sigue disponible para diagnóstico.

## 4. Archivos principales

| Área | Archivos |
|---|---|
| Orquestación y política | `core/orchestrator.py`, `core/budget.py`, `providers/synthetic.py` |
| HTTP y Chat | `web/server.py`, `web/static/{index.html,app.js,chat.js,chat.css}` |
| Lanzador | `core/launcher.py` |
| Pruebas | `tests/{test_orchestrator.py,test_launcher.py,test_api_security.py,browser_phase05.py}` |
| Continuidad | `AGENTS.md`, README, CHANGELOG, PROJECT, ARCHITECTURE, ROADMAP, HANDOVER y ADR-003 |
| Cierre de PR #2 | Fecha en ROADMAP, reglas explícitas en AGENTS, importación de Codex y su prueba de regresión |

## 5. Pruebas, comandos y evidencias

| Comprobación | Resultado |
|---|---|
| `python3 -m unittest discover -s tests -q` antes de incorporar el PR #2 | 43 aprobadas |
| `python3 -m unittest discover -s tests -q` en Fase 05 | 51 aprobadas en 7,096 s |
| `python3 -m compileall -q core providers web tests`, `node --check` en ambos scripts, `git diff --check` | Aprobadas |
| `NEXUS_CHROMIUM=/usr/bin/chromium python3 -m tests.browser_phase05` | Chat, temas oscuro/claro, estado de error, vista de 390 px, texto literal, barra con cuota conocida y una sola consulta por actualización |
| `desktop-file-validate` sobre las dos entradas instaladas | Aprobada |
| Pruebas del lanzador con datos temporales | Dos arranques simultáneos reutilizan una instancia, detección de conflicto, cierre y datos preservados |

Capturas en [tema oscuro de escritorio](05-chat-dark.png) y [tema claro de móvil con error simulado](05-chat-light-mobile.png). Mediana de HTTP local de `/api/state` con SQLite y un snapshot sintético, 2,01 ms en 20 lecturas. El panel muestra datos guardados sin esperar al proveedor. Una actualización con Codex añade arranque de App Server y sus lecturas de cuenta, modelos y cuotas. La latencia autenticada de esos pasos sigue sin medirse.

## 6. Seguridad y presupuesto

Servidor en localhost, protección de Host y Origin, sin autorización desde el cliente. La simulación carece de acceso a red, herramientas y archivos del usuario. No se enviaron solicitudes a modelos ni se consumieron créditos mediante estas verificaciones. El estado de cuenta y las cuotas observadas no garantizan un límite de gasto externo.

## 7. Límites

La sesión autenticada, los permisos, el aislamiento y las garantías económicas reales de Codex siguen pendientes de verificación local y aprobación explícita. El ciclo DIRECTA implementado usa un adaptador cooperativo. Una futura integración debe comprobar el final del turno cuando se cancela y retener la plaza hasta entonces. Las entradas del lanzador se validaron en Cloud Linux. Su integración visual con el menú de Cinnamon en Linux Mint queda pendiente de comprobación en ese escritorio.

## 8. Criterios de aceptación

| Criterio | Estado |
|---|---|
| Cierre verificado de PR #2 y rama Fase 05 separada | Cumplido |
| Contratos y ciclo DIRECTA sintético | Cumplido |
| Denegación por identidad, cuota desconocida o vencida y permisos no reutilizables | Cumplido |
| Concurrencia, cancelación, plazo y errores del adaptador | Cumplido |
| Chat y actualización presupuestaria en navegador | Cumplido |
| Instalación, arranque y cierre del lanzador preservando datos | Cumplido en Cloud Linux |
| Integración visual en Cinnamon | No verificable en este entorno |
| Primera inferencia real | Pendiente de verificación local y autorización |

## 9. Control de versiones

- PR #2 verificado en `revisión histórica`; cierre `revisión histórica` e incorporación `revisión histórica`.
- Implementación en `phase-05-orchestrator`, abierta para revisión en el PR #3. Commits `revisión histórica` (orquestador), `revisión histórica` (Chat y presupuesto) y `revisión histórica` (lanzador).

## 10. Continuidad

Desde la raíz del repositorio, ejecutar `python3 -m core.launcher install` y abrir **Nexus Studio** desde el menú. Entrar a **Chat** y usar **Simular solicitud**. Para cerrar, elegir **Detener Nexus Studio**. `core.updates` mantiene las actualizaciones aprobadas en `main`. [HANDOVER.md](../HANDOVER.md) contiene el orden de lectura. [ROADMAP.md](../ROADMAP.md) registra Sites como alternativa futura y la verificación oficial de Codex como condición de la primera inferencia.
