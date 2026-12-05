WITH por_organismo AS (
    SELECT
        e.actividad,
        e.organismo,
        SUM(e.accidentes) AS accidentes,
        t.trabajadores
    FROM eventos_actividad AS e
    JOIN trabajadores_actividad AS t
      ON t.anio = e.anio AND t.actividad = e.actividad AND t.organismo = e.organismo
    WHERE e.anio = 2025
      AND e.organismo IN ('ACHS', 'MUSEG', 'IST')
      AND e.tipo_evento IN ('trabajo', 'trayecto')
      AND e.actividad NOT IN ('Sin información', 'Organismos extraterritoriales')
    GROUP BY e.actividad, e.organismo, t.trabajadores
),
tasas AS (
    SELECT
        actividad,
        MAX(CASE WHEN organismo = 'ACHS'  THEN 100.0 * accidentes / trabajadores END) AS achs,
        MAX(CASE WHEN organismo = 'MUSEG' THEN 100.0 * accidentes / trabajadores END) AS museg,
        MAX(CASE WHEN organismo = 'IST'   THEN 100.0 * accidentes / trabajadores END) AS ist,
        100.0 * SUM(CASE WHEN organismo <> 'ACHS' THEN accidentes END)
              / SUM(CASE WHEN organismo <> 'ACHS' THEN trabajadores END)               AS otras,
        100.0 * SUM(CASE WHEN organismo = 'ACHS' THEN trabajadores END)
              / SUM(trabajadores)                                                       AS pct_trabajadores_achs
    FROM por_organismo
    GROUP BY actividad
)
SELECT
    actividad,
    achs,
    museg,
    ist,
    achs - otras AS diferencia_achs_pp,
    pct_trabajadores_achs
FROM tasas
ORDER BY diferencia_achs_pp;
