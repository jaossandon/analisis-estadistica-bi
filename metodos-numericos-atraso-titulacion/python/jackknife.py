"""Jackknife por institución desde cero con NumPy.

Autor: Jorge Álvarez Ossandón

Estadístico: brecha hombre - mujer en el atraso (semestres).
Se excluye una universidad a la vez (G = 55) y se recalcula la brecha.
Las sumas por universidad se acumulan con np.bincount, así todas las
exclusiones salen de restas vectoriales, sin recorrer los datos 55 veces.
El error estándar jackknife se compara con el de Welch, que supone
titulados independientes. Además se guarda la brecha sin cada universidad,
para el gráfico del notebook.

Desde la carpeta del proyecto:
    python python/jackknife.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]


def main() -> None:
    datos = pd.read_csv(RAIZ / "datos" / "atraso_titulacion.csv")
    atraso = datos["atraso"].to_numpy(float)
    mujer = datos["mujer"].to_numpy() == 1
    codigos, grupo = np.unique(datos["institucion"].to_numpy(), return_inverse=True)
    inicio = time.perf_counter()

    # Sumas y conteos por universidad
    s_h = np.bincount(grupo, weights=atraso * ~mujer)
    s_m = np.bincount(grupo, weights=atraso * mujer)
    n_h = np.bincount(grupo, weights=~mujer)
    n_m = np.bincount(grupo, weights=mujer)
    G = len(codigos)

    brecha = s_h.sum() / n_h.sum() - s_m.sum() / n_m.sum()

    # Brecha sin cada universidad
    sin_una = (s_h.sum() - s_h) / (n_h.sum() - n_h) - (s_m.sum() - s_m) / (n_m.sum() - n_m)

    # Error estándar jackknife y de Welch
    ee_jack = np.sqrt((G - 1) / G * np.sum((sin_una - sin_una.mean()) ** 2))
    ee_welch = np.sqrt(atraso[~mujer].var(ddof=1) / (~mujer).sum() +
                       atraso[mujer].var(ddof=1) / mujer.sum())
    segundos = time.perf_counter() - inicio

    pd.DataFrame([{
        "estadistico": "brecha_hombre_mujer", "estimado": brecha,
        "ee_jackknife": ee_jack, "ee_welch": ee_welch, "razon": ee_jack / ee_welch,
        "minimo_sin_una": sin_una.min(), "maximo_sin_una": sin_una.max(),
        "segundos": segundos,
    }]).to_csv(RAIZ / "resultados" / "jackknife_python.csv", index=False, float_format="%.6f")

    pd.DataFrame({"institucion": codigos, "titulados": n_h + n_m,
                  "brecha_sin_ella": sin_una, "cambio": sin_una - brecha}).astype(
        {"titulados": int}).to_csv(RAIZ / "resultados" / "jackknife_por_institucion.csv",
                                   index=False, float_format="%.6f")

    print(f"Jackknife por institucion en Python  (G = {G} universidades, {segundos:.4f} s)")
    print(f"Brecha hombre-mujer:       {brecha:.3f}")
    print(f"EE jackknife:              {ee_jack:.4f}")
    print(f"EE Welch:                  {ee_welch:.4f}")
    print(f"Razon jackknife / Welch:   {ee_jack / ee_welch:.2f}")
    print(f"Brecha sin una univ.:      entre {sin_una.min():.3f} y {sin_una.max():.3f}")
    print("Guardado: resultados/jackknife_python.csv y resultados/jackknife_por_institucion.csv")


if __name__ == "__main__":
    main()