"""Formato numérico en español (coma decimal, punto de miles, signo menos tipográfico)."""
from __future__ import annotations

import math


def _es(s: str) -> str:
    # Intercambia separadores al estilo español: 1,234.5 -> 1.234,5
    return s.replace(",", "\0").replace(".", ",").replace("\0", ".").replace("-", "−")


def num(x: float, d: int = 2, sign: bool = False) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return _es(f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}")


def pct(x: float, d: int = 2, sign: bool = False) -> str:
    """0.1234 -> '12,34 %'."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return num(x * 100, d, sign) + " %"


def pts(x: float, d: int = 2) -> str:
    """Diferencia en puntos porcentuales con signo: 0.0123 -> '+1,23 pp'."""
    return num(x * 100, d, sign=True) + " pp"


def eur(x: float, d: int = 0) -> str:
    """12345.6 -> '12.346 €'."""
    return num(x, d) + " €"
