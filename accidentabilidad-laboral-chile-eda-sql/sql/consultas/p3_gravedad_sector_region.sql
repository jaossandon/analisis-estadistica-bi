WITH sector AS (
    SELECT
        'actividad' AS dimension,
        actividad   AS grupo,
        SUM(dias_perdidos) / SUM(accidentes)           AS dias_promedio,
        100000.0 * SUM(fallecidos) / SUM(trabajadores) AS tasa_mortalidad
    FROM v_indicadores_actividad
    WHERE anio BETWEEN 2023 AND 2025
      AND actividad NOT IN ('Sin información', 'Organismos extraterritoriales')
      AND trabajadores IS NOT NULL
    GROUP BY actividad
),
region AS (
    SELECT
        'region' AS dimension,
        region   AS grupo,
        SUM(dias_perdidos) / SUM(accidentes)           AS dias_promedio,
        100000.0 * SUM(fallecidos) / SUM(trabajadores) AS tasa_mortalidad
    FROM v_indicadores_region
    WHERE anio BETWEEN 2023 AND 2025
    GROUP BY region
),
grupos AS (
    SELECT * FROM sector
    UNION ALL
    SELECT * FROM region
)
SELECT
    dimension,
    grupo,
    dias_promedio,
    RANK() OVER (PARTITION BY dimension ORDER BY dias_promedio DESC)   AS rank_dias,
    tasa_mortalidad,
    RANK() OVER (PARTITION BY dimension ORDER BY tasa_mortalidad DESC) AS rank_mortalidad
FROM grupos
ORDER BY dimension, tasa_mortalidad DESC;
