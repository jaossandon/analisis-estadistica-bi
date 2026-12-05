"""
Descarga de las fuentes de datos del proyecto.

- Anuarios "Estadísticas de la Seguridad Social" de la Superintendencia de
  Seguridad Social (SUSESO), ediciones 2014 a 2025, en formato .xlsx.
- Cartografía oficial de la división regional de Chile (shapefile) de la
  Biblioteca del Congreso Nacional (BCN).

Los archivos se guardan en data/raw/ y no se versionan.
"""

from __future__ import annotations

import io
import time
import zipfile
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
DIR_RAW = RAIZ / "data" / "raw"
DIR_ANUARIOS = DIR_RAW / "anuarios"
DIR_CARTOGRAFIA = DIR_RAW / "cartografia" / "regiones"

URL_BASE_SUSESO = "https://www.suseso.gob.cl/608/articles-{id}_archivo_01.xlsx"

# Identificador de cada anuario en el sitio de SUSESO.
ID_ANUARIOS = {
    2014: 19039,
    2015: 19040,
    2016: 40458,
    2017: 496793,
    2018: 578398,
    2019: 592655,
    2020: 639379,
    2021: 681856,
    2022: 708568,
    2023: 729383,
    2024: 757453,
    2025: 781783,
}

URL_REGIONES_BCN = (
    "https://www.bcn.cl/obtienearchivo?id=repositorio/10221/10398/2/Regiones.zip"
)

CABECERAS = {"User-Agent": "Mozilla/5.0 (proyecto de analisis de datos)"}
FIRMA_ZIP = b"PK"  # .xlsx y .zip comparten la firma de archivo ZIP


def _descargar_bytes(url: str, intentos: int = 3, timeout: int = 120) -> bytes:
    """Descarga una URL y devuelve su contenido, con reintentos simples."""
    ultimo_error: Exception | None = None
    for intento in range(1, intentos + 1):
        try:
            respuesta = requests.get(url, headers=CABECERAS, timeout=timeout)
            respuesta.raise_for_status()
            contenido = respuesta.content
            if not contenido.startswith(FIRMA_ZIP):
                raise ValueError(f"El contenido de {url} no es un archivo ZIP/XLSX válido.")
            return contenido
        except (requests.RequestException, ValueError) as error:
            ultimo_error = error
            if intento < intentos:
                time.sleep(2 * intento)
    raise RuntimeError(f"No se pudo descargar {url}: {ultimo_error}")


def descargar_anuarios(
    anios: list[int] | None = None,
    destino: Path = DIR_ANUARIOS,
    sobrescribir: bool = False,
) -> dict[int, Path]:
    """
    Descarga los anuarios de SUSESO indicados.

    Parámetros
    ----------
    anios : lista de años a descargar. Por defecto, todos los disponibles.
    destino : carpeta de destino.
    sobrescribir : si es False, omite los archivos que ya existen.

    Retorna
    -------
    Diccionario {año: ruta del archivo}.
    """
    anios = anios or sorted(ID_ANUARIOS)
    destino.mkdir(parents=True, exist_ok=True)
    rutas: dict[int, Path] = {}

    for anio in anios:
        if anio not in ID_ANUARIOS:
            raise KeyError(f"No hay anuario registrado para el año {anio}.")
        ruta = destino / f"anuario_suseso_{anio}.xlsx"
        if ruta.exists() and not sobrescribir:
            print(f"{anio}: ya existe, se omite ({ruta.stat().st_size / 1e6:.1f} MB)")
        else:
            url = URL_BASE_SUSESO.format(id=ID_ANUARIOS[anio])
            contenido = _descargar_bytes(url)
            ruta.write_bytes(contenido)
            print(f"{anio}: descargado ({len(contenido) / 1e6:.1f} MB)")
        rutas[anio] = ruta

    return rutas


def descargar_cartografia(
    destino: Path = DIR_CARTOGRAFIA,
    sobrescribir: bool = False,
) -> Path:
    """
    Descarga y descomprime el shapefile de regiones de Chile (BCN).

    Retorna
    -------
    Ruta al archivo .shp.
    """
    destino.mkdir(parents=True, exist_ok=True)
    existentes = list(destino.glob("*.shp"))
    if existentes and not sobrescribir:
        print(f"Cartografía: ya existe, se omite ({existentes[0].name})")
        return existentes[0]

    contenido = _descargar_bytes(URL_REGIONES_BCN)
    with zipfile.ZipFile(io.BytesIO(contenido)) as archivo_zip:
        archivo_zip.extractall(destino)

    shp = next(destino.rglob("*.shp"))
    print(f"Cartografía: descargada y descomprimida ({shp.name})")
    return shp


if __name__ == "__main__":
    descargar_anuarios()
    descargar_cartografia()