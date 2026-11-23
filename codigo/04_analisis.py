# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: consultar log_ejecucion.txt de 01 y 02 (UTC)
"""Control descriptivo reproducible (NO estimación econométrica definitiva)."""
from __future__ import annotations
import pandas as pd
from comun import PROCESADOS,SALIDAS,registrar,iniciar_carpetas


def main():
    iniciar_carpetas()
    ruta=PROCESADOS/'panel_preliminar_solo_archivos_extraccion.csv'
    if not ruta.exists():
        raise SystemExit('Falta panel generado por 03_limpieza_datos.py')
    df=pd.read_csv(ruta,parse_dates=['fecha'])
    if df.empty:
        registrar('SIN RESULTADOS: las muestras de prueba no tienen fechas comunes para formar panel. No se fabrican tablas.')
        return
    medidas=['Y_tir','X1_tasa_corporativa','X2_plazo','X3_bono_soberano','X4_tasa_referencia']
    df[medidas].describe().to_csv(SALIDAS/'estadisticas_preliminares.csv')
    calendario=pd.DataFrame({'mes':pd.period_range('2020-01','2025-12',freq='M').astype(str)})
    calendario['tiene_fecha_comun']=calendario.mes.isin(set(df.mes))
    calendario.to_csv(SALIDAS/'control_72_meses_solo_automaticos.csv',index=False)
    registrar(f'Análisis descriptivo: {len(df)} filas; {df.fecha.nunique()} fechas; {calendario.tiene_fecha_comun.sum()}/72 meses')
    print('Esto NO acredita aún la procedencia de todos los HTML ni la clasificación de ISIN.')

if __name__=='__main__':main()
