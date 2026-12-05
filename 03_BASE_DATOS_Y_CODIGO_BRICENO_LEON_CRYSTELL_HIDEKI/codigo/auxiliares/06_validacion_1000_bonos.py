# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: consultar manifiestos originales y log_ejecucion.txt (UTC).

# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matrícula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extracción: consultar los registros originales; este script no extrae datos.

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

# Este archivo se guarda en codigo/auxiliares/.
RAIZ = Path(__file__).resolve().parents[2]
PROCESADOS = RAIZ / "datos_procesados"
SALIDAS = RAIZ / "salidas"

PANEL = (SALIDAS / "reconstruccion_nueva_SBS_NO_FINAL"
         / "panel_17_isin_SBS_NUEVA_NO_FINAL.csv")
MACRO = PROCESADOS / "variables_bcrp_mensuales.csv"

VARIABLES_BCRP = [
    "X1_tasa_corporativa_largo_plazo",
    "X3_bono_soberano",
    "X4_tasa_referencia",
]
VARIABLES_MODELO = ["Y_tir", "X2_plazo", *VARIABLES_BCRP]

# Fechas y enlaces heredados del script anterior. Son REFERENCIAS
# para contrastar, no certificados de verificación documental.
URL_PLUZ_2024 = "https://www.pluz.pe/content/dam/distribuidora-per%C3%BA-rebranding/documentos-pluz/inversionistas/entrega-de-bonos-y-otros-titulos/Bonos%20Corporativos%20Vigentes%20-%20Pluz%20Energia%20Per%C3%BA%20dic2024.pdf"
URL_PLUZ_2025 = "https://www.pluz.pe/content/dam/distribuidora-per%C3%BA-rebranding/documentos-pluz/inversionistas/entrega-de-bonos-y-otros-titulos/Bonos%20y%20Papeles%20-%20Pluz%20Energia%20Per%C3%BA%20diciembre%202025.pdf"
URL_UNACEM = "https://documents.bvl.com.pe/pubdif/infmen/202108c2.htm"
URL_ENGIE = "https://documents.bvl.com.pe/pubdif/infmen/202106c2.htm"
URL_LUZ = "https://documents.bvl.com.pe/pubdif/infmen/202104c2.htm"

# ISIN: (emisor de referencia, vencimiento por contrastar, enlace citado)
BONOS = {
    "PEP70101M464": ("ENEL / PLUZ", "2020-08-06", URL_PLUZ_2024),
    "PEP70101M506": ("ENEL / PLUZ", "2032-05-10", URL_PLUZ_2025),
    "PEP70101M522": ("ENEL / PLUZ", "2025-11-07", URL_PLUZ_2025),
    "PEP70101M530": ("ENEL / PLUZ", "2033-01-25", URL_PLUZ_2025),
    "PEP70101M555": ("ENEL / PLUZ", "2038-08-23", URL_PLUZ_2025),
    "PEP70101M571": ("ENEL / PLUZ", "2038-11-20", URL_PLUZ_2025),
    "PEP70101M613": ("ENEL / PLUZ", "2024-09-18", URL_PLUZ_2024),
    "PEP70101M654": ("ENEL / PLUZ", "2029-03-17", URL_PLUZ_2025),
    "PEP70101M670": ("ENEL / PLUZ", "2024-10-12", URL_PLUZ_2024),
    "PEP70101M688": ("ENEL / PLUZ", "2025-11-13", URL_PLUZ_2025),
    "PEP70101M696": ("ENEL / PLUZ", "2026-03-21", URL_PLUZ_2025),
    "PEP70101M704": ("ENEL / PLUZ", "2028-05-16", URL_PLUZ_2025),
    "PEP70101M712": ("ENEL / PLUZ", "2027-07-12", URL_PLUZ_2025),
    "PEP70101M720": ("ENEL / PLUZ", "2028-04-08", URL_PLUZ_2025),
    "PEP23900M103": ("UNACEM", "2023-03-08", URL_UNACEM),
    "PEP70210M083": ("ENGIE ENERGÍA PERÚ", "2026-06-23", URL_ENGIE),
    "PEP70252M275": ("LUZ DEL SUR", "2026-09-03", URL_LUZ),
}


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def main():
    for ruta in (PANEL, MACRO):
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró: {ruta}")

    panel = pd.read_csv(PANEL, encoding="utf-8-sig",
                        dtype={"mes": "string", "ISIN": "string"})
    macro = pd.read_csv(MACRO, encoding="utf-8-sig", dtype={"mes": "string"})

    obligatorias = {"mes", "ISIN", "emisor_documentado", *VARIABLES_MODELO}
    if faltan := obligatorias - set(panel.columns):
        raise ValueError(f"Faltan columnas en panel: {sorted(faltan)}")
    if faltan := {"mes", *VARIABLES_BCRP} - set(macro.columns):
        raise ValueError(f"Faltan columnas en BCRP: {sorted(faltan)}")
    if panel.duplicated(["mes", "ISIN"]).any() or macro.duplicated("mes").any():
        raise ValueError("Hay claves repetidas: revisar mes-ISIN o mes BCRP")
    if panel[["mes", "ISIN"]].isna().any().any():
        raise ValueError("Hay meses o ISIN vacíos")
    if len(panel) != 1081 or panel.ISIN.nunique() != 17 or panel.mes.nunique() != 72:
        raise ValueError("El panel cambió: no coincide con 1081 filas, 17 ISIN y 72 meses")
    if set(panel.ISIN.unique()) != set(BONOS):
        raise ValueError("Los 17 ISIN no coinciden con el catálogo de referencia")

    for col in VARIABLES_MODELO:
        panel[col] = pd.to_numeric(panel[col], errors="raise")
    for col in VARIABLES_BCRP:
        macro[col] = pd.to_numeric(macro[col], errors="raise")
    if not np.isfinite(panel[VARIABLES_MODELO].to_numpy(dtype=float)).all():
        raise ValueError("Hay tasas o plazos no finitos en el panel")
    if not np.isfinite(macro[VARIABLES_BCRP].to_numpy(dtype=float)).all():
        raise ValueError("Hay tasas no finitas en BCRP")
    if (panel.X2_plazo <= 0).any():
        raise ValueError("Hay plazos no positivos")

    # Comparar BCRP contra las tres columnas YA integradas en el panel.
    # La comparación no reemplaza ni corrige ninguno de sus valores.
    por_mes = panel.groupby("mes", as_index=False)[VARIABLES_BCRP].agg(
        lambda s: s.nunique(dropna=False))
    if (por_mes[VARIABLES_BCRP] != 1).any().any():
        raise ValueError("Una variable BCRP cambia dentro del mismo mes")

    comparacion = panel[["mes", "ISIN", *VARIABLES_BCRP]].merge(
        macro[["mes", *VARIABLES_BCRP]],
        on="mes", how="left", validate="many_to_one",
        indicator=True, suffixes=("_panel", "_bcrp")
    )
    diferencias = []
    for col in VARIABLES_BCRP:
        v_panel = comparacion[f"{col}_panel"]
        v_bcrp = comparacion[f"{col}_bcrp"]
        diferencias.append(pd.DataFrame({
            "mes": comparacion["mes"], "ISIN": comparacion["ISIN"],
            "variable": col, "valor_panel": v_panel, "valor_bcrp": v_bcrp,
            "diferencia_absoluta": (v_panel - v_bcrp).abs(),
            "mes_sin_BCRP": comparacion["_merge"] != "both",
        }))
    comparacion_larga = pd.concat(diferencias, ignore_index=True)
    comparacion_larga["coincide_tolerancia_1e-6"] = (
        comparacion_larga.diferencia_absoluta.le(1e-6)
        & ~comparacion_larga.mes_sin_BCRP)

    # Fechas de referencia: comparación de X2 contra el intervalo mensual.
    # No equivale a verificar la ficha oficial de cada emisión.
    detalle = panel[["mes", "ISIN", "emisor_documentado", "X2_plazo"]].copy()
    detalle["emisor_referencia"] = detalle.ISIN.map({k: v[0] for k, v in BONOS.items()})
    detalle["vencimiento_referencia"] = detalle.ISIN.map({k: v[1] for k, v in BONOS.items()})
    detalle["url_referencia"] = detalle.ISIN.map({k: v[2] for k, v in BONOS.items()})
    venc = pd.to_datetime(detalle.vencimiento_referencia, errors="raise")
    inicio = pd.to_datetime(detalle.mes + "-01", errors="raise")
    fin = inicio + pd.offsets.MonthEnd(1)
    detalle["plazo_min_esperado"] = (venc - fin).dt.days / 365.25
    detalle["plazo_max_esperado"] = (venc - inicio).dt.days / 365.25
    # Tolerancia de 0.01 años (~3.65 días) por bases de cómputo distintas.
    detalle["plazo_compatible"] = (
        detalle.X2_plazo.between(
            detalle.plazo_min_esperado - 0.01,
            detalle.plazo_max_esperado + 0.01))

    resumen = detalle.groupby("ISIN", as_index=False).agg(
        emisor_panel=("emisor_documentado", "first"),
        emisor_referencia=("emisor_referencia", "first"),
        vencimiento_referencia=("vencimiento_referencia", "first"),
        url_referencia=("url_referencia", "first"),
        registros=("mes", "size"),
        primer_mes=("mes", "min"),
        ultimo_mes=("mes", "max"),
        plazos_fuera_de_rango=("plazo_compatible", lambda s: int((~s).sum())),
    )
    resumen["revision_documental"] = "PENDIENTE_FICHA_OFICIAL_POR_ISIN"
    resumen["revision_tir_sbs"] = "PENDIENTE_COTEJO_ORIGINAL"

    concentracion = (detalle.groupby("emisor_referencia", as_index=False)
                     .agg(registros=("ISIN", "size"), bonos=("ISIN", "nunique")))
    concentracion["porcentaje_registros"] = (
        100 * concentracion.registros / len(panel))

    # Cada ejecución crea una carpeta única para NO sobrescribir controles.
    ahora = datetime.now(timezone.utc)
    carpeta = SALIDAS / ("validacion_17_isin_"
                         + ahora.strftime("%Y%m%d_%H%M%S_%f_UTC_NO_FINAL"))
    carpeta.mkdir(parents=True, exist_ok=False)

    resumen.to_csv(carpeta / "resumen_17_isin.csv", index=False, encoding="utf-8-sig")
    detalle.to_csv(carpeta / "control_plazos_1081_filas.csv", index=False,
                   encoding="utf-8-sig")
    comparacion_larga.to_csv(carpeta / "comparacion_bcrp.csv", index=False,
                             encoding="utf-8-sig")
    concentracion.to_csv(carpeta / "concentracion_emisores.csv", index=False,
                         encoding="utf-8-sig")

    n_plazos = int((~detalle.plazo_compatible).sum())
    n_bcrp = int((~comparacion_larga["coincide_tolerancia_1e-6"]).sum())
    lineas = [
        "CONTROL AUTOMATIZADO DE 17 ISIN — NO FINAL",
        "Ejecutado UTC: " + ahora.isoformat(),
        "Filas del panel: " + str(len(panel)),
        "ISIN: " + str(panel.ISIN.nunique()),
        "Meses: " + str(panel.mes.nunique()),
        "Filas X2 fuera del intervalo de referencia: " + str(n_plazos),
        "Comparaciones BCRP fuera de tolerancia o sin dato: " + str(n_bcrp),
        "NOTA: cada mes BCRP se repite en varios ISIN; no son observaciones macro independientes.",
        "NOTA: fechas, URL y clase de los bonos aún requieren comprobación documental individual.",
        "NOTA: el cotejo de las TIR con los originales SBS sigue pendiente.",
        "NOTA: el script no modifica el panel, Excel ni los cuatro scripts principales.",
        "SHA256 panel: " + sha256(PANEL),
        "SHA256 BCRP: " + sha256(MACRO),
    ]
    (carpeta / "informe_control_NO_FINAL.txt").write_text(
        "\n".join(lineas) + "\n", encoding="utf-8")

    print("CONTROL AUTOMATIZADO GENERADO - NO FINAL")
    print("Observaciones:", len(panel))
    print("ISIN:", panel.ISIN.nunique())
    print("Meses:", panel.mes.nunique())
    print("Plazos fuera de rango:", n_plazos)
    print("Comparaciones BCRP con discrepancia:", n_bcrp)
    print("Informes:", carpeta)
    print("SIN CAMBIOS EN LOS ARCHIVOS ORIGINALES")


if __name__ == "__main__":
    main()
