# Nexus Studio · Fase 01 · Auditoría técnica y arquitectónica

> Informe de desarrollo histórico adaptado para la edición pública. Se conservan conclusiones técnicas y evidencia sintética; se han omitido enlaces e identificadores del historial privado y detalles personales. Los números de PR históricos no corresponden al repositorio público.

**Fecha:** 14 de diciembre de 2026 · **Versión del proyecto:** 0.1.0 · **Revisión auditada:** `revisión histórica`

## Índice

1. [Diagnóstico y componentes verificados](#diagnóstico-y-componentes-verificados)
2. [Defectos y riesgos por gravedad](#defectos-y-riesgos-por-gravedad)
3. [Arquitectura y estructura modular recomendadas](#arquitectura-y-estructura-modular-recomendadas)
4. [Hoja de ruta y criterios de aceptación](#hoja-de-ruta-y-criterios-de-aceptación)
5. [Estrategia de pruebas y seguridad](#estrategia-de-pruebas-y-seguridad)
6. [Decisiones pendientes y recomendación](#decisiones-pendientes-y-recomendación)

## Diagnóstico y componentes verificados

**Nexus Studio tiene una base local ligera que conviene consolidar de forma incremental.** El repositorio contiene un panel web, un registro de perfiles, preferencias persistentes y una consulta de cuotas de Codex. La prioridad es corregir el contrato de cuotas y separar el acceso a datos, el transporte de Codex y la política presupuestaria. Cualquier ejecución de modelos desde Nexus debe quedar detrás de un control efectivo de identidad y presupuesto.

Se revisaron íntegramente [AGENTS.md](../../AGENTS.md) y [docs/PROJECT.md](../PROJECT.md), así como los archivos versionados del commit `revisión histórica`. El árbol de trabajo terminó limpio. La revisión usó datos sintéticos en memoria y documentación pública. Quedaron pendientes la prueba en navegador, el arranque de extremo a extremo y la consulta autenticada de cuotas. El entorno de auditoría carecía de Node para la comprobación sintáctica de JavaScript. Durante la auditoría no se crearon ni modificaron archivos, no se ejecutaron solicitudes a modelos y no se accedió a credenciales. La evaluación de rendimiento quedó pendiente de medición en el equipo objetivo.

| Componente | Evidencia | Alcance |
|---|---|---|
| **Servidor web local** | Ocho comprobaciones en memoria cubrieron la página principal, la huella de estáticos, la ruta inexistente, los rechazos por `Host` y `Origin`, el estado con datos sintéticos y dos respuestas de error. El código configura `127.0.0.1:8080`, una lista explícita de estáticos y encabezados de protección. | Manejador verificado. Arranque por socket y comportamiento real del navegador pendientes. [Servidor](../../web/server.py#L59) |
| **Registro de perfiles** | Se ejecutó el esquema con SQLite en memoria y se confirmó la unicidad por proveedor y nombre y el estado inicial `pending`. La CLI crea y lista registros. El servidor lee la tabla en modo de solo lectura. | Persistencia de registros verificada con datos sintéticos. Autenticación, elegibilidad y asociación de cuotas a perfiles pendientes. [Identidad](../../core/accounts.py#L20) |
| **Preferencias y panel** | El código implementa tema claro y oscuro, cambio por HTTP, persistencia mediante reemplazo de JSON y diseño adaptable. La lista de cuentas usa `textContent`. | Implementación revisada. Persistencia tras reinicio y presentación visual pendientes de prueba. [Configuración](../../core/settings.py#L39), [tema HTTP](../../web/server.py#L40), [cliente](../../web/static/app.js#L20) |
| **Monitor Codex y Budget Shield** | El monitor inicia el protocolo por `stdio` y solicita `account/rateLimits/read`. Con datos sintéticos se confirmaron las transiciones en 60, 80 y 90 %, la pausa cuando falta el permiso ordinario y el fallo ante una ventana nula. | RPC documentado y evaluación local verificada. Respuesta autenticada y bloqueo de ejecuciones pendientes. [Monitor](../../providers/codex_monitor.py#L32), [evaluador](../../core/budget.py#L25), [protocolo oficial](https://learn.chatgpt.com/docs/app-server) |
| **Live Reload** | El servidor calcula la huella de HTML, CSS y JS. El cliente consulta cada dos segundos y solicita una recarga cuando cambia la huella. | Endpoint verificado en memoria. Recarga en navegador, reinicio del backend y vista previa de proyectos pendientes. [Servidor](../../web/server.py#L102), [cliente](../../web/static/app.js#L99) |

La sintaxis de los cinco archivos Python se verificó sin generar bytecode. El código de producción usa la biblioteca estándar de Python y un binario externo de Codex. Chat, Work, Code, Agents, Memory y Builder aparecen como tarjetas informativas. El editor, la terminal, la orquestación y la recuperación siguen planificados. [Panel de módulos](../../web/static/index.html#L77)

## Defectos y riesgos por gravedad

| Gravedad | Hallazgo e impacto |
|---|---|
| **Crítica para habilitar ejecución** | **Budget Shield es informativo.** Los umbrales están duplicados entre código y configuración. Las preferencias de gasto y concurrencia carecen de un punto de aplicación. La pausa actual es un estado mostrado por el evaluador. Antes de incorporar cualquier ejecución de modelos, todas las entradas deben atravesar el mismo control de admisión, incluida la ejecución desde Code y Agents. [Evaluador](../../core/budget.py#L39), [configuración](../../core/settings.py#L19) |
| **Alta** | **Un resultado permitido por el esquema puede producir un `503`.** El evaluador exige dos ventanas y un saldo decimal. Se reprodujo el error con `secondary: null`. Codex 0.177.3 también admite ventanas o créditos ausentes, y saldo nulo. El panel pierde la información parcial y etiqueta las ventanas con duraciones fijas. Conviene representar cada dato disponible y conservar la pausa automática cuando falte evidencia para autorizar consumo. [Evaluador](../../core/budget.py#L25), [panel](../../web/static/index.html#L62), [esquema oficial 0.177.3](https://raw.githubusercontent.com/openai/codex/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/v2/GetAccountRateLimitsResponse.json) |
| **Alta** | **La cuota queda desvinculada del perfil.** El endpoint carece de selector de perfil y el monitor consulta el contexto con que arranca Codex. El panel presenta el saldo y los porcentajes junto a los perfiles registrados sin identificar la cuenta de origen. Usar ese resultado para seleccionar una cuenta o autorizar una tarea podría atribuir el consumo al perfil equivocado. [Endpoint](../../web/server.py#L158), [monitor](../../providers/codex_monitor.py#L5) |
| **Alta** | **La consulta de cuotas tiene concurrencia sin límite de aplicación.** Cada petición puede ocupar un hilo e iniciar Python y Codex durante la consulta. Deshabilitar el botón solo limita una pestaña. La gestión del ciclo de vida está repartida entre dos procesos y falta verificar la limpieza del hijo de Codex al cancelar o agotar el tiempo del proceso exterior. En el equipo de 4 GB, conviene eliminar el proceso Python intermedio, limitar consultas y medir la recuperación de recursos. [Lanzador](../../core/budget.py#L9), [cierre del monitor](../../providers/codex_monitor.py#L63), [servidor concurrente](../../web/server.py#L179) |
| **Media** | **Un arranque limpio puede mostrar el estado como indisponible.** El servidor inicializa preferencias, mientras que la CLI crea la tabla de perfiles. Si falta la base o la tabla, `/api/state` devuelve `503` y también se pierde la lectura del tema en el cliente. Un cuerpo de tema sin el campo requerido devuelve el mismo `503`. Faltan un arranque reproducible y errores HTTP que distingan entradas inválidas de fallos de almacenamiento. [Estado HTTP](../../web/server.py#L108), [esquema SQLite](../../core/accounts.py#L20) |
| **Media** | **Persistencia y diagnóstico frágiles.** El JSON se carga sin validar ni migrar. La escritura del tema hace lectura, modificación y reemplazo desde el manejador HTTP, y la inicialización usa un temporal de nombre fijo. La CLI de perfiles carece de la `umask` restrictiva que aplica el servidor al arrancar. Faltan copias restaurables, diagnóstico local redactado y una única responsabilidad para lectura y escritura de preferencias. [Configuración](../../core/settings.py#L39), [servidor](../../web/server.py#L40), [CLI de perfiles](../../core/accounts.py#L20) |
| **Baja** | **El sondeo de desarrollo está siempre activo.** Cada pestaña solicita una huella y cada solicitud vuelve a leer tres archivos. Es razonable para el prototipo. Al crecer el panel, conviene activarlo solo en desarrollo y recalcular la huella cuando cambien los archivos. La recarga completa también pierde el estado transitorio del panel. [Huella](../../web/server.py#L102), [sondeo](../../web/static/app.js#L99) |

La interfaz actual cuenta con defensas útiles para un servidor local, incluidos `Host` permitido, `Origin` en POST, límite de cuerpo, CSP y rutas estáticas explícitas. Antes de incorporar archivos, herramientas o terminal, la autorización debe pasar a una capa específica de aplicación. El servicio debe seguir ligado a loopback. Python documenta que `http.server` ofrece comprobaciones básicas de seguridad. [Servidor local](../../web/server.py#L17), [documentación de Python](https://docs.python.org/3.12/library/http.server.html)

## Arquitectura y estructura modular recomendadas

Mantener **un monolito modular local en Python**, con HTML, CSS y JavaScript nativos, SQLite y un proceso supervisado del proveedor cuando sea necesario. La cola puede vivir inicialmente en el mismo backend, con una sola tarea de IA activa y capacidad de espera limitada. Medir RAM, latencia y procesos en el equipo objetivo antes de incorporar dependencias o procesos residentes adicionales.

**Flujo de ejecución propuesto**

```text
Selección de perfil y modelo
        ↓
Verificación de identidad, capacidad, permisos y presupuesto
        ↓
Ejecución supervisada
        ↓
Registro local
```

| Módulo | Responsabilidad propuesta |
|---|---|
| `web/` | Interfaz y API local. Validar HTTP y delegar en servicios. `web/static/` conserva el panel y sus recursos. |
| `core/accounts.py`, `core/settings.py`, `core/budget.py` | Servicios de identidad, preferencias y política. Una fuente validada de umbrales y motivos explícitos para cada decisión. |
| `providers/` | Adaptador Codex con transporte y gestión del proceso. Devolver datos tipados y declarar capacidades por proveedor, perfil y modelo. Mantener la CLI como presentación del mismo adaptador. |
| `storage/` | Acceso SQLite compartido por web y CLI, migraciones y copias recuperables. Mantener preferencias JSON con validación y un escritor común. Añadir sesiones, proyectos y memoria cuando sus flujos existan. |
| `core/orchestrator.py`, `core/security.py` | Al incorporar ejecución, resolver perfil y modelo, autorizar herramientas, verificar presupuesto y vigencia, admitir una tarea y registrar su resultado. |
| `developer/`, `builder/` | Incorporar el acceso acotado a proyectos, editor, terminal y vista previa. Builder trabaja en un entorno Git aislado y requiere aprobación antes de aplicar cambios. |

Cada lectura de cuota debe conservar el perfil verificado, el límite al que pertenece, su fecha de observación y el motivo si algún dato está indisponible. Cuota incluida, saldo de créditos y permiso de gasto deben tener campos separados. Un dato vencido o un permiso indeterminado debe detener nuevas ejecuciones automáticas. El respaldo entre proveedores requiere elegibilidad comprobada, autorización para compartir el contexto y respeto de los límites de cada servicio. La selección inteligente puede comenzar con reglas deterministas y permitir selección manual.

Para **Nexus Chat y Nexus Work**, diseñar historial, proyectos y herramientas como capacidades propias de Nexus. Habilitar cada operación de IA únicamente en integraciones oficiales compatibles con el perfil. OpenAI documenta una modalidad preliminar de Sign in with ChatGPT con restricciones de estado y herramientas. La facturación de la API de OpenAI es independiente de ChatGPT Plus. Gemini API publica sus propios niveles y requisitos por proyecto. La elegibilidad concreta de los perfiles previstos sigue pendiente de verificación. [Límites de Sign in with ChatGPT](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations), [facturación de OpenAI](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus), [facturación de Gemini API](https://aistudio.google.com/docs/billing)

## Hoja de ruta y criterios de aceptación

| Fase | Alcance y criterio de aceptación |
|---|---|
| **02 · Consolidación** | Un solo acceso a perfiles y preferencias, arranque documentado desde un checkout limpio y panel útil con una base vacía. Separar transporte Codex y evaluación. Respuestas parciales válidas muestran los datos disponibles y el estado desconocido. Pruebas sin red cubren contratos, errores, CLI y rutas. Validar Live Reload en navegador con cambios desde Linux. |
| **03 · Identidad y proveedores** | Autenticación oficial y selección explícita de perfiles. Verificar aislamiento, expiración y desconexión con sesiones de prueba autorizadas. El perfil elegido se vincula a la sesión, el catálogo y la cuota. Una discrepancia de identidad invalida el resultado. |
| **04–05 · Presupuesto y orquestación** | Una puerta obligatoria para todas las ejecuciones, una tarea de IA activa por defecto y cola acotada. Probar bloqueo ante cuota desconocida, vencida o insuficiente, perfil incorrecto y ruta de pago sin autorización. Verificar cancelaciones, respuestas ambiguas y ausencia de reintentos duplicados. |
| **06–08 · Chat, Memory, Work, Code y Agents** | Chat conserva historial entre reinicios. Work conserva proyectos y entregables. Code recupera sesiones y ejecuta pruebas bajo permisos explícitos. Agents comparte solo el contexto autorizado y respeta el límite de concurrencia. Cada función visible se habilita según las capacidades verificadas del adaptador y perfil. |
| **09–10 · Developer y Builder** | El editor y Linux operan sobre el mismo proyecto y detectan conflictos. Terminal y vista previa quedan limitadas a proyectos autorizados. Un cambio a Nexus pasa por entorno Git aislado, pruebas, revisión, vista previa, aprobación y restauración demostrada. |
| **11–12 · Diseño y validación integral** | Verificar tema, navegación, accesibilidad y estados degradados. Medir arranque, RSS en reposo y bajo carga, latencia, actividad de disco y cierre de procesos en el equipo de 4 GB. Validar una restauración completa a partir de una copia. |

## Estrategia de pruebas y seguridad

- **Pruebas rutinarias sin red ni credenciales.** Usar `unittest`, SQLite en memoria y respuestas sintéticas basadas en el esquema de Codex 0.177.3. Cubrir ventanas nulas, saldos desconocidos, divergencia de perfil, timeout, cancelación y liberación de procesos. Reservar la verificación con proveedor real para una prueba explícitamente autorizada. [Esquema oficial de Codex 0.177.3](https://raw.githubusercontent.com/openai/codex/rust-v0.177.3/codex-rs/app-server-protocol/schema/json/v2/GetAccountRateLimitsResponse.json)
- **Pruebas de integración local.** En un directorio aislado, comprobar arranque limpio, migración y persistencia tras reinicio. En navegador, verificar tema, estados degradados y recarga de estáticos. Probar solicitudes simultáneas y confirmar que la consulta, la ejecución y la espera tienen límites.
- **Verificación antes de habilitar herramientas.** Confirmar permisos locales de archivos, separación entre perfiles, redacción de registros y autorización de cada operación sensible. Probar que una tarea cancelada libera sus procesos y que se puede restaurar una copia excluyendo credenciales. Mantener la protección presupuestaria y las aprobaciones fuera de las operaciones que un agente puede modificar por sí mismo.

## Decisiones pendientes y recomendación

Quedan por resolver el mecanismo oficial de aislamiento por perfil en cada proveedor, las capacidades y condiciones de coste confirmadas para Chat y Work, los límites de vigencia y concurrencia y la retención de historial, memoria y copias. Para Codex, fijar el esquema a la versión soportada y verificar la autenticación con el mecanismo que corresponda al entorno local. [Documentación de autenticación de Codex](https://learn.chatgpt.com/docs/app-server#auth-endpoints)

**Recomendación para la Fase 02.** Limitarla al arranque local, la persistencia compartida, el contrato de cuotas y las pruebas de regresión. Su entrega debe demostrar que el panel funciona desde un estado vacío, conserva preferencias tras reinicio, distingue cuotas parciales de fallos de proveedor y recarga estáticos en navegador. La habilitación de ejecuciones queda condicionada a las fases de identidad y presupuesto. La auditoría detectó y documentó los defectos de este informe. Su corrección queda pendiente de la fase que corresponda y de autorización.
