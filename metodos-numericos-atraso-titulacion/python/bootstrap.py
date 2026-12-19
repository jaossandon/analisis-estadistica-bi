"""Bootstrap percentil y BCa desde cero con NumPy, y comparación con SciPy.

Autor: Jorge Álvarez Ossandón

Estadísticos: media del atraso y brecha hombre - mujer (en semestres).
B = 10 000 réplicas, remuestreo simple de titulados, semilla 42.
La aceleración del BCa se obtiene con el jackknife de un caso, que para
medias tiene forma cerrada. Al final se repite el cálculo de la media con
scipy.stats.bootstrap como referencia.

Desde la carpeta del proyecto:
    python python/bootstrap.py
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
B = 10_000
BLOQUE = 100
ALFA = 0.05
SEMILLA = 42


def percentil(x: np.ndarray, p: float) -> float:
    """Interpolación lineal entre estadísticos de orden (tipo 7 de Hyndman y Fan)."""
    x = np.sort(x)
    h = (len(x) - 1) * p
    i = int(np.floor(h))
    if i + 1 >= len(x):
        return float(x[-1])
    return float(x[i] + (h - i) * (x[i + 1] - x[i]))


def intervalos(estimado: float, replicas: np.ndarray, jack: np.ndarray) -> dict:
    z0 = stats.norm.ppf(np.mean(replicas < estimado))       # sesgo
    u = jack.mean() - jack
    a = np.sum(u**3) / (6 * np.sum(u**2) ** 1.5)             # aceleración
    z = stats.norm.ppf([ALFA / 2, 1 - ALFA / 2])
    p = stats.norm.cdf(z0 + (z0 + z) / (1 - a * (z0 + z)))
    return {"estimado": estimado, "ee": replicas.std(ddof=1),
            "perc_inf": percentil(replicas, ALFA / 2),
            "perc_sup": percentil(replicas, 1 - ALFA / 2),
            "bca_inf": percentil(replicas, p[0]), "bca_sup": percentil(replicas, p[1])}


def main() -> None:
    datos = pd.read_csv(RAIZ / "datos" / "atraso_titulacion.csv")
    atraso = datos["atraso"].to_numpy(float)
    mujer = datos["mujer"].to_numpy() == 1
    n = len(atraso)
    rng = np.random.default_rng(SEMILLA)
    inicio = time.perf_counter()

    # Estimados en la muestra completa
    media = atraso.mean()
    brecha = atraso[~mujer].mean() - atraso[mujer].mean()

    # Réplicas bootstrap, por bloques: cada columna es una muestra completa
    rep_media = np.empty(B)
    rep_brecha = np.empty(B)
    for desde in range(0, B, BLOQUE):
        cols = slice(desde, min(desde + BLOQUE, B))
        k = cols.stop - cols.start
        idx = rng.integers(0, n, size=(n, k))
        x, m = atraso[idx], mujer[idx]
        rep_media[cols] = x.mean(axis=0)
        rep_brecha[cols] = (x * ~m).sum(axis=0) / (~m).sum(axis=0) - \
                           (x * m).sum(axis=0) / m.sum(axis=0)

    # Jackknife de un caso, en forma cerrada
    s_h, n_h = atraso[~mujer].sum(), (~mujer).sum()
    s_m, n_m = atraso[mujer].sum(), mujer.sum()
    jack_media = (atraso.sum() - atraso) / (n - 1)
    jack_brecha = np.where(mujer,
                           s_h / n_h - (s_m - atraso) / (n_m - 1),
                           (s_h - atraso) / (n_h - 1) - s_m / n_m)

    im = intervalos(media, rep_media, jack_media)
    ib = intervalos(brecha, rep_brecha, jack_brecha)
    segundos = time.perf_counter() - inicio

    tabla = pd.DataFrame([im, ib], index=["media_atraso", "brecha_hombre_mujer"])
    tabla["segundos"] = segundos
    tabla.index.name = "estadistico"
    tabla.to_csv(RAIZ / "resultados" / "bootstrap_python.csv", float_format="%.6f")

    print(f"Bootstrap en Python  (n = {n}, B = {B}, {segundos:.2f} s)")
    print(f"{'Estadistico':<22} {'Estimado':>9} {'EE':>9} {'IC percentil':>21} {'IC BCa':>21}")
    for nombre, r in [("Media del atraso", im), ("Brecha hombre-mujer", ib)]:
        print(f"{nombre:<22} {r['estimado']:9.3f} {r['ee']:9.4f}   "
              f"[{r['perc_inf']:7.3f}; {r['perc_sup']:7.3f}]   "
              f"[{r['bca_inf']:7.3f}; {r['bca_sup']:7.3f}]")
    print("Guardado: resultados/bootstrap_python.csv")

    # Referencia: scipy.stats.bootstrap, media del atraso
    inicio = time.perf_counter()
    ref = {}
    for metodo in ("percentile", "BCa"):
        r = stats.bootstrap((atraso,), np.mean, n_resamples=B, method=metodo,
                            confidence_level=1 - ALFA, vectorized=True, batch=BLOQUE,
                            rng=np.random.default_rng(SEMILLA))
        ref[metodo] = r.confidence_interval
    print(f"\nReferencia SciPy (media, {time.perf_counter() - inicio:.2f} s):  "
          f"percentil [{ref['percentile'].low:.3f}; {ref['percentile'].high:.3f}]   "
          f"BCa [{ref['BCa'].low:.3f}; {ref['BCa'].high:.3f}]")


if __name__ == "__main__":
    main()