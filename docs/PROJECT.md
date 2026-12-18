# Visión y requisitos

Nexus Studio es una plataforma personal y modular para coordinar agentes especializados que investigan, analizan, proponen, critican y sintetizan. Busca reducir la preparación manual de flujos repetidos y permitir revisar aportes, desacuerdos, fuentes y decisiones. Chat permanece como modo individual.

## Capacidades actuales

- Configuración local de agentes con nombre e instrucciones, y roles de propuesta, crítica o síntesis.
- Mission Control, Chat DIRECTA sintético y misión sintética secuencial con tres roles fijos. La ejecución local muestra aportes y síntesis y admite cancelación.
- Perfiles, cuenta activa, identidad/catálogo/cuotas de Codex en lectura, Budget Shield, diagnóstico local, actualización Git y lanzador.

## Requisitos de evolución

- Ejecutar un único agente especializado y seleccionar varios agentes manualmente. Permitir equipos configurables y roles personalizables.
- Elegir modelos y proveedores autorizados por agente. Coordinar agentes de un mismo proveedor y, cuando se autorice, entre proveedores. El producto debe funcionar con un único proveedor.
- Ofrecer Council como modalidad opcional para propuesta, revisión y síntesis. La selección automática de estrategia depende de evidencia de coste, permisos y capacidad.
- Utilizar el mínimo de agentes y operaciones suficiente. Todo flujo tiene límites, trazabilidad, criterios de cierre y supervisión humana para efectos externos.
- Separar investigación con herramientas, memoria y automatización por permisos. Conservar procedencia e incertidumbres y facilitar recuperación y exportación controladas.

## Límites de producto e ingeniería

Python 3.12, Linux Mint, 4 GB de RAM como objetivo, SQLite local y módulos sustituibles. Privacidad del repositorio y datos por defecto. Proveedores exclusivamente mediante contratos y autorización oficiales. Concurrencia máxima de una ejecución y cero gasto adicional sin autorización. Inferencia real, herramientas y acceso a nuevos proveedores requieren entregas autorizadas y verificables. La visión no constituye autorización de implementación.

Consulta [HANDOVER](HANDOVER.md) para estado de la entrega y [ROADMAP](ROADMAP.md) para dependencias.
