"""Selección de reglas sin sobreajuste: walk-forward anual con ventana de entrenamiento creciente.

Para cada año de prueba Y se elige la regla con mayor XIRR en el entrenamiento
[inicio, 1-ene-Y), usando solo precios anteriores a Y. Esa regla se aplica durante Y.
El resultado "fuera de muestra" es la simulación que encadena esas reglas.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .backtest import SimConfig, SimResult, fees_from_config, rule_selector, simulate, xirr_until
from .config import assets_by_role
from .signals import Features, Rule


def sim_config(cfg: dict, include_btc: bool = True, fees_override: dict | None = None,
               contribution: float | None = None) -> SimConfig:
    nuc = cfg["nucleo"]
    fees = fees_from_config(cfg)
    if fees_override:
        fees.update(fees_override)
    return SimConfig(
        contribution=contribution or cfg["simulacion"]["aportacion_mensual"],
        core_weights=dict(nuc["pesos"]),
        btc_weight=nuc["peso_btc"] if include_btc else 0.0,
        btc_start=pd.Timestamp(nuc["inicio_btc"]),
        vehicles={k: v["vehiculo"] for k, v in cfg["activos"].items()},
        fees=fees,
        cash_rate=cfg["simulacion"].get("liquidez_rentabilidad_anual", 0.0),
    )


def run_baseline(prices, scfg: SimConfig, start, end) -> SimResult:
    return simulate(prices, scfg, start, end, core_pct=1.0)


def run_rule(prices, scfg: SimConfig, features: Features, candidates: list[str], rule: Rule,
             start, end, core_pct: float) -> SimResult:
    sel = rule_selector(features, candidates, lambda d: rule)
    return simulate(prices, scfg, start, end, core_pct, sel, lambda d: rule.fallback)


def run_schedule(prices, scfg: SimConfig, features: Features, candidates: list[str],
                 schedule: dict[int, Rule], start, end, core_pct: float) -> SimResult:
    """Simula con una regla distinta cada año (la del calendario walk-forward)."""
    def rule_for(d):
        return schedule[d.year]
    sel = rule_selector(features, candidates, rule_for)
    return simulate(prices, scfg, start, end, core_pct, sel, lambda d: schedule[d.year].fallback)


@dataclass
class GridRuns:
    rules: list[Rule]
    runs: list[SimResult]
    baseline: SimResult

    def train_table(self, year: int) -> pd.DataFrame:
        """XIRR en entrenamiento [inicio, 1-ene-year) para cada regla y su exceso sobre A."""
        cut = pd.Timestamp(year=year, month=1, day=1)
        base = xirr_until(self.baseline, cut)
        rows = []
        for r, res in zip(self.rules, self.runs):
            x = xirr_until(res, cut)
            rows.append({"regla": r.label(), "family": r.family, "fallback": r.fallback,
                         "xirr": x, "exceso": x - base, "rule": r})
        return pd.DataFrame(rows)


def run_grid(prices, scfg, features, candidates, rules, start, end, core_pct) -> GridRuns:
    runs = [run_rule(prices, scfg, features, candidates, r, start, end, core_pct) for r in rules]
    return GridRuns(rules, runs, run_baseline(prices, scfg, start, end))


def walk_forward_schedule(grid: GridRuns, years: list[int], family: str | None = None,
                          fallback: str | None = None) -> tuple[dict[int, Rule], pd.DataFrame]:
    """Elige, para cada año de prueba, la mejor regla del entrenamiento (opcionalmente filtrada)."""
    schedule, log = {}, []
    for y in years:
        t = grid.train_table(y)
        if family:
            t = t[t["family"] == family]
        if fallback:
            never_falls_back = t["rule"].map(lambda r: r.family == "reversal" and not r.require_negative)
            t = t[(t["fallback"] == fallback) | never_falls_back]
        best = t.sort_values("xirr", ascending=False, kind="mergesort").iloc[0]
        schedule[y] = best["rule"]
        log.append({"año": y, "regla": best["regla"], "xirr_entreno": best["xirr"],
                    "exceso_entreno": best["exceso"]})
    return schedule, pd.DataFrame(log)


def random_control(prices, scfg, features: Features, candidates: list[str], reference: SimResult,
                   start, end, core_pct: float, n: int = 200, seed: int = 0,
                   min_history: int = 252) -> np.ndarray:
    """XIRR de `n` simulaciones que compran activos al azar con el mismo calendario que `reference`.

    Mismos meses de compra, mismo número de activos por mes y mismos meses sin señal (y su
    destino) que la estrategia de referencia: solo cambia *qué* activos se compran. Sirve
    para saber si la regla elige mejor que el azar dentro del mismo universo.
    """
    rng = np.random.default_rng(seed)
    dec = reference.decisions
    counts = dec["satelite"].map(lambda s: len(s.split(",")) if s else 0)
    fb = dec["fallback"]
    out = []
    for _ in range(n):
        picks = {}
        for d, k in counts.items():
            if k == 0:
                picks[d] = []
                continue
            elig = [c for c in candidates if features.history.at[d, c] >= min_history
                    and not np.isnan(prices.at[d, c])]
            picks[d] = list(rng.choice(elig, size=min(k, len(elig)), replace=False))
        res = simulate(prices, scfg, start, end, core_pct, lambda d: picks[d],
                       lambda d: fb.get(d) or "cash")
        out.append(xirr_until(res, res.end_date + pd.Timedelta(days=1)))
    return np.array(out)


def satellite_candidates(cfg: dict) -> list[str]:
    return assets_by_role(cfg, "satelite")
