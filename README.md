# Análisis, estadística y BI

Portafolio de análisis de datos con fuentes públicas de Chile: exploración y limpieza de datos, consultas SQL, inferencia estadística, estadística computacional, métodos numéricos programados desde cero, regresión y dashboards interactivos.

Cada proyecto vive en su propia subcarpeta, con su README, sus datos o instrucciones de descarga, y su `requirements.txt`.

## Proyectos

| Proyecto | Tema | Datos | Herramientas | Estado |
|---|---|---|---|---|
| [accidentabilidad-laboral-chile-eda-sql](accidentabilidad-laboral-chile-eda-sql/) | Accidentabilidad laboral en Chile: base de datos SQL, análisis exploratorio y mapas regionales | Anuarios SUSESO 2014–2025 | Python, SQL (SQLite), pandas, Seaborn, GeoPandas | Terminado |
| [atraso-titulacion-universitaria-chile](atraso-titulacion-universitaria-chile/) | Atraso en la titulación universitaria: inferencia, bootstrap, imputación y regresión logística | Titulados en Educación Superior 2025, Mineduc | Python, SciPy, statsmodels, scikit-learn, Seaborn | Terminado |
| [dashboard-accidentabilidad-powerbi-tableau-looker](dashboard-accidentabilidad-powerbi-tableau-looker/) | Dashboard de accidentabilidad laboral por mutualidad, sector, región y tamaño de empresa | Anuarios SUSESO 2014–2025 | Power BI, Tableau Public | Terminado |
| [metodos-numericos-atraso-titulacion](metodos-numericos-atraso-titulacion/) | Bootstrap, jackknife, Monte Carlo y Newton-Raphson desde cero, validados contra bibliotecas de referencia | Titulados en Educación Superior 2025, Mineduc | C++, MATLAB/Octave, R, Python | Terminado |

## Vista de los proyectos

**Accidentabilidad laboral en Chile.** Tasa de accidentabilidad por región, 2025.

![Mapas regionales de accidentabilidad][fig1]

**Atraso en la titulación universitaria.** Brecha de atraso entre hombres y mujeres por área del conocimiento.

![Brecha de atraso por área][fig2]

**Dashboard de accidentabilidad laboral.** Versión en Tableau Public.

![Dashboard en Tableau Public][fig3]

**Métodos numéricos desde cero.** Curva de potencia de la prueba de Welch, simulada por Monte Carlo en cuatro lenguajes.

![Curva de potencia por lenguaje][fig4]

## Dashboards en línea

- [Accidentabilidad laboral en Chile 2014–2025, en Tableau Public](https://public.tableau.com/app/profile/jorge.alvarez7866/viz/AccidentabilidadlaboralenChile2014-2025/Dashboard)

## Habilidades que muestra este repositorio

| Área | Métodos y herramientas |
|---|---|
| Datos | Extracción desde Excel oficiales, armonización entre años, validación contra totales publicados, tratamiento de datos faltantes |
| SQL | Modelo relacional, vistas, funciones de ventana, consultas analíticas |
| Estadística | Intervalos de confianza, pruebas de hipótesis, tamaños de efecto, bootstrap, permutación, jackknife, Monte Carlo |
| Modelamiento | Regresión logística, selección de variables, curva ROC, imputación múltiple |
| Métodos numéricos | Generadores de números aleatorios, bootstrap BCa, jackknife por grupos, simulación de potencia, Newton-Raphson con Cholesky, programados en C++, MATLAB/Octave, R y Python |
| Visualización y BI | Seaborn, mapas coropléticos, Power BI, Tableau Public |

## Cómo usar

1. Clonar el repositorio:
   ```
   git clone https://github.com/jaossandon/analisis-estadistica-bi.git
   ```
2. Entrar a la subcarpeta del proyecto que se quiera ejecutar.
3. Crear ahí un entorno virtual con Python 3.12 e instalar su `requirements.txt`. Cada proyecto tiene su propio entorno porque las versiones de las librerías difieren.

Los dashboards no requieren Python: basta abrir el archivo `.pbix` con Power BI Desktop o el `.twbx` con Tableau Public, ambos gratuitos. El proyecto de métodos numéricos además necesita un compilador de C++, GNU Octave o MATLAB, y R; su README explica cómo ejecutar cada lenguaje.

## Autor

Jorge Álvarez Ossandón

[fig1]: accidentabilidad-laboral-chile-eda-sql/figuras/03_mapas_regionales.png
[fig2]: atraso-titulacion-universitaria-chile/figuras/fig_brecha_por_area.png
[fig3]: dashboard-accidentabilidad-powerbi-tableau-looker/capturas/dashboard-tableau.png
[fig4]: metodos-numericos-atraso-titulacion/figuras/03_montecarlo_potencia.png