
from pathlib import Path
import pandas as pd

# Exportacion automatizada a Excel - Finanzas Unidad II
# Se conserva intacta la base original.
# La muestra sigue siendo PRELIMINAR.

RAIZ = Path(__file__).resolve().parent.parent

ORIGEN = (
    RAIZ / "salidas"
    / "reconstruccion_nueva_SBS_NO_FINAL"
    / "panel_17_isin_SBS_NUEVA_NO_FINAL.csv"
)

DESTINO = (
    RAIZ / "datos_procesados"
    / "base_datos_finanzas_ii_PRELIMINAR.xlsx"
)

# 1. Verificar el archivo de origen
if not ORIGEN.is_file():
    raise FileNotFoundError(f"No se encontro: {ORIGEN}")

# 2. Leer la base original sin modificarla
df = pd.read_csv(
    ORIGEN,
    encoding="utf-8-sig",
    dtype={"ISIN": "string", "mes": "string"}
)

# 3. Definir columnas necesarias
columnas_originales = [
    "mes",
    "emisor_documentado",
    "ISIN",
    "Y_tir",
    "X1_tasa_corporativa_largo_plazo",
    "X2_plazo",
    "X3_bono_soberano",
    "X4_tasa_referencia",
    "n_cotizaciones",
]

faltantes = set(columnas_originales) - set(df.columns)

if faltantes:
    raise ValueError(
        f"Faltan columnas en la base original: {sorted(faltantes)}"
    )

# 4. Verificar duplicados y valores faltantes
if df.duplicated(subset=["mes", "ISIN"]).any():
    raise ValueError("Existen registros duplicados por mes e ISIN")

if df[columnas_originales].isna().any().any():
    raise ValueError("Existen valores faltantes por revisar")

# 5. Validar variables numericas
columnas_numericas = [
    "Y_tir",
    "X1_tasa_corporativa_largo_plazo",
    "X2_plazo",
    "X3_bono_soberano",
    "X4_tasa_referencia",
    "n_cotizaciones",
]

for columna in columnas_numericas:
    df[columna] = pd.to_numeric(df[columna], errors="raise")

# 6. Ordenar por mes, empresa e ISIN
df = df.sort_values(
    ["mes", "emisor_documentado", "ISIN"]
).reset_index(drop=True)

# 7. Seleccionar columnas para la tabla
df = df[columnas_originales].copy()

df = df.rename(columns={
    "mes": "MES",
    "emisor_documentado": "EMPRESA",
    "Y_tir": "Y",
    "X1_tasa_corporativa_largo_plazo": "X1",
    "X2_plazo": "X2",
    "X3_bono_soberano": "X3",
    "X4_tasa_referencia": "X4",
    "n_cotizaciones": "N_COTIZACIONES",
})

# 8. Agregar identificador consecutivo
df.insert(0, "ID", range(1, len(df) + 1))

# 9. Verificar la estructura esperada
if len(df) != 1081:
    raise ValueError(
        f"Se esperaban 1081 observaciones y hay {len(df)}"
    )

if df["ISIN"].nunique() != 17:
    raise ValueError("La base no contiene los 17 ISIN esperados")

if df["MES"].nunique() != 72:
    raise ValueError("La base no contiene los 72 meses esperados")

if len(df.columns) != 10:
    raise ValueError("La tabla debe contener 10 columnas")

# 10. Crear Excel automaticamente
DESTINO.parent.mkdir(parents=True, exist_ok=True)

with pd.ExcelWriter(DESTINO, engine="xlsxwriter") as writer:

    libro = writer.book
    hoja = libro.add_worksheet("BASE DE DATOS")
    writer.sheets["BASE DE DATOS"] = hoja

    # Formato simple, sin colores decorativos
    encabezado = libro.add_format({
        "bold": True,
        "border": 1,
    })

    texto = libro.add_format({
        "border": 1,
    })

    decimal = libro.add_format({
        "border": 1,
        "num_format": "0.0000",
    })

    entero = libro.add_format({
        "border": 1,
        "num_format": "0",
    })

    columnas_decimales = {"Y", "X1", "X2", "X3", "X4"}
    columnas_enteras = {"ID", "N_COTIZACIONES"}

    # 11. Escribir los datos con sus formatos
    for i, fila in enumerate(
        df.itertuples(index=False, name=None),
        start=1
    ):
        for j, valor in enumerate(fila):

            nombre = df.columns[j]

            if nombre in columnas_decimales:
                hoja.write_number(
                    i, j, float(valor), decimal
                )

            elif nombre in columnas_enteras:
                hoja.write_number(
                    i, j, int(valor), entero
                )

            else:
                hoja.write_string(
                    i, j, str(valor), texto
                )

    # 12. Crear una tabla real de Excel
    # Los nombres se escriben desde add_table.
    # Asi evitamos que aparezca "Columna1".
    hoja.add_table(
        0,
        0,
        len(df),
        len(df.columns) - 1,
        {
            "style": None,
            "autofilter": True,
            "columns": [
                {
                    "header": str(nombre),
                    "header_format": encabezado,
                }
                for nombre in df.columns
            ],
        }
    )

    # 13. Ajustar ancho de las columnas
    hoja.set_column("A:A", 8)
    hoja.set_column("B:B", 13)
    hoja.set_column("C:C", 38)
    hoja.set_column("D:D", 19)
    hoja.set_column("E:I", 17)
    hoja.set_column("J:J", 20)

    # 14. Mantener el encabezado visible
    hoja.freeze_panes(1, 0)

# 15. Mostrar resultado en la terminal
print("EXCEL GENERADO CORRECTAMENTE")
print("Observaciones:", len(df))
print("Columnas:", len(df.columns))
print("ISIN:", df["ISIN"].nunique())
print("Meses:", df["MES"].nunique())
print("Encabezado inicial:", df.columns[0])
print("Archivo:", DESTINO)
print("ESTADO: BASE PRELIMINAR")
