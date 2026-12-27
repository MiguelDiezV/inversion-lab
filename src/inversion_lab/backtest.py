"""Simulación de aportaciones mensuales: núcleo fijo (A) y núcleo + satélite (B).

Convenciones:
- Se aporta el primer día laborable de cada mes y se compra al cierre de ese día.
- Las señales del satélite usan precios hasta el día anterior (ver `signals.py`).
- Nunca se vende: todas las estrategias son de acumulación (sin efecto fiscal hasta el final).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from . import metrics as M
from .signals import Features, Rule, select

Selector = Callable[[pd.Timestamp], list[str]]


@dataclass
class Fees:
    pct: float = 0.0
    minimum: float = 0.0
    maximum: float = 0.0  # 0 = sin máximo

    def cost(self, amount: float) -> float:
        if amount <= 0:
            return 0.0
        fee = max(amount * self.pct, self.minimum)
        if self.maximum > 0:
            fee = min(fee, self.maximum)
        return fee


def fees_from_config(cfg: dict) -> dict[str, Fees]:
    c = cfg["comisiones"]
    return {k: Fees(v["pct"], v["minimo"], v["maximo"]) for k, v in c.items()}


@dataclass
class SimConfig:
    contribution: float
    core_weights: dict[str, float]          # p. ej. {"world": 0.8, "em": 0.2}
    btc_weight: float = 0.0                 # peso de BTC dentro del núcleo cuando está disponible
    btc_start: pd.Timestamp | None = None
    vehicles: dict[str, str] = field(default_factory=dict)  # activo -> "fondo" | "etf"
    fees: dict[str, Fees] = field(default_factory=dict)
    cash_rate: float = 0.0                  # rentabilidad anual de la liquidez


@dataclass
class SimResult:
    values: pd.Series        # valor diario de la cartera (incluye liquidez)
    flows: pd.Series         # aportaciones (positivas) en las fechas de aportación
    units: pd.DataFrame      # participaciones tras cada aportación
    cash: pd.Series          # liquidez diaria
    trades: pd.DataFrame     # date, asset, amount, fee, price, part
    decisions: pd.DataFrame  # por mes: activos del satélite elegidos y si se usó el fallback
    final_holdings: pd.Series = field(default_factory=pd.Series)  # valor en € por activo el último día

    @property
    def end_date(self) -> pd.Timestamp:
        return self.values.index[-1]

    @property
    def final_value(self) -> float:
        return float(self.values.iloc[-1])

    @property
    def total_contributed(self) -> float:
        return float(self.flows.sum())


def contribution_dates(prices: pd.DataFrame, start, end, required: list[str]) -> pd.DatetimeIndex:
    """Primer día laborable de cada mes con precio para todos los activos `required`."""
    p = prices.loc[pd.Timestamp(start): pd.Timestamp(end), required].dropna()
    if p.empty:
        return pd.DatetimeIndex([])
    s = pd.Series(p.index, index=p.index)
    firsts = s.groupby([p.index.year, p.index.month]).min()
    return pd.DatetimeIndex(firsts.values)


def first_month_sessions(prices: pd.Series) -> pd.DatetimeIndex:
    """Primera sesión de cada mes de una serie (contribution_dates), sin el primer mes si la serie
    empieza después de su primer día hábil (ese mes no tiene su primera sesión real)."""
    idx = prices.dropna().index
    if len(idx) == 0:
        return pd.DatetimeIndex([])
    first = contribution_dates(prices.to_frame("p"), idx[0], idx[-1], ["p"])
    if idx[0] > pd.offsets.BMonthBegin().rollback(idx[0]):
        first = first[1:]
    return first


def core_weights_on(date: pd.Timestamp, cfg: SimConfig, prices: pd.DataFrame) -> dict[str, float]:
    """Pesos del núcleo en una fecha: 80/20 y, si hay BTC, BTC toma su peso del total."""
    w = dict(cfg.core_weights)
    total = sum(w.values())
    w = {k: v / total for k, v in w.items()}
    if (cfg.btc_weight > 0 and cfg.btc_start is not None and date >= cfg.btc_start
            and "btc" in prices.columns and not np.isnan(prices.at[date, "btc"])):
        w = {k: v * (1 - cfg.btc_weight) for k, v in w.items()}
        w["btc"] = cfg.btc_weight
    return w


def simulate(prices: pd.DataFrame, cfg: SimConfig, start, end, core_pct: float = 1.0,
             selector: Selector | None = None, fallback_for: Callable[[pd.Timestamp], str] | None = None,
             ) -> SimResult:
    """Simula aportaciones mensuales entre `start` y `end`.

    core_pct: fracción de la aportación al núcleo (1.0 = estrategia A).
    selector(date) -> lista de activos del satélite a comprar ese mes (vacía = sin señal).
    fallback_for(date) -> "cash" | "core": qué hacer con el satélite si no hay señal.
    """
    core_assets = list(cfg.core_weights)
    dates = contribution_dates(prices, start, end, core_assets)
    if len(dates) == 0:
        raise ValueError("No hay fechas de aportación en el periodo")
    end_ts = prices.loc[: pd.Timestamp(end)].index[-1]

    units = pd.Series(0.0, index=prices.columns)
    cash = 0.0
    unit_rows, cash_rows, trades, decisions = [], [], [], []
    prev_date = None
    daily_cash_factor = (1 + cfg.cash_rate) ** (1 / 365.0)

    def buy(date, asset, amount, part):
        vehicle = cfg.vehicles.get(asset, "etf")
        fee = cfg.fees.get(vehicle, Fees()).cost(amount)
        price = prices.at[date, asset]
        if amount <= fee or np.isnan(price):
            return False
        units[asset] += (amount - fee) / price
        trades.append({"date": date, "asset": asset, "amount": amount, "fee": fee,
                       "price": price, "part": part})
        return True

    for d in dates:
        if prev_date is not None and cfg.cash_rate:
            cash *= daily_cash_factor ** (d - prev_date).days
        prev_date = d
        contrib = cfg.contribution
        core_amount = contrib * core_pct
        sat_amount = contrib - core_amount + cash
        cash = 0.0
        chosen: list[str] = []
        used_fallback = None
        if core_pct < 1.0 and selector is not None:
            chosen = [a for a in selector(d) if not np.isnan(prices.at[d, a])]
            if not chosen:
                used_fallback = fallback_for(d) if fallback_for else "cash"
                if used_fallback == "core":
                    core_amount += sat_amount
                else:
                    cash = sat_amount
                sat_amount = 0.0
        elif core_pct < 1.0:
            core_amount += sat_amount
            sat_amount = 0.0

        for asset, w in core_weights_on(d, cfg, prices).items():
            buy(d, asset, core_amount * w, "nucleo")
        if chosen:
            per = sat_amount / len(chosen)
            for a in chosen:
                if not buy(d, a, per, "satelite"):
                    cash += per  # importe menor que la comisión: queda en liquidez
        unit_rows.append(units.copy().rename(d))
        cash_rows.append((d, cash))
        decisions.append({"date": d, "satelite": ",".join(chosen), "fallback": used_fallback or ""})

    units_df = pd.DataFrame(unit_rows)
    day_index = prices.loc[dates[0]:end_ts].index
    held = units_df.reindex(day_index).ffill()
    px = prices.loc[day_index].ffill()
    asset_values = (held * px.fillna(0.0)).sum(axis=1)
    cash_s = pd.Series(dict(cash_rows)).reindex(day_index).ffill()
    if cfg.cash_rate:
        last_contrib = pd.Series(day_index, index=day_index).where(day_index.isin(dates)).ffill()
        days = (pd.Series(day_index, index=day_index) - last_contrib).dt.days
        cash_s = cash_s * daily_cash_factor ** days
    values = asset_values + cash_s
    flows = pd.Series(cfg.contribution, index=dates)
    trades_df = pd.DataFrame(trades, columns=["date", "asset", "amount", "fee", "price", "part"])
    final_holdings = (held.iloc[-1] * px.iloc[-1]).fillna(0.0)
    final_holdings = final_holdings[final_holdings > 0]
    return SimResult(values, flows, units_df, cash_s, trades_df, pd.DataFrame(decisions).set_index("date"),
                     final_holdings)


def rule_selector(features: Features, candidates: list[str], rule_for: Callable[[pd.Timestamp], Rule],
                  min_history: int = 252) -> Selector:
    """Selector a partir de una regla (fija o que cambia con la fecha, p. ej. walk-forward)."""
    def _sel(date: pd.Timestamp) -> list[str]:
        return select(features, date, rule_for(date), candidates, min_history)
    return _sel


def summarize(res: SimResult, name: str = "") -> dict:
    """Métricas principales de una simulación."""
    rets = M.twr_returns(res.values, res.flows)
    idx = M.wealth_index(rets)
    dd = M.max_drawdown(idx)
    sat = res.trades[res.trades["part"] == "satelite"]
    return {
        "estrategia": name,
        "inicio": res.flows.index[0].date(),
        "fin": res.end_date.date(),
        "aportado": res.total_contributed,
        "valor_final": res.final_value,
        "xirr": M.xirr_from_flows(res.flows, res.final_value, res.end_date),
        "cagr_twr": M.cagr(rets),
        "volatilidad": M.annual_volatility(rets),
        "max_caida": dd.max_drawdown,
        "max_caida_inicio": dd.peak.date() if dd.peak is not None else None,
        "max_caida_fondo": dd.trough.date() if dd.trough is not None else None,
        "dias_recuperacion": dd.recovery_days,
        "dias_bajo_agua": dd.underwater_days,
        "sharpe": M.sharpe_ratio(rets),
        "operaciones": int(len(res.trades)),
        "operaciones_satelite": int(len(sat)),
        "comisiones": float(res.trades["fee"].sum()),
        "liquidez_final": float(res.cash.iloc[-1]),
        "meses_sin_senal": int((res.decisions["fallback"] != "").sum()),
        "peso_btc_final": float(res.final_holdings.get("btc", 0.0) / res.final_value),
        "peso_satelite_final": float(res.final_holdings[[a for a in res.final_holdings.index
                                                         if a not in ("world", "em", "btc")]].sum()
                                     / res.final_value),
    }


def value_at(res: SimResult, date) -> tuple[pd.Series, float, pd.Timestamp]:
    """Flujos hasta `date` (exclusive) y valor de la cartera el último día antes de `date`."""
    date = pd.Timestamp(date)
    v = res.values.loc[: date - pd.Timedelta(days=1)]
    flows = res.flows.loc[: v.index[-1]]
    return flows, float(v.iloc[-1]), v.index[-1]


def xirr_until(res: SimResult, date) -> float:
    flows, val, last = value_at(res, date)
    return M.xirr_from_flows(flows, val, last)
