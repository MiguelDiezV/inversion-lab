"""Reglas de "comprar barato" para el satélite.

Todas las características se calculan con precios **hasta el día anterior** a la fecha
de decisión (`shift(1)`): la decisión del día d nunca ve el precio de d ni posteriores.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

MONTH_DAYS = 21  # días laborables por mes (aprox.)


@dataclass(frozen=True)
class Rule:
    """Regla de selección del satélite.

    family:
      - "drawdown": caída desde el máximo de 252 días >= threshold; puntuación = caída.
      - "ma200": precio por debajo de su media de 200 días en >= threshold; puntuación = distancia.
      - "reversal": peor rendimiento de los últimos `months` meses; si `require_negative`,
        solo los que además van en negativo; puntuación = -rendimiento.
    top_k: número máximo de activos que se compran (a partes iguales).
    fallback: "cash" (se acumula en liquidez) o "core" (va al núcleo) si ningún activo cumple.
    """
    family: str
    threshold: float = 0.0
    months: int = 0
    require_negative: bool = False
    top_k: int = 1
    fallback: str = "cash"

    def label(self) -> str:
        if self.family == "drawdown":
            core = f"caída desde máx. 12 m ≥ {self.threshold * 100:.0f} %"
        elif self.family == "ma200":
            core = f"bajo media 200 d ≥ {self.threshold * 100:.0f} %"
        else:
            core = f"peor rend. {self.months} m" + (" y negativo" if self.require_negative else "")
        dest = "liquidez" if self.fallback == "cash" else "núcleo"
        if self.family == "reversal" and not self.require_negative:
            return f"{core}, compra {self.top_k}"
        return f"{core}, compra {self.top_k}, sin señal → {dest}"


@dataclass
class Features:
    """Características por día y activo, ya desplazadas un día (sin mirar al futuro)."""
    drawdown: pd.DataFrame
    ma_gap: pd.DataFrame
    returns: dict[int, pd.DataFrame] = field(default_factory=dict)
    history: pd.DataFrame | None = None  # nº de días con precio hasta el día anterior


def compute_features(prices: pd.DataFrame, months_list=(3, 6, 12), lookback: int = 252) -> Features:
    """Calcula las características para todos los días y las desplaza un día."""
    dd = 1.0 - prices / prices.rolling(lookback, min_periods=lookback).max()
    gap = 1.0 - prices / prices.rolling(200, min_periods=200).mean()
    rets = {m: prices / prices.shift(m * MONTH_DAYS) - 1.0 for m in months_list}
    hist = prices.notna().cumsum()
    return Features(
        drawdown=dd.shift(1),
        ma_gap=gap.shift(1),
        returns={m: r.shift(1) for m, r in rets.items()},
        history=hist.shift(1).fillna(0),
    )


def scores_on(features: Features, date: pd.Timestamp, rule: Rule, candidates: list[str],
              min_history: int = 252) -> pd.Series:
    """Puntuación de los candidatos que cumplen la regla en `date` (mayor = más atractivo).

    Devuelve la serie ordenada de mayor a menor; vacía si ninguno cumple.
    """
    hist = features.history.loc[date, candidates]
    eligible = hist >= min_history
    if rule.family == "drawdown":
        val = features.drawdown.loc[date, candidates]
        ok = eligible & (val >= rule.threshold) & val.notna()
        score = val
    elif rule.family == "ma200":
        val = features.ma_gap.loc[date, candidates]
        ok = eligible & (val >= rule.threshold) & val.notna()
        score = val
    elif rule.family == "reversal":
        ret = features.returns[rule.months].loc[date, candidates]
        ok = eligible & ret.notna()
        if rule.require_negative:
            ok &= ret < 0
        score = -ret
    else:
        raise ValueError(f"Familia de regla desconocida: {rule.family}")
    out = score[ok].astype(float)
    # Orden estable: puntuación descendente y, en empate, por nombre.
    return out.sort_index().sort_values(ascending=False, kind="mergesort")


def select(features: Features, date: pd.Timestamp, rule: Rule, candidates: list[str],
           min_history: int = 252) -> list[str]:
    """Activos a comprar en `date` según la regla (como mucho `top_k`)."""
    return list(scores_on(features, date, rule, candidates, min_history).index[: rule.top_k])


def default_grid() -> list[Rule]:
    """Cuadrícula de reglas que se evalúa en el periodo de entrenamiento."""
    rules: list[Rule] = []
    for k in (1, 3):
        for fb in ("cash", "core"):
            for x in (0.10, 0.15, 0.20, 0.25, 0.30):
                rules.append(Rule("drawdown", threshold=x, top_k=k, fallback=fb))
            for x in (0.0, 0.05, 0.10):
                rules.append(Rule("ma200", threshold=x, top_k=k, fallback=fb))
            for m in (3, 6, 12):
                rules.append(Rule("reversal", months=m, require_negative=True, top_k=k, fallback=fb))
        # Sin exigir rendimiento negativo siempre hay candidato: el fallback no aplica.
        for m in (3, 6, 12):
            rules.append(Rule("reversal", months=m, require_negative=False, top_k=k, fallback="cash"))
    return rules


def rule_from_dict(d: dict) -> Rule:
    return Rule(**d)


def nan_safe(x) -> float:
    return float(x) if x is not None and not np.isnan(x) else float("nan")
