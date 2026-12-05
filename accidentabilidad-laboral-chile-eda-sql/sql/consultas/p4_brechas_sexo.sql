SELECT
    anio,
    MAX(CASE WHEN sexo = 'HOMBRES' THEN tasa_trabajo END)      AS trabajo_h,
    MAX(CASE WHEN sexo = 'MUJERES' THEN tasa_trabajo END)      AS trabajo_m,
    MAX(CASE WHEN sexo = 'HOMBRES' THEN tasa_trayecto END)     AS trayecto_h,
    MAX(CASE WHEN sexo = 'MUJERES' THEN tasa_trayecto END)     AS trayecto_m,
    MAX(CASE WHEN sexo = 'HOMBRES' THEN tasa_enfermedades END) AS enfermedades_h,
    MAX(CASE WHEN sexo = 'MUJERES' THEN tasa_enfermedades END) AS enfermedades_m,
    MAX(CASE WHEN sexo = 'MUJERES' THEN tasa_trabajo END)
        / MAX(CASE WHEN sexo = 'HOMBRES' THEN tasa_trabajo END)      AS razon_trabajo,
    MAX(CASE WHEN sexo = 'MUJERES' THEN tasa_trayecto END)
        / MAX(CASE WHEN sexo = 'HOMBRES' THEN tasa_trayecto END)     AS razon_trayecto,
    MAX(CASE WHEN sexo = 'MUJERES' THEN tasa_enfermedades END)
        / MAX(CASE WHEN sexo = 'HOMBRES' THEN tasa_enfermedades END) AS razon_enfermedades
FROM v_indicadores_sexo
WHERE sexo IN ('HOMBRES', 'MUJERES')
GROUP BY anio
ORDER BY anio;
