# Incidencias técnicas de fuentes (registro preliminar)

- **SBS / tasas corporativas:** según pruebas del cuaderno, la extracción con Playwright desde Google Colab devolvió HTTP 403. En Chrome se observó una respuesta de protección `/_Incapsula_Resource` en lugar del archivo esperado. No se intentó evadir la protección.
- **BCRP / PDF cuadro 22-2025:** una prueba en Colab devolvió HTTP 200 con cuerpo HTML de `Request unsuccessful. Incapsula incident ID`, no un PDF válido. No constituye descarga satisfactoria.
- **SBS / informes PDF:** en Colab sí se descargó por programa un informe mensual de junio de 2025; esa tasa `Corporativos MN = 5.70%` no puede sustituir X1 del 30/06/2025 `5.77%` sin validar definición y periodo.
- **SBS / HTML existentes:** algunas tasas del cuaderno antiguo correspondían a préstamos a más de 360 días, no al agregado `Corporativos — Promedio`. Se corrigieron selectores del lector; falta cruzar log de descarga de cada archivo y nombre con fecha publicada.
- **SBS / archivos manuales:** los XLSX descargados manualmente NO deben participar en `datos_procesados` entregados como extracción propia. Se conservarán separados únicamente para cotejo de valores.

## Próximo paso

Pedir a SBS un método de descarga histórico oficial permitido para el mismo indicador exacto. De continuar el bloqueo, presentar al docente la URL, fecha y hora exacta de pruebas, códigos HTTP, captura y solicitud formal de vía sustituta **antes del límite de 5 días calendario previo al EXANTE**.

**Este documento es preliminar.** Completar con fechas/horas originales a partir de `log_ejecucion.txt` y capturas ya guardadas. No inventar respuestas HTTP ni permisos.
