"""Tests del informe mensual: reparto sin vender, cartera, señales actuales y contenido."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from inversion_lab.config import load_config
from inversion_lab.monthly import (DISCLAIMER, Portfolio, allocate_without_selling, build_report_data,
                                   core_targets, load_portfolio, months_to_rebalance, snapshot)
from inversion_lab.signals import Rule, compute_features, scores_on

from conftest import CANDIDATES, make_prices

ROOT = Path(__file__).resolve().parents[1]


def load_script():
    spec = importlib.util.spec_from_file_location("informe_mensual", ROOT / "informe_mensual.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- Reparto de la aportación ---------------------------------------------------
def test_allocation_sums_to_amount_and_never_negative():
    alloc = allocate_without_selling({"a": 900, "b": 50, "c": 50}, {"a": 0.5, "b": 0.3, "c": 0.2}, 100)
    assert sum(alloc.values()) == pytest.approx(100)
    assert all(v >= 0 for v in alloc.values())
    assert alloc["a"] == 0  # sobreponderado: no recibe nada


def test_allocation_on_target_follows_weights():
    alloc = allocate_without_selling({"a": 800, "b": 200}, {"a": 0.8, "b": 0.2}, 100)
    assert alloc == pytest.approx({"a": 80, "b": 20})


def test_allocation_empty_portfolio_follows_weights():
    alloc = allocate_without_selling({}, {"a": 0.8, "b": 0.2}, 50)
    assert alloc == pytest.approx({"a": 40, "b": 10})


def test_allocation_moves_weights_towards_target():
    cur = {"a": 600, "b": 400}
    tgt = {"a": 0.8, "b": 0.2}
    alloc = allocate_without_selling(cur, tgt, 100)
    after = {k: cur[k] + alloc[k] for k in cur}
    assert after["a"] / sum(after.values()) > cur["a"] / sum(cur.values())


def test_allocation_reaches_exact_target_when_possible():
    # Falta exactamente lo que se aporta: tras aportar, pesos exactos.
    alloc = allocate_without_selling({"a": 700, "b": 200}, {"a": 0.8, "b": 0.2}, 100)
    assert alloc == pytest.approx({"a": 100, "b": 0})


def test_months_to_rebalance():
    m = months_to_rebalance({"a": 500, "b": 100}, {"a": 0.5, "b": 0.5}, 100, "a", tol=0.05)
    assert m is not None and m > 1
    assert months_to_rebalance({"a": 1e9, "b": 0}, {"a": 0.5, "b": 0.5}, 1, "a", tol=0.01, max_months=12) is None


def test_core_targets_sum_to_one_and_keep_80_20():
    cfg = load_config()
    t = core_targets(cfg)
    assert sum(t.values()) == pytest.approx(1)
    assert t["world"] / t["em"] == pytest.approx(4)
    assert core_targets(cfg, btc_available=False) == pytest.approx({"world": 0.8, "em": 0.2})


# --- Cartera --------------------------------------------------------------------
def test_portfolio_falls_back_to_example(tmp_path):
    cfg = load_config()
    (tmp_path / "cartera.example.yaml").write_text("posiciones:\n  world: 100\n  em: 25\n", encoding="utf-8")
    pf = load_portfolio(tmp_path, cfg)
    assert pf.is_example and pf.total == 125 and pf.contribution == cfg["simulacion"]["aportacion_mensual"]
    (tmp_path / "cartera.yaml").write_text("aportacion_mensual: 200\nposiciones:\n  world: 1\n", encoding="utf-8")
    pf = load_portfolio(tmp_path, cfg)
    assert not pf.is_example and pf.contribution == 200


def test_portfolio_rejects_unknown_assets_and_negatives(tmp_path):
    cfg = load_config()
    (tmp_path / "cartera.yaml").write_text("posiciones:\n  acciones_raras: 100\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_portfolio(tmp_path, cfg)
    (tmp_path / "cartera.yaml").write_text("posiciones:\n  world: -5\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_portfolio(tmp_path, cfg)


def test_example_portfolio_file_is_valid():
    cfg = load_config()
    pf = load_portfolio(ROOT, cfg) if not (ROOT / "cartera.yaml").exists() else None
    if pf is not None:
        assert pf.is_example and pf.total > 0


# --- Señales con los datos más recientes -----------------------------------------
def test_snapshot_uses_last_close_and_matches_backtest_code(prices):
    rule = Rule("drawdown", threshold=0.0, top_k=2)
    snap = snapshot(prices, CANDIDATES, rule)
    # Mismo cálculo que el backtest haría al día siguiente del último dato.
    window = prices["c1"].iloc[-252:]
    assert snap.at["c1", "caida_12m"] == pytest.approx(1 - window.iloc[-1] / window.max())
    assert snap["seleccionado"].sum() == 2
    # Si añadimos un día real con esos precios, el backtest elegiría lo mismo.
    nxt = prices.index[-1] + pd.offsets.BDay(1)
    ext = pd.concat([prices, prices.iloc[[-1]].set_axis([nxt])])
    picks = list(scores_on(compute_features(ext), nxt, rule, CANDIDATES).index[:2])
    assert set(picks) == set(snap.index[snap["seleccionado"]])


# --- Informe completo -------------------------------------------------------------
def fake_cfg():
    cfg = load_config()
    cfg = {**cfg, "activos": {k: v for k, v in cfg["activos"].items() if k in ("world", "em", "btc")}}
    for i, c in enumerate(CANDIDATES):
        cfg["activos"][c] = {"nombre": f"Cand {i}", "rol": "satelite", "vehiculo": "etf", "proxy": c,
                             "ucits": f"UCITS {i}"}
    return cfg


def verdict(validated: bool, rule: Rule):
    checks = {k: {"valor": 0.0, "cumple": validated} for k in
              ("exceso_xirr", "tasa_victorias_3a", "caida_peor_en", "percentil_frente_azar")}
    params = {"core_pct": 0.85, "oos_start": "2014-01-01", "end": "2026-11-27",
              "fees": {"etf": {"pct": 0.0012, "minimum": 1.0, "maximum": 25.0}}}
    return {"satelite_validado": validated, "regla_vigente": rule.__dict__, "comprobaciones": checks,
            "parametros": params,
            "criterios": {"exceso_xirr_min": 0.0025, "tasa_victorias_3a_min": 0.6, "peor_caida_tolerada": 0.02,
                          "percentil_azar_min": 0.75}}


def portfolio(**pos):
    return Portfolio(pos, 100.0, None, False, "cartera.yaml")


def test_report_not_validated_sends_everything_to_core():
    cfg, px = fake_cfg(), make_prices()
    d = build_report_data(cfg, px, portfolio(world=800, em=150, btc=50), verdict(False, Rule("drawdown", 0.0)))
    assert d["importe_nucleo"] == pytest.approx(100)
    assert d["importe_satelite"] == 0
    assert set(d["plan"]["parte"]) == {"núcleo"}


def test_report_validated_splits_core_and_satellite():
    cfg, px = fake_cfg(), make_prices()
    rule = Rule("drawdown", threshold=0.0, top_k=2, fallback="cash")
    d = build_report_data(cfg, px, portfolio(world=800, em=200), verdict(True, rule))
    assert d["importe_nucleo"] == pytest.approx(85)
    assert d["importe_satelite"] == pytest.approx(15)
    sat = d["plan"][d["plan"]["parte"] == "satélite"]
    assert len(sat) == 2 and sat["aportar"].sum() == pytest.approx(15)


def test_report_validated_without_signal_fallback_core():
    cfg, px = fake_cfg(), make_prices()
    rule = Rule("drawdown", threshold=0.99, top_k=1, fallback="core")
    d = build_report_data(cfg, px, portfolio(world=800, em=200), verdict(True, rule))
    assert d["importe_nucleo"] == pytest.approx(100)


def test_report_warns_overweight_and_fees():
    cfg, px = fake_cfg(), make_prices()
    d = build_report_data(cfg, px, portfolio(world=300, em=100, btc=600), verdict(False, Rule("drawdown", 0.1)))
    text = " ".join(d["avisos"])
    assert "Bitcoin" in text and "vender" in text
    # Cartera casi equilibrada: a Bitcoin le tocan ~24 € y la comisión mínima (1 €) supera el 2 %.
    d2 = build_report_data(cfg, px, portfolio(world=7600, em=1900, btc=480), verdict(False, Rule("drawdown", 0.1)))
    assert any("comisión" in w for w in d2["avisos"])


def test_rendered_report_has_disclaimer_and_no_buy_signal_when_not_validated():
    mod = load_script()
    cfg, px = fake_cfg(), make_prices()
    d = build_report_data(cfg, px, portfolio(world=800, em=150, btc=50), verdict(False, Rule("drawdown", 0.0)))
    text = mod.render(d, None)
    assert text.rstrip().endswith(f"*{DISCLAIMER}.*")
    assert "NO son una recomendación" in text
    assert "0 € al satélite" in text
    assert "dedicar el 15 %" in text and "walk-forward 2014-2026" in text
