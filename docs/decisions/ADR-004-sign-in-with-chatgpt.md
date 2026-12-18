# ADR-004 · Separar conversación y herramientas en Nexus Connect

**Estado:** diseño condicionado a verificar la elegibilidad y el presupuesto de Sign in with ChatGPT.

La primera conversación real usaría Responses mediante una autorización emitida para Nexus si el programa admite el proyecto. El adaptador aportaría identidad efectiva, permisos, catálogo y evidencia de coste al orquestador DIRECTA y a Budget Shield. El adaptador actual de Codex conserva su propósito. Las futuras operaciones con herramientas se evaluarían por separado en App Server, con permisos explícitos, aislamiento del proceso y cancelación del turno.

Esta separación evita que una autorización de conversación conceda implícitamente herramientas locales y permite sustituir cualquiera de las vías. Se consideraron usar App Server para todo y usar un modelo local primero. La primera opción exige probar aislamiento incluso para una conversación. La segunda queda como respaldo y depende de los límites de recursos de Gateway. [ADR-003](ADR-003-direct-execution.md) · [Gateway](../reports/05.3%20-%20Nexus%20Gateway.md)

Antes de preparar código, verificar registro, licencia y distribución admitida, tipo de cliente y flujo oficial, consentimiento, modelos y cuotas de la cuenta. El límite debe impedir consumo de créditos adicionales o una transición a facturación API, incluso al agotarse una cuota o repetirse una solicitud. La futura operación inicial se limitará a texto, salida acotada y ausencia de herramientas o archivos. La revisión independiente y la autorización específica del propietario preceden la prueba local. [Informe Nexus Connect](../reports/05.4%20-%20Nexus%20Connect.md)
