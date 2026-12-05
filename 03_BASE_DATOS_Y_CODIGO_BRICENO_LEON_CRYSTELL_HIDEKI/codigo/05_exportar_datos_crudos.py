# BRICEÑO LEÓN CRYSTELL HIDEKI
# Matricula: 2024200485D
# Tema 93: Financiamiento bancario frente al mercado de capitales
# Fecha de extraccion: ver evidencias originales SBS y BCRP (UTC).

"""Exportacion complementaria de fuentes archivadas.
No realiza descargas, filtros economicos ni imputaciones.
Conserva los archivos originales XLSX, XLS y JSON.
"""

from pathlib import Path
from openpyxl import load_workbook
import csv
import json
import hashlib
import os

FECHA_INICIO = "2020-01-01"
FECHA_CORTE = "2025-12-31"

RAIZ = Path(__file__).resolve().parents[1]
CRUDOS = RAIZ / "datos_crudos"
SBS = RAIZ / "salidas/descargas_nuevas_bonos_sbs"

BASE = RAIZ / "datos_procesados/datos_procesados_2024200485D.csv"

HASH_ESPERADO = (
    "046f1afbcb5ec4323c2ab81b0d1bfeee256b22821f285a4c4fdcb8bbd1d3f19f"
)

DESTINO = CRUDOS / "datos_crudos_2024200485D.csv"
TEMPORAL = DESTINO.with_suffix(".csv.tmp")


def sha256(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def exportar():
    assert sha256(BASE) == HASH_ESPERADO, "Base modificada"

    libros = sorted(SBS.glob("SBS_NUEVA_*_Soles.xlsx"))
    archivos_json = sorted(CRUDOS.glob("*.json"))

    meses_esperados = {
        f"SBS_NUEVA_{anio}{mes:02d}_Soles.xlsx"
        for anio in range(2020, 2026)
        for mes in range(1, 13)
    }

    assert {p.name for p in libros} == meses_esperados
    assert len(archivos_json) == 14

    if DESTINO.exists():
        raise FileExistsError("El CSV ya existe. No se sobrescribe.")

    filas_sbs = 0
    periodos_bcrp = 0
    metadatos_bcrp = 0

    with TEMPORAL.open(
        "x", encoding="utf-8-sig", newline=""
    ) as f:

        writer = csv.writer(f)

        writer.writerow([
            "fuente",
            "archivo_original",
            "hoja",
            "numero_registro",
            "tipo_registro",
            "contenido_original_json"
        ])

        for ruta in libros:
            wb = load_workbook(
                ruta,
                read_only=True,
                data_only=False
            )

            try:
                for hoja in wb.worksheets:
                    for numero, fila in enumerate(
                        hoja.iter_rows(values_only=True), 1
                    ):
                        writer.writerow([
                            "SBS",
                            ruta.relative_to(RAIZ).as_posix(),
                            hoja.title,
                            numero,
                            "fila_xlsx",
                            json.dumps(
                                list(fila),
                                ensure_ascii=False,
                                default=str,
                                separators=(",", ":")
                            )
                        ])

                        filas_sbs += 1
            finally:
                wb.close()

            print("SBS OK:", ruta.name)

        for ruta in archivos_json:
            datos = json.loads(
                ruta.read_text(encoding="utf-8-sig")
            )

            assert isinstance(datos.get("periods"), list)

            metadata = {
                k: v for k, v in datos.items()
                if k != "periods"
            }

            writer.writerow([
                "BCRP",
                ruta.relative_to(RAIZ).as_posix(),
                "",
                0,
                "metadatos_json",
                json.dumps(metadata, ensure_ascii=False)
            ])

            metadatos_bcrp += 1

            for numero, registro in enumerate(
                datos["periods"], 1
            ):
                writer.writerow([
                    "BCRP",
                    ruta.relative_to(RAIZ).as_posix(),
                    "",
                    numero,
                    "periodo_json",
                    json.dumps(
                        registro,
                        ensure_ascii=False,
                        separators=(",", ":")
                    )
                ])

                periodos_bcrp += 1

            print("BCRP OK:", ruta.name)

    assert sha256(BASE) == HASH_ESPERADO

    with TEMPORAL.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        lector = csv.reader(f)
        next(lector)
        total_verificado = sum(1 for _ in lector)

    assert total_verificado == (
        filas_sbs + periodos_bcrp + metadatos_bcrp
    )

    os.rename(TEMPORAL, DESTINO)

    print("\n=== EXPORTACION COMPLETADA ===")
    print("ARCHIVOS SBS:", len(libros))
    print("ARCHIVOS BCRP:", len(archivos_json))
    print("FILAS SBS:", filas_sbs)
    print("PERIODOS BCRP:", periodos_bcrp)
    print("METADATOS BCRP:", metadatos_bcrp)
    print("TOTAL REGISTROS:", total_verificado)
    print("CSV:", DESTINO.name)
    print("TAMANO MB:", round(DESTINO.stat().st_size / 1000000, 2))
    print("SHA256 CSV CRUDOS:", sha256(DESTINO))
    print("BASE PROCESADA INTACTA")
    print("NO SE REALIZARON DESCARGAS")


if __name__ == "__main__":
    exportar()
