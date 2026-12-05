-- ============================================================================
-- Vistas de indicadores
--
-- Todas las vistas consideran solo las mutualidades (ACHS, MUSEG e IST), igual
-- que las tasas oficiales de SUSESO. Los indicadores se calculan sobre los
-- accidentes del trabajo y de trayecto:
--
--   tasa_accidentabilidad = accidentes / trabajadores * 100
--   dias_promedio         = dias perdidos / accidentes
--   tasa_mortalidad       = fallecidos / trabajadores * 100 000
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Indicadores por mutualidad y total de las mutualidades
-- ----------------------------------------------------------------------------
CREATE VIEW v_indicadores_organismo AS
WITH eventos AS (
    SELECT
        e.anio,
        e.organismo,
        SUM(CASE WHEN e.tipo_evento = 'trabajo' THEN e.accidentes END)  AS accidentes_trabajo,
        SUM(CASE WHEN e.tipo_evento = 'trayecto' THEN e.accidentes END) AS accidentes_trayecto,
        SUM(CASE WHEN e.tipo_evento = 'enfermedad_profesional' THEN e.accidentes END) AS enfermedades,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.dias_perdidos END) AS dias_perdidos,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.fallecidos END)    AS fallecidos
    FROM eventos_organismo AS e
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY e.anio, e.organismo
),
por_organismo AS (
    SELECT ev.*, t.trabajadores
    FROM eventos AS ev
    JOIN trabajadores_organismo AS t USING (anio, organismo)
),
con_total AS (
    SELECT * FROM por_organismo
    UNION ALL
    SELECT
        anio,
        'TOTAL_MUTUALIDADES',
        SUM(accidentes_trabajo),
        SUM(accidentes_trayecto),
        SUM(enfermedades),
        SUM(dias_perdidos),
        SUM(fallecidos),
        SUM(trabajadores)
    FROM por_organismo
    GROUP BY anio
)
SELECT
    anio,
    organismo,
    trabajadores,
    accidentes_trabajo,
    accidentes_trayecto,
    accidentes_trabajo + accidentes_trayecto                          AS accidentes,
    enfermedades,
    dias_perdidos,
    fallecidos,
    100.0 * (accidentes_trabajo + accidentes_trayecto) / trabajadores AS tasa_accidentabilidad,
    100.0 * accidentes_trabajo / trabajadores                         AS tasa_trabajo,
    dias_perdidos / (accidentes_trabajo + accidentes_trayecto)        AS dias_promedio,
    100000.0 * fallecidos / trabajadores                              AS tasa_mortalidad
FROM con_total;

-- ----------------------------------------------------------------------------
-- Indicadores por actividad económica (2015-2025)
-- ----------------------------------------------------------------------------
CREATE VIEW v_indicadores_actividad AS
WITH eventos AS (
    SELECT
        e.anio,
        e.actividad,
        SUM(CASE WHEN e.tipo_evento = 'trabajo' THEN e.accidentes END)  AS accidentes_trabajo,
        SUM(CASE WHEN e.tipo_evento = 'trayecto' THEN e.accidentes END) AS accidentes_trayecto,
        SUM(CASE WHEN e.tipo_evento = 'enfermedad_profesional' THEN e.accidentes END) AS enfermedades,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.dias_perdidos END) AS dias_perdidos,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.fallecidos END)    AS fallecidos
    FROM eventos_actividad AS e
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY e.anio, e.actividad
),
trabajadores AS (
    SELECT t.anio, t.actividad, SUM(t.trabajadores) AS trabajadores
    FROM trabajadores_actividad AS t
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY t.anio, t.actividad
),
claves AS (
    SELECT anio, actividad FROM eventos
    UNION
    SELECT anio, actividad FROM trabajadores
)
SELECT
    c.anio,
    c.actividad,
    t.trabajadores,
    ev.accidentes_trabajo,
    ev.accidentes_trayecto,
    ev.accidentes_trabajo + ev.accidentes_trayecto                            AS accidentes,
    ev.enfermedades,
    ev.dias_perdidos,
    ev.fallecidos,
    100.0 * (ev.accidentes_trabajo + ev.accidentes_trayecto) / t.trabajadores AS tasa_accidentabilidad,
    100.0 * ev.accidentes_trabajo / t.trabajadores                            AS tasa_trabajo,
    ev.dias_perdidos / (ev.accidentes_trabajo + ev.accidentes_trayecto)       AS dias_promedio,
    100000.0 * ev.fallecidos / t.trabajadores                                 AS tasa_mortalidad
FROM claves AS c
LEFT JOIN eventos AS ev ON ev.anio = c.anio AND ev.actividad = c.actividad
LEFT JOIN trabajadores AS t ON t.anio = c.anio AND t.actividad = c.actividad;

-- ----------------------------------------------------------------------------
-- Indicadores por región
-- ----------------------------------------------------------------------------
CREATE VIEW v_indicadores_region AS
WITH eventos AS (
    SELECT
        e.anio,
        e.cod_region,
        SUM(CASE WHEN e.tipo_evento = 'trabajo' THEN e.accidentes END)  AS accidentes_trabajo,
        SUM(CASE WHEN e.tipo_evento = 'trayecto' THEN e.accidentes END) AS accidentes_trayecto,
        SUM(CASE WHEN e.tipo_evento = 'enfermedad_profesional' THEN e.accidentes END) AS enfermedades,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.dias_perdidos END) AS dias_perdidos,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.fallecidos END)    AS fallecidos
    FROM eventos_region AS e
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY e.anio, e.cod_region
),
trabajadores AS (
    SELECT t.anio, t.cod_region, SUM(t.trabajadores) AS trabajadores
    FROM trabajadores_region AS t
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY t.anio, t.cod_region
),
claves AS (
    SELECT anio, cod_region FROM eventos
    UNION
    SELECT anio, cod_region FROM trabajadores
)
SELECT
    c.anio,
    c.cod_region,
    r.region,
    r.orden_norte_sur,
    t.trabajadores,
    ev.accidentes_trabajo,
    ev.accidentes_trayecto,
    ev.accidentes_trabajo + ev.accidentes_trayecto                            AS accidentes,
    ev.enfermedades,
    ev.dias_perdidos,
    ev.fallecidos,
    100.0 * (ev.accidentes_trabajo + ev.accidentes_trayecto) / t.trabajadores AS tasa_accidentabilidad,
    100.0 * ev.accidentes_trabajo / t.trabajadores                            AS tasa_trabajo,
    ev.dias_perdidos / (ev.accidentes_trabajo + ev.accidentes_trayecto)       AS dias_promedio,
    100000.0 * ev.fallecidos / t.trabajadores                                 AS tasa_mortalidad
FROM claves AS c
JOIN dim_region AS r ON r.cod_region = c.cod_region
LEFT JOIN eventos AS ev ON ev.anio = c.anio AND ev.cod_region = c.cod_region
LEFT JOIN trabajadores AS t ON t.anio = c.anio AND t.cod_region = c.cod_region;

-- ----------------------------------------------------------------------------
-- Indicadores por sexo
-- ----------------------------------------------------------------------------
CREATE VIEW v_indicadores_sexo AS
WITH eventos AS (
    SELECT
        e.anio,
        e.sexo,
        SUM(CASE WHEN e.tipo_evento = 'trabajo' THEN e.accidentes END)  AS accidentes_trabajo,
        SUM(CASE WHEN e.tipo_evento = 'trayecto' THEN e.accidentes END) AS accidentes_trayecto,
        SUM(CASE WHEN e.tipo_evento = 'enfermedad_profesional' THEN e.accidentes END) AS enfermedades
    FROM eventos_sexo AS e
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY e.anio, e.sexo
),
trabajadores AS (
    SELECT t.anio, t.sexo, SUM(t.trabajadores) AS trabajadores
    FROM trabajadores_sexo AS t
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY t.anio, t.sexo
),
claves AS (
    SELECT anio, sexo FROM eventos
    UNION
    SELECT anio, sexo FROM trabajadores
)
SELECT
    c.anio,
    c.sexo,
    t.trabajadores,
    ev.accidentes_trabajo,
    ev.accidentes_trayecto,
    ev.accidentes_trabajo + ev.accidentes_trayecto                            AS accidentes,
    ev.enfermedades,
    100.0 * (ev.accidentes_trabajo + ev.accidentes_trayecto) / t.trabajadores AS tasa_accidentabilidad,
    100.0 * ev.accidentes_trabajo / t.trabajadores                            AS tasa_trabajo,
    100.0 * ev.accidentes_trayecto / t.trabajadores                           AS tasa_trayecto,
    100000.0 * ev.enfermedades / t.trabajadores                               AS tasa_enfermedades
FROM claves AS c
LEFT JOIN eventos AS ev ON ev.anio = c.anio AND ev.sexo = c.sexo
LEFT JOIN trabajadores AS t ON t.anio = c.anio AND t.sexo = c.sexo;

-- ----------------------------------------------------------------------------
-- Indicadores por tramo de tamaño de empresa
-- ----------------------------------------------------------------------------
CREATE VIEW v_indicadores_tramo AS
WITH eventos AS (
    SELECT
        e.anio,
        e.tramo,
        SUM(CASE WHEN e.tipo_evento = 'trabajo' THEN e.accidentes END)  AS accidentes_trabajo,
        SUM(CASE WHEN e.tipo_evento = 'trayecto' THEN e.accidentes END) AS accidentes_trayecto,
        SUM(CASE WHEN e.tipo_evento IN ('trabajo', 'trayecto') THEN e.dias_perdidos END) AS dias_perdidos
    FROM eventos_tramo AS e
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY e.anio, e.tramo
),
trabajadores AS (
    SELECT t.anio, t.tramo, SUM(t.trabajadores) AS trabajadores
    FROM trabajadores_tramo AS t
    JOIN dim_organismo AS o USING (organismo)
    WHERE o.es_mutualidad = 1
    GROUP BY t.anio, t.tramo
),
claves AS (
    SELECT anio, tramo FROM eventos
    UNION
    SELECT anio, tramo FROM trabajadores
)
SELECT
    c.anio,
    c.tramo,
    d.orden,
    t.trabajadores,
    ev.accidentes_trabajo,
    ev.accidentes_trayecto,
    ev.accidentes_trabajo + ev.accidentes_trayecto                            AS accidentes,
    ev.dias_perdidos,
    100.0 * (ev.accidentes_trabajo + ev.accidentes_trayecto) / t.trabajadores AS tasa_accidentabilidad,
    100.0 * ev.accidentes_trabajo / t.trabajadores                            AS tasa_trabajo,
    ev.dias_perdidos / (ev.accidentes_trabajo + ev.accidentes_trayecto)       AS dias_promedio
FROM claves AS c
JOIN dim_tramo AS d ON d.tramo = c.tramo
LEFT JOIN eventos AS ev ON ev.anio = c.anio AND ev.tramo = c.tramo
LEFT JOIN trabajadores AS t ON t.anio = c.anio AND t.tramo = c.tramo;