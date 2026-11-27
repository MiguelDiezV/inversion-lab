"""Experimento completo del backtest (Fase 2), reutilizable para análisis de sensibilidad."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .backtest import SimResult, summarize, xirr_until
from .fiscal import after_tax_value
from .signals import Features, Rule, default_grid
from .walkforward import (GridRuns, random_control, run_baseline, run_grid, run_rule, run_schedule,
                          satellite_candidates, sim_config, walk_forward_schedule)

# Criterios del veredicto, fijados ANTES de ver los resultados (ver DECISIONES.md).
VERDICT = {
    "exceso_xirr_min": 0.0025,      # B debe ganar a A en al menos +0,25 puntos de XIRR anual
    "tasa_victorias_3a_min": 0.60,  # y ganar en al menos el 60 % de las ventanas de 3 años
    "peor_caida_tolerada": 0.02,    # sin una máxima caída más de 2 puntos peor que A
    "percentil_azar_min": 0.75,     # y elegir mejor que el 75 % de selecciones al azar
}


@dataclass
class ExperimentResult:
    params: dict
    oos_table: pd.DataFrame
    schedule_log: pd.DataFrame
    variant_logs: dict[str, pd.DataFrame]
    rolling: pd.DataFrame
    random_xirr: np.ndarray
    full_table: pd.DataFrame
    grid_full: pd.DataFrame
    fiscal: pd.DataFrame
    verdict: dict
    series: dict[str, SimResult] = field(default_factory=dict)


def oos_years(oos_start: pd.Timestamp, end: pd.Timestamp) -> list[int]:
    return list(range(oos_start.year, end.year + 1))


def rolling_windows(prices, scfg, features, cands, schedule, oos_start, end, core_pct,
                    years: int) -> pd.DataFrame:
    """XIRR de A y B (walk-forward) en ventanas de `years` años que empiezan cada enero del OOS."""
    rows = []
    y0 = oos_start.year
    while True:
        s = pd.Timestamp(year=y0, month=1, day=1)
        e = pd.Timestamp(year=y0 + years, month=1, day=1) - pd.Timedelta(days=1)
        if e > end:
            break
        a = run_baseline(prices, scfg, s, e)
        b = run_schedule(prices, scfg, features, cands, schedule, s, e, core_pct)
        xa, xb = xirr_until(a, e + pd.Timedelta(days=1)), xirr_until(b, e + pd.Timedelta(days=1))
        rows.append({"ventana": f"{y0}-{y0 + years - 1}", "años": years, "xirr_A": xa, "xirr_B": xb,
                     "diferencia": xb - xa})
        y0 += 1
    return pd.DataFrame(rows)


def run_experiment(cfg: dict, prices: pd.DataFrame, features: Features, *, include_btc: bool = True,
                   fees_override: dict | None = None, core_pct: float | None = None,
                   start: str | None = None, oos_start: str | None = None, n_random: int = 200,
                   rules: list[Rule] | None = None, with_variants: bool = True,
                   with_rolling: bool = True) -> ExperimentResult:
    sim = cfg["simulacion"]
    core_pct = sim["porcentaje_nucleo"] if core_pct is None else core_pct
    start = pd.Timestamp(start or sim["inicio"])
    oos_start = pd.Timestamp(oos_start or sim["inicio_fuera_de_muestra"])
    end = prices.index[-1]
    scfg = sim_config(cfg, include_btc=include_btc, fees_override=fees_override)
    cands = satellite_candidates(cfg)
    rules = rules or default_grid()
    years = oos_years(oos_start, end)

    # 1) Cuadrícula completa desde el inicio (los prefijos sirven de entrenamiento).
    grid = run_grid(prices, scfg, features, cands, rules, start, end, core_pct)

    # 2) Walk-forward sobre todas las reglas y por variantes (familia × destino sin señal).
    schedule, sched_log = walk_forward_schedule(grid, years)
    variant_logs, variant_runs = {}, {}
    if with_variants:
        for fam in ("drawdown", "ma200", "reversal"):
            for fb in ("cash", "core"):
                sch, log = walk_forward_schedule(grid, years, family=fam, fallback=fb)
                key = f"{fam}|{fb}"
                variant_logs[key] = log
                variant_runs[key] = run_schedule(prices, scfg, features, cands, sch, oos_start, end, core_pct)

    # 3) Regla fija elegida con datos hasta el inicio del OOS (partición simple entrenamiento/prueba).
    fixed_rule = grid.train_table(oos_start.year).sort_values("xirr", ascending=False).iloc[0]["rule"]

    a_oos = run_baseline(prices, scfg, oos_start, end)
    b_oos = run_schedule(prices, scfg, features, cands, schedule, oos_start, end, core_pct)
    b_fixed = run_rule(prices, scfg, features, cands, fixed_rule, oos_start, end, core_pct)

    rows = [summarize(a_oos, "A · núcleo"), summarize(b_oos, "B · walk-forward (todas las reglas)"),
            summarize(b_fixed, f"B · regla fija elegida en entrenamiento ({fixed_rule.label()})")]
    names = {"drawdown": "caída desde máximos", "ma200": "bajo media 200 días", "reversal": "peor rendimiento"}
    for key, res in variant_runs.items():
        fam, fb = key.split("|")
        rows.append(summarize(res, f"B · walk-forward solo {names[fam]}, sin señal→"
                                   f"{'liquidez' if fb == 'cash' else 'núcleo'}"))
    oos_table = pd.DataFrame(rows)
    base_x = oos_table.loc[0, "xirr"]
    oos_table["exceso_xirr"] = oos_table["xirr"] - base_x

    # 4) Ventanas móviles (estabilidad entre periodos).
    rolling = pd.DataFrame()
    if with_rolling:
        rolling = pd.concat([
            rolling_windows(prices, scfg, features, cands, schedule, oos_start, end, core_pct, 3),
            rolling_windows(prices, scfg, features, cands, schedule, oos_start, end, core_pct, 5),
        ], ignore_index=True)

    # 5) Control: mismas fechas y nº de compras, activos al azar.
    rand = (random_control(prices, scfg, features, cands, b_oos, oos_start, end, core_pct, n=n_random)
            if n_random else np.array([]))

    # 6) Periodo completo (dentro de muestra: solo como referencia, optimista para B).
    a_full = grid.baseline
    b_full_wf = run_schedule(prices, scfg, features, cands,
                             {**{y: schedule[years[0]] for y in range(start.year, years[0])}, **schedule},
                             start, end, core_pct)
    full_scores = pd.DataFrame([
        {"regla": r.label(), "family": r.family, "fallback": r.fallback, "top_k": r.top_k,
         "xirr": xirr_until(res, end + pd.Timedelta(days=1))}
        for r, res in zip(grid.rules, grid.runs)])
    full_scores["exceso_xirr"] = full_scores["xirr"] - xirr_until(a_full, end + pd.Timedelta(days=1))
    best_in_sample = full_scores["xirr"].idxmax()
    full_table = pd.DataFrame([
        summarize(a_full, "A · núcleo"),
        summarize(b_full_wf, "B · regla de 2014 aplicada desde 2004 + walk-forward"),
        summarize(grid.runs[best_in_sample],
                  f"B · mejor regla de la cuadrícula a posteriori ({grid.rules[best_in_sample].label()}) — SOBREAJUSTADA"),
    ])
    full_table["exceso_xirr"] = full_table["xirr"] - full_table.loc[0, "xirr"]

    # 7) Fiscalidad: liquidación total al final del periodo fuera de muestra.
    brackets = cfg["fiscalidad"]["tramos_ahorro"]
    fiscal_rows = []
    for name, res in (("A · núcleo", a_oos), ("B · walk-forward", b_oos)):
        basis = res.total_contributed - res.cash.iloc[-1]  # coste de lo invertido (incluye comisiones)
        val_inv = res.final_value - res.cash.iloc[-1]
        t = after_tax_value(val_inv, basis, brackets)
        fiscal_rows.append({"estrategia": name, "valor_bruto": res.final_value, **t,
                            "valor_neto_total": t["valor_neto"] + res.cash.iloc[-1]})
    fiscal = pd.DataFrame(fiscal_rows)

    # 8) Veredicto con los criterios fijados de antemano.
    excess = float(oos_table.loc[1, "xirr"] - base_x)
    r3 = rolling[rolling["años"] == 3] if not rolling.empty else pd.DataFrame()
    win3 = float((r3["diferencia"] > 0).mean()) if len(r3) else float("nan")
    dd_worse = float(oos_table.loc[0, "max_caida"] - oos_table.loc[1, "max_caida"])
    pct_random = float((rand < oos_table.loc[1, "xirr"]).mean()) if len(rand) else float("nan")
    checks = {
        "exceso_xirr": (excess, excess >= VERDICT["exceso_xirr_min"]),
        "tasa_victorias_3a": (win3, bool(win3 >= VERDICT["tasa_victorias_3a_min"])),
        "caida_peor_en": (dd_worse, dd_worse <= VERDICT["peor_caida_tolerada"]),
        "percentil_frente_azar": (pct_random, bool(pct_random >= VERDICT["percentil_azar_min"])),
    }
    verdict = {
        "satelite_validado": all(ok for _, ok in checks.values()),
        "criterios": VERDICT,
        "comprobaciones": {k: {"valor": v, "cumple": bool(ok)} for k, (v, ok) in checks.items()},
        "regla_vigente": schedule[years[-1]].__dict__,
        "regla_vigente_texto": schedule[years[-1]].label(),
    }

    params = {"include_btc": include_btc, "core_pct": core_pct, "start": str(start.date()),
              "oos_start": str(oos_start.date()), "end": str(end.date()),
              "fees": {k: v.__dict__ for k, v in scfg.fees.items()}, "n_reglas": len(rules)}
    return ExperimentResult(params, oos_table, sched_log, variant_logs, rolling, rand, full_table,
                            full_scores, fiscal, verdict,
                            series={"A_oos": a_oos, "B_oos": b_oos, "B_fija": b_fixed,
                                    "A_full": a_full, "B_full": b_full_wf})
