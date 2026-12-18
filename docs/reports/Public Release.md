# Edición pública: revisión de privacidad

Esta edición es una instantánea del código estable, independiente del repositorio de desarrollo y de su historial anterior. Los datos locales, credenciales, cuentas, consumo y conversaciones no forman parte de los archivos distribuidos. Las ramas de trabajo no consolidadas no se incorporan.

## Revisión
- 95 archivos de la instantánea: 78 textos y 17 PNG. Se adaptaron 16 documentos, retirando enlaces e identificadores del historial anterior y detalles personales; el resto de los 79 archivos conserva su hash original.
- 17 capturas comprobadas por hash, OCR y metadatos PNG: no se detectaron coincidencias de correos, nombres buscados, claves reconocibles o rutas personales. OCR y patrones no son una garantía absoluta.
- Se amplió `.gitignore` para bases locales, archivos auxiliares, credenciales, claves, logs, copias, exportaciones y perfiles de navegador. No se añadió ni ejecutó inferencia real.
- 84 pruebas automatizadas aprobadas, compilación Python y sintaxis JavaScript correctas. La prueba adicional de navegador no pudo completarse en el entorno de auditoría porque falta el binario ejecutable de Chromium; se conservó el código sin modificaciones.
- Se conserva una línea en blanco al final de un archivo fuente original; la copia no altera el código de ejecución.

## Publicación y continuidad

El nuevo historial se verifica antes de publicar. No reutilizar referencias del historial privado ni subir las bases locales. Mantener el acceso de escritura limitado a las cuentas e integraciones autorizadas. Este informe no acredita una auditoría dinámica completa ni una garantía absoluta de anonimato. Revisar cualquier futura contribución, captura o diagnóstico antes de publicar.
