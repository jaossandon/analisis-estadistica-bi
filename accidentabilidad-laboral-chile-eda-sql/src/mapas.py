"""
Mapas coropléticos regionales.

Usa la cartografía regional de la Biblioteca del Congreso Nacional (BCN),
Regional.shp, y la une con las tablas de resultados mediante el código de
región (campo `codregion` del shapefile y `cod_region` de la base).
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

from carga_db import DIM_REGION
from graficos import num

# Longitud mínima de los polígonos que se dibujan: deja fuera Isla de Pascua
# y el archipiélago Juan Fernández para que el mapa muestre el territorio
# continental a una escala legible.
LONGITUD_MINIMA = -76.0

# Sistema de coordenadas proyectado para Chile continental (UTM 19 Sur)
CRS_MAPA = "EPSG:32719"


def cargar_regiones(ruta_shp: str | Path, tolerancia_m: float = 2000) -> gpd.GeoDataFrame:
    """
    Lee el shapefile regional, descarta la zona sin demarcar y las islas
    oceánicas, simplifica los bordes y agrega el nombre de la región según
    la dimensión de la base.
    """
    regiones = gpd.read_file(ruta_shp)
    regiones = regiones[regiones["codregion"] != 0]
    regiones = regiones[["codregion", "geometry"]].rename(columns={"codregion": "cod_region"})
    regiones["cod_region"] = regiones["cod_region"].astype(int)

    # Se separan los polígonos de cada región y se descartan las islas
    # oceánicas, cuyo punto representativo queda al oeste del límite.
    partes = regiones.explode(index_parts=False).to_crs("EPSG:4326")
    longitud = partes.geometry.representative_point().x
    partes = partes[longitud > LONGITUD_MINIMA].to_crs(CRS_MAPA)
    partes["geometry"] = partes.geometry.simplify(tolerancia_m).make_valid()
    regiones = partes.dissolve(by="cod_region", as_index=False)
    return regiones.merge(DIM_REGION, on="cod_region", how="left")


def unir_indicadores(regiones: gpd.GeoDataFrame, tabla: pd.DataFrame,
                     columna_region: str = "region") -> gpd.GeoDataFrame:
    """Une una tabla de resultados por nombre de región con la cartografía."""
    tabla = tabla.rename(columns={columna_region: "region"})
    unido = regiones.merge(tabla, on="region", how="left")
    faltantes = unido.loc[unido.drop(columns=["geometry"]).isna().any(axis=1), "region"].tolist()
    if faltantes:
        raise ValueError(f"Regiones sin datos: {faltantes}")
    return unido


def mapa_coropletico(ax: plt.Axes, datos: gpd.GeoDataFrame, columna: str, titulo: str,
                     cmap: str, decimales: int = 2) -> None:
    """
    Dibuja un mapa coroplético en un eje, con barra de color horizontal, y
    rotula las regiones con el valor más alto y el más bajo.
    """
    datos.plot(
        column=columna, cmap=cmap, linewidth=0.3, edgecolor="white", ax=ax,
        legend=True,
        legend_kwds={"orientation": "horizontal", "shrink": 0.8, "pad": 0.02,
                     "format": plt.FuncFormatter(lambda x, _: num(x, 1))},
    )
    extremos = pd.concat([datos.nlargest(1, columna), datos.nsmallest(1, columna)])
    for _, fila in extremos.iterrows():
        punto = fila.geometry.representative_point()
        ax.annotate(f"{fila['region']}\n{num(fila[columna], decimales)}",
                    (punto.x, punto.y), xytext=(25, 0), textcoords="offset points",
                    fontsize=7.5, va="center",
                    arrowprops={"arrowstyle": "-", "color": "#555555", "linewidth": 0.6})
    ax.set_title(titulo, fontsize=10.5)
    ax.set_axis_off()


def mapas_regionales(regiones: gpd.GeoDataFrame, p5: pd.DataFrame, p3: pd.DataFrame) -> plt.Figure:
    """Tres mapas: tasa 2025, cambio 2019–2025 y mortalidad 2023–2025."""
    mortalidad = p3.loc[p3["dimension"] == "region", ["grupo", "tasa_mortalidad"]]
    datos = unir_indicadores(regiones, p5)
    datos = unir_indicadores(datos, mortalidad, columna_region="grupo")

    fig, ejes = plt.subplots(1, 3, figsize=(13, 11))
    mapa_coropletico(ejes[0], datos, "tasa_2025", "Tasa de accidentabilidad 2025 (%)",
                     cmap="Oranges")
    mapa_coropletico(ejes[1], datos, "cambio_2019_2025_pp", "Cambio 2019–2025 (pp)",
                     cmap="Blues_r")
    mapa_coropletico(ejes[2], datos, "tasa_mortalidad",
                     "Mortalidad 2023–2025\n(por cada 100 000 trabajadores)", cmap="Reds")
    fig.suptitle("Accidentabilidad laboral por región, mutualidades",
                 x=0.02, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return fig