# Nexus Foundation & Continuity 2.0

> Informe de desarrollo histórico adaptado para la edición pública. Se conservan conclusiones técnicas y evidencia sintética; se han omitido enlaces e identificadores del historial privado y detalles personales. Los números de PR históricos no corresponden al repositorio público.

## A. Resumen ejecutivo

El PR #10 coincidía con el HEAD revisado `revisión histórica`. GitHub confirmó que era fusionable. Tras la revisión y 81 pruebas con Chromium, se integró mediante `revisión histórica`. El PR de mantenimiento parte de ese merge.

La auditoría reprodujo la pérdida de una escritura del catálogo cuando dos altas leían el mismo estado. La base confirmó dos operaciones y solo conservó una. SQLite serializa ahora la lectura, validación y escritura dentro de una transacción. También se corrigieron el rechazo de texto Unicode válido por un límite HTTP insuficiente y las respuestas de lectura cuando falla SQLite.

## B. Git y GitHub

Se revisaron los PR #1–#10, ramas locales, remotas y worktrees. Se retiraron por push atómico ocho referencias remotas con cero commits exclusivos, PR fusionado y sin dependencia activa:

- `nexus-agent-lab`, `nexus-agentic-reorientation`, `phase-03-04-identity-budget`, `phase-05-orchestrator`.
- `phase-05-1-nexus-experience`, `phase-05-2-nexus-intelligence`, `phase-05-3-nexus-gateway`, `phase-05-4-nexus-connect`.

Se conservan `main`, `foundation-continuity-2` y `recovery-agent-core`. Esta última sigue siendo una referencia de la guía de prueba publicada en `main`. Se puede retirar al integrar la guía actualizada y confirmar que ningún proceso vigente depende de ella. Las ramas locales históricas y `work` siguen disponibles, sin commits exclusivos observados. El `main` local avanzó por fast-forward. El historial y la privacidad se conservaron.

## C. Arquitectura

El monolito conserva el grafo de dependencias. El dominio de agentes valida y transforma el catálogo dentro del contrato transaccional de persistencia. El mismo orquestador mantiene admisión de Budget Shield, cancelación y plaza única para DIRECTA y misiones. La interfaz solicita acciones y presenta resultados. El servidor sigue concentrando HTTP y diagnóstico. Extraer el diagnóstico se justifica si crece su contrato o recibe otros consumidores. El análisis AST de 30 módulos Python no encontró ciclos de importación internos.

## D. Limpieza

- Código modificado en `core/agent_core.py`, `core/storage.py`, `web/server.py`, `web/static/accounts.js`, `web/static/agents.js` y sus pruebas. Se retiraron etiquetas, un evento y ramas de presentación sin consumidores.
- Retiradas cuatro capturas `03-04-dashboard-*.png` sin referencias. Los originales se recuperan en el árbol de `revisión histórica`.
- Retiradas tres copias 05.2 de Chat, cuentas y ajustes. Se comprobó igualdad byte por byte y se redirigieron los enlaces a las copias 05.1 conservadas.
- Se mantienen Agent Lab, sus pruebas y lockfiles aislados. Permiten reproducir ADR-006. Se conservan los adaptadores futuros, las pruebas anteriores y el conjunto de capturas de Recovery.
- Se conservaron los informes históricos. Se retiraron las instrucciones operativas obsoletas del informe Recovery y se enlazó la guía vigente.

## E. Continuidad

AGENTS contiene inicio, cierre y ciclo de mantenimiento. README explica operación. PROJECT concentra requisitos. HANDOVER registra la referencia vigente, capacidades y deuda. ARCHITECTURE describe los contratos reales. ROADMAP prioriza los siguientes bloques. CHANGELOG conserva el historial. Se revisó vigencia de ADR-001 a ADR-007 y se conservó su razonamiento.

Se hizo un recorrido documental con AGENTS y HANDOVER como únicos puntos de partida, siguiendo sus enlaces al código. README y PROJECT resuelven propósito, estrategia, capacidades, simulación y arranque. ARCHITECTURE y los ADR resuelven organización y decisiones. AGENTS y ROADMAP resuelven restricciones, bloqueos y siguiente bloque. Queda pendiente la prueba externa con otro asistente sin contexto previo.

## F. Eficiencia

Siete archivos binarios menos y **1.409.305 bytes** retirados del árbol de trabajo. Git conserva los blobs históricos. La ejecución conserva sus dependencias. No se estimó ahorro de tokens, RAM ni rendimiento en Mint.

## G. Validación

| Comando o revisión | Resultado |
|---|---|
| `NEXUS_CHROMIUM=/usr/bin/chromium ./scripts/qa.sh` en el HEAD del PR #10 | 81 pruebas en 11,997 s y Chromium |
| `python3 -m unittest tests.test_agent_core tests.test_api_security -q` | 25 pruebas en 9,441 s |
| `NEXUS_CHROMIUM=/usr/bin/chromium ./scripts/qa.sh` en mantenimiento | 84 pruebas en 12,975 s, compilación Python, sintaxis JavaScript, API, seguridad, lanzador y Chromium |
| Chromium | Navegación, módulos estáticos, edición y creación, misión, cancelación, errores, Chat, cuentas, temas y móvil |
| `git diff --check` y revisión de enlaces | Sin errores en mantenimiento. En el diff previo del PR #10 se detectó una línea vacía final, retirada al depurar la guía histórica |
| Prueba del catálogo base en copia temporal | Confirmó la pérdida de una de dos altas sincronizadas |
| Control de continuidad | Sin enlaces locales no resueltos al comprobar los Markdown rastreados |

La entrega funcional previa fue comprobada en una instalación local de prueba. La regresión de mantenimiento se ejecutó en Cloud. No hubo medición equivalente en el entorno objetivo ni se generaron capturas nuevas.

## H. Seguridad

Se revisaron localhost, Host/Origin, admisión, cancelación, persistencia, permisos y ausencia de un ejecutor real. Se inspeccionaron nombres versionados y 260 blobs históricos de texto con patrones de tokens conocidos, claves privadas y correos no sintéticos. El barrido no encontró coincidencias y no equivale a detectar todos los formatos de secreto o contenido incrustado en binarios. Ninguna prueba usó credenciales, inferencia, créditos o servicios de pago.

## I. Matriz de aceptación

| Objetivo | Estado |
|---|---|
| Consolidar el HEAD autorizado del PR #10 y conservar la historia | Cumplido |
| Auditar y retirar ramas elegibles | Cumplido |
| Retirar `recovery-agent-core` | Pendiente por referencia de prueba todavía publicada en `main` |
| Corregir concurrencia del catálogo y entradas válidas | Cumplido |
| Mantener presupuesto, seguridad y ejecución única | Cumplido en código y regresión |
| Limpiar activos y preservar experimentos reproducibles | Cumplido |
| Continuidad versionada y recorrido documental | Cumplido |
| Revisión externa por otro asistente y regresión en Mint | Pendiente |
| Rendimiento de la entrega en Mint con 4 GB | No verificable en Cloud |

## J. Control de versiones

Base `revisión histórica`, PR #10 integrado. Rama `foundation-continuity-2`. Para la revisión de mantenimiento y su HEAD consulta los PR de esa rama o ejecuta `gh pr view foundation-continuity-2 --json url,state,headRefOid`. La integración de mantenimiento requiere revisión independiente y autorización.

## K. Transferencia universal

Usa el [mensaje de reanudación en HANDOVER](../HANDOVER.md#mensaje-de-reanudación) con la URL del repositorio privado.

## L. Próximo paso

Revisar el PR de mantenimiento y validar arranque y actualización en Mint. Después de integrarlo y obtener autorización, implementar **un agente especializado sintético** mediante el orquestador existente, manteniendo el flujo de tres roles. Nexus Connect sigue condicionado y requiere autorización separada.
