# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)
"""Modos explícitos de cierre: descarga aislada y reconstrucción archivada."""
import argparse, datetime, hashlib, importlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PANEL=Path('salidas/reconstruccion_nueva_SBS_NO_FINAL/panel_17_isin_SBS_NUEVA_NO_FINAL.csv')
EXPECTED='046f1afbcb5ec4323c2ab81b0d1bfeee256b22821f285a4c4fdcb8bbd1d3f19f'
def marca(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ejecutar_lote(args):
    p=argparse.ArgumentParser(); p.add_argument('--lote-sbs',action='store_true'); p.add_argument('--desde',required=True); p.add_argument('--cantidad',type=int,default=1); p.add_argument('--condiciones-revisadas',action='store_true'); p.add_argument('--solo-plan',action='store_true'); a=p.parse_args(args)
    import motor_sbs_lotes as m
    lista=m.meses(a.desde,a.cantidad)
    print('Meses solicitados:',lista,'; no se sobrescriben originales')
    if a.solo_plan: return
    if not a.condiciones_revisadas: p.error('Revisar términos del portal antes de autorizar la extracción.')
    # Aislar una nueva descarga de todas las evidencias originales.
    out=ROOT/'salidas'/('extraccion_sbs_en_vivo_'+marca()); out.mkdir()
    m.SALIDAS=out; m.DESTINO=out/'descargas_nuevas_bonos_sbs'; m.MANIFIESTO=out/'manifiesto_descargas_NUEVAS_bonos_sbs.csv'; m.DESTINO.mkdir()
    import comun; comun.LOG=out/'log_ejecucion.txt'
    m.comprobar_robots(); import asyncio; asyncio.run(m.ejecutar(lista))
    print('Evidencia nueva aislada:',out)
def reconstruir(args):
    p=argparse.ArgumentParser(); p.add_argument('--reconstruir-entrega',action='store_true'); p.parse_args(args)
    out=ROOT/'salidas'/('consolidacion_local_'+marca()); out.mkdir()
    with tempfile.TemporaryDirectory(prefix='finanzas_cierre_') as t:
        w=Path(t); shutil.copytree(ROOT/'auditoria_cierre'/'motores',w/'codigo'); (w/'datos_crudos').mkdir(); (w/'datos_procesados').mkdir(); (w/'salidas').mkdir()
        for f in (ROOT/'datos_crudos').glob('*.json'):
            if f.name.startswith(('BCRP_','PN07804NM_')): shutil.copy2(f,w/'datos_crudos'/f.name)
        for f in (ROOT/'salidas').iterdir():
            if f.is_dir() and (f.name=='descargas_nuevas_bonos_sbs' or f.name.startswith('prueba_mes_sbs_202001_')): shutil.copytree(f,w/'salidas'/f.name)
        f=ROOT/'datos_procesados'/'panel_17_ISIN_1000plus_PENDIENTE_ORIGEN_SBS.csv'
        if f.is_file(): shutil.copy2(f,w/'datos_procesados'/f.name)
        with (out/'ejecucion.txt').open('w',encoding='utf-8') as log:
            for cmd in [['-c',"import sys,importlib;sys.path.insert(0,'codigo');m=importlib.import_module('03_limpieza_datos');x=m.leer_x1_mensual().merge(m.leer_diaria_bcrp('PD31893DD','X3_bono_soberano','media'),on='mes',validate='one_to_one').merge(m.leer_diaria_bcrp('PD12301MD','X4_tasa_referencia','ultimo'),on='mes',validate='one_to_one');assert len(x)==72;x.to_csv('datos_procesados/variables_bcrp_mensuales.csv',index=False,encoding='utf-8-sig')"],['codigo/03b_reconstruccion_controlada_SBS_nueva.py']]:
                r=subprocess.run([sys.executable,*cmd],cwd=w,capture_output=True,text=True,encoding='utf-8',errors='replace',env={**__import__('os').environ,'PYTHONIOENCODING':'utf-8'}); log.write(r.stdout+r.stderr); print(r.stdout); r.check_returncode()
        actual=sha(w/PANEL)
        if actual!=EXPECTED or sha(ROOT/PANEL)!=EXPECTED: raise RuntimeError('Hash distinto: no validar ni sustituir datos')
        shutil.copytree(w/PANEL.parent,out/PANEL.parent.name); shutil.copy2(w/'datos_procesados/variables_bcrp_mensuales.csv',out/'variables_bcrp_mensuales.csv')
        (out/'resultado.json').write_text(json.dumps({'estado':'RECONSTRUCCION_ARCHIVADA_OK_NO_FINAL','sha256':actual,'pendientes':['cotejo oficial','vigencia ISIN','extraccion en vivo']},indent=2),encoding='utf-8')
    print('CONSOLIDACION LOCAL OK:',out)
