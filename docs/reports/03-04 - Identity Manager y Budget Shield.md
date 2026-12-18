# Nexus Studio · Fases 03 y 04

> Informe de desarrollo histórico adaptado para la edición pública. Se conservan conclusiones técnicas y evidencia sintética; se han omitido enlaces e identificadores del historial privado y detalles personales. Los números de PR históricos no corresponden al repositorio público.

## I. Resumen ejecutivo

Se incorporó la PR #1 a `main` después de verificar su suite. Desde `main` actualizado se creó `phase-03-04-identity-budget`. La rama añade perfiles verificables por proveedor, adaptador Codex oficial, contratos para adaptadores futuros, Budget Shield con decisiones preventivas registradas y una utilidad de actualización local explícita. No hay ejecución de modelos habilitada.

## II. Implementación y capacidades

- Los perfiles SQLite existentes se conservan mediante migraciones aditivas. Cada perfil dispone de ID estable, proveedor, identidad externa, estado, fecha de verificación, capacidades, modelos y estado de sesión. Crear, renombrar, seleccionar y archivar no expone credenciales. Archivar conserva snapshots y auditoría.
- La CLI `core.accounts` consume el mismo servicio de identidad y SQLite de la API: lista estado verificado, permite operaciones de perfil y expone únicamente el identificador público. `core.budget status` muestra snapshots existentes sin contactar al proveedor; `refresh` verifica la cuenta activa por el adaptador común.
- `core.settings show|budget` lee y modifica la misma configuración que la API y reutiliza los validadores de tipos, rangos y umbrales ascendentes.
- `CodexAdapter` habla el protocolo oficial Codex App Server usando `account/read`, `model/list`, `account/rateLimits/read` y `account/logout`. El login invoca `codex login` y deja la autenticación a la CLI oficial. Los adaptadores Google Gemini y local están declarados pero no activos.
- Una lectura solo queda verificada si el proveedor entrega identidad externa y cuenta. Cambios de identidad no reatribuyen el perfil. Codex CLI usa una sola sesión predeterminada. Nexus muestra ese alcance como sesión compartida y no afirma aislamiento multicuentas.
- Budget Shield conserva snapshots y decisiones. La autorización valida perfil activo/verificado, vínculo de identidad, proveedor disponible en la lectura, antigüedad, cuotas, restricción de gasto, reserva, modo de seguridad y tipo de operación. Las cuotas desconocidas, caducadas o de otra identidad se deniegan.
- Los cuatro modos son `NORMAL` por debajo del aviso, `OPTIMIZADO` desde aviso, `ECONOMICO` desde el umbral económico y limitado a operaciones breves/lecturas de catálogo, y `PAUSA PREVENTIVA` al faltar evidencia, invadir la reserva o alcanzarse el umbral de pausa. `NORMAL` y `OPTIMIZADO` aceptan las clases de operación reconocidas, siempre sujetos a identidad, disponibilidad y frescura. Estos son resultados de política, no ejecuciones. Reserva, umbrales y frescura se configuran en `data/settings.json` o en Configuración dentro de límites validados.
- Las decisiones pueden mostrar requisitos de política cumplidos, pero `EXECUTION_ENABLED` sigue en `False`; la capa de admisión no permite llamadas a modelos. No se generaron solicitudes de modelo.
- `python3 -m core.updates status` consulta rama/revisión y cambios. `python3 -m core.updates apply <SHA_COMPLETO>` solo acepta `main` limpio y la revisión exacta publicada por `origin/main`, aplica fast-forward y no ejecuta el código ni reinicia el servidor. Se probó preservación de configuración ignorada.
- Inicio local: `python3 -m core.accounts init`; después `python3 -m web.server` y abrir `http://127.0.0.1:8080`. Perfiles y configuración se guardan en `data/` o en `NEXUS_DATA_DIR` si se establece.
- Live Reload funciona solo con `NEXUS_DEV=1`.

## III. Decisiones de arquitectura

Python estándar, SQLite y UI nativa mantienen la carga baja. El adaptador Codex usa el App Server que instala el proveedor, sin leer ni copiar sus credenciales. Gemini queda pendiente porque API y suscripciones de consumidor tienen condiciones separadas, y no se dispone aquí de credenciales de proyecto. No se solicita ni guarda una API key. La imposibilidad de aislar múltiples perfiles en el Codex CLI estándar se comunica explícitamente en el panel.

## IV. Registro de archivos

- Nuevos `providers/base.py`, `providers/codex.py`, `core/identity.py` y `core/updates.py`; `providers/codex_monitor.py` se conserva como entrada compatible hacia Budget Shield común.
- CLI de perfiles centralizada en `core/accounts.py`; persistencia y migraciones en `core/storage.py`.
- Migraciones y funciones para perfiles, sesiones observadas, snapshots e historial en `core/storage.py`.
- Evaluación, configuración segura e interfaz de API en `core/budget.py`, `core/settings.py` y `web/server.py`.
- Panel de proveedores/perfiles/consumo/configuración en `web/static/index.html`, `style.css` y `app.js`.
- Cobertura ampliada en `tests/test_core.py`, `tests/test_api_security.py`, `tests/test_identity_budget.py` y `tests/test_updates.py`.
- Estado verificado del producto en `docs/PROJECT.md`, protocolo e informes en `AGENTS.md`, y cuatro capturas sintéticas adjuntas a este informe.

## V. Pruebas y evidencias

Comandos ejecutados:

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q core providers web tests
git diff --check
```

Pasaron 40 pruebas: migración no destructiva, CLI/API compartiendo perfiles y configuración, selección/archivo, errores y discrepancias de identidad, permisos privados de SQLite, adaptador Codex sintético, autenticación ausente, cuotas parciales y malformadas, antigüedad, reserva y umbrales, modos, API host/origin, bloqueo de generación, consulta concurrente al proveedor, cierre de proceso de login, concurrencia de primer arranque, saldo ilimitado y pausa cuando el perfil no está verificado, además de actualización fast-forward con datos locales preservados.

Chromium headless probó crear/renombrar/seleccionar/archivar perfil, error de autenticación, cuotas conocidas/desconocidas, error de proveedor, navegación, guardar/restaurar ajustes, temas claro/oscuro y vista móvil de 390 px sin desbordamiento horizontal. No hubo excepciones JavaScript. Los dos HTTP 503 fueron respuestas sintéticas de error esperadas. Las capturas usan perfiles y consumos sintéticos, no una cuenta personal.

## VI. Seguridad y presupuesto

No se guardan API keys, tokens ni contraseñas. El inicio de sesión Codex delega en el flujo oficial de CLI. Gasto adicional, recarga/canje automático, desactivar el modo local y elevar concurrencia quedan forzados a valores seguros. No hubo llamadas de inferencia ni gastos verificables.

La verificación real de Codex no pudo completarse en Cloud. `codex login status` informó una sesión ChatGPT, pero el App Server no inicia porque el entorno rechaza escrituras en su base SQLite local (`Read-only file system`). No se accedió directamente al archivo ni se elevó el permiso. Esto bloquea verificación de identidad, modelo/cuotas reales y una prueba de desconexión autenticada.

La referencia objetivo es Codex CLI 0.177.3. El binario disponible en Cloud informó `0.172.0-alpha.2`, por lo que la lectura autenticada queda pendiente de validación local. Los contratos se contrastaron solo con esquemas oficiales versionados `rust-v0.177.3`: [solicitudes App Server](https://raw.githubusercontent.com/openai/codex/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/ClientRequest.json), [identidad](https://raw.githubusercontent.com/openai/codex/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/v2/GetAccountResponse.json), [modelos](https://raw.githubusercontent.com/openai/codex/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/v2/ModelListResponse.json) y [cuotas](https://raw.githubusercontent.com/openai/codex/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/v2/GetAccountRateLimitsResponse.json). La página de documentación de desarrolladores no se pudo cargar desde Cloud; se consultaron los esquemas oficiales versionados.

## VII. Límites y riesgos pendientes

- El almacenamiento oficial de sesión Codex es global al CLI. Nexus no ofrece aislamiento de credenciales por perfil y evita vincular dos perfiles al mismo usuario.
- No verifiqué el OAuth de Google ni acceso de Gemini. La tarjeta permanece pendiente.
- La fecha de renovación se muestra solo si el proveedor la comunica. La reserva se calcula sobre cuota restante observada, no promete limitar cobros que un proveedor externo gestione fuera de Nexus.
- Historial presupuestario conserva hasta 500 snapshots por perfil y 2000 decisiones para limitar el crecimiento local.
- `EXECUTION_ENABLED=False` no se cambia en estas fases. Chat, Work, Code, Agents y herramientas permanecen sin ejecución.
- El login real requiere que Codex CLI pueda abrir su flujo de autenticación en la instalación Linux local y luego se pulse Verificar identidad.

## VIII. Matriz de aceptación

| Criterio | Estado | Evidencia |
|---|---|---|
| Migrar y conservar perfiles existentes | Cumplido | Test de esquema previo y perfil conservado |
| CRUD seguro, ID único y selección persistente | Cumplido | Tests sintéticos y flujo Chromium |
| CLI/API comparten perfiles y ajustes validados | Cumplido | Tests de persistencia cruzada entre CLI y API |
| Verificar cuenta/proveedor y detectar error o expiración | Parcial | Contrato y pruebas sintéticas. App Server bloqueado por FS Cloud |
| Login/logout oficial Codex | Parcial | CLI/App Server implementados. Flujo real requiere permisos del host local |
| Catálogo de modelos/capacidades Codex | Parcial | Consumo del método oficial y persistencia implementados. Sin sesión real no observado |
| Google/Gemini y endpoint local | Parcial | Adaptadores reconocidos explícitamente como pendientes |
| Historial, ventana, saldo, antigüedad, reserva, decisiones | Cumplido | Snapshots SQLite y tests con datos sintéticos |
| Denegación ante identidad/cuota desconocida o vencida | Cumplido | Tests del servicio y endpoint HTTP |
| Bloquear generación de modelos | Cumplido | `EXECUTION_ENABLED=False`, lease denegado y sin ruta de generación |
| Tema, responsive, navegación, estados de error | Cumplido | Chromium headless y capturas adjuntas |
| Actualización controlada preservando datos | Cumplido | Test git local con fast-forward y archivo ignorado |
| Verificación autenticada en la máquina de usuario | No verificable | Codex App Server no puede escribir su estado SQLite de solo lectura en Cloud |

## IX. Versiones

- PR #1 Fase 02 incorporado en `main` como `revisión histórica` después de 7 pruebas, compilación y diff check satisfactorios.
- Nueva rama `phase-03-04-identity-budget`, creada desde ese `main`.
- Commit `revisión histórica` — Fase 03: adaptadores oficiales y administración de identidad.
- Commit `revisión histórica` — Fase 04: Budget Shield, controles y actualizaciones locales.
- Commit `revisión histórica` — Fase 04: acceso CLI a la configuración presupuestaria compartida y validada.
- PR #2 para revisión: Fases 03–04: Identity Manager y Budget Shield. Permanece abierto y no se ha fusionado.

## X. Continuidad

En una instalación Linux con Codex CLI y su sesión oficial disponible, ejecutar Nexus, elegir perfil Codex, iniciar sesión si hace falta y verificar identidad. No se debe habilitar ejecución de modelos hasta que una fase futura implemente y valide el ejecutor bajo la capa de admisión.
