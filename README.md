# Nexus Studio

Plataforma personal para configurar y coordinar agentes especializados. Reúne instrucciones, aportes y resultados para que una secuencia de trabajo pueda inspeccionarse. Chat conserva el modo individual. Nexus usa Python, SQLite e interfaz web local.

| Estado | Capacidad |
|---|---|
| Operativo | Catálogo local de agentes, cuentas, consumo, Budget Shield, diagnóstico, lanzador y actualizador Git |
| Simulado | Chat DIRECTA y misión de propuesta, crítica y síntesis, con aportes y cancelación |
| Condicionado | Identidad, catálogo y cuotas de Codex requieren una sesión oficial local compatible |
| Pendiente | Inferencia real, selección flexible de equipos, Council, herramientas y otros proveedores activos |

## Edición pública

Esta edición es una instantánea independiente del código estable, con historial nuevo y datos de ejemplo. El proyecto se ejecuta localmente; las credenciales, perfiles reales, bases de datos, cuotas, conversaciones y configuraciones privadas no se incluyen. La inferencia real sigue bloqueada hasta verificar permisos, aislamiento y presupuesto. Los informes conservan evidencia técnica histórica anonimizada, no referencias navegables al desarrollo privado.

## Ejecutar en Linux Mint

Desde la raíz del repositorio, con Python 3.12 y Git:

```sh
python3 -m core.launcher install
python3 -m core.launcher start
```

Abre Nexus desde el menú o en `http://127.0.0.1:8080`. Usa `python3 -m core.launcher stop` para detener la instancia administrada. Para arrancar manualmente usa `python3 -m web.server`. Por defecto los datos se guardan en `data/`, que Git excluye. `NEXUS_DATA_DIR` y `NEXUS_PORT` permiten un entorno independiente.

En un checkout limpio de `main`, `python3 -m core.updates status` muestra la revisión remota. `python3 -m core.updates apply <SHA-aprobado>` aplica por avance rápido el SHA completo aprobado que coincida con el `main` remoto. Reinicia Nexus al terminar.

## Probar

```sh
./scripts/qa.sh
NEXUS_CHROMIUM=/usr/bin/chromium ./scripts/qa.sh
```

La segunda variante exige Playwright para Python y un Chromium disponible. Node comprueba la sintaxis JavaScript cuando está instalado. El servidor no requiere estos componentes de QA. Las pruebas usan datos sintéticos.

## Recuperar contexto

Empieza por [AGENTS](AGENTS.md) y [HANDOVER](docs/HANDOVER.md). Consulta [PROJECT](docs/PROJECT.md) para requisitos, [ROADMAP](docs/ROADMAP.md) para prioridades, [ARCHITECTURE](docs/ARCHITECTURE.md) para contratos y [ADR](docs/decisions/) para decisiones. [CHANGELOG](CHANGELOG.md) y [los informes](docs/reports/) conservan el historial y sus evidencias.
