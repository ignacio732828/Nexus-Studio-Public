# Nexus Agent Lab

## Resultado y decisión

Los PR #6, #7 y #8 se integraron en orden tras comprobar sus HEAD y la regresión previa. La demostración aislada ejecuta propuesta, crítica y síntesis con tres motores. Recomendación provisional: coordinación secuencial mínima para este flujo; los frameworks no demostraron reducir su complejidad aquí. No se incorpora dependencia estructural. Revisar la decisión cuando existan flujos con ramificaciones, persistencia y recuperación reales.

## Comparación observada en Cloud

| Motor | Dependencias fijadas (total en entorno) | Tiempo de proceso | Ejecución incluyendo imports | Pico RSS |
|---|---:|---:|---:|---:|
| Nativo | 0 | 0,065 s | 0,0005 s | 13.312 KiB |
| LangGraph 1.3.3 | 38 | 0,803 s | 0,651 s | 64.392 KiB |
| PydanticAI Slim 2.81.0 | 17 | 0,881 s | 0,740 s | no medible por separado con el contador acumulativo |

Una medición por motor, host Cloud; no extrapolar a Mint de 4 GB. El proceso incluye arranque de Python y la ejecución incluye imports iniciales, no un benchmark en caliente. El archivo común suma unas 99 líneas incluyendo los tres adaptadores y controles; la comparación aislada de líneas no es comparable pues comparten infraestructura. LangGraph añade grafos y estado explícito; PydanticAI modela agentes y adaptadores tipados, pero requiere un bucle externo para esta secuencia. Ambos se sustituyen desde el selector experimental, manteniendo política y roles comunes. No se midieron vulnerabilidades, latencia de proveedores ni rendimiento real.

## Seguridad y límites

Cada paso comprueba identidad, cuota sintética y configuración a través de `core.orchestrator.check_policy`, que utiliza Budget Shield. La simulación usa exclusivamente `SyntheticProvider` y no recibe adaptadores reales. La autorización local es un interruptor experimental, no un permiso reutilizable para inferencia. Cancelación es local y cooperativa entre pasos; no se demuestra cancelación remota, aislamiento de procesos ni coordinación con la plaza global del servidor. Las cuotas y proveedores fixture no representan cuentas ni presupuestos reales.

Nexus Connect continúa independiente. La revisión externa aportada indica que SIWC contempla proyectos personales locales y controles por aplicación; la licencia no comercial del DevKit permite fines personales no comerciales bajo sus términos, sin acreditar por sí sola elegibilidad de cuenta, permisos o límites efectivos. Mantener pendiente su validación específica. No se invocaron modelos ni se usaron credenciales.

## Pruebas y continuidad

`python3 -m unittest tests.test_agent_lab -v` pasó 3 pruebas. `python -m experiments.agent_lab.verify_engines <motor>` pasó para native, langgraph y pydantic con entornos aislados, verificando roles, trazabilidad, límite, denegación, presupuesto, cancelación y error. `scripts/qa.sh` incluye la regresión general. Las listas fijadas se guardan en `experiments/agent_lab/`; instrucciones en su README. No se agregaron dependencias permanentes ni se modificó la interfaz.

Criterios: consolidación y demostración sintética cumplidas; comparación focalizada cumplida con límites indicados; inferencia real y conexión de proveedores pendientes. La siguiente entrega requiere revisión independiente y autorización separada.

La regresión de esta rama ejecutó `./scripts/qa.sh`: 68 pruebas aprobadas en 9,181 s, compilación Python y sintaxis JavaScript correctas; navegador omitido en esta ejecución porque la interfaz no cambió. Antes de consolidar, QA con Chromium pasó 65 pruebas y navegador. Cambios: `experiments/agent_lab/`, `tests/test_agent_lab.py`, arquitectura, hoja de ruta, handover, changelog, ADR-006 y este informe. No se retiraron archivos ni se midió consumo de tokens o créditos. Decisión: [ADR-006](../decisions/ADR-006-agent-lab.md).
