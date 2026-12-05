# FINANZAS I — UNIDAD II — TEMA 93

## Financiamiento bancario frente al mercado de capitales en el Perú, 2020–2025

Universidad Nacional del Centro del Perú
Facultad de Economía
Finanzas I (055D) — Semestre 2026-II
Autora: Crystell Hideki Briceño León

## 1. Estado de la investigación

Investigación académica con extracción automatizada, reconstrucción de datos, análisis econométrico y reproducción local verificada.

Actualización técnica: 29 de noviembre de 2026.

La base conserva su condición provisional respecto de la certificación documental externa completa.

## 2. Características de la base de datos

- Periodo: enero de 2020 a diciembre de 2025.
- Observaciones ISIN-mes: 1081.
- Instrumentos: 17.
- Emisores identificados: 4.
- Cobertura temporal: 72 meses.
- Columnas: 10.
- Valores nulos: 0.
- Duplicados ISIN-mes: 0.
- Serie econométrica principal: 3 emisores.
- Observaciones de regresión: 70.
- R2 ajustado del modelo B: 0.629217.

El CSV académico reproduce exactamente el contenido del panel reconstruido de referencia.

## 3. Fuentes oficiales

Banco Central de Reserva del Perú — BCRPData:
- PN07804NM: tasa de crédito corporativo de largo plazo.
- PD31893DD: rendimiento de bonos soberanos.
- PD12301MD: tasa de referencia.

https://estadisticas.bcrp.gob.pe/estadisticas/series/api/

Superintendencia de Banca, Seguros y AFP — SBS:
Vector histórico de precios y valorizaciones de bonos.

https://www.sbs.gob.pe/app/pp/vectorprecios/n_vector_precios/VectorPrecios/ConsultaHistorica

Fuentes documentales complementarias:
SMV, BVL, CAVALI y documentos oficiales de los emisores.

## 4. Variables de investigación

- Y: rendimiento al vencimiento de los bonos corporativos.
- X1: tasa bancaria de crédito corporativo de largo plazo.
- X2: plazo restante del bono, expresado en años.
- X3: rendimiento del bono soberano.
- X4: tasa de referencia del BCRP.

Las definiciones, unidades y frecuencias se documentan en diccionario_variables.md.

## 5. Estructura del proyecto

- codigo/01_extraccion_api.py: extracción automatizada BCRP.
- codigo/02_scraping_web.py: extracción y auditoría SBS.
- codigo/03_limpieza_datos.py: limpieza y reconstrucción.
- codigo/04_analisis.py: análisis econométrico.
- codigo/comun.py: funciones compartidas.
- codigo/auxiliares/: controles y procedimientos históricos.
- datos_crudos/: archivos originales.
- datos_procesados/: bases procesadas.
- salidas/: resultados y evidencias.
- auditoria_cierre/: procedimientos de reproducción.
- requirements.txt: dependencias.
- diccionario_variables.md: documentación de variables.
- log_ejecucion.txt: registro de ejecución.
- .env.example: plantilla de configuración.

## 6. Entorno de ejecución verificado

Python 3.14.0

Dependencias registradas:

- html5lib==1.1
- matplotlib==3.11.2
- numpy==2.5.3
- openpyxl==3.1.5
- pandas==3.0.6
- playwright==1.65.2
- python-dotenv==1.2.4
- requests==2.34.2
- statsmodels==0.15.0

La comprobación pip check no reportó dependencias incompatibles en el entorno utilizado.

Instalación:

    python -m pip install -r requirements.txt

La prueba de un entorno completamente limpio constituye una comprobación adicional.

## 7. Reproducción local

Desde la raíz de la carpeta 3:

    python auditoria_cierre/verificar_reproduccion.py

La auditoría reconstruye y contrasta los datos utilizando los archivos originales archivados, en un entorno temporal.

Resultado observado el 29/11/2026:

    REPRODUCCION LOCAL OK

Para ejecutar el análisis:

    python codigo/04_analisis.py

No es necesario descargar nuevamente los 72 meses para reproducir los resultados archivados.

## 8. Demostración de extracción en vivo

### API BCRP

Prueba ejecutada satisfactoriamente el 29/11/2026:

    python codigo/01_extraccion_api.py --solo PN07804NM --anio 2025

Resultado:
- 12 meses válidos.
- Archivo JSON original guardado.
- SHA-256 registrado.
- Extracción API completada.

### Web scraping SBS

Prueba ejecutada satisfactoriamente el 29/11/2026 en una carpeta independiente.

    python codigo/02_scraping_web.py --desde 2025-12 --cantidad 1 --condiciones-revisadas --autorizar-descarga-nueva

Resultado:
- Respuesta HTTP 200.
- 3555 registros.
- 22 fechas de valorización.
- Archivo XLSX y evidencia JSON.
- Manifiesto y SHA-256 registrados.

Evidencias conservadas en salidas/DEMO_SBS_EN_VIVO/.

Ejecutar una nueva demostración solamente en una copia independiente, después de revisar las condiciones de acceso. No sobrescribir archivos existentes ni forzar solicitudes ante restricciones.

## 9. Validaciones realizadas

- Auditoría de integridad de los 72 archivos SBS.
- Reconstrucción de 1081 observaciones ISIN-mes.
- Correspondencia entre el CSV académico y el panel de referencia.
- Cotejo de 10 observaciones desde respaldos SBS y BCRP.
- Contraste numérico de 50 valores de las variables del modelo.
- Control de cobertura histórica de los 17 ISIN.
- Control de vigencia diaria.
- Sensibilidad a valorizaciones en feriados.
- Contraste documental de emisores y vencimientos.
- Reproducción econométrica local.
- Pruebas de extracción automatizada en vivo.

Evidencias complementarias:

- salidas/COTEJO_10_OBSERVACIONES_RESPALDOS.csv
- salidas/COBERTURA_HISTORICA_17_ISIN.csv
- salidas/control_documental_17_isin_NO_FINAL/
- salidas/control_11_cierre_documental_NO_FINAL/
- salidas/control_12_sensibilidad_feriados_NO_FINAL/
- salidas/DEMO_SBS_EN_VIVO/

## 10. Metodología econométrica

El modelo principal utiliza una serie mensual construida mediante ponderación igual de tres emisores del sector eléctrico: ENEL/PLUZ, ENGIE Energía Perú y Luz del Sur.

La estimación utiliza primeras diferencias y errores estándar robustos HAC. El modelo B incorpora un rezago de la variable dependiente transformada.

El panel contiene 1081 registros ISIN-mes, pero estos no equivalen a 1081 periodos macroeconómicos independientes.

## 11. Google Colab

El notebook FINANZAS_UNIDAD_II_COLAB_MODELO_PRINCIPAL.ipynb se conserva en el repositorio académico.

Permite reproducir el modelo principal. Utilizar la opción Ejecutar todo de Google Colab.

## 12. Limitaciones

- Los resultados representan asociaciones estadísticas, no efectos causales.
- La muestra principal corresponde a tres emisores del sector eléctrico.
- Existe concentración de instrumentos en ENEL/PLUZ.
- La inferencia HAC no elimina problemas de endogeneidad o no estacionariedad.
- Las valorizaciones SBS no equivalen necesariamente a operaciones negociadas.
- El cotejo de diez observaciones se realizó desde respaldos oficiales archivados.
- Subsisten reservas sobre la certificación documental externa completa de los instrumentos.
- La demostración de extracción en vivo no certifica retroactivamente el origen de las descargas antiguas.
- La correspondencia individual de todas las tablas y figuras del artículo y los encabezados de todos los auxiliares requiere comprobación específica.

Por estas razones se conserva la denominación NO_FINAL del panel de referencia.

## 13. Repositorio académico

https://github.com/cryshideki9716-beep/FINANZAS_UNIDAD_II_BRICE-O_CRYSTELL

## 14. Dashboard interactivo

https://cryshideki9716-beep.github.io/briceno-crystell-finanzas-research/dashboard.html

## 15. Conservación y publicación

Los archivos originales deben conservarse sin modificaciones.
El historial de commits corresponde a fechas reales de trabajo.
Antes de publicar, revisar datos personales, credenciales y permisos de redistribución de documentos y archivos de terceros.

Proyecto académico — UNCP — Facultad de Economía — Finanzas I — Unidad II — 2026-II.


## 16. Integridad de la base entregada

- Archivo: datos_procesados/datos_procesados_2024200485D.csv
- SHA-256: 046f1afbcb5ec4323c2ab81b0d1bfeee256b22821f285a4c4fdcb8bbd1d3f19f
- Base conservada sin modificaciones.
- Dependencias consolidadas en requirements.txt.
- El listado consolidado complementa el entorno historico de la seccion 6.
- La instalacion en un entorno limpio requiere una prueba independiente.

- Registro de incidencias y limitaciones: incidencias_fuente.md


## 17. Exportacion complementaria de datos crudos

- Script: codigo/05_exportar_datos_crudos.py
- Archivo: datos_crudos/datos_crudos_2024200485D.csv
- Archivos XLSX SBS: 72.
- Archivos JSON BCRP: 14.
- Filas SBS exportadas: 311282.
- Periodos BCRP exportados: 3276.
- Registros de metadatos: 14.
- Total de registros: 314572.
- SHA-256: 22a89342245929815d32d89f0b12d94f3c6c367ffc05bd1f8ba09f7ea5602058
- Tamano MiB: 105.17

El CSV es una representacion complementaria de los originales
XLSX y JSON, no una descarga CSV nativa.
Incluye encabezados, metadatos y registros de origen.
Los 84 XLS historicos se conservan como respaldo independiente.
No se aplican filtros economicos ni imputaciones.

Generacion local, sin Internet:

    python codigo/05_exportar_datos_crudos.py

El exportador protege el CSV existente contra sobreescritura.
Para regenerarlo, utilizar una copia de prueba sin dicho CSV.

## 18. Parametros temporales

FECHA_INICIO = 2020-01-01
FECHA_CORTE = 2025-12-31

Los scripts 01 y 03 importan estas constantes desde codigo/comun.py.
Los scripts 02 y 04 declaran los mismos limites temporales.
No se utilizan fechas dinamicas para definir el periodo de estudio.

## 19. Control documental

- Diccionario actualizado para las 10 columnas.
- Registro de incidencias: incidencias_fuente.md.
- Se mantienen las limitaciones de certificacion documental externa.
- La base econometrica original permanece sin modificaciones.


## 20. Verificacion final en Windows

Fecha de comprobacion: 05/12/2026.
Python: 3.14.0.

- Instalacion independiente de las 13 dependencias: OK.
- Compatibilidad e importaciones: OK.
- Auditoria SBS: 72 de 72 meses.
- Panel reconstruido: 1081 observaciones.
- Instrumentos: 17 ISIN.
- Cobertura: 72 meses.
- Observaciones de regresion: 70.
- R2 ajustado del modelo B: 0.629217472767837.
- SHA-256 del panel reconstruido: identico al entregado.
- Reconstruccion sin panel historico anterior: OK.
- Nuevas descargas de datos financieros: ninguna.

Evidencias:

- salidas/REPRODUCCION_FINAL_WINDOWS_20261205/
- salidas/REPRODUCCION_SIN_PANEL_HISTORICO_20261205/

Reproduccion local:

    python auditoria_cierre/verificar_reproduccion.py

La instalacion limpia y la reproduccion local fueron satisfactorias.
Se mantienen las limitaciones de certificacion documental externa,
cotejo oficial en vivo y acreditacion de fechas originales de extraccion.

Los resultados econometricos originales no fueron modificados.


## 21. Evidencias de demostracion

Extracciones programaticas realizadas el 29/11/2026:

- BCRP: salidas/DEMO_BCRP_EN_VIVO/
- SBS: salidas/DEMO_SBS_EN_VIVO/

Los archivos de demostracion se conservan por separado.
No intervienen en la reconstruccion de la base econometrica.

## 22. Descarga del repositorio con Git LFS

El CSV complementario de datos crudos se administra mediante Git LFS.

Despues de clonar el repositorio, ejecutar:

    git lfs install
    git lfs pull

Comprobar el SHA-256 del CSV antes de utilizarlo.
El ZIP academico debe contener el archivo completo, no el puntero LFS.
