"""stationary_bootstrap_indices y percentile_leq (los usan los mitos 03 y 04 de cazador-mitos)."""
import numpy as np
import pytest

from inversion_lab.resampling import percentile_leq, stationary_bootstrap_indices


def test_percentil_a_mano():
    assert percentile_leq(2.0, np.array([1.0, 2.0, 3.0, 4.0])) == 0.5
    assert percentile_leq(0.0, np.array([1.0, np.nan])) == 0.0
    assert percentile_leq(5.0, np.array([1.0, np.nan, 3.0])) == 1.0


def test_bloques_enormes_son_contiguos():
    i = stationary_bootstrap_indices(100, 250, 1e12, np.random.default_rng(1))
    assert len(i) == 250 and ((np.diff(i) % 100) == 1).all()


def test_bloque_uno_y_media_de_los_bloques():
    rng = np.random.default_rng(2)
    i = stationary_bootstrap_indices(50, 1000, 1, rng)
    assert i.min() >= 0 and i.max() < 50
    i = stationary_bootstrap_indices(10**6, 200_000, 20, rng)
    saltos = (np.diff(i) % 10**6) != 1
    assert 1 / saltos.mean() == pytest.approx(20, rel=0.05)


def test_misma_semilla_mismos_indices():
    a = stationary_bootstrap_indices(500, 300, 30, np.random.default_rng([7, 1]))
    b = stationary_bootstrap_indices(500, 300, 30, np.random.default_rng([7, 1]))
    assert (a == b).all()
