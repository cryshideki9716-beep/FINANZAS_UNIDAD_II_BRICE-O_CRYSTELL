# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# Briceño León Crystell Hideki
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: automática en log_ejecucion.txt (UTC)

"""
Extracción automática de tres series oficiales del BCRP.

Periodo: enero de 2020 a diciembre de 2025.

X1: Tasa corporativa de préstamos a más de 360 días.
X3: Serie de rendimiento de bonos soberanos.
X4: Tasa de referencia del BCRP.

Los archivos originales se conservan en datos_crudos.
No se utilizan archivos Excel descargados manualmente.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime

import requests

from comun import (
    CRUDOS,
    AGENTE,
    FECHA_INICIO,
    FECHA_CORTE,
    iniciar_carpetas,
    guardar_crudo_sin_sobrescribir,
    registrar
)

# --------------------------------------------------
# 1. CONFIGURACIÓN DE LA API
# --------------------------------------------------

BASE = "https://estadisticas.bcrp.gob.pe/estadisticas/series/api/"

SERIES = {
    "PN07804NM": "X1_tasa_corporativa_largo_plazo",
    "PD31893DD": "X3_bono_soberano",
    "PD12301MD": "X4_tasa_referencia"
}

MESES = {
    "Ene": 1,
    "Feb": 2,
    "Mar": 3,
    "Abr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Ago": 8,
    "Set": 9,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dic": 12
}

# --------------------------------------------------
# 2. VALIDACIÓN DE RESPUESTAS
# --------------------------------------------------

def obtener_json(sesion, url, serie):

    time.sleep(1.2)

    respuesta = sesion.get(url, timeout=45)

    registrar(
        f"API BCRP serie={serie} "
        f"HTTP={respuesta.status_code} "
        f"bytes={len(respuesta.content)} "
        f"url={url}"
    )

    respuesta.raise_for_status()

    datos = respuesta.json()

    if not isinstance(datos, dict):
        raise ValueError("La respuesta no es un objeto JSON.")

    periodos = datos.get("periods")

    if not isinstance(periodos, list) or not periodos:
        raise ValueError(
            "La API no devolvió una lista válida de periodos."
        )

    return respuesta.content, periodos


# --------------------------------------------------
# 3. VALIDAR X1 MENSUAL
# --------------------------------------------------

def validar_x1(periodos, inicio, fin):

    fechas = set()

    for periodo in periodos:

        nombre = periodo.get("name", "")
        partes = nombre.split(".")

        if len(partes) != 2:
            raise ValueError(
                f"Periodo mensual desconocido: {nombre}"
            )

        mes_texto, anio_texto = partes

        if mes_texto not in MESES:
            raise ValueError(
                f"Mes no reconocido: {mes_texto}"
            )

        anio = int(anio_texto)
        mes = MESES[mes_texto]

        fecha = f"{anio:04d}-{mes:02d}"

        if fecha in fechas:
            raise ValueError(
                f"Periodo duplicado: {fecha}"
            )

        fechas.add(fecha)

        valores = periodo.get("values", [])

        if not valores:
            raise ValueError(
                f"Falta el valor de X1 en {fecha}"
            )

        valor = float(
            str(valores[0]).replace(",", ".")
        )

        if not (-float("inf") < valor < float("inf")):
            raise ValueError(
                f"Valor no válido en {fecha}"
            )

    esperados = set()

    for anio in range(inicio.year, fin.year + 1):
        for mes in range(1, 13):

            fecha = datetime(anio, mes, 1)

            if (
                (fecha.year, fecha.month)
                >= (inicio.year, inicio.month)
                and
                (fecha.year, fecha.month)
                <= (fin.year, fin.month)
            ):
                esperados.add(
                    fecha.strftime("%Y-%m")
                )

    if fechas != esperados:
        faltantes = sorted(esperados - fechas)
        adicionales = sorted(fechas - esperados)

        raise ValueError(
            f"X1 incompleta. "
            f"Faltantes: {faltantes}. "
            f"Adicionales: {adicionales}"
        )

    return len(fechas)


# --------------------------------------------------
# 4. DESCARGAR X1 MENSUAL
# --------------------------------------------------

def descargar_x1(sesion, anio=None):

    inicio = datetime.fromisoformat(
        str(FECHA_INICIO)
    )

    fin = datetime.fromisoformat(
        str(FECHA_CORTE)
    )

    if anio is not None:

        inicio = max(
            inicio,
            datetime(anio, 1, 1)
        )

        fin = min(
            fin,
            datetime(anio, 12, 31)
        )

    if inicio > fin:
        raise ValueError("Intervalo de fechas vacío.")

    inicio_api = f"{inicio.year}-{inicio.month}"
    fin_api = f"{fin.year}-{fin.month}"

    url = (
        f"{BASE}PN07804NM/json/"
        f"{inicio_api}/{fin_api}"
    )

    contenido, periodos = obtener_json(
        sesion, url, "PN07804NM"
    )

    cantidad = validar_x1(
        periodos, inicio, fin
    )

    if anio is None:
        nombre = (
            f"BCRP_PN07804NM_"
            f"{inicio.year}_{fin.year}.json"
        )
    else:
        nombre = f"BCRP_PN07804NM_{anio}.json"

    ruta = CRUDOS / nombre

    guardar_crudo_sin_sobrescribir(
        ruta, contenido
    )

    registrar(
        f"API BCRP X1 OK: "
        f"{cantidad} meses. Archivo={ruta}"
    )

    print("X1 DESCARGADA CORRECTAMENTE")
    print("Meses válidos:", cantidad)
    print("Archivo:", ruta)


# --------------------------------------------------
# 5. DESCARGAR OTRAS SERIES DEL BCRP
# --------------------------------------------------

def descargar_serie_original(sesion, serie, anio):

    inicio = max(
        str(FECHA_INICIO),
        f"{anio}-01-01"
    )

    fin = min(
        str(FECHA_CORTE),
        f"{anio}-12-31"
    )

    if inicio > fin:
        return

    url = (
        f"{BASE}{serie}/json/"
        f"{inicio}/{fin}/esp"
    )

    contenido, periodos = obtener_json(
        sesion, url, serie
    )

    ruta = CRUDOS / f"BCRP_{serie}_{anio}.json"

    guardar_crudo_sin_sobrescribir(
        ruta, contenido
    )

    registrar(
        f"API BCRP OK: serie={serie} "
        f"anio={anio} periodos={len(periodos)}"
    )

    print(
        f"Serie {serie}, año {anio}: "
        f"{len(periodos)} periodos"
    )


# --------------------------------------------------
# 6. PROGRAMA PRINCIPAL
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--solo",
        choices=list(SERIES),
        help="Descargar únicamente una serie."
    )

    parser.add_argument(
        "--anio",
        type=int,
        choices=list(range(2020, 2026)),
        help="Año individual. Por defecto, todo el periodo."
    )

    args = parser.parse_args()

    iniciar_carpetas()

    sesion = requests.Session()

    sesion.headers.update({
        "User-Agent": AGENTE,
        "Accept": "application/json"
    })

    seleccionadas = (
        [args.solo]
        if args.solo
        else list(SERIES)
    )

    try:

        for serie in seleccionadas:

            if serie == "PN07804NM":

                descargar_x1(
                    sesion, args.anio
                )

            else:

                anios = (
                    [args.anio]
                    if args.anio
                    else range(2020, 2026)
                )

                for anio in anios:

                    descargar_serie_original(
                        sesion, serie, anio
                    )

        registrar(
            "Extracción API finalizada correctamente."
        )

        print("\nEXTRACCIÓN API COMPLETADA")

    except (
        requests.RequestException,
        ValueError,
        OSError
    ) as error:

        registrar(
            f"INCIDENCIA API BCRP: {error}"
        )

        raise SystemExit(
            "Extracción detenida. Revisar log_ejecucion.txt"
        ) from error

    finally:
        sesion.close()


if __name__ == "__main__":
    main()
