# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Brice?o Le?n Crystell Hideki
# Matr?cula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracci?n: consultar log_ejecucion.txt (UTC)
"""FINANZAS UNIDAD II — ejecución integrada y trazable.

Desde raíz FINANZAS_UNIDAD_II:
  python codigo/04_analisis.py

Prioriza panel SBS reconstruido nuevo; si no existe usa panel histórico adjunto y
MARCA explícitamente el resultado como sensibilidad, no como modelo principal.
No descarga datos, no reemplaza archivos originales ni pretende causalidad.
"""
from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan, acorr_breusch_godfrey

FECHA_INICIO = "2020-01-01"
FECHA_CORTE = "2025-12-31"

ROOT = Path(__file__).resolve().parents[1]
RAW_NEW = ROOT/'datos_procesados'/'datos_procesados_2024200485D.csv'
RAW_HIST = ROOT/'datos_procesados'/'panel_17_ISIN_1000plus_PENDIENTE_ORIGEN_SBS.csv'
OUT = ROOT/'salidas'/'analisis_integrado_VERIFICACION'
ISSUERS = ['ENEL DISTRIBUCIÓN / PLUZ ENERGÍA', 'ENGIE ENERGÍA PERÚ', 'LUZ DEL SUR']
MACRO = ['X1_tasa_corporativa_largo_plazo', 'X3_bono_soberano','X4_tasa_referencia']
EXOG = ['X1_tasa_corporativa_largo_plazo', 'X2_plazo', 'X3_bono_soberano', 'X4_tasa_referencia']
MONTHS = pd.period_range(FECHA_INICIO[:7], FECHA_CORTE[:7], freq='M').astype(str).tolist()

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    if RAW_NEW.is_file():
        source=RAW_NEW
        scenario='cobertura_nueva_SBS_RECONSTRUIDA'
        historic=False
    elif RAW_HIST.is_file():
        source=RAW_HIST
        scenario='cobertura_historica_PANEL_PRELIMINAR'
        historic=True
    else:
        raise FileNotFoundError('Falta el panel nuevo en salidas/reconstruccion_nueva_SBS_NO_FINAL o el panel histórico en datos_procesados.')
    d=pd.read_csv(source, encoding='utf-8-sig')
    required=['mes','ISIN','emisor_documentado','Y_tir','X2_plazo',*MACRO]
    missing=set(required)-set(d.columns)
    if missing: raise ValueError(f'Columnas ausentes: {missing}')
    if len(d)!=1081 or d.ISIN.nunique()!=17 or d[['mes','ISIN']].duplicated().any():
        raise ValueError('La muestra NO cumple 1081 registros únicos y 17 ISIN.')
    if sorted(d.mes.unique().tolist())!=MONTHS: raise ValueError('Meses fuera de 2020-01 a 2025-12.')
    for c in ['Y_tir','X2_plazo',*MACRO]:
        d[c]=pd.to_numeric(d[c],errors='raise')
        if not np.isfinite(d[c]).all():raise ValueError(f'Valores no finitos: {c}')
    if (d.X2_plazo<=0).any(): raise ValueError('Plazo X2 no positivo en panel')
    if not set(ISSUERS).issubset(set(d.emisor_documentado.unique())):raise ValueError('Falta uno de los tres emisores principales')
    for c in MACRO:
        if (d.groupby('mes')[c].nunique()!=1).any(): raise ValueError(f'{c} varía dentro del mismo mes')
    main_d=d[d.emisor_documentado.isin(ISSUERS)].copy()
    pairs=main_d.groupby(['mes','emisor_documentado'])[['Y_tir','X2_plazo']].mean().reset_index()
    counts=pairs.groupby('mes').emisor_documentado.nunique()
    if not (counts==3).all():raise ValueError('No están los tres emisores en cada mes')
    monthly=pairs.groupby('mes')[['Y_tir','X2_plazo']].mean().join(d.groupby('mes')[MACRO].first()).reset_index()
    monthly=monthly.sort_values('mes').reset_index(drop=True)
    isins=d.groupby('mes')[['Y_tir','X2_plazo']].mean().reset_index()
    for c in ['Y_tir',*EXOG]:monthly['d_'+c]=monthly[c].diff()
    monthly['d_Y_rezago1']=monthly['d_Y_tir'].shift(1)
    terms=['d_'+c for c in EXOG]
    base=monthly[['mes','d_Y_tir',*terms,'d_Y_rezago1']].dropna().reset_index(drop=True)
    if len(base)!=70 or base.mes.iloc[0]!='2020-03' or base.mes.iloc[-1]!='2025-12':
        raise ValueError('Debe haber 70 periodos comparables marzo 2020 a diciembre 2025')
    a=sm.OLS(base.d_Y_tir,sm.add_constant(base[terms],has_constant='add')).fit()
    b=sm.OLS(base.d_Y_tir,sm.add_constant(base[terms+['d_Y_rezago1']],has_constant='add')).fit()
    reports=[];coefs=[]
    for name,m in [('A_misma_muestra',a),('B_misma_muestra',b)]:
        robust=m.get_robustcov_results(cov_type='HAC',maxlags=3)
        reports.append({'modelo':name,'n':int(m.nobs),'R2_ajustado':float(m.rsquared_adj),'AIC':float(m.aic),'BIC':float(m.bic),'DW':float(sm.stats.stattools.durbin_watson(m.resid)),
             'BG_p_lag3':float(acorr_breusch_godfrey(m,nlags=3)[1]),'BP_p':float(het_breuschpagan(m.resid,m.model.exog)[1])})
        for term,coef,se,p in zip(m.params.index,robust.params,robust.bse,robust.pvalues):
            coefs.append({'modelo':name,'termino':term,'coeficiente':float(coef),'error_estandar_HAC':float(se),'p_HAC':float(p)})
    OUT.mkdir(parents=True,exist_ok=True)
    monthly.to_csv(OUT/'serie_mensual_tres_emisores.csv',index=False,encoding='utf-8-sig')
    base.to_csv(OUT/'base_regresion_70_meses.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(reports).to_csv(OUT/'comparacion_modelos_A_B.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(coefs).to_csv(OUT/'coeficientes_HAC.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame({'mes':monthly.mes,'Y_tres_emisores':monthly.Y_tir,'Y_igual_peso_17_ISIN_disponibles':isins.Y_tir}).to_csv(OUT/'ponderaciones_Y.csv',index=False,encoding='utf-8-sig')
    fig,ax=plt.subplots(figsize=(11,4));ax.plot(monthly.mes,monthly.Y_tir,label='TIR promedio, 3 emisores');ax.set_xticks(monthly.mes.iloc[::6]);ax.tick_params(axis='x',rotation=45);ax.set_ylabel('TIR (%)');ax.set_title('TIR corporativa mensual, enero 2020 - diciembre 2025');ax.grid(alpha=.25);ax.legend();fig.tight_layout();fig.savefig(OUT/'grafico_Y_mensual.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4));ax.scatter(b.fittedvalues,b.resid,alpha=.7);ax.axhline(0,color='black',linestyle='--',linewidth=1);ax.set_xlabel('Variación de Y estimada');ax.set_ylabel('Residuo');ax.set_title('Residuos del modelo B');fig.tight_layout();fig.savefig(OUT/'grafico_residuos_B.png',dpi=160);plt.close(fig)
    flag=('ATENCIÓN: panel HISTÓRICO; corresponde a la sensibilidad de cobertura histórica, NO al modelo principal reconstruido.' if historic else 'Panel SBS reconstruido nuevo: serie principal propuesta, aún sujeta a validación documental.')
    manifest={'fecha_utc':datetime.now(timezone.utc).isoformat(),'fuente_panel':str(source.relative_to(ROOT)),'sha256_panel':sha(source),'escenario':scenario,'registros_panel':len(d),'numero_ISIN':int(d.ISIN.nunique()),'meses':len(monthly),'meses_regresion':len(base),'R2_ajustado_B':float(b.rsquared_adj),'advertencia':flag}
    (OUT/'MANIFIESTO.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['FINANZAS UNIDAD II — ANÁLISIS INTEGRADO PARA VERIFICACIÓN','',flag,'','RESULTADOS (mismos 70 meses):',pd.DataFrame(reports).to_string(index=False,float_format=lambda v:f'{v:.5f}'),'', 'COEFICIENTES Y p CON HAC(3):',pd.DataFrame(coefs).to_string(index=False,float_format=lambda v:f'{v:.6f}'),'',
       'La estimación relaciona cambios mensuales; no demuestra causalidad.', 'Tres emisores del sector eléctrico; la serie no representa todo el mercado peruano.', 'Los errores HAC no corrigen endogeneidad, variables omitidas ni incertidumbre de integración.', 'Persisten verificaciones de vigencia ISIN, valorizaciones festivas y respaldo documental.']
    (OUT/'LECTURA_RESULTADOS.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('ANÁLISIS INTEGRADO EJECUTADO — VERIFICACIÓN')
    print(flag)
    print(f'Panel: {len(d)} ISIN-mes / {d.ISIN.nunique()} ISIN; serie: {len(monthly)} meses; modelos: 70 meses')
    print(f'Modelo B R2 ajustado: {b.rsquared_adj:.6f}; BP p: {het_breuschpagan(b.resid,b.model.exog)[1]:.6f}')
    print('Salidas:',OUT)

if __name__=='__main__':main()
