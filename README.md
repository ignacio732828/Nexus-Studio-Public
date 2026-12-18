<div align="center">

# Nexus Studio

**Un espacio local para organizar, coordinar y supervisar agentes de inteligencia artificial.**

*Menos pasos manuales. Más claridad, control y trazabilidad.*

`Python 3.12` · `SQLite` · `HTML / CSS / JavaScript` · `Linux` · `Desarrollo activo`

[Empezar](#instalación-rápida) · [Estado del proyecto](#estado-y-hoja-de-ruta) · [Arquitectura](#arquitectura) · [Privacidad](#seguridad-y-privacidad)

</div>

> **Edición pública de desarrollo.** Es posible instalar y explorar el producto localmente, configurar agentes y ejecutar demostraciones. La conexión de Codex permite observar identidad, catálogo y cuotas cuando hay una sesión oficial compatible; la inferencia real todavía no está habilitada.

<p align="center">
  <img src="docs/reports/evidence/recovery-agent-studio.png" alt="Vista de Agent Studio con configuración de agentes" width="95%">
</p>

## ¿Qué es Nexus Studio?

Nexus nace de una idea sencilla: utilizar varios agentes especializados sin tener que preparar manualmente cada conversación, copiar instrucciones de un lugar a otro ni perder de vista quién hizo cada aporte.

El objetivo es convertir una solicitud en un flujo de trabajo comprensible. Un agente puede proponer una solución, otro revisarla críticamente y un tercero sintetizar las conclusiones. El usuario mantiene el control sobre los modelos, los permisos, el uso de recursos y el resultado final.

### Objetivos finales

- **Unificar el trabajo:** configurar agentes, administrar modelos disponibles y coordinar tareas desde una sola interfaz.
- **Trabajar con criterio:** usar un agente o un equipo según la dificultad, sin hacer llamadas innecesarias.
- **Controlar los recursos:** verificar identidad, disponibilidad, cuota y autorización antes de ejecutar operaciones reales.
- **Conservar la trazabilidad:** distinguir propuestas, críticas, decisiones, fuentes e incertidumbres.
- **Respetar la privacidad:** mantener los datos locales, con permisos explícitos para acciones externas.
- **Mantener la independencia:** usar componentes sustituibles y adaptadores oficiales; funcionar con un solo proveedor sin exigir varios.

Nexus no pretende sustituir a los proveedores de IA ni prometer uso ilimitado. Su función es coordinarlos de forma responsable cuando la integración esté autorizada y validada.

### Nexus Studio en ocho diagramas

Explora el funcionamiento de Nexus, desde la solicitud inicial hasta la coordinación de equipos y la interfaz que se espera desarrollar. Cada ilustración distingue lo **implementado**, lo **simulado** y lo **futuro**. Selecciona una imagen para verla a tamaño completo.

**[Ver la guía visual completa](docs/visual-guide/README.md)**

| De una idea a una misión | Arquitectura modular |
| :---: | :---: |
| [![De una idea a una misión](docs/visual-guide/01-vision.svg)](docs/visual-guide/01-vision.svg) | [![Arquitectura modular](docs/visual-guide/02-arquitectura.svg)](docs/visual-guide/02-arquitectura.svg) |
| Cómo un objetivo se convierte en un flujo coordinado con resultados revisables. | Interfaz, API local, orquestador, agentes, presupuesto y adaptadores. |

| Agent Studio | Mission Control |
| :---: | :---: |
| [![Agent Studio](docs/visual-guide/03-agent-studio.svg)](docs/visual-guide/03-agent-studio.svg) | [![Mission Control](docs/visual-guide/04-mission-control.svg)](docs/visual-guide/04-mission-control.svg) |
| Cómo se definen el nombre, las instrucciones y el rol de cada agente. | Etapas de propuesta, crítica y síntesis, con cancelación y trazabilidad. |

| Chat individual y equipos | Nexus Connect |
| :---: | :---: |
| [![Chat individual y equipos](docs/visual-guide/05-modos.svg)](docs/visual-guide/05-modos.svg) | [![Nexus Connect](docs/visual-guide/06-nexus-connect.svg)](docs/visual-guide/06-nexus-connect.svg) |
| Cuándo usar la conversación directa o una misión de varios agentes. | Conexiones actuales en lectura y condiciones para integrar proveedores reales. |

| Budget Shield y privacidad | Propuesta de interfaz futura |
| :---: | :---: |
| [![Budget Shield y privacidad](docs/visual-guide/07-control-privacidad.svg)](docs/visual-guide/07-control-privacidad.svg) | [![Propuesta de interfaz futura](docs/visual-guide/08-interfaz-futura.svg)](docs/visual-guide/08-interfaz-futura.svg) |
| Identidad, cuotas, permisos, límites y separación de datos locales. | Concepto visual de una experiencia unificada; no es una captura actual. |

> Ilustraciones vectoriales originales, sin recursos externos. Las vistas marcadas como concepto representan objetivos de diseño, no funciones habilitadas.

## Qué se puede hacer hoy

| Módulo | Función disponible |
|---|---|
| **Agent Studio** | Crear y editar agentes locales con nombres, instrucciones y roles. |
| **Mission Control** | Probar una misión simulada de propuesta, crítica y síntesis, con aportes visibles y cancelación. |
| **Chat DIRECTA** | Explorar el modo individual con un proveedor sintético, sin llamadas de inferencia real. |
| **Cuentas** | Administrar perfiles locales y consultar identidad, modelos y cuotas de Codex si existe una sesión oficial compatible. |
| **Budget Shield** | Revisar el presupuesto observado, las reservas y la admisión preventiva de operaciones. |
| **Diagnóstico** | Comprobar componentes y estado del entorno local. |
| **Lanzador y actualizaciones** | Crear accesos de escritorio y gestionar el arranque, la detención y las revisiones Git aprobadas. |

<p align="center">
  <img src="docs/reports/evidence/recovery-mission-control.png" alt="Mission Control en funcionamiento simulado" width="48%">
  <img src="docs/reports/evidence/recovery-mission-result.png" alt="Resultado simulado de una misión con aportes por etapa" width="48%">
</p>

## Instalación rápida

La interfaz se abre en el navegador, pero Nexus se ejecuta en tu propio equipo. **No necesitas credenciales de IA ni instalar dependencias experimentales para probar la demostración.**

### 1. Requisitos

| Requisito | Detalle |
|---|---|
| Sistema | Linux; Linux Mint es el entorno objetivo. Otros sistemas requieren validación. |
| Python | 3.12, con biblioteca estándar y SQLite. |
| Git | Para descargar el código y consultar actualizaciones. |
| Navegador | Uno moderno, como Firefox, Brave o Chromium. |
| Memoria | 4 GB es el objetivo de diseño, no un requisito de rendimiento certificado. |

Comprueba las herramientas:

```bash
python3 --version
git --version
```

Si usas Linux Mint y faltan las herramientas, puedes instalarlas con el gestor de paquetes de tu distribución. Comprueba que la versión de Python sea compatible antes de seguir.

### 2. Clonar el repositorio

Crea una carpeta de proyectos y descarga únicamente la edición pública:

```bash
mkdir -p ~/Projects
cd ~/Projects
git clone https://github.com/ignacio732828/Nexus-Studio-Public.git
cd Nexus-Studio-Public
```

La carpeta elegida es un ejemplo y se puede cambiar. No es necesario usar `sudo` para clonar ni ejecutar Nexus.

### 3. Iniciar Nexus

Desde la raíz del repositorio:

```bash
python3 -m web.server
```

Abre [http://127.0.0.1:8080](http://127.0.0.1:8080) en tu navegador. Mantén la terminal abierta mientras utilizas la aplicación; pulsa `Ctrl+C` para cerrarla.

### 4. Probar tu primera misión

1. Abre **Agent Studio** y revisa o configura los agentes.
2. Explora **Mission Control** y escribe un objetivo de ejemplo sin datos privados.
3. Observa la propuesta, la crítica y la síntesis de la misión.
4. Prueba el modo individual desde **Chat DIRECTA**.

Los resultados de esta versión son **sintéticos**: permiten evaluar el flujo sin habilitar llamadas reales a modelos.

### 5. Instalar un acceso desde el escritorio (opcional)

En Linux Mint, detén primero cualquier instancia iniciada manualmente. Después:

```bash
python3 -m core.launcher install
python3 -m core.launcher start
```

También puedes abrir Nexus desde el menú de aplicaciones. Para detener la instancia gestionada:

```bash
python3 -m core.launcher stop
```

### Solución rápida de problemas

| Situación | Qué revisar |
|---|---|
| La página no abre | Comprueba que el servidor sigue activo y que estás usando la dirección local correcta. |
| El puerto 8080 está ocupado | Detén la instancia anterior o inicia manualmente con `NEXUS_PORT=8081 python3 -m web.server` y abre `http://127.0.0.1:8081`. |
| Codex no aparece conectado | Comprueba que Codex CLI está instalado y que existe una sesión oficial compatible. No copies archivos de autenticación al proyecto. |
| Quieres usar datos de prueba separados | Define `NEXUS_DATA_DIR` hacia una carpeta local privada antes de ejecutar el servidor. |
| El chat no genera respuestas reales | Es el comportamiento esperado: la ejecución real está bloqueada en esta edición. |

## Estado y hoja de ruta

**Corte de referencia: 18 de diciembre de 2026.** Los siguientes 17 hitos desglosan la [hoja de ruta técnica](docs/ROADMAP.md). El recuento es orientativo y no equivale a un porcentaje de esfuerzo, horas ni preparación para producción.

| Implementados | Parciales / experimentales | Pendientes o bloqueados |
|:---:|:---:|:---:|
| **5 / 17 (29%)** | **5 / 17 (29%)** | **7 / 17 (41%)** |

*10 de 17 hitos tienen una implementación, simulación, experimento o trabajo de validación iniciado. Los siete restantes necesitan nuevas entregas. Los porcentajes están redondeados.*

| # | Hito | Estado actual | Qué falta para cerrarlo |
|---:|---|---|---|
| 1 | Base local y almacenamiento | ✅ Implementado | Mantener compatibilidad, pruebas y persistencia. |
| 2 | Gestión de cuentas y perfiles | ✅ Implementado | Validar cada nuevo proveedor antes de integrarlo. |
| 3 | Budget Shield | ✅ Implementado | Revalidar los costes y límites efectivos antes de activar inferencia. |
| 4 | Agent Studio | ✅ Implementado | Ampliar opciones cuando se incorpore ejecución real. |
| 5 | Lanzador, diagnóstico y actualizador | ✅ Implementado | Completar validación en el equipo Linux de destino. |
| 6 | Identidad, catálogo y cuotas de Codex | 🟡 Condicionado | Verificar con sesiones oficiales compatibles y sin exposición de credenciales. |
| 7 | Chat DIRECTA | 🧪 Simulado | Habilitar un adaptador real solo con permisos, aislamiento y presupuesto comprobados. |
| 8 | Misión de tres roles | 🧪 Simulado | Validar aportes reales, cancelación, límites y trazabilidad. |
| 9 | Agent Lab | 🔬 Experimental | Decidir si un motor adicional aporta valor para flujos más complejos. |
| 10 | Foundation & Continuity 2.0 | 🛠 En desarrollo | Verificar arranque, recursos y estabilidad en Linux Mint. |
| 11 | Agente especializado individual | ⏳ Pendiente | Ejecutar agentes definidos con límites y admisión centralizada. |
| 12 | Equipos y Council configurable | ⏳ Pendiente | Selección manual, roles flexibles y coordinación configurable. |
| 13 | Nexus Connect | 🔒 Bloqueado | Demostrar autorización oficial, identidad, aislamiento, coste y seguridad. |
| 14 | Modelos por agente y equipos multiproveedor | ⏳ Pendiente | Integrar proveedores autorizados y validar sus capacidades. |
| 15 | Selección automática de estrategia | ⏳ Pendiente | Elegir el menor equipo suficiente con evidencia de calidad y coste. |
| 16 | Memoria, herramientas, proyectos y automatización | ⏳ Pendiente | Diseñar permisos, persistencia, auditoría, recuperación y exportación. |
| 17 | Personalización visual avanzada | ⏳ Pendiente | Mejorar accesibilidad y experiencia sin comprometer rendimiento. |

**Cómo leer los estados:** ✅ Implementado en el código actual; 🟡 condicionado por el entorno; 🧪 demostración sin inferencia real; 🔬 experimento aislado; 🛠 validación en curso; ⏳ pendiente; 🔒 requiere resolver controles previos.

### Camino hacia la versión final

1. **Consolidar la base local:** estabilidad, privacidad, consumo de recursos y pruebas.
2. **Completar agentes y equipos:** agente individual, selección manual y Council configurable.
3. **Conectar proveedores reales de manera segura:** autorización, verificación de identidad, límites de gasto y permisos.
4. **Ampliar capacidades:** modelos por agente, estrategias, proyectos, memoria y herramientas.
5. **Validar la entrega:** pruebas funcionales y de seguridad, recuperación y documentación de uso.

No se anuncia una fecha de finalización hasta disponer de evidencia suficiente. El proyecto prioriza la calidad y la seguridad por encima de activar funciones apresuradamente.

## Arquitectura

```text
Nexus-Studio-Public/
├── core/          Lógica de agentes, identidad, presupuesto y orquestación
├── providers/     Adaptadores de proveedores y simulación
├── web/           Servidor local e interfaz web
├── tests/         Pruebas automatizadas
├── scripts/       Herramientas de verificación
├── experiments/  Laboratorio aislado de motores de agentes
└── docs/         Arquitectura, decisiones, hoja de ruta e informes
```

El núcleo utiliza Python y SQLite. La interfaz usa tecnologías web nativas, sin un framework pesado obligatorio; los proveedores se conectan mediante adaptadores. El orquestador mantiene una sola ejecución concurrente y aplica políticas de admisión y presupuesto.

Más detalles en [Arquitectura](docs/ARCHITECTURE.md) y [Decisiones técnicas](docs/decisions/).

## Pruebas y calidad

Desde la raíz del repositorio:

```bash
./scripts/qa.sh
```

La auditoría del 18 de diciembre de 2026 ejecutó **84 pruebas automatizadas con éxito**. La comprobación de sintaxis JavaScript se realiza cuando Node.js está disponible. Las pruebas de navegador requieren Playwright para Python y Chromium; no se consideran aprobadas por el simple resultado de las pruebas unitarias.

Para ejecutarlas si ya tienes esas herramientas instaladas:

```bash
NEXUS_CHROMIUM="$(command -v chromium)" ./scripts/qa.sh
```

Verifica que la ruta de Chromium no esté vacía; si tu ejecutable tiene otro nombre, indica su ruta real. Las pruebas utilizan datos sintéticos.

## Actualizaciones

En un checkout limpio de `main`:

```bash
python3 -m core.updates status
```

Revisa el cambio publicado antes de aplicarlo. Para actualizar, ejecuta `python3 -m core.updates apply` seguido del SHA completo aprobado que coincida con el `main` remoto. El actualizador exige un árbol limpio y un avance rápido; reinicia Nexus después.

## Seguridad y privacidad

- El servidor está diseñado para escuchar en `127.0.0.1`; no se debe exponer directamente a Internet.
- El estado se guarda localmente en `data/` por defecto. Bases de datos, datos de cuentas, credenciales, archivos de entorno y registros privados no forman parte de la distribución.
- La copia pública tiene un historial independiente del desarrollo privado; las capturas y datos de ejemplo se revisaron antes de publicar.
- Los controles de identidad, cuota y presupuesto no sustituyen una autorización real. No se habilitan llamadas de inferencia real ni gasto adicional sin los controles correspondientes.
- No compartas bases de datos locales, archivos de sesión, registros sin revisar ni capturas con información de cuentas reales.

La auditoría de seguridad no constituye una garantía absoluta. Consulta el [informe de la edición pública](docs/reports/Public%20Release.md) y mantén el código y dependencias actualizados. Las contribuciones y modificaciones al repositorio oficial quedan bajo control de su propietario.

## Documentación

| Documento | Contenido |
|---|---|
| [Visión del proyecto](docs/PROJECT.md) | Requisitos, prioridades y restricciones. |
| [Hoja de ruta](docs/ROADMAP.md) | Orden de entregas y dependencias técnicas. |
| [Arquitectura](docs/ARCHITECTURE.md) | Módulos y contratos. |
| [Continuidad](docs/HANDOVER.md) | Estado entregado y contexto para retomar el desarrollo. |
| [Guía para agentes](AGENTS.md) | Reglas del proyecto. |
| [Registro de cambios](CHANGELOG.md) | Evolución del proyecto. |
| [Informes técnicos](docs/reports/) | Evidencias y resultados. |

---

<div align="center">

**Nexus Studio** · Proyecto en desarrollo

Construido con una prioridad: que la coordinación de IA sea útil, comprensible y controlable.

</div>
