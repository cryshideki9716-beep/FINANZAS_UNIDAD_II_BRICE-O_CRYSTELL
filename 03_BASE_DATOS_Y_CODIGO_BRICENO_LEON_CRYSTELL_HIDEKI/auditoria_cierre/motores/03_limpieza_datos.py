# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: registrar en log_ejecucion.txt (UTC)
"""Reconstrucción mensual, 2020-2025, solo a partir de archivos crudos.

NO utiliza X1 antigua SBS ni Excel manuales de tasas.
Los informes SBS de bonos se procesan solo si proceden de extracción programática;
el origen y la clasificación corporativa deben verificarse antes de publicar la base final.

Ejecutar desde la raíz: python codigo/03_limpieza_datos.py
Para generar una base final (requiere verificaciones):
  python codigo/03_limpieza_datos.py --final
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from io import StringIO
from pathlib import Path

import pandas as pd

from comun import (CRUDOS, PROCESADOS, SALIDAS, FECHA_INICIO, FECHA_CORTE,
                   convertir_fecha_bcrp, convertir_numero, iniciar_carpetas, registrar)

INICIO = pd.Period('2020-01', freq='M')
FIN = pd.Period('2025-12', freq='M')
CALENDARIO = pd.period_range(INICIO, FIN, freq='M').astype(str).tolist()
COLS = ['mes', 'Y_tir', 'X1_tasa_corporativa_largo_plazo', 'X2_plazo',
        'X3_bono_soberano', 'X4_tasa_referencia', 'n_isin', 'n_cotizaciones']
MESES = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6,
         'jul': 7, 'ago': 8, 'sep': 9, 'set': 9, 'oct': 10, 'nov': 11, 'dic': 12}


def serie_sin_conflictos(df: pd.DataFrame, llave: list[str], valor: str, desc: str) -> pd.DataFrame:
    """No permitir revisiones contradictorias silenciosas de una misma observación."""
    if df.empty:
        raise ValueError(f'Faltan observaciones originales de {desc}')
    repetidos = df.groupby(llave, dropna=False)[valor].agg(['min', 'max'])
    dif = (repetidos['max'] - repetidos['min']).abs()
    if dif.gt(1e-7).any():
        n = int(dif.gt(1e-7).sum())
        raise ValueError(f'{desc}: {n} claves duplicadas con valores diferentes. Revisar fuentes.')
    return df.sort_values(llave).drop_duplicates(llave)


def parsear_mes_bcrp(nombre: str) -> str:
    m = re.fullmatch(r'([A-Za-z]{3})\.(\d{4})', str(nombre).strip())
    if not m or m[1].lower() not in MESES:
        raise ValueError(f'Periodo mensual BCRP inesperado: {nombre!r}')
    return f'{int(m[2]):04d}-{MESES[m[1].lower()]:02d}'


def leer_x1_mensual() -> pd.DataFrame:
    """X1 exclusivamente desde JSON original PN07804NM obtenido por API."""
    rutas = sorted(CRUDOS.glob('BCRP_PN07804NM_*.json'))
    if not rutas:
        # Se admite el nombre de archivo que creó la prueba automatizada de VS Code.
        rutas = sorted(CRUDOS.glob('PN07804NM_*.json'))
    if not rutas:
        raise FileNotFoundError('Falta el JSON original BCRP_PN07804NM_2020_2025.json en datos_crudos/')
    filas = []
    for ruta in rutas:
        contenido = json.loads(ruta.read_text(encoding='utf-8-sig'))
        if not isinstance(contenido, dict) or not isinstance(contenido.get('periods'), list):
            raise ValueError(f'JSON X1 inválido: {ruta.name}')
        for p in contenido['periods']:
            mes = parsear_mes_bcrp(p.get('name', ''))
            if mes not in CALENDARIO:
                continue
            valores = p.get('values', [])
            if len(valores) != 1:
                raise ValueError(f'X1 {ruta.name}, {mes}: se esperaba un único valor')
            valor = convertir_numero(valores[0])
            if pd.isna(valor) or not float('-inf') < valor < float('inf'):
                raise ValueError(f'X1 {mes}: dato faltante/no numérico')
            filas.append({'mes': mes, 'X1_tasa_corporativa_largo_plazo': valor,
                          'archivo_origen': ruta.name})
    tabla = pd.DataFrame(filas)
    col = 'X1_tasa_corporativa_largo_plazo'
    tabla = serie_sin_conflictos(tabla, ['mes'], col, 'X1 mensual')
    faltantes = sorted(set(CALENDARIO) - set(tabla['mes']))
    if faltantes:
        raise ValueError(f'X1 no cubre los 72 meses; faltan: {faltantes}')
    out = tabla[['mes', col]].sort_values('mes').reset_index(drop=True)
    out.to_csv(PROCESADOS / 'x1_bcrp_72_meses.csv', index=False, encoding='utf-8-sig')
    registrar(f'X1 API PN07804NM: {len(out)} meses reales, sin nulos')
    return out


def leer_diaria_bcrp(codigo: str, nombre: str, regla: str) -> pd.DataFrame:
    """X3: promedio mensual de datos diarios; X4: último dato publicado del mes."""
    rutas = sorted(CRUDOS.glob(f'BCRP_{codigo}_*.json'))
    if not rutas:
        raise FileNotFoundError(f'Faltan originales API BCRP_{codigo}_*.json en datos_crudos/')
    filas = []
    for ruta in rutas:
        doc = json.loads(ruta.read_text(encoding='utf-8-sig'))
        if not isinstance(doc.get('periods'), list):
            raise ValueError(f'JSON inválido en {ruta}')
        for p in doc['periods']:
            fecha = convertir_fecha_bcrp(p.get('name', ''))
            if not (pd.Timestamp(FECHA_INICIO) <= fecha <= pd.Timestamp(FECHA_CORTE)):
                continue
            valores = p.get('values', [])
            if len(valores) != 1:
                continue
            val = convertir_numero(valores[0])
            if pd.notna(val):
                filas.append({'fecha': fecha, nombre: val, 'archivo': ruta.name})
    tabla = serie_sin_conflictos(pd.DataFrame(filas), ['fecha'], nombre, codigo)
    tabla['mes'] = tabla['fecha'].dt.to_period('M').astype(str)
    if regla == 'media':
        out = tabla.groupby('mes', as_index=False)[nombre].mean()
    elif regla == 'ultimo':
        out = tabla.sort_values('fecha').groupby('mes', as_index=False).tail(1)[['mes', nombre]]
    else:
        raise ValueError('Regla diaria inválida')
    out = out.sort_values('mes').reset_index(drop=True)
    registrar(f'BCRP {codigo}: {len(tabla)} fechas válidas, {len(out)} meses ({regla})')
    return out


def leer_bonos_sbs() -> pd.DataFrame:
    """Lee XLS-HTML guardados del Vector SBS. No lee XLSX de tasas manuales."""
    rutas = sorted([p for p in CRUDOS.glob('*.xls') if re.fullmatch(
        r'(?:SBS_bonos_.*|SBS_\d{8}_\d{8})\.xls', p.name)])
    if not rutas:
        raise FileNotFoundError(
            'No hay reportes XLS-HTML de bonos SBS en datos_crudos/. '\
            'Se necesita la colección original generada por scraping; no se inventan bonos.'
        )
    partes, incidencias = [], []
    necesarios = {'Fecha', 'ISIN', 'Emisor', 'Moneda', 'TIR %', 'F. Vencimiento'}
    for ruta in rutas:
        try:
            bruto = ruta.read_bytes()
            if b'<table' not in bruto.lower():
                raise ValueError('El archivo no contiene la tabla HTML esperada')
            tablas = pd.read_html(StringIO(bruto.decode('latin-1')), header=1)
            candidatas = [t for t in tablas if necesarios.issubset(
                set(str(c).strip() for c in t.columns))]
            if not candidatas:
                raise ValueError('No aparece la tabla SBS con columnas requeridas')
            t = max(candidatas, key=len).copy()
            t.columns = [str(c).strip() for c in t.columns]
            t = t[['Fecha', 'ISIN', 'Emisor', 'Moneda', 'TIR %', 'F. Vencimiento']].copy()
            t['fecha'] = pd.to_datetime(t['Fecha'], format='%d/%m/%Y', errors='coerce')
            t['vencimiento'] = pd.to_datetime(t['F. Vencimiento'], format='%d/%m/%Y', errors='coerce')
            for c in ['ISIN', 'Emisor', 'Moneda']:
                t[c] = t[c].astype('string').str.strip()
            t['Moneda'] = t['Moneda'].str.upper()
            t['Y_tir'] = pd.to_numeric(t['TIR %'].astype('string').str.replace(',', '.', regex=False), errors='coerce')
            t['X2_plazo'] = (t['vencimiento'] - t['fecha']).dt.days / 365.25
            t = t[(t['Moneda'] == 'PEN')
                  & t['fecha'].between(pd.Timestamp(FECHA_INICIO), pd.Timestamp(FECHA_CORTE))
                  & t['X2_plazo'].gt(0)
                  & t['Y_tir'].notna()
                  & t['ISIN'].notna()]
            if t.empty:
                incidencias.append({'archivo': ruta.name, 'motivo': 'Sin filas PEN válidas en el periodo'})
                continue
            t['mes'] = t['fecha'].dt.to_period('M').astype(str)
            t['archivo_origen'] = ruta.name
            partes.append(t[['fecha', 'mes', 'ISIN', 'Emisor', 'Y_tir', 'X2_plazo', 'archivo_origen']])
        except Exception as e:
            incidencias.append({'archivo': ruta.name, 'motivo': str(e)})
    pd.DataFrame(incidencias, columns=['archivo', 'motivo']).to_csv(
        SALIDAS / 'incidencias_bonos.csv', index=False, encoding='utf-8-sig')
    if not partes:
        raise ValueError('Los reportes SBS presentes no tienen bonos válidos; revisar incidencias_bonos.csv')
    diario = pd.concat(partes, ignore_index=True)
    # Si mismo ISIN/fecha aparece en archivos superpuestos, los valores deben coincidir.
    for campo in ['Y_tir', 'X2_plazo']:
        diferencias = diario.groupby(['fecha', 'ISIN'])[campo].agg(['min', 'max'])
        if (diferencias['max'] - diferencias['min']).abs().gt(1e-7).any():
            raise ValueError(f'Bonos SBS: valores contradictorios para fecha-ISIN en {campo}')
    # Auditoria de nombres de emisor por ISIN ANTES de quitar reportes solapados.
    # El ISIN identifica el instrumento. Las variantes de texto no deben
    # duplicarlo en la base provisional ni borrarse sin dejar constancia.
    diario['Emisor'] = diario['Emisor'].fillna('').astype(str).str.strip()
    variantes = diario.groupby('ISIN')['Emisor'].nunique(dropna=False)
    isines_conflictivos = set(variantes[variantes > 1].index.astype(str))
    reporte = SALIDAS / 'conflictos_emisor_por_isin.csv'
    columnas_reporte = ['ISIN', 'Emisor', 'n_filas', 'primera_fecha', 'ultima_fecha', 'archivos_ejemplo']
    if isines_conflictivos:
        detalle = (diario[diario['ISIN'].isin(isines_conflictivos)]
                   .groupby(['ISIN', 'Emisor'], dropna=False)
                   .agg(n_filas=('fecha', 'size'),
                        primera_fecha=('fecha', 'min'),
                        ultima_fecha=('fecha', 'max'),
                        archivos_ejemplo=('archivo_origen', lambda x: ' | '.join(sorted(set(x))[:4])))
                   .reset_index())
        detalle['primera_fecha'] = detalle['primera_fecha'].dt.strftime('%Y-%m-%d')
        detalle['ultima_fecha'] = detalle['ultima_fecha'].dt.strftime('%Y-%m-%d')
        detalle[columnas_reporte].to_csv(reporte, index=False, encoding='utf-8-sig')
        registrar(f'ATENCION SBS: {len(isines_conflictivos)} ISIN con varios nombres de emisor; '
                 f'ver {reporte.name}. Los emisores ambiguos quedan SIN VERIFICAR.')
    else:
        pd.DataFrame(columns=columnas_reporte).to_csv(reporte, index=False, encoding='utf-8-sig')

    # Se quitan solo cotizaciones identicas ya comparadas (fecha+ISIN).
    # No se descarta ninguna diferencia de Y o plazo: arriba hay un control
    # que detiene el proceso si estos campos financieros se contradicen.
    diario = diario.sort_values(['fecha', 'ISIN', 'archivo_origen']).drop_duplicates(['fecha', 'ISIN'])
    emisor_unico = (diario[~diario['ISIN'].isin(isines_conflictivos)]
                    .groupby('ISIN')['Emisor'].first())
    diario['Emisor'] = diario['ISIN'].map(emisor_unico).fillna('EMISOR POR VERIFICAR')
    diario.loc[diario['Emisor'].eq(''), 'Emisor'] = 'EMISOR POR VERIFICAR'

    # Una observacion por ISIN-mes; se evita multiplicar un bono por
    # distintas grafias del emisor, SIN afirmar que sean empresas iguales.
    bonos_mes = (diario.groupby(['mes', 'ISIN', 'Emisor'], as_index=False)
                 .agg(Y_tir=('Y_tir', 'mean'), X2_plazo=('X2_plazo', 'mean'),
                      n_cotizaciones=('fecha', 'nunique')))
    bonos_mes = bonos_mes.sort_values(['mes', 'ISIN']).reset_index(drop=True)
    bonos_mes.to_csv(PROCESADOS / 'bonos_isin_mes_sin_clasificar.csv', index=False, encoding='utf-8-sig')
    inventario = bonos_mes.groupby(['ISIN', 'Emisor'], as_index=False).agg(
        meses=('mes', 'nunique'), primera_fecha=('mes', 'min'),
        ultima_fecha=('mes', 'max'))
    inventario.to_csv(SALIDAS / 'inventario_isin_por_verificar.csv', index=False, encoding='utf-8-sig')
    registrar(f'SBS bonos: {len(rutas)} XLS crudos, {len(diario)} cotizaciones diarias, '
             f'{len(bonos_mes)} filas ISIN-mes; clasificación corporativa PENDIENTE')
    return bonos_mes


def ensamblar_mensual(bonos_isin_mes: pd.DataFrame, macro: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    panel = bonos_isin_mes.merge(macro, on='mes', how='inner', validate='many_to_one')
    variables = ['Y_tir', 'X1_tasa_corporativa_largo_plazo', 'X2_plazo',
                 'X3_bono_soberano', 'X4_tasa_referencia']
    panel = panel.dropna(subset=variables)
    mensual = (panel.groupby('mes', as_index=False)
               .agg(Y_tir=('Y_tir', 'mean'), X2_plazo=('X2_plazo', 'mean'),
                    n_isin=('ISIN', 'nunique'), n_cotizaciones=('n_cotizaciones', 'sum')))
    mensual = mensual.merge(macro, on='mes', how='left', validate='one_to_one')
    mensual = mensual[COLS].sort_values('mes').reset_index(drop=True)
    return panel.sort_values(['mes', 'ISIN']), mensual


def verificar_clasificacion(isines: set[str]) -> set[str]:
    """Lista documentada por ISIN, no valores financieros escritos a mano."""
    archivo = PROCESADOS / 'clasificacion_isin_verificada.csv'
    if not archivo.exists():
        raise FileNotFoundError(
            'No existe clasificacion_isin_verificada.csv; no se puede titular la base como corporativa. '
            'El archivo debe verificar cada ISIN con fuente oficial (no se debe inventar).')
    tabla = pd.read_csv(archivo, dtype=str).fillna('')
    campos = {'ISIN', 'clase', 'fuente_oficial_url'}
    if not campos.issubset(tabla.columns):
        raise ValueError(f'Clasificación requiere columnas: {sorted(campos)}')
    if tabla['ISIN'].duplicated().any():
        raise ValueError('ISIN duplicados en clasificación')
    elegidos = tabla.loc[tabla['clase'].str.strip().str.lower().eq('corporativo_no_financiero')]
    elegidos = elegidos[elegidos['ISIN'].isin(isines)]
    if elegidos.empty:
        raise ValueError('Ningún ISIN corporativo no financiero verificado')
    if not elegidos['fuente_oficial_url'].str.startswith('https://').all():
        raise ValueError('Faltan enlaces de fuentes oficiales para ISIN corporativos')
    return set(elegidos['ISIN'])


def comprobar_origen_bonos() -> None:
    """Exige manifiesto creado durante el scraper (nombre+SHA), no importación manual."""
    manifiesto = SALIDAS / 'manifiesto_descargas_bonos_automaticas.csv'
    if not manifiesto.exists():
        raise FileNotFoundError(
            'Falta manifiesto_descargas_bonos_automaticas.csv de las descargas SBS. '
            'Los XLS existentes no acreditan por sí solos origen programático.')
    tabla = pd.read_csv(manifiesto, dtype=str).fillna('')
    requeridas = {'archivo', 'sha256', 'url_oficial', 'metodo'}
    if not requeridas.issubset(tabla.columns):
        raise ValueError(f'Manifiesto incompleto; requiere {sorted(requeridas)}')
    fuentes = {r['archivo']: r for _, r in tabla.iterrows()}
    for archivo in sorted(CRUDOS.glob('*.xls')):
        if not re.fullmatch(r'(?:SBS_bonos_.*|SBS_\d{8}_\d{8})\.xls', archivo.name):
            continue
        r = fuentes.get(archivo.name)
        if not r or r['metodo'] != 'descarga_programatica' or not r['url_oficial'].startswith('https://'):
            raise ValueError(f'No consta extracción automática verificable: {archivo.name}')
        if hashlib.sha256(archivo.read_bytes()).hexdigest().lower() != r['sha256'].lower():
            raise ValueError(f'SHA-256 de bono no coincide: {archivo.name}')
    # Nota: el manifiesto declarado no sustituye la verificación del script y log por docente.


def ejecutar(modo_final: bool = False) -> None:
    iniciar_carpetas()
    # El archivo de estado impide analizar por error una base final vieja tras regenerar fuentes.
    estado = SALIDAS / 'estado_reconstruccion.json'
    estado.write_text(json.dumps({'estado': 'provisional',
                                  'nota': 'No se ha verificado origen SBS ni clasificación ISIN'},
                                 ensure_ascii=False, indent=2), encoding='utf-8')
    x1 = leer_x1_mensual()
    try:
        x3 = leer_diaria_bcrp('PD31893DD', 'X3_bono_soberano', 'media')
        x4 = leer_diaria_bcrp('PD12301MD', 'X4_tasa_referencia', 'ultimo')
    except FileNotFoundError as e:
        registrar(f'RECONSTRUCCIÓN INCOMPLETA: {e}')
        print('Se guardó X1, pero faltan los JSON originales de X3/X4. Copia los crudos y vuelve a ejecutar.')
        return
    macro = x1.merge(x3, on='mes', validate='one_to_one').merge(x4, on='mes', validate='one_to_one')
    macro.to_csv(PROCESADOS / 'variables_bcrp_mensuales.csv', index=False, encoding='utf-8-sig')
    faltan_macro = sorted(set(CALENDARIO) - set(macro['mes']))
    if faltan_macro:
        registrar(f'AVISO: faltan {len(faltan_macro)} meses de X3/X4: {faltan_macro}')
    try:
        bonos = leer_bonos_sbs()
    except FileNotFoundError as e:
        registrar(f'RECONSTRUCCIÓN INCOMPLETA: {e}')
        print('X1, X3 y X4 reconstruidas en variables_bcrp_mensuales.csv; faltan los XLS de bonos SBS obtenidos programáticamente.')
        return
    panel_pre, base_pre = ensamblar_mensual(bonos, macro)
    panel_pre.to_csv(PROCESADOS / 'panel_isin_mes_SIN_CLASIFICAR.csv', index=False, encoding='utf-8-sig')
    base_pre.to_csv(PROCESADOS / 'serie_mensual_SIN_CLASIFICAR.csv', index=False, encoding='utf-8-sig')
    control = pd.DataFrame({'mes': CALENDARIO})
    control['x1'] = control.mes.isin(x1.mes)
    control['macro_completa'] = control.mes.isin(macro.mes)
    control['bonos_sbs_presentes'] = control.mes.isin(bonos.mes)
    control['coincidencia'] = control.mes.isin(base_pre.mes)
    control.to_csv(SALIDAS / 'control_72_meses_reconstruccion.csv', index=False, encoding='utf-8-sig')
    registrar(f'RECONSTRUCCIÓN PROVISIONAL: panel ISIN-mes={len(panel_pre)}, '
             f'meses coincidentes={len(base_pre)}/72, ISIN sin clasificar={bonos.ISIN.nunique()}')
    print('\n=== RESULTADO PROVISIONAL (NO BASE CORPORATIVA DEFINITIVA) ===')
    print(f'X1: {len(x1)}/72 meses. Macroeconomía BCRP: {len(macro)}/72 meses.')
    print(f'Bonos: {len(bonos)} ISIN-mes, {bonos.ISIN.nunique()} ISIN sin clasificar.')
    print(f'Coincidencia para serie mensual: {len(base_pre)}/72 meses.')
    print('Archivo:', PROCESADOS / 'serie_mensual_SIN_CLASIFICAR.csv')
    if not modo_final:
        print('Para base corporativa final faltan clasificación oficial de ISIN y acreditación SBS de origen.')
        return
    comprobar_origen_bonos()
    buenos = verificar_clasificacion(set(bonos.ISIN))
    reporte_emisor = SALIDAS / 'conflictos_emisor_por_isin.csv'
    if reporte_emisor.exists():
        ambiguos = set(pd.read_csv(reporte_emisor, dtype=str)['ISIN'].dropna())
        if ambiguos.intersection(buenos):
            raise ValueError('Hay ISIN corporativos seleccionados con emisores ambiguos. '
                             'Verificar el reporte conflictos_emisor_por_isin.csv con fuentes oficiales '
                             'antes de generar una base definitiva.')
    bonos_corporativos = bonos[bonos.ISIN.isin(buenos)].copy()
    panel_final, base_final = ensamblar_mensual(bonos_corporativos, macro)
    meses = len(base_final)
    if meses < 60:
        raise ValueError(f'Solo {meses} meses de bonos corporativos verificados; mínimo 60, no generar base final')
    archivo = PROCESADOS / 'base_econometrica_mensual.csv'
    base_final.to_csv(archivo, index=False, encoding='utf-8-sig')
    panel_final.to_csv(PROCESADOS / 'panel_corporativo_isin_mes.csv', index=False, encoding='utf-8-sig')
    sha = hashlib.sha256(archivo.read_bytes()).hexdigest()
    (SALIDAS / 'sha256_base_econometrica.txt').write_text(
        f'{sha}  datos_procesados/base_econometrica_mensual.csv\n', encoding='utf-8')
    estado.write_text(json.dumps({'estado': 'final', 'sha256': sha, 'meses': meses},
                                 ensure_ascii=False, indent=2), encoding='utf-8')
    registrar(f'BASE CORPORATIVA FINAL: {meses} meses, {len(panel_final)} ISIN-mes, SHA256={sha}')
    print('BASE FINAL GENERADA:', archivo)
    print('SHA-256:', sha)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--final', action='store_true',
                    help='Generar base final SOLO si origen SBS y clasificación ISIN están documentados')
    ejecutar(ap.parse_args().final)
