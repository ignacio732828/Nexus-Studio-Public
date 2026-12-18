# Changelog

## Refuerzo preventivo de privacidad de Git

- Amplía las exclusiones de estado SQLite, logs, credenciales, claves, copias, exportaciones y perfiles privados. No modifica datos locales ni historial.

## Foundation & Continuity 2.0

- Catálogo SQLite con escrituras atómicas. Las ediciones concurrentes conservan la unicidad y los cambios independientes.
- API de agentes y misiones admite texto Unicode dentro de los límites del dominio y controla fallos de lectura de SQLite.
- Retiradas rutas de presentación obsoletas y siete copias o capturas sin uso. Conservado Agent Lab como comparativo reproducible.
- Continuidad reorganizada con protocolo de inicio y cierre, arquitectura vigente y hoja de ruta unificada.

## Recovery & Agent Core

### Añadido
- Mission Control y Agent Studio local: crear/editar agentes de propuesta, crítica y síntesis; misiones secuenciales sintéticas con aportes y resultado visibles.
- Persistencia de catálogo en el estado SQLite existente y rutas API limitadas a los campos de configuración permitidos.
- Huella verificable del bundle servido para detectar una instancia de servidor incompatible con el checkout.
- Regresión de navegador para imports, navegación, agentes, misión sintética, espacios anteriores, temas, móvil y errores visibles.

### Corregido
- El lanzador detecta un servidor Nexus con bundle distinto y no inicia duplicados cuando la instancia anterior no puede detenerse.
- Las vistas de cuenta toleran paneles opcionales que se retiraron de Mission Control.
- El botón de nueva conversación mantiene su evento aunque ahora Chat sea una sección secundaria.
- Live Reload deshabilitado informa `enabled: false` en vez de generar un 404 de API.

### Modificado
- Navegación prioriza Inicio, Agentes y Misiones; Work/Code/Developer vacíos ya no se presentan como espacios operativos.
- El ciclo sintético utiliza el orquestador, admisión presupuestaria y concurrencia global existentes.
- Continuidad, estado de producto, mapa de arquitectura y hoja de ruta actualizados.

## Nexus Agent Lab

- Añadida demostración experimental sintética de propuesta, revisión y síntesis con comprobaciones presupuestarias por paso.
- Comparados motor mínimo, LangGraph y PydanticAI en entornos aislados; no se añadieron dependencias permanentes.

## Reorientación estratégica · Nexus Agentic Intelligence Platform

### Modificado
- Visión oficial prioriza coordinación de agentes, investigación, crítica y síntesis verificable; Chat permanece como modalidad secundaria.
- Hoja de ruta y arquitectura se reorganizan según dependencias de proveedores, Agent Studio y Council, conservando el historial de fases.

### Evaluado
- Frameworks de licencia permisiva y DevKit oficial SIWC (licencia no comercial) evaluados por dependencias, restricciones y límites.
- No se añadieron dependencias ni se habilitó inferencia.

## Fase 05.4 · Nexus Connect

- Prioridad de Responses con Sign in with ChatGPT para la primera conversación. Elegibilidad de Nexus y controles de coste pendientes de verificación.
- Open Source First incorporado al protocolo de ingeniería.

## Fase 05.3 · Nexus Gateway

- Evaluadas vías oficiales y locales. La ruta local con llama.cpp queda como candidata para validar aislamiento y límites de recursos en Linux Mint. La inferencia sigue bloqueada.

## Fase 05.2 · Nexus Intelligence & Quality

### Añadido
- Diagnóstico local con comprobaciones sintéticas/offline e informe sanitizado copiable/descargable; verificación Codex solo por acción explícita.
- Script `./scripts/qa.sh` para regresión, compilación, sintaxis JavaScript y navegador opcional.
- Evidencia sintética de Chat, selector, Ajustes y diagnóstico.

### Modificado
- El selector presenta catálogo y niveles de razonamiento observados para la cuenta verificada, conserva la elección por perfil y no escoge silenciosamente modelos reales.
- El símbolo orbital tiene animación CSS discreta, pausada fuera del Chat y desactivada con `prefers-reduced-motion`.

### Corregido
- Apariencia del panel de proveedor/modelo ajustada a los tokens existentes.
- El diagnóstico comprueba la admisión sin iniciar otra ejecución y muestra el Git HEAD del checkout cuando está disponible.
- QA comunica la omisión de sintaxis JavaScript sin Node.js y los requisitos de navegador cuando se solicita esa prueba.

### Pendiente
- La inferencia real sigue bloqueada: el contrato revisado no permite certificar aislamiento de lectura de archivos y herramientas.
- GitHub Actions no activado al no verificarse el presupuesto efectivo del repositorio privado.

## Fase 05.1 · Nexus Experience (PR #4 integrado)

### Añadido

- Navegación por espacios, Chat temporal con accesos rápidos y sonidos opcionales para completar, confirmar y notificar errores.
- Perfiles Ahorro máximo, Equilibrado y Alto rendimiento, con restauración de valores personalizados.

### Modificado

- Mis cuentas comprueba la sesión antes de iniciar una conexión. Consumo muestra porcentajes restantes, restablecimiento y vigencia actualizada en el navegador.

### Corregido

- El perfil inicial conserva su nombre editado sin crear una copia al reiniciar. Los cambios de identidad invalidan verificaciones de la sesión compartida anterior.

## Fase 05: Orchestrator Core (integrada mediante PR #3)

### Añadido

- Chat DIRECTA con proveedor sintético, admisión interna, cancelación y tiempo límite.
- Lanzador y cierre desde el menú de Linux Mint, con detección de instancia y puerto ocupado.

### Modificado

- La vista de estado incluye la configuración presupuestaria. La consulta manual reutiliza la respuesta para actualizar el panel.
- Se incorpora el protocolo de autonomía intelectual y criterio de ingeniería.

## 2026-12-14 — Fase 04.1: Foundation & Continuity (PR #2 integrado)

### Añadido
- Contratos compartidos para diferenciar precondiciones presupuestarias de autorización efectiva, que continúa deshabilitada.
- Adaptadores separados para Codex, Gemini y modelos locales; transporte App Server y errores compartidos.
- Documentación de continuidad, mapa de módulos, hoja de ruta y ADR.

### Corregido
- El historial de Budget Shield filtra por perfil en SQLite antes de limitar resultados.

### Modificado
- El protocolo de ingeniería incorpora eficiencia, modularidad y documentación viva.
- Visión del producto ampliada a aprendizaje, conocimiento, ingeniería, productividad y oportunidades profesionales/empresariales.
