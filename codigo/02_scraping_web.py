# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)
"""Diagnóstico y prueba de UNA fecha SBS: jamás sortea bloqueos ni CAPTCHA.

Por defecto solo revisa los respaldos existentes (sin solicitudes).
--probar-una-fecha exige aprobación de condiciones y robots legible.
NO ES un método acreditado para los 39 meses faltantes hasta que funcione.
"""
from __future__ import annotations
import argparse
import asyncio
import re
import time
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from comun import (CRUDOS, AGENTE, iniciar_carpetas,
                   registrar, guardar_crudo_sin_sobrescribir)

URL_TASAS='https://www.sbs.gob.pe/app/pp/EstadisticasSAEEPortal/Paginas/TIActivaTipoCreditoEmpresa.aspx?tip=B'
URL_ROBOTS='https://www.sbs.gob.pe/robots.txt'


def permiso_robots():
    time.sleep(1.2)
    try:
        resp=requests.get(URL_ROBOTS,headers={'User-Agent':AGENTE},timeout=30)
        registrar(f'SBS robots.txt HTTP={resp.status_code} bytes={len(resp.content)}')
        if resp.status_code!=200 or '<html' in resp.text.lower():
            raise ValueError('robots.txt no verificable; detener cualquier automatización')
        rp=RobotFileParser()
        rp.parse(resp.text.splitlines())
        if not rp.can_fetch(AGENTE, URL_TASAS):
            raise ValueError('La ruta SBS no está permitida para el agente; detener')
        return True
    except (requests.RequestException,ValueError) as e:
        registrar(f'SBS BLOQUEO/RESTRICCIÓN {e}')
        return False


def validar_html_una_fecha(html, fecha):
    soup=BeautifulSoup(html,'html.parser')
    titulo=soup.select_one('#ctl00_cphContent_lblMensajeFecha')
    if not titulo:
        raise ValueError('No hay fecha oficial SBS: posible página de protección')
    texto=titulo.get_text(' ',strip=True)
    m=re.search(r'\bal\s+(\d{1,2}/\d{1,2}/\d{4})',texto,re.I)
    if not m or m.group(1)!=fecha or 'Moneda Nacional' not in texto:
        raise ValueError(f'Fecha/moneda incorrecta: {texto[:120]}')
    if 'Promedio' not in soup.get_text(' ',strip=True):
        raise ValueError('No hay columna Promedio en página SBS')
    etiquetas=soup.select('#ctl00_cphContent_rpgActualMn_OT > tbody > tr > td.rpgRowHeaderField')
    filas=soup.select('#ctl00_cphContent_rpgActualMn_ctl00_DataZone_DT > tbody > tr')
    if not etiquetas or len(etiquetas)!=len(filas):
        raise ValueError('Tabla SBS incompleta')
    return True

async def prueba_unica(fecha):
    from playwright.async_api import async_playwright
    if not permiso_robots():
        raise SystemExit('Prueba detenida por reglas no verificables o restricción. Sin evasión de bloqueo.')
    async with async_playwright() as p:
        navegador=await p.chromium.launch(headless=True)
        try:
            contexto=await navegador.new_context(user_agent=AGENTE)
            pagina=await contexto.new_page()
            bloqueos=[]
            pagina.on('response',lambda r: bloqueos.append((r.status,r.url)) if r.status in (401,403,429,503) and 'sbs.gob.pe' in r.url else None)
            respuesta=await pagina.goto(URL_TASAS,wait_until='load',timeout=60000)
            registrar(f'SBS prueba HTML fecha={fecha} HTTP={respuesta.status if respuesta else "sin respuesta"}')
            if not respuesta or respuesta.status>=400 or bloqueos:
                raise ValueError('Acceso restringido o bloqueado; detener, no reintentar')
            campo=pagina.locator('#ctl00_cphContent_rdpDate_dateInput')
            boton=pagina.locator('#ctl00_cphContent_btnConsultar')
            if await campo.count()!=1 or await boton.count()!=1:
                raise ValueError('Selectores SBS distintos de los documentados; detener')
            await campo.fill(fecha)
            await campo.press('Tab')
            await asyncio.sleep(2)
            await boton.click()
            await pagina.wait_for_timeout(2000)
            if bloqueos:
                raise ValueError(f'SBS protección/bloqueo: {bloqueos[0][0]}; detener')
            html=await pagina.content()
            validar_html_una_fecha(html,fecha)
            y,m,d=fecha[6:],fecha[3:5],fecha[:2]
            guardar_crudo_sin_sobrescribir(CRUDOS/f'SBS_tasas_{y}{m}{d}_automatizado.html',html.encode('utf-8'))
            registrar(f'HTML SBS guardado, categoría y fecha verificadas: {fecha}')
        finally:
            await navegador.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probar-una-fecha',help='DD/MM/AAAA; máximo una fecha por ejecución')
    parser.add_argument('--condiciones-revisadas',action='store_true',help='Confirmación expresa: condiciones de uso revisadas')
    args=parser.parse_args()
    iniciar_carpetas()
    if args.probar_una_fecha:
        if not args.condiciones_revisadas:
            raise SystemExit('Antes de probar, revisar condiciones del portal. No se realizó solicitud.')
        if not re.fullmatch(r'\d{2}/\d{2}/\d{4}',args.probar_una_fecha):
            raise SystemExit('Fecha incorrecta. Formato DD/MM/AAAA')
        try:
            asyncio.run(prueba_unica(args.probar_una_fecha))
        except Exception as e:
            registrar(f'INCIDENCIA SBS {args.probar_una_fecha}: {type(e).__name__}: {e}')
            raise SystemExit('Se detuvo. Guardar la incidencia y pedir autorización si corresponde.') from e
    else:
        n=len(list(CRUDOS.glob('SBS_tasas*.html')))
        b=sum(1 for x in CRUDOS.glob('*.xls') if re.fullmatch(r'SBS_bonos_.*\.xls|SBS_\d{8}_\d{8}\.xls',x.name))
        print(f'Sin peticiones. HTML existentes: {n}; XLS bonos existentes: {b}')
        print('La validación y filtrado de estos originales se hace con 03_limpieza_datos.py')

if __name__=='__main__':main()
