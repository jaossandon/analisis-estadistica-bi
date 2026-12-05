"""
Extracción de los cuadros del Capítulo I de los anuarios de SUSESO.

Los anuarios "Estadísticas de la Seguridad Social" publican cada cuadro como una
tabla cruzada: etiquetas de fila en una columna, encabezados en una o dos filas,
secciones intercaladas (accidentes del trabajo, de trayecto, enfermedades
profesionales) y filas de total. La numeración y el título exacto de los cuadros
cambian entre ediciones, por lo que cada cuadro se identifica por las palabras
clave de su título.

Flujo principal:
    leer_cuadros()     -> lista de cuadros de un anuario, ya parseados
    extraer_anuario()  -> tabla en formato largo con los cuadros de interés
    armonizar()        -> nombres estándar de organismos, sexo, tipo de evento,
                          actividad económica y región
    validar_totales()  -> compara las sumas calculadas con los totales publicados
"""

from __future__ import annotations

import re
import unicodedata
from numbers import Number
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------

PAT_CUADRO = re.compile(r"^\s*CUADRO\s*N", re.IGNORECASE)
PAT_NOTA = re.compile(r"^\s*(\(\s*\w{1,2}\s*\)|FUENTE|NOTA|\*)", re.IGNORECASE)
PAT_SECCION = re.compile(
    r"ACCIDENTE|TRABAJO|TRAYECTO|ENFERMEDAD|FALLECIDO|TASA|DIAS PERDIDOS|MUTUALIDAD"
)
PAT_LLAMADA = re.compile(r"\(\s*\w{1,2}\s*\)|\*")
PAT_ANIO = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")


def normalizar_texto(valor) -> str:
    """Mayúsculas, sin tildes y con espacios simples."""
    texto = unicodedata.normalize("NFD", str(valor)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", texto).strip().upper()


def _es_numero(valor) -> bool:
    return isinstance(valor, Number) and not isinstance(valor, bool)


def _texto(valor) -> str:
    if _es_numero(valor):
        return str(int(valor)) if float(valor).is_integer() else str(valor)
    return re.sub(r"\s+", " ", str(valor)).strip()


def _vacio(valor) -> bool:
    return valor is None or _texto(valor) == ""


# ---------------------------------------------------------------------------
# Lectura y parseo de cuadros
# ---------------------------------------------------------------------------

def _hojas_capitulo_1(libro) -> list[str]:
    """Hojas entre la portada del Capítulo I y la del Capítulo II."""
    nombres = libro.sheetnames
    portadas = [i for i, n in enumerate(nombres) if normalizar_texto(n).startswith("CAP")]
    fin = portadas[1] if len(portadas) > 1 else len(nombres)
    return nombres[portadas[0] + 1 : fin]


def _dividir_cuadros(filas: list[tuple]) -> list[tuple[str, int, list[tuple]]]:
    """Separa una hoja en bloques, uno por cada rótulo 'CUADRO N°'."""
    marcas = []
    for i, fila in enumerate(filas):
        for j, valor in enumerate(fila):
            if isinstance(valor, str) and PAT_CUADRO.match(valor):
                marcas.append((i, j, valor.strip()))
                break
    bloques = []
    for k, (i, j, rotulo) in enumerate(marcas):
        fin = marcas[k + 1][0] if k + 1 < len(marcas) else len(filas)
        bloques.append((rotulo, j, filas[i:fin]))
    return bloques


def _es_fila_de_anios(fila: tuple, col: int) -> bool:
    numeros = [v for v in fila[col + 1 :] if _es_numero(v)]
    return bool(numeros) and all(
        float(v).is_integer() and 1990 <= v <= 2035 for v in numeros
    )


def _parsear_cuadro(filas: list[tuple], col: int) -> tuple[str, list[dict]]:
    """
    Convierte un bloque de filas en registros largos.

    `col` es la columna de las etiquetas de fila (la misma del rótulo del cuadro).
    """
    # Título: primer texto largo después del rótulo
    titulo = ""
    for fila in filas[1:6]:
        textos = [
            v for v in fila
            if isinstance(v, str)
            and normalizar_texto(v) not in ("VOLVER", "INDICE TOTAL")
            and len(v.strip()) > 15
        ]
        if textos:
            titulo = _texto(textos[0])
            break

    # Primera fila de datos: etiqueta de texto y al menos un número
    # (se omiten las filas de encabezado que contienen años)
    i_datos = None
    for i, fila in enumerate(filas):
        etiqueta = fila[col] if col < len(fila) else None
        if isinstance(etiqueta, str) and any(_es_numero(v) for v in fila[col + 1 :]):
            if _es_fila_de_anios(fila, col) and etiqueta.strip() == etiqueta.strip().upper():
                continue
            i_datos = i
            break
    if i_datos is None:
        return titulo, []

    # Encabezados: filas con contenido a la derecha de la columna de etiquetas
    niveles = []
    for fila in filas[2:i_datos]:
        nivel = {
            j: _texto(fila[j])
            for j in range(col + 1, len(fila))
            if not _vacio(fila[j]) and normalizar_texto(fila[j]) != "VOLVER"
        }
        if nivel:
            niveles.append(nivel)

    encabezado, superior = {}, {}
    for k, nivel in enumerate(niveles):
        for j, valor in nivel.items():
            encabezado[j] = (k, valor)
    for j, (k, _) in encabezado.items():
        partes = []
        for kk in range(k):
            previas = [jj for jj in niveles[kk] if jj <= j]
            if previas:
                partes.append(niveles[kk][max(previas)])
        superior[j] = " | ".join(partes) if partes else None

    # Inicio real de los datos: puede haber un rótulo de sección justo antes
    i_inicio = i_datos
    for i in range(i_datos - 1, 1, -1):
        if any(not _vacio(filas[i][j]) for j in range(col + 1, len(filas[i]))):
            break
        i_inicio = i

    registros, bloque, seccion = [], [], None
    for fila in filas[i_inicio:]:
        etiqueta = fila[col] if col < len(fila) else None
        if _vacio(etiqueta):
            continue
        etiqueta = _texto(etiqueta)
        valores = {j: fila[j] for j in encabezado if j < len(fila) and _es_numero(fila[j])}
        if not valores:
            if PAT_NOTA.match(etiqueta):
                break
            if PAT_SECCION.search(normalizar_texto(etiqueta)):
                seccion = etiqueta
            continue
        for j, valor in valores.items():
            bloque.append(
                {
                    "seccion": seccion,
                    "categoria": etiqueta,
                    "columna_superior": superior[j],
                    "columna": encabezado[j][1],
                    "valor": float(valor),
                }
            )
        # Una fila de total cierra la sección. Si su etiqueta indica el tipo de
        # evento (p. ej. "TOTAL ACCIDENTES DE TRAYECTO"), se asigna a las filas
        # de la sección en curso: algunos cuadros omiten el rótulo de la sección.
        etiqueta_norm = normalizar_texto(etiqueta)
        if etiqueta_norm.startswith("TOTAL"):
            if re.search(r"TRABAJO|TRAYECTO|ENFERMEDAD", etiqueta_norm):
                for registro in bloque:
                    if registro["seccion"] == seccion:
                        registro["seccion"] = etiqueta
            registros.extend(bloque)
            bloque, seccion = [], None
    registros.extend(bloque)
    return titulo, registros


def clasificar_cuadro(titulo: str) -> str | None:
    """
    Asigna un nombre estándar a un cuadro a partir de su título.

    El nombre combina la métrica y las dimensiones del cruce, por ejemplo
    'accidentes_actividad_organismo'. Devuelve None si el cuadro no es de interés.
    """
    t = normalizar_texto(titulo)
    if (
        "PROTEGID" in t
        and ("TRABAJADORES" in t or "RELACIONES LABORALES" in t)
        and "ENTIDADES" not in t
        and "UNICAS" not in t
    ):
        metrica = "trabajadores"
    elif t.startswith("NUMERO DE ACCIDENTES"):
        metrica = "accidentes"
    elif t.startswith("NUMERO DE DIAS PERDIDOS"):
        metrica = "dias_perdidos"
    elif t.startswith("NUMERO PROMEDIO DE DIAS PERDIDOS"):
        metrica = "dias_promedio"
    elif t.startswith("NUMERO DE FALLECIDOS") and "FECHA DEL FALLECIMIENTO" not in t:
        metrica = "fallecidos"
    elif t.startswith("TASAS DE ACCIDENTABILIDAD"):
        metrica = "tasa_accidentabilidad"
    elif t.startswith("TASA DE MORTALIDAD"):
        metrica = "tasa_mortalidad"
    else:
        return None

    dimensiones = []
    if "ACTIVIDAD" in t:
        dimensiones.append("actividad")
    if "REGION" in t:
        dimensiones.append("region")
    if "TAMANO" in t:
        dimensiones.append("tamano")
    if "SEXO" in t:
        dimensiones.append("sexo")
    if re.search(r"MUTUAL|ORGANISMO|ADMINISTRADOR", t):
        dimensiones.append("organismo")
    return f"{metrica}_{'_'.join(dimensiones)}" if dimensiones else metrica


def leer_cuadros(ruta: str | Path) -> list[dict]:
    """Lee todas las hojas del Capítulo I y devuelve sus cuadros parseados."""
    libro = load_workbook(ruta, read_only=True, data_only=True)
    cuadros = []
    try:
        for hoja in _hojas_capitulo_1(libro):
            filas = [tuple(f) for f in libro[hoja].iter_rows(values_only=True)]
            for rotulo, col, bloque in _dividir_cuadros(filas):
                titulo, registros = _parsear_cuadro(bloque, col)
                cuadros.append(
                    {
                        "hoja": hoja,
                        "cuadro": rotulo,
                        "titulo": titulo,
                        "tabla": clasificar_cuadro(titulo),
                        "registros": registros,
                    }
                )
    finally:
        libro.close()
    return cuadros


# ---------------------------------------------------------------------------
# Extracción a formato largo
# ---------------------------------------------------------------------------

TABLAS_OBJETIVO = [
    "trabajadores_actividad_organismo",
    "trabajadores_region_organismo",
    "trabajadores_sexo_organismo",
    "trabajadores_tamano_organismo",
    "accidentes_actividad_organismo",
    "accidentes_region_organismo",
    "accidentes_actividad_sexo",
    "accidentes_sexo_organismo",
    "accidentes_tamano_organismo",
    "dias_perdidos_actividad_organismo",
    "dias_perdidos_region_organismo",
    "dias_perdidos_tamano_organismo",
    "dias_promedio_actividad_organismo",
    "fallecidos_actividad_organismo",
    "fallecidos_region_organismo",
    "tasa_accidentabilidad_actividad_organismo",
    "tasa_accidentabilidad_organismo",
]


def _anio_del_registro(registro: dict, anio_archivo: int) -> tuple[int, str]:
    """
    Determina el año de un registro y la columna efectiva.

    En los cuadros con series (por ejemplo 2021-2025) el año está en la columna
    o en el encabezado superior; en los demás, es el año del anuario.
    """
    columna = registro["columna"]
    if re.fullmatch(r"(19|20)\d{2}", columna):
        return int(columna), ""
    superior = registro["columna_superior"] or ""
    encontrado = PAT_ANIO.search(superior)
    if encontrado:
        return int(encontrado.group(1)), columna
    return anio_archivo, columna


def extraer_anuario(
    ruta: str | Path,
    anio: int,
    tablas: list[str] = TABLAS_OBJETIVO,
) -> pd.DataFrame:
    """
    Extrae los cuadros de interés de un anuario en formato largo.

    Solo se conservan los registros del año del anuario: los años anteriores
    que aparecen en las series se toman de su propio anuario.
    """
    filas = []
    vistos = set()
    for cuadro in leer_cuadros(ruta):
        tabla = cuadro["tabla"]
        if tabla not in tablas or tabla in vistos:
            continue
        vistos.add(tabla)
        for registro in cuadro["registros"]:
            anio_registro, columna = _anio_del_registro(registro, anio)
            if anio_registro != anio:
                continue
            filas.append(
                {
                    "anio": anio,
                    "tabla": tabla,
                    "cuadro": cuadro["cuadro"],
                    "seccion": registro["seccion"],
                    "categoria": registro["categoria"],
                    "columna": columna,
                    "valor": registro["valor"],
                }
            )
    return pd.DataFrame(filas)


def extraer_todos(rutas: dict[int, Path], tablas: list[str] = TABLAS_OBJETIVO) -> pd.DataFrame:
    """Extrae y concatena todos los anuarios {año: ruta}."""
    partes = [extraer_anuario(ruta, anio, tablas) for anio, ruta in sorted(rutas.items())]
    return pd.concat(partes, ignore_index=True)


# ---------------------------------------------------------------------------
# Armonización de categorías
# ---------------------------------------------------------------------------

ORGANISMOS = {
    "ACHS": "ACHS", "A.CH.S.": "ACHS",
    "MUSEG": "MUSEG", "C.CH.C.": "MUSEG",
    "IST": "IST", "I.S.T.": "IST",
    "ISL": "ISL", "I.S.L.": "ISL",
    "HOMBRE": "HOMBRES", "HOMBRES": "HOMBRES",
    "MUJER": "MUJERES", "MUJERES": "MUJERES",
    "NO INFORMADO": "NO_INFORMADO",
    "TOTAL": "TOTAL",
    "TOTAL MUTUALES": "TOTAL_MUTUALIDADES",
    "TOTAL MUTUALIDADES": "TOTAL_MUTUALIDADES",
}

# Actividad económica (17 categorías, ediciones 2015 a 2025)
ACTIVIDADES = {
    "AGRICULTURA, GANADERIA": "Agricultura y silvicultura",
    "PESCA": "Pesca",
    "EXPLOTACION DE MINAS": "Minería",
    "INDUSTRIA": "Industria manufacturera",
    "SUMINISTRO DE ELECTRICIDAD": "Electricidad, gas y agua",
    "CONSTRUCCION": "Construcción",
    "COMERCIO": "Comercio",
    "HOTELES Y RESTAURANTES": "Hoteles y restaurantes",
    "TRANSPORTE": "Transporte y comunicaciones",
    "INTERMEDIACION FINANCIERA": "Intermediación financiera",
    "ACTIVIDADES INMOBILIARIAS": "Inmobiliarias y empresariales",
    "ADMINISTRACION PUBLICA": "Administración pública",
    "ENSENANZA": "Enseñanza",
    "SERVICIOS SOCIALES Y DE SALUD": "Servicios sociales y salud",
    "OTRAS ACTIVIDADES DE SERVICIOS": "Otros servicios comunitarios",
    "HOGARES PRIVADOS": "Hogares con servicio doméstico",
    "ORGANIZACIONES Y ORGANOS": "Organismos extraterritoriales",
    "SIN INFORMACION": "Sin información",
}

# Región: palabra clave -> código oficial (el mismo de la cartografía BCN)
REGIONES = {
    "ARICA": 15, "TARAPACA": 1, "ANTOFAGASTA": 2, "ATACAMA": 3, "COQUIMBO": 4,
    "VALPARAISO": 5, "METROPOLITANA": 13, "HIGGINS": 6, "MAULE": 7, "NUBLE": 16,
    "BIOBIO": 8, "BIO BIO": 8, "ARAUCANIA": 9, "LOS RIOS": 14, "LOS LAGOS": 10,
    "AYSEN": 11, "AISEN": 11, "MAGALLANES": 12,
}

NOMBRES_MUTUALIDADES = {
    "ASOCIACION CHILENA": "ACHS",
    "MUTUAL DE SEGURIDAD": "MUSEG",
    "INSTITUTO DE SEGURIDAD DEL TRABAJO": "IST",
}

SECTORES_ANTIGUOS = {
    "AGRICULTURA Y PESCA",
    "AGRICULTURA, CAZA, SILVICULTURA Y PESCA",
    "MINERIA",
    "SERVICIOS",
    "SERVICIOS COMUNALES Y PERSONALES",
    "SERVICIOS FINANCIEROS",
}


def _es_categoria_total(categoria_norm: str) -> bool:
    """Filas de total o subtotal (incluye 'SUB - TOTAL', 'T O T A L' y tasas totales)."""
    compacta = categoria_norm.replace(" ", "")
    return (
        bool(re.search(r"\bTOTAL\b", categoria_norm))
        or compacta.startswith("TOTAL")
        or categoria_norm.startswith("TASA")
    )


def _es_total_general(categoria_norm: str) -> bool:
    """Fila de total general del cuadro (no subtotales de mutualidades)."""
    compacta = categoria_norm.replace(" ", "")
    return compacta.startswith("TOTAL") and "MUTUAL" not in compacta


def _tipo_evento(seccion) -> str | None:
    if seccion is None:
        return None
    s = normalizar_texto(seccion)
    if "ENFERMEDAD" in s:
        return "enfermedad_profesional"
    if re.search(r"TRABAJO\s*(\+|Y)\s*(DE\s*)?TRAYECTO", s) or s == "TASA ACCIDENTABILIDAD":
        return "trabajo_y_trayecto"
    if "TRAYECTO" in s:
        return "trayecto"
    if "TRABAJO" in s:
        return "trabajo"
    return None


def _limpiar(texto: str) -> str:
    return re.sub(r"\s+", " ", PAT_LLAMADA.sub("", str(texto))).strip()


def _buscar(clave: str, diccionario: dict):
    for patron, valor in diccionario.items():
        if clave.startswith(patron) or patron in clave:
            return valor
    return None


def armonizar(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega columnas estándar:
    tipo_evento, columna_std (organismo o sexo), categoria_std, es_total y,
    según el cuadro, actividad o cod_region.
    """
    out = df.copy()
    out["tipo_evento"] = out["seccion"].map(_tipo_evento)

    col_norm = out["columna"].map(lambda c: normalizar_texto(_limpiar(c)))
    out["columna_std"] = col_norm.map(lambda c: ORGANISMOS.get(c, c))
    out["categoria_std"] = out["categoria"].map(_limpiar)

    cat_norm = out["categoria_std"].map(normalizar_texto)
    out["es_total"] = cat_norm.map(_es_categoria_total) | out["columna_std"].isin(
        ["TOTAL", "TOTAL_MUTUALIDADES"]
    )

    es_actividad = out["tabla"].str.contains("actividad")
    out["actividad"] = None
    out.loc[es_actividad, "actividad"] = cat_norm[es_actividad].map(
        lambda c: _buscar(c, ACTIVIDADES)
    )
    # Algunos cuadros (todos los de 2014 y los de fallecidos de 2015) usan una
    # clasificación anterior de 8 o 9 sectores, que no es comparable con la de 17.
    antiguos = (
        out[es_actividad & cat_norm.isin(SECTORES_ANTIGUOS)][["anio", "tabla"]]
        .drop_duplicates()
        .assign(clasificacion_antigua=True)
    )
    out = out.merge(antiguos, on=["anio", "tabla"], how="left")
    out["clasificacion_antigua"] = out["clasificacion_antigua"].eq(True)
    out.loc[out["clasificacion_antigua"], "actividad"] = None
    cat_norm = out["categoria_std"].map(normalizar_texto)

    # En el cuadro de tasas por mutualidad, los organismos aparecen como filas
    # con su nombre completo.
    es_tasa_org = out["tabla"] == "tasa_accidentabilidad_organismo"
    out.loc[es_tasa_org, "categoria_std"] = cat_norm[es_tasa_org].map(
        lambda c: "TOTAL_MUTUALIDADES" if _es_categoria_total(c) else _buscar(c, NOMBRES_MUTUALIDADES)
    )

    # Las tasas de accidentabilidad se publican como proporción hasta 2023 y como
    # porcentaje desde 2024: se expresan todas en porcentaje (accidentes por cada
    # 100 trabajadores protegidos).
    es_tasa = out["tabla"].str.startswith("tasa_accidentabilidad")
    max_por_grupo = out[es_tasa].groupby(["anio", "tabla"])["valor"].transform("max")
    en_proporcion = max_por_grupo <= 1
    out.loc[en_proporcion[en_proporcion].index, "valor"] *= 100

    es_region = out["tabla"].str.contains("region")
    out["cod_region"] = pd.Series(pd.NA, index=out.index, dtype="Int64")
    out.loc[es_region, "cod_region"] = cat_norm[es_region].map(
        lambda c: _buscar(c, REGIONES)
    )
    return out


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------

def validar_totales(df: pd.DataFrame, tolerancia: float = 0.5) -> pd.DataFrame:
    """
    Compara, para cada combinación de año, tabla, tipo de evento y columna, la
    suma de las categorías con la fila de total publicada en el cuadro.

    Devuelve una fila por comparación con la diferencia absoluta. Se excluyen las
    tablas de tasas y promedios, que no son aditivas.
    """
    aditivas = df[~df["tabla"].str.startswith(("tasa", "dias_promedio"))]
    aditivas = aditivas[~aditivas["columna_std"].isin(["TOTAL", "TOTAL_MUTUALIDADES"])]
    claves = ["anio", "tabla", "tipo_evento", "columna_std"]

    cat_norm = aditivas["categoria_std"].map(normalizar_texto)
    es_total = cat_norm.map(_es_categoria_total)
    es_total_general = cat_norm.map(_es_total_general)
    suma = (
        aditivas[~es_total]
        .groupby(claves, dropna=False)["valor"].sum()
        .rename("suma_calculada")
    )
    total = (
        aditivas[es_total_general]
        .groupby(claves, dropna=False)["valor"].first()
        .rename("total_publicado")
    )
    comparacion = pd.concat([suma, total], axis=1).dropna().reset_index()
    comparacion["diferencia"] = (
        comparacion["suma_calculada"] - comparacion["total_publicado"]
    ).abs()
    comparacion["coincide"] = comparacion["diferencia"] <= tolerancia
    return comparacion