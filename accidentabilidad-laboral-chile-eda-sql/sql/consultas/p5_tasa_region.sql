WITH nacional AS (
    SELECT anio, tasa_accidentabilidad AS tasa_nacional
    FROM v_indicadores_organismo
    WHERE organismo = 'TOTAL_MUTUALIDADES'
),
regiones AS (
    SELECT
        r.anio,
        r.region,
        r.orden_norte_sur,
        r.tasa_accidentabilidad,
        r.tasa_accidentabilidad / n.tasa_nacional AS razon_nacional
    FROM v_indicadores_region AS r
    JOIN nacional AS n USING (anio)
)
SELECT
    a.region,
    a.tasa_accidentabilidad                             AS tasa_2025,
    RANK() OVER (ORDER BY a.tasa_accidentabilidad DESC) AS rank_2025,
    a.razon_nacional                                    AS razon_nacional_2025,
    b.tasa_accidentabilidad                             AS tasa_2019,
    a.tasa_accidentabilidad - b.tasa_accidentabilidad   AS cambio_2019_2025_pp
FROM regiones AS a
JOIN regiones AS b
  ON b.region = a.region
 AND b.anio = 2019
WHERE a.anio = 2025
ORDER BY a.orden_norte_sur;
