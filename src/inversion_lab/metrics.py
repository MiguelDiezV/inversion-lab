"""Métricas de rendimiento y riesgo para carteras con aportaciones periódicas."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import brentq

TRADING_DAYS = 252


def xirr(dates, amounts) -> float:
    """TIR anual con fechas irregulares (convención: aportaciones negativas, valor final positivo).

    Resuelve sum(a_i / (1 + r) ** (dias_i / 365)) = 0.
    """
    dates = pd.to_datetime(pd.Index(dates))
    amounts = np.asarray(amounts, dtype=float)
    if len(dates) != len(amounts) or len(amounts) < 2:
        raise ValueError("Se necesitan al menos dos flujos con sus fechas")
    if not (amounts > 0).any() or not (amounts < 0).any():
        raise ValueError("Debe haber flujos positivos y negativos")
    t = (dates - dates.min()).days.to_numpy() / 365.0

    def npv(rate: float) -> float:
        return float(np.sum(amounts / (1.0 + rate) ** t))

    lo, hi = -0.9999, 10.0
    # Ampliamos el intervalo superior si hiciera falta (rentabilidades extremas, p. ej. Bitcoin).
    while npv(hi) > 0 and hi < 1e6:
        hi *= 10
    return float(brentq(npv, lo, hi, xtol=1e-10, maxiter=500))


def xirr_from_flows(flows: pd.Series, final_value: float, final_date) -> float:
    """XIRR a partir de una serie de aportaciones (positivas) y el valor final."""
    flows = flows[flows != 0]
    dates = list(flows.index) + [pd.Timestamp(final_date)]
    amounts = list(-flows.values) + [final_value]
    return xirr(dates, amounts)


def twr_returns(values: pd.Series, flows: pd.Series) -> pd.Series:
    """Rendimientos diarios ponderados por tiempo (neutraliza las aportaciones).

    r_t = (V_t - F_t) / V_{t-1} - 1, con F_t la aportación del día t (invertida al cierre).
    """
    flows = flows.reindex(values.index, fill_value=0.0)
    prev = values.shift(1)
    r = (values - flows) / prev - 1.0
    return r[prev > 0].dropna()


def wealth_index(returns: pd.Series) -> pd.Series:
    return (1.0 + returns).cumprod()


@dataclass
class Drawdown:
    max_drawdown: float          # negativa, p. ej. -0.35
    peak: pd.Timestamp | None
    trough: pd.Timestamp | None
    recovery: pd.Timestamp | None   # None si no se ha recuperado
    recovery_days: int | None       # días naturales desde el mínimo hasta recuperar el máximo
    underwater_days: int | None     # días naturales desde el máximo hasta recuperarlo


def max_drawdown(index: pd.Series) -> Drawdown:
    """Máxima caída de un índice de riqueza y su tiempo de recuperación."""
    index = index.dropna()
    if index.empty:
        return Drawdown(0.0, None, None, None, None, None)
    running_max = index.cummax()
    dd = index / running_max - 1.0
    trough = dd.idxmin()
    mdd = float(dd.loc[trough])
    if mdd == 0:
        return Drawdown(0.0, None, None, None, 0, 0)
    peak = index.loc[:trough].idxmax()
    after = index.loc[trough:]
    recovered = after[after >= index.loc[peak]]
    if recovered.empty:
        return Drawdown(mdd, peak, trough, None, None, None)
    rec = recovered.index[0]
    return Drawdown(mdd, peak, trough, rec, (rec - trough).days, (rec - peak).days)


def drawdown_series(index: pd.Series) -> pd.Series:
    return index / index.cummax() - 1.0


def annual_volatility(returns: pd.Series) -> float:
    return float(returns.std() * np.sqrt(TRADING_DAYS))


def sharpe_ratio(returns: pd.Series, rf_annual: float = 0.0) -> float:
    """Sharpe anualizado con tipo libre de riesgo constante (por defecto 0)."""
    excess = returns - rf_annual / TRADING_DAYS
    sd = excess.std()
    return float(excess.mean() / sd * np.sqrt(TRADING_DAYS)) if sd > 0 else float("nan")


def cagr(returns: pd.Series) -> float:
    if returns.empty:
        return float("nan")
    years = len(returns) / TRADING_DAYS
    return float(wealth_index(returns).iloc[-1] ** (1 / years) - 1)
