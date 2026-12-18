# ADR-003 · Admisión interna para DIRECTA

**Estado:** implementada para el ciclo sintético. Integración real bloqueada.

El navegador solicita proveedor, modelo y texto. El trabajador posee la plaza de ejecución, lee evidencia actual del adaptador y verifica identidad, catálogo, capacidad, disponibilidad y presupuesto antes de invocar el adaptador. Una evaluación histórica carece de acceso al trabajador. Se optó por admisión y ejecución en el mismo flujo en vez de emitir tickets caducables. El plazo y la cancelación se comunican al adaptador. La plaza conserva su exclusividad hasta que el adaptador termina. Se mantienen hasta 32 resultados en memoria y el registro operativo omite prompts y respuestas.

## Preparación de Codex

Se revisaron la [referencia oficial de App Server de Codex v0.177.3](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/app-server/README.md) y los [esquemas oficiales](https://github.com/openai/codex/tree/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/v2) de `ThreadStartParams`, `TurnStartParams` y `TurnInterruptParams`. La interacción futura requiere un hilo efímero, una entrada de texto, correlacionar notificaciones del turno y confirmar cancelación con `turn/interrupt` y su estado final. El transporte actual es adecuado para consultas acotadas. Cierra el proceso tras recibir las respuestas RPC, por lo que una prueba futura necesitará mantener una sesión para las notificaciones y la verificación inmediata de la cuenta en ese mismo proceso.

Una política de solo lectura limita escrituras y no certifica ausencia de acceso a archivos, terminal o herramientas. Antes de habilitar una primera prueba real hay que validar un entorno sin acceso al proyecto, herramientas y plugins deshabilitados, y rechazo de cualquier solicitud de permisos. También hay que comprobar la compatibilidad del modelo, la sesión efectiva y la evidencia presupuestaria vigente. Una cuota observada o un saldo informado no garantizan el coste marginal ni un tope externo. Si el proveedor no permite comprobar Las restricciones económicas configuradas, la ruta real permanece bloqueada. La primera prueba requiere autorización explícita y se ejecutará únicamente en el host local.

En Fase 05.2 se mantiene esta decisión. Los contratos oficiales revisados no ofrecen una política demostrable de «solo texto sin herramientas ni acceso de lectura» que Nexus pueda verificar antes de invocar. El transporte persistente y el consumo de notificaciones de turno tampoco están implementados todavía. Por ello no se registra como preparado un adaptador de inferencia real. Chat expone solo los modelos reales observados en el catálogo, pero mantiene el envío deshabilitado; el test sintético opera por separado.

## Revisión Gateway (05.3)

La versión de desarrollo de App Server documenta aislamiento experimental, ausente del esquema generado por Codex en Cloud. La alternativa local reduce la dependencia de cuentas y créditos, pero exige verificar confinamiento y límites en el SO. Se conserva la admisión actual. Una futura ruta local debe proveer evidencia fresca de aislamiento y recursos a Budget Shield y reservar el mismo turno en DIRECTA. [Evaluación y evidencias](../reports/05.3%20-%20Nexus%20Gateway.md)
