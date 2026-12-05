# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)
# Finanzas I | Unidad II | Tema 93
# DESCARGA PROGRESIVA Y VERIFICABLE de informes mensuales SBS (2020-2025)
# Versión 02f: permite registrar incidencias de ISIN vacío en instrumentos BCRP,
# sin inventar ISIN ni descartar filas del archivo original SBS.
# Permite recuperar únicamente un XLSX nuevo con evidencia de descarga ya existente.
# Autoría académica: adaptar/entender el procedimiento antes de la entrega.
# IMPORTANTE: genera nuevas descargas; NO certifica el origen de archivos previos.
# No modifica archivos en datos_crudos/ ni datos_procesados/.
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import asyncio
import csv
import hashlib
import json
import re
import time
from calendar import monthrange
from datetime import datetime, timezone
from pathlib import Path
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import requests
from comun import SALIDAS, AGENTE, iniciar_carpetas, registrar

URL = 'https://www.sbs.gob.pe/app/pp/vectorprecios/n_vector_precios/VectorPrecios/ConsultaHistorica'
ROBOTS = 'https://www.sbs.gob.pe/robots.txt'
EXPORTAR = 'ExportarListadoHistoricoVectorPrecios'
DESTINO = SALIDAS / 'descargas_nuevas_bonos_sbs'
MANIFIESTO = SALIDAS / 'manifiesto_descargas_NUEVAS_bonos_sbs.csv'
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
COLUMNAS = [
    'fecha_ejecucion_utc', 'periodo', 'fecha_inicio', 'fecha_fin', 'moneda',
    'archivo_relativo', 'bytes', 'sha256', 'filas_datos', 'fechas_cotizadas',
    'isines_distintos', 'http_pagina', 'http_exportacion', 'url_pagina',
    'url_exportacion', 'metodo', 'nota_procedencia'
]


def meses(desde: str, cantidad: int) -> list[str]:
    if not re.fullmatch(r'20(?:2[0-5])-(?:0[1-9]|1[0-2])', desde):
        raise ValueError('Mes inválido: use AAAA-MM dentro de 2020-2025')
    if not 1 <= cantidad <= 3:
        raise ValueError('Por seguridad, solo se admiten de 1 a 3 meses por ejecución')
    y, m = map(int, desde.split('-'))
    result = []
    for _ in range(cantidad):
        if y > 2025:
            raise ValueError('El lote excede 2025-12')
        result.append(f'{y:04d}-{m:02d}')
        m += 1
        if m == 13:
            m = 1
            y += 1
    return result


def fechas(mes: str) -> tuple[str, str]:
    y, m = map(int, mes.split('-'))
    return f'01/{m:02d}/{y}', f'{monthrange(y, m)[1]:02d}/{m:02d}/{y}'


def comprobar_robots() -> None:
    time.sleep(1.5)
    r = requests.get(ROBOTS, headers={'User-Agent': AGENTE}, timeout=40)
    registrar(f'SBS robots.txt HTTP={r.status_code} bytes={len(r.content)}')
    if r.status_code != 200 or '<html' in r.text.lower():
        raise RuntimeError('No fue posible verificar robots.txt; detenido')
    rp = RobotFileParser()
    rp.parse(r.text.splitlines())
    if not rp.can_fetch(AGENTE, URL):
        raise RuntimeError('La ruta está restringida por robots.txt; detenido')


def valor(c, ss: list[str]) -> str:
    v = c.find(f'{NS}v')
    if v is None:
        return ''.join(c.itertext()).strip()
    txt = v.text or ''
    if c.get('t') == 's':
        return ss[int(txt)]
    return txt


def validar_libro(ruta: Path, mes: str) -> dict:
    """Lee solamente el XLSX NUEVO y comprueba que sus fechas/moneda son las solicitadas."""
    with ZipFile(ruta) as z:
        if z.testzip() is not None:
            raise ValueError('XLSX con errores de integridad')
        nombres = set(z.namelist())
        if not {'xl/worksheets/sheet1.xml', 'xl/sharedStrings.xml', 'xl/workbook.xml'} <= nombres:
            raise ValueError('No tiene la estructura XLSX esperada')
        sst = ET.fromstring(z.read('xl/sharedStrings.xml'))
        ss = [''.join(x.itertext()) for x in sst.findall(f'{NS}si')]
        root = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        filas = root.findall(f'.//{NS}sheetData/{NS}row')
        if len(filas) < 3:
            raise ValueError('El libro no tiene registros')
        def columnas(fila):
            return {re.match(r'[A-Z]+', c.attrib['r']).group(): valor(c, ss)
                    for c in fila.findall(f'{NS}c')}
        nombres_col = columnas(filas[1])
        for c, esperado in {'A': 'Fecha', 'C': 'ISIN', 'D': 'Emisor', 'E': 'Moneda',
                            'H': 'TIR %', 'N': 'F. Vencimiento'}.items():
            if nombres_col.get(c, '').strip() != esperado:
                raise ValueError(f'Encabezado {c} inesperado: {nombres_col.get(c)}')
        fechas_observadas = set()
        isines = set()
        alertas_bcrp = []
        inicio = datetime.strptime(fechas(mes)[0], '%d/%m/%Y').date()
        fin = datetime.strptime(fechas(mes)[1], '%d/%m/%Y').date()
        for fila in filas[2:]:
            d = columnas(fila)
            try:
                f = datetime.strptime(d.get('A', ''), '%d/%m/%Y').date()
            except ValueError as e:
                raise ValueError(f'Fecha inválida en fila {fila.get("r")}') from e
            if not inicio <= f <= fin:
                raise ValueError(f'Fecha {f} fuera del mes solicitado {mes}')
            if d.get('E') != 'PEN':
                raise ValueError(f'Moneda inesperada en fila {fila.get("r")}: {d.get("E")}')
            # La SBS puede publicar instrumentos del BCRP sin ISIN.
            # Se conservan intactos en el Excel y se registra la incidencia;
            # NO se inventa un ISIN y NO se incorpora esa fila al panel corporativo.
            tir = d.get('H', '').strip()
            if not tir:
                raise ValueError(f'TIR vacía en fila {fila.get("r")}')
            try:
                Decimal(tir)
            except InvalidOperation as e:
                raise ValueError(f'TIR no numérica en fila {fila.get("r")}: {tir}') from e
            isin = d.get('C', '').strip()
            if not isin:
                if d.get('D', '').strip() != 'BCRP' or not d.get('B', '').strip():
                    raise ValueError(f'ISIN faltante fuera de BCRP en fila {fila.get("r")}')
                alertas_bcrp.append({'fila_excel': fila.get('r'), 'fecha': d.get('A'),
                                     'nemonico': d.get('B'), 'emisor': 'BCRP',
                                     'tir': tir, 'incidencia': 'ISIN no informado por SBS'})
            else:
                isines.add(isin)
            fechas_observadas.add(f.isoformat())
    return {'filas_datos': len(filas) - 2, 'fechas_cotizadas': len(fechas_observadas),
            'isines_distintos': len(isines), 'alertas_bcrp_sin_isin': alertas_bcrp}


def registrar_en_manifiesto(item: dict) -> None:
    MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    if MANIFIESTO.exists():
        with MANIFIESTO.open('r', newline='', encoding='utf-8-sig') as f:
            anteriores = list(csv.DictReader(f))
        if any(r['periodo'] == item['periodo'] for r in anteriores):
            raise RuntimeError('Mes ya registrado en el manifiesto; no se sobreescribe')
    with MANIFIESTO.open('a', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        if f.tell() == 0:
            writer.writeheader()
        writer.writerow(item)


async def descargar_mes(navegador, mes: str) -> dict:
    inicio, fin = fechas(mes)
    marca = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    archivo = DESTINO / f'SBS_NUEVA_{mes.replace("-", "")}_Soles.xlsx'
    evidencia_path = DESTINO / f'SBS_NUEVA_{mes.replace("-", "")}_evidencia.json'
    if archivo.exists() or evidencia_path.exists():
        raise FileExistsError(f'Existe un archivo o evidencia para {mes}; no se sobrescribirá')
    evidencia = {'periodo': mes, 'fecha_ejecucion_utc': marca,
                 'fecha_inicio': inicio, 'fecha_fin': fin, 'moneda': 'Soles',
                 'fuente': URL, 'estado': 'INICIADA', 'respuestas': [], 'bloqueos': []}
    contexto = await navegador.new_context(user_agent=AGENTE, accept_downloads=True)
    try:
        pagina = await contexto.new_page()
        def al_responder(r):
            if 'sbs.gob.pe' not in r.url:
                return
            if EXPORTAR in r.url or r.status in (401, 403, 429, 503):
                dato = {'http': r.status, 'url': r.url.split('?')[0],
                        'tipo': r.headers.get('content-type', '')}
                evidencia['respuestas'].append(dato)
                if r.status in (401, 403, 429, 503):
                    evidencia['bloqueos'].append(dato)
        pagina.on('response', al_responder)
        r = await pagina.goto(URL, wait_until='domcontentloaded', timeout=60000)
        evidencia['http_pagina'] = r.status if r else None
        if not r or r.status != 200:
            raise RuntimeError('La página no devolvió HTTP 200')
        await pagina.wait_for_timeout(1500)
        if evidencia['bloqueos']:
            raise RuntimeError('Bloqueo encontrado antes de consultar')
        ini = pagina.locator('#txtFiltroFechaInicio')
        end = pagina.locator('#txtFiltroFechaFin')
        moneda = pagina.locator('#cboFiltroTipoMoneda')
        btn = pagina.get_by_role('button', name='Consultar', exact=True)
        for nombre, elem in [('fecha inicio', ini), ('fecha fin', end),
                             ('moneda', moneda), ('Consultar', btn)]:
            if await elem.count() != 1:
                raise RuntimeError(f'El selector de {nombre} cambió; detenido')
        await ini.fill(inicio)
        await end.fill(fin)
        await moneda.select_option(label='Soles')
        if [await ini.input_value(), await end.input_value()] != [inicio, fin]:
            raise RuntimeError('Los filtros de fechas no se fijaron correctamente')
        registrar(f'SBS consulta NUEVA {mes} Soles; una sola solicitud de exportación')
        async with pagina.expect_download(timeout=120000) as event:
            await btn.click(timeout=30000)
        descarga = await event.value
        if evidencia['bloqueos']:
            raise RuntimeError('Se detectó HTTP de bloqueo; detenido')
        await descarga.save_as(str(archivo))
        stats = validar_libro(archivo, mes)
        alertas = stats.pop('alertas_bcrp_sin_isin')
        evidencia['alertas_bcrp_sin_isin'] = alertas
        exportaciones = [q for q in evidencia['respuestas'] if EXPORTAR in q['url']]
        if len(exportaciones) != 1 or exportaciones[0]['http'] != 200:
            raise RuntimeError('No se documentó exactamente una exportación con HTTP 200')
        datos = archivo.read_bytes()
        item = {
            'fecha_ejecucion_utc': marca, 'periodo': mes,
            'fecha_inicio': inicio, 'fecha_fin': fin, 'moneda': 'Soles',
            'archivo_relativo': archivo.relative_to(SALIDAS).as_posix(),
            'bytes': len(datos), 'sha256': hashlib.sha256(datos).hexdigest(),
            **stats, 'http_pagina': r.status,
            'http_exportacion': exportaciones[0]['http'],
            'url_pagina': URL, 'url_exportacion': exportaciones[0]['url'],
            'metodo': 'playwright_descarga_programatica_nueva',
            'nota_procedencia': ('Solo acredita ESTA descarga nueva; no acredita archivos preexistentes. '
                                 f'Filas BCRP con ISIN vacío conservadas: {len(alertas)}.'),
        }
        registrar_en_manifiesto(item)
        evidencia.update({'estado': 'DESCARGA NUEVA VERIFICADA', 'resultado': item,
                          'nombre_servidor': descarga.suggested_filename})
        registrar(f'SBS {mes}: HTTP 200, filas={stats["filas_datos"]}, sha256={item["sha256"]}')
        print(f'{mes} OK | {stats["filas_datos"]} filas | {stats["fechas_cotizadas"]} fechas | SHA256 registrado')
        if alertas:
            print(f'ATENCIÓN: {len(alertas)} filas BCRP sin ISIN; conservadas y documentadas en evidencia JSON')
        return item
    except Exception as exc:
        evidencia.update({'estado': 'DETENIDA', 'error': f'{type(exc).__name__}: {exc}'})
        registrar(f'ERROR SBS {mes}: {type(exc).__name__}: {exc}')
        # La descarga fallida puede permanecer para auditoría; nunca se registra como válida.
        raise
    finally:
        evidencia_path.write_text(json.dumps(evidencia, ensure_ascii=False, indent=2), encoding='utf-8')
        await contexto.close()


def recuperar_mes(mes: str) -> None:
    """Revalida una descarga NUEVA ya existente que quedó DETENIDA.

    Usa SOLO el XLSX y evidencia registrados realmente por 02e.
    NO hace peticiones, NO recrea la descarga y NO modifica el XLSX ni la evidencia original.
    """
    if not re.fullmatch(r'20(?:2[0-5])-(?:0[1-9]|1[0-2])', mes):
        raise ValueError('Mes de recuperación fuera del periodo válido')
    clave = mes.replace('-', '')
    archivo = DESTINO / f'SBS_NUEVA_{clave}_Soles.xlsx'
    evidencia_original = DESTINO / f'SBS_NUEVA_{clave}_evidencia.json'
    revision = DESTINO / f'SBS_NUEVA_{clave}_revision_validacion.json'
    if revision.exists():
        raise FileExistsError(f'Ya existe {revision.name}; NO se sobrescribe')
    if not archivo.is_file() or not evidencia_original.is_file():
        raise FileNotFoundError('Faltan XLSX nuevo o evidencia original; no se puede recuperar')
    ev = json.loads(evidencia_original.read_text(encoding='utf-8'))
    if ev.get('periodo') != mes or ev.get('estado') != 'DETENIDA':
        raise ValueError('Evidencia original de mes/estado inesperado; no se recupera')
    if not str(ev.get('error', '')).startswith('ValueError: ISIN o TIR vacío en fila '):
        raise ValueError('La detención previa no fue por ISIN vacío; requiere revisión individual')
    if ev.get('fecha_inicio') != fechas(mes)[0] or ev.get('fecha_fin') != fechas(mes)[1] or ev.get('moneda') != 'Soles':
        raise ValueError('Los filtros de la evidencia no corresponden al mes en soles')
    if ev.get('http_pagina') != 200 or ev.get('bloqueos'):
        raise ValueError('La evidencia no acredita HTTP 200 sin bloqueos')
    responses = [r for r in ev.get('respuestas', []) if EXPORTAR in r.get('url','')]
    if len(responses) != 1 or responses[0].get('http') != 200:
        raise ValueError('No hay evidencia de exactamente una exportación SBS HTTP 200')
    stats = validar_libro(archivo, mes)
    alertas = stats.pop('alertas_bcrp_sin_isin')
    if not alertas:
        raise ValueError('No se identificaron incidencias BCRP; requiere auditoría específica')
    blob = archivo.read_bytes()
    item = {
        'fecha_ejecucion_utc': ev['fecha_ejecucion_utc'],
        'periodo': mes, 'fecha_inicio': ev['fecha_inicio'],
        'fecha_fin': ev['fecha_fin'], 'moneda': 'Soles',
        'archivo_relativo': archivo.relative_to(SALIDAS).as_posix(),
        'bytes': len(blob), 'sha256': hashlib.sha256(blob).hexdigest(),
        **stats, 'http_pagina': 200, 'http_exportacion': 200,
        'url_pagina': ev['fuente'], 'url_exportacion': responses[0]['url'],
        'metodo': 'playwright_descarga_programatica_nueva',
        'nota_procedencia': ('Descarga realizada anteriormente por 02e, que se detuvo al validar. '
                             'Revalidación LOCAL con incidencia; se conserva evidencia DETENIDA original. '
                             f'Filas BCRP sin ISIN: {len(alertas)}. No acredita archivos históricos anteriores.'),
    }
    if MANIFIESTO.exists():
        with MANIFIESTO.open('r', newline='', encoding='utf-8-sig') as fh:
            if any(r.get('periodo') == mes for r in csv.DictReader(fh)):
                raise ValueError(f'El mes {mes} YA está en el manifiesto; no duplicar')
    revision_json = {
        'estado': 'REVALIDACION_LOCAL_APROBADA_CON_INCIDENCIAS',
        'fecha_revision_utc': datetime.now(timezone.utc).isoformat(),
        'evidencia_original_sin_modificar': evidencia_original.name,
        'error_original': ev['error'],
        'alertas_bcrp_sin_isin': alertas,
        'manifiesto': item,
        'advertencia': ('El XLSX se conservó intacto. La revalidación no prueba el origen '
                        'de los 84 archivos antiguos, solo acredita la descarga NUEVA documentada.'),
    }
    # Primero se verifica todo; luego se actualizan las salidas derivadas.
    registrar_en_manifiesto(item)
    revision.write_text(json.dumps(revision_json, ensure_ascii=False, indent=2), encoding='utf-8')
    registrar(f'REVALIDACIÓN SBS {mes}: {stats["filas_datos"]} filas; '
             f'{len(alertas)} BCRP sin ISIN; SHA256={item["sha256"]}')
    print(f'RECUPERADO {mes}: {stats["filas_datos"]} filas totales; '
          f'{len(alertas)} filas BCRP sin ISIN identificadas (sin borrar ni inventar datos).')
    print('Manifiesto actualizado:', MANIFIESTO)
    print('Revisión guardada:', revision)
    print('El archivo XLSX y su evidencia DETENIDA original permanecen intactos.')
    print('NO acredita el origen de los 84 archivos SBS históricos.')


async def ejecutar(lista: list[str]) -> None:
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        navegador = await pw.chromium.launch(headless=True)
        try:
            for indice, mes in enumerate(lista):
                if indice:
                    print('Pausa de cortesía: 5 segundos entre consultas...')
                    await asyncio.sleep(5)
                await descargar_mes(navegador, mes)
        finally:
            await navegador.close()
    print('LOTE FINALIZADO. Manifiesto NUEVO:', MANIFIESTO)
    print('NO acredita el origen de las 84 descargas antiguas.')


def main():
    p = argparse.ArgumentParser(description='SBS: descarga NUEVA de 1 a 3 meses sin sobrescribir archivos anteriores')
    p.add_argument('--desde', help='Mes inicial AAAA-MM para DESCARGA nueva')
    p.add_argument('--recuperar', help='Revalida localmente el XLSX previamente descargado (AAAA-MM)')
    p.add_argument('--cantidad', type=int, default=1, help='Entre 1 y 3 meses')
    p.add_argument('--condiciones-revisadas', action='store_true')
    args = p.parse_args()
    if args.recuperar:
        if args.desde:
            p.error('Use --recuperar O --desde, no ambos a la vez')
        iniciar_carpetas()
        recuperar_mes(args.recuperar)
        return
    if not args.desde:
        print('MODO SEGURO: ninguna solicitud. Indica --desde AAAA-MM --cantidad 1..3 --condiciones-revisadas')
        return
    lista = meses(args.desde, args.cantidad)
    if not args.condiciones_revisadas:
        raise SystemExit('Debes revisar previamente las condiciones del servicio SBS')
    iniciar_carpetas()
    DESTINO.mkdir(parents=True, exist_ok=True)
    for mes in lista:
        if (DESTINO / f'SBS_NUEVA_{mes.replace("-", "")}_Soles.xlsx').exists():
            raise SystemExit(f'El mes {mes} ya fue descargado. No se sobrescribe.')
    comprobar_robots()
    asyncio.run(ejecutar(lista))


if __name__ == '__main__':
    main()
