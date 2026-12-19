"""Extracto de datos para los métodos numéricos.

Autor: Jorge Álvarez Ossandón

Lee la base Titulados en Educación Superior 2025 (Mineduc), reproduce la
preparación del proyecto atraso-titulacion-universitaria-chile y guarda un
extracto totalmente numérico, fácil de leer desde C++, MATLAB/Octave, R y
Python:

    datos/atraso_titulacion.csv   un registro por titulado con atraso calculable
    datos/diccionario.csv         etiquetas de los códigos de área y jornada

Uso, desde la carpeta del proyecto:

    python python/extraer_datos.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "datos" / "raw" / "20260817_Titulados_Ed_Superior_2025_WEB.csv"
SALIDA = RAIZ / "datos" / "atraso_titulacion.csv"
DICCIONARIO = RAIZ / "datos" / "diccionario.csv"

UMBRAL_ALTO = 4          # atraso alto: más de 4 semestres sobre la duración formal
CODIGO_SIN_ANIO = 1900   # centinela de anio_ing_carr_ori
CODIGO_SIN_SEM = 0       # centinela de sem_ing_carr_ori


def cargar() -> pd.DataFrame:
    """Filtra a pregrado universitario y deriva el atraso en semestres."""
    crudo = pd.read_csv(CRUDO, sep=";", encoding="utf-8", low_memory=False)
    df = crudo[(crudo["nivel_global"] == "Pregrado") &
               (crudo["tipo_inst_1"] == "Universidades")].copy()
    print(f"Pregrado universitario: {len(df):,} registros".replace(",", "."))

    df["anio_ing_carr_ori"] = df["anio_ing_carr_ori"].replace(CODIGO_SIN_ANIO, np.nan)
    df["sem_ing_carr_ori"] = df["sem_ing_carr_ori"].replace(CODIGO_SIN_SEM, np.nan)

    # Índice de semestre: dos por año, para poder restar fechas
    anio_tit = df["fecha_obtencion_titulo"] // 10000
    mes_tit = (df["fecha_obtencion_titulo"] // 100) % 100
    idx_titulo = anio_tit * 2 + (np.where(mes_tit <= 6, 1, 2) - 1)
    idx_ingreso = df["anio_ing_carr_ori"] * 2 + (df["sem_ing_carr_ori"] - 1)

    df["atraso"] = idx_titulo - idx_ingreso + 1 - df["dur_total_carr"]
    df["edad_ingreso"] = df["anio_ing_carr_act"] - df["fec_nac_alu"] // 100
    return df[df["atraso"].notna()].copy()


def codificar(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pasa todo a enteros. Código 0 = categoría de referencia (orden alfabético)."""
    areas = sorted(df["area_conocimiento"].unique())
    jornadas = sorted(df["jornada"].unique())

    extracto = pd.DataFrame({
        "atraso": df["atraso"].astype(int),
        "atraso_alto": (df["atraso"] > UMBRAL_ALTO).astype(int),
        "mujer": (df["gen_alu"] == 2).astype(int),
        "area": df["area_conocimiento"].map({a: i for i, a in enumerate(areas)}),
        "jornada": df["jornada"].map({j: i for i, j in enumerate(jornadas)}),
        "edad_ingreso": df["edad_ingreso"].astype(int),
        "institucion": df["cod_inst"].astype(int),
    })

    diccionario = pd.DataFrame(
        [("area", i, a) for i, a in enumerate(areas)] +
        [("jornada", i, j) for i, j in enumerate(jornadas)],
        columns=["variable", "codigo", "etiqueta"])
    return extracto, diccionario


def verificar(e: pd.DataFrame) -> None:
    """Compara con los valores del proyecto original."""
    brecha = e.loc[e.mujer == 0, "atraso"].mean() - e.loc[e.mujer == 1, "atraso"].mean()
    print(f"Con atraso calculable: {len(e):,}   (esperado 91.667)".replace(",", "."))
    print(f"Media del atraso:      {e.atraso.mean():.3f}    (esperado 3,398)")
    print(f"Brecha hombre-mujer:   {brecha:.3f}    (esperado 1,068)")
    print(f"Universidades:         {e.institucion.nunique()}       (esperado 55)")


if __name__ == "__main__":
    extracto, diccionario = codificar(cargar())
    verificar(extracto)
    extracto.to_csv(SALIDA, index=False)
    diccionario.to_csv(DICCIONARIO, index=False, encoding="utf-8")
    print(f"Guardado: {SALIDA.relative_to(RAIZ)} y {DICCIONARIO.relative_to(RAIZ)}")