# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)
"""Descarga JSON oficial de dos series BCRP, 2020-2025; no altera originales."""
from __future__ import annotations
import argparse
import json
import time
import requests
from comun import (RAIZ, CRUDOS, AGENTE, FECHA_INICIO, FECHA_CORTE,
                   iniciar_carpetas, guardar_crudo_sin_sobrescribir, registrar)

BASE = 'https://estadisticas.bcrp.gob.pe/estadisticas/series/api/'
SERIES = {'PD31893DD': 'X3_bono_soberano', 'PD12301MD': 'X4_tasa_referencia'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solo',choices=['PD31893DD','PD12301MD'],help='Serie a descargar')
    parser.add_argument('--anio',type=int,choices=list(range(2020,2026)),help='Año individual; por defecto todos')
    args=parser.parse_args()
    iniciar_carpetas()
    sesion=requests.Session()
    sesion.headers.update({'User-Agent':AGENTE, 'Accept':'application/json'})
    for serie in ([args.solo] if args.solo else list(SERIES)):
        for anio in ([args.anio] if args.anio else list(range(2020,2026))):
            inicio=max(FECHA_INICIO,f'{anio}-01-01')
            fin=min(FECHA_CORTE,f'{anio}-12-31')
            url=f'{BASE}{serie}/json/{inicio}/{fin}/esp'
            time.sleep(1.2)
            try:
                resp=sesion.get(url,timeout=45)
                registrar(f'API BCRP serie={serie} anio={anio} HTTP={resp.status_code} bytes={len(resp.content)} url={url}')
                resp.raise_for_status()
                dato=resp.json()
                if not isinstance(dato.get('periods'),list):
                    raise ValueError('La respuesta no contiene periods[]; no guardar como JSON válido')
                ruta=CRUDOS/f'BCRP_{serie}_{anio}.json'
                guardar_crudo_sin_sobrescribir(ruta,resp.content)
                registrar(f'API BCRP OK {serie} {anio}: {len(dato["periods"])} periodos')
            except (requests.RequestException, ValueError, json.JSONDecodeError) as e:
                registrar(f'INCIDENCIA API BCRP {serie} {anio}: {e}')
                raise SystemExit('Detenido sin fabricar datos; revisar log.') from e
    print('Extracción API completada. Continúa con 03_limpieza_datos.py')

if __name__=='__main__':main()
