# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

"""Control documental BVL (NO FINAL) de 17 ISIN.

Ejecutar desde la raíz del proyecto:
    python codigo/auxiliares/08_cotejo_documental_BVL_NO_FINAL.py

Consulta cuatro páginas BVL; NO descarga SBS ni modifica los paneles o Excel.
El registro BVL de retiros NO acredita una fecha de vencimiento contractual.
"""
from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parents[2]
ORIGEN = RAIZ / "salidas" / "control_documental_17_isin_NO_FINAL" / "matriz_documental_17_isin_NO_FINAL.csv"
DESTINO = RAIZ / "salidas" / "control_documental_BVL_CORREGIDO_NO_FINAL"

URLS = {
    "ENEL_2020_RETIROS": "https://documents.bvl.com.pe/pubdif/infmen/202012d2.htm",
    "BVL_2021_06": "https://documents.bvl.com.pe/pubdif/infmen/202106c2.htm",
    "BVL_2021_04": "https://documents.bvl.com.pe/pubdif/infmen/202104c2.htm",
    "BVL_2021_08": "https://documents.bvl.com.pe/pubdif/infmen/202108c2.htm",
}

ISIN_RE = re.compile(r"\b[A-Z]{2}[A-Z0-9]{10}\b")
FECHA_RE = re.compile(r"\b(?:0?[1-9]|[12][0-9]|3[01])/(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}\b")


class TextoPagina(HTMLParser):
    """Conserva el texto en orden, incluso en tablas HTML anidadas."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fragmentos = []
        self.omitir = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.omitir += 1
        elif tag in {"tr", "td", "th", "p", "br", "li"}:
            self.fragmentos.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.omitir:
            self.omitir -= 1
        elif tag in {"tr", "td", "th", "p", "li"}:
            self.fragmentos.append(" ")

    def handle_data(self, data):
        if not self.omitir:
            self.fragmentos.append(data)

    def texto(self):
        return " ".join("".join(self.fragmentos).split())


def consultar(url):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; academic-documentary-verification/1.0)"})
    with urlopen(req, timeout=35) as respuesta:
        contenido = respuesta.read()
        codificacion = respuesta.headers.get_content_charset() or "latin-1"
    try:
        html = contenido.decode(codificacion)
    except (LookupError, UnicodeDecodeError):
        html = contenido.decode("latin-1", errors="replace")
    analizador = TextoPagina()
    analizador.feed(html)
    return analizador.texto()


def secciones_por_isin(texto):
    """Recorta desde cada ISIN hasta el siguiente: evita arrastrar fechas del siguiente bono."""
    hallazgos = list(ISIN_RE.finditer(texto.upper()))
    secciones = {}
    for i, match in enumerate(hallazgos):
        fin = hallazgos[i + 1].start() if i + 1 < len(hallazgos) else len(texto)
        # Longitudes grandes pueden indicar que la página no es una tabla válida.
        fragmento = texto[match.start():fin]
        secciones.setdefault(match.group(), []).append(fragmento[:1200])
    return secciones


def fecha_iso(fecha):
    try:
        dia, mes, anio = map(int, fecha.split("/"))
        return f"{anio:04d}-{mes:02d}-{dia:02d}" if __import__("datetime").date(anio, mes, dia) else ""
    except (ValueError, TypeError):
        return ""


def cotejar(isin, esperado, fuente, secciones, errores):
    if fuente in errores:
        return "FUENTE_NO_DISPONIBLE", "", "", 0
    fragmentos = secciones.get(fuente, {}).get(isin, [])
    if not fragmentos:
        return "ISIN_NO_LOCALIZADO", "", "", 0

    candidatos = []
    for frag in fragmentos:
        fechas = list(dict.fromkeys(
            fecha_iso(m.group()) for m in FECHA_RE.finditer(frag)
        ))
        fechas = [f for f in fechas if f]
        candidatos.append((frag, fechas))

    # El registro ENEL 2020 se refiere a RETIROS, no a vencimientos.
    if fuente == "ENEL_2020_RETIROS":
        frag, fechas = candidatos[0]
        estado = ("COINCIDE_FECHA_RETIRO_NO_ACREDITA_VENCIMIENTO"
                  if esperado in fechas else "RETIRO_SIN_FECHA_ESPERADA")
        return estado, ";".join(fechas), frag[:650], len(fragmentos)

    exactos = [(frag, fechas) for frag, fechas in candidatos if esperado in fechas]
    if len(exactos) == 1:
        frag, fechas = exactos[0]
        # Coincide con el campo VCTO en la tabla de características de renta fija.
        estado = ("COINCIDENCIA_BVL_ISIN_VENCIMIENTO" if len(fechas) == 1
                  else "FECHA_ESPERADA_PRESENTE_CON_OTRAS_FECHAS_REVISAR")
        return estado, ";".join(fechas), frag[:650], len(fragmentos)
    if len(exactos) > 1:
        frag, fechas = exactos[0]
        return "MULTIPLES_FILAS_CON_FECHA_REVISAR", ";".join(fechas), frag[:650], len(fragmentos)
    frag, fechas = candidatos[0]
    return "ISIN_LOCALIZADO_VENCIMIENTO_SIN_COINCIDENCIA", ";".join(fechas), frag[:650], len(fragmentos)


def main():
    if not ORIGEN.is_file():
        raise FileNotFoundError(f"No existe la matriz: {ORIGEN}")
    with ORIGEN.open("r", newline="", encoding="utf-8-sig") as f:
        matriz = list(csv.DictReader(f))
    if len(matriz) != 17 or len({r["ISIN"] for r in matriz}) != 17:
        raise ValueError("Se esperaban 17 ISIN únicos")

    secciones, errores = {}, {}
    for nombre, url in URLS.items():
        try:
            texto = consultar(url)
            secciones[nombre] = secciones_por_isin(texto)
            print(f"BVL CONSULTADA: {nombre}; ISIN reconocidos: {len(secciones[nombre])}")
        except Exception as exc:
            errores[nombre] = f"{type(exc).__name__}: {exc}"
            print(f"ERROR DE FUENTE: {nombre}: {errores[nombre]}")

    resultados = []
    for fila in matriz:
        isin = fila["ISIN"].strip().upper()
        esperado = fila["vencimiento_referencia_NO_VERIFICADO"].strip()
        fuente = ("ENEL_2020_RETIROS" if isin == "PEP70101M464" else
                  "BVL_2021_04" if isin == "PEP70252M275" else
                  "BVL_2021_08" if isin == "PEP23900M103" else "BVL_2021_06")
        estado, fechas, evidencia, cantidad = cotejar(isin, esperado, fuente, secciones, errores)
        resultados.append({
            "ISIN": isin,
            "emisor_panel": fila["emisor_panel"],
            "vencimiento_referencia_NO_VERIFICADO": esperado,
            "fuente_bvl": fuente,
            "url_bvl": URLS[fuente],
            "tipo_documento": "INSCRIPCIONES_Y_RETIROS" if fuente == "ENEL_2020_RETIROS" else "CARACTERISTICAS_RENTA_FIJA",
            "fecha_consulta_utc": datetime.now(timezone.utc).isoformat(),
            "estado_cotejo_bvl": estado,
            "fechas_localizadas_en_fragmento": fechas,
            "apariciones_isin_en_fuente": cantidad,
            "texto_evidencia_bvl": evidencia,
            "verificacion_pagina_o_ficha_individual": "PENDIENTE",
            "vigencia_historica_por_mes": "PENDIENTE",
            "cotejo_independiente_TIR_SBS": "PENDIENTE",
        })
        print(f"{isin}: {estado}")

    DESTINO.mkdir(parents=True, exist_ok=True)
    archivo = DESTINO / "cotejo_17_ISIN_BVL_CORREGIDO_NO_FINAL.csv"
    with archivo.open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=list(resultados[0]))
        escritor.writeheader()
        escritor.writerows(resultados)

    n = sum(r["estado_cotejo_bvl"] == "COINCIDENCIA_BVL_ISIN_VENCIMIENTO" for r in resultados)
    print(f"COINCIDENCIAS VENCIMIENTO BVL: {n}/17")
    print("RETIRO 2020: se contabiliza por separado; NO acredita vencimiento contractual")
    print(f"FUENTES CON ERROR: {len(errores)}")
    print(f"ARCHIVO: {archivo}")
    print("ESTADO: NO FINAL. No modificar panel ni Excel según este control.")


if __name__ == "__main__":
    main()
