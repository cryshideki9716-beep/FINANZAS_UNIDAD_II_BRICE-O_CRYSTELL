# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

"""Control 13: auditoría local de fechas, moneda y reproducción mensual Y/X2.
No descarga ni modifica fuentes, panel o regresiones. No certifica saldo vivo.
"""
import csv, sys, math, importlib.util
from pathlib import Path
from datetime import datetime, timezone, date
from collections import defaultdict, Counter
ROOT=Path(__file__).resolve().parents[2]

def load(name):
    paths=[ROOT/'codigo'/'auxiliares'/name, ROOT/'codigo'/name]
    p=next(p for p in paths if p.is_file())
    spec=importlib.util.spec_from_file_location(p.stem,p)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def save(p,rows,fields):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

def main():
    aud=load('02g_consolidar_evidencias_SBS_72_meses.py'); reader=load('03b_reconstruccion_controlada_SBS_nueva.py')
    doc=read(ROOT/'salidas/control_documental_17_isin_NO_FINAL/matriz_documental_17_isin_NO_FINAL.csv')
    refs={r['ISIN']:date.fromisoformat(r['vencimiento_referencia_NO_VERIFICADO']) for r in doc}
    panel=read(ROOT/'salidas/reconstruccion_nueva_SBS_NO_FINAL/panel_17_isin_SBS_NUEVA_NO_FINAL.csv')
    idx={(r['mes'],r['ISIN']):r for r in panel}
    if len(doc)!=17 or len(refs)!=17 or len(panel)!=1081 or len(idx)!=1081 or set(refs)!={k[1] for k in idx}: raise ValueError('Muestra incompatible')
    stats=defaultdict(list); accepted=defaultdict(dict); issues=[]; conflicts=set()
    for y in range(2020,2026):
        for m in range(1,13):
            e=aud.verificar_mes(ROOT,y,m); mes=e['mes']; p=ROOT/e['archivo_relativo']; count=0; header=False
            for n,r in reader.filas_xlsx(p):
                if n<=2:
                    if n==2:
                        expected={'A':'Fecha','C':'ISIN','D':'Emisor','E':'Moneda','H':'TIR %','N':'F. Vencimiento'}
                        if any(r.get(k)!=v for k,v in expected.items()): raise ValueError(f'Encabezado inesperado {p.name}')
                        header=True
                    continue
                count+=1; i=r.get('C','').strip()
                if i not in refs: continue
                reasons=[]; f=v=None; tir=None
                try: f=datetime.strptime(r.get('A',''),'%d/%m/%Y').date()
                except ValueError: reasons.append('FECHA_INVALIDA')
                try: v=datetime.strptime(r.get('N',''),'%d/%m/%Y').date()
                except ValueError: reasons.append('VENCIMIENTO_INVALIDO')
                try:
                    tir=float(r.get('H','').replace(',','.'))
                    if not math.isfinite(tir): raise ValueError()
                except ValueError: reasons.append('TIR_INVALIDA')
                if r.get('E')!='PEN': reasons.append('MONEDA_DISTINTA_PEN')
                if f and f.strftime('%Y-%m')!=mes: reasons.append('FECHA_FUERA_MES')
                if v and v!=refs[i]: reasons.append('VENCIMIENTO_DIFERENTE_REFERENCIA')
                if f and v and f>=v: reasons.append('PLAZO_NO_POSITIVO_SBS')
                if f and f>=refs[i]: reasons.append('FECHA_EN_O_POSTERIOR_VENCIMIENTO_REFERENCIA')
                valid=not reasons
                if valid:
                    value=(tir,(v-f).days/365.25); group=accepted[mes,i]
                    if f in group and any(abs(a-b)>1e-10 for a,b in zip(group[f],value)):
                        reasons.append('DUPLICADO_CONTRADICTORIO'); conflicts.add((mes,i))
                    else: group[f]=value
                stats[i].append((f,v,r.get('E',''),r.get('D',''),not reasons))
                if reasons: issues.append(dict(ISIN=i,mes=mes,archivo=e['archivo_relativo'],sha256=e['sha256'],fila=n,fecha=r.get('A',''),vencimiento_SBS=r.get('N',''),vencimiento_referencia=str(refs[i]),moneda=r.get('E',''),razones=';'.join(reasons)))
            if not header or count!=int(e['filas_declaradas']): raise ValueError(f'Conteo o encabezado incompatible {mes}: {count}')
            print(mes,'OK',flush=True)
    dif=[]
    for k in sorted(set(idx)|set(accepted)):
        r=idx.get(k); vals=list(accepted.get(k,{}).values()); ok=False; dy=dx=''
        if r and vals:
            dy=math.fsum(a[0] for a in vals)/len(vals)-float(r['Y_tir']); dx=math.fsum(a[1] for a in vals)/len(vals)-float(r['X2_plazo']); ok=abs(dy)<1e-9 and abs(dx)<1e-9 and len(vals)==int(r['n_cotizaciones']) and k not in conflicts
        if not ok: dif.append(dict(mes=k[0],ISIN=k[1],n_recalculado=len(vals),n_panel=r['n_cotizaciones'] if r else '',delta_Y=dy,delta_X2=dx))
    summary=[]
    for i in sorted(refs):
        rows=stats[i]; fs=[x[0] for x in rows if x[0]]; used=[f for (mes,j),g in accepted.items() if i==j for f in g]; summary.append(dict(ISIN=i,primera_fecha_SBS=min(fs,default=''),ultima_fecha_SBS=max(fs,default=''),primera_fecha_utilizada=min(used,default=''),ultima_fecha_utilizada=max(used,default=''),vencimiento_referencia=str(refs[i]),vencimientos_SBS=';'.join(sorted({str(x[1]) for x in rows if x[1]})),monedas=';'.join(sorted({x[2] for x in rows})),emisores_SBS=';'.join(sorted({x[3] for x in rows})),filas_originales=len(rows),fechas_utilizadas=len(used),filas_con_incidencias=sum(not x[4] for x in rows),meses_panel=sum(k[1]==i for k in idx),meses_recalculados=sum(k[1]==i for k in accepted)))
    out=ROOT/'salidas'/('control_13_vigencia_diaria_NO_FINAL_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')); out.mkdir(parents=True)
    save(out/'VALIDACION_DIARIA_17_ISIN.csv',summary,list(summary[0])); save(out/'INCIDENCIAS_VIGENCIA_ISIN.csv',issues,['ISIN','mes','archivo','sha256','fila','fecha','vencimiento_SBS','vencimiento_referencia','moneda','razones']); save(out/'DIFERENCIAS_PANEL.csv',dif,['mes','ISIN','n_recalculado','n_panel','delta_Y','delta_X2'])
    text=f'CONTROL 13 - NO FINAL\nLibros auditados: 72\nISIN con registros: {sum(bool(stats[i]) for i in refs)}/17\nFilas originales seleccionadas por ISIN: {sum(map(len,stats.values()))}\nFilas con incidencias: {len(issues)}\nMotivos: {dict(Counter(s for r in issues for s in r["razones"].split(";")))}\nClaves panel: {len(idx)}\nClaves recalculadas: {len(accepted)}\nClaves con diferencias: {len(dif)}\nNo certifica vigencia juridica, saldo ni consulta externa en vivo.\n'
    (out/'INFORME_VALIDACION_DIARIA.txt').write_text(text,encoding='utf-8'); print(text); print('Salida:',out.relative_to(ROOT))
    return int(bool(dif))
if __name__=='__main__': sys.exit(main())
