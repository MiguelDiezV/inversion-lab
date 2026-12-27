"""Tests de la preparación de datos: conversión de divisa, alineado, empalme y validación."""
import numpy as np
import pandas as pd
import pytest

from inversion_lab.data import align, combine_fx, splice, synthetic_blend, to_eur
from inversion_lab.validate import validate_series


def test_to_eur_divides_by_usd_per_eur():
    idx = pd.bdate_range("2020-01-01", periods=3)
    usd = pd.Series([110.0, 120.0, 100.0], index=idx)
    eurusd = pd.Series([1.10, 1.20, 1.25], index=idx)  # USD por 1 EUR
    eur = to_eur(usd, eurusd)
    assert eur.tolist() == pytest.approx([100.0, 100.0, 80.0])


def test_to_eur_dataframe_and_fx_alignment():
    idx = pd.bdate_range("2020-01-01", periods=2)
    usd = pd.DataFrame({"a": [10.0, 20.0], "b": [5.0, 5.0]}, index=idx)
    # El tipo de cambio trae una fecha extra que debe ignorarse.
    fx = pd.Series([2.0, 4.0, 9.0], index=idx.append(pd.DatetimeIndex(["2020-01-03"])))
    eur = to_eur(usd, fx)
    assert eur.loc[idx[0]].tolist() == pytest.approx([5.0, 2.5])
    assert eur.loc[idx[1]].tolist() == pytest.approx([5.0, 1.25])


def test_eur_return_combines_asset_and_currency():
    # Si el activo sube un 10 % en USD y el dólar se deprecia un 10 % (EURUSD +10 %),
    # el inversor en euros queda igual.
    idx = pd.bdate_range("2020-01-01", periods=2)
    eur = to_eur(pd.Series([100.0, 110.0], index=idx), pd.Series([1.0, 1.1], index=idx))
    assert eur.iloc[1] / eur.iloc[0] == pytest.approx(1.0)


def test_combine_fx_uses_fred_where_both_exist():
    # Antes Yahoo era la fuente principal; ahora es FRED (hora documentada: mediodía de Nueva York).
    idx = pd.bdate_range("2020-01-01", periods=4)
    yahoo = pd.Series([1.10, 1.11, 1.50, 1.12], index=idx)   # 1.50 es un tick erróneo
    fred = pd.Series([1.10, 1.105, 1.115, 1.12], index=idx)
    fx = combine_fx(yahoo, fred, {})
    assert fx.tolist() == pytest.approx(fred.tolist())


def test_combine_fx_yahoo_lagged_one_day_does_not_change_fred_period():
    idx = pd.bdate_range("2020-01-01", periods=6)
    fred = pd.Series([1.10, 1.12, 1.09, 1.15, 1.13, 1.14], index=idx)
    yahoo = fred.shift(1).dropna()  # Yahoo[d] = FRED[d-1], como desde 2010
    fx = combine_fx(yahoo, fred, {})
    assert fx.index.equals(idx)
    assert fx.tolist() == pytest.approx(fred.tolist())


def test_combine_fx_fred_holiday_carries_last_fred_value():
    fred = pd.Series([1.10, 1.30], index=pd.DatetimeIndex(["2020-07-02", "2020-07-06"]))
    yahoo = pd.Series([1.11, 1.20, 1.31], index=pd.DatetimeIndex(["2020-07-02", "2020-07-03", "2020-07-06"]))
    info = {}
    fx = combine_fx(yahoo, fred, info)
    assert fx.loc["2020-07-03"] == pytest.approx(1.10)  # festivo de FRED: su último valor, no Yahoo
    assert info["fx_dias_festivo_fred_arrastrado"] == 1


def test_combine_fx_tail_uses_next_yahoo_session_and_last_day_uses_last_yahoo():
    fred = pd.Series([1.10, 1.11], index=pd.DatetimeIndex(["2020-01-02", "2020-01-03"]))
    yahoo = pd.Series([1.105, 1.112, 1.120, 1.125, 1.130],
                      index=pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07", "2020-01-08"]))
    info = {}
    fx = combine_fx(yahoo, fred, info)
    assert fx.loc["2020-01-03"] == pytest.approx(1.11)    # último dato de FRED
    assert fx.loc["2020-01-06"] == pytest.approx(1.125)   # Yahoo de la sesión siguiente (d+1)
    assert fx.loc["2020-01-07"] == pytest.approx(1.130)
    assert fx.loc["2020-01-08"] == pytest.approx(1.130)   # último día: el último dato de Yahoo
    assert info["fx_dias_yahoo_cola"] == 3 and info["fx_ultimo_fred"] == "2020-01-03"


def test_combine_fx_discards_bad_yahoo_tick_in_tail():
    fred = pd.Series([1.10], index=pd.DatetimeIndex(["2020-01-02"]))
    yahoo = pd.Series([1.10, 1.101, 1.50, 1.102],
                      index=pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"]))
    info = {}
    fx = combine_fx(yahoo, fred, info)
    # 01-03 usaría Yahoo de 01-06 (1,50, tick erróneo): se descarta y se arrastra FRED.
    assert fx.loc["2020-01-03"] == pytest.approx(1.10)
    assert fx.loc["2020-01-06"] == pytest.approx(1.102)
    assert info["fx_ticks_yahoo_descartados"] == 1


def test_combine_fx_before_fred_starts_uses_yahoo_same_day():
    yahoo = pd.Series([1.20, 1.205, 1.30], index=pd.bdate_range("2020-01-01", periods=3))
    fred = pd.Series([1.21], index=pd.DatetimeIndex(["2020-01-03"]))
    fx = combine_fx(yahoo, fred, {})
    assert fx.tolist() == pytest.approx([1.20, 1.205, 1.21])


def test_align_forward_fills_holidays_but_never_backwards():
    s = pd.Series([1.0, 2.0], index=pd.DatetimeIndex(["2020-01-02", "2020-01-06"]))
    cal = pd.bdate_range("2020-01-01", "2020-01-07")
    out = align(s, cal)
    assert np.isnan(out.loc["2020-01-01"])          # antes del primer dato: vacío
    assert out.loc["2020-01-03"] == 1.0              # festivo rellenado con el dato anterior
    assert out.loc["2020-01-07"] == 2.0


def test_align_respects_ffill_limit():
    s = pd.Series([1.0, 5.0], index=pd.DatetimeIndex(["2020-01-01", "2020-02-03"]))
    out = align(s, pd.bdate_range("2020-01-01", "2020-02-03"), max_ffill=3)
    assert out.isna().sum() > 0  # un hueco largo no se tapa


def test_splice_rescales_early_series():
    idx = pd.bdate_range("2020-01-01", periods=4)
    early = pd.Series([1.0, 2.0, 4.0, 8.0], index=idx)
    late = pd.Series([100.0, 200.0], index=idx[2:])
    out = splice(early, late)
    assert out.tolist() == pytest.approx([25.0, 50.0, 100.0, 200.0])
    # Los rendimientos del tramo inicial se conservan.
    assert out.iloc[1] / out.iloc[0] == pytest.approx(2.0)


def test_synthetic_blend_daily_rebalanced():
    idx = pd.bdate_range("2020-01-01", periods=3)
    a = pd.Series([100.0, 110.0, 110.0], index=idx)
    b = pd.Series([100.0, 90.0, 99.0], index=idx)
    blend = synthetic_blend({"a": a, "b": b}, {"a": 0.5, "b": 0.5})
    assert blend.iloc[0] == pytest.approx(1.0)        # +10 % y -10 % → 0 %
    assert blend.iloc[1] == pytest.approx(1.05)       # 0 % y +10 % → +5 %


def test_validate_detects_jump_gap_and_duplicates():
    idx = pd.bdate_range("2020-01-01", periods=10)
    s = pd.Series(np.linspace(100, 110, 10), index=idx)
    s.iloc[5] = 200.0           # salto
    s.iloc[2:4] = np.nan        # hueco de 2 días
    rep = validate_series(s, jump_threshold=0.15)
    assert rep["saltos"] == 2   # sube y vuelve
    assert rep["hueco_max_dias"] == 2
    assert rep["fechas_duplicadas"] == 0
    assert rep["fines_de_semana"] == 0
