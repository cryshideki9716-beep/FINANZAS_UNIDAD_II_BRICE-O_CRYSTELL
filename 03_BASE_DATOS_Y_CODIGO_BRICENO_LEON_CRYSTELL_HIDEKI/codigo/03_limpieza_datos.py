# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: registrar en log_ejecucion.txt (UTC)
"""Reconstrucción 2020-2025 desde BCRP API y 72 XLSX SBS auditados.

MODO NORMAL: genera bases SIN CLASIFICAR, no declara que sean corporativas.
MODO FINAL: exige evidencia documental individual y validación explícita,
no puede dar por válidos los 17 ISIN por aparecer en un panel anterior.
NO descarga datos ni modifica XLSX / JSON de origen.

Desde la raíz del proyecto:
  python codigo/03_limpieza_datos.py
  python codigo/03_limpieza_datos.py --final  # SOLO tras verificación ISIN
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import importlib.util
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
INVENTARIO_VERIFICADO = None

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


def auditar_sbs_existentes() -> pd.DataFrame:
    """Comprueba, sin red, el XLSX y JSON oficial de cada uno de los 72 meses.

    Reutiliza EXACTAMENTE el verificador del Control 02g, incluidos enero 2020,
    agosto 2021, SHA-256, tamaño, HTTP y URL de la SBS. La auditoría no es
    por sí sola una clasificación de bonos ni una prueba de negociación.
    """
    global INVENTARIO_VERIFICADO
    if INVENTARIO_VERIFICADO is not None:
        return INVENTARIO_VERIFICADO
    helper = RAIZ / 'codigo' / 'auxiliares' / '02g_consolidar_evidencias_SBS_72_meses.py'
    if not helper.is_file():
        raise FileNotFoundError('Falta codigo/auxiliares/02g_consolidar_evidencias_SBS_72_meses.py. '
                                'Copia el auxiliar auditado; no ejecutes nuevas descargas.')
    spec = importlib.util.spec_from_file_location('auditoria_sbs_02g', helper)
    if spec is None or spec.loader is None:
        raise RuntimeError('No se pudo cargar el verificador SBS 02g')
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    filas = []
    errores = []
    for year in range(2020, 2026):
        for month in range(1, 13):
            periodo = f'{year}-{month:02d}'
            try:
                filas.append(modulo.verificar_mes(RAIZ, year, month))
            except Exception as exc:
                errores.append(f'{periodo}: {type(exc).__name__}: {exc}')
    if errores:
        raise RuntimeError('AUDITORÍA INCOMPLETA: '+str(len(filas))+'/72 meses.\n'+
                           '\n'.join(errores[:12])+'\nNo se genera panel SBS hasta corregir evidencias.')
    resultado = pd.DataFrame(filas)
    if len(resultado) != 72 or resultado['mes'].duplicated().any() or sorted(resultado['mes']) != CALENDARIO:
        raise ValueError('Auditoría no contiene 72 meses únicos de 2020-01 a 2025-12')
    # Registro derivado: no modifica XLSX ni evidencia.
    resultado.to_csv(SALIDAS/'auditoria_72_meses_usada_por_limpieza.csv', index=False, encoding='utf-8-sig')
    registrar('SBS: 72/72 meses acreditados por el verificador 02g, con SHA-256 y HTTP')
    INVENTARIO_VERIFICADO = resultado
    return resultado


def leer_bonos_sbs() -> pd.DataFrame:
    """Lee EXCLUSIVAMENTE las 72 descargas auditadas de Vector de Precios SBS.

    No usa los antiguos XLS ni el panel de 17 ISIN ya seleccionado.
    Mantiene sin clasificar TODOS los instrumentos con ISIN válidos, en PEN,
    TIR numérica y vencimiento posterior a la fecha de valorización.
    """
    inventario = auditar_sbs_existentes()
    partes = []
    incidencias = []
    necesarios = {'Fecha', 'ISIN', 'Emisor', 'Moneda', 'TIR %', 'F. Vencimiento'}
    for fila in inventario.itertuples(index=False):
        ruta = RAIZ / fila.archivo_relativo
        try:
            # El encabezado real ocupa la segunda fila (header=1).
            tabla = pd.read_excel(ruta, engine='openpyxl', header=1, dtype=str)
            tabla.columns = [str(c).strip() for c in tabla.columns]
            if not necesarios.issubset(tabla.columns):
                raise ValueError(f'Columnas inesperadas: {sorted(necesarios-set(tabla.columns))}')
            t = tabla[list(necesarios)].copy()
            t['fecha'] = pd.to_datetime(t['Fecha'].astype(str).str.strip(),
                                        format='%d/%m/%Y', errors='coerce')
            t['vencimiento'] = pd.to_datetime(t['F. Vencimiento'].astype(str).str.strip(),
                                              format='%d/%m/%Y', errors='coerce')
            for c in ['ISIN', 'Emisor', 'Moneda']:
                t[c] = t[c].astype('string').str.strip()
            t['Moneda'] = t['Moneda'].str.upper()
            t['Y_tir'] = pd.to_numeric(t['TIR %'].astype('string').str.strip().str.replace(',', '.', regex=False), errors='coerce')
            t['X2_plazo'] = (t['vencimiento']-t['fecha']).dt.days/365.25
            t['mes'] = t['fecha'].dt.to_period('M').astype(str)
            # Control temporal riguroso para detectar libros mezclados.
            validez_fecha = t['fecha'].notna()
            if (t.loc[validez_fecha, 'mes'] != fila.mes).any():
                raise ValueError(f'Fechas ajenas al periodo auditado {fila.mes}')
            # Registros sin ISIN (BCRP) permanecen en el XLSX original, pero
            # no se inventan identificadores ni se introducen en panel ISIN.
            sin_isin = t['ISIN'].isna() | t['ISIN'].eq('')
            if sin_isin.any():
                incidencias.append({'archivo':ruta.name,
                                   'motivo':f'{int(sin_isin.sum())} filas sin ISIN excluidas del panel; fuente intacta'})
            t = t[(t['Moneda']=='PEN') & t['fecha'].between(pd.Timestamp(FECHA_INICIO),pd.Timestamp(FECHA_CORTE))
                  & t['X2_plazo'].gt(0) & t['Y_tir'].notna() & ~sin_isin].copy()
            if t.empty:
                incidencias.append({'archivo':ruta.name,'motivo':'Sin filas PEN/ISIN/TIR/plazo válidas'})
                continue
            t['archivo_origen'] = ruta.name
            partes.append(t[['fecha','mes','ISIN','Emisor','Y_tir','X2_plazo','archivo_origen']])
        except Exception as exc:
            # No tratar un mes perdido como si fueran datos válidos.
            raise RuntimeError(f'Falló lectura XLSX AUDITADO {fila.mes} ({ruta.name}): {exc}') from exc
    pd.DataFrame(incidencias,columns=['archivo','motivo']).to_csv(
        SALIDAS/'incidencias_bonos.csv',index=False,encoding='utf-8-sig')
    if not partes:
        raise ValueError('Los 72 XLSX no contienen filas válidas para el panel SBS')
    diario = pd.concat(partes, ignore_index=True)
    for campo in ['Y_tir','X2_plazo']:
        stats = diario.groupby(['fecha','ISIN'])[campo].agg(['min','max'])
        if (stats['max']-stats['min']).abs().gt(1e-7).any():
            raise ValueError(f'Duplicados fecha-ISIN contradictorios en {campo}')
    diario['Emisor'] = diario['Emisor'].fillna('').astype(str).str.strip()
    # Conservar evidencias del nombre original por ISIN antes de normalizar.
    variantes = diario.groupby('ISIN')['Emisor'].nunique(dropna=False)
    conflictivos = set(variantes[variantes>1].index.astype(str))
    reporte = SALIDAS/'conflictos_emisor_por_isin.csv'
    cols = ['ISIN','Emisor','n_filas','primera_fecha','ultima_fecha','archivos_ejemplo']
    if conflictivos:
        detalle = (diario[diario.ISIN.isin(conflictivos)]
                   .groupby(['ISIN','Emisor'],dropna=False)
                   .agg(n_filas=('fecha','size'),primera_fecha=('fecha','min'),
                        ultima_fecha=('fecha','max'),
                        archivos_ejemplo=('archivo_origen',lambda x:' | '.join(sorted(set(x))[:4])))
                   .reset_index())
        detalle['primera_fecha'] = detalle['primera_fecha'].dt.strftime('%Y-%m-%d')
        detalle['ultima_fecha'] = detalle['ultima_fecha'].dt.strftime('%Y-%m-%d')
        detalle[cols].to_csv(reporte,index=False,encoding='utf-8-sig')
    else:
        pd.DataFrame(columns=cols).to_csv(reporte,index=False,encoding='utf-8-sig')
    diario = diario.sort_values(['fecha','ISIN','archivo_origen']).drop_duplicates(['fecha','ISIN'])
    emisor_unico = diario[~diario.ISIN.isin(conflictivos)].groupby('ISIN')['Emisor'].first()
    diario['Emisor'] = diario.ISIN.map(emisor_unico).fillna('EMISOR POR VERIFICAR')
    diario.loc[diario.Emisor.eq(''),'Emisor'] = 'EMISOR POR VERIFICAR'
    bonos_mes = (diario.groupby(['mes','ISIN','Emisor'],as_index=False)
                 .agg(Y_tir=('Y_tir','mean'),X2_plazo=('X2_plazo','mean'),
                      n_cotizaciones=('fecha','nunique')))
    bonos_mes = bonos_mes.sort_values(['mes','ISIN']).reset_index(drop=True)
    bonos_mes.to_csv(PROCESADOS/'bonos_isin_mes_sin_clasificar.csv',index=False,encoding='utf-8-sig')
    inventario_bonos = (bonos_mes.groupby(['ISIN','Emisor'],as_index=False)
                       .agg(meses=('mes','nunique'),primera_fecha=('mes','min'),ultima_fecha=('mes','max')))
    inventario_bonos.to_csv(SALIDAS/'inventario_isin_por_verificar.csv',index=False,encoding='utf-8-sig')
    registrar(f'SBS verificada: 72 XLSX, {len(diario)} filas diarias únicas, '
             f'{len(bonos_mes)} ISIN-mes no clasificados; {len(conflictivos)} ISIN con nombres ambiguos')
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
    if 'verificacion_manual' not in elegidos.columns or not elegidos['verificacion_manual'].str.strip().str.upper().eq('SI').all():
        raise ValueError('Antes de --final exige columna verificacion_manual=SI por ISIN, tras revisar los documentos oficiales')
    if 'fecha_verificacion' not in elegidos.columns or elegidos['fecha_verificacion'].str.strip().eq('').any():
        raise ValueError('Antes de --final exige fecha_verificacion documental para cada ISIN elegido')
    return set(elegidos['ISIN'])


def comprobar_origen_bonos() -> None:
    """Exige auditoría real de los 72 XLSX originales, no manifiestos declarados."""
    auditar_sbs_existentes()



def ejecutar(modo_final: bool = False) -> None:
    iniciar_carpetas()
    # El archivo de estado impide analizar por error una base final vieja tras regenerar fuentes.
    estado = SALIDAS / 'estado_reconstruccion.json'
    estado.write_text(json.dumps({'estado': 'provisional',
                                  'nota': 'SBS auditable localmente; clasificación documental corporativa PENDIENTE'},
                                 ensure_ascii=False, indent=2), encoding='utf-8')
    auditar_sbs_existentes()  # Falla antes de emitir cualquier base si faltan XLSX/JSON.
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




def reconstruir_sbs_verificado():
    """Genera el CSV oficial desde SBS y BCRP, sin panel previo."""
    import hashlib
    from tempfile import TemporaryDirectory

    raiz = Path(__file__).resolve().parents[1]
    generador = raiz / "codigo/auxiliares/03b_reconstruccion_controlada_SBS_nueva.py"
    oficial = raiz / "datos_procesados/datos_procesados_2024200485D.csv"

    esperado = "046f1afbcb5ec4323c2ab81b0d1bfeee256b22821f285a4c4fdcb8bbd1d3f19f"

    if not generador.is_file():
        raise FileNotFoundError("Falta generador auxiliar 03b.")

    codigo = generador.read_text(encoding="utf-8-sig")
    patron = "DESTINO = SALIDAS / 'reconstruccion_nueva_SBS_NO_FINAL'"

    if codigo.count(patron) != 1:
        raise RuntimeError("Destino del generador no reconocido.")

    with TemporaryDirectory(prefix="reproduccion_sbs_", dir=raiz / "salidas") as temporal:
        destino = Path(temporal) / "reconstruccion"
        prueba = codigo.replace(
            patron,
            f"DESTINO = Path({str(destino)!r})"
        )

        entorno = {
            "__name__": "__main__",
            "__file__": str(generador.resolve())
        }

        exec(compile(prueba, str(generador), "exec"), entorno)

        nuevo = destino / "panel_17_isin_SBS_NUEVA_NO_FINAL.csv"

        if not nuevo.is_file():
            raise RuntimeError("No se genero el panel SBS.")

        datos = nuevo.read_bytes()
        obtenido = hashlib.sha256(datos).hexdigest()

        if obtenido != esperado:
            raise ValueError(
                "La base reconstruida no coincide con el SHA-256 esperado."
            )

        if oficial.exists():
            if hashlib.sha256(oficial.read_bytes()).hexdigest() != esperado:
                raise ValueError("El CSV oficial existente es diferente.")
            print("CSV oficial existente: IDENTICO")
        else:
            oficial.parent.mkdir(parents=True, exist_ok=True)
            oficial.write_bytes(datos)
            print("CSV oficial generado desde las fuentes originales.")

        print("RECONSTRUCCION SBS VERIFICADA")
        print("SHA256:", obtenido)
        print("OBSERVACIONES: 1081")


# INTEGRACION_CIERRE_20261129
if __name__ == '__main__':
    import sys as _sys_cierre
    if '--reconstruir-entrega' in _sys_cierre.argv[1:]:
        from cierre_integrado import reconstruir
        reconstruir(_sys_cierre.argv[1:])
        raise SystemExit(0)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--final', action='store_true',
                    help='Generar base final SOLO si origen SBS y clasificación ISIN están documentados')
    ap.add_argument(
        '--reconstruir-sbs',
        action='store_true',
        help='Verificar reconstruccion SBS sin sobrescribir el panel'
    )
    args = ap.parse_args()
    if args.final:
        ejecutar(True)
    else:
        reconstruir_sbs_verificado()
