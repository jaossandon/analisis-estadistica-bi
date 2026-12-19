"""Monte Carlo de potencia desde cero con NumPy, y comparación con SciPy.

Autor: Jorge Álvarez Ossandón

Pregunta: con cohortes de n titulados, ¿con qué probabilidad la prueba t
de Welch (alfa = 0,05) detecta la brecha de atraso entre hombres y mujeres?

Modelo de simulación (parámetros del proyecto original):
  sexo   ~ Bernoulli, P(mujer) = 0,5628
  atraso ~ binomial negativa por sexo, generada como mezcla gamma-Poisson:
           lambda ~ Gamma(r, (1 - p) / p),  Y | lambda ~ Poisson(lambda)
           hombres r = 0,6264, p = 0,1354;  mujeres r = 0,6186, p = 0,1743
R = 10 000 cohortes por tamaño, semilla 42. La prueba de Welch se programa
a mano sobre matrices (una fila por cohorte) y el valor p sale de la beta
incompleta regularizada. Como referencia, se repite con
rng.negative_binomial y scipy.stats.ttest_ind.

Desde la carpeta del proyecto:
    python python/montecarlo.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import special, stats

RAIZ = Path(__file__).resolve().parents[1]
R = 10_000
ALFA = 0.05
P_MUJER = 0.5628
PAR = {"h": (0.6264, 0.1354), "m": (0.6186, 0.1743)}
TAMANOS = [50, 100, 200, 500, 1000]
SEMILLA = 42


def binomial_negativa(rng, n: int, r: float, p: float) -> np.ndarray:
    """Mezcla gamma-Poisson en una matriz R x n."""
    return rng.poisson(rng.gamma(r, (1 - p) / p, size=(R, n))).astype(float)


def momentos(y: np.ndarray, grupo: np.ndarray):
    """Media, varianza muestral y tamaño por fila, solo en las celdas del grupo."""
    cuenta = grupo.sum(axis=1)
    m = (y * grupo).sum(axis=1) / cuenta
    s2 = (((y - m[:, None]) * grupo) ** 2).sum(axis=1) / (cuenta - 1)
    return m, s2, cuenta


def main() -> None:
    rng = np.random.default_rng(SEMILLA)
    filas = []
    print(f"Monte Carlo de potencia en Python  (R = {R} cohortes por tamano)")
    print(f"{'n':>8} {'Potencia (%)':>14} {'EE MC (pp)':>14} {'Segundos':>10}")
    total = time.perf_counter()

    for n in TAMANOS:
        inicio = time.perf_counter()
        mujer = rng.random((R, n)) < P_MUJER
        y = np.where(mujer, binomial_negativa(rng, n, *PAR["m"]),
                     binomial_negativa(rng, n, *PAR["h"]))

        m_h, s2_h, n_h = momentos(y, ~mujer)
        m_m, s2_m, n_m = momentos(y, mujer)
        e_h, e_m = s2_h / n_h, s2_m / n_m
        t = (m_h - m_m) / np.sqrt(e_h + e_m)
        gl = (e_h + e_m) ** 2 / (e_h**2 / (n_h - 1) + e_m**2 / (n_m - 1))
        p = special.betainc(gl / 2, 0.5, gl / (gl + t**2))

        validas = (n_h >= 2) & (n_m >= 2)
        pot = np.mean(p[validas] < ALFA)
        ee = np.sqrt(pot * (1 - pot) / R)
        seg = time.perf_counter() - inicio
        filas.append({"n": n, "potencia_pct": 100 * pot, "ee_mc_pct": 100 * ee, "segundos": seg})
        print(f"{n:8d} {100 * pot:14.2f} {100 * ee:14.2f} {seg:10.2f}")

    pd.DataFrame(filas).to_csv(RAIZ / "resultados" / "montecarlo_python.csv", index=False,
                               float_format="%.4f")
    print(f"Total: {time.perf_counter() - total:.2f} s\nGuardado: resultados/montecarlo_python.csv")

    # Referencia: negative_binomial de NumPy y ttest_ind de SciPy, cohortes de n = 200
    inicio = time.perf_counter()
    mujer = rng.random((R, 200)) < P_MUJER
    y = np.where(mujer, rng.negative_binomial(*PAR["m"], size=(R, 200)),
                 rng.negative_binomial(*PAR["h"], size=(R, 200))).astype(float)
    p = [stats.ttest_ind(y[k][~mujer[k]], y[k][mujer[k]], equal_var=False).pvalue
         for k in range(R)]
    print(f"\nReferencia NumPy + SciPy (n = 200, {time.perf_counter() - inicio:.2f} s):  "
          f"potencia {100 * np.mean(np.array(p) < ALFA):.2f} %")


if __name__ == "__main__":
    main()