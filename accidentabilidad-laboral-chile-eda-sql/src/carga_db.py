"""
Creación y carga de la base de datos SQLite de accidentabilidad laboral.

Toma la tabla larga armonizada del notebook 01 (registros_armonizados.csv) y la
reorganiza en tablas de dimensiones y de hechos, según el esquema de
sql/schema.sql. Luego crea las vistas de indicadores de sql/vistas.sql.

Flujo principal:
    preparar_tablas() -> diccionario {nombre de tabla: DataFrame}
    crear_base()      -> crea el archivo .sqlite, carga las tablas y las vistas
    consultar()       -> ejecuta una consulta SQL y devuelve un DataFrame
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

from extraccion import ACTIVIDADES, normalizar_texto

TIPOS_EVENTO = ["trabajo", "trayecto", "enfermedad_profesional"]

# ---------------------------------------------------------------------------
# Dimensiones
# ---------------------------------------------------------------------------

DIM_ORGANISMO = pd.DataFrame(
    [
        ("ACHS", "Asociación Chilena de Seguridad", 1),
        ("MUSEG", "Mutual de Seguridad C.Ch.C.", 1),
        ("IST", "Instituto de Seguridad del Trabajo", 1),
        ("ISL", "Instituto de Seguridad Laboral", 0),
    ],
    columns=["organismo", "nombre", "es_mutualidad"],
)

DIM_ACTIVIDAD = pd.DataFrame(
    {
        "actividad": list(dict.fromkeys(ACTIVIDADES.values())),
    }
).assign(orden=lambda d: range(1, len(d) + 1))

DIM_REGION = pd.DataFrame(
    [
        (15, "Arica y Parinacota"),
        (1, "Tarapacá"),
        (2, "Antofagasta"),
        (3, "Atacama"),
        (4, "Coquimbo"),
        (5, "Valparaíso"),
        (13, "Metropolitana"),
        (6, "O'Higgins"),
        (7, "Maule"),
        (16, "Ñuble"),
        (8, "Biobío"),
        (9, "La Araucanía"),
        (14, "Los Ríos"),
        (10, "Los Lagos"),
        (11, "Aysén"),
        (12, "Magallanes"),
    ],
    columns=["cod_region", "region"],
).assign(orden_norte_sur=lambda d: range(1, len(d) + 1))

# Los tramos de tamaño cambian entre ediciones (por ejemplo, 26-100 y 101-499
# hasta 2024; 26-49, 50-99, 100-199 y 200-499 en 2025). Se agrupan en tramos
# que pueden construirse en todos los años.
DIM_TRAMO = pd.DataFrame(
    {
        "tramo": [
            "1 a 9",
            "10 a 25",
            "26 a 499",
            "500 a 999",
            "1.000 y más",
            "Independientes",
            "Sin información",
        ]
    }
).assign(orden=lambda d: range(1, len(d) + 1))

# Nombres de organismos cuando aparecen como filas (cuadros por sexo)
NOMBRES_ORGANISMO = {
    "ASOCIACION CHILENA": "ACHS",
    "MUTUAL DE SEGURIDAD": "MUSEG",
    "INSTITUTO DE SEGURIDAD DEL TRABAJO": "IST",
    "INSTITUTO DE SEGURIDAD LABORAL": "ISL",
}


def tramo_estandar(etiqueta: str) -> str | None:
    """Asigna una etiqueta de tamaño de empresa a un tramo armonizado."""
    texto = normalizar_texto(etiqueta)
    if texto.startswith("INDEPENDIENTE"):
        return "Independientes"
    if texto.startswith("SIN INFORMACION"):
        return "Sin información"
    numero = re.match(r"\d[\d.]*", texto)
    if numero is None:
        return None
    limite_inferior = int(numero.group().replace(".", ""))
    if limite_inferior < 10:
        return "1 a 9"
    if limite_inferior <= 25:
        return "10 a 25"
    if limite_inferior < 500:
        return "26 a 499"
    if limite_inferior < 1000:
        return "500 a 999"
    return "1.000 y más"


def _organismo_desde_nombre(nombre: str) -> str | None:
    texto = normalizar_texto(nombre)
    for patron, codigo in NOMBRES_ORGANISMO.items():
        if texto.startswith(patron):
            return codigo
    return None


# ---------------------------------------------------------------------------
# Preparación de las tablas de hechos
# ---------------------------------------------------------------------------

def _seleccionar(datos: pd.DataFrame, tabla: str, eventos: bool) -> pd.DataFrame:
    """Filas de un cuadro, sin totales y solo con los tipos de evento base."""
    filas = datos[(datos["tabla"] == tabla) & ~datos["es_total"]]
    if eventos:
        filas = filas[filas["tipo_evento"].isin(TIPOS_EVENTO)]
    return filas


def _por_organismo(datos, tabla, dimension, valor, eventos):
    """Cuadros con organismos en las columnas."""
    filas = _seleccionar(datos, tabla, eventos)
    filas = filas[filas["columna_std"].isin(DIM_ORGANISMO["organismo"])]
    filas = filas[filas[dimension].notna()]
    claves = ["anio", dimension, "organismo"] + (["tipo_evento"] if eventos else [])
    return (
        filas.rename(columns={"columna_std": "organismo", "valor": valor})
        .groupby(claves, as_index=False)[valor]
        .sum()
    )


def _por_sexo(datos, tabla, valor, eventos):
    """Cuadros por sexo: organismos en las filas y sexo en las columnas."""
    filas = _seleccionar(datos, tabla, eventos)
    filas = filas[filas["columna_std"].isin(["HOMBRES", "MUJERES", "NO_INFORMADO"])]
    filas = filas.assign(organismo=filas["categoria_std"].map(_organismo_desde_nombre))
    filas = filas[filas["organismo"].notna()]
    claves = ["anio", "sexo", "organismo"] + (["tipo_evento"] if eventos else [])
    return (
        filas.rename(columns={"columna_std": "sexo", "valor": valor})
        .groupby(claves, as_index=False)[valor]
        .sum()
    )


def _totales_organismo(datos, tabla, valor, eventos):
    """Fila de total de un cuadro por actividad, para cada organismo."""
    filas = datos[datos["tabla"] == tabla]
    compacta = filas["categoria_std"].map(lambda c: normalizar_texto(c).replace(" ", ""))
    filas = filas[compacta.str.startswith("TOTAL") & ~compacta.str.contains("MUTUAL")]
    filas = filas[filas["columna_std"].isin(DIM_ORGANISMO["organismo"])]
    if eventos:
        filas = filas[filas["tipo_evento"].isin(TIPOS_EVENTO)]
    claves = ["anio", "organismo"] + (["tipo_evento"] if eventos else [])
    return (
        filas.rename(columns={"columna_std": "organismo", "valor": valor})
        .groupby(claves, as_index=False)[valor]
        .first()
    )


def _unir_metricas(partes: list[pd.DataFrame], claves: list[str]) -> pd.DataFrame:
    resultado = partes[0]
    for parte in partes[1:]:
        resultado = resultado.merge(parte, on=claves, how="outer")
    return resultado.sort_values(claves).reset_index(drop=True)


def preparar_tablas(datos: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """
    Reorganiza la tabla larga armonizada en las tablas del esquema.

    Solo se cargan los organismos (ACHS, MUSEG, IST e ISL), las categorías
    que no son totales y los tipos de evento base. Los cuadros por actividad
    con la clasificación antigua quedan fuera, porque su columna `actividad`
    está vacía.
    """
    datos = datos.copy()
    datos["tramo"] = None
    es_tramo = datos["tabla"].str.contains("tamano")
    datos.loc[es_tramo, "tramo"] = datos.loc[es_tramo, "categoria_std"].map(tramo_estandar)

    tablas = {
        "dim_organismo": DIM_ORGANISMO,
        "dim_actividad": DIM_ACTIVIDAD,
        "dim_region": DIM_REGION,
        "dim_tramo": DIM_TRAMO,
    }

    # Totales por organismo (filas de total de los cuadros por actividad)
    tablas["trabajadores_organismo"] = _totales_organismo(
        datos, "trabajadores_actividad_organismo", "trabajadores", eventos=False
    )
    tablas["eventos_organismo"] = _unir_metricas(
        [
            _totales_organismo(datos, "accidentes_actividad_organismo", "accidentes", True),
            _totales_organismo(datos, "dias_perdidos_actividad_organismo", "dias_perdidos", True),
            _totales_organismo(datos, "fallecidos_actividad_organismo", "fallecidos", True),
        ],
        ["anio", "organismo", "tipo_evento"],
    )

    # Actividad, región y tramo
    for dimension, sufijo, metricas in [
        ("actividad", "actividad", ["accidentes", "dias_perdidos", "fallecidos"]),
        ("cod_region", "region", ["accidentes", "dias_perdidos", "fallecidos"]),
        ("tramo", "tamano", ["accidentes", "dias_perdidos"]),
    ]:
        nombre = "tramo" if dimension == "tramo" else sufijo
        tablas[f"trabajadores_{nombre}"] = _por_organismo(
            datos, f"trabajadores_{sufijo}_organismo", dimension, "trabajadores", eventos=False
        )
        tablas[f"eventos_{nombre}"] = _unir_metricas(
            [
                _por_organismo(datos, f"{metrica}_{sufijo}_organismo", dimension, metrica, True)
                for metrica in metricas
            ],
            ["anio", dimension, "organismo", "tipo_evento"],
        )

    # Sexo
    tablas["trabajadores_sexo"] = _por_sexo(
        datos, "trabajadores_sexo_organismo", "trabajadores", eventos=False
    )
    tablas["eventos_sexo"] = _por_sexo(
        datos, "accidentes_sexo_organismo", "accidentes", eventos=True
    )

    # Tasas publicadas por mutualidad
    tasas = datos[
        (datos["tabla"] == "tasa_accidentabilidad_organismo")
        & datos["categoria_std"].isin(DIM_ORGANISMO["organismo"])
    ]
    tablas["tasas_publicadas"] = (
        tasas.rename(columns={"categoria_std": "organismo", "valor": "tasa"})
        [["anio", "organismo", "tipo_evento", "tasa"]]
        .sort_values(["anio", "organismo", "tipo_evento"])
        .reset_index(drop=True)
    )

    for nombre in ("trabajadores_region", "eventos_region"):
        tablas[nombre]["cod_region"] = tablas[nombre]["cod_region"].astype(int)
    return tablas


# ---------------------------------------------------------------------------
# Creación de la base y consultas
# ---------------------------------------------------------------------------

def leer_sql(ruta: str | Path) -> str:
    return Path(ruta).read_text(encoding="utf-8")


def crear_base(
    ruta_db: str | Path,
    tablas: dict[str, pd.DataFrame],
    ruta_schema: str | Path,
    ruta_vistas: str | Path,
) -> dict[str, int]:
    """
    Crea la base desde cero: ejecuta el esquema, inserta las tablas en orden
    (primero las dimensiones) y crea las vistas. Devuelve las filas por tabla.
    """
    ruta_db = Path(ruta_db)
    ruta_db.parent.mkdir(parents=True, exist_ok=True)
    filas = {}
    with sqlite3.connect(ruta_db) as conexion:
        conexion.execute("PRAGMA foreign_keys = ON")
        conexion.executescript(leer_sql(ruta_schema))
        for nombre, tabla in tablas.items():
            tabla.to_sql(nombre, conexion, if_exists="append", index=False)
            filas[nombre] = len(tabla)
        conexion.executescript(leer_sql(ruta_vistas))
    return filas


def consultar(ruta_db: str | Path, sql: str, parametros: tuple | dict = ()) -> pd.DataFrame:
    """Ejecuta una consulta y devuelve el resultado como DataFrame."""
    with sqlite3.connect(ruta_db) as conexion:
        return pd.read_sql_query(sql, conexion, params=parametros)