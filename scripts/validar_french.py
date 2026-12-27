"""Valida los factores diarios de Kenneth French (mercado de EE. UU. y letra a 1 mes).

Uso (desde la raíz de inversion-lab):  python scripts/validar_french.py [--refresh]

1. Calendario: versión, primera y última fecha, sesiones, huecos de más de 5 días naturales, sábados.
2. Diario encadenado por meses frente al fichero mensual (r_mkt y rf).
3. Mercado de French frente a ^GSPC (desde 1928) y ^SP500TR (desde 1988), mensual.
4. r_mkt en tres días extremos, junto a ^GSPC.

Solo carga y compara datos: no simula ninguna estrategia.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from inversion_lab.data import get_series, load_french_daily, load_french_monthly

DIAS_EXTREMOS = ["1929-10-28", "1987-10-19", "2020-03-16"]


def anualizada(r: pd.Series, periodos: int = 12) -> float:
    """Rentabilidad anualizada de una serie de rentabilidades por periodo."""
    return float(np.prod(1 + r) ** (periodos / len(r)) - 1)


def calendario(d: pd.DataFrame) -> None:
    idx = d.index
    saltos = pd.Series(idx[1:] - idx[:-1], index=idx[1:]).dt.days
    huecos = saltos[saltos > 5]
    sabados = idx[idx.day_of_week == 5]
    print("## 1. Calendario")
    print(f"Versión: {d.attrs['version']}")
    print(f"Primera: {idx[0].date()}  Última: {idx[-1].date()}  Sesiones: {len(idx)}")
    print(f"Huecos de más de 5 días naturales: {len(huecos)}")
    for fin, dias in huecos.items():
        inicio = idx[idx.get_loc(fin) - 1]
        print(f"  {inicio.date()} -> {fin.date()}  ({dias} días)")
    print(f"Sesiones en sábado: {len(sabados)}", end="")
    if len(sabados):
        print(f" (de {sabados[0].date()} a {sabados[-1].date()})")
    else:
        print()
    print(f"Sesiones en domingo: {int((idx.day_of_week == 6).sum())}")
    print()


def encadenado(d: pd.DataFrame, m: pd.DataFrame) -> None:
    print("## 2. Diario encadenado por meses frente al fichero mensual")
    print("| serie | meses | dif. media (pb) | dif. media abs. (pb) | dif. máx. abs. (pb) | mes | "
          "anualizada diario | anualizada mensual | dif. (pb/año) |")
    print("|---|---|---|---|---|---|---|---|---|")
    difs = {}
    for col in ("r_mkt", "rf"):
        cadena = (1 + d[col]).groupby(d.index.to_period("M")).prod() - 1
        mensual = m[col].copy()
        mensual.index = mensual.index.to_period("M")
        comun = cadena.index.intersection(mensual.index)
        dif = cadena[comun] - mensual[comun]
        difs[col] = dif
        i_max = dif.abs().idxmax()
        a_d, a_m = anualizada(cadena[comun]), anualizada(mensual[comun])
        print(f"| {col} | {len(comun)} ({comun[0]}–{comun[-1]}) | {dif.mean() * 1e4:+.2f} | "
              f"{dif.abs().mean() * 1e4:.2f} | {dif.abs().max() * 1e4:.1f} | {i_max} "
              f"({cadena[i_max]:+.4%} vs {mensual[i_max]:+.4%}) | {a_d:.4%} | {a_m:.4%} | "
              f"{(a_d - a_m) * 1e4:+.1f} |")
    print()
    print("RF diario redondeado a 2 decimales (en %): valores distintos =",
          sorted(np.round(d["rf"].unique() * 100, 4).tolist()))
    cero = (d["rf"].groupby(d.index.to_period("M")).max() == 0)
    mensual_rf = m["rf"].copy()
    mensual_rf.index = mensual_rf.index.to_period("M")
    print(f"Meses con rf diario = 0 todos los días y rf mensual > 0: "
          f"{int((cero & (mensual_rf.reindex(cero.index) > 0)).sum())}")
    print(f"Meses con |dif. r_mkt| > 15 pb: {int((difs['r_mkt'].abs() > 15e-4).sum())}")
    print()
    print("Diferencia media por década (diario encadenado − mensual, pb/año ≈ media mensual × 12):")
    print("| década | rf | r_mkt |")
    print("|---|---|---|")
    for dec, grupo in difs["rf"].groupby((difs["rf"].index.year // 10) * 10):
        mkt = difs["r_mkt"][grupo.index]
        print(f"| {dec}s | {grupo.mean() * 12e4:+.1f} | {mkt.mean() * 12e4:+.1f} |")
    print()


def fin_de_mes(s: pd.Series) -> pd.Series:
    """Último valor de cada mes, indexado por mes."""
    return s.groupby(s.index.to_period("M")).last()


def frente_a_yahoo(d: pd.DataFrame) -> None:
    print("## 3. Mercado de French frente a Yahoo (rentabilidades mensuales, cierres de fin de mes)")
    print("| serie | periodo | meses | correlación | anualizada French | anualizada Yahoo | dif. (pp/año) |")
    print("|---|---|---|---|---|---|---|")
    french = fin_de_mes(d["tr_mkt"])
    for ticker, desde in (("^GSPC", "1928-01-01"), ("^SP500TR", "1988-01-01")):
        yahoo, fuente = get_series(ticker, start=desde)
        yahoo = fin_de_mes(yahoo.dropna())
        # Meses comunes; el primer fin de mes es la base y la primera rentabilidad es la del mes siguiente.
        comun = french.index.intersection(yahoo.index)
        if not all((b - a).n == 1 for a, b in zip(comun[:-1], comun[1:])):
            print(f"  aviso: {ticker} tiene meses sin datos en el periodo común")
        rf_ = french[comun].pct_change().dropna()
        ry = yahoo[comun].pct_change().dropna()
        a_f, a_y = anualizada(rf_), anualizada(ry)
        print(f"| {ticker} ({fuente}) | {comun[1]}–{comun[-1]} | {len(rf_)} | {rf_.corr(ry):.4f} | "
              f"{a_f:.2%} | {a_y:.2%} | {(a_f - a_y) * 100:+.2f} |")
    print()


def dias_extremos(d: pd.DataFrame) -> None:
    print("## 4. Días extremos")
    gspc, _ = get_series("^GSPC", start="1928-01-01")
    r_gspc = gspc.dropna().pct_change()
    print("| día | r_mkt French | ^GSPC (precio) |")
    print("|---|---|---|")
    for dia in DIAS_EXTREMOS:
        t = pd.Timestamp(dia)
        rf_ = d["r_mkt"].get(t, np.nan)
        rg = r_gspc.get(t, np.nan)
        print(f"| {dia} | {rf_:+.2%} | {rg:+.2%} |")
    print()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="vuelve a descargar los zips de French")
    args = ap.parse_args()
    d = load_french_daily(refresh=args.refresh)
    m = load_french_monthly(refresh=args.refresh)
    calendario(d)
    encadenado(d, m)
    frente_a_yahoo(d)
    dias_extremos(d)


if __name__ == "__main__":
    main()
