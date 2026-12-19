# Métodos numéricos desde cero: atraso en la titulación universitaria en Chile

Bootstrap, jackknife, Monte Carlo y Newton-Raphson programados desde cero en **C++**, **MATLAB/Octave**, **R** y **Python**, aplicados al atraso en la titulación de 91 667 titulados de pregrado en universidades chilenas. Cada implementación se valida contra la biblioteca de referencia de su lenguaje y contra los resultados del proyecto [atraso-titulacion-universitaria-chile](../atraso-titulacion-universitaria-chile/).

## Problema

Las bibliotecas estadísticas entregan intervalos, pruebas y modelos con una sola línea de código, pero ocultan los algoritmos que los producen. Este proyecto implementa esos algoritmos a mano, sin funciones de alto nivel, en cuatro lenguajes con modelos de programación distintos: compilado (C++), matricial (MATLAB/Octave), vectorial (R) y de arreglos (NumPy). Así se puede verificar que cada versión llega al mismo resultado que las bibliotecas y comparar cuánto se demora cada una.

## Preguntas

1. ¿Cuál es la incertidumbre de la media del atraso y de la brecha entre hombres y mujeres? (bootstrap percentil y BCa)
2. ¿Cuánto cambia esa incertidumbre si se reconoce que los titulados se agrupan por universidad? (jackknife por institución)
3. ¿Qué tamaño de cohorte se necesita para detectar la brecha con una prueba de Welch? (Monte Carlo)
4. ¿Qué factores se asocian a un atraso alto, de más de 4 semestres? (regresión logística por Newton-Raphson)

## Datos

- **Fuente:** Titulados en Educación Superior 2025, Ministerio de Educación (datos abiertos).
- **Extracto:** `datos/atraso_titulacion.csv`, con 91 667 titulados de pregrado en 55 universidades, solo casos completos. Lo genera `python/extraer_datos.py` desde el archivo original, que no se versiona (`datos/raw/`).
- **Variables:** atraso en semestres sobre la duración formal de la carrera, indicador de atraso alto ($Y > 4$), sexo, área del conocimiento, jornada, edad de ingreso y código de la institución. Las etiquetas de los códigos están en `datos/diccionario.csv`.

## Métodos

**Bootstrap.** Se generan $B = 10\,000$ remuestras con reemplazo para la media del atraso y la brecha hombre - mujer. Con ellas se calculan el error estándar, el intervalo percentil y el intervalo BCa. La aceleración del BCa se obtiene del jackknife de a una observación en forma cerrada:

$$
\hat{a} = \frac{\sum_{i=1}^{n} \left( \bar{\theta}_{(\cdot)} - \hat{\theta}_{(i)} \right)^3}{6 \left[ \sum_{i=1}^{n} \left( \bar{\theta}_{(\cdot)} - \hat{\theta}_{(i)} \right)^2 \right]^{3/2}}.
$$

**Jackknife por institución.** Se quita una universidad a la vez, restando sus sumas a los totales generales, y se compara con el error estándar de Welch:

$$
\widehat{\mathrm{EE}}_{\mathrm{jack}} = \sqrt{\frac{G - 1}{G} \sum_{g=1}^{G} \left( \hat{\theta}_{(g)} - \bar{\theta}_{(\cdot)} \right)^2}.
$$

**Monte Carlo.** Se simulan $R = 10\,000$ cohortes por tamaño ($n = 50, 100, 200, 500, 1\,000$). El atraso de cada sexo es una binomial negativa generada como mezcla gamma-Poisson, y el valor $p$ de la prueba de Welch se obtiene de la beta incompleta regularizada:

$$
\lambda \sim \mathrm{Gamma}\!\left( r, \frac{1 - p}{p} \right), \qquad Y \mid \lambda \sim \mathrm{Poisson}(\lambda), \qquad p = I_{\nu / (\nu + t^2)}\!\left( \frac{\nu}{2}, \frac{1}{2} \right).
$$

**Newton-Raphson (IRLS).** Regresión logística de 16 parámetros. En cada iteración se resuelve el sistema con la descomposición de Cholesky de $\mathbf{X}^{\top} \mathbf{W} \mathbf{X}$, sin invertir la matriz:

$$
\boldsymbol{\beta}^{(t+1)} = \boldsymbol{\beta}^{(t)} + \left( \mathbf{X}^{\top} \mathbf{W} \mathbf{X} \right)^{-1} \mathbf{X}^{\top} \left( \mathbf{a} - \boldsymbol{\pi} \right), \qquad \mathbf{W} = \mathrm{diag}\big( \pi_i (1 - \pi_i) \big).
$$

En C++ también se programaron a mano el generador de números aleatorios (xoshiro256\*\*), las distribuciones normal, gamma y Poisson, la función de distribución normal y su inversa, la beta incompleta y la descomposición de Cholesky.

## Validación

| Método | Referencia | Resultado |
|---|---|---|
| Bootstrap | `boot` (R), `scipy.stats.bootstrap` (Python), proyecto original $[3{,}367;\ 3{,}429]$ | Intervalos iguales hasta el tercer decimal en los cuatro lenguajes |
| Jackknife | Cálculo directo por subtracción | Mismo error estándar (0,1114) en los cuatro lenguajes |
| Monte Carlo | `rnbinom` + `t.test` (R), `negative_binomial` + `ttest_ind` (Python), proyecto original (31,0 % con $n = 200$) | Potencia de 31,1 % a 32,5 % con $n = 200$, dentro del error de simulación |
| Newton-Raphson | `glm` (R), `statsmodels` (Python) | Diferencias de $10^{-13}$ a $10^{-15}$ en los coeficientes |

## Estructura

```
metodos-numericos-atraso-titulacion/
├── cpp/            comun.hpp, bootstrap.cpp, jackknife.cpp, montecarlo.cpp, logistica.cpp
├── matlab/         bootstrap.m, jackknife.m, montecarlo.m, logistica.m
├── r/              bootstrap.R, jackknife.R, montecarlo.R, logistica.R
├── python/         extraer_datos.py, bootstrap.py, jackknife.py, montecarlo.py, logistica.py
├── datos/          atraso_titulacion.csv, diccionario.csv
├── resultados/     un CSV por método y lenguaje
├── figuras/        figuras del notebook
├── notebooks/      01_metodos_numericos.ipynb
├── requirements.txt
└── README.md
```

## Cómo reproducir

Requisitos: Python 3.12, un compilador de C++17 (por ejemplo g++), GNU Octave o MATLAB, y R 4.5 con el paquete `boot`. Todos los comandos se ejecutan desde esta carpeta.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Ejemplo con el bootstrap. Los otros métodos se ejecutan igual, cambiando `bootstrap` por `jackknife`, `montecarlo` o `logistica`:

```
g++ -O2 -std=c++17 -o cpp/bootstrap.exe cpp/bootstrap.cpp
cpp\bootstrap.exe
octave-cli --eval "addpath('matlab'); bootstrap"
Rscript r/bootstrap.R
python python/bootstrap.py
```

Luego se abre `notebooks/01_metodos_numericos.ipynb`, que lee los CSV de `resultados/`, los compara y genera las figuras.

## Resultados clave

**Bootstrap.** La media del atraso es 3,398 semestres (intervalo BCa al 95 %: $[3{,}368;\ 3{,}429]$) y la brecha hombre - mujer es 1,068 semestres ($[1{,}005;\ 1{,}131]$). Los cuatro lenguajes coinciden hasta el tercer decimal.

![Intervalos bootstrap por lenguaje][fig1]

**Jackknife por institución.** Al agrupar por universidad, el error estándar de la brecha es 0,111 semestres, 3,4 veces el de Welch (0,033). Aun así, la brecha sigue entre 1,012 y 1,104 semestres al quitar cualquier universidad.

![Cambio en la brecha al quitar cada universidad][fig2]

**Monte Carlo.** Con 200 titulados por cohorte, la prueba de Welch detecta la brecha en cerca de 1 de cada 3 cohortes (31 % a 32,5 %). Para superar el 80 % de potencia se necesitan entre 500 y 1 000 titulados.

![Curva de potencia][fig3]

**Newton-Raphson.** Converge en 7 iteraciones en los cuatro lenguajes. Controlando por las demás variables, Derecho tiene odds de atraso alto 4,2 veces las de Administración y Comercio, y las mujeres, odds 23 % menores que los hombres (OR 0,766). El proyecto original reporta 4,42 y 0,75, porque usó una muestra de entrenamiento con imputación; sin imputación, su modelo da 4,21 y 0,76, en línea con este resultado.

![Razones de odds][fig4]

**Rendimiento.** Tiempos en el mismo equipo, en segundos:

| Método | C++ | MATLAB/Octave | R | Python |
|---|---|---|---|---|
| Bootstrap ($B = 10\,000$, dos estadísticos) | 12,95 | 38,45 | 75,28 | 19,48 |
| Monte Carlo (5 tamaños, $R = 10\,000$) | 3,05 | 7,06 | 16,17 | 6,68 |
| Newton-Raphson (7 iteraciones) | 0,17 | 0,18 | 0,79 | 0,14 |

![Tiempos por método y lenguaje][fig5]

## Limitaciones

- El extracto usa solo casos completos de titulados de pregrado en universidades. No incluye institutos profesionales ni centros de formación técnica.
- El atraso se calcula en semestres a partir del año y mes de ingreso y titulación, con un error posible de hasta un semestre por caso.
- La regresión logística es asociativa, no causal.
- El Monte Carlo supone cohortes aleatorias simples con los parámetros de la binomial negativa del proyecto original, sin agrupamiento por universidad.
- Los tiempos dependen del equipo y de la versión de cada lenguaje.

## Tecnologías

- C++17 (g++ 16.2)
- GNU Octave 11.3, código compatible con MATLAB
- R 4.5 y `boot`
- Python 3.12, NumPy, pandas, SciPy, statsmodels, Matplotlib y Seaborn
- Jupyter

## Autor

Jorge Álvarez Ossandón · [github.com/jaossandon](https://github.com/jaossandon)

[fig1]: figuras/01_bootstrap_intervalos.png
[fig2]: figuras/02_jackknife_instituciones.png
[fig3]: figuras/03_montecarlo_potencia.png
[fig4]: figuras/04_logistica_or.png
[fig5]: figuras/05_tiempos.png