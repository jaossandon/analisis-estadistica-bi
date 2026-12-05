# Plan: accidentabilidad-laboral-chile-eda-sql

## Tema
Análisis exploratorio y base de datos SQL de la accidentabilidad laboral en Chile
(Ley N° 16.744), 2014–2025, por sector económico, región, sexo, tamaño de empresa
y organismo administrador (ACHS, MUSEG, IST, ISL), con análisis territorial en mapas.

## Problema
Las estadísticas oficiales se publican como anuarios en Excel: un archivo por año,
con decenas de cuadros cruzados cuya numeración cambia entre años. Esto impide
analizar tendencias y comparar sectores, regiones u organismos. El proyecto construye
una base de datos limpia y consultable, y la usa para identificar dónde se concentran
el riesgo y la gravedad de los accidentes.

## Objetivo
1. Extraer, normalizar y validar los cuadros del Capítulo I de 12 anuarios.
2. Cargarlos en una base SQLite con un esquema relacional documentado.
3. Responder las preguntas de análisis con consultas SQL, visualizaciones en Seaborn
   y mapas coropléticos regionales.
4. Resumir hallazgos accionables para la prevención.

## Datos
- Fuente: Superintendencia de Seguridad Social (SUSESO), "Estadísticas de la
  Seguridad Social" 2014–2025, un archivo .xlsx por año.
  Ejemplo 2025: https://www.suseso.gob.cl/608/articles-781783_archivo_01.xlsx
- Índice de anuarios: Observatorio SST, sección "Información adicional de interés".
- Cuadros a usar (se ubican por título, no por número):
  - Trabajadores protegidos por actividad económica, región y organismo administrador.
  - Accidentes del trabajo, de trayecto y enfermedades profesionales por actividad,
    región, sexo, tamaño de empresa y organismo administrador.
  - Tasas de accidentabilidad por actividad económica y mutualidad.
  - Días perdidos y días perdidos promedio por accidente.
  - Fallecidos y tasa de mortalidad (por cada 100.000 personas trabajadoras protegidas).
- Cartografía: división regional oficial de Chile (shapefile), Biblioteca del Congreso
  Nacional (BCN), con código de región para unir con los datos de SUSESO.
  https://www.bcn.cl/obtienearchivo?id=repositorio/10221/10398/2/Regiones.zip
- Notas: las tasas oficiales excluyen al ISL por subnotificación. La clasificación de
  actividad económica puede cambiar entre años; se armonizará y se documentará.

## Preguntas de análisis
1. ¿Cómo evolucionó la tasa de accidentabilidad entre 2014 y 2025, a nivel nacional
   y por mutualidad, y qué efecto tuvo la pandemia de 2020?
2. ¿Qué sectores tienen la mayor tasa de accidentes y cuáles concentran el mayor
   volumen? (riesgo relativo frente a carga absoluta)
3. ¿Dónde son más graves los accidentes? Días perdidos por accidente y tasa de
   mortalidad por sector y región.
4. ¿Qué brechas hay por sexo en accidentes del trabajo, de trayecto y en
   enfermedades profesionales?
5. ¿Cómo se distribuye territorialmente la accidentabilidad? Tasa, gravedad y
   mortalidad por región, normalizadas por trabajadores protegidos, en mapas
   coropléticos y su evolución en el tiempo.
6. ¿Cómo se compara la ACHS con MUSEG e IST, sector por sector?
7. ¿Influye el tamaño de la empresa en la frecuencia y la gravedad?

## Metodología
- Extracción en Python (pandas + openpyxl): búsqueda de cada cuadro por título,
  lectura del bloque, conversión a formato largo (tidy) y validación de totales
  contra las filas "TOTAL" de cada cuadro.
- Base SQLite: tablas de dimensiones (año, actividad, región, organismo, sexo,
  tamaño) y tablas de hechos por nivel de cruce. Vistas para tasas e indicadores.
- SQL: CTE, JOIN, agregaciones, funciones de ventana (LAG para variación anual,
  RANK por año) y vistas reutilizables.
- Indicadores:
  - Tasa de accidentabilidad: $T = \frac{\text{accidentes}}{\text{trabajadores protegidos}} \times 100$
  - Días perdidos promedio: $\bar{d} = \frac{\text{días perdidos}}{\text{accidentes}}$
  - Tasa de mortalidad: $M = \frac{\text{fallecidos}}{\text{trabajadores protegidos}} \times 10^{5}$
- Visualización en Seaborn con un estilo propio y consistente: series de tiempo,
  mapas de calor sector × año, gráfico de dispersión tasa frente a gravedad
  (tamaño = trabajadores), comparaciones por sexo y paneles por región (FacetGrid).
- Análisis territorial con GeoPandas: unión de indicadores regionales con la
  cartografía BCN por código de región, geometrías simplificadas para graficar y
  mapas coropléticos con la misma paleta del resto de las figuras (un mapa por
  indicador y paneles por año).

## Estructura del repositorio
accidentabilidad-laboral-chile-eda-sql/
├── data/
│   ├── raw/            # anuarios .xlsx y shapefile regional (no se versionan)
│   └── processed/      # tablas tidy en .csv
├── db/                 # accidentabilidad.sqlite (regenerable, no se versiona)
├── sql/
│   ├── schema.sql      # definición de tablas
│   ├── vistas.sql      # vistas de tasas e indicadores
│   └── consultas/      # una consulta .sql por pregunta
├── src/
│   ├── descarga.py     # descarga de anuarios y cartografía
│   ├── extraccion.py   # lectura de cuadros por título y paso a formato largo
│   ├── carga_db.py     # creación y carga de la base SQLite
│   ├── graficos.py     # estilo Seaborn y funciones de gráficos
│   └── mapas.py        # unión con cartografía y mapas coropléticos
├── notebooks/
│   ├── 01_extraccion_y_validacion.ipynb
│   ├── 02_base_de_datos_y_consultas_sql.ipynb
│   └── 03_analisis_exploratorio.ipynb
├── figuras/
├── resultados/
├── plan.md
├── README.md
├── requirements.txt
└── .gitignore

## Tecnologías
Python 3.11, pandas, openpyxl, SQLite (sqlite3), SQL, Seaborn, Matplotlib,
GeoPandas, Jupyter en VS Code.

## Limitaciones conocidas
- SUSESO publica la accidentabilidad hasta nivel regional; no existe información
  pública por comuna. El análisis comunal queda como próximo paso, sujeto a que
  se publiquen datos a esa escala.
- Las tasas oficiales no incluyen al ISL.

## Resultado esperado
Una base de datos reproducible de accidentabilidad laboral 2014–2025, un conjunto de
consultas SQL documentadas y un EDA visual con mapas regionales que identifica
sectores, regiones y grupos prioritarios para la prevención. Esta base alimenta los
repos de modelo predictivo, forecasting y evaluación de impacto.