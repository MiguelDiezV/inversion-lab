"""cut_series, cash_index y first_month_sessions: utilidades que comparten los mitos de cazador-mitos."""
import pandas as pd
import pytest

from inversion_lab.backtest import first_month_sessions
from inversion_lab.data import cash_index, cut_series


def _tipos(d: dict) -> pd.Series:
    return pd.Series({pd.Timestamp(k): v for k, v in d.items()}).sort_index()


def test_cash_index_tipo_constante():
    # Lunes 1 a viernes 5 de enero de 2024, todos los días al 3,6 %: 4 noches de 1 día.
    fechas = pd.bdate_range("2024-01-01", "2024-01-05")
    g = cash_index(_tipos({d: 3.6 for d in fechas}), fechas)
    assert g.iloc[0] == 1.0
    assert g.tolist() == pytest.approx([(1 + 0.036 / 360) ** k for k in range(5)], rel=1e-12)
    assert g.index.equals(fechas)


def test_cash_index_fin_de_semana_cuenta_tres_dias():
    fechas = pd.DatetimeIndex(["2024-01-04", "2024-01-05", "2024-01-08"])
    g = cash_index(_tipos({"2024-01-04": 3.6, "2024-01-05": 7.2, "2024-01-08": 1.0}), fechas)
    assert g.iloc[1] == pytest.approx(1 + 0.036 / 360, rel=1e-12)
    assert g.iloc[2] / g.iloc[1] == pytest.approx(1 + 0.072 * 3 / 360, rel=1e-12)


def test_cash_index_tipo_negativo_sin_suelo():
    fechas = pd.bdate_range("2020-01-06", "2020-01-13")
    g = cash_index(_tipos({d: -0.5 for d in fechas}), fechas)
    assert g.iloc[-1] == pytest.approx((1 - 0.005 / 360) ** 4 * (1 - 0.005 * 3 / 360), rel=1e-12)
    assert (g.diff().dropna() < 0).all()


def test_cash_index_festivo_sin_tipo_usa_el_anterior():
    # Encadenado sesión a sesión: el martes capitaliza dos noches compuestas, (1 + r/360)².
    fechas = pd.bdate_range("2024-01-01", "2024-01-04")
    g = cash_index(_tipos({"2024-01-01": 3.6, "2024-01-02": 7.2, "2024-01-04": 1.0}), fechas)
    assert g.iloc[-1] == pytest.approx((1 + 0.036 / 360) * (1 + 0.072 / 360) ** 2, rel=1e-12)


def test_cash_index_sin_tipos_suficientes_da_error():
    fechas = pd.bdate_range("2024-01-01", "2024-01-10")
    with pytest.raises(ValueError, match="tipos acaban"):
        cash_index(_tipos({"2024-01-01": 3.6, "2024-01-02": 3.6}), fechas)


def test_cut_series_hasta_la_fecha_y_error_si_no_llega():
    s = pd.Series(1.0, index=pd.bdate_range("2026-10-26", "2026-11-03"))
    assert cut_series(s, "2026-10-30", "x").index[-1] == pd.Timestamp("2026-10-30")
    with pytest.raises(ValueError, match="acaban el 2026-11-03"):
        cut_series(s, "2026-12-09", "x")


def test_first_month_sessions_descarta_primer_mes_incompleto():
    p = pd.Series(1.0, index=pd.bdate_range("2020-01-06", "2020-03-31"))
    assert list(first_month_sessions(p)) == list(pd.to_datetime(["2020-02-03", "2020-03-02"]))


def test_first_month_sessions_mes_completo_y_festivo_el_dia_1():
    # La regla usa el calendario de lunes a viernes: el 1 de enero de 2020 (miércoles) cuenta como
    # hábil aunque sea festivo, así que una serie que empieza el día 2 pierde enero.
    p = pd.Series(1.0, index=pd.bdate_range("2020-01-02", "2020-02-28"))
    assert list(first_month_sessions(p)) == [pd.Timestamp("2020-02-03")]
    q = pd.Series(1.0, index=pd.bdate_range("2020-01-01", "2020-02-28"))
    assert list(first_month_sessions(q)) == list(pd.to_datetime(["2020-01-01", "2020-02-03"]))
    assert len(first_month_sessions(pd.Series(dtype=float))) == 0
