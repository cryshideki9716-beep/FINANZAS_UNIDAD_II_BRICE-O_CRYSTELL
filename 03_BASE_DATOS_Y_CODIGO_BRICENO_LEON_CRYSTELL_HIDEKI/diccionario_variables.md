# Diccionario de variables — Finanzas Unidad II

Los valores de tasas ya se expresan en unidades porcentuales: **6.50 representa 6.50 %**, no debe aplicarse formato `%` automáticamente en Excel.

| Variable | Definición | Unidad | Frecuencia | Fuente exacta / serie | Procedencia |
|---|---|---|---|---|---|
| mes | Periodo de observación | AAAA-MM | Mensual | Panel SBS/BCRP (fecha común) | SBS / BCRP |
| ISIN | Identificador único de la emisión de bono | Código ISIN | ISIN-mes | Vector de bonos SBS; verificación documental pendiente | SBS / BVL |
| emisor_documentado | Emisor corporativo normalizado | Texto | ISIN-mes | Documentos de emisión; equivalencia ENEL/PLUZ | Documentación emisores |
| Y_tir | Rendimiento al vencimiento del bono corporativo | Puntos porcentuales anuales (6.5 = 6.5 %) | ISIN-mes; agregada a mes | Vector de valorización de bonos | SBS |
| X1_tasa_corporativa_largo_plazo | Tasa bancaria de crédito corporativo >360 días | Puntos porcentuales anuales | Mensual | PN07804NM | API BCRPData |
| X2_plazo | Plazo restante del bono al mes de observación | Años | ISIN-mes; agregada a mes | Fechas y datos de la emisión | SBS/documentos de emisión |
| X3_bono_soberano | Rendimiento de referencia de deuda soberana | Puntos porcentuales anuales | Mensual | PD31893DD | API BCRPData |
| X4_tasa_referencia | Tasa de referencia del BCRP | Puntos porcentuales anuales | Mensual | PD12301MD | API BCRPData |
| n_cotizaciones | Cantidad de registros/valorizaciones de origen utilizados | Conteo | ISIN-mes | Vector de valorización | SBS |
| fuente_documental_url | Enlace de referencia documental del instrumento o emisor | URL | ISIN-mes | Documentos de emision y fuentes institucionales | BVL, SMV y emisores; sujeto a verificacion documental |

**Integración:** periodo `mes` para X1, X3 y X4; par `mes + ISIN` en el panel de bonos. La serie principal agrega primero por emisor y después pondera por igual a ENEL/PLUZ, ENGIE y Luz del Sur.

**Precaución:** el reconocimiento de todos los ISIN y su vigencia histórica no están totalmente certificados; no interpretar valorizaciones como operaciones transadas.

**Puntos de acceso:**
- BCRPData — X1 (PN07804NM): https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN07804NM/json
- BCRPData — X3 (PD31893DD): https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD31893DD/json
- BCRPData — X4 (PD12301MD): https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD12301MD/json
- SBS — Portal institucional: https://www.sbs.gob.pe/

- SBS - Vector historico de precios: https://www.sbs.gob.pe/app/pp/vectorprecios/n_vector_precios/VectorPrecios/ConsultaHistorica
