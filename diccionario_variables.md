# Diccionario provisional de variables — Tema 93

| Variable | Definición de trabajo | Unidad | Frecuencia de origen | Fuente / URL |
|---|---|---|---|---|
| Y_tir | TIR de instrumentos SBS, pendiente clasificación definitiva por ISIN | % anual | diaria del Vector de Precios | SBS Vector: https://www.sbs.gob.pe/app/pp/vectorprecios/Vector_Consulta_Historica.asp |
| X1_tasa_corporativa | Corporativos — Promedio — Moneda Nacional — últimos 30 días útiles | % anual | fecha de publicación SBS | https://www.sbs.gob.pe/app/pp/EstadisticasSAEEPortal/Paginas/TIActivaTipoCreditoEmpresa.aspx?tip=B |
| X2_plazo | Fecha de vencimiento menos fecha del vector, /365.25 | años | diaria por instrumento | SBS Vector de Precios |
| X3_bono_soberano | Serie BCRP PD31893DD; verificar etiqueta exacta en su metadato | % (ver etiqueta oficial) | diaria | https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD31893DD/json/2020-01-01/2025-12-31/esp |
| X4_tasa_referencia | Serie BCRP PD12301MD; verificar etiqueta exacta en su metadato | % (ver etiqueta oficial) | diaria publicada | https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD12301MD/json/2020-01-01/2025-12-31/esp |
| fecha | Llave temporal de unión | fecha | diaria | todas |
| ISIN | Identificador único de instrumento | código | por instrumento | SBS Vector |

**Pendiente:** verificar títulos exactos de las series BCRP y unidades en la documentación oficial; determinar universo de bonos corporativos no financieros y definir agregación mensual homogénea.
