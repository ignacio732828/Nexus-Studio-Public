# ADR-007 · Agent Core y Agent Studio inicial

- **Estado:** aceptada para la primera entrega sintética.
- **Fecha:** 2026-12-15.

## Contexto

Agent Lab validó una secuencia acotada de propuesta, crítica y síntesis; el PR #9 recomendó conservar un coordinador mínimo. La aplicación también necesita que estas capacidades sean utilizables desde su interfaz y compartan presupuesto, persistencia, cancelación y concurrencia con DIRECTA.

## Decisión

Mantener un solo catálogo y coordinador: `core.agent_core` valida configuraciones y las guarda como JSON no secreto en la tabla `app_state` existente; `core.orchestrator` ejecuta la misión secuencial mediante el adaptador sintético y la admisión de Budget Shield ya existente. Una sola plaza global admite DIRECTA o misión a la vez. Se limita cada flujo a tres roles ordenados, con timeout, estado, cancelación e historial de aportes. La UI consume los contratos por `web/server.py` y no puede enviar permisos, proveedor, modelo ni decisiones de presupuesto.

La primera versión permite crear y editar nombre/instrucciones, asignar uno de tres roles fijos, elegir agentes por etapa y ejecutar/ver una misión sintética. No declara modelos conectados ni agentes reales.

## Alternativas consideradas

- Copiar el demo experimental de Agent Lab entero: descartada porque duplicaría estado/admisión y no conectaría el ciclo de operación central.
- Adoptar LangGraph/PydanticAI: descartada para esta demostración porque el flujo fijo no requiere dependencias ni persistencia de grafo; ADR-006 recomienda revaluar ante necesidades de recuperación o ramificación.
- Crear otro subsistema de agentes o de presupuesto: descartada por duplicación de controles.

## Consecuencias y límites

El núcleo permanece intercambiable y ligero, no requiere migración de DB y preserva perfiles existentes. Esta implementación no ofrece borrar/duplicar agentes, modelos por agente, Council real, memoria avanzada ni herramientas. Antes de añadir ejecuciones reales se necesita admisión renovada por paso y autorización local específica; los datos sintéticos no demuestran seguridad de un proveedor real.
