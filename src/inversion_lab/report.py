"""Gráficos e informe del backtest (Fase 3). Todas las cifras salen de `resultados/`."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import metrics as M  # noqa: E402
from .fmt import num, pct, pts  # noqa: E402,F401

# Paleta validada (dataviz/validate_palette.js): A azul, B naranja; texto y rejilla neutros.
COLOR_A = "#257de0"
COLOR_B = "#f47230"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
NEUTRAL = "#9c9c9c"


def _style(ax, title: str | None = None):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK_2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, loc="left", fontsize=11, color=INK)


def _eur(x, _=None):
    return f"{x:,.0f} €".replace(",", ".")


def _pct(x, _=None):
    return f"{x * 100:.0f} %"


def load(results_dir: Path, prefix: str) -> dict:
    """Lee los resultados de la Fase 2 con un prefijo dado ('principal', 'sin_btc')."""
    r = results_dir
    out = {
        "oos": pd.read_csv(r / f"{prefix}_fuera_de_muestra.csv"),
        "full": pd.read_csv(r / f"{prefix}_periodo_completo.csv"),
        "wf": pd.read_csv(r / f"{prefix}_walkforward_reglas.csv"),
        "rolling": pd.read_csv(r / f"{prefix}_ventanas_moviles.csv"),
        "fiscal": pd.read_csv(r / f"{prefix}_fiscal.csv"),
        "random": pd.read_csv(r / f"{prefix}_control_azar.csv")["xirr"].to_numpy(),
        "series": pd.read_csv(r / f"{prefix}_series.csv", parse_dates=["date"], index_col="date"),
        "flows": pd.read_csv(r / f"{prefix}_aportaciones.csv", parse_dates=["date"], index_col="date"),
        "grid": pd.read_csv(r / f"{prefix}_cuadricula_completa.csv"),
    }
    with open(r / f"{prefix}_veredicto.json", encoding="utf-8") as fh:
        out["verdict"] = json.load(fh)
    return out


def twr_index(values: pd.Series, flows: pd.Series) -> pd.Series:
    values = values.dropna()
    return M.wealth_index(M.twr_returns(values, flows.dropna()))


# ---------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------
def fig_value(data: dict[str, dict], path: Path) -> None:
    fig, axes = plt.subplots(1, len(data), figsize=(6.2 * len(data), 4), sharey=False)
    axes = np.atleast_1d(axes)
    for ax, (title, d) in zip(axes, data.items()):
        s, f = d["series"], d["flows"]
        a, b = s["A_oos"].dropna(), s["B_oos"].dropna()
        contrib = f["A_oos"].dropna().cumsum().reindex(a.index).ffill()
        ax.fill_between(contrib.index, 0, contrib.values, color=GRID, step="post",
                        label=f"Aportado: {_eur(contrib.iloc[-1])}")
        ax.plot(a.index, a.values, color=COLOR_A, lw=1.6, label=f"A · núcleo: {_eur(a.iloc[-1])}")
        ax.plot(b.index, b.values, color=COLOR_B, lw=1.6, ls=(0, (5, 2)),
                label=f"B · núcleo + satélite: {_eur(b.iloc[-1])}")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_eur))
        _style(ax, title)
        ax.legend(frameon=False, fontsize=9, loc="upper left", labelcolor=INK)
    fig.suptitle("Valor de la cartera fuera de muestra (100 €/mes desde ene-2014)", x=0.01, ha="left",
                 fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_drawdown(data: dict[str, dict], path: Path) -> None:
    fig, axes = plt.subplots(1, len(data), figsize=(6.2 * len(data), 3.6), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, (title, d) in zip(axes, data.items()):
        s, f = d["series"], d["flows"]
        for key, color, name, ls in (("A_oos", COLOR_A, "A · núcleo", "-"),
                                     ("B_oos", COLOR_B, "B · núcleo + satélite", (0, (5, 2)))):
            dd = M.drawdown_series(twr_index(s[key], f[key]))
            ax.plot(dd.index, dd.values, color=color, lw=1.5, ls=ls,
                    label=f"{name} (máx. {pct(dd.min(), 1)})")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_pct))
        ax.axhline(0, color=AXIS, lw=1)
        _style(ax, title)
        ax.legend(frameon=False, fontsize=9, loc="lower left", labelcolor=INK)
    fig.suptitle("Caída desde el máximo (rentabilidad ponderada por tiempo, sin efecto de las aportaciones)",
                 x=0.01, ha="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_rolling(data: dict[str, dict], path: Path, years: int = 3) -> None:
    fig, axes = plt.subplots(1, len(data), figsize=(6.2 * len(data), 3.8), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, (title, d) in zip(axes, data.items()):
        r = d["rolling"][d["rolling"]["años"] == years]
        diff = r["diferencia"].to_numpy() * 100
        colors = [COLOR_B if v > 0 else COLOR_A for v in diff]
        x = np.arange(len(r))
        ax.bar(x, diff, color=colors, width=0.7, edgecolor="white", linewidth=2)
        for xi, v in zip(x, diff):
            ax.annotate(num(v, 1, sign=True), (xi, v), xytext=(0, 3 if v >= 0 else -11),
                        textcoords="offset points", ha="center", fontsize=8, color=INK)
        ax.set_xticks(x, r["ventana"], rotation=45, ha="right")
        ax.margins(y=0.15)
        ax.axhline(0, color=INK_2, lw=1)
        ax.set_ylabel("B − A (puntos de XIRR anual)", color=INK_2, fontsize=9)
        wins = int((diff > 0).sum())
        _style(ax, f"{title}: B gana en {wins} de {len(diff)} ventanas")
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR_B), plt.Rectangle((0, 0), 1, 1, color=COLOR_A)]
    fig.legend(handles, ["gana B", "gana A"], frameon=False, loc="upper right", fontsize=9, ncol=2)
    fig.suptitle(f"XIRR por periodos: ventanas de {years} años aportando desde cero (fuera de muestra)",
                 x=0.01, ha="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_random(data: dict[str, dict], path: Path) -> None:
    fig, axes = plt.subplots(1, len(data), figsize=(6.2 * len(data), 3.6))
    axes = np.atleast_1d(axes)
    for ax, (title, d) in zip(axes, data.items()):
        rnd = d["random"] * 100
        xa = d["oos"].loc[0, "xirr"] * 100
        xb = d["oos"].loc[1, "xirr"] * 100
        ax.hist(rnd, bins=25, color=NEUTRAL, edgecolor="white", linewidth=1)
        ax.axvline(xa, color=COLOR_A, lw=2, label=f"A · núcleo ({num(xa)} %)")
        ax.axvline(xb, color=COLOR_B, lw=2, ls=(0, (5, 2)), label=f"B · reglas ({num(xb)} %)")
        share = (d["random"] < d["oos"].loc[1, "xirr"]).mean()
        _style(ax, f"{title}: B supera al {share * 100:.0f} % de los azares")
        ax.set_xlabel("XIRR anual (%) de B eligiendo los ETFs al azar", color=INK_2, fontsize=9)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: num(x, 1)))
        ax.legend(frameon=False, fontsize=9, labelcolor=INK)
    fig.suptitle("¿Eligen las reglas mejor que el azar? (mismas fechas y nº de compras, ETFs aleatorios)",
                 x=0.01, ha="left", fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_satellite_assets(data: dict[str, dict], trades: dict[str, pd.DataFrame], names: dict[str, str],
                         path: Path) -> None:
    """Dinero invertido por el satélite de B (walk-forward, fuera de muestra) en cada ETF."""
    fig, axes = plt.subplots(1, len(data), figsize=(6.2 * len(data), 4.2), sharex=False)
    axes = np.atleast_1d(axes)
    for ax, (title, _) in zip(axes, data.items()):
        t = trades[title]
        sat = t[(t["serie"] == "B_oos") & (t["part"] == "satelite")]
        by = sat.groupby("asset")["amount"].sum().sort_values()
        labels = [names.get(a, a) for a in by.index]
        ax.barh(labels, by.values, color=COLOR_B, height=0.6, edgecolor="white", linewidth=2)
        total = by.sum()
        for i, v in enumerate(by.values):
            ax.annotate(f"{_eur(v)} ({v / total * 100:.0f} %)", (v, i), xytext=(4, 0), textcoords="offset points",
                        va="center", fontsize=8, color=INK)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_eur))
        ax.set_xlim(0, by.max() * 1.35 if len(by) else 1)
        _style(ax, f"{title}: {len(sat)} compras, {_eur(total)}")
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
    fig.suptitle("¿Dónde fue el dinero del satélite? (B walk-forward, fuera de muestra)", x=0.01, ha="left",
                 fontsize=12, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Tablas en Markdown
# ---------------------------------------------------------------------------
def _fmt_days(x) -> str:
    return "no recuperada" if pd.isna(x) else f"{int(x)} días"


def comparison_table(df: pd.DataFrame) -> str:
    head = ("| estrategia | aportado | valor final | XIRR | vs A | volatilidad | máx. caída | "
            "recuperación | Sharpe | operaciones | comisiones | peso BTC al final | peso satélite al final |")
    lines = [head, "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, r in df.iterrows():
        lines.append(
            f"| {r['estrategia']} | {_eur(r['aportado'])} | {_eur(r['valor_final'])} | {pct(r['xirr'])} | "
            f"{pts(r['exceso_xirr'])} | {pct(r['volatilidad'], 1)} | {pct(r['max_caida'], 1)} | "
            f"{_fmt_days(r['dias_recuperacion'])} | {num(r['sharpe'])} | {int(r['operaciones'])} | "
            f"{_eur(r['comisiones'])} | {pct(r.get('peso_btc_final', float('nan')), 0)} | "
            f"{pct(r.get('peso_satelite_final', float('nan')), 0)} |")
    return "\n".join(lines)


def rolling_table(r: pd.DataFrame) -> str:
    lines = ["| ventana | años | XIRR A | XIRR B | B − A |", "|---|---:|---:|---:|---:|"]
    for _, x in r.iterrows():
        lines.append(f"| {x['ventana']} | {int(x['años'])} | {pct(x['xirr_A'])} | {pct(x['xirr_B'])} | "
                     f"{pts(x['diferencia'])} |")
    return "\n".join(lines)


def wf_table(wf: pd.DataFrame) -> str:
    lines = ["| año de prueba | regla elegida (con datos 2004 → año anterior) | XIRR de B en entreno | "
             "ventaja sobre A en entreno |",
             "|---|---|---:|---:|"]
    for _, x in wf.iterrows():
        lines.append(f"| {int(x['año'])} | {x['regla']} | {pct(x['xirr_entreno'])} | "
                     f"{pts(x['exceso_entreno'])} |")
    return "\n".join(lines)


def fiscal_table(f: pd.DataFrame) -> str:
    lines = ["| estrategia | valor bruto | ganancia | IRPF estimado | tipo efectivo | valor neto |",
             "|---|---:|---:|---:|---:|---:|"]
    for _, x in f.iterrows():
        lines.append(f"| {x['estrategia']} | {_eur(x['valor_bruto'])} | {_eur(x['ganancia'])} | "
                     f"{_eur(x['impuesto'])} | {pct(x['tipo_efectivo'], 1)} | {_eur(x['valor_neto_total'])} |")
    return "\n".join(lines)


def conclusion(main: dict, nobtc: dict) -> list[str]:
    """Conclusión en 5 líneas, construida solo con los números calculados."""
    v = main["verdict"]
    o, n = main["oos"], nobtc["oos"]
    ex, exn = o.loc[1, "exceso_xirr"], n.loc[1, "exceso_xirr"]
    r3 = main["rolling"][main["rolling"]["años"] == 3]
    r3n = nobtc["rolling"][nobtc["rolling"]["años"] == 3]
    wins, winsn = int((r3["diferencia"] > 0).sum()), int((r3n["diferencia"] > 0).sum())
    best_full = main["full"].loc[2, "exceso_xirr"]
    period = f"{v['parametros']['oos_start'][:7]} → {v['parametros']['end'][:7]}"
    core = f"{v['parametros']['core_pct'] * 100:.0f} %"
    if abs(exn) < 0.0025:
        nob = "empate práctico"
    else:
        nob = "ventaja de B" if exn > 0 else "desventaja de B"
    if ex < 0 and (exn - ex) > 0.5 * abs(ex):
        line2 = (f"2. Como sin Bitcoin la diferencia casi desaparece, la desventaja con Bitcoin se debe sobre todo a "
                 f"que el núcleo de B es el {core} y lleva menos Bitcoin, no a que el satélite elija mal.")
    else:
        line2 = (f"2. Con y sin Bitcoin el resultado va en la misma dirección ({pts(ex)} y {pts(exn)}), así que no "
                 f"es un efecto del Bitcoin.")
    worse = n.loc[1, "max_caida"] < n.loc[0, "max_caida"]
    sharpe_not_better = (o.loc[1, "sharpe"] <= o.loc[0, "sharpe"] + 0.01
                         and n.loc[1, "sharpe"] <= n.loc[0, "sharpe"] + 0.01)
    line3 = (f"3. Riesgo: con Bitcoin B cae menos ({pct(o.loc[1, 'max_caida'], 1)} vs "
             f"{pct(o.loc[0, 'max_caida'], 1)}); sin Bitcoin cae {'más' if worse else 'menos'} "
             f"({pct(n.loc[1, 'max_caida'], 1)} vs {pct(n.loc[0, 'max_caida'], 1)}). ")
    line3 += ("El Sharpe no mejora en ninguno de los dos casos." if sharpe_not_better else
              f"Sharpe B/A: {num(o.loc[1, 'sharpe'])}/{num(o.loc[0, 'sharpe'])} con Bitcoin y "
              f"{num(n.loc[1, 'sharpe'])}/{num(n.loc[0, 'sharpe'])} sin él.")
    stable = max(wins / len(r3), winsn / len(r3n)) >= 0.6
    lines = [
        f"1. **Fuera de muestra ({period}), B {'gana' if ex > 0 else 'pierde'} frente a A: {pts(ex)} de XIRR "
        f"anual** ({pct(o.loc[1, 'xirr'])} frente a {pct(o.loc[0, 'xirr'])}); sin Bitcoin, {pts(exn)}: {nob}.",
        line2,
        line3,
        f"4. **{'Es razonablemente estable' if stable else 'No es estable'}**: B gana en {wins} de {len(r3)} "
        f"ventanas de 3 años con Bitcoin y en {winsn} de {len(r3n)} sin él; incluso la mejor regla elegida a "
        f"posteriori solo gana {pts(best_full)} al año en todo el periodo 2004-2026.",
        "5. **El satélite no se justifica**: aportar siempre al núcleo da lo mismo o más, con menos trabajo, menos "
        "comisiones y sin ETFs que no admiten traspaso."
        if not v["satelite_validado"] else
        "5. **El satélite cumple los criterios fijados de antemano**, pero la ventaja debe vigilarse cada año.",
    ]
    return lines
