# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)
"""Utilidades comunes: rutas relativas, fechas, logs y conservación de fuentes."""
from __future__ import annotations
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CRUDOS = RAIZ / 'datos_crudos'
PROCESADOS = RAIZ / 'datos_procesados'
SALIDAS = RAIZ / 'salidas'
LOG = RAIZ / 'log_ejecucion.txt'
FECHA_INICIO = '2020-01-01'
FECHA_CORTE = '2025-12-31'
AGENTE = 'UNCP-FinanzasI-Temario93/1.0 (investigacion academica)'
MESES = {'ene':1,'feb':2,'mar':3,'abr':4,'may':5,'jun':6,
         'jul':7,'ago':8,'sep':9,'set':9,'oct':10,'nov':11,'dic':12}

def iniciar_carpetas():
    for ruta in (CRUDOS, PROCESADOS, SALIDAS):
        ruta.mkdir(parents=True, exist_ok=True)

def registrar(texto):
    marca = datetime.now(timezone.utc).isoformat()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(f'{marca} | {texto}\n')
    print(f'{marca} | {texto}')

def sha256_bytes(datos):
    return hashlib.sha256(datos).hexdigest()

def guardar_crudo_sin_sobrescribir(ruta:Path, datos:bytes):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if ruta.exists():
        anterior = ruta.read_bytes()
        if anterior != datos:
            raise ValueError(f'ARCHIVO ORIGINAL DIFERENTE: {ruta.name}. No se sobrescribe.')
        registrar(f'Crudo idéntico; se conserva {ruta.name}, SHA256={sha256_bytes(datos)}')
        return
    ruta.write_bytes(datos)
    registrar(f'Crudo guardado {ruta.name} | bytes={len(datos)} SHA256={sha256_bytes(datos)}')

def convertir_fecha_bcrp(valor):
    m = re.fullmatch(r'(\d{1,2})\.([A-Za-z]{3})\.(\d{2}|\d{4})', str(valor).strip())
    if not m:
        raise ValueError(f'Fecha BCRP inesperada: {valor}')
    dia, mes, anio = m.groups()
    if mes.lower() not in MESES:
        raise ValueError(f'Mes BCRP inesperado: {valor}')
    if len(anio)==2:
        anio = '20'+anio
    return pd.Timestamp(int(anio),MESES[mes.lower()],int(dia))

def convertir_numero(valor):
    if str(valor).strip().lower() in ('n.d.','-','nan','none',''):
        return float('nan')
    s = str(valor).strip().replace('%','').replace(' ','')
    if ',' in s and '.' not in s:
        s=s.replace(',','.')
    return float(s)
