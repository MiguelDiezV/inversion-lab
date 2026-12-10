"""Tests del cargador de datos de Shiller (sin red: DataFrames inventados)."""
import numpy as np
import pandas as pd
import pytest

from inversion_lab.data import shiller_monthly


def _raw(dates, prices, dividends):
    return pd.DataFrame({"date": dates, "price": prices, "dividend": dividends,
                         "cpi": [10.0] * len(dates)})


def test_shiller_dates_decimal_is_month_not_fraction():
    # 1871.1 es octubre (no enero) y 1871.01 es enero
    out = shiller_monthly(_raw([1871.01, 1871.09, 1871.1, 1871.11], [1.0] * 4, [0.1] * 4))
    assert list(out.index) == list(pd.to_datetime(["1871-01-01", "1871-09-01", "1871-10-01", "1871-11-01"]))


def test_shiller_total_return_formula():
    # D es anual: cada mes se cobra D/12
    out = shiller_monthly(_raw([2000.01, 2000.02, 2000.03], [100.0, 110.0, 99.0], [12.0, 24.0, 6.0]))
    r1 = (110 + 24 / 12) / 100 - 1   # +12 %
    r2 = (99 + 6 / 12) / 110 - 1
    assert out["tr_nominal"].tolist() == pytest.approx([1.0, 1 + r1, (1 + r1) * (1 + r2)])


def test_shiller_drops_trailing_rows_without_dividend():
    raw = _raw([2026.08, 2026.09, 2026.1, 2026.11, np.nan],
               [100.0, 101.0, 102.0, 103.0, "Dec price is Dec 3rd close"],
               [1.0, 1.0, np.nan, np.nan, np.nan])
    out = shiller_monthly(raw)
    assert out.index[-1] == pd.Timestamp("2026-09-01")
    assert len(out) == 2
    assert out["tr_nominal"].notna().all()
