# Protocolo de ingeniería de Nexus Studio

Nexus Studio es una plataforma personal para coordinar agentes especializados. El chat individual es una modalidad secundaria. El propietario define objetivos, alcance y autorizaciones económicas. Dentro de ese alcance, decide, implementa, verifica y publica los cambios con autonomía. Escala bloqueos concretos, cambios de alcance y operaciones irreversibles. La visión y la hoja de ruta no autorizan nuevas fases.

## Inicio obligatorio

1. Lee este archivo y [HANDOVER](docs/HANDOVER.md).
2. Consulta `git status --short --branch`, las ramas, el HEAD y los PR pertinentes. Comprueba la base remota antes de integrar o retirar referencias.
3. Identifica y preserva cambios locales, archivos sin seguimiento, ramas con trabajo recuperable y datos del usuario.
4. Confirma el alcance autorizado, riesgos y criterios de aceptación. Lee solo los documentos especializados y el código necesarios para la tarea.

## Diseño y desarrollo

- Mantén un monolito modular ligero con responsabilidad definida, alta cohesión, bajo acoplamiento y contratos explícitos y sustituibles. Divide un componente cuando exista una responsabilidad separable y un beneficio comprobable. La interfaz presenta estados y solicita acciones. Dominio, identidad y presupuesto gobiernan las decisiones.
- Decide en este orden: reutilizar, adaptar, construir. Evalúa licencia, mantenimiento, pruebas, coste, recursos y facilidad de sustitución. Conserva la independencia tecnológica y la compatibilidad con Linux Mint, Python 3.12 y equipos de 4 GB. Justifica cualquier cambio estructural con evidencia.
- Mantén cambios pequeños y verificables. Inspecciona primero el módulo afectado y sus contratos. Evita releer el repositorio, repetir auditorías y añadir complejidad sin beneficio. Registra fuera de alcance en [ROADMAP](docs/ROADMAP.md).
- Usa lenguaje cotidiano, una acción principal por contexto y opciones técnicas secundarias. Señala simulación y límites. Comprueba teclado y móvil cuando cambie la interfaz. Los sonidos deben ser opcionales y tener alternativa visual.
- Usa el menor número de agentes y operaciones suficiente. Los flujos empiezan de forma secuencial, con límites de llamadas, tiempo y presupuesto. Los proveedores deben poder sustituirse a través de contratos neutrales.

## Seguridad y presupuesto

- Mantén localhost, una sola ejecución concurrente, controles de identidad y Budget Shield. Ante identidad, datos de presupuesto, permisos o frescura desconocidos, deniega preventivamente. Una evaluación de política nunca concede permiso de ejecución.
- Mantén la inferencia real deshabilitada hasta que exista autorización específica, se verifique el proveedor y se comprueben aislamiento, permisos y coste. Usa fixtures sintéticos en pruebas. No autorices gastos, compras, recargas, canjes ni rotación de cuentas para eludir límites.
- Preserva el repositorio de desarrollo privado, datos SQLite, modificaciones locales y capacidad de recuperación. El repositorio público es una edición independiente; nunca incluyas datos locales ni enlaces al historial privado. Usa únicamente mecanismos oficiales para acceder a credenciales. No guardes secretos ni datos personales en Git. Diagnósticos locales y sanitizados. No expongas la terminal en red ni uses `sudo` sin autorización.
- Si encuentras un secreto versionado, registra solo ubicación sanitizada y pide autorización específica antes de retirar datos o cambiar el historial.

## Git y mantenimiento

- Trabaja sobre una rama temporal basada en la referencia aprobada y publica un PR con evidencia. Integra en `main` solo con revisión y autorización del propietario, verificando el HEAD autorizado. No reescribas el historial ni uses force push.
- Retira una rama remota solo con autorización, commits incorporados a `main`, ningún commit exclusivo, ningún PR activo y ninguna entrega o proceso dependiente. Conserva ramas y worktrees con trabajo recuperable.
- Sigue el ciclo **desarrollar → validar → integrar → consolidar**. Tras hitos de impacto, revisa ramas, deuda, límites entre módulos, seguridad, dependencias, pruebas y continuidad. Ajusta la frecuencia al riesgo.
- Ejecuta pruebas focalizadas y después la regresión proporcional. Usa Chromium cuando cambie la interfaz o sus contratos. Comprueba `git diff --check` y el diff completo de la rama. Activa CI remota solo con permisos y coste verificados.

## Cierre obligatorio

1. Actualiza [HANDOVER](docs/HANDOVER.md), con estado verificable y siguiente paso. Actualiza [ROADMAP](docs/ROADMAP.md) al cambiar prioridades, [ARCHITECTURE](docs/ARCHITECTURE.md) al cambiar módulos o contratos, [PROJECT](docs/PROJECT.md) al cambiar requisitos y [CHANGELOG](CHANGELOG.md) para cambios relevantes.
2. Registra decisiones duraderas en ADR. Mantén un informe Markdown proporcional en `docs/reports/` con resultado, cambios, decisiones, pruebas, seguridad, límites, matriz de aceptación, referencias Git y continuidad. Guarda capturas solo si aportan evidencia y carecen de datos privados.
3. Publica por Git, verifica el estado del PR y comunica comandos, resultados y límites reales. Distingue lo comprobado en Cloud de lo comprobado en Mint.

El repositorio es la fuente vigente. Para operación consulta [README](README.md), para estado y prioridades consulta HANDOVER y ROADMAP, y para implementación consulta ARCHITECTURE y los ADR relevantes. Los informes históricos conservan evidencia de su fecha.
