# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)
# Finanzas I — Unidad II. Auditoría de DESCARGAS NUEVAS SBS (2020-2025).
# No descarga nada, no copia ni reescribe originales, no genera datos económicos.
# El objetivo es generar un inventario verificable de los 72 archivos obtenidos programáticamente.
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

URL_OFICIAL = 'https://www.sbs.gob.pe/app/pp/vectorprecios/n_vector_precios/VectorPrecios/ConsultaHistorica'


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open('rb') as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b''):
            h.update(bloque)
    return h.hexdigest()


def leer_json(ruta: Path) -> dict:
    with ruta.open('r', encoding='utf-8-sig') as f:
        return json.load(f)


def es_sbs(url: str) -> bool:
    return urlparse(str(url)).hostname in ('sbs.gob.pe', 'www.sbs.gob.pe')


def verificar_mes(raiz: Path, anio: int, mes: int) -> dict:
    salida = raiz / 'salidas'
    codigo = f'{anio}{mes:02d}'
    periodo = f'{anio}-{mes:02d}'
    nota = ''
    if codigo == '202001':
        carpetas = sorted(salida.glob('prueba_mes_sbs_202001_*'))
        buenas = [p for p in carpetas if p.is_dir() and
                  (p / 'SBS_NUEVA_PRUEBA_202001_Soles.xlsx').is_file() and
                  (p / 'resultado_prueba_mes.json').is_file()]
        if len(buenas) != 1:
            raise ValueError('Enero 2020: se requiere UNA carpeta de prueba mensual válida en salidas/; encontradas: '+str(len(buenas)))
        carpeta = buenas[0]
        archivo = carpeta / 'SBS_NUEVA_PRUEBA_202001_Soles.xlsx'
        evidencia = carpeta / 'resultado_prueba_mes.json'
        obj = leer_json(evidencia)
        descarga = obj.get('descargas', [{}])[0]
        esperado_sha = descarga.get('sha256')
        esperado_bytes = descarga.get('bytes')
        esperado_filas = descarga.get('filas_de_datos_estimadas')
        http = next((r.get('http') for r in obj.get('respuestas_relevantes', []) if r.get('http') == 200), None)
        fuente = obj.get('fuente_oficial','')
        fecha_inicio, fecha_fin = obj.get('fecha_inicio'), obj.get('fecha_fin')
        metodo = 'playwright_prueba_mensual_202001'
        estado = obj.get('estado','')
        nota = 'Enero 2020 se encuentra en carpeta separada de prueba mensual.'
    else:
        carpeta = salida / 'descargas_nuevas_bonos_sbs'
        archivo = carpeta / f'SBS_NUEVA_{codigo}_Soles.xlsx'
        evidencia = carpeta / f'SBS_NUEVA_{codigo}_evidencia.json'
        if not archivo.is_file() or not evidencia.is_file():
            raise FileNotFoundError(f'{periodo}: no se encuentra el Excel y/o JSON de evidencia en {carpeta}')
        obj = leer_json(evidencia)
        if obj.get('periodo') != periodo:
            raise ValueError(f'{periodo}: el periodo del JSON no coincide')
        info = obj.get('resultado') or {}
        if codigo == '202108':
            revision = carpeta / 'SBS_NUEVA_202108_revision_validacion.json'
            if not revision.is_file():
                raise FileNotFoundError('Agosto 2021: falta revisión del error por tres ISIN BCRP vacíos')
            rv = leer_json(revision)
            if rv.get('estado') != 'REVALIDACION_LOCAL_APROBADA_CON_INCIDENCIAS':
                raise ValueError('Agosto 2021: la revisión no está aprobada')
            info = rv.get('manifiesto') or {}
            nota = 'Revalidación LOCAL tras 3 filas BCRP sin ISIN; evidencia de error inicial conservada.'
            estado = rv.get('estado')
        else:
            estado = obj.get('estado','')
            if estado != 'DESCARGA NUEVA VERIFICADA':
                raise ValueError(f'{periodo}: el registro de descarga aún no está verificado ({estado})')
        esperado_sha = info.get('sha256')
        esperado_bytes = info.get('bytes')
        esperado_filas = info.get('filas_datos')
        http = info.get('http_exportacion')
        fuente = info.get('url_pagina', obj.get('fuente',''))
        fecha_inicio, fecha_fin = info.get('fecha_inicio'), info.get('fecha_fin')
        metodo = info.get('metodo', 'playwright_descarga_programatica_nueva')

    if not archivo.is_file():
        raise FileNotFoundError(f'{periodo}: no existe {archivo}')
    if not es_sbs(fuente):
        raise ValueError(f'{periodo}: URL de origen no identificada como SBS: {fuente}')
    if http != 200:
        raise ValueError(f'{periodo}: HTTP de exportación no es 200: {http}')
    if not (fecha_inicio and fecha_fin):
        raise ValueError(f'{periodo}: faltan fechas de consulta en evidencia')
    if not isinstance(esperado_sha,str) or not re.fullmatch(r'[0-9a-fA-F]{64}', esperado_sha):
        raise ValueError(f'{periodo}: SHA-256 faltante o inválida')
    sha = sha256_archivo(archivo)
    if sha.lower() != esperado_sha.lower():
        raise ValueError(f'{periodo}: NO COINCIDE SHA-256 del archivo')
    if archivo.stat().st_size != int(esperado_bytes):
        raise ValueError(f'{periodo}: NO COINCIDE tamaño del archivo')
    return {
        'mes': periodo,
        'archivo_relativo': archivo.relative_to(raiz).as_posix(),
        'evidencia_relativa': evidencia.relative_to(raiz).as_posix(),
        'periodo_inicio': fecha_inicio, 'periodo_fin': fecha_fin,
        'fuente_oficial': fuente, 'metodo_documentado': metodo,
        'http_exportacion': http, 'bytes': archivo.stat().st_size,
        'filas_declaradas': esperado_filas, 'sha256': sha,
        'sha256_verificada': 'SI', 'estado_documentado': estado,
        'observaciones': nota,
    }


def main():
    parser = argparse.ArgumentParser(description='Consolida evidencias de 72 meses SBS sin alterar originales')
    parser.add_argument('--raiz', type=Path, default=Path(__file__).resolve().parents[1], help='Raíz FINANZAS_UNIDAD_II')
    args = parser.parse_args()
    raiz = args.raiz.resolve()
    salida = raiz / 'salidas'
    if not salida.is_dir():
        raise SystemExit(f'No existe la carpeta: {salida}')
    registros, errores = [], []
    for anio in range(2020,2026):
        for mes in range(1,13):
            periodo = f'{anio}-{mes:02d}'
            try:
                fila = verificar_mes(raiz,anio,mes)
                registros.append(fila)
                print(f'{periodo} OK | SHA-256, bytes y HTTP verificados')
            except Exception as ex:
                errores.append(f'{periodo}: {type(ex).__name__}: {ex}')
                print('ERROR', errores[-1])
    marca = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    nombre = f'auditoria_descargas_nuevas_SBS_{marca}'
    csv_path = salida / f'{nombre}.csv'
    resumen_path = salida / f'{nombre}.txt'
    if registros:
        with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=list(registros[0]))
            w.writeheader(); w.writerows(registros)
    texto = [
        'FINANZAS I — UNIDAD II: AUDITORÍA DE NUEVAS DESCARGAS PROGRAMÁTICAS SBS',
        f'Fecha UTC: {datetime.now(timezone.utc).isoformat()}',
        f'Cobertura con SHA-256 / bytes / HTTP verificados: {len(registros)} de 72 meses',
        f'Errores detectados: {len(errores)}',
        'El primer mes (enero 2020) fue archivado en carpeta de prueba separada.',
        'Agosto 2021 conserva una revalidación local por 3 filas BCRP sin ISIN.',
        'Esta auditoría NO prueba retroactivamente la procedencia de los 84 XLS originales.',
        'Aún falta reconstruir la base desde estos XLSX, controlar feriados/fechas y la concentración de emisores.',
        *errores,
    ]
    resumen_path.write_text('\n'.join(texto)+'\n',encoding='utf-8')
    print(f'\nRESULTADO: {len(registros)}/72 meses verificados; {len(errores)} errores')
    print('INVENTARIO:',csv_path)
    print('RESUMEN:',resumen_path)
    if errores: raise SystemExit('Auditoría incompleta: revisar el resumen y conservar los archivos originales')
    print('AUDITORÍA DE DESCARGAS NUEVAS COMPLETA. Aún NO es base econométrica definitiva.')

if __name__ == '__main__':
    main()
