"""Tests de la contabilidad del simulador, las comisiones, la fiscalidad y las reglas."""
import numpy as np
import pandas as pd
import pytest

from inversion_lab.backtest import Fees, SimConfig, contribution_dates, core_weights_on, simulate, summarize
from inversion_lab.fiscal import after_tax_value, rotation_tax_drag, savings_tax
from inversion_lab.signals import Rule, compute_features, scores_on
from inversion_lab.walkforward import run_rule

from conftest import CANDIDATES

BRACKETS = [[6000, 0.19], [50000, 0.21], [200000, 0.23], [300000, 0.27], [float("inf"), 0.30]]


def test_fees_min_pct_max():
    f = Fees(0.0012, 1.0, 25.0)
    assert f.cost(15) == 1.0                    # aplica el mínimo
    assert f.cost(10_000) == pytest.approx(12)  # 0,12 %
    assert f.cost(1_000_000) == 25.0            # aplica el máximo
    assert f.cost(0) == 0.0


def test_contribution_dates_first_business_day(prices):
    d = contribution_dates(prices, "2005-01-01", "2005-12-31", ["world"])
    assert len(d) == 12
    assert all(x.day <= 3 for x in d)
    assert d[0] == pd.Timestamp("2005-01-03")


def test_core_weights_include_btc_only_when_available(prices, sim_cfg):
    early = core_weights_on(pd.Timestamp("2005-06-01"), sim_cfg, prices)
    assert early == pytest.approx({"world": 0.8, "em": 0.2})
    late = core_weights_on(prices.index[-1], sim_cfg, prices)
    assert sum(late.values()) == pytest.approx(1.0)
    assert late["btc"] == pytest.approx(0.05)
    assert late["world"] / late["em"] == pytest.approx(4.0)


def test_baseline_value_equals_units_times_prices_and_no_cash(prices, sim_cfg):
    res = simulate(prices, sim_cfg, prices.index[0], prices.index[-1])
    last_units = res.units.iloc[-1]
    expected = float((last_units * prices.iloc[-1]).sum(skipna=True))
    assert res.final_value == pytest.approx(expected)
    assert res.cash.iloc[-1] == 0.0
    assert res.total_contributed == 100.0 * len(res.flows)


def test_money_is_conserved_on_contribution_day(prices, sim_cfg):
    # El día de aportación: valor = valor del día anterior a precios de hoy + aportación − comisiones.
    rule = Rule("drawdown", threshold=0.05, top_k=2, fallback="cash")
    feats = compute_features(prices)
    res = run_rule(prices, sim_cfg, feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)
    for d in res.flows.index[5:40]:
        i = prices.index.get_loc(d)
        prev_units = res.units.iloc[res.units.index.get_loc(d) - 1]
        prev_cash = res.cash.iloc[i - 1 - prices.index.get_loc(res.values.index[0])]
        before = float((prev_units * prices.loc[d]).sum(skipna=True)) + prev_cash
        fees = res.trades.loc[res.trades["date"] == d, "fee"].sum()
        assert res.values.loc[d] == pytest.approx(before + 100.0 - fees)


def test_fallback_cash_accumulates_then_deploys(prices, sim_cfg):
    # Umbral imposible → nunca hay señal → toda la parte del satélite se queda en liquidez.
    rule = Rule("drawdown", threshold=0.99, top_k=1, fallback="cash")
    feats = compute_features(prices)
    res = run_rule(prices, sim_cfg, feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)
    assert res.cash.iloc[-1] == pytest.approx(15.0 * len(res.flows))
    assert (res.trades["part"] == "satelite").sum() == 0


def test_fallback_core_sends_everything_to_core(prices, sim_cfg):
    rule = Rule("drawdown", threshold=0.99, top_k=1, fallback="core")
    feats = compute_features(prices)
    b = run_rule(prices, sim_cfg, feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)
    a = simulate(prices, sim_cfg, prices.index[0], prices.index[-1])
    # Sin señal nunca, B con fallback al núcleo es exactamente A.
    pd.testing.assert_series_equal(a.values, b.values)


def test_satellite_split_and_fees(prices, sim_cfg):
    rule = Rule("reversal", months=3, top_k=3)
    feats = compute_features(prices)
    res = run_rule(prices, sim_cfg, feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)
    sat = res.trades[res.trades["part"] == "satelite"]
    assert len(sat) > 0
    # Mientras ningún candidato tiene 1 año de historia, el satélite se acumula en liquidez
    # y se despliega entero en la primera compra (repartido entre los elegidos).
    first = sat["date"].min()
    first_day = res.trades[(res.trades["date"] == first) & (res.trades["part"] == "satelite")]
    months_waiting = (res.flows.index <= first).sum()
    assert first_day["amount"].sum() == pytest.approx(15.0 * months_waiting)
    # Después, cada mes se reparten 15 € entre como mucho 3 activos.
    later = sat[sat["date"] > first]
    assert later.groupby("date")["amount"].sum().max() == pytest.approx(15.0)
    assert later["amount"].min() == pytest.approx(5.0)
    assert (sat["fee"] == 1.0).all()   # importes pequeños → comisión mínima
    s = summarize(res, "B")
    assert s["comisiones"] == pytest.approx(res.trades["fee"].sum())


def test_ineligible_candidates_are_excluded(prices):
    feats = compute_features(prices)
    d = prices.index[320]          # c4 empieza en el día 301: aún sin 252 días de historia
    sc = scores_on(feats, d, Rule("reversal", months=3, top_k=4), CANDIDATES)
    assert "c4" not in sc.index


def test_savings_tax_brackets():
    assert savings_tax(0, BRACKETS) == 0.0
    assert savings_tax(-500, BRACKETS) == 0.0
    assert savings_tax(6000, BRACKETS) == pytest.approx(1140.0)
    assert savings_tax(10000, BRACKETS) == pytest.approx(1140 + 4000 * 0.21)
    assert savings_tax(400000, BRACKETS) == pytest.approx(
        1140 + 44000 * 0.21 + 150000 * 0.23 + 100000 * 0.27 + 100000 * 0.30)


def test_after_tax_value():
    t = after_tax_value(16000, 10000, BRACKETS)
    assert t["ganancia"] == 6000
    assert t["valor_neto"] == pytest.approx(16000 - 1140)


def test_rotation_tax_drag_positive_and_zero_without_rotation():
    assert rotation_tax_drag(0.07, 20, 0) == 0.0
    assert 0 < rotation_tax_drag(0.07, 20, 1) < 0.2


def test_final_holdings_plus_cash_equal_final_value(prices, sim_cfg):
    rule = Rule("drawdown", threshold=0.10, top_k=1, fallback="cash")
    feats = compute_features(prices)
    res = run_rule(prices, sim_cfg, feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)
    assert res.final_holdings.sum() + res.cash.iloc[-1] == pytest.approx(res.final_value)
    s = summarize(res, "B")
    assert 0 < s["peso_btc_final"] < 1
    assert 0 <= s["peso_satelite_final"] < 1
