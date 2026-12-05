# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# FINANZAS I - UNIDAD II - TEMA 93
# Reconstrucción PROVISIONAL desde las 72 DESCARGAS NUEVAS programáticas SBS.
# No descarga datos, no sobrescribe ningún original y no ejecuta regresiones.
# Requiere 02g_consolidar_evidencias_SBS_72_meses.py, 06_validacion_1000_bonos.py,
# los 72 libros nuevos y datos_procesados/variables_bcrp_mensuales.csv.
# Ejecutar desde la raíz: python codigo/03b_reconstruccion_controlada_SBS_nueva.py
from __future__ import annotations

import csv
import hashlib
import importlib.util
import math
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
RAIZ = Path(__file__).resolve().parents[2]
CODIGO = RAIZ / 'codigo' / 'auxiliares'
PROCESADOS = RAIZ / 'datos_procesados'
SALIDAS = RAIZ / 'salidas'
DESTINO = SALIDAS / 'reconstruccion_nueva_SBS_NO_FINAL'
COLS = ['Y_tir','X1_tasa_corporativa_largo_plazo','X2_plazo','X3_bono_soberano','X4_tasa_referencia']


def cargar_modulo(ruta: Path, nombre: str):
    if not ruta.is_file():
        raise FileNotFoundError(f'Falta archivo de código: {ruta.name}')
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    if not spec or not spec.loader:
        raise RuntimeError(f'No se pudo importar {ruta}')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def leer_celdas(fila: ET.Element, cadenas: list[str]) -> dict[str,str]:
    datos = {}
    for celda in fila.findall(f'{NS}c'):
        ref = celda.get('r', '')
        m = re.match(r'[A-Z]+', ref)
        if not m:
            continue
        col = m.group()
        v = celda.find(f'{NS}v')
        if v is not None:
            txt = v.text or ''
            if celda.get('t') == 's':
                txt = cadenas[int(txt)]
        else:
            txt = ''.join(celda.itertext()).strip()
        datos[col] = str(txt).strip()
    return datos


def filas_xlsx(ruta: Path):
    # El formato del libro SBS fue previamente inspeccionado por 02f.
    # Se usa lectura XML por filas para evitar cargar 72 libros completos en memoria.
    with ZipFile(ruta) as z:
        ss_root = ET.fromstring(z.read('xl/sharedStrings.xml'))
        strings = [''.join(si.itertext()) for si in ss_root.findall(f'{NS}si')]
        with z.open('xl/worksheets/sheet1.xml') as xml:
            for _, elemento in ET.iterparse(xml, events=('end',)):
                if elemento.tag != f'{NS}row':
                    continue
                yield int(elemento.attrib.get('r','0')), leer_celdas(elemento, strings)
                elemento.clear()


def escribir_csv(ruta: Path, cols: list[str], registros: list[dict]):
    with ruta.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(registros)


def leer_macro():
    ruta = PROCESADOS / 'variables_bcrp_mensuales.csv'
    if not ruta.is_file():
        raise FileNotFoundError(f'Falta {ruta} (X1, X3, X4 procedentes de API BCRP)')
    with ruta.open('r', newline='', encoding='utf-8-sig') as f:
        filas = list(csv.DictReader(f))
    if len(filas) != 72:
        raise ValueError(f'Macro BCRP requiere 72 meses; encontrados {len(filas)}')
    mapa={}
    for fila in filas:
        mes=fila['mes']
        if mes in mapa: raise ValueError('Mes BCRP repetido: '+mes)
        mapa[mes] = {k:float(fila[k]) for k in COLS if k.startswith('X1_') or k.startswith('X3_') or k.startswith('X4_')}
    return mapa


def media(xs):
    if not xs: raise ValueError('No se puede promediar una muestra vacía')
    return math.fsum(xs)/len(xs)


def main():
    if DESTINO.exists() and any(DESTINO.iterdir()):
        raise SystemExit('Ya existe una reconstrucción provisional. No se sobrescribe. Conserva y revisa el contenido de '+str(DESTINO))
    auditor = cargar_modulo(CODIGO / '02g_consolidar_evidencias_SBS_72_meses.py','auditor_02g')
    doc = cargar_modulo(CODIGO / '06_validacion_1000_bonos.py','documentacion_bonos_06')
    bonos = doc.BONOS  # Clasificación/documentación CONOCIDA; su respaldo requiere revisión académica.
    if len(bonos) != 17:
        raise ValueError('Se esperaban los 17 ISIN documentados por 06; la clasificación cambió')
    macro = leer_macro()
    meses = [f'{y}-{m:02d}' for y in range(2020,2026) for m in range(1,13)]
    if set(meses)!=set(macro):
        raise ValueError('BCRP no cubre exactamente 2020-2025')

    # Verificar integridad de TODOS los archivos antes de calcular.
    evidencia=[]
    for y in range(2020,2026):
        for m in range(1,13):
            evidencia.append(auditor.verificar_mes(RAIZ,y,m))
    if len(evidencia)!=72 or not all(x['sha256_verificada']=='SI' for x in evidencia):
        raise ValueError('Auditoría programática SBS incompleta')
    print('Auditoría de archivos de origen: 72/72 OK (SHA-256 y HTTP)')

    datos = defaultdict(list)        # (mes, ISIN) -> (fecha, tir, plazo, archivo)
    por_emisor = defaultdict(Counter) # auditoría de nombres SBS por ISIN
    incidencias = []
    n_totales = 0
    filas_sin_isin_bcrp = 0
    fechas_vistas = set()
    for e in evidencia:
        mes = e['mes']
        ruta = RAIZ / e['archivo_relativo']
        fechas_del_mes = set()
        cuenta_mes = 0
        for nro, fila in filas_xlsx(ruta):
            if nro <= 2:
                if nro == 2 and (fila.get('A')!='Fecha' or fila.get('C')!='ISIN' or fila.get('H')!='TIR %'):
                    raise ValueError(f'{mes}: encabezados no coinciden con los esperados SBS')
                continue
            n_totales += 1
            cuenta_mes += 1
            ftxt, isin = fila.get('A',''), fila.get('C','').strip()
            fecha = datetime.strptime(ftxt,'%d/%m/%Y').date()
            if fecha.strftime('%Y-%m') != mes or fila.get('E') != 'PEN':
                raise ValueError(f'{mes} fila {nro}: fecha o moneda incompatible')
            fechas_del_mes.add(fecha)
            if not isin:
                if fila.get('D','').strip()=='BCRP':
                    filas_sin_isin_bcrp+=1
                    continue  # No se imputa ISIN; queda íntegro en el XLSX fuente
                raise ValueError(f'{mes} fila {nro}: ISIN vacío fuera de BCRP')
            if isin not in bonos: continue
            tir_txt=fila.get('H','')
            if not tir_txt:
                incidencias.append({'mes':mes,'fila':nro,'ISIN':isin,'razon':'TIR faltante'})
                continue
            try:
                tir=float(tir_txt.replace(',','.'))
                venc=datetime.strptime(fila.get('N',''),'%d/%m/%Y').date()
            except (ValueError,TypeError) as ex:
                raise ValueError(f'{mes} fila {nro}: TIR o vencimiento inválido: {ex}')
            if not math.isfinite(tir):
                raise ValueError(f'{mes} fila {nro}: TIR no finita')
            plazo=(venc-fecha).days/365.25
            if plazo<=0: continue
            # Fuente documental contiene fecha de vencimiento CONTRASTADA.
            venc_doc=datetime.strptime(bonos[isin][1],'%Y-%m-%d').date()
            if venc!=venc_doc:
                incidencias.append({'mes':mes,'fila':nro,'ISIN':isin,'razon':f'Vencimiento SBS {venc} distinto de ficha {venc_doc}'})
                continue  # no inventar vencimiento: requiere revisión humana
            datos[(mes,isin)].append((fecha,tir,plazo,ruta.name))
            por_emisor[isin][fila.get('D','').strip()]+=1
        esperado=int(e['filas_declaradas'])
        if cuenta_mes!=esperado:
            raise ValueError(f'{mes}: filas XLSX={cuenta_mes}, evidencia={esperado}')
        fechas_vistas.update((mes,str(d)) for d in fechas_del_mes)
        print(f'{mes} | {cuenta_mes} filas XLSX | {len(fechas_del_mes)} fechas',flush=True)

    panel=[]
    for (mes,isin),l in sorted(datos.items()):
        vistas={}
        for fecha,tir,plazo,archivo in l:
            if fecha in vistas:
                old=vistas[fecha]
                if abs(old[0]-tir)>1e-10 or abs(old[1]-plazo)>1e-10:
                    raise ValueError(f'Registros contradictorios para {mes}/{isin}/{fecha}')
                continue  # duplicado exacto, dejando registrado n único
            vistas[fecha]=(tir,plazo)
        emisor = bonos[isin][0]
        # Nombre consolidado para el panel; no sustituye el historial legal.
        if isin.startswith("PEP70101M"):
            emisor = "ENEL DISTRIBUCIÓN / PLUZ ENERGÍA"
        panel.append({'mes':mes,'ISIN':isin,'emisor_documentado':emisor,
                      'Y_tir':media([a for a,b in vistas.values()]),
                      'X2_plazo':media([b for a,b in vistas.values()]),
                      'n_cotizaciones':len(vistas),
                      'fuente_documental_url':bonos[isin][2],
                      **macro[mes]})

    por_mes=defaultdict(list)
    for row in panel: por_mes[row['mes']].append(row)
    faltan=[m for m in meses if not por_mes[m]]
    if faltan:
        raise ValueError('No hay bonos válidos en estos meses: '+','.join(faltan))

    series_igual_bono=[]
    series_igual_emisor=[]
    concentracion=[]
    for mes in meses:
        rows = por_mes[mes]
        emisores=defaultdict(list)
        for row in rows: emisores[row['emisor_documentado']].append(row)
        n_bonos=len(rows)
        top=max((len(g) for g in emisores.values()),default=0)
        base={'mes':mes,'n_isin':n_bonos,'n_emisores':len(emisores),
              'n_cotizaciones':sum(r['n_cotizaciones'] for r in rows),**macro[mes]}
        series_igual_bono.append({**base,'Y_tir':media([r['Y_tir'] for r in rows]),
                                  'X2_plazo':media([r['X2_plazo'] for r in rows])})
        proms_por_emisor={k:(media([r['Y_tir'] for r in group]),media([r['X2_plazo'] for r in group])) for k,group in emisores.items()}
        series_igual_emisor.append({**base,'Y_tir':media([v[0] for v in proms_por_emisor.values()]),
                                    'X2_plazo':media([v[1] for v in proms_por_emisor.values()])})
        concentracion.append({'mes':mes,'n_isin':n_bonos,'n_emisores':len(emisores),
                              'maxima_participacion_isin':top/n_bonos,
                              'emisores':' | '.join(f'{k}: {len(v)}' for k,v in sorted(emisores.items()))})

    compara=[]
    viejo=PROCESADOS/'panel_17_ISIN_1000plus_PENDIENTE_ORIGEN_SBS.csv'
    if viejo.is_file():
        with viejo.open('r',newline='',encoding='utf-8-sig') as f:
            registros_viejos=list(csv.DictReader(f))
        mapa_viejo={(r['mes'],r['ISIN']):r for r in registros_viejos}
        for r in panel:
            k=(r['mes'],r['ISIN']); anterior=mapa_viejo.get(k)
            compara.append({'mes':k[0],'ISIN':k[1],
                            'TIR_nueva':r['Y_tir'],
                            'TIR_anterior':anterior['Y_tir'] if anterior else '',
                            'diferencia_TIR':r['Y_tir']-float(anterior['Y_tir']) if anterior else '',
                            'plazo_nuevo':r['X2_plazo'],
                            'plazo_anterior':anterior['X2_plazo'] if anterior else '',
                            'diferencia_plazo':r['X2_plazo']-float(anterior['X2_plazo']) if anterior else '',
                            'cotizaciones_nuevas':r['n_cotizaciones'],
                            'cotizaciones_anteriores':anterior['n_cotizaciones'] if anterior else ''})
    if len({r['ISIN'] for r in panel}) != 17:
        raise ValueError('No se recuperaron los 17 ISIN documentados; NO generar base')
    # Guardar solo tras lectura íntegra exitosa; archivo nuevo siempre NO FINAL.
    DESTINO.mkdir(parents=True, exist_ok=False)
    campos_panel=['mes','ISIN','emisor_documentado','Y_tir','X1_tasa_corporativa_largo_plazo','X2_plazo','X3_bono_soberano','X4_tasa_referencia','n_cotizaciones','fuente_documental_url']
    campos_serie=['mes','Y_tir','X1_tasa_corporativa_largo_plazo','X2_plazo','X3_bono_soberano','X4_tasa_referencia','n_isin','n_emisores','n_cotizaciones']
    escribir_csv(DESTINO/'panel_17_isin_SBS_NUEVA_NO_FINAL.csv',campos_panel,panel)
    escribir_csv(DESTINO/'serie_72_meses_igual_peso_ISIN_NO_FINAL.csv',campos_serie,series_igual_bono)
    escribir_csv(DESTINO/'serie_72_meses_igual_peso_EMISOR_NO_FINAL.csv',campos_serie,series_igual_emisor)
    escribir_csv(DESTINO/'concentracion_mensual_NO_FINAL.csv',['mes','n_isin','n_emisores','maxima_participacion_isin','emisores'],concentracion)
    escribir_csv(DESTINO/'variantes_emisor_SBS.csv',['ISIN','nombre_SBS','n_cotizaciones'],
                 [{'ISIN':isin,'nombre_SBS':nombre,'n_cotizaciones':n}
                  for isin,cuenta in sorted(por_emisor.items()) for nombre,n in cuenta.items()])
    escribir_csv(DESTINO/'incidencias_muestra.csv',['mes','fila','ISIN','razon'],incidencias)
    if compara:
        escribir_csv(DESTINO/'comparacion_con_panel_preliminar.csv',list(compara[0]),compara)
    total_cot=sum(r['n_cotizaciones'] for r in panel)
    grupos=Counter()
    for r in panel:grupos[r['emisor_documentado']]+=1
    informe=[
        'RECONSTRUCCION CONTROLADA SBS + BCRP (PROVISIONAL; NO APTO PARA REGRESION FINAL)',
        'Ejecutado UTC: '+datetime.now(timezone.utc).isoformat(),
        '72 XLSX nuevos autentificados por 02g: SI',
        f'Filas brutas XLSX inspeccionadas: {n_totales}',
        f'Registros BCRP con ISIN ausente (fuera de la muestra): {filas_sin_isin_bcrp}',
        f'ISIN distintos en panel reconstruido: {len({r["ISIN"] for r in panel})}',
        f'ISIN-mes: {len(panel)}',f'Meses con datos: {len(por_mes)}',
        f'Cotizaciones seleccionadas válidas: {total_cot}',
        f'Incidencias de vencimiento/TIR que requieren revisión: {len(incidencias)}',
        'Participación de filas ISIN-mes por emisor:',
        *[f'  {g}: {n} ({n/len(panel):.2%})' for g,n in grupos.most_common()],
        '',
        'OBSERVACIONES METODOLOGICAS OBLIGATORIAS:',
        'X1, X3 y X4 son 72 valores mensuales BCRP; repetirlos por ISIN NO crea 1,081 periodos independientes.',
        'La serie igual-peso ISIN da mayor peso a emisores que tienen más bonos.',
        'La serie igual-peso emisor corrige ese mecanismo de ponderación, pero NO resuelve automáticamente representatividad.',
        'Hay que revisar valorizaciones en feriados y diferencias de cobertura frente a los reportes historicos.',
        'La clasificacion corporativa depende de la documentacion por ISIN en 06; NO se vuelve oficial solo por el recuento.',
        'Este script no acredita retroactivamente los 84 XLS anteriores ni genera regresiones definitivas.',
    ]
    (DESTINO/'INFORME_RECONSTRUCCION_NO_FINAL.txt').write_text('\n'.join(informe)+'\n',encoding='utf-8')
    print('\nRECONSTRUCCION PROVISIONAL:',len(panel),'filas ISIN-mes; 72 meses; 17 ISIN esperados')
    print('Salida:',DESTINO)
    print('ATENCION: revisar incidencias, feriados y concentracion ANTES del analisis econometrico')

if __name__=='__main__':
    main()
