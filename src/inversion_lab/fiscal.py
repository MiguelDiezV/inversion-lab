"""Estimación simple del efecto fiscal en España (IRPF, base del ahorro).

Simplificaciones:
- Se supone que todo se vende al final del periodo y se tributa por la ganancia total
  (valor final − coste de adquisición, que incluye las comisiones de compra).
- Fondos indexados: los traspasos entre fondos no tributan (art. 94 LIRPF), así que el
  núcleo se puede reequilibrar o cambiar de fondo sin pagar impuestos.
- ETFs y ETPs: no admiten traspaso; cada venta tributa. Las estrategias simuladas nunca
  venden, así que el impuesto solo aparece al liquidar. Si se rotase el satélite (vender lo
  recuperado para comprar lo nuevo barato), cada rotación adelantaría impuestos.
"""
from __future__ import annotations

import math


def savings_tax(gain: float, brackets: list[list[float]]) -> float:
    """Cuota de la base del ahorro para una ganancia (escala progresiva por tramos)."""
    if gain <= 0:
        return 0.0
    tax, lower = 0.0, 0.0
    for upper, rate in brackets:
        upper = math.inf if upper in (".inf", None) else float(upper)
        if gain <= lower:
            break
        tax += (min(gain, upper) - lower) * rate
        lower = upper
    return tax


def after_tax_value(final_value: float, cost_basis: float, brackets) -> dict:
    gain = final_value - cost_basis
    tax = savings_tax(gain, brackets)
    return {"ganancia": gain, "impuesto": tax, "valor_neto": final_value - tax,
            "tipo_efectivo": tax / gain if gain > 0 else 0.0}


def rotation_tax_drag(annual_return: float, years: float, rotations_per_year: float,
                      tax_rate: float = 0.19) -> float:
    """Pérdida aproximada de valor final por adelantar impuestos al rotar posiciones.

    Compara crecer `years` años sin vender frente a vender y recomprar `rotations_per_year`
    veces al año pagando `tax_rate` sobre la ganancia de cada tramo. Devuelve la fracción del
    valor final perdida respecto a no vender (antes del impuesto final, que se paga igual).
    """
    if rotations_per_year <= 0:
        return 0.0
    n = int(round(years * rotations_per_year))
    step = (1 + annual_return) ** (1 / rotations_per_year) - 1
    deferred = (1 + annual_return) ** years
    v, basis = 1.0, 1.0
    for _ in range(n):
        v *= 1 + step
        gain = v - basis
        if gain > 0:
            v -= gain * tax_rate
        basis = v
    # Ambos pagan impuesto final sobre lo pendiente: comparamos valores netos.
    net_deferred = deferred - max(deferred - 1, 0) * tax_rate
    net_rotated = v - max(v - basis, 0) * tax_rate
    return 1 - net_rotated / net_deferred
