"""Análisis de sensibilidad: ¿se mantiene la conclusión al cambiar los supuestos?

Uso:  python scripts/sensibilidad.py      (tarda ~15 minutos)
Escribe resultados/sensibilidad.csv, informes/figuras/sensibilidad.png e informes/_sensibilidad.md
(esta última se incorpora a informes/backtest.md al ejecutar scripts/fase3_informe.py).
"""
from __future__ import annotations

import copy
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from inversion_lab.backtest import Fees  # noqa: E402
from inversion_lab.config import ROOT, load_config  # noqa: E402
from inversion_lab.data import load_prices  # noqa: E402
from inversion_lab.experiment import run_experiment  # noqa: E402
from inversion_lab.fmt import pct, pts  # noqa: E402
from inversion_lab.report import AXIS, GRID, INK, INK_2, _style  # noqa: E402
from inversion_lab.signals import compute_features  # noqa: E402

N_RANDOM = 50  # menos simulaciones al azar que en el experimento principal (por tiempo)


def scenarios(cfg: dict) -> list[dict]:
    base_fees = cfg["comisiones"]["etf"]
    out = []
    for sat in (0.05, 0.10, 0.15, 0.20):
        out.append({"dimension": "% satélite", "escenario": f"{sat * 100:.0f} %", "core_pct": 1 - sat,
                    "base": sat == 0.15})
    for y in (2010, 2012, 2014, 2016, 2018):
        out.append({"dimension": "inicio del periodo de prueba", "escenario": str(y),
                    "oos_start": f"{y}-01-01", "base": y == 2014})
    fee_cases = [
        ("sin comisiones", Fees(0.0, 0.0, 0.0)),
        ("0,12 % sin mínimo (plan Premium)", Fees(base_fees["pct"], 0.0, base_fees["maximo"])),
        ("0,12 % con mínimo 1 € (MyInvestor)", Fees(base_fees["pct"], base_fees["minimo"], base_fees["maximo"])),
        ("0,25 % con mínimo 3 € (broker caro)", Fees(0.0025, 3.0, 0.0)),
    ]
    for name, f in fee_cases:
        out.append({"dimension": "comisiones ETF/ETP", "escenario": name, "fees": {"etf": f},
                    "base": "MyInvestor" in name})
    out.append({"dimension": "liquidez remunerada", "escenario": "2 % anual", "cash_rate": 0.02, "base": False})
    return out


def run_all() -> pd.DataFrame:
    cfg = load_config()
    prices = load_prices()
    features = compute_features(prices)
    rows = []
    for sc in scenarios(cfg):
        for btc in (True, False):
            c = copy.deepcopy(cfg)
            if "cash_rate" in sc:
                c["simulacion"]["liquidez_rentabilidad_anual"] = sc["cash_rate"]
            t0 = time.time()
            exp = run_experiment(c, prices, features, include_btc=btc, core_pct=sc.get("core_pct"),
                                 oos_start=sc.get("oos_start"), fees_override=sc.get("fees"),
                                 n_random=N_RANDOM, with_variants=False)
            ch = exp.verdict["comprobaciones"]
            o = exp.oos_table
            rows.append({
                "dimension": sc["dimension"], "escenario": sc["escenario"], "base": sc["base"],
                "bitcoin": "con" if btc else "sin",
                "xirr_A": o.loc[0, "xirr"], "xirr_B": o.loc[1, "xirr"], "exceso_xirr": ch["exceso_xirr"]["valor"],
                "exceso_regla_fija": o.loc[2, "exceso_xirr"],
                "victorias_3a": ch["tasa_victorias_3a"]["valor"], "caida_peor_en": ch["caida_peor_en"]["valor"],
                "percentil_azar": ch["percentil_frente_azar"]["valor"], "validado": exp.verdict["satelite_validado"],
                "mejor_a_posteriori": exp.full_table.loc[2, "exceso_xirr"],
            })
            print(f"{sc['dimension']:>30} | {sc['escenario']:<36} | BTC {'sí' if btc else 'no'} | "
                  f"exceso {rows[-1]['exceso_xirr'] * 100:+.2f} pp | victorias {rows[-1]['victorias_3a']:.0%} | "
                  f"validado {rows[-1]['validado']} | {time.time() - t0:.0f}s", flush=True)
    return pd.DataFrame(rows)


def figure(df: pd.DataFrame, path: Path) -> None:
    """Exceso de XIRR de B sobre A por escenario (puntos), con y sin Bitcoin."""
    df = df.copy()
    df["label"] = df["dimension"] + ": " + df["escenario"]
    labels = list(dict.fromkeys(df["label"]))
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(labels) + 1.4))
    y = {lab: i for i, lab in enumerate(reversed(labels))}
    # Colores neutros: en el resto del informe azul = A y naranja = B; aquí la serie es "con/sin Bitcoin".
    for btc, face, edge, marker, off in (("con", INK, "white", "o", 0.12), ("sin", "white", INK, "s", -0.12)):
        sub = df[df["bitcoin"] == btc]
        ax.scatter(sub["exceso_xirr"] * 100, [y[lab] + off for lab in sub["label"]], facecolor=face,
                   edgecolor=edge, marker=marker, s=46, zorder=3, linewidth=1.5, label=f"{btc} Bitcoin")
    ax.axvline(0, color=INK_2, lw=1)
    ax.axvline(0.25, color=AXIS, lw=1, ls=(0, (3, 3)))
    ax.text(0.27, len(labels) - 0.4, "umbral exigido\n(+0,25 pp)", fontsize=8, color=INK_2, va="top")
    ax.set_yticks(list(y.values()), [lab + ("  ◀ base" if df[df["label"] == lab]["base"].any() else "")
                                     for lab in y.keys()], fontsize=9)
    for i in range(len(labels)):
        if i % 2 == 0:
            ax.axhspan(i - 0.5, i + 0.5, color=GRID, alpha=0.35, lw=0)
    ax.set_xlabel("B − A: puntos de XIRR anual fuera de muestra (a la derecha de 0 gana el satélite)",
                  color=INK_2, fontsize=9)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda x, _: f"{x:+.2f}".replace(".", ",").replace("-", "−")))
    _style(ax, "Sensibilidad: ventaja del satélite al cambiar cada supuesto")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.05 - 0.9 / len(labels)),
              ncol=2, labelcolor=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def caveat_lines(df: pd.DataFrame) -> list[str]:
    """Escenarios en que B supera el umbral de ventaja: dónde se debilita la conclusión y por qué no basta."""
    above = df[df["exceso_xirr"] >= 0.0025]
    if above.empty:
        return ["- En ningún escenario B supera el umbral de ventaja: la conclusión se mantiene en todos."]
    out = ["- **Dónde se debilita la conclusión**: B supera el umbral de +0,25 pp en:"]
    for _, r in above.iterrows():
        fails = []
        if r["victorias_3a"] < 0.6:
            fails.append(f"solo gana en el {pct(r['victorias_3a'], 0)} de las ventanas de 3 años")
        if r["caida_peor_en"] > 0.02:
            fails.append(f"su máxima caída es {pts(r['caida_peor_en'], 1)} peor")
        if r["percentil_azar"] < 0.75:
            fails.append(f"solo supera al {pct(r['percentil_azar'], 0)} de las selecciones al azar")
        out.append(f"  - {r['dimension']} = {r['escenario']}, {r['bitcoin']} Bitcoin: {pts(r['exceso_xirr'])}"
                   + (f"; pero {', '.join(fails)}." if fails else "."))
    out.append("  Es decir, la ventaja aparece con periodos de prueba más cortos y recientes, en los que pesa más la "
               "caída de 2020 (la ventana 2020-2022 es la única de 3 años en que B gana con claridad, ver sección 3); "
               "no se repite en el resto de ventanas.")
    return out


def markdown(df: pd.DataFrame) -> str:
    n = len(df)
    nval = int(df["validado"].sum())
    npos = int((df["exceso_xirr"] > 0).sum())
    nthr = int((df["exceso_xirr"] >= 0.0025).sum())
    best = df.loc[df["exceso_xirr"].idxmax()]
    worst = df.loc[df["exceso_xirr"].idxmin()]
    lines = [
        "## 9. Análisis de sensibilidad",
        "",
        "Se repite el experimento completo (cuadrícula, walk-forward, ventanas y control al azar con "
        f"{N_RANDOM} simulaciones) cambiando un supuesto cada vez. Generado por `scripts/sensibilidad.py`.",
        "",
        f"- De {n} combinaciones (escenario × con/sin Bitcoin), B gana a A en **{npos}**, supera el umbral de "
        f"+0,25 pp en **{nthr}** y cumple todos los criterios en **{nval}**.",
        f"- Mejor caso para el satélite: {best['dimension']} = {best['escenario']} ({best['bitcoin']} Bitcoin), "
        f"{pts(best['exceso_xirr'])}, ganando en el {pct(best['victorias_3a'], 0)} de las ventanas de 3 años.",
        f"- Peor caso: {worst['dimension']} = {worst['escenario']} ({worst['bitcoin']} Bitcoin), "
        f"{pts(worst['exceso_xirr'])}.",
        *caveat_lines(df),
        "",
        "![Sensibilidad](figuras/sensibilidad.png)",
        "",
        "| supuesto | escenario | Bitcoin | XIRR A | XIRR B | B − A | B − A (regla fija) | ventanas 3 a ganadas | "
        "supera al azar | ¿validado? |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for _, r in df.iterrows():
        lines.append(f"| {r['dimension']} | {r['escenario']}{' (base)' if r['base'] else ''} | {r['bitcoin']} | "
                     f"{pct(r['xirr_A'])} | {pct(r['xirr_B'])} | {pts(r['exceso_xirr'])} | "
                     f"{pts(r['exceso_regla_fija'])} | {pct(r['victorias_3a'], 0)} | {pct(r['percentil_azar'], 0)} | "
                     f"{'sí' if r['validado'] else 'no'} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out = ROOT / "resultados" / "sensibilidad.csv"
    if "--solo-informe" in sys.argv and out.exists():
        df = pd.read_csv(out)
    else:
        df = run_all()
        df.to_csv(out, index=False)
    figure(df, ROOT / "informes" / "figuras" / "sensibilidad.png")
    (ROOT / "informes" / "_sensibilidad.md").write_text(markdown(df), encoding="utf-8")
    print(markdown(df))


if __name__ == "__main__":
    main()
