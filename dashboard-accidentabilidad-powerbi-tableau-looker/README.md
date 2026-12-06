# Dashboard de accidentabilidad laboral en Chile (2014–2025): Power BI y Tableau Public

Dashboard construido sobre las tablas de resultados del proyecto [accidentabilidad-laboral-chile-eda-sql](../accidentabilidad-laboral-chile-eda-sql/). Resume la evolución de la tasa de accidentabilidad por mutualidad y su distribución por sector económico, región y tamaño de empresa. El mismo diseño se implementó en dos herramientas.

**Ver en vivo:** [Tableau Public](https://public.tableau.com/app/profile/jorge.alvarez7866/viz/AccidentabilidadlaboralenChile2014-2025/Dashboard)

**Capturas:** [Power BI](capturas/dashboard-powerbi.png) · [Tableau Public](capturas/dashboard-tableau.png)

## Problema

Los resultados del análisis SQL quedan en tablas CSV que no son fáciles de explorar para un público no técnico. Un dashboard permite que una jefatura o un equipo de prevención vea en una sola pantalla dónde se concentra el riesgo laboral y cómo ha cambiado en el tiempo.

## Preguntas que responde

1. ¿Cómo evolucionó la tasa de accidentabilidad de cada mutualidad entre 2014 y 2025?
2. ¿Qué sectores económicos tuvieron la mayor tasa en 2025?
3. ¿Qué regiones tuvieron la mayor y la menor tasa en 2025?
4. ¿Cómo cambian la frecuencia y la gravedad de los accidentes según el tamaño de la empresa?

## Datos

| Atributo | Detalle |
|---|---|
| Fuente | Superintendencia de Seguridad Social (SUSESO), anuarios estadísticos 2014–2025 |
| Cobertura | Mutualidades de la Ley N° 16.744: ACHS, MUSEG e IST |
| Tablas usadas | `p1_evolucion_tasa`, `p2_riesgo_y_volumen_sector`, `p5_tasa_region`, `p7_tamano_empresa` (carpeta `datos/`) |
| Origen de las tablas | Consultas SQL del proyecto de accidentabilidad (`sql/consultas/`) |

## Indicadores

La tasa de accidentabilidad se define como

$$
T_a = \frac{A}{N} \times 100
$$

donde $A$ es el número de accidentes del trabajo y $N$ el número promedio de trabajadores protegidos en el período. Los días perdidos por accidente se calculan como

$$
\bar{D} = \frac{D}{A}
$$

donde $D$ es el total de días perdidos.

## Herramientas

| Herramienta | Archivo | Estado |
|---|---|---|
| Power BI Desktop | `powerbi/accidentabilidad-laboral-chile.pbix` | Terminado |
| Tableau Public | `tableau/accidentabilidad-laboral-chile.twbx` | Terminado, publicado en línea |
| Looker Studio | `looker/` | En desarrollo |

## Estructura

```
dashboard-accidentabilidad-powerbi-tableau-looker/
├── datos/        Tablas CSV de entrada
├── powerbi/      Archivo de Power BI
├── tableau/      Archivo de Tableau
├── looker/       En desarrollo
└── capturas/     Imágenes de cada dashboard
```

## Cómo abrirlo

- **Power BI:** abrir el archivo `.pbix` con Power BI Desktop (gratuito).
- **Tableau:** abrir el archivo `.twbx` con Tableau Public (gratuito), o verlo directamente en el enlace en vivo.

## Resultados clave

- La tasa del conjunto de mutualidades bajó de 4,99 % en 2014 a 3,37 % en 2025. En 2020 cayó a 2,98 %, efecto de la pandemia, y luego repuntó.
- IST tiene la tasa más alta durante todo el período (4,69 % en 2025); ACHS y MUSEG cierran 2025 en torno a 3,2–3,3 %.
- Hoteles y restaurantes es el sector con mayor tasa en 2025 (5,11 %); Minería, el menor (1,04 %).
- Valparaíso registra la tasa regional más alta en 2025 (4,77 %) y Atacama la más baja (2,23 %).
- Las empresas de 1 a 9 trabajadores tienen la menor tasa, pero sus accidentes son los más graves: 28,5 días perdidos por accidente, frente a 17,8 en las de 1.000 y más.

## Limitaciones y próximos pasos

- Las tasas oficiales excluyen al ISL, por lo que el dashboard cubre solo a las mutualidades.
- Las tablas son agregadas: no permiten filtrar por trabajador ni por empresa.
- Próximo paso: versión en Looker Studio y filtros interactivos por año y sector.

## Tecnologías

Power BI Desktop, Tableau Public, SQL (SQLite), Python (pandas).

## Autor

Jorge Álvarez Ossandón