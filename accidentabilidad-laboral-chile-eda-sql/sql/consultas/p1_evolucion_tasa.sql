SELECT
    anio,
    organismo,
    tasa_accidentabilidad,
    tasa_accidentabilidad
        - LAG(tasa_accidentabilidad) OVER (PARTITION BY organismo ORDER BY anio) AS variacion_pp
FROM v_indicadores_organismo
ORDER BY organismo, anio;
