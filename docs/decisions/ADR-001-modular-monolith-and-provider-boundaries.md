# ADR-001: Monolito modular y límites de adaptadores

- Estado: Aceptada
- Contexto: Nexus debe extender proveedores sin propagar sus detalles por identidad, presupuesto, UI y almacenamiento, y funcionar con 4 GB de RAM y coste adicional cero.
- Alternativas: microservicios; acoplar todos los proveedores a Codex; monolito modular ligero.
- Decisión: conservar Python estándar/SQLite y separar contratos, registro, transporte Codex y adaptadores por proveedor. Los servicios de dominio dependen de contratos comunes.
- Justificación: minimiza dependencias y radio de cambio; permite reemplazar un adaptador sin rediseñar persistencia o presupuesto.
- Consecuencias: Gemini y local pueden declararse sin fingir capacidad operativa; cambios del contrato requieren pruebas de los adaptadores.
