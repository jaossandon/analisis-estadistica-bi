-- ============================================================================
-- Esquema de la base de datos de accidentabilidad laboral (SUSESO 2014-2025)
--
-- Dimensiones: organismo, actividad económica, región y tramo de tamaño.
-- Hechos: una tabla de trabajadores protegidos y una de eventos por cada
-- nivel de cruce publicado en los anuarios. Los eventos se guardan por tipo
-- (trabajo, trayecto, enfermedad profesional); los totales se calculan en las
-- vistas para no duplicar información.
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_indicadores_organismo;
DROP VIEW IF EXISTS v_indicadores_actividad;
DROP VIEW IF EXISTS v_indicadores_region;
DROP VIEW IF EXISTS v_indicadores_sexo;
DROP VIEW IF EXISTS v_indicadores_tramo;

DROP TABLE IF EXISTS tasas_publicadas;
DROP TABLE IF EXISTS eventos_tramo;
DROP TABLE IF EXISTS trabajadores_tramo;
DROP TABLE IF EXISTS eventos_sexo;
DROP TABLE IF EXISTS trabajadores_sexo;
DROP TABLE IF EXISTS eventos_region;
DROP TABLE IF EXISTS trabajadores_region;
DROP TABLE IF EXISTS eventos_actividad;
DROP TABLE IF EXISTS trabajadores_actividad;
DROP TABLE IF EXISTS eventos_organismo;
DROP TABLE IF EXISTS trabajadores_organismo;
DROP TABLE IF EXISTS dim_tramo;
DROP TABLE IF EXISTS dim_region;
DROP TABLE IF EXISTS dim_actividad;
DROP TABLE IF EXISTS dim_organismo;

-- ----------------------------------------------------------------------------
-- Dimensiones
-- ----------------------------------------------------------------------------

CREATE TABLE dim_organismo (
    organismo      TEXT PRIMARY KEY,
    nombre         TEXT NOT NULL,
    es_mutualidad  INTEGER NOT NULL CHECK (es_mutualidad IN (0, 1))
);

CREATE TABLE dim_actividad (
    actividad  TEXT PRIMARY KEY,
    orden      INTEGER NOT NULL
);

CREATE TABLE dim_region (
    cod_region       INTEGER PRIMARY KEY,
    region           TEXT NOT NULL,
    orden_norte_sur  INTEGER NOT NULL
);

CREATE TABLE dim_tramo (
    tramo  TEXT PRIMARY KEY,
    orden  INTEGER NOT NULL
);

-- ----------------------------------------------------------------------------
-- Hechos: totales por organismo
-- ----------------------------------------------------------------------------

CREATE TABLE trabajadores_organismo (
    anio          INTEGER NOT NULL,
    organismo     TEXT NOT NULL REFERENCES dim_organismo (organismo),
    trabajadores  REAL NOT NULL,
    PRIMARY KEY (anio, organismo)
);

CREATE TABLE eventos_organismo (
    anio           INTEGER NOT NULL,
    organismo      TEXT NOT NULL REFERENCES dim_organismo (organismo),
    tipo_evento    TEXT NOT NULL
                   CHECK (tipo_evento IN ('trabajo', 'trayecto', 'enfermedad_profesional')),
    accidentes     REAL,
    dias_perdidos  REAL,
    fallecidos     REAL,
    PRIMARY KEY (anio, organismo, tipo_evento)
);

-- ----------------------------------------------------------------------------
-- Hechos: por actividad económica (clasificación de 17 sectores, 2015-2025)
-- ----------------------------------------------------------------------------

CREATE TABLE trabajadores_actividad (
    anio          INTEGER NOT NULL,
    actividad     TEXT NOT NULL REFERENCES dim_actividad (actividad),
    organismo     TEXT NOT NULL REFERENCES dim_organismo (organismo),
    trabajadores  REAL NOT NULL,
    PRIMARY KEY (anio, actividad, organismo)
);

CREATE TABLE eventos_actividad (
    anio           INTEGER NOT NULL,
    actividad      TEXT NOT NULL REFERENCES dim_actividad (actividad),
    organismo      TEXT NOT NULL REFERENCES dim_organismo (organismo),
    tipo_evento    TEXT NOT NULL
                   CHECK (tipo_evento IN ('trabajo', 'trayecto', 'enfermedad_profesional')),
    accidentes     REAL,
    dias_perdidos  REAL,
    fallecidos     REAL,
    PRIMARY KEY (anio, actividad, organismo, tipo_evento)
);

-- ----------------------------------------------------------------------------
-- Hechos: por región
-- ----------------------------------------------------------------------------

CREATE TABLE trabajadores_region (
    anio          INTEGER NOT NULL,
    cod_region    INTEGER NOT NULL REFERENCES dim_region (cod_region),
    organismo     TEXT NOT NULL REFERENCES dim_organismo (organismo),
    trabajadores  REAL NOT NULL,
    PRIMARY KEY (anio, cod_region, organismo)
);

CREATE TABLE eventos_region (
    anio           INTEGER NOT NULL,
    cod_region     INTEGER NOT NULL REFERENCES dim_region (cod_region),
    organismo      TEXT NOT NULL REFERENCES dim_organismo (organismo),
    tipo_evento    TEXT NOT NULL
                   CHECK (tipo_evento IN ('trabajo', 'trayecto', 'enfermedad_profesional')),
    accidentes     REAL,
    dias_perdidos  REAL,
    fallecidos     REAL,
    PRIMARY KEY (anio, cod_region, organismo, tipo_evento)
);

-- ----------------------------------------------------------------------------
-- Hechos: por sexo
-- ----------------------------------------------------------------------------

CREATE TABLE trabajadores_sexo (
    anio          INTEGER NOT NULL,
    sexo          TEXT NOT NULL CHECK (sexo IN ('HOMBRES', 'MUJERES', 'NO_INFORMADO')),
    organismo     TEXT NOT NULL REFERENCES dim_organismo (organismo),
    trabajadores  REAL NOT NULL,
    PRIMARY KEY (anio, sexo, organismo)
);

CREATE TABLE eventos_sexo (
    anio         INTEGER NOT NULL,
    sexo         TEXT NOT NULL CHECK (sexo IN ('HOMBRES', 'MUJERES', 'NO_INFORMADO')),
    organismo    TEXT NOT NULL REFERENCES dim_organismo (organismo),
    tipo_evento  TEXT NOT NULL
                 CHECK (tipo_evento IN ('trabajo', 'trayecto', 'enfermedad_profesional')),
    accidentes   REAL,
    PRIMARY KEY (anio, sexo, organismo, tipo_evento)
);

-- ----------------------------------------------------------------------------
-- Hechos: por tramo de tamaño de empresa (tramos armonizados)
-- ----------------------------------------------------------------------------

CREATE TABLE trabajadores_tramo (
    anio          INTEGER NOT NULL,
    tramo         TEXT NOT NULL REFERENCES dim_tramo (tramo),
    organismo     TEXT NOT NULL REFERENCES dim_organismo (organismo),
    trabajadores  REAL NOT NULL,
    PRIMARY KEY (anio, tramo, organismo)
);

CREATE TABLE eventos_tramo (
    anio           INTEGER NOT NULL,
    tramo          TEXT NOT NULL REFERENCES dim_tramo (tramo),
    organismo      TEXT NOT NULL REFERENCES dim_organismo (organismo),
    tipo_evento    TEXT NOT NULL
                   CHECK (tipo_evento IN ('trabajo', 'trayecto', 'enfermedad_profesional')),
    accidentes     REAL,
    dias_perdidos  REAL,
    PRIMARY KEY (anio, tramo, organismo, tipo_evento)
);

-- ----------------------------------------------------------------------------
-- Tasas oficiales publicadas por SUSESO (en porcentaje)
-- ----------------------------------------------------------------------------

CREATE TABLE tasas_publicadas (
    anio         INTEGER NOT NULL,
    organismo    TEXT NOT NULL REFERENCES dim_organismo (organismo),
    tipo_evento  TEXT NOT NULL
                 CHECK (tipo_evento IN ('trabajo', 'trayecto', 'trabajo_y_trayecto')),
    tasa         REAL NOT NULL,
    PRIMARY KEY (anio, organismo, tipo_evento)
);
