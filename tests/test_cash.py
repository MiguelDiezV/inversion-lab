"""Tests del tipo monetario del euro (EONIA/€STR) y su factor acumulado ACT/360 (sin red)."""
import pandas as pd
import pytest

from inversion_lab.data import cash_growth, euro_overnight


def _tipos(valores: dict) -> pd.Series:
    return pd.Series(list(valores.values()), index=pd.to_datetime(list(valores)), dtype=float)


def test_euro_overnight_eonia_hasta_septiembre_2019_y_estr_despues():
    eonia = _tipos({"2019-09-27": -0.45, "2019-09-30": -0.45, "2019-10-01": -0.46})
    estr = _tipos({"2019-10-01": -0.55, "2019-10-02": -0.55})
    r = euro_overnight(eonia, estr)
    assert r.tolist() == [-0.45, -0.45, -0.55, -0.55]
    assert r.index[2] == pd.Timestamp("2019-10-01")


def test_cash_growth_semana_act_360():
    # Lunes 1 a lunes 8 de enero de 2024 al 3,6 %: 4 noches de 1 día y el fin de semana (3 días)
    r = _tipos({d: 3.6 for d in ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"]})
    esperado = (1 + 0.036 / 360) ** 4 * (1 + 0.036 * 3 / 360)
    assert cash_growth(r, "2024-01-01", "2024-01-08") == pytest.approx(esperado, rel=1e-12)


def test_cash_growth_cambio_de_tipo():
    r = _tipos({"2024-01-01": 3.6, "2024-01-02": 7.2, "2024-01-05": 1.8})
    # 1 día al 3,6 %, 3 días al 7,2 % (2→5) y 3 días al 1,8 % (5→8)
    esperado = (1 + 0.036 / 360) * (1 + 0.072 * 3 / 360) * (1 + 0.018 * 3 / 360)
    assert cash_growth(r, "2024-01-01", "2024-01-08") == pytest.approx(esperado, rel=1e-12)


def test_cash_growth_negativo_sin_suelo():
    r = _tipos({"2020-01-06": -0.5, "2020-01-07": -0.5})
    assert cash_growth(r, "2020-01-06", "2020-01-07") == pytest.approx(1 - 0.005 / 360, rel=1e-12)


def test_cash_growth_inicio_sin_fixing_usa_el_anterior():
    # Empieza en sábado: aplica el tipo del viernes durante las 2 noches hasta el lunes
    r = _tipos({"2024-01-05": 3.6, "2024-01-08": 9.0})
    assert cash_growth(r, "2024-01-06", "2024-01-08") == pytest.approx(1 + 0.036 * 2 / 360, rel=1e-12)


def test_cash_growth_encadena_y_mismo_dia():
    r = _tipos({"2024-01-01": 3.6, "2024-01-02": 7.2, "2024-01-05": 1.8})
    a, b, c = "2024-01-01", "2024-01-02", "2024-01-08"   # b con fixing: encadenado exacto
    assert cash_growth(r, a, c) == pytest.approx(cash_growth(r, a, b) * cash_growth(r, b, c), rel=1e-12)
    assert cash_growth(r, b, b) == 1.0


def test_cash_growth_sin_tipo_previo_falla():
    r = _tipos({"2024-01-05": 3.6})
    with pytest.raises(ValueError):
        cash_growth(r, "2024-01-01", "2024-01-08")
