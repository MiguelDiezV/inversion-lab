"""Fase 2: backtest A (núcleo) frente a B (núcleo + satélite) con walk-forward.

Uso:  python scripts/fase2_backtest.py
Requiere haber ejecutado antes scripts/fase1_datos.py. Escribe en resultados/.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from inversion_lab.config import ROOT, load_config  # noqa: E402
from inversion_lab.data import load_prices  # noqa: E402
from inversion_lab.experiment import run_experiment  # noqa: E402
from inversion_lab.signals import compute_features  # noqa: E402

OUT = ROOT / "resultados"


def save(exp, prefix: str) -> None:
    OUT.mkdir(exist_ok=True)
    exp.oos_table.to_csv(OUT / f"{prefix}_fuera_de_muestra.csv", index=False)
    exp.full_table.to_csv(OUT / f"{prefix}_periodo_completo.csv", index=False)
    exp.schedule_log.to_csv(OUT / f"{prefix}_walkforward_reglas.csv", index=False)
    exp.rolling.to_csv(OUT / f"{prefix}_ventanas_moviles.csv", index=False)
    exp.grid_full.to_csv(OUT / f"{prefix}_cuadricula_completa.csv", index=False)
    exp.fiscal.to_csv(OUT / f"{prefix}_fiscal.csv", index=False)
    pd.Series(exp.random_xirr, name="xirr").to_csv(OUT / f"{prefix}_control_azar.csv", index=False)
    for key, log in exp.variant_logs.items():
        log.to_csv(OUT / f"{prefix}_walkforward_{key.replace('|', '_')}.csv", index=False)
    series = pd.DataFrame({k: v.values for k, v in exp.series.items()})
    series.to_csv(OUT / f"{prefix}_series.csv", index_label="date")
    flows = pd.DataFrame({k: v.flows for k, v in exp.series.items()})
    flows.to_csv(OUT / f"{prefix}_aportaciones.csv", index_label="date")
    trades = pd.concat({k: v.trades for k, v in exp.series.items()}, names=["serie", "n"])
    trades.to_csv(OUT / f"{prefix}_operaciones.csv")
    with open(OUT / f"{prefix}_veredicto.json", "w", encoding="utf-8") as fh:
        json.dump({"parametros": exp.params, **exp.verdict}, fh, indent=2, ensure_ascii=False, default=str)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)
    cfg = load_config()
    prices = load_prices()
    features = compute_features(prices)

    t0 = time.time()
    main_exp = run_experiment(cfg, prices, features, include_btc=True)
    save(main_exp, "principal")
    print(f"Experimento principal: {time.time() - t0:.0f}s")
    cols = ["estrategia", "aportado", "valor_final", "xirr", "exceso_xirr", "volatilidad", "max_caida",
            "dias_recuperacion", "sharpe", "operaciones", "comisiones", "meses_sin_senal"]
    print(main_exp.oos_table[cols].to_string())
    print(json.dumps(main_exp.verdict, indent=2, ensure_ascii=False, default=str))

    t0 = time.time()
    nobtc = run_experiment(cfg, prices, features, include_btc=False, n_random=100)
    save(nobtc, "sin_btc")
    print(f"\nControl sin Bitcoin: {time.time() - t0:.0f}s")
    print(nobtc.oos_table[cols].to_string())
    print(json.dumps(nobtc.verdict["comprobaciones"], indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
