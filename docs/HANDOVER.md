# Continuidad de la edición pública

Esta edición independiente conserva el código estable y las protecciones preventivas de archivos locales, sin importar la historia Git del desarrollo privado. No contiene bases de datos ni cuentas reales. Los informes históricos son técnicos, con referencias al historial original omitidas.

## Estado

Agent Studio permite guardar y editar agentes locales. Mission Control y Chat DIRECTA ejecutan pruebas sintéticas deterministas; perfiles, identidad/catálogo/cuotas en lectura, Budget Shield, diagnóstico, lanzador y actualizador están implementados. La lectura de identidad real requiere una sesión local oficial. No se habilita inferencia real.

## Restricciones

Mantener localhost, concurrencia de una ejecución, datos de usuario excluidos de Git, controles de identidad, presupuesto y permisos. Consultar [AGENTS.md](../AGENTS.md), [arquitectura](ARCHITECTURE.md) y [hoja de ruta](ROADMAP.md). Las ramas experimentales no consolidadas se conservan separadas de esta edición estable.

## Verificación

Consultar [README](../README.md), ejecutar `./scripts/qa.sh` con datos sintéticos y validar los cambios en el entorno de destino. No compartir archivos de autenticación, bases locales, volcados de errores con datos privados o capturas de cuentas reales.
