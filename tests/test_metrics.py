"""Tests de XIRR, máxima caída, rendimientos ponderados por tiempo y Sharpe."""
import numpy as np
import pandas as pd
import pytest

from inversion_lab import metrics as M


def test_xirr_single_period_10pct():
    r = M.xirr(["2020-01-01", "2021-01-01"], [-100, 110])
    # 2020 es bisiesto: 366 días → (1.1) ** (365/366) - 1
    assert r == pytest.approx(1.1 ** (365 / 366) - 1, abs=1e-9)


def test_xirr_zero_return():
    dates = pd.date_range("2020-01-01", periods=12, freq="MS")
    flows = [-100.0] * 12
    r = M.xirr(list(dates) + [pd.Timestamp("2021-01-01")], flows + [1200.0])
    assert r == pytest.approx(0.0, abs=1e-9)


def test_xirr_monthly_contributions_known_rate():
    # Construimos el valor final con una tasa conocida y comprobamos que XIRR la recupera.
    rate = 0.07
    dates = pd.date_range("2010-01-01", periods=60, freq="MS")
    end = pd.Timestamp("2015-01-01")
    final = sum(100 * (1 + rate) ** ((end - d).days / 365) for d in dates)
    r = M.xirr(list(dates) + [end], [-100.0] * 60 + [final])
    assert r == pytest.approx(rate, abs=1e-8)


def test_xirr_negative_return():
    r = M.xirr(["2020-01-01", "2020-12-31"], [-100, 50])
    assert r < -0.49


def test_xirr_extreme_return_expands_bracket():
    r = M.xirr(["2020-01-01", "2021-01-01"], [-1, 50])
    assert r > 40


def test_xirr_requires_mixed_signs():
    with pytest.raises(ValueError):
        M.xirr(["2020-01-01", "2021-01-01"], [100, 110])


def test_xirr_from_flows_matches_xirr():
    flows = pd.Series(100.0, index=pd.date_range("2020-01-01", periods=3, freq="MS"))
    a = M.xirr_from_flows(flows, 320.0, "2020-06-01")
    b = M.xirr(list(flows.index) + [pd.Timestamp("2020-06-01")], [-100, -100, -100, 320])
    assert a == pytest.approx(b)


def test_max_drawdown_and_recovery():
    idx = pd.bdate_range("2020-01-01", periods=7)
    s = pd.Series([100, 120, 90, 60, 80, 120, 130], index=idx, dtype=float)
    dd = M.max_drawdown(s)
    assert dd.max_drawdown == pytest.approx(-0.5)
    assert dd.peak == idx[1]
    assert dd.trough == idx[3]
    assert dd.recovery == idx[5]
    assert dd.recovery_days == (idx[5] - idx[3]).days
    assert dd.underwater_days == (idx[5] - idx[1]).days


def test_max_drawdown_not_recovered():
    s = pd.Series([100, 80, 90], index=pd.bdate_range("2020-01-01", periods=3), dtype=float)
    dd = M.max_drawdown(s)
    assert dd.max_drawdown == pytest.approx(-0.2)
    assert dd.recovery is None and dd.recovery_days is None


def test_max_drawdown_monotonic_series_is_zero():
    s = pd.Series([1, 2, 3], index=pd.bdate_range("2020-01-01", periods=3), dtype=float)
    assert M.max_drawdown(s).max_drawdown == 0.0


def test_twr_neutralizes_contributions():
    # El valor sube solo por aportaciones: el rendimiento ponderado por tiempo es 0.
    idx = pd.bdate_range("2020-01-01", periods=4)
    values = pd.Series([100, 100, 200, 200], index=idx, dtype=float)
    flows = pd.Series([100, 100], index=[idx[0], idx[2]], dtype=float)
    r = M.twr_returns(values, flows)
    assert np.allclose(r.values, 0.0)


def test_twr_detects_growth():
    idx = pd.bdate_range("2020-01-01", periods=3)
    values = pd.Series([100, 110, 221], index=idx, dtype=float)  # +10 % y luego aporta 100
    flows = pd.Series([100, 100], index=[idx[0], idx[2]], dtype=float)
    r = M.twr_returns(values, flows)
    assert r.iloc[0] == pytest.approx(0.10)
    assert r.iloc[1] == pytest.approx((221 - 100) / 110 - 1)


def test_sharpe_and_volatility():
    r = pd.Series([0.01, -0.01] * 126)
    assert M.annual_volatility(r) == pytest.approx(r.std() * np.sqrt(252))
    assert M.sharpe_ratio(r) == pytest.approx(0.0, abs=1e-12)
