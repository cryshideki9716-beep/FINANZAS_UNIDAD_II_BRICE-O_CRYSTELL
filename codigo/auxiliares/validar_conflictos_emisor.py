
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
SALIDAS = RAIZ / "salidas"

CONFLICTOS = SALIDAS / "conflictos_emisor_por_isin.csv"
PANEL = (
    SALIDAS / "reconstruccion_nueva_SBS_NO_FINAL"
    / "panel_17_isin_SBS_NUEVA_NO_FINAL.csv"
)
DESTINO = SALIDAS / "control_conflictos_17_isin_NO_FINAL.csv"

# Fuentes oficiales de los cambios de denominacion
EVIDENCIA = {
    "ENEL_PLUZ": "https://pluz.pe/es/conoce-pluz/web-de-proveedores-.html",
    "UNACEM": "https://unacem.pe/compromiso/importantes-indices-del-mercado-nos-reconocen-como-referentes-en-desarrollo-sostenible/",
}

conf = pd.read_csv(CONFLICTOS, dtype={"ISIN": str})
panel = pd.read_csv(PANEL, dtype={"ISIN": str})

necesarias = {
    "ISIN", "Emisor", "primera_fecha", "ultima_fecha"
}
if not necesarias.issubset(conf.columns):
    raise ValueError("Faltan columnas en el informe de conflictos")

if panel.duplicated(["mes", "ISIN"]).any():
    raise ValueError("Hay duplicados por mes e ISIN")

registros = []

for isin in sorted(panel["ISIN"].dropna().unique()):
    filas = conf.loc[conf["ISIN"] == isin].copy()
    filas = filas.sort_values("primera_fecha")

    estado = "SIN_CONFLICTO_EN_INFORME"
    fuente = ""
    detalle = ""

    if len(filas) == 2:
        a, b = filas.iloc[0], filas.iloc[1]

        if isin.startswith("PEP70101"):
            esperado = (
                a["ultima_fecha"] == "2024-08-08"
                and b["primera_fecha"] == "2024-08-09"
            )
            fuente = EVIDENCIA["ENEL_PLUZ"]

        elif isin == "PEP23900M103":
            esperado = (
                a["ultima_fecha"] == "2022-06-07"
                and b["primera_fecha"] == "2022-06-08"
            )
            fuente = EVIDENCIA["UNACEM"]

        else:
            esperado = False

        estado = (
            "CAMBIO_NOMBRE_COHERENTE"
            if esperado else "REQUIERE_REVISION"
        )
        detalle = f"{a['Emisor']} / {b['Emisor']}"

    elif len(filas) > 0:
        estado = "REQUIERE_REVISION"

    registros.append({
        "ISIN": isin,
        "emisor_panel": panel.loc[
            panel["ISIN"] == isin, "emisor_documentado"
        ].iloc[0],
        "n_meses": panel.loc[
            panel["ISIN"] == isin, "mes"
        ].nunique(),
        "n_denominaciones_conflicto": len(filas),
        "estado_control_nombre": estado,
        "denominaciones_sbs": detalle,
        "fuente_cambio_nombre": fuente,
        "clasificacion_bono_verificada": "PENDIENTE",
        "vencimiento_verificado": "PENDIENTE",
    })

resultado = pd.DataFrame(registros)
resultado.to_csv(
    DESTINO, index=False, encoding="utf-8-sig"
)

print("CONTROL DE CONFLICTOS GENERADO")
print("ISIN revisados:", len(resultado))
print(resultado["estado_control_nombre"].value_counts())
print("Archivo:", DESTINO)
print("ESTADO: NO FINAL")
