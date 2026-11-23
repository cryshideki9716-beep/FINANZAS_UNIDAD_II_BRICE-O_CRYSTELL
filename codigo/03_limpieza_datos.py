# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: consultar log_ejecucion.txt de 01 y 02 (UTC)
"""Lee SOLO respuestas crudas originales (JSON API, HTML SBS, XLS bonos SBS).

No usa Excel de importaciones manuales ni CSV mezclados.
El panel resultante es PRELIMINAR, no acreditado, hasta cotejar trazabilidad
por archivo, clasificación definitiva de ISIN y reproducibilidad de fuentes.
"""
from __future__ import annotations
import re
from io import StringIO
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup
from comun import (CRUDOS,PROCESADOS,SALIDAS,FECHA_INICIO,FECHA_CORTE,
                   iniciar_carpetas,convertir_fecha_bcrp,convertir_numero,registrar)

SERIES={'PD31893DD':'X3_bono_soberano','PD12301MD':'X4_tasa_referencia'}


def leer_api_json():
    import json
    tablas=[]
    for codigo,columna in SERIES.items():
        filas=[]
        rutas=sorted(CRUDOS.glob(f'BCRP_{codigo}_*.json'))
        for archivo in rutas:
            contenido=json.loads(archivo.read_bytes())
            if not isinstance(contenido.get('periods'),list):
                raise ValueError(f'API JSON inválido: {archivo.name}')
            for p in contenido['periods']:
                if len(p.get('values',[]))!=1:
                    continue
                filas.append({'fecha':convertir_fecha_bcrp(p['name']),columna:convertir_numero(p['values'][0]),'archivo':archivo.name})
        if not filas:
            registrar(f'No hay JSON BCRP de {codigo}')
            return pd.DataFrame(columns=['fecha',*SERIES.values()])
        t=pd.DataFrame(filas)
        conflictos=t.groupby('fecha')[columna].nunique(dropna=True)
        if (conflictos>1).any():
            raise ValueError(f'API BCRP {codigo}: contradicciones en fecha')
        t=t.sort_values('archivo').drop_duplicates('fecha')[['fecha',columna]]
        tablas.append(t)
    out=tablas[0].merge(tablas[1],on='fecha',how='inner',validate='one_to_one')
    out=out.dropna(subset=list(SERIES.values()))
    out=out[out.fecha.between(FECHA_INICIO,FECHA_CORTE)].sort_values('fecha')
    out.to_csv(PROCESADOS/'api_bcrp_de_json.csv',index=False)
    registrar(f'API JSON procesada: fechas comunes válidas={len(out)}')
    return out


def leer_html_x1(archivo:Path):
    # Reproduce el selector CORREGIDO del cuaderno de recuperación.
    soup=BeautifulSoup(archivo.read_bytes(),'html.parser')
    encabezado=soup.select_one('#ctl00_cphContent_lblMensajeFecha')
    if not encabezado:
        raise ValueError('Sin título/fecha oficial')
    titulo=encabezado.get_text(' ',strip=True)
    m=re.search(r'\bal\s+(\d{1,2}/\d{1,2}/\d{4})',titulo,re.I)
    if not m or 'Moneda Nacional' not in titulo:
        raise ValueError('Fecha oficial o moneda nacional sin validar')
    fecha=pd.to_datetime(m.group(1),format='%d/%m/%Y',errors='raise')
    # Comprobación extra: nunca confiar en nombre incorrecto.
    nombre_fecha=re.search(r'SBS_tasas_(\d{8})',archivo.name)
    if nombre_fecha and fecha.strftime('%Y%m%d')!=nombre_fecha.group(1):
        raise ValueError(f'Nombre {nombre_fecha.group(1)} distinto de fecha oficial {fecha:%Y%m%d}')
    etiquetas=soup.select('#ctl00_cphContent_rpgActualMn_OT > tbody > tr > td.rpgRowHeaderField')
    filas=soup.select('#ctl00_cphContent_rpgActualMn_ctl00_DataZone_DT > tbody > tr')
    if not etiquetas or len(etiquetas)!=len(filas) or 'Promedio' not in soup.get_text(' ',strip=True):
        raise ValueError('Tabla SBS o encabezado Promedio no comprobados')
    tasas=[]
    for etiqueta,fila in zip(etiquetas,filas):
        if etiqueta.get_text(' ',strip=True).casefold()=='corporativos':
            celdas=fila.find_all('td',recursive=False)
            if not celdas:
                raise ValueError('Fila Corporativos sin columnas')
            valor=convertir_numero(celdas[-1].get_text(' ',strip=True))
            if not (0<=valor<=100):
                raise ValueError('Valor corporativo inválido')
            tasas.append(valor)
    if len(tasas)!=1:
        raise ValueError('Categoría Corporativos inexistente o repetida')
    return {'fecha':fecha,'X1_tasa_corporativa':tasas[0],'archivo_origen':archivo.name,
            'acreditacion':'PENDIENTE de verificar log de descarga automatizada'}


def leer_html_existente():
    filas=[];errores=[]
    archivos=sorted(CRUDOS.glob('SBS_tasas*.html'))
    for ruta in archivos:
        try:
            filas.append(leer_html_x1(ruta))
        except Exception as e:
            errores.append({'archivo':ruta.name,'causa':str(e)})
    err=pd.DataFrame(errores,columns=['archivo','causa'])
    err.to_csv(SALIDAS/'incidencias_html_x1.csv',index=False)
    if not filas:
        registrar(f'0 HTML X1 válidos; {len(errores)} errores')
        return pd.DataFrame(columns=['fecha','X1_tasa_corporativa','archivo_origen','acreditacion'])
    df=pd.DataFrame(filas)
    dif=df.groupby('fecha')['X1_tasa_corporativa'].agg(['min','max'])
    if ((dif['max']-dif['min']).abs()>1e-8).any():
        raise ValueError('CONFLICTO: HTML con tasas distintas para misma fecha; no consolidar')
    df=df.sort_values(['fecha','archivo_origen']).drop_duplicates('fecha').reset_index(drop=True)
    df=df[df.fecha.between(FECHA_INICIO,FECHA_CORTE)]
    df.to_csv(PROCESADOS/'x1_solo_html_inspeccionados.csv',index=False)
    registrar(f'HTML SBS inspeccionados: archivos={len(archivos)}, fechas={len(df)}, incidencias={len(errores)}; acreditar origen pendiente')
    return df


def leer_bonos_archivados():
    filas=[];fallas=[]
    for ruta in sorted(CRUDOS.glob('*.xls')):
        if not (re.fullmatch(r'SBS_bonos_.*\.xls', ruta.name) or re.fullmatch(r'SBS_\d{8}_\d{8}\.xls', ruta.name)):
            continue
        try:
            # Los XLS descargados del Vector de Precios en cuaderno original
            # son tablas HTML etiquetadas .xls. Se verifican columnas.
            contenido=ruta.read_bytes().decode('latin-1')
            tablas=pd.read_html(StringIO(contenido),header=1)
            tabla=max(tablas,key=len).copy()
            tabla.columns=[str(c).strip() for c in tabla.columns]
            necesarias=['Fecha','ISIN','Emisor','Nemónico','Moneda','TIR %','F. Vencimiento']
            if not set(necesarias).issubset(tabla.columns):
                raise ValueError('Estructura del Vector de Precios inesperada')
            tabla=tabla[necesarias].copy()
            for col in ['Fecha','F. Vencimiento']:
                tabla[col]=pd.to_datetime(tabla[col],format='%d/%m/%Y',errors='coerce')
            tabla['Y_tir']=pd.to_numeric(tabla['TIR %'],errors='coerce')
            tabla['X2_plazo']=(tabla['F. Vencimiento']-tabla['Fecha']).dt.days/365.25
            for col in ['ISIN','Emisor','Moneda']:
                tabla[col]=tabla[col].astype('string').str.strip()
            tabla=tabla.dropna(subset=['Fecha','ISIN','Emisor','Y_tir','X2_plazo'])
            tabla=tabla[tabla['Moneda'].eq('PEN')&tabla['X2_plazo'].gt(0)&tabla.Fecha.between(FECHA_INICIO,FECHA_CORTE)]
            tabla['archivo_origen']=ruta.name
            filas.append(tabla[['Fecha','ISIN','Emisor','Nemónico','Y_tir','X2_plazo','archivo_origen']])
        except Exception as e:
            fallas.append({'archivo':ruta.name,'causa':str(e)})
    pd.DataFrame(fallas,columns=['archivo','causa']).to_csv(SALIDAS/'incidencias_bonos.csv',index=False)
    if not filas:
        registrar(f'0 reportes SBS de bonos aceptados; errores={len(fallas)}')
        return pd.DataFrame(columns=['fecha','ISIN','Emisor','Y_tir','X2_plazo'])
    out=pd.concat(filas,ignore_index=True).rename(columns={'Fecha':'fecha'})
    diff=out.groupby(['fecha','ISIN'])[['Y_tir','X2_plazo']].nunique(dropna=True)
    if diff.gt(1).any(axis=1).any():
        raise ValueError('Contradicciones en bonos fecha-ISIN; no consolidar')
    out=out.drop_duplicates(['fecha','ISIN']).sort_values(['fecha','ISIN'])
    out['clasificacion_isin']='PENDIENTE de verificar bono corporativo no financiero'
    out.to_csv(PROCESADOS/'bonos_sbs_sin_clasificar.csv',index=False)
    registrar(f'SBS bonos aceptados como datos de precios (clasificación ISIN pendiente): {len(out)}')
    return out


def integrar():
    iniciar_carpetas()
    api=leer_api_json(); x1=leer_html_existente(); bonos=leer_bonos_archivados()
    if api.empty or x1.empty or bonos.empty:
        registrar('No hay datos suficientes para construir panel; no se fabrica salida')
        return
    out=(bonos[['fecha','ISIN','Emisor','Y_tir','X2_plazo','clasificacion_isin']]
         .merge(x1[['fecha','X1_tasa_corporativa']],on='fecha',validate='many_to_one')
         .merge(api,on='fecha',validate='many_to_one'))
    claves=['Y_tir','X1_tasa_corporativa','X2_plazo','X3_bono_soberano','X4_tasa_referencia']
    out=out.dropna(subset=claves)
    out['mes']=out.fecha.dt.to_period('M').astype(str)
    out.to_csv(PROCESADOS/'panel_preliminar_solo_archivos_extraccion.csv',index=False)
    meses=out['mes'].nunique()
    registrar(f'Panel preliminar SIN Excel manuales: filas={len(out)}, fechas={out.fecha.nunique()}, meses={meses}/72, ISIN={out.ISIN.nunique()}')
    print('ATENCIÓN: no es base definitiva; verificar cada HTML con su log y clasificar ISIN.')

if __name__=='__main__': integrar()
