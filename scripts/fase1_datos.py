"""Fase 1: descarga, conversión a euros y validación de los datos.

Uso:  python scripts/fase1_datos.py [--refresh]
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from inversion_lab.config import ROOT, load_config  # noqa: E402
from inversion_lab.data import build_dataset, PROCESSED_DIR  # noqa: E402
from inversion_lab.validate import validate_frame, validation_markdown  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="vuelve a descargar aunque haya caché")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    cfg = load_config()
    prices, meta = build_dataset(cfg, refresh=args.refresh)
    fx = pd.read_csv(PROCESSED_DIR / "eurusd.csv", parse_dates=["date"], index_col="date")["eurusd"]
    table = validate_frame(prices, fx)

    lines = ["# Validación de datos", "",
             f"Generado por `scripts/fase1_datos.py`. Precios en EUR, días laborables, "
             f"festivos rellenados hacia delante (máx. 5 días).", "",
             f"Tipo de cambio: {meta['fx']}", "", validation_markdown(table), ""]
    lines.append("## Tabla de proxies")
    lines.append("")
    lines.append("| activo | rol | proxy (Yahoo) | fuente | datos desde | producto real (UCITS) |")
    lines.append("|---|---|---|---|---|---|")
    for aid, info in meta["activos"].items():
        spec = cfg["activos"][aid]
        proxy = info["proxy"]
        if "sintetico" in info:
            comp = " + ".join(f"{w:.0%} {t}" for t, w in info["sintetico"].items())
            proxy = f"{proxy} desde {pd.Timestamp(info['empalme_desde']).date()} (antes: {comp})"
        lines.append(f"| {aid} | {spec['rol']} | {proxy} | {info['fuente']} | "
                     f"{pd.Timestamp(info['inicio_datos']).date()} | {spec['ucits']} |")
    if meta["errores"]:
        lines += ["", "## Errores de descarga", ""] + [f"- {e}" for e in meta["errores"]]
    for aid, info in meta["activos"].items():
        if "tracking_sintetico_vs_real" in info:
            t = info["tracking_sintetico_vs_real"]
            lines += ["", f"Proxy sintético de `{aid}` frente al real (solapamiento, rendimientos mensuales): correlación "
                      f"{t['correlacion']:.3f}, tracking error {t['tracking_error_anual']:.2%}/año, "
                      f"diferencia de CAGR {t['diferencia_cagr']:+.2%}/año."]
    (ROOT / "data" / "validacion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
