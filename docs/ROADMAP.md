# Hoja de ruta

El orden responde a dependencias y utilidad. Cada bloque futuro requiere autorización específica.

| Entrega | Estado | Dependencia o criterio |
|---|---|---|
| Infraestructura, identidad, Budget Shield y DIRECTA | Completado | PR #1–#7. Identidad y cuota en lectura, inferencia bloqueada |
| Reorientación agentic y Recovery & Agent Core | Completado | PR #8 y #10. Catálogo y misión de tres roles sintéticos |
| Agent Lab | Experimental | PR #9. Comparación reproducible aislada y registrada en ADR-006 |
| Foundation & Continuity 2.0 | En desarrollo | Revisión del PR de mantenimiento y validación en Mint |
| Agente especializado único | Pendiente | Mantener admisión, plazo, cancelación y trazabilidad del orquestador |
| Equipos y Council configurable | Pendiente | Agente único, selección manual, roles configurables, límites y procedencia |
| Nexus Connect | Bloqueado | Autorización separada, elegibilidad, identidad, coste y aislamiento demostrables |
| Modelos por agente y equipos multiproveedor | Pendiente | Nexus Connect y contratos de capacidades verificadas. Admitir también equipos de un solo proveedor |
| Selección automática de estrategia | Pendiente | Evidencia sobre calidad, coste y permisos. Usar el menor equipo suficiente |
| Memoria, herramientas, proyectos y automatización | Pendiente | Persistencia, permisos, exportación, recuperación y auditoría de efectos |
| Personalización visual avanzada | Pendiente | Priorizar accesibilidad y utilidad comprobada |

## Deuda relevante

- Validar en el equipo Mint el mantenimiento, arranque, compatibilidad de recursos y consumo con 4 GB. La incidencia 404 anterior carece de evidencia del proceso original.
- Revaluar el aislamiento y controles de coste de Codex, SIWC y modelos locales únicamente en un bloque autorizado. No confundir suscripciones con API. [ADR-003](decisions/ADR-003-direct-execution.md) y [ADR-004](decisions/ADR-004-sign-in-with-chatgpt.md).
- Considerar extraer el diagnóstico del servidor cuando su contrato crezca o tenga consumidores adicionales. Revaluar un motor de grafos solo si aparecen requisitos de ramificación, estado durable o reanudación. [ADR-006](decisions/ADR-006-agent-lab.md).
- Verificar permisos y coste efectivos antes de activar CI remota. Actualizar Nexus Blueprint cuando exista una entrega autorizada para ello.

Consulta [CHANGELOG](../CHANGELOG.md) para fechas, entregas e historial.
