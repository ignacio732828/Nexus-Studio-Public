# Refuerzo preventivo de privacidad de Git

## Alcance

Cambios de higiene de archivos locales; no se modifica el código de ejecución, ningún dato local, credencial ni historial Git. El repositorio permanece privado durante la preparación de cualquier publicación. No se autoriza inferencia, coste ni CI remota.

## Cambios

- Ampliación de `.gitignore` para bases y auxiliares SQLite, logs, credenciales locales, claves, entornos de proveedor, copias, exportaciones, perfiles de navegador y capturas privadas.
- No se excluyen globalmente JSON, Markdown o PNG: los recursos legítimos del proyecto permanecen disponibles.
- Las plantillas de configuración futuras deben revisarse y contener exclusivamente valores de ejemplo antes de exceptuarlas.

## Validación

Se creó un repositorio temporal independiente para `git check-ignore --no-index`. Los 21 ejemplos sensibles se excluyeron; los 7 ejemplos legítimos se conservaron. La propuesta no coincide con ninguna de las 118 rutas versionadas únicas inventariadas en las siete ramas originales a la fecha de revisión. No se ejecutó la aplicación: el cambio no altera su comportamiento.

| Criterio | Resultado |
|---|---|
| Estado SQLite y auxiliares | Cubierto |
| Credenciales, claves y archivos de entorno de ejemplo de la prueba | Cubierto |
| Copias y exportaciones en directorios designados | Cubierto |
| Archivos legítimos del repositorio | Preservados |
| Retirar datos ya existentes del historial | Fuera de este cambio; pendiente de autorización y respaldo |
| Publicación | No autorizada hasta una nueva auditoría y decisión expresa |

## Continuidad

No confundir reglas de exclusión con saneamiento del historial: Git conserva datos ya versionados. Antes de una eventual publicación, verificar correo de commits, referencias históricas, permisos, capturas, documentación y escaneo de secretos. Una reescritura requiere revisión, respaldo íntegro y coordinación de las ramas y pull requests; no forma parte de este PR.
