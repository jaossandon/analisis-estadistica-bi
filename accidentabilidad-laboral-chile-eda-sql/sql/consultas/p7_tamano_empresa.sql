SELECT
    tramo,
    100.0 * SUM(accidentes) / SUM(trabajadores) AS tasa_accidentabilidad,
    SUM(dias_perdidos) / SUM(accidentes)        AS dias_promedio,
    MAX(CASE WHEN anio = 2025 THEN tasa_accidentabilidad END) AS tasa_2025,
    MAX(CASE WHEN anio = 2025 THEN dias_promedio END)         AS dias_promedio_2025
FROM v_indicadores_tramo
WHERE anio BETWEEN 2015 AND 2025
  AND trabajadores IS NOT NULL
  AND accidentes IS NOT NULL
  AND tramo NOT IN ('Independientes', 'Sin información')
GROUP BY tramo, orden
ORDER BY orden;
