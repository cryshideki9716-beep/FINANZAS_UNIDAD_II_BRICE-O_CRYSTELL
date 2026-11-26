# FINANZAS UNIDAD II — Tema 93

**Financiamiento bancario frente al mercado de capitales en el Perú (2020–2025)**

**Estado:** reproducción econométrica verificada; cierre documental de bonos aún pendiente. Esta carpeta NO implica certificación final de todos los ISIN.

## Estructura exigida
- `codigo/01_extraccion_api.py`: origen API BCRPData, conserva respuestas crudas.
- `codigo/02_scraping_web.py`: automatización y auditoría de las descargas de bonos de la SBS. Se verificaron 72 meses del período 2020–2025 mediante evidencias HTTP y SHA-256. Los scripts auxiliares se conservan en `codigo/auxiliares/`.
- `codigo/03_limpieza_datos.py`: pipeline de limpieza histórica desde crudos. El control de clasificación documental aún impide declarar base FINAL. No usar `--final` sin evidencias verificadas.
- `codigo/04_analisis.py`: **ejecutable ahora**, análisis principal en diferencias con ponderación igual de 3 emisores, coeficientes HAC, diagnóstico, gráficos y tablas. Prioriza el CSV de reconstrucción nueva.
- `codigo/auxiliares/`: scripts históricos y controles conservados como respaldo, sin sobreescritura.
- `datos_crudos/`: descargas originales SBS y JSON BCRP. No modificar.
- `datos_procesados/`: datos macro y panel histórico, para contraste.
- `salidas/`: panel SBS reconstruido y resultados analíticos.
- `diccionario_variables.md`: definición, unidad, frecuencia y origen por variable.
- `FINANZAS_UNIDAD_II_COLAB_MODELO_PRINCIPAL.ipynb`: cuaderno autocontenido verificado en Colab.
- `.env.example`, `requirements.txt`, `log_ejecucion.txt`: archivos adicionales requeridos.

- `codigo/05_exportar_excel.py`: genera una hoja Excel con 1,081 registros, 17 ISIN, 72 meses y 10 columnas.

## Ejecutar en Visual Studio Code
Desde la raíz del proyecto, usar:

```powershell
python -m pip install -r requirements.txt
python codigo/04_analisis.py
```

Se espera: 1,081 ISIN-mes, 17 ISIN, serie 72 meses, regresión 70 meses, R² ajustado de modelo B ≈ 0.629217. Se generan tablas/gráficos en `salidas/analisis_integrado_VERIFICACION/`.

**No volver a ejecutar 01, 02 ni 03 de inmediato**: conservamos las fuentes y el panel ya validados numéricamente; una extracción nueva podría cambiar el estado de los datos y no es necesaria para verificar 04. Para exigir reproducibilidad **de extremo a extremo** desde crudos debe comprobarse y ajustarse la correspondencia entre los scripts 02/03 y el panel reconstruido.

## Exportación y reproducibilidad

- El script `codigo/05_exportar_excel.py` genera `datos_procesados/base_datos_finanzas_ii_PRELIMINAR.xlsx` automáticamente.
- Los 72 archivos XLSX de la SBS y sus evidencias se conservan localmente en `salidas/descargas_nuevas_bonos_sbs/` y en la carpeta de prueba de enero de 2020.
- Los archivos XLSX originales SBS no se publicaron en GitHub.
- Se comprobó la ejecución de `codigo/04_analisis.py` desde la copia del repositorio: 70 observaciones y R² ajustado del modelo B de 0.629217.
- El cuaderno Google Colab reproduce los resultados econométricos principales.
- La reproducción completa desde los XLSX originales requiere disponer de las descargas y evidencias locales.
- La clasificación documental individual de los 17 ISIN continúa pendiente.
## Google Colab
Subir el `.ipynb` a Colab y usar «Entorno de ejecución → Ejecutar todo». El cuaderno reproduce el modelo principal de forma autónoma.

## GitHub y entrega
- No publicar todavía datos originales potencialmente sujetos a derechos, datos personales, tokens ni documentos de fuentes sin revisar las condiciones de uso.
- La carpeta puede conservarse **privada** y usarse como base de validación.
- Mantener historial real de commits en las tres fechas solicitadas, sin falsear fechas. Los commits de repositorios diferentes no se acumulan automáticamente.
- Añadir al README definitivo nombres/matrícula y versiones de bibliotecas según la consigna; evitar publicar identificadores sensibles fuera de un repositorio privado.
- En el artículo, cada fuente debe sustentar al menos una tabla o figura.

## Entorno utilizado en la verificación

- Python: 3.14.0
- pandas: 3.0.6
- NumPy: 2.5.3
- Matplotlib: 3.11.2
- statsmodels: 0.15.0
- XlsxWriter: 3.3.4

Estas versiones corresponden al entorno local comprobado. Para instalar las dependencias del proyecto, consultar `requirements.txt`.
## Limitaciones
No causalidad; tres emisores de un solo sector; estimación en diferencias; heterocedasticidad con errores HAC; pruebas de integración no concluyentes para ciertas series; evidencia histórica individual de ISIN pendiente.


