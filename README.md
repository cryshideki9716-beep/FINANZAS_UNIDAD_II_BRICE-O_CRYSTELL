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

## Ejecutar en Visual Studio Code
Desde la raíz del proyecto, usar:

```powershell
python -m pip install -r requirements.txt
python codigo/04_analisis.py
```

Se espera: 1,081 ISIN-mes, 17 ISIN, serie 72 meses, regresión 70 meses, R² ajustado de modelo B ≈ 0.629217. Se generan tablas/gráficos en `salidas/analisis_integrado_VERIFICACION/`.

**No volver a ejecutar 01, 02 ni 03 de inmediato**: conservamos las fuentes y el panel ya validados numéricamente; una extracción nueva podría cambiar el estado de los datos y no es necesaria para verificar 04. Para exigir reproducibilidad **de extremo a extremo** desde crudos debe comprobarse y ajustarse la correspondencia entre los scripts 02/03 y el panel reconstruido.

## Google Colab
Subir el `.ipynb` a Colab y usar «Entorno de ejecución → Ejecutar todo». El cuaderno reproduce el modelo principal de forma autónoma.

## GitHub y entrega
- No publicar todavía datos originales potencialmente sujetos a derechos, datos personales, tokens ni documentos de fuentes sin revisar las condiciones de uso.
- La carpeta puede conservarse **privada** y usarse como base de validación.
- Mantener historial real de commits en las tres fechas solicitadas, sin falsear fechas. Los commits de repositorios diferentes no se acumulan automáticamente.
- Añadir al README definitivo nombres/matrícula y versiones de bibliotecas según la consigna; evitar publicar identificadores sensibles fuera de un repositorio privado.
- En el artículo, cada fuente debe sustentar al menos una tabla o figura.

## Limitaciones
No causalidad; tres emisores de un solo sector; estimación en diferencias; heterocedasticidad con errores HAC; pruebas de integración no concluyentes para ciertas series; evidencia histórica individual de ISIN pendiente.

## Identificacion de entrega - Unidad II

- Estudiante: Briceño León Crystell Hideki
- Matrícula: 2024200485D
- Tema: 93
- Período: enero de 2020 a diciembre de 2025
- CSV procesado: datos_procesados/datos_procesados_2024200485D.csv
- Observaciones: 1081
- Columnas: 10
- SHA-256: 046f1afbcb5ec4323c2ab81b0d1bfeee256b22821f285a4c4fdcb8bbd1d3f19f
- GitHub: https://github.com/cryshideki9716-beep/FINANZAS_UNIDAD_II_BRICE-O_CRYSTELL.git
- Reconstrucción: python codigo/03_limpieza_datos.py --reconstruir-sbs
- Análisis: python codigo/04_analisis.py

La reconstrucción numérica está verificada; subsisten reservas documentales de clasificación por ISIN.
