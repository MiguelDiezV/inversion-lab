"""Tests adicionales: walk-forward, liquidez remunerada, caché de datos, validación y formatos."""
import numpy as np
import pandas as pd
import pytest

from inversion_lab import data as D
from inversion_lab.backtest import contribution_dates, simulate, xirr_until
from inversion_lab.fmt import eur, num, pct, pts
from inversion_lab.signals import Rule, compute_features, default_grid
from inversion_lab.validate import validate_series
from inversion_lab.walkforward import run_grid, walk_forward_schedule

from conftest import CANDIDATES


# --- Walk-forward -------------------------------------------------------------------
@pytest.fixture
def small_grid(prices, sim_cfg):
    rules = [Rule("drawdown", 0.05, top_k=1, fallback="cash"), Rule("drawdown", 0.05, top_k=1, fallback="core"),
             Rule("ma200", 0.0, top_k=1, fallback="cash"), Rule("reversal", months=3, top_k=1),
             Rule("reversal", months=6, require_negative=True, top_k=1, fallback="core")]
    feats = compute_features(prices)
    return run_grid(prices, sim_cfg, feats, CANDIDATES, rules, prices.index[0], prices.index[-1], 0.85)


def test_walk_forward_picks_best_training_xirr(small_grid):
    sched, log = walk_forward_schedule(small_grid, [2010, 2011])
    for y in (2010, 2011):
        t = small_grid.train_table(y)
        assert sched[y] == t.loc[t["xirr"].idxmax(), "rule"]
        assert log.loc[log["año"] == y, "xirr_entreno"].iloc[0] == pytest.approx(t["xirr"].max())


def test_walk_forward_filters(small_grid):
    sched, _ = walk_forward_schedule(small_grid, [2010], family="drawdown", fallback="core")
    assert sched[2010] == Rule("drawdown", 0.05, top_k=1, fallback="core")
    # Las reglas de reversión sin exigir negativo nunca usan el destino sin señal: valen para ambas variantes.
    sched, _ = walk_forward_schedule(small_grid, [2010], family="reversal", fallback="core")
    assert sched[2010].family == "reversal"


def test_train_table_excess_is_relative_to_baseline(small_grid):
    t = small_grid.train_table(2010)
    base = xirr_until(small_grid.baseline, pd.Timestamp("2010-01-01"))
    assert (t["xirr"] - t["exceso"]).round(12).eq(round(base, 12)).all()


def test_default_grid_has_no_duplicates_and_expected_size():
    g = default_grid()
    assert len(g) == len(set(g)) == 50


# --- Liquidez remunerada --------------------------------------------------------------
def test_cash_earns_interest(prices, sim_cfg):
    from inversion_lab.walkforward import run_rule
    sim_cfg.cash_rate = 0.02
    feats = compute_features(prices)
    never = Rule("drawdown", threshold=0.99, top_k=1, fallback="cash")
    res = run_rule(prices, sim_cfg, feats, CANDIDATES, never, prices.index[0], prices.index[-1], 0.85)
    end = res.values.index[-1]
    expected = sum(15.0 * 1.02 ** ((end - d).days / 365) for d in res.flows.index)
    assert res.cash.iloc[-1] == pytest.approx(expected, rel=1e-9)


# --- Calendario ---------------------------------------------------------------------
def test_contribution_dates_skip_missing_core_data(prices):
    p = prices.copy()
    p.loc["2006-03-01":"2006-03-03", "em"] = np.nan  # sin EM los primeros días de marzo
    d = contribution_dates(p, "2006-01-01", "2006-06-30", ["world", "em"])
    assert pd.Timestamp("2006-03-06") in d       # se aporta el primer día con datos
    assert len(d) == 6


def test_simulate_rejects_empty_period(prices, sim_cfg):
    with pytest.raises(ValueError):
        simulate(prices, sim_cfg, "1990-01-01", "1990-12-31")


# --- Caché y fuentes alternativas -----------------------------------------------------
def test_get_series_uses_cache_without_network(tmp_path, monkeypatch):
    pd.DataFrame({"date": ["2020-01-02"], "close": [1.0], "source": ["yahoo"]}).to_csv(tmp_path / "X.csv", index=False)
    monkeypatch.setattr(D, "fetch_yahoo", lambda *a, **k: pytest.fail("no debería descargar"))
    s, src = D.get_series("X", "2000-01-01", refresh=False, raw_dir=tmp_path)
    assert src == "yahoo" and s.iloc[0] == 1.0


def test_get_series_falls_back_to_stooq_then_cache(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("sin red")
    monkeypatch.setattr(D, "fetch_yahoo", boom)
    monkeypatch.setattr(D, "fetch_stooq", lambda t: pd.Series([2.0], index=pd.DatetimeIndex(["2020-01-02"]), name=t))
    s, src = D.get_series("Y", "2000-01-01", refresh=True, raw_dir=tmp_path)
    assert src == "stooq" and s.iloc[0] == 2.0
    # Ahora fallan las dos: se usa la caché recién guardada.
    monkeypatch.setattr(D, "fetch_stooq", boom)
    s, src = D.get_series("Y", "2000-01-01", refresh=True, raw_dir=tmp_path)
    assert src == "stooq" and s.iloc[0] == 2.0
    # Sin caché y sin fuentes: error claro.
    with pytest.raises(RuntimeError):
        D.get_series("Z", "2000-01-01", refresh=True, raw_dir=tmp_path)


def test_combine_fx_single_source():
    s = pd.Series([1.1], index=pd.DatetimeIndex(["2020-01-02"]))
    info = {}
    assert D.combine_fx(None, s, info).iloc[0] == 1.1 and info["fx_fuente"] == "fred"
    assert D.combine_fx(s, None, info).iloc[0] == 1.1 and info["fx_fuente"] == "yahoo"


# --- Validación -----------------------------------------------------------------------
def test_validate_detects_stale_prices():
    idx = pd.bdate_range("2020-01-01", periods=12)
    s = pd.Series([100.0] * 8 + [101, 102, 103, 104], index=idx)
    rep = validate_series(s, stale_days=5)
    assert rep["max_dias_precio_repetido"] == 7 and rep["precio_estancado"]


def test_validate_detects_non_positive_and_weekend():
    idx = pd.DatetimeIndex(["2020-01-03", "2020-01-04", "2020-01-06"])  # 4-ene es sábado
    rep = validate_series(pd.Series([1.0, 0.0, 1.0], index=idx))
    assert rep["fines_de_semana"] == 1 and rep["precios_no_positivos"] == 1


# --- Formatos ---------------------------------------------------------------------------
def test_spanish_number_format():
    assert pct(0.1234) == "12,34 %"
    assert pct(-0.05, 0, sign=True) == "−5 %"
    assert pts(0.0123) == "+1,23 pp"
    assert eur(1234567.8) == "1.234.568 €"
    assert num(float("nan")) == "—"
