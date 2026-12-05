# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

"""Reproducción local de los datos archivados, sin red ni cambios a los originales."""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXPECTED = '046f1afbcb5ec4323c2ab81b0d1bfeee256b22821f285a4c4fdcb8bbd1d3f19f'
PANEL = Path('salidas/reconstruccion_nueva_SBS_NO_FINAL/panel_17_isin_SBS_NUEVA_NO_FINAL.csv')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT
    out = root/'salidas'/('auditoria_cierre_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir(parents=True,exist_ok=False)
    with (out/'ejecucion.txt').open('w',encoding='utf-8') as log:
        def run(args, cwd):
            p=subprocess.run([sys.executable,*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env={**__import__('os').environ,'PYTHONIOENCODING':'utf-8'})
            log.write(p.stdout+'\n'); log.flush(); print(p.stdout)
            p.check_returncode()
        with tempfile.TemporaryDirectory(prefix='finanzas_auditoria_') as tmp:
            w=Path(tmp)
            shutil.copytree(HERE/'motores',w/'codigo')
            (w/'datos_crudos').mkdir(); (w/'datos_procesados').mkdir(); (w/'salidas').mkdir()
            for p in (root/'datos_crudos').glob('*.json'):
                if p.name.startswith(('BCRP_','PN07804NM_')): shutil.copy2(p,w/'datos_crudos'/p.name)
            for p in (root/'salidas').iterdir():
                if p.is_dir() and (p.name=='descargas_nuevas_bonos_sbs' or p.name.startswith('prueba_mes_sbs_202001_')):
                    shutil.copytree(p,w/'salidas'/p.name)
            historical=root/'datos_procesados'/'panel_17_ISIN_1000plus_PENDIENTE_ORIGEN_SBS.csv'
            if historical.is_file(): shutil.copy2(historical,w/'datos_procesados'/historical.name)
            run(['-c',"import sys,importlib; sys.path.insert(0,'codigo'); m=importlib.import_module('03_limpieza_datos'); x=m.leer_x1_mensual().merge(m.leer_diaria_bcrp('PD31893DD','X3_bono_soberano','media'),on='mes',validate='one_to_one').merge(m.leer_diaria_bcrp('PD12301MD','X4_tasa_referencia','ultimo'),on='mes',validate='one_to_one'); assert len(x)==72; x.to_csv('datos_procesados/variables_bcrp_mensuales.csv',index=False,encoding='utf-8-sig')"],w)
            run(['codigo/03b_reconstruccion_controlada_SBS_nueva.py'],w)
            actual=sha(w/PANEL)
            if actual!=EXPECTED: raise RuntimeError('SHA-256 reconstruido diferente de la referencia; no certificar. '+actual)
            if not (root/PANEL).is_file() or sha(root/PANEL)!=EXPECTED: raise RuntimeError('El panel de la entrega no existe o su SHA-256 no coincide.')
            run(['codigo/04_analisis.py'],w)
            manifest=json.loads((w/'salidas/analisis_integrado_VERIFICACION/MANIFIESTO.json').read_text(encoding='utf-8'))
            if abs(manifest['R2_ajustado_B']-0.629217472767837)>1e-8: raise RuntimeError('R2 ajustado no coincide')
            for name in ['reconstruccion_nueva_SBS_NO_FINAL','analisis_integrado_VERIFICACION']:
                shutil.copytree(w/'salidas'/name,out/name)
            shutil.copy2(w/'datos_procesados/variables_bcrp_mensuales.csv',out/'variables_bcrp_mensuales.csv')
            report={'estado':'REPRODUCCION_LOCAL_OK_NO_CERTIFICACION_FINAL','sha256':actual,'manifest_modelo':manifest,'pendientes':['extraccion en vivo','cotejo oficial de 10 observaciones','vigencia historica ISIN','auditoria documental de rubrica']}
            (out/'resultado.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            print('REPRODUCCION LOCAL OK:',out)
if __name__=='__main__': main()
