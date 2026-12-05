WITH sectores AS (
    SELECT
        actividad,
        accidentes,
        trabajadores,
        tasa_accidentabilidad
    FROM v_indicadores_actividad
    WHERE anio = 2025
      AND actividad NOT IN ('Sin información', 'Organismos extraterritoriales')
      AND trabajadores IS NOT NULL
)
SELECT
    actividad,
    tasa_accidentabilidad,
    RANK() OVER (ORDER BY tasa_accidentabilidad DESC) AS rank_tasa,
    accidentes,
    RANK() OVER (ORDER BY accidentes DESC)            AS rank_volumen,
    100.0 * accidentes / SUM(accidentes) OVER ()      AS pct_accidentes,
    100.0 * trabajadores / SUM(trabajadores) OVER ()  AS pct_trabajadores
FROM sectores
ORDER BY tasa_accidentabilidad DESC;
