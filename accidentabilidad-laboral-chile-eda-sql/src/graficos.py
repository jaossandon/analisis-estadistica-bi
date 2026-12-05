"""
Gráficos del análisis de accidentabilidad laboral.

Cada función recibe una de las tablas de resultados del notebook 02
(resultados/p*.csv) y devuelve una figura de matplotlib construida con Seaborn.
La función guardar() exporta la figura a figuras/.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter

# ---------------------------------------------------------------------------
# Estilo general
# ---------------------------------------------------------------------------

PALETA_ORGANISMO = {
    "ACHS": "#0072B2",
    "MUSEG": "#E69F00",
    "IST": "#009E73",
    "TOTAL_MUTUALIDADES": "#333333",
}
ETIQUETA_ORGANISMO = {
    "ACHS": "ACHS",
    "MUSEG": "MUSEG",
    "IST": "IST",
    "TOTAL_MUTUALIDADES": "Total mutualidades",
}
COLOR_HOMBRES = "#0072B2"
COLOR_MUJERES = "#CC79A7"
COLOR_NEUTRO = "#5B7083"
COLOR_DESTACADO = "#D55E00"

# Nombres cortos de las actividades económicas para etiquetas de gráficos
ACTIVIDAD_CORTA = {
    "Agricultura y silvicultura": "Agricultura",
    "Pesca": "Pesca",
    "Minería": "Minería",
    "Industria manufacturera": "Industria",
    "Electricidad, gas y agua": "Electricidad, gas y agua",
    "Construcción": "Construcción",
    "Comercio": "Comercio",
    "Hoteles y restaurantes": "Hoteles y restaurantes",
    "Transporte y comunicaciones": "Transporte y com.",
    "Intermediación financiera": "Interm. financiera",
    "Inmobiliarias y empresariales": "Inmobiliarias",
    "Administración pública": "Adm. pública",
    "Enseñanza": "Enseñanza",
    "Servicios sociales y salud": "Servicios sociales y salud",
    "Otros servicios comunitarios": "Otros servicios",
    "Hogares con servicio doméstico": "Hogares (serv. doméstico)",
}

# Posición de algunas etiquetas del gráfico de riesgo y volumen, para que no se
# superpongan: (desplazamiento horizontal, vertical, alineación).
DESPLAZAMIENTO_ETIQUETA = {
    "Servicios sociales y salud": (-10, -14, "right"),
    "Agricultura y silvicultura": (-8, 4, "right"),
    "Comercio": (0, -22, "center"),
    "Inmobiliarias y empresariales": (0, -24, "center"),
}


def aplicar_estilo() -> None:
    """Define el estilo común de todas las figuras."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.dpi": 110,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.color": "#E6E6E6",
            "legend.frameon": False,
        }
    )


def formato_decimal(decimales: int = 1, sufijo: str = "") -> FuncFormatter:
    """Formateador de ejes con coma decimal."""
    return FuncFormatter(lambda x, _: f"{x:.{decimales}f}".replace(".", ",") + sufijo)


def num(valor: float, decimales: int = 2) -> str:
    """Número con coma decimal, para etiquetas."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def guardar(fig: plt.Figure, ruta: str | Path) -> Path:
    """Guarda la figura en PNG y devuelve la ruta."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, facecolor="white")
    return ruta


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------

def evolucion_tasa(p1: pd.DataFrame) -> plt.Figure:
    """Tasa de accidentabilidad anual por mutualidad y total (pregunta 1)."""
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.axvspan(2019.5, 2021.5, color="#F2F2F2", zorder=0)
    ax.text(2020.5, p1["tasa_accidentabilidad"].max(), "Pandemia",
            ha="center", va="top", fontsize=9, color="#666666")
    for organismo, color in PALETA_ORGANISMO.items():
        serie = p1[p1["organismo"] == organismo]
        sns.lineplot(
            data=serie, x="anio", y="tasa_accidentabilidad", color=color, marker="o",
            linewidth=2.5 if organismo == "TOTAL_MUTUALIDADES" else 2,
            linestyle="--" if organismo == "TOTAL_MUTUALIDADES" else "-",
            label=ETIQUETA_ORGANISMO[organismo], ax=ax,
        )
    ax.set_title("Tasa de accidentabilidad por mutualidad, 2014–2025")
    ax.set_xlabel("")
    ax.set_ylabel("Accidentes por cada 100 trabajadores (%)")
    ax.set_xticks(sorted(p1["anio"].unique()))
    ax.yaxis.set_major_formatter(formato_decimal(1))
    ax.legend(title="", ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    return fig


def riesgo_volumen(p2: pd.DataFrame, tasa_nacional: float) -> plt.Figure:
    """Tasa de accidentabilidad frente a participación en los accidentes (pregunta 2)."""
    datos = p2.assign(etiqueta=p2["actividad"].map(ACTIVIDAD_CORTA))

    fig, ax = plt.subplots(figsize=(9, 6))
    sns.scatterplot(
        data=datos, x="pct_accidentes", y="tasa_accidentabilidad",
        size="pct_trabajadores", sizes=(40, 600), color=COLOR_NEUTRO,
        alpha=0.75, edgecolor="white", legend=False, ax=ax,
    )
    ax.axhline(tasa_nacional, color=COLOR_DESTACADO, linestyle="--", linewidth=1)
    ax.annotate(f"Tasa nacional {num(tasa_nacional)} %", (0, tasa_nacional),
                xycoords=("axes fraction", "data"), xytext=(4, -4), textcoords="offset points",
                ha="left", va="top", fontsize=9, color=COLOR_DESTACADO)
    for _, fila in datos.iterrows():
        dx, dy, alineacion = DESPLAZAMIENTO_ETIQUETA.get(fila["actividad"], (6, 4, "left"))
        ax.annotate(fila["etiqueta"], (fila["pct_accidentes"], fila["tasa_accidentabilidad"]),
                    xytext=(dx, dy), textcoords="offset points", ha=alineacion,
                    fontsize=8.5, color="#333333")
    ax.set_title("Riesgo y volumen de accidentes por actividad económica, 2025")
    ax.set_xlabel("Participación en el total de accidentes (%)")
    ax.set_ylabel("Tasa de accidentabilidad (%)")
    ax.xaxis.set_major_formatter(formato_decimal(0))
    ax.yaxis.set_major_formatter(formato_decimal(1))
    ax.text(0, -0.13, "El tamaño de cada punto es proporcional a su número de trabajadores protegidos.",
            transform=ax.transAxes, fontsize=8.5, color="#666666")
    return fig


def gravedad_sector(p3: pd.DataFrame) -> plt.Figure:
    """Mortalidad y días perdidos por accidente según actividad (pregunta 3)."""
    datos = p3[p3["dimension"] == "actividad"].sort_values("tasa_mortalidad", ascending=False)
    datos = datos.assign(etiqueta=datos["grupo"].map(ACTIVIDAD_CORTA))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 6.5), sharey=True)
    sns.barplot(data=datos, y="etiqueta", x="tasa_mortalidad", color=COLOR_DESTACADO, ax=ax1)
    sns.barplot(data=datos, y="etiqueta", x="dias_promedio", color=COLOR_NEUTRO, ax=ax2)
    for ax, columna, decimales in [(ax1, "tasa_mortalidad", 2), (ax2, "dias_promedio", 1)]:
        for barra, valor in zip(ax.patches, datos[columna]):
            ax.text(barra.get_width(), barra.get_y() + barra.get_height() / 2,
                    f" {num(valor, decimales)}", va="center", fontsize=8.5)
        ax.set_ylabel("")
        ax.grid(axis="y", visible=False)
    ax1.set_title("Fallecidos por cada 100 000 trabajadores")
    ax2.set_title("Días perdidos por accidente")
    ax1.set_xlabel("")
    ax2.set_xlabel("")
    fig.suptitle("Gravedad de los accidentes por actividad económica, 2023–2025",
                 x=0.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return fig


def brechas_sexo(p4: pd.DataFrame) -> plt.Figure:
    """Tasas por sexo para cada tipo de evento (pregunta 4)."""
    paneles = [
        ("trabajo", "Accidentes del trabajo (%)", formato_decimal(1)),
        ("trayecto", "Accidentes de trayecto (%)", formato_decimal(1)),
        ("enfermedades", "Enfermedades profesionales\n(por cada 100 000)", formato_decimal(0)),
    ]
    fig, ejes = plt.subplots(1, 3, figsize=(13, 4.3))
    for ax, (tipo, titulo, formato) in zip(ejes, paneles):
        ax.axvspan(2019.5, 2021.5, color="#F2F2F2", zorder=0)
        sns.lineplot(data=p4, x="anio", y=f"{tipo}_h", marker="o", color=COLOR_HOMBRES,
                     label="Hombres", legend=False, ax=ax)
        sns.lineplot(data=p4, x="anio", y=f"{tipo}_m", marker="o", color=COLOR_MUJERES,
                     label="Mujeres", legend=False, ax=ax)
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.set_title(titulo)
        ax.yaxis.set_major_formatter(formato)
        ax.set_xticks(range(int(p4["anio"].min()), int(p4["anio"].max()) + 1, 2))
        ax.set_ylim(bottom=0)
    ejes[0].legend(loc="lower left")
    fig.suptitle("Tasas por sexo según tipo de evento, mutualidades",
                 x=0.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return fig


def achs_por_sector(p6: pd.DataFrame) -> plt.Figure:
    """Diferencia entre la tasa de la ACHS y la de MUSEG e IST por sector (pregunta 6)."""
    datos = p6.sort_values("diferencia_achs_pp")
    datos = datos.assign(etiqueta=datos["actividad"].map(ACTIVIDAD_CORTA))
    colores = [PALETA_ORGANISMO["ACHS"] if v < 0 else COLOR_DESTACADO for v in datos["diferencia_achs_pp"]]

    fig, ax = plt.subplots(figsize=(9, 6.5))
    sns.barplot(data=datos, y="etiqueta", x="diferencia_achs_pp", hue="etiqueta",
                palette=colores, legend=False, ax=ax)
    ax.axvline(0, color="#333333", linewidth=1)
    for barra, valor in zip(ax.patches, datos["diferencia_achs_pp"]):
        ancho = barra.get_width()
        ax.text(ancho, barra.get_y() + barra.get_height() / 2,
                f" {num(valor)} ",
                va="center", ha="left" if valor >= 0 else "right", fontsize=8.5)
    ax.set_title("Diferencia entre la tasa de la ACHS y la de MUSEG e IST, 2025")
    ax.set_xlabel("Puntos porcentuales (negativo: tasa de la ACHS menor)")
    ax.set_ylabel("")
    ax.grid(axis="y", visible=False)
    limite = datos["diferencia_achs_pp"].abs().max() * 1.3
    ax.set_xlim(-limite, limite)
    ax.xaxis.set_major_formatter(formato_decimal(1))
    return fig


def tamano_empresa(p7: pd.DataFrame) -> plt.Figure:
    """Tasa y días perdidos por accidente según tamaño de empresa (pregunta 7)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
    paneles = [
        (ax1, "tasa_accidentabilidad", "tasa_2025", "Tasa de accidentabilidad (%)", 2, 1),
        (ax2, "dias_promedio", "dias_promedio_2025", "Días perdidos por accidente", 1, 0),
    ]
    for ax, periodo, anio, titulo, decimales, decimales_eje in paneles:
        sns.barplot(data=p7, x="tramo", y=periodo, color=COLOR_NEUTRO, ax=ax, label="2015–2025")
        ax.scatter(range(len(p7)), p7[anio], color=COLOR_DESTACADO, zorder=3, s=40, label="2025")
        for barra, valor in zip(ax.patches, p7[periodo]):
            ax.text(barra.get_x() + barra.get_width() / 2, barra.get_height() / 2,
                    num(valor, decimales), ha="center", va="center", color="white", fontsize=9)
        ax.set_title(titulo)
        ax.set_xlabel("Trabajadores de la empresa")
        ax.set_ylabel("")
        ax.yaxis.set_major_formatter(formato_decimal(decimales_eje))
    if ax1.get_legend() is not None:
        ax1.get_legend().remove()
    ax2.legend(loc="upper right")
    fig.suptitle("Accidentabilidad según tamaño de empresa",
                 x=0.01, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    return fig