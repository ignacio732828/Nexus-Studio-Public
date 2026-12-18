# Nexus Agentic Intelligence Platform — revisión estratégica

> Informe de desarrollo histórico adaptado para la edición pública. Se conservan conclusiones técnicas y evidencia sintética; se han omitido enlaces e identificadores del historial privado y detalles personales. Los números de PR históricos no corresponden al repositorio público.

**Fecha:** 2026-12-15
**Estado:** evaluación documental preparada para revisión. Sin migración, dependencias nuevas, autenticación ni inferencia real.

## Conclusión ejecutiva

La nueva misión de Nexus es más diferenciadora que construir otro chat: facilitar agentes reutilizables que investiguen, cuestionen resultados, muestren evidencia y consoliden conclusiones. La ventaja aparecerá cuando reduzca tareas repetidas y permita inspeccionar por qué llegó a un resultado; muchos agentes sin límites pueden añadir coste y ruido.

Se recomienda la alternativa **B, reutilización selectiva**. Conservar el monolito modular Python/SQLite y el sistema visual aprobado. Mantener Nexus como dueño de identidad, permisos, presupuesto y operación. No adoptar aún framework: comparar el flujo sintético propio con LangGraph y PydanticAI antes de elegir. No migrar a Dify/Langflow ni a Node/TypeScript.

## Estado real de Nexus

| Capacidad | Estado |
|---|---|
| Cuentas, perfil activo, lectura Codex de identidad, catálogo y cuotas | Implementado; identidad y catálogo fueron validados en un entorno Linux Mint. Sesión Codex CLI compartida, no aislamiento multi-cuenta |
| Budget Shield | Implementado como control preventivo; datos desconocidos mantienen denegación |
| DIRECTA y Chat | Flujo sintético, sin llamadas a modelos |
| Diagnóstico local, actualizador controlado, lanzador Mint | Implementados previamente |
| Gemini, llama.cpp, inferencia real, agentes, Council, investigación automatizada, routing | Pendientes o bloqueados; no declararlos operativos |
| Reorientación estratégica y evaluación | Documentadas en esta rama para revisión |

No se cambiaron datos, configuraciones, proveedores, UI ni lógica de ejecución. No se cambiaron licencia ni visibilidad del repositorio.

## Evaluación de plataformas

Las versiones son lecturas de PyPI y los commits son referencias Git consultadas el 2026-12-14; son evidencia puntual de estado, no una auditoría de seguridad.

| Candidato | Licencia y encaje | Coste/risgo para Nexus |
|---|---|---|
| LangGraph 1.3.3 | MIT, Python >=3.11. Framework de bajo nivel con estado/grafos; admite flujos explícitos y checkpoints | Buen candidato para un Council bounded si una comparación demuestra que simplifica reanudación/estado. Añade langchain-core y paquetes checkpoint/prebuilt/sdk. No resuelve auth, coste ni permisos |
| PydanticAI 2.81.0 | MIT, Python >=3.11. Agentes tipados y adaptadores para proveedores; variante slim selecciona extras | Buen candidato para contratos de modelo, menos específico en coordinación multiagente. Mantener extras mínimos; el paquete completo agrega muchos |
| OpenAI Agents SDK 0.27.0 | MIT, Python >=3.10. Agents, handoffs, guardrails y tracing; declara proveedores OpenAI y otros | Útil si las capacidades OpenAI aportan valor. Acopla al modelo mental de su SDK; no autoriza la suscripción ni resuelve límites económicos |
| Microsoft Agent Framework 1.27.0 | MIT, Python >=3.11 y .NET; agentes y workflows | Proyecto activo y de alcance amplio, pero extenso para un primer workflow local. No medidos memoria ni curva de actualización |
| CrewAI 1.15.52 | MIT, Python >=3.10,<3.14; abstracción de crew/roles/tasks | Productivo para demos, pero sus dependencias base observadas cruzan OpenAI, LangChain, MCP, OpenTelemetry e índices. Más integrado a sus abstracciones que el límite pequeño de Nexus |
| Haystack 3.6.0 | Apache-2.0, Python >=3.11; pipelines, retrieval y agentes | Buena opción cuando Investigación añada búsqueda/RAG; innecesario para el primer intercambio propuesta-crítica |
| Dify | Licencia modificada de Apache con condiciones adicionales; producto self-hosted completo | Amplia app y ecosistema; mayor superficie de despliegue. GitHub no asigna SPDX. No asumir que sea una dependencia open-source sin restricciones |
| Langflow | MIT; builder visual con API/MCP y ejecución de workflows | Plataforma y UI completas; duplicaría áreas visuales/operativas y sus dependencias. No embebido en Nexus |

No se descargaron ni instalaron frameworks. Los metadatos de dependencias se leyeron de PyPI para los primeros candidatos; configuración y extras cambian por release. No se revisaron avisos de CVE de cada grafo de dependencias ni se midió su RSS. El servidor Cloud mostró 33 GiB totales y 32 GiB disponibles; no representa Linux Mint con 4 GB. No inventar comparación de RAM ni afirmar mejor latencia.

## Comparación arquitectónica

| Alternativa | Reutilización | Modularidad y seguridad | Recursos/mantenimiento | Conclusión |
|---|---|---|---|---|
| A. Framework como núcleo | Alto al principio | El framework puede absorber estado, modelos y ejecución; difícil conservar frontera Nexus | Dependencias y upgrade surface elevadas | No conviene como sustitución |
| B. Reutilización selectiva | Reutiliza módulos y contratos existentes; incorpora solo el componente necesario | Mantiene identidad, admisión, storage y UI propios; sustitución sencilla | Menor coste de transición y operación | Recomendada |
| C. Migración a plataforma completa | Builder, APIs y operación ya presentes | Mayor acoplamiento a esquema y ciclo de vida ajenos; requiere mapa de datos y controles equivalente | Cambio de producto/despliegue considerable; 4 GB sin validar | Sin evidencia de beneficio suficiente |
| D. Híbrida Python + Node/TS | Reusa el DevKit SIWC directamente | Se puede aislar tras Gateway, pero crea IPC, runtime, otro ciclo de vida y almacén Linux | Mejor acceso a SIWC, más puntos de fallo/actualización | Candidata solo si SIWC se confirma elegible y hay cifrado Linux compatible |

Python 3.12 coincide con los requisitos reportados por los frameworks principales. TypeScript/Node añade valor concreto solo para el DevKit actual. El DevKit requiere Node >=22, pero su ejemplo de app es Electron/macOS y el SDK exige al integrador un plugin de cifrado del SO. No hay fundamento para migrar backend o UI a React/Electron.

La decisión es conservar un orquestador pequeño como límite de admisión DIRECTA. Aún no sabemos si la coordinación finita futura cabe en un servicio sencillo o necesita checkpoints de LangGraph. Esa cuestión debe resolverse con una prueba sintética autorizada, no con preferencia estética.

## Open Source First y SIWC

Inspección del DevKit oficial openai/sign-in-with-chatgpt-devkit, commit 0a36fefeb913055c8c7a1a29b63d82b96b2e841a:

- README describe SDK local Node, OAuth, conexiones/perfiles, catálogo y Responses streaming; React es opcional para UI.
- Requiere Node >=22; @siwc/local requiere Node >=22 y declara jose, openai y proper-lockfile.
- El package declara private en el workspace y se construye desde el monorepo.
- La licencia incluida, Sign-in with ChatGPT DevKit Noncommercial License v1.0, permite uso/redistribución únicamente para propósitos no comerciales bajo condiciones; el repositorio de fuente pública no usa licencia OSI permisiva, y no otorga acceso a los servicios ni licencias de marcas. Nexus es un repo privado y personal hoy, pero eso no acredita por sí solo la elegibilidad de SIWC ni cubre posibles usos futuros comerciales. No se cambia privacidad/licencia ni se copia código.
- El SDK exige inyección de un proveedor de cifrado OS; el ejemplo security.md usa Electron safeStorage/macOS. Una implementación Linux con almacén del sistema debe verificarse antes de guardar tokens.
- Separa login de autorización para uso de plan, y la presencia del SDK no prueba elegibilidad, controles de gasto ni permiso de una cuenta.

Las páginas oficiales solicitadas de SIWC, cookbook y Help Center devolvieron HTTP 403 en Cloud en esta revisión. La evidencia externa aportada señala proyectos personales locales y caps por aplicación, pero sus restricciones aplicables al repo privado, al registro de Nexus y a la cuenta no se pudieron volver a verificar. Siguen pendientes: registro y elegibilidad de app privada; edad/región/tipo de cuenta; alcance de permisos y flujo exacto de OAuth; catálogo disponible; semántica actual de streaming/cancelación; si límite por aplicación <100% junto con el control separado deshabilita de forma efectiva todo crédito adicional para Responses SIWC; y cómo se distingue de cuota incluida y facturación API. No ejecutar inferencia real mientras esas condiciones no estén claras.

Fuentes oficiales que deben revalidarse cuando el acceso de red lo permita: [SIWC](https://developers.openai.com/siwc), [token sharing para código abierto](https://developers.openai.com/siwc/token-sharing-open-source), [límites de preview](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations), [Codex App Server](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server), [Cookbook](https://developers.openai.com/cookbook/articles/sign-in-with-chatgpt) y [uso del plan en otras apps](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites). En este entorno las cinco páginas developers.openai.com y la de help.openai.com rechazaron el acceso con 403.

Responses para conversación y Codex App Server para futuras herramientas/programación siguen siendo capacidades separadas. Una suscripción de ChatGPT/Gemini no se interpreta como API incluida. El DevKit oficial es una referencia técnica, no una prueba de autorización comercial o de cuenta.

## Primer flujo multiagente propuesto

DIRECTA si basta un modelo. Si se autoriza Council: tres pasos secuenciales como máximo, sin herramientas: propuesta con afirmaciones y fuentes disponibles; crítico independiente con objeciones y dudas; sintetizador que consolida sin borrar incertidumbres ni desacuerdos. Límite global actual de una operación; no loops; presupuesto y tiempo acotados; criterios de término por paso fijo. La interfaz mostraría aportes y síntesis separadamente. Fixtures sintéticos deben probar que un paso fallido, presupuesto desconocido, cancelación o cambio de cuenta detiene el flujo.

Esto es diseño, no funcionalidad implementada. Investigación web, archivos locales, terminal y automatización quedan fuera de este primer flujo.

## Criterios de aceptación

| Criterio | Estado |
|---|---|
| Visión agentic aprobada registrada sin presentar roadmap como capacidades | Cumplido en README, PROJECT, ROADMAP y HANDOVER |
| Plataformas y cuatro alternativas comparadas con evidencia de licencia y dependencia | Cumplido para evaluación inicial; riesgos de instalación/CVE y RSS aún sin auditar/medir |
| Componentes actuales identificados para conservar | Cumplido en ARCHITECTURE y ADR-005 |
| Recomendación tecnológica justificable, reversible, sin migración | Cumplido: alternativa B, no se añade dependencia |
| SIWC comprobado como elegible para Nexus y cuenta | Pendiente; fuentes oficiales responden 403 |
| Integra un proveedor real | Pendiente y bloqueado preventivamente |
| Prueba de concepto sintética | No realizada; no era necesaria para decidir conservar el núcleo y añadir cero dependencias |
| Pruebas automatizadas de regresión en esta rama | Cumplido; 65 pruebas y navegador pasaron |

## Evidencia, pruebas y eficiencia

Archivos estratégicos consultados: AGENTS, README, HANDOVER, PROJECT, ROADMAP, ARCHITECTURE, CHANGELOG, ADR-001 a ADR-004, reportes 05.3/05.4, QA y manifiestos de frameworks. Módulos de ejecución no se inspeccionaron porque no se cambió su conducta.

Fuentes registradas con commits y versiones en ADR-005. Las consultas oficiales de OpenAI fallaron con HTTP 403; GitHub y PyPI públicos sí respondieron. No se instalaron paquetes, no se accedió a cuentas, no hubo inferencias ni descargas de modelos. Comando: NEXUS_CHROMIUM=/usr/bin/chromium ./scripts/qa.sh — 65 pruebas aprobadas en 10.169 s, compileall Python, sintaxis JavaScript y navegador Chromium correctos; git diff --check y referencias internas limpios. El diagnóstico de navegador registró una mediana de 2.09 ms en 20 lecturas locales; solo describe esta Cloud, no rendimiento de Mint. El consumo de tokens no está medido. La separación de tiempo de implementación/validación no se instrumentó.

## Riesgos y próximos pasos

1. Revisar PR #8; se apila sobre PR #7, que depende de PR #6. No se modificaron ni fusionaron esos PR.
2. Obtener verificación oficial del tipo de app privada y cuenta SIWC, autorización de Responses, controles de créditos y condiciones de licencia.
3. Si Nexus resulta elegible, diseñar almacenamiento Linux cifrado en keyring/Secret Service y evaluar Node gateway pequeño contra una adaptación propia permitida.
4. Después de una operación de proveedor aprobada, ejecutar comparación sintética de orquestación actual, LangGraph y PydanticAI; medir instalación y RSS en Linux Mint 4 GB.
5. Solo fases autorizadas pueden implementar Agent Studio, Council, routing, memoria o herramientas.
