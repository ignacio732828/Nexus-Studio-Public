# ADR-005 · Plataforma agentic modular con reutilización selectiva

- **Estado:** aceptada como dirección; no adopción de dependencia externa.
- **Fecha:** 2026-12-15.

## Contexto

Nexus debe pasar de una aplicación orientada a chat a una plataforma que coordina agentes y proveedores opcionales. Debe conservar controles propios de identidad, presupuesto y permisos, funcionar localmente en Linux Mint/4 GB, y evitar una migración sin evidencia. PR #6–#9 están integrados en main. La recuperación actual añade una experiencia inicial de agentes sintéticos sobre los contratos existentes, sin migración ni dependencia externa.

## Alternativas

| Estrategia | Evaluación |
|---|---|
| A. Integrar un framework como núcleo | Implementación inicial rápida, pero arriesga acoplar identidad, presupuesto, UI y persistencia al estado y objetos de terceros. Rechazada como sustitución del núcleo. |
| B. Reutilización selectiva | Mantener el monolito modular Python/SQLite; integrar runtimes o SDK detrás de adaptadores/puertos cuando reduzcan trabajo medido. Mejor equilibrio actual: conserva datos, tests, UI y controles; reversible y de baja complejidad de operación. Recomendada. |
| C. Migración a plataforma completa (p. ej. Dify) | Aporta builder y administración listos, pero cambia el modelo de datos, servicios, ejecución y despliegue. Licencia Dify modificada de Apache con condiciones adicionales; recursos para 4 GB no medidos. No justifica transición ni copia los controles propios de Nexus. Rechazada actualmente. |
| D. Híbrida Python + Node/TS | Puede encapsular el SDK oficial Node de SIWC preservando Python, pero crea runtime/proceso, protocolo local, manejo de errores y almacén Linux de credenciales adicional. Útil solo si elegibilidad/licencia y viabilidad Linux de SIWC se verifican. No adoptar ahora. |

Conservar el orquestador propio mínimo actual para DIRECTA sintética y como frontera de admisión, no asumir que deba convertirse en workflow engine final. Hacer una prueba limitada antes de decidir runtime de agentes.

## Evidencia y selección de candidatos

- **LangGraph (MIT; 1.3.3, PyPI, Python >=3.11):** framework de bajo nivel para agentes stateful; útil para grafos con pasos, pausa/reanudación y persistencia. Dependencias núcleo observadas: langchain-core, langgraph-checkpoint, langgraph-prebuilt, langgraph-sdk, pydantic, xxhash. Candidato preferente para comparar como motor de flujo, no como dueño de identidad o presupuesto.
- **PydanticAI (MIT; 2.81.0, PyPI, Python >=3.11):** proveedores y resultados tipados; extras slim permiten instalar proveedores por separado. Buen candidato para interfaz de ejecución/modelo, no decide por sí solo el workflow Council. Revisar los extras seleccionados y su huella antes de instalar.
- **OpenAI Agents SDK (MIT; 0.27.0, Python >=3.10):** APIs de agents, handoffs, guardrails y trazas; README reporta API Responses/Chat Completions y otros proveedores. Depende del SDK OpenAI, Pydantic y transporte; la instalación completa incluye integraciones opcionales. Adecuado para uso de primitivas OpenAI si los proveedores y auth oficiales encajan; no hereda elegibilidad de suscripción ni límites presupuestarios de Nexus.
- **Microsoft Agent Framework (MIT; 1.27.0, Python >=3.11):** workflows, agentes, Python/.NET y proveedores; opción amplia y activa. Su alcance multiplataforma y soporte .NET exceden el primer flujo y añaden superficie de aprendizaje/dependencias. Revaluar si el producto necesita workflows durables o despliegue .NET.
- **CrewAI (MIT; 1.15.52, Python >=3.10,<3.14):** roles/tareas/equipos de agentes de alto nivel. Las dependencias base observadas ya abarcan openai, langchain-core, MCP, OpenTelemetry, almacenamiento/índice y utilidades. Rápido de probar, menos alineado con los contratos y control explícito requeridos sin adaptador y poda de extras.
- **Haystack (Apache-2.0; 3.6.0, Python >=3.11):** pipelines componibles, agentes y retrieval; dependencias núcleo incluyen numpy, networkx, Pydantic, httpx y OpenAI. Más valioso al añadir búsqueda/RAG que para el primer Council sin herramientas; conservar como candidato de Investigación.
- **Dify (licencia modificada de Apache con condiciones adicionales; repo declara NOASSERTION):** plataforma completa self-hosted para workflows, agentes y modelos. No es componente de embebido modular; revisar la licencia y condiciones de multi-tenant antes de cualquier reutilización.
- **Langflow (MIT):** builder visual Python con API/MCP y orquestación multiagente. Otra aplicación/plataforma completa, con UI y dependencias propias; no encaja como dependencia del UI congelado.

Los proyectos seleccionados estaban activos y no archivados cuando se consultaron metadatos de GitHub el 2026-12-14. Las versiones y requisitos son una fotografía, no aprobación de seguridad ni comparación de rendimiento. No se midió RAM/CPU de los frameworks. La Cloud reportó 33 GiB totales y 32 GiB disponibles; ese host no representa el equipo meta de 4 GB.

## Sign in with ChatGPT y reutilización oficial

El DevKit oficial consultado en openai/sign-in-with-chatgpt-devkit commit 0a36fefeb913055c8c7a1a29b63d82b96b2e841a presenta un SDK local Node para OAuth, perfiles, identidad, catálogo y Responses streaming, más componentes React opcionales. Su manifiesto requiere Node >=22; @siwc/local declara jose, openai y proper-lockfile. El paquete npm declara private y se construye desde el repo. El código es públicamente visible pero usa una licencia no comercial, no una licencia de código abierto reconocida como MIT/Apache. La licencia **Sign-in with ChatGPT DevKit Noncommercial License v1.0** limita uso y redistribución a propósitos no comerciales y no otorga acceso al servicio. El SDK exige un provider de cifrado OS del integrador; el ejemplo revisado es Electron safeStorage/macOS, no una implementación Linux. Por tanto, es una referencia oficial y candidato de adaptación condicionada; no se incorpora en esta fase.

Las páginas oficiales actuales de SIWC, cookbook y controles de uso contestaron HTTP 403. La evidencia externa aportada informa de aplicaciones personales/locales y controles por app, pero la aplicabilidad al proyecto privado y cuenta concreta queda no verificada. El repositorio Nexus está marcado privado y sin licencia GitHub. El repositorio de desarrollo original conserva esos atributos; esta edición pública no modifica su configuración. No inferir que la licencia del DevKit habilite participación SIWC, que la cuenta sea elegible o que el límite por app prohíba todo gasto adicional.

## Consecuencias y plan

1. Seguir con estrategia B; conservar Python, SQLite, UI, perfiles, Budget Shield y DIRECTA.
2. Nexus Connect sigue siendo prerequisito de ejecución. Investigar/validar SIWC o alternativa local por separado; App Server conserva el límite funcional de Codex/herramientas.
3. Cuando haya autorización para implementar agentes, usar una fixture sintética de máximo tres pasos y comparar código, claridad del estado, cancelación, límites y recursos entre orquestación actual, LangGraph y PydanticAI. Instalar solo un candidato si disminuye complejidad y pasa las pruebas.
4. Mantener un único control de admisión propio antes de cada llamada. Frameworks no pueden persistir secretos, elegir gasto ni habilitar herramientas sin permiso.
5. Cualquier transición tecnológica será incremental, conservará DB y pruebas y deberá poder revertirse.

## Fuentes fijadas

Metadatos, README, manifiestos/licencias de los repos consultados el 2026-12-14:

- [LangGraph c129de8](https://github.com/langchain-ai/langgraph/tree/c129de8fb64a6020ee5b52fd30d308a433089e1e)
- [PydanticAI db56017](https://github.com/pydantic/pydantic-ai/tree/db56017c3711735d71272fe8789315f1962723e9)
- [OpenAI Agents SDK 00133bb](https://github.com/openai/openai-agents-python/tree/00133bb9649738545f0a2454813a272b9c2d5c18)
- [Microsoft Agent Framework 1d7f293](https://github.com/microsoft/agent-framework/tree/1d7f293a888ab895824eb0b7375128eab096bbc8)
- [CrewAI f80a0fc](https://github.com/crewAIInc/crewAI/tree/f80a0fc2ef2704db64432ff11b74a7ee33db0915)
- [Haystack 7d51ac8](https://github.com/deepset-ai/haystack/tree/7d51ac80d8248fcb15b51059d76a3672c602059f)
- [Dify 77f783f](https://github.com/langgenius/dify/tree/77f783f7e48f33160bb8e5d8e4354c9e98efb911)
- [Langflow 8717e99](https://github.com/langflow-ai/langflow/tree/8717e99290177b1b697978876b1eafafa3678a92)
- [SIWC DevKit 0a36fef](https://github.com/openai/sign-in-with-chatgpt-devkit/tree/0a36fefeb913055c8c7a1a29b63d82b96b2e841a)

Versiones PyPI reportadas al momento de consulta: CrewAI 1.15.52, LangGraph 1.3.3, OpenAI Agents 0.27.0, Agent Framework 1.27.0, PydanticAI 2.81.0 y Haystack 3.6.0. Faltó revisión del historial de vulnerabilidades y medición reproducible de instalación/huella; no se descargaron ni ejecutaron esos frameworks.
