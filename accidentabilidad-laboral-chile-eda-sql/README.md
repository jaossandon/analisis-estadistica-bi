# Accidentabilidad laboral en Chile: base de datos SQL y análisis exploratorio (2014–2025)

Base de datos relacional y análisis exploratorio de los accidentes del trabajo, de trayecto y enfermedades profesionales cubiertos por el seguro de la Ley N° 16.744, construida a partir de los anuarios estadísticos de la Superintendencia de Seguridad Social (SUSESO), con análisis territorial en mapas regionales.

## Problema

Las estadísticas oficiales de accidentabilidad laboral se publican como anuarios en Excel: un archivo por año, con decenas de cuadros cruzados cuya numeración cambia entre ediciones. Este formato dificulta analizar tendencias de largo plazo y comparar sectores económicos, regiones u organismos administradores.

Este proyecto transforma doce anuarios (2014–2025) en una base de datos limpia, validada y consultable con SQL, y la utiliza para identificar dónde se concentran la frecuencia y la gravedad de los accidentes laborales.

## Preguntas de análisis

1. ¿Cómo evolucionó la tasa de accidentabilidad entre 2014 y 2025, a nivel nacional y por mutualidad, y qué efecto tuvo la pandemia de 2020?
2. ¿Qué sectores tienen la mayor tasa de accidentes y cuáles concentran el mayor volumen?
3. ¿Dónde son más graves los accidentes, medidos por días perdidos por accidente y tasa de mortalidad?
4. ¿Qué brechas existen por sexo en accidentes del trabajo, de trayecto y enfermedades profesionales?
5. ¿Cómo se distribuye territorialmente la accidentabilidad entre regiones, normalizada por trabajadores protegidos, y cómo ha cambiado en el tiempo?
6. ¿Cómo se compara la ACHS con MUSEG e IST, sector por sector?
7. ¿Influye el tamaño de la empresa en la frecuencia y la gravedad de los accidentes?

## Datos

| Atributo | Detalle |
|---|---|
| Fuente | Superintendencia de Seguridad Social (SUSESO) |
| Publicación | Estadísticas de la Seguridad Social, ediciones 2014 a 2025 |
| Formato | Un archivo `.xlsx` por año |
| Cobertura | Capítulo I: Régimen de Accidentes del Trabajo y Enfermedades Profesionales |
| Desagregaciones | Actividad económica, región, sexo, tamaño de empresa y organismo administrador (ACHS, MUSEG, IST, ISL) |
| Cartografía | División regional oficial de Chile (shapefile), Biblioteca del Congreso Nacional (BCN) |

Los archivos originales no se incluyen en el repositorio; se descargan con `src/descarga.py`.

Consideraciones:

- Las tasas oficiales de accidentabilidad excluyen al ISL debido a la subnotificación de sus denuncias.
- La clasificación de actividad económica puede cambiar entre ediciones; la armonización aplicada se documenta en el notebook de extracción.
- SUSESO publica la información hasta nivel regional; no existen datos públicos de accidentabilidad por comuna.

## Metodología

1. **Extracción**: cada cuadro se localiza por su título (no por su número), se lee su bloque de datos y se convierte a formato largo (tidy).
2. **Validación**: se verifican nulos, tipos y duplicados, y se comparan los totales calculados con las filas de total publicadas en cada cuadro.
3. **Base de datos**: los datos se cargan en SQLite con tablas de dimensiones (año, actividad económica, región, organismo administrador, sexo, tamaño de empresa) y tablas de hechos por nivel de desagregación.
4. **Consultas SQL**: CTE, JOIN, agregaciones, funciones de ventana (`LAG`, `RANK`) y vistas reutilizables. Una consulta por pregunta de análisis.
5. **Análisis exploratorio**: visualizaciones en Seaborn con un estilo gráfico unificado.
6. **Análisis territorial**: unión de los indicadores regionales con la cartografía BCN con GeoPandas, a través del código de región, y mapas coropléticos de la tasa de accidentabilidad 2025, su cambio desde 2019 y la mortalidad 2023–2025.

Indicadores principales, para un grupo $g$ (sector, región, sexo, tamaño u organismo) en un período dado:

$$
T_g = \frac{A_g}{N_g} \times 100
\qquad\qquad
\bar{d}_g = \frac{D_g}{A_g}
\qquad\qquad
M_g = \frac{F_g}{N_g} \times 100\,000
$$

donde $A_g$ es el número de accidentes del trabajo y de trayecto, $N_g$ el promedio anual de trabajadores protegidos, $D_g$ los días perdidos y $F_g$ los fallecidos. $T_g$ es la tasa de accidentabilidad (%), $\bar{d}_g$ los días perdidos por accidente y $M_g$ la tasa de mortalidad por cada $100\,000$ trabajadores.

## Estructura del repositorio

```text
accidentabilidad-laboral-chile-eda-sql/
├── data/
│   ├── raw/            # anuarios .xlsx y shapefile regional (no se versionan)
│   └── processed/      # tablas en formato largo (.csv)
├── db/                 # base SQLite (regenerable, no se versiona)
├── sql/
│   ├── schema.sql      # definición de tablas
│   ├── vistas.sql      # vistas de tasas e indicadores
│   └── consultas/      # una consulta por pregunta de análisis
├── src/
│   ├── descarga.py     # descarga de anuarios y cartografía
│   ├── extraccion.py   # lectura de cuadros por título y paso a formato largo
│   ├── carga_db.py     # creación y carga de la base SQLite
│   ├── graficos.py     # estilo Seaborn y funciones de gráficos
│   └── mapas.py        # unión con cartografía y mapas coropléticos
├── notebooks/
│   ├── 01_extraccion_y_validacion.ipynb
│   ├── 02_base_de_datos_y_consultas_sql.ipynb
│   └── 03_visualizacion_y_mapas.ipynb
├── figuras/
├── resultados/
├── plan.md
├── README.md
├── requirements.txt
└── .gitignore
```

## Cómo reproducir

Requisitos: Python 3.11 y Git.

```bash
git clone https://github.com/jaossandon/accidentabilidad-laboral-chile-eda-sql.git
cd accidentabilidad-laboral-chile-eda-sql
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Luego ejecutar los notebooks en orden:

1. `notebooks/01_extraccion_y_validacion.ipynb`
2. `notebooks/02_base_de_datos_y_consultas_sql.ipynb`
3. `notebooks/03_visualizacion_y_mapas.ipynb`

En Linux o macOS, el entorno se activa con `source .venv/bin/activate`.

## Resultados clave

**Datos y base de datos**

- Se extrajeron 17 cuadros de 12 anuarios, con 30.213 registros en formato largo. El 99,78 % de los bloques (1.385 de 1.388) cuadra con los totales publicados, y se reproducen 47 de las 48 tasas oficiales por mutualidad.
- La base SQLite tiene 15 tablas y 6.663 filas. Sus vistas reproducen exactamente las 36 tasas publicadas de las mutualidades entre 2014 y 2025.

**Evolución.** La tasa de accidentabilidad de las mutualidades bajó de 4,99 % en 2014 a 3,37 % en 2025 ($-1{,}62$ pp, $-32{,}5$ %). La pandemia la redujo 26,6 % en 2020; tras un repunte hasta 2022, en 2025 quedó 0,69 pp bajo el nivel de 2019. IST tiene la tasa más alta en todo el período, y en 2025 MUSEG (3,20 %) quedó bajo la ACHS (3,29 %).

![Evolución de la tasa de accidentabilidad](figuras/03_evolucion_tasa.png)

**Sectores.** Hoteles y restaurantes tiene la mayor tasa en 2025 (5,11 %), mientras que comercio, inmobiliarias y construcción concentran el 38,79 % de los accidentes. Industria manufacturera es el único sector entre los cuatro primeros en tasa y en volumen.

![Riesgo y volumen por sector](figuras/03_riesgo_volumen_sector.png)

**Gravedad.** Frecuencia y gravedad no coinciden. En 2023–2025, transporte y comunicaciones tiene la mayor mortalidad (11,10 por cada $100\,000$ trabajadores) y servicios sociales y salud la menor (0,69). Minería tiene la menor tasa de accidentes (1,04 %), pero accidentes largos (33,4 días) y mortales (8,98).

![Gravedad por sector](figuras/03_gravedad_sector.png)

**Brechas por sexo.** Las mujeres tienen menos accidentes del trabajo que los hombres (razón 0,83 en 2025), pero más accidentes de trayecto (1,48) y más enfermedades profesionales reconocidas (2,80).

![Brechas por sexo](figuras/03_brechas_sexo.png)

**Territorio.** En 2025 Valparaíso tiene la mayor tasa (4,77 %, 1,41 veces la nacional), seguida por las regiones del sur; Atacama tiene la menor (2,23 %). Todas las regiones bajaron su tasa desde 2019. Atacama, en cambio, tiene la mayor mortalidad (16,57 por cada $100\,000$ trabajadores en 2023–2025).

![Mapas regionales](figuras/03_mapas_regionales.png)

**ACHS frente a MUSEG e IST.** En 2025 la ACHS tiene una tasa menor que las otras dos mutualidades en conjunto en 8 de 16 sectores, con diferencias menores que 1 pp en todos.

![ACHS frente a MUSEG e IST](figuras/03_achs_por_sector.png)

**Tamaño de empresa.** En 2015–2025 la tasa es máxima en empresas de 26 a 499 trabajadores (4,28 %), mientras que los días perdidos por accidente bajan de 27,51 en empresas de 1 a 9 trabajadores a 18,19 en las de 1.000 y más.

![Tamaño de empresa](figuras/03_tamano_empresa.png)

## Limitaciones y próximos pasos

- Los anuarios publican datos agregados, por lo que no es posible cruzar más de una dimensión a la vez ni controlar por características de personas o empresas.
- Las tasas oficiales no incluyen al ISL, por lo que el análisis se limita a las mutualidades.
- Los cuadros por región de 2018 y de 2022 a 2025 no suman exactamente el total nacional (coberturas sobre el 99 %).
- Las comparaciones entre mutualidades, regiones y tamaños de empresa son descriptivas: no ajustan por la composición de sus trabajadores.
- Próximos pasos: tasas estandarizadas por actividad económica, intervalos de confianza para las tasas de mortalidad y análisis comunal, sujeto a que se publiquen datos a esa escala.

## Tecnologías

- Python 3.11
- pandas y openpyxl
- SQLite y SQL
- Seaborn y Matplotlib
- GeoPandas
- Jupyter

## Autor

Jorge Álvarez Ossandón · [github.com/jaossandon](https://github.com/jaossandon)