"""Datos sintéticos compartidos por los tests (sin red ni ficheros)."""
import numpy as np
import pandas as pd
import pytest

from inversion_lab.backtest import Fees, SimConfig


def make_prices(years: int = 8, seed: int = 1, start: str = "2005-01-03") -> pd.DataFrame:
    """Paseos aleatorios para un núcleo (world, em, btc) y 4 candidatos del satélite."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=252 * years)
    cols = ["world", "em", "btc", "c1", "c2", "c3", "c4"]
    vol = np.array([0.010, 0.014, 0.04, 0.012, 0.015, 0.018, 0.020])
    rets = rng.normal(0.0003, vol, size=(len(idx), len(cols)))
    prices = pd.DataFrame(100 * np.exp(np.cumsum(rets, axis=0)), index=idx, columns=cols)
    prices.loc[: idx[400], "btc"] = np.nan   # BTC empieza más tarde
    prices.loc[: idx[300], "c4"] = np.nan    # un candidato con poco histórico
    return prices


@pytest.fixture
def prices() -> pd.DataFrame:
    return make_prices()


@pytest.fixture
def sim_cfg() -> SimConfig:
    return SimConfig(
        contribution=100.0,
        core_weights={"world": 0.8, "em": 0.2},
        btc_weight=0.05,
        btc_start=pd.Timestamp("2006-09-01"),
        vehicles={"world": "fondo", "em": "fondo", "btc": "etf", "c1": "etf", "c2": "etf", "c3": "etf", "c4": "etf"},
        fees={"fondo": Fees(), "etf": Fees(0.0012, 1.0, 25.0)},
    )


CANDIDATES = ["c1", "c2", "c3", "c4"]
