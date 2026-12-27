"""Remuestreo para los análisis de robustez de cazador-mitos: bootstrap estacionario y percentil."""
from __future__ import annotations

import numpy as np


def stationary_bootstrap_indices(n_origen: int, n: int, bloque_medio: float,
                                 rng: np.random.Generator) -> np.ndarray:
    """Índices de un bootstrap estacionario (Politis y Romano, 1994), circular.

    Cada posición empieza un bloque nuevo con probabilidad 1 / bloque_medio (la primera siempre),
    en un punto al azar; si no, sigue con la sesión siguiente del bloque. Los bloques tienen
    longitud geométrica de media `bloque_medio`.
    """
    nuevo = rng.random(n) < 1 / bloque_medio
    nuevo[0] = True
    bloque = np.cumsum(nuevo) - 1
    inicio_bloque = np.flatnonzero(nuevo)
    desplazamiento = np.arange(n) - inicio_bloque[bloque]
    origen = rng.integers(0, n_origen, size=len(inicio_bloque))
    return (origen[bloque] + desplazamiento) % n_origen


def percentile_leq(valor: float, distribucion: np.ndarray) -> float:
    """% de la distribución con un valor menor o igual que `valor`, sin NaN (no es un p-valor)."""
    d = np.asarray(distribucion, dtype=float)
    d = d[~np.isnan(d)]
    return float(np.mean(d <= valor))
