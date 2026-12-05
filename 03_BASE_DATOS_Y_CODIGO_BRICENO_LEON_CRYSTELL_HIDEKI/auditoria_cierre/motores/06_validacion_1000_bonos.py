# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha: se registra en informe durante la ejecución
"""Validación documental de 17 bonos corporativos PEN y 1,000+ filas completas.

Utiliza exclusivamente archivos YA generados por 03 y 05.
No descarga datos, no inventa observaciones ni modifica archivos previos.
La verificación de la procedencia automática de los XLS SBS sigue PENDIENTE.
Ejecución desde la raíz: python codigo/06_validacion_1000_bonos.py
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PROCESADOS = RAIZ / 'datos_procesados'
SALIDAS = RAIZ / 'salidas'
COL_MACRO = ['X1_tasa_corporativa_largo_plazo', 'X3_bono_soberano', 'X4_tasa_referencia']
COL_MODELO = ['Y_tir', 'X1_tasa_corporativa_largo_plazo', 'X2_plazo', 'X3_bono_soberano', 'X4_tasa_referencia']

# Vencimientos contrastados por ISIN EXACTO con documentos del emisor, BVL, CAVALI, SMV.
# NO son valores estimados usando el panel: el panel se contrasta contra estas fechas.
URL_PLUZ = 'https://www.pluz.pe/content/dam/distribuidora-per%C3%BA-rebranding/documentos-pluz/inversionistas/entrega-de-bonos-y-otros-titulos/Bonos%20Corporativos%20Vigentes%20-%20Pluz%20Energia%20Per%C3%BA%20dic2024.pdf'
URL_PLUZ_2025 = 'https://www.pluz.pe/content/dam/distribuidora-per%C3%BA-rebranding/documentos-pluz/inversionistas/entrega-de-bonos-y-otros-titulos/Bonos%20y%20Papeles%20-%20Pluz%20Energia%20Per%C3%BA%20diciembre%202025.pdf'
URL_CAVALI = 'https://www.cavali.com.pe/emisores?page=14'
URL_UNACEM = 'https://www.smv.gob.pe/ConsultasP8/temp/Hi%20Resultados%20Recompra%20de%20Bonos.pdf'
URL_UNACEM_BVL = 'https://documents.bvl.com.pe/pubdif/infmen/202108c2.htm'
URL_ENGIE = 'https://documents.bvl.com.pe/pubdif/infmen/202106c2.htm'
URL_LUZ = 'https://documents.bvl.com.pe/pubdif/infmen/202104c2.htm'

# ISIN: (emisor estandarizado informativo, fecha de vencimiento original, fuente documental)
BONOS = {
    'PEP70101M464': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2020-08-06', URL_PLUZ),
    'PEP70101M506': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2032-05-10', URL_PLUZ_2025),
    'PEP70101M522': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2025-11-07', URL_PLUZ_2025),
    'PEP70101M530': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2033-01-25', URL_PLUZ_2025),
    'PEP70101M555': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2038-08-23', URL_PLUZ_2025),
    'PEP70101M571': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2038-11-20', URL_PLUZ_2025),
    'PEP70101M613': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2024-09-18', URL_PLUZ),
    'PEP70101M654': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2029-03-17', URL_PLUZ_2025),
    'PEP70101M670': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2024-10-12', URL_PLUZ),
    'PEP70101M688': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2025-11-13', URL_PLUZ_2025),
    'PEP70101M696': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2026-03-21', URL_PLUZ_2025),
    'PEP70101M704': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2028-05-16', URL_PLUZ_2025),
    'PEP70101M712': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2027-07-12', URL_PLUZ_2025),
    'PEP70101M720': ('ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', '2028-04-08', URL_PLUZ_2025),
    'PEP23900M103': ('UNACEM', '2023-03-08', URL_UNACEM_BVL),
    'PEP70210M083': ('ENGIE ENERGÍA PERÚ', '2026-06-23', URL_ENGIE),
    'PEP70252M275': ('LUZ DEL SUR', '2026-09-03', URL_LUZ),
}


def hash_archivo(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    SALIDAS.mkdir(exist_ok=True, parents=True)
    PROCESADOS.mkdir(exist_ok=True, parents=True)
    origen_bonos = PROCESADOS / 'panel_CANDIDATO_23_ISIN_NO_FINAL.csv'
    origen_macro = PROCESADOS / 'variables_bcrp_mensuales.csv'
    for ruta in (origen_bonos, origen_macro):
        if not ruta.is_file():
            raise SystemExit(f'Falta archivo necesario: {ruta}. Ejecuta 03 y 05 antes.')

    panel = pd.read_csv(origen_bonos, dtype={'ISIN': str, 'mes': str}, encoding='utf-8-sig')
    macro = pd.read_csv(origen_macro, dtype={'mes': str}, encoding='utf-8-sig')
    req = {'ISIN','mes','Y_tir','X2_plazo'}
    if not req.issubset(panel.columns) or not set(['mes', *COL_MACRO]).issubset(macro.columns):
        raise ValueError('Faltan las columnas mínimas del panel o de las series BCRP.')
    if panel.duplicated(['mes','ISIN']).any() or macro.mes.duplicated().any():
        raise ValueError('Hay claves repetidas en el panel o en las variables BCRP.')
    if panel.ISIN.isna().any() or panel.mes.isna().any():
        raise ValueError('Hay ISIN o meses vacíos.')
    if panel.ISIN.nunique() != 23:
        raise ValueError('El archivo candidato cambió. Revisar lista de bonos antes de continuar.')

    sample = panel[panel.ISIN.isin(BONOS)].copy()
    faltan_isin = set(BONOS) - set(sample.ISIN.unique())
    if faltan_isin:
        raise ValueError(f'Faltan bonos documentados: {sorted(faltan_isin)}')
    sample['emisor_documentado'] = sample['ISIN'].map({k:v[0] for k,v in BONOS.items()})
    sample['moneda_documentada'] = 'PEN'
    sample['tipo_documentado'] = 'bono_corporativo_no_financiero'
    sample['fecha_vencimiento_documentada'] = pd.to_datetime(sample.ISIN.map({k:v[1] for k,v in BONOS.items()}))
    sample['url_emision'] = sample.ISIN.map({k:v[2] for k,v in BONOS.items()})
    sample['inicio_mes'] = pd.to_datetime(sample.mes+'-01',errors='raise')
    sample['fin_mes'] = sample.inicio_mes + pd.offsets.MonthEnd(1)
    sample['min_plazo_esperado'] = (sample.fecha_vencimiento_documentada-sample.fin_mes).dt.days/365.25
    sample['max_plazo_esperado'] = (sample.fecha_vencimiento_documentada-sample.inicio_mes).dt.days/365.25
    sample['X2_plazo'] = pd.to_numeric(sample.X2_plazo, errors='raise')
    sample['Y_tir'] = pd.to_numeric(sample.Y_tir, errors='raise')
    sample['revision_plazo'] = sample.X2_plazo.between(sample.min_plazo_esperado-1e-5,sample.max_plazo_esperado+1e-5)
    if not sample.revision_plazo.all():
        err = sample[~sample.revision_plazo][['mes','ISIN','X2_plazo','min_plazo_esperado','max_plazo_esperado']]
        err.to_csv(SALIDAS/'ALERTA_INCONSISTENCIAS_PLAZO.csv',index=False,encoding='utf-8-sig')
        raise ValueError(f'{len(err)} plazos fuera del intervalo esperable. Revisar ALERTA_INCONSISTENCIAS_PLAZO.csv.')
    if sample[['Y_tir','X2_plazo']].isna().any().any() or sample.X2_plazo.le(0).any():
        raise ValueError('Y o X2 incompletas, o plazos no positivos.')

    final = sample.merge(macro[['mes', *COL_MACRO]],on='mes',how='left',validate='many_to_one')
    for col in COL_MODELO:
        final[col] = pd.to_numeric(final[col], errors='raise')
    faltantes = final[COL_MODELO].isna().sum().to_dict()
    if any(faltantes.values()):
        raise ValueError(f'Hay valores faltantes: {faltantes}')
    if len(final) < 1000 or final.mes.nunique() < 60 or final.ISIN.nunique() != 17:
        raise ValueError(f'No cumple objetivo: {len(final)} filas, {final.mes.nunique()} meses, {final.ISIN.nunique()} ISIN.')
    final = final.sort_values(['mes','ISIN']).drop(columns=['inicio_mes','fin_mes','min_plazo_esperado','max_plazo_esperado','revision_plazo']).reset_index(drop=True)
    final['fecha_vencimiento_documentada'] = final.fecha_vencimiento_documentada.dt.strftime('%Y-%m-%d')

    salida = PROCESADOS/'panel_17_ISIN_1000plus_PENDIENTE_ORIGEN_SBS.csv'
    final.to_csv(salida,index=False,encoding='utf-8-sig')
    fuentes = (final[['ISIN','emisor_documentado','moneda_documentada','tipo_documentado','fecha_vencimiento_documentada','url_emision']]
        .drop_duplicates('ISIN').sort_values('ISIN'))
    fuentes.to_csv(SALIDAS/'fuentes_17_bonos_auditados.csv',index=False,encoding='utf-8-sig')
    emisor = final.groupby('emisor_documentado').agg(filas=('ISIN','size'),bonos=('ISIN','nunique')).reset_index()
    emisor.to_csv(SALIDAS/'concentracion_muestra_17_bonos.csv',index=False,encoding='utf-8-sig')
    porcentaje = 100 * final.ISIN.str.startswith('PEP70101').sum() / len(final)
    informe = [
        'FINANZAS UNIDAD II — VALIDACIÓN DOCUMENTAL PRELIMINAR DE BONOS',
        f'Generado (UTC): {datetime.now(timezone.utc).isoformat()}',
        'ESTADO: NO FINAL. PENDIENTE ACREDITAR EXTRACCIÓN PROGRAMÁTICA SBS Y VERIFICAR TIR CONTRA LA FUENTE.',
        f'ISIN bonos corporativos PEN contrastados: {final.ISIN.nunique()}',
        f'Registros completos ISIN-mes: {len(final)}',
        f'Meses cubiertos: {final.mes.nunique()} de 72 (2020-2025)',
        f'Registros por variable: '+', '.join(f'{col}={final[col].count()}' for col in COL_MODELO),
        'ATENCIÓN: X1, X3 y X4 tienen SOLO 72 valores temporales originales; en panel se repiten por cada bono.',
        f'Concentración en instrumentos ENEL/PLUZ: {porcentaje:.2f}% del panel; pocos emisores distintos.',
        'X2: compatible con vencimiento oficial dentro del mes para TODAS las filas seleccionadas.',
        'La validación de X2 por rango mensual NO verifica el valor diario exacto ni certifica cada TIR SBS.',
        'La verificación documental de ISIN/tipo/PEN no sustituye el manifiesto automático de SBS.',
        f'SHA256 panel origen={hash_archivo(origen_bonos)}',
        f'SHA256 BCRP origen={hash_archivo(origen_macro)}',
        f'SHA256 panel salida={hash_archivo(salida)}',
        'NO ejecutar regresión como definitiva; falta revisar riesgo de dependencia y concentración por emisor.',
    ]
    (SALIDAS/'informe_validacion_1000_bonos_NO_FINAL.txt').write_text('\n'.join(informe)+'\n',encoding='utf-8')
    print('\n=== VALIDACIÓN DOCUMENTAL REALIZADA: NO FINAL ===')
    print(f'{len(final)} filas completas; {final.ISIN.nunique()} bonos; {final.mes.nunique()}/72 meses')
    for col in COL_MODELO:
        print(f'  {col}: {final[col].count()} filas completas')
    print('AVISO: las tasas macro BCRP tienen 72 periodos distintos, no 1081 observaciones temporales.')
    print('AVISO: verificación SBS original y concentración siguen pendientes.')
    print('Archivo:',salida)
    print('Informe:',SALIDAS/'informe_validacion_1000_bonos_NO_FINAL.txt')


if __name__ == '__main__':
    main()
