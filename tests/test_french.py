"""Tests del cargador de factores de Kenneth French (sin red: CSV inventados en texto)."""
import logging
import zipfile

import numpy as np
import pandas as pd
import pytest

from inversion_lab import data as D
from inversion_lab.data import french_daily, french_monthly, read_french_csv

VERSION = "This file was created by CMPT_ME_BEME_RETS_DAILY using the 209912 CRSP database."

DIARIO = f"""{VERSION}
The Tbill return is the simple daily rate that, over the number of trading days
in the month, compounds to 1-month TBill rate from an invented source.

,Mkt-RF,SMB,HML,RF
19260701,    0.10,   -0.25,   -0.27,    0.009
19260702,    0.45,   -0.33,   -0.06,    0.009
19260706,   -1.20,    0.30,   -0.39,    0.010

Copyright 2099 Invented Author
"""

MENSUAL = """This file was created by CMPT_ME_BEME_RETS using the 209912 CRSP database.
The 1-month TBill return is from an invented source.

,Mkt-RF,SMB,HML,RF
192607,    2.96,   -2.56,   -2.43,    0.22
192608,    2.64,   -1.17,    3.82,    0.25
192609,    0.36,   -1.40,    0.13,    0.23

 Annual Factors: January-December
,Mkt-RF,SMB,HML,RF
1927,   29.47,   -2.04,   -4.54,    3.12
1928,   35.39,    4.51,   -6.17,    3.56

Copyright 2099 Invented Author
"""


def test_cabecera_y_pie_ignorados():
    raw = read_french_csv(DIARIO, 8)
    assert list(raw.columns) == ["Mkt-RF", "SMB", "HML", "RF"]
    assert list(raw.index) == list(pd.to_datetime(["1926-07-01", "1926-07-02", "1926-07-06"]))
    assert raw.attrs["version"] == VERSION


def test_porcentaje_a_tanto_por_uno():
    raw = read_french_csv(DIARIO, 8)
    assert raw["Mkt-RF"].tolist() == pytest.approx([0.0010, 0.0045, -0.0120])
    assert raw["RF"].tolist() == pytest.approx([0.00009, 0.00009, 0.00010])


def test_suma_mercado_e_indices_acumulados():
    df = french_daily(read_french_csv(DIARIO, 8))
    r = np.array([0.10 + 0.009, 0.45 + 0.009, -1.20 + 0.010]) / 100
    rf = np.array([0.009, 0.009, 0.010]) / 100
    assert df["r_mkt"].tolist() == pytest.approx(r.tolist(), rel=1e-12)
    assert df["rf"].tolist() == pytest.approx(rf.tolist(), rel=1e-12)
    assert df["tr_mkt"].tolist() == pytest.approx(np.cumprod(1 + r).tolist(), rel=1e-12)
    assert df["cash"].tolist() == pytest.approx(np.cumprod(1 + rf).tolist(), rel=1e-12)
    assert list(df.columns) == ["r_mkt", "rf", "tr_mkt", "cash"]
    assert df.attrs["version"] == VERSION


def test_mensual_sin_el_bloque_anual():
    raw = read_french_csv(MENSUAL, 6)
    assert list(raw.index) == list(pd.to_datetime(["1926-07-01", "1926-08-01", "1926-09-01"]))
    df = french_monthly(raw)
    assert df["r_mkt"].tolist() == pytest.approx([0.0318, 0.0289, 0.0059])
    assert df["rf"].tolist() == pytest.approx([0.0022, 0.0025, 0.0023])


def test_bloque_anual_no_entra_aunque_tenga_seis_digitos():
    # Un bloque posterior con fechas de 6 dígitos tampoco se mezcla: se para en la siguiente cabecera.
    texto = MENSUAL.replace("1927,", "192710,").replace("1928,", "192711,")
    assert len(read_french_csv(texto, 6)) == 3


@pytest.mark.parametrize("columna, valor", [("Mkt-RF", "-99.99"), ("RF", "-999")])
def test_dato_que_falta_da_error(columna, valor):
    if columna == "Mkt-RF":
        texto = DIARIO.replace("19260702,    0.45", f"19260702,  {valor}")
    else:
        texto = DIARIO.replace("-0.06,    0.009", f"-0.06,    {valor}")
    with pytest.raises(ValueError, match="faltan"):
        read_french_csv(texto, 8)


def test_dato_que_falta_en_otra_columna_no_importa():
    texto = DIARIO.replace("-0.33", "-99.99")  # SMB no se usa
    assert len(read_french_csv(texto, 8)) == 3


def test_fechas_desordenadas_o_repetidas_dan_error():
    desordenado = DIARIO.replace("19260706", "19260630")
    repetido = DIARIO.replace("19260706", "19260702")
    for texto in (desordenado, repetido):
        with pytest.raises(ValueError, match="desordenadas o repetidas"):
            read_french_csv(texto, 8)


def test_fechas_ordenadas_y_sin_repetir():
    idx = read_french_csv(DIARIO, 8).index
    assert idx.is_monotonic_increasing and not idx.has_duplicates


def test_sin_cabecera_da_error():
    with pytest.raises(ValueError, match="Mkt-RF"):
        read_french_csv(DIARIO.replace("Mkt-RF", "Mkt"), 8)


def test_fila_incompleta_da_error():
    with pytest.raises(ValueError, match="valores"):
        read_french_csv(DIARIO.replace("19260702,    0.45,   -0.33,", "19260702,    0.45,"), 8)


# --- Caché: el zip se lee de data/raw sin red --------------------------------

def _zip(path, texto, nombre="F-F_Research_Data_Factors_daily.CSV"):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(nombre, texto)


def test_load_daily_lee_la_cache(tmp_path, monkeypatch):
    _zip(tmp_path / "french_factors_daily.zip", DIARIO)
    monkeypatch.setattr(D.requests, "get", lambda *a, **k: pytest.fail("no debe ir a la red"))
    df = D.load_french_daily(raw_dir=tmp_path)
    assert len(df) == 3 and df.attrs["version"] == VERSION


def test_load_monthly_lee_la_cache(tmp_path, monkeypatch):
    _zip(tmp_path / "french_factors_monthly.zip", MENSUAL, "F-F_Research_Data_Factors.CSV")
    monkeypatch.setattr(D.requests, "get", lambda *a, **k: pytest.fail("no debe ir a la red"))
    assert len(D.load_french_monthly(raw_dir=tmp_path)) == 3


def test_refresh_sin_red_usa_la_cache_y_avisa(tmp_path, monkeypatch, caplog):
    _zip(tmp_path / "french_factors_daily.zip", DIARIO)

    def sin_red(*a, **k):
        raise ConnectionError("sin red")

    monkeypatch.setattr(D.requests, "get", sin_red)
    with caplog.at_level(logging.WARNING):
        df = D.load_french_daily(refresh=True, raw_dir=tmp_path)
    assert len(df) == 3
    assert "caché" in caplog.text


def test_sin_red_y_sin_cache_da_error(tmp_path, monkeypatch):
    def sin_red(*a, **k):
        raise ConnectionError("sin red")

    monkeypatch.setattr(D.requests, "get", sin_red)
    with pytest.raises(RuntimeError):
        D.load_french_daily(raw_dir=tmp_path)
