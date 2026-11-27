"""Tests de ausencia de mirar al futuro (look-ahead).

Idea: si alteramos los precios a partir de una fecha d (incluida), ninguna decisión tomada
en d o antes puede cambiar, porque las decisiones solo deben usar precios hasta d-1.
"""
import numpy as np
import pandas as pd
import pytest

from inversion_lab.backtest import contribution_dates, rule_selector, simulate
from inversion_lab.signals import Rule, compute_features, select
from inversion_lab.walkforward import GridRuns, run_baseline, run_rule, walk_forward_schedule

from conftest import CANDIDATES

RULES = [
    Rule("drawdown", threshold=0.05, top_k=2, fallback="cash"),
    Rule("ma200", threshold=0.0, top_k=1, fallback="core"),
    Rule("reversal", months=3, top_k=1),
    Rule("reversal", months=6, require_negative=True, top_k=3, fallback="cash"),
]


def scramble_from(prices: pd.DataFrame, date, seed: int = 0) -> pd.DataFrame:
    """Copia de los precios con todo lo que va desde `date` sustituido por ruido."""
    rng = np.random.default_rng(seed)
    out = prices.copy()
    mask = out.index >= pd.Timestamp(date)
    noise = rng.uniform(0.2, 5.0, size=out.loc[mask].shape)
    out.loc[mask] = out.loc[mask].to_numpy() * noise
    return out


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r.label())
def test_features_ignore_same_day_and_future(prices, rule):
    dates = contribution_dates(prices, prices.index[300], prices.index[-1], ["world", "em"])
    feats = compute_features(prices)
    for d in dates[::7]:
        altered = compute_features(scramble_from(prices, d))
        assert select(feats, d, rule, CANDIDATES) == select(altered, d, rule, CANDIDATES), d


def test_features_are_lagged_one_day(prices):
    feats = compute_features(prices)
    d = prices.index[600]
    prev = prices.index[599]
    window = prices.loc[:prev, "c1"].iloc[-252:]
    expected = 1 - window.iloc[-1] / window.max()
    assert feats.drawdown.at[d, "c1"] == pytest.approx(expected)


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r.label())
def test_simulation_decisions_unchanged_by_future_prices(prices, sim_cfg, rule):
    cut = pd.Timestamp("2009-06-01")
    feats = compute_features(prices)
    base = run_rule(prices, sim_cfg, feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)

    alt_prices = scramble_from(prices, cut)
    alt_feats = compute_features(alt_prices)
    alt = run_rule(alt_prices, sim_cfg, alt_feats, CANDIDATES, rule, prices.index[0], prices.index[-1], 0.85)

    upto = base.decisions.index <= cut
    pd.testing.assert_frame_equal(base.decisions[upto], alt.decisions[upto])
    # Las compras anteriores al corte también son idénticas (precio y participaciones).
    b_tr = base.trades[base.trades["date"] < cut].reset_index(drop=True)
    a_tr = alt.trades[alt.trades["date"] < cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(b_tr, a_tr)


def test_walk_forward_choice_ignores_test_year(prices, sim_cfg):
    """La regla elegida para el año Y no cambia si se alteran los precios desde el 1-ene-Y."""
    year = 2010
    cut = pd.Timestamp(year=year, month=1, day=1)

    def schedule_for(px):
        feats = compute_features(px)
        runs = [run_rule(px, sim_cfg, feats, CANDIDATES, r, px.index[0], px.index[-1], 0.85) for r in RULES]
        grid = GridRuns(RULES, runs, run_baseline(px, sim_cfg, px.index[0], px.index[-1]))
        sched, log = walk_forward_schedule(grid, [year])
        return sched[year], log

    r1, log1 = schedule_for(prices)
    r2, log2 = schedule_for(scramble_from(prices, cut, seed=3))
    assert r1 == r2
    assert log1["xirr_entreno"].iloc[0] == pytest.approx(log2["xirr_entreno"].iloc[0])


def test_selector_with_schedule_uses_year_rule(prices):
    feats = compute_features(prices)
    sched = {2009: Rule("reversal", months=3, top_k=1), 2010: Rule("reversal", months=3, top_k=3)}
    sel = rule_selector(feats, CANDIDATES, lambda d: sched[d.year])
    d09 = prices.loc["2009-03"].index[0]
    d10 = prices.loc["2010-03"].index[0]
    assert len(sel(d09)) == 1
    assert len(sel(d10)) == 3


def test_execution_uses_same_day_close(prices, sim_cfg):
    """Las compras se ejecutan al cierre del día de aportación (no a un precio futuro)."""
    res = simulate(prices, sim_cfg, prices.index[0], prices.index[-1])
    for _, t in res.trades.head(20).iterrows():
        assert t["price"] == prices.at[t["date"], t["asset"]]
