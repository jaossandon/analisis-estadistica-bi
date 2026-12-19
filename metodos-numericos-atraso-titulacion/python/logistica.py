"""Regresión logística por Newton-Raphson (IRLS) desde cero, y comparación con statsmodels.

Autor: Jorge Álvarez Ossandón

Modelo: P(atraso alto) en función de sexo, edad de ingreso, área de
conocimiento y jornada (16 parámetros). Categorías de referencia: hombre,
Administración y Comercio, A Distancia.

Cada iteración resuelve (X' W X) d = X' (y - pi), con W = diag(pi (1 - pi)),
con la descomposición de Cholesky de NumPy y dos sustituciones triangulares.
Se detiene cuando el mayor cambio en los coeficientes es menor que 1e-10.
Los errores estándar salen de la diagonal de (X' W X)^(-1).
Al final se ajusta el mismo modelo con statsmodels como referencia.

Desde la carpeta del proyecto:
    python python/logistica.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import linalg, stats

RAIZ = Path(__file__).resolve().parents[1]


def disenio(datos: pd.DataFrame, dicc: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Matriz de diseño con indicadoras (la categoría 0 es la referencia)."""
    areas = dicc.loc[dicc.variable == "area", "etiqueta"].tolist()
    jornadas = dicc.loc[dicc.variable == "jornada", "etiqueta"].tolist()
    d_area = (datos["area"].to_numpy()[:, None] == np.arange(1, len(areas))).astype(float)
    d_jor = (datos["jornada"].to_numpy()[:, None] == np.arange(1, len(jornadas))).astype(float)
    X = np.column_stack([np.ones(len(datos)), datos["mujer"], datos["edad_ingreso"],
                         d_area, d_jor])
    nombres = (["intercepto", "mujer", "edad_ingreso"] + [f"area_{a}" for a in areas[1:]] +
               [f"jornada_{j}" for j in jornadas[1:]])
    return X, nombres


def main() -> None:
    datos = pd.read_csv(RAIZ / "datos" / "atraso_titulacion.csv")
    dicc = pd.read_csv(RAIZ / "datos" / "diccionario.csv")
    X, nombres = disenio(datos, dicc)
    y = datos["atraso_alto"].to_numpy(float)
    n, k = X.shape

    inicio = time.perf_counter()
    beta = np.zeros(k)
    cambio, iteraciones = 1.0, 0
    while cambio > 1e-10 and iteraciones < 50:
        iteraciones += 1
        eta = X @ beta
        p = 1 / (1 + np.exp(-eta))
        w = p * (1 - p)
        log_vero = np.sum(y * eta - np.log1p(np.exp(eta)))
        H = X.T @ (X * w[:, None])               # X' W X sin formar W
        L = np.linalg.cholesky(H)                # H = L L'
        z = linalg.solve_triangular(L, X.T @ (y - p), lower=True)
        paso = linalg.solve_triangular(L.T, z, lower=False)
        beta += paso
        cambio = np.max(np.abs(paso))
        print(f"  iteracion {iteraciones:2d}   log-verosimilitud {log_vero:14.4f}   "
              f"cambio max {cambio:.2e}")
    L_inv = linalg.solve_triangular(L, np.eye(k), lower=True)
    ee = np.sqrt(np.sum(L_inv**2, axis=0))      # diag((L L')^-1) = suma de columnas al cuadrado
    segundos = time.perf_counter() - inicio

    zc = stats.norm.ppf(0.975)
    tabla = pd.DataFrame({"variable": nombres, "coef": beta, "ee": ee, "or": np.exp(beta),
                          "or_inf": np.exp(beta - zc * ee), "or_sup": np.exp(beta + zc * ee),
                          "iteraciones": iteraciones, "segundos": segundos})
    tabla.to_csv(RAIZ / "resultados" / "logistica_python.csv", index=False, float_format="%.8f")

    print(f"\nRegresion logistica por Newton-Raphson en Python  (n = {n}, "
          f"{iteraciones} iteraciones, {segundos:.2f} s)")
    print(f"{'Variable':<36} {'Coef':>10} {'EE':>9} {'OR':>8} {'IC 95 % OR':>19}")
    for _, r in tabla.iloc[1:].iterrows():
        print(f"{r.variable:<36} {r.coef:10.4f} {r.ee:9.4f} {r['or']:8.3f}   "
              f"[{r.or_inf:6.3f}; {r.or_sup:6.3f}]")
    print("Guardado: resultados/logistica_python.csv")

    # Referencia: statsmodels Logit
    inicio = time.perf_counter()
    ref = sm.Logit(y, X).fit(disp=False)
    print(f"\nReferencia statsmodels ({time.perf_counter() - inicio:.2f} s, "
          f"{ref.mle_retvals['iterations']} iteraciones):  mayor diferencia en coeficientes "
          f"{np.max(np.abs(ref.params - beta)):.2e}, en errores estandar "
          f"{np.max(np.abs(ref.bse - ee)):.2e}")


if __name__ == "__main__":
    main()