"""Validación de series de precios: huecos, saltos raros, fechas y precios estancados."""
from __future__ import annotations

import pandas as pd

# Umbral de variación diaria a partir del cual un movimiento se marca como "salto raro".
JUMP_THRESHOLDS = {"default": 0.15, "btc": 0.30, "fx": 0.05}


def validate_series(s: pd.Series, jump_threshold: float = 0.15, max_gap_days: int = 7,
                    stale_days: int = 5) -> dict:
    """Comprueba una serie de precios ya alineada a días laborables.

    - fechas: orden creciente, sin duplicados, sin fines de semana;
    - huecos: tramos de NaN dentro del rango con datos (tras el relleno de festivos);
    - saltos: variaciones diarias con |r| > `jump_threshold`;
    - precios no positivos y precios repetidos durante > `stale_days` días.
    """
    s = s.copy()
    idx = s.index
    first, last = s.first_valid_index(), s.last_valid_index()
    body = s.loc[first:last] if first is not None else s.iloc[0:0]

    # Huecos (NaN dentro del rango de datos).
    na = body.isna()
    gap_runs = (na != na.shift()).cumsum()[na]
    gaps = gap_runs.value_counts()
    long_gaps = int((gaps > 0).sum())
    max_gap = int(gaps.max()) if len(gaps) else 0

    rets = body.pct_change(fill_method=None)
    jumps = rets[rets.abs() > jump_threshold]

    same = body.diff() == 0
    stale_runs = (same != same.shift()).cumsum()[same].value_counts()
    max_stale = int(stale_runs.max()) if len(stale_runs) else 0

    return {
        "inicio": first.date() if first is not None else None,
        "fin": last.date() if last is not None else None,
        "observaciones": int(body.notna().sum()),
        "fechas_ordenadas": bool(idx.is_monotonic_increasing),
        "fechas_duplicadas": int(idx.duplicated().sum()),
        "fines_de_semana": int((idx.day_of_week >= 5).sum()),
        "huecos": long_gaps,
        "hueco_max_dias": max_gap,
        "hueco_problematico": max_gap > max_gap_days,
        "precios_no_positivos": int((body <= 0).sum()),
        "saltos": int(len(jumps)),
        "saltos_detalle": [(d.date().isoformat(), round(float(r), 4)) for d, r in jumps.items()],
        "max_dias_precio_repetido": max_stale,
        "precio_estancado": max_stale > stale_days,
    }


def validate_frame(prices: pd.DataFrame, fx: pd.Series | None = None) -> pd.DataFrame:
    """Valida todas las columnas; devuelve una tabla (una fila por serie)."""
    rows = {}
    for col in prices.columns:
        thr = JUMP_THRESHOLDS["btc"] if col == "btc" else JUMP_THRESHOLDS["default"]
        rows[col] = validate_series(prices[col], jump_threshold=thr)
    if fx is not None:
        rows["eurusd"] = validate_series(fx, jump_threshold=JUMP_THRESHOLDS["fx"])
    return pd.DataFrame(rows).T


def validation_markdown(table: pd.DataFrame) -> str:
    """Tabla de validación en Markdown con el detalle de los saltos."""
    cols = ["inicio", "fin", "observaciones", "fechas_duplicadas", "fines_de_semana", "huecos",
            "hueco_max_dias", "precios_no_positivos", "saltos", "max_dias_precio_repetido"]
    lines = ["| serie | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for name, row in table.iterrows():
        lines.append(f"| {name} | " + " | ".join(str(row[c]) for c in cols) + " |")
    lines.append("")
    lines.append("Saltos diarios por encima del umbral (15 % ETFs, 30 % Bitcoin, 5 % EUR/USD):")
    lines.append("")
    any_jump = False
    for name, row in table.iterrows():
        for d, r in row["saltos_detalle"]:
            any_jump = True
            lines.append(f"- {name}: {d} → {r:+.1%}")
    if not any_jump:
        lines.append("- Ninguno.")
    return "\n".join(lines)
