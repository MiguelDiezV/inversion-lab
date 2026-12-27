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
    # julio de 1926: 3 sesiones en DIARIO y letra mensual del 0,22 % en MENSUAL
    df = french_daily(read_french_csv(DIARIO, 8), read_french_csv(MENSUAL, 6))
    rf_rec = 1.0022 ** (1 / 3) - 1
    rf = np.full(3, rf_rec)
    r = np.array([0.10, 0.45, -1.20]) / 100 + rf_rec
    assert df["r_mkt"].tolist() == pytest.approx(r.tolist(), rel=1e-12)
    assert df["rf"].tolist() == pytest.approx(rf.tolist(), rel=1e-12)
    assert df["tr_mkt"].tolist() == pytest.approx(np.cumprod(1 + r).tolist(), rel=1e-12)
    assert df["cash"].tolist() == pytest.approx(np.cumprod(1 + rf).tolist(), rel=1e-12)
    assert list(df.columns) == ["r_mkt", "rf", "rf_publicado", "tr_mkt", "cash"]
    assert df.attrs["version"] == VERSION


# --- Tipo diario reconstruido desde la letra mensual ---------------------------

def _diario(filas, version=VERSION):
    """CSV diario inventado: filas = [(AAAAMMDD, Mkt-RF %, RF %)]."""
    cuerpo = "\n".join(f"{f},  {m:.2f},   0.00,   0.00,  {rf:.2f}" for f, m, rf in filas)
    return f"{version}\nnota\n\n,Mkt-RF,SMB,HML,RF\n{cuerpo}\n\nCopyright\n"


def _mensual(filas, version="This file was created using the 209912 CRSP database."):
    """CSV mensual inventado: filas = [(AAAAMM, RF %)]."""
    cuerpo = "\n".join(f"{f},   0.00,   0.00,   0.00,  {rf:.2f}" for f, rf in filas)
    return f"{version}\n\n,Mkt-RF,SMB,HML,RF\n{cuerpo}\n\n Annual Factors\n,Mkt-RF,SMB,HML,RF\n  1950, 1.0, 1.0, 1.0, 9.99\n"


DOS_MESES = [(19500901, 0.50, 0.01), (19500905, -0.30, 0.01), (19500906, 0.20, 0.01),
             (19501002, 1.00, 0.00), (19501003, -0.40, 0.00)]


def _dos_meses(rf_sep=0.21, rf_oct=0.03, **kw):
    return french_daily(read_french_csv(_diario(DOS_MESES), 8),
                        read_french_csv(_mensual([(195009, rf_sep), (195010, rf_oct)], **kw), 6))


def test_rf_encadenado_en_el_mes_da_la_letra_mensual_exacta():
    df = _dos_meses()
    por_mes = (1 + df["rf"]).groupby(df.index.to_period("M")).prod() - 1
    assert por_mes.tolist() == pytest.approx([0.0021, 0.0003], rel=1e-12)
    assert df["cash"].iloc[-1] == pytest.approx(1.0021 * 1.0003, rel=1e-12)


def test_letra_pequena_con_rf_publicado_cero_ya_no_da_cero():
    df = _dos_meses()
    octubre = df.loc["1950-10"]
    assert (octubre["rf_publicado"] == 0).all()
    assert octubre["rf"].tolist() == pytest.approx([1.0003 ** 0.5 - 1] * 2, rel=1e-12)
    assert (octubre["rf"] > 0).all()


def test_r_mkt_usa_el_tipo_reconstruido():
    df = _dos_meses()
    mkt_rf = np.array([0.50, -0.30, 0.20, 1.00, -0.40]) / 100
    assert df["r_mkt"].to_numpy() == pytest.approx(mkt_rf + df["rf"].to_numpy(), rel=1e-12)
    assert df["r_mkt"].iloc[3] == pytest.approx(0.0100 + (1.0003 ** 0.5 - 1), rel=1e-12)
    assert df["tr_mkt"].iloc[-1] == pytest.approx(np.prod(1 + mkt_rf + df["rf"].to_numpy()), rel=1e-12)


def test_rf_publicado_se_conserva():
    df = _dos_meses()
    assert df["rf_publicado"].tolist() == pytest.approx([0.0001] * 3 + [0.0] * 2)


def test_mes_sin_letra_mensual_da_error():
    with pytest.raises(ValueError, match="sin letra mensual"):
        french_daily(read_french_csv(_diario(DOS_MESES), 8),
                     read_french_csv(_mensual([(195009, 0.21)]), 6))


def test_versiones_de_crsp_distintas_avisan(caplog):
    with caplog.at_level(logging.WARNING):
        _dos_meses(version="This file was created using the 209911 CRSP database.")
    assert "Versiones de CRSP" in caplog.text


def test_misma_version_con_otra_redaccion_no_avisa(caplog):
    # El diario dice "created by ... using the 209912 CRSP" y el mensual "created using the 209912 CRSP".
    with caplog.at_level(logging.WARNING):
        _dos_meses()
    assert "Versiones de CRSP" not in caplog.text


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


def _zips(path):
    """Caché con los dos ficheros: load_french_daily necesita el diario y el mensual."""
    _zip(path / "french_factors_daily.zip", DIARIO)
    _zip(path / "french_factors_monthly.zip", MENSUAL, "F-F_Research_Data_Factors.CSV")


def test_load_daily_lee_la_cache(tmp_path, monkeypatch):
    _zips(tmp_path)
    monkeypatch.setattr(D.requests, "get", lambda *a, **k: pytest.fail("no debe ir a la red"))
    df = D.load_french_daily(raw_dir=tmp_path)
    assert len(df) == 3 and df.attrs["version"] == VERSION
    assert df["rf"].tolist() == pytest.approx([1.0022 ** (1 / 3) - 1] * 3, rel=1e-12)


def test_load_daily_sin_mensual_en_cache_va_a_la_red(tmp_path, monkeypatch):
    _zip(tmp_path / "french_factors_daily.zip", DIARIO)

    def sin_red(*a, **k):
        raise ConnectionError("sin red")

    monkeypatch.setattr(D.requests, "get", sin_red)
    with pytest.raises(RuntimeError, match="F-F_Research_Data_Factors_CSV"):
        D.load_french_daily(raw_dir=tmp_path)


def test_load_monthly_lee_la_cache(tmp_path, monkeypatch):
    _zip(tmp_path / "french_factors_monthly.zip", MENSUAL, "F-F_Research_Data_Factors.CSV")
    monkeypatch.setattr(D.requests, "get", lambda *a, **k: pytest.fail("no debe ir a la red"))
    assert len(D.load_french_monthly(raw_dir=tmp_path)) == 3


def test_refresh_sin_red_usa_la_cache_y_avisa(tmp_path, monkeypatch, caplog):
    _zips(tmp_path)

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


# --- Regiones internacionales (Japón, Europa, Asia-Pacífico sin Japón) ---------

VERSION_BB = "This file was created using the 209912 Bloomberg database."


def test_version_bloomberg_se_lee_y_compara():
    raw = read_french_csv(DIARIO.replace(VERSION, VERSION_BB), 8)
    assert raw.attrs["version"] == VERSION_BB
    assert D._crsp_vintage(VERSION_BB) == "209912 Bloomberg"
    assert D._crsp_vintage(VERSION) == "209912 CRSP"
    assert D._crsp_vintage("sin versión") is None


def test_misma_fecha_pero_otra_base_de_datos_avisa(caplog):
    d = read_french_csv(DIARIO.replace(VERSION, VERSION_BB), 8)
    m = read_french_csv(MENSUAL, 6)  # CRSP
    with caplog.at_level(logging.WARNING):
        french_daily(d, m)
    assert "distintas" in caplog.text


def test_bloomberg_misma_version_no_avisa(caplog):
    d = read_french_csv(DIARIO.replace(VERSION, VERSION_BB), 8)
    m = read_french_csv(MENSUAL.replace("created by CMPT_ME_BEME_RETS using the 209912 CRSP database",
                                        "created using the 209912 Bloomberg database"), 6)
    with caplog.at_level(logging.WARNING):
        french_daily(d, m)
    assert "distintas" not in caplog.text


@pytest.mark.parametrize("region", ["japan", "europe", "asia_pacific_ex_japan"])
def test_load_region_lee_su_cache_y_su_url(tmp_path, monkeypatch, region):
    zip_d, zip_m, cache_d, cache_m = D.FRENCH_REGIONES[region]
    _zip(tmp_path / cache_d, DIARIO.replace(VERSION, VERSION_BB), zip_d.replace("_CSV.zip", ".csv"))
    pedidas = []

    def red(url, *a, **k):
        pedidas.append(url)
        raise ConnectionError("sin red")

    monkeypatch.setattr(D.requests, "get", red)
    with pytest.raises(RuntimeError):  # falta el mensual en la caché: lo pide a su URL
        D.load_french_daily(raw_dir=tmp_path, region=region)
    assert pedidas == [D.FRENCH_FTP + zip_m]
    _zip(tmp_path / cache_m, MENSUAL, zip_m.replace("_CSV.zip", ".csv"))
    df = D.load_french_daily(raw_dir=tmp_path, region=region)
    assert len(df) == 3 and df.attrs["version"] == VERSION_BB
    assert len(D.load_french_monthly(raw_dir=tmp_path, region=region)) == 3
    assert not (tmp_path / "french_factors_daily.zip").exists()  # no toca la caché de EE. UU.


def test_region_desconocida_da_error(tmp_path):
    with pytest.raises(ValueError, match="Región"):
        D.load_french_daily(raw_dir=tmp_path, region="marte")


def test_region_us_es_la_de_siempre():
    assert D.FRENCH_FTP + D.FRENCH_REGIONES["us"][0] == D.FRENCH_DAILY_URL
    assert D.FRENCH_FTP + D.FRENCH_REGIONES["us"][1] == D.FRENCH_MONTHLY_URL
