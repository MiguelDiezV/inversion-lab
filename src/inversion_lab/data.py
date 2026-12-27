"""Descarga, caché y preparación de precios en euros.

Precios: Yahoo Finance (yfinance), con Stooq como alternativa. Tipo de cambio EUR/USD:
FRED (DEXUSEU), con Yahoo solo fuera de su periodo (`combine_fx`). Aparte, el S&P 500 mensual de
Robert Shiller desde 1871 (`load_shiller`), en USD; el tipo a un día del euro
(`get_euro_overnight`); y el mercado de EE. UU. y la letra a 1 mes de Kenneth
French, diario desde 1926 (`load_french_daily`), en USD.
"""
from __future__ import annotations

import html
import io
import json
import logging
import re
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .config import ROOT

log = logging.getLogger(__name__)

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"


# ---------------------------------------------------------------------------
# Descarga
# ---------------------------------------------------------------------------
def _safe_name(ticker: str) -> str:
    return ticker.replace("=", "_").replace("^", "_").replace("/", "_")


def fetch_yahoo(ticker: str, start: str, retries: int = 4) -> pd.Series:
    """Cierre ajustado (dividendos incluidos) desde Yahoo, con reintentos."""
    import yfinance as yf

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            hist = yf.Ticker(ticker).history(start=start, auto_adjust=True, actions=False)
            if hist is None or hist.empty:
                raise ValueError(f"Yahoo no devolvió datos para {ticker}")
            s = hist["Close"].copy()
            s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
            s = s[~s.index.duplicated(keep="last")].sort_index()
            s.name = ticker
            return s.astype(float)
        except Exception as err:  # noqa: BLE001 - reintentamos cualquier fallo de red
            last_err = err
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Fallo descargando {ticker} de Yahoo: {last_err}")


def fetch_stooq(ticker: str) -> pd.Series:
    """Alternativa: CSV diario de Stooq (sufijo .us para ETFs de EE. UU.)."""
    symbol = ticker.lower()
    if "-" not in symbol and "=" not in symbol:
        symbol += ".us"
    url = f"https://stooq.com/q/d/l/?s={symbol}&i=d"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    if not resp.text.startswith("Date"):
        raise RuntimeError("Stooq no devolvió un CSV (posible bloqueo anti-bots)")
    df = pd.read_csv(io.StringIO(resp.text), parse_dates=["Date"])
    s = df.set_index("Date")["Close"].astype(float).sort_index()
    s.name = ticker
    return s


def fetch_fred(series_id: str) -> pd.Series:
    """Serie diaria de FRED (sin clave de API)."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text))
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    s = df.dropna().set_index("date")["value"].sort_index()
    s.name = series_id
    return s


def get_series(ticker: str, start: str, refresh: bool = False, raw_dir: Path = RAW_DIR) -> tuple[pd.Series, str]:
    """Devuelve (serie, fuente). Usa la caché de `data/raw/` salvo `refresh=True`.

    Si la descarga falla y hay caché, se usa la caché (y se avisa).
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / f"{_safe_name(ticker)}.csv"
    cached = None
    if path.exists():
        df = pd.read_csv(path, parse_dates=["date"])
        cached = (df.set_index("date")["close"].rename(ticker), str(df["source"].iloc[0]))
        if not refresh:
            return cached

    errors = []
    for source, fn in (("yahoo", lambda: fetch_yahoo(ticker, start)), ("stooq", lambda: fetch_stooq(ticker))):
        try:
            s = fn()
            s = s[s.index >= pd.Timestamp(start)]
            out = pd.DataFrame({"date": s.index, "close": s.values, "source": source})
            out.to_csv(path, index=False, float_format="%.6f")
            return s, source
        except Exception as err:  # noqa: BLE001
            errors.append(f"{source}: {err}")
            log.warning("Fallo %s con %s: %s", ticker, source, err)
    if cached is not None:
        log.warning("Usando caché para %s (descarga falló: %s)", ticker, errors)
        return cached
    raise RuntimeError(f"No se pudo obtener {ticker}: {errors}")


def get_fx(cfg: dict, refresh: bool = False, raw_dir: Path = RAW_DIR) -> tuple[pd.Series, dict]:
    """Tipo EUR/USD (USD por 1 EUR). FRED como principal; Yahoo solo después de su último
    dato (ver `combine_fx`).
    """
    start = cfg["datos"]["historico_desde"]
    info: dict = {}
    fred_path = raw_dir / "FRED_DEXUSEU.csv"
    fred = None
    if fred_path.exists() and not refresh:
        fred = pd.read_csv(fred_path, parse_dates=["date"]).set_index("date")["close"]
    else:
        try:
            fred = fetch_fred(cfg["divisa"]["fred_alternativa"])
            pd.DataFrame({"date": fred.index, "close": fred.values, "source": "fred"}).to_csv(
                fred_path, index=False, float_format="%.6f")
        except Exception as err:  # noqa: BLE001
            log.warning("FRED no disponible: %s", err)
            if fred_path.exists():
                fred = pd.read_csv(fred_path, parse_dates=["date"]).set_index("date")["close"]
    try:
        yahoo, _ = get_series(cfg["divisa"]["proxy_yahoo"], start, refresh, raw_dir)
    except Exception as err:  # noqa: BLE001
        log.warning("Yahoo FX no disponible: %s", err)
        yahoo = None
    if yahoo is None and fred is None:
        raise RuntimeError("No hay ninguna fuente de EUR/USD disponible")
    fx = combine_fx(yahoo, fred, info)
    return fx[fx.index >= pd.Timestamp(start)], info


def combine_fx(yahoo: pd.Series | None, fred: pd.Series | None, info: dict, tol: float = 0.02) -> pd.Series:
    """Combina FRED y Yahoo: FRED es la fuente principal; Yahoo solo fuera del periodo de FRED.

    Por qué FRED: `DEXUSEU` es el cambio de mediodía en Nueva York del mismo día (hora documentada).
    Yahoo `EURUSD=X` fechado en d es, desde agosto de 2010, el cambio de d−1 (comprobado contra FRED),
    así que dividir el precio de d por él mezcla dos días.

    - Hasta la última fecha de FRED: el valor de FRED. En sus festivos (fechas con Yahoo y sin FRED),
      el último valor de FRED.
    - Después de la última fecha de FRED: para cada fecha d de Yahoo, el dato de Yahoo de la sesión
      siguiente (d+1), que es el cambio de d; en la última fecha, el último dato de Yahoo.
    - Antes de la primera fecha de FRED: Yahoo del mismo día (no hay FRED que arrastrar).
    - Ticks erróneos de Yahoo: en esos tramos, un valor que se aleje más de `tol` del FRED más cercano
      (el último anterior o, si no hay, el primero posterior) se descarta y se arrastra el anterior.
    - Si falta una de las dos fuentes, se usa la otra tal cual.
    """
    if yahoo is None:
        info["fx_fuente"] = "fred"
        return fred.astype(float)
    if fred is None:
        info["fx_fuente"] = "yahoo"
        return yahoo.astype(float)
    yahoo = yahoo.dropna().sort_index().astype(float)
    fred = fred.dropna().sort_index().astype(float)
    f0, f1 = fred.index[0], fred.index[-1]

    # Tramo de FRED (con sus festivos arrastrados en las fechas en que Yahoo sí tiene dato).
    idx_f = fred.index.union(yahoo.index[(yahoo.index > f0) & (yahoo.index < f1)])
    tramo_f = fred.reindex(idx_f).ffill()

    # Tramos de Yahoo: antes de FRED (mismo día) y después (sesión siguiente; el último día, el último dato).
    antes = yahoo[yahoo.index < f0]
    cola_fechas = yahoo.index[yahoo.index > f1]
    siguiente = yahoo.shift(-1).fillna(yahoo.iloc[-1])
    cola = siguiente.reindex(cola_fechas)
    usados = pd.concat([antes, cola])
    referencia = fred.reindex(usados.index.union(fred.index)).ffill().bfill().reindex(usados.index)
    malos = (usados - referencia).abs() / referencia > tol
    usados = usados.mask(malos)

    out = pd.concat([usados[usados.index < f0], tramo_f, usados[usados.index > f1]]).sort_index()
    out = out.ffill()
    info["fx_fuente"] = "fred (Yahoo de la sesión siguiente después del último dato de FRED)"
    info["fx_ultimo_fred"] = str(f1.date())
    info["fx_dias_festivo_fred_arrastrado"] = int(len(idx_f) - len(fred))
    info["fx_dias_yahoo_antes_de_fred"] = int(len(antes))
    info["fx_dias_yahoo_cola"] = int(len(cola_fechas))
    info["fx_ticks_yahoo_descartados"] = int(malos.sum())
    return out.dropna().astype(float)


# ---------------------------------------------------------------------------
# Transformaciones
# ---------------------------------------------------------------------------
def business_calendar(start: str, end: pd.Timestamp) -> pd.DatetimeIndex:
    """Días laborables (lunes a viernes) entre dos fechas."""
    return pd.bdate_range(start=start, end=end)


def align(series: pd.Series, calendar: pd.DatetimeIndex, max_ffill: int = 5) -> pd.Series:
    """Reindexa al calendario rellenando hacia delante festivos (máx. `max_ffill` días).

    Nunca rellena hacia atrás: antes del primer dato la serie queda vacía (NaN).
    """
    s = series.sort_index()
    s = s[~s.index.duplicated(keep="last")]
    out = s.reindex(calendar.union(s.index)).ffill(limit=max_ffill).reindex(calendar)
    out[out.index < s.first_valid_index()] = np.nan
    return out


def synthetic_blend(components: dict[str, pd.Series], weights: dict[str, float]) -> pd.Series:
    """Índice de una cartera rebalanceada a diario con los pesos dados (base 1)."""
    rets = pd.DataFrame({k: components[k].pct_change(fill_method=None) for k in weights}).dropna()
    w = pd.Series(weights)
    w = w / w.sum()
    blend = (rets * w).sum(axis=1)
    return (1 + blend).cumprod()


def splice(early: pd.Series, late: pd.Series) -> pd.Series:
    """Empalma dos series de precios: `early` hasta el inicio de `late`, reescalada para casar."""
    late = late.dropna()
    t0 = late.index[0]
    early = early.dropna()
    early = early[early.index <= t0]
    if early.empty:
        return late
    scale = late.iloc[0] / early.iloc[-1]
    return pd.concat([early[early.index < t0] * scale, late])


def to_eur(prices_usd: pd.DataFrame | pd.Series, eurusd: pd.Series) -> pd.DataFrame | pd.Series:
    """Convierte precios en USD a EUR: EUR = USD / (USD por EUR)."""
    fx = eurusd.reindex(prices_usd.index)
    if isinstance(prices_usd, pd.DataFrame):
        return prices_usd.div(fx, axis=0)
    return prices_usd / fx


def tracking_stats(a: pd.Series, b: pd.Series, periods_per_year: int = 252) -> dict:
    """Diferencias anualizadas entre dos índices (para validar proxies)."""
    ra = a.pct_change(fill_method=None)
    rb = b.pct_change(fill_method=None)
    df = pd.concat([ra, rb], axis=1).dropna()
    diff = df.iloc[:, 0] - df.iloc[:, 1]
    years = len(df) / periods_per_year
    cagr_a = (1 + df.iloc[:, 0]).prod() ** (1 / years) - 1
    cagr_b = (1 + df.iloc[:, 1]).prod() ** (1 / years) - 1
    return {
        "correlacion": float(df.corr().iloc[0, 1]),
        "tracking_error_anual": float(diff.std() * np.sqrt(periods_per_year)),
        "diferencia_cagr": float(cagr_a - cagr_b),
    }


# ---------------------------------------------------------------------------
# Construcción del conjunto de datos
# ---------------------------------------------------------------------------
def build_dataset(cfg: dict, refresh: bool = False, raw_dir: Path = RAW_DIR,
                  out_dir: Path = PROCESSED_DIR) -> tuple[pd.DataFrame, dict]:
    """Descarga todo, construye proxies, convierte a EUR y guarda en `data/processed/`.

    Devuelve (precios_eur, metadatos).
    """
    start = cfg["datos"]["historico_desde"]
    meta: dict = {"activos": {}, "errores": []}

    tickers = set()
    for spec in cfg["activos"].values():
        tickers.add(spec["proxy"])
        if "proxy_sintetico" in spec:
            tickers.update(spec["proxy_sintetico"]["componentes"])

    raw: dict[str, pd.Series] = {}
    sources: dict[str, str] = {}
    for t in sorted(tickers):
        try:
            raw[t], sources[t] = get_series(t, start, refresh, raw_dir)
        except Exception as err:  # noqa: BLE001
            meta["errores"].append(str(err))
            log.error("%s", err)

    fx, fx_info = get_fx(cfg, refresh, raw_dir)
    meta["fx"] = fx_info

    end = max(s.index.max() for s in raw.values())
    cal = business_calendar(start, end)
    fx_al = align(fx, cal)
    aligned = {t: align(s, cal) for t, s in raw.items()}

    usd = {}
    for asset_id, spec in cfg["activos"].items():
        t = spec["proxy"]
        if t not in aligned:
            continue
        series = aligned[t]
        info = {"proxy": t, "fuente": sources.get(t), "inicio_proxy": series.first_valid_index()}
        syn = spec.get("proxy_sintetico")
        if syn and all(c in aligned for c in syn["componentes"]):
            blend = synthetic_blend({c: aligned[c] for c in syn["componentes"]}, syn["componentes"])
            real = series
            if syn.get("empalme_desde"):
                real = series[series.index >= pd.Timestamp(syn["empalme_desde"])]
            series = splice(blend, real)
            info["sintetico"] = syn["componentes"]
            info["empalme_desde"] = real.first_valid_index()
            # Calidad del proxy sintético frente al real (solo diagnóstico, rendimientos mensuales).
            overlap_start = real.first_valid_index()
            bm = blend[blend.index >= overlap_start].resample("ME").last()
            rm = real[real.index >= overlap_start].resample("ME").last()
            info["tracking_sintetico_vs_real"] = tracking_stats(bm, rm, periods_per_year=12)
        usd[asset_id] = series
        info["inicio_datos"] = max(series.first_valid_index(), fx_al.first_valid_index())
        meta["activos"][asset_id] = info

    usd_df = pd.DataFrame(usd)
    eur_df = to_eur(usd_df, fx_al)
    # Fechas posteriores al último tipo de cambio conocido no se pueden convertir.
    eur_df = eur_df.loc[: fx_al.last_valid_index()]

    out_dir.mkdir(parents=True, exist_ok=True)
    eur_df.to_csv(out_dir / "precios_eur.csv", index_label="date")
    usd_df.to_csv(out_dir / "precios_usd.csv", index_label="date")
    fx_al.rename("eurusd").to_csv(out_dir / "eurusd.csv", index_label="date")
    with open(out_dir / "metadatos.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, default=str, ensure_ascii=False)
    return eur_df, meta


def load_prices(path: Path | None = None) -> pd.DataFrame:
    """Lee los precios procesados en euros."""
    path = path or PROCESSED_DIR / "precios_eur.csv"
    return pd.read_csv(path, parse_dates=["date"], index_col="date")


# ---------------------------------------------------------------------------
# Shiller: S&P 500 mensual desde 1871 (ie_data.xls)
# ---------------------------------------------------------------------------
SHILLER_PAGE = "https://shillerdata.com/"


def shiller_url() -> str:
    """URL vigente de ie_data.xls: la página la enlaza con un identificador que cambia en cada actualización."""
    resp = requests.get(SHILLER_PAGE, timeout=30)
    resp.raise_for_status()
    m = re.search(r'href="([^"]*/ie_data\.xls[^"]*)"', resp.text)
    if m is None:
        raise RuntimeError(f"No se encontró el enlace a ie_data.xls en {SHILLER_PAGE}")
    url = html.unescape(m.group(1))
    return "https:" + url if url.startswith("//") else url


def get_shiller_xls(refresh: bool = False, raw_dir: Path = RAW_DIR) -> Path:
    """Ruta a ie_data.xls en `data/raw/`. Descarga si no hay caché o con `refresh=True`.

    Si la descarga falla y hay caché, se usa la caché (y se avisa).
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / "shiller_ie_data.xls"
    if path.exists() and not refresh:
        return path
    try:
        resp = requests.get(shiller_url(), timeout=60)
        resp.raise_for_status()
        path.write_bytes(resp.content)
    except Exception as err:  # noqa: BLE001
        if not path.exists():
            raise RuntimeError(f"No se pudo descargar ie_data.xls: {err}") from err
        log.warning("Usando caché de Shiller (descarga falló: %s)", err)
    return path


def read_shiller_xls(path: Path) -> pd.DataFrame:
    """Columnas Date, P, D y CPI de la hoja "Data", sin procesar (fechas como 1871.01)."""
    sheet = pd.read_excel(path, sheet_name="Data", header=None, engine="calamine")
    header = sheet.index[sheet[0] == "Date"][0]
    raw = sheet.iloc[header + 1:, [0, 1, 2, 4]]
    raw.columns = ["date", "price", "dividend", "cpi"]
    return raw.reset_index(drop=True)


def _shiller_date(x: float) -> pd.Timestamp:
    """AAAA.MM: los decimales son el mes, no una fracción del año (1871.1 = octubre)."""
    year = int(x)
    month = round((x - year) * 100)
    if not 1 <= month <= 12:
        raise ValueError(f"Fecha de Shiller no válida: {x}")
    return pd.Timestamp(year=year, month=month, day=1)


def shiller_monthly(raw: pd.DataFrame) -> pd.DataFrame:
    """Serie mensual limpia con índice de rentabilidad total nominal (USD).

    D es el dividendo anual (suma de 12 meses), así que cada mes se cobra D/12:
        r_t = (P_t + D_t / 12) / P_{t-1} − 1,   tr_nominal_t = Π (1 + r_s), con tr_nominal_0 = 1.
    Se quitan las notas al pie (sin fecha) y los últimos meses, que aún no traen dividendo.
    """
    df = raw.copy()
    df["date"] = pd.to_numeric(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    for col in ("price", "dividend", "cpi"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df.index = pd.DatetimeIndex([_shiller_date(x) for x in df["date"]], name="date")
    df = df.loc[: df["dividend"].last_valid_index(), ["price", "dividend", "cpi"]]

    r = (df["price"] + df["dividend"] / 12) / df["price"].shift(1) - 1
    df["tr_nominal"] = (1 + r.fillna(0)).cumprod()
    return df


def load_shiller(refresh: bool = False, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """S&P 500 mensual de Shiller: price, dividend, cpi y tr_nominal (ver `shiller_monthly`)."""
    return shiller_monthly(read_shiller_xls(get_shiller_xls(refresh, raw_dir)))


# ---------------------------------------------------------------------------
# Tipo monetario del euro: EONIA hasta 2019-09-30 y €STR desde 2019-10-01 (BCE)
# ---------------------------------------------------------------------------
ECB_API = "https://data-api.ecb.europa.eu/service/data"
EONIA_KEY = "EON/D.EONIA_TO.RATE"          # EONIA, desde 1999-01-04 (dejó de publicarse el 2022-01-03)
ESTR_KEY = "EST/B.EU000A2X2A25.WT"         # €STR, tipo medio ponderado por volumen, desde 2019-10-01
ESTR_START = pd.Timestamp("2019-10-01")


def fetch_ecb(key: str) -> pd.Series:
    """Serie del portal de datos del BCE (CSV, sin clave). Fechas = día al que se refiere el tipo."""
    resp = requests.get(f"{ECB_API}/{key}", params={"format": "csvdata"}, timeout=60)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text), usecols=["TIME_PERIOD", "OBS_VALUE"])
    s = df.set_index(pd.to_datetime(df["TIME_PERIOD"]))["OBS_VALUE"].astype(float).sort_index()
    s.index.name = "date"
    s.name = key
    return s


def euro_overnight(eonia: pd.Series, estr: pd.Series) -> pd.Series:
    """EONIA hasta el 2019-09-30 y €STR desde el 2019-10-01, en % anual (ACT/360)."""
    s = pd.concat([eonia[eonia.index < ESTR_START], estr[estr.index >= ESTR_START]]).sort_index()
    s.name = "eur_overnight"
    return s


def get_euro_overnight(refresh: bool = False, raw_dir: Path = RAW_DIR) -> pd.Series:
    """Tipo a un día del euro desde 1999, con caché en `data/raw/eur_overnight.csv`.

    Si la descarga falla y hay caché, se usa la caché (y se avisa).
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / "eur_overnight.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, parse_dates=["date"], index_col="date")["eur_overnight"]
    try:
        s = euro_overnight(fetch_ecb(EONIA_KEY), fetch_ecb(ESTR_KEY))
        s.to_frame().to_csv(path, index_label="date")
        return s
    except Exception as err:  # noqa: BLE001
        if not path.exists():
            raise RuntimeError(f"No se pudo descargar el tipo monetario del BCE: {err}") from err
        log.warning("Usando caché del tipo monetario (descarga falló: %s)", err)
        return pd.read_csv(path, parse_dates=["date"], index_col="date")["eur_overnight"]


def cash_growth(rates: pd.Series, start, end) -> float:
    """Factor acumulado G(start, end) del efectivo al tipo a un día, ACT/360, sin suelo en 0.

    Cada tipo r_i (en %) se aplica desde su fecha hasta la siguiente con tipo, en días naturales:
        G = Π (1 + r_i/100 · d_i/360)
    Los fines de semana y festivos cuentan con el tipo del último día con fixing (como el índice
    compuesto del €STR). Si `start` no tiene fixing, se usa el último anterior.
    G(a,c) = G(a,b)·G(b,c) solo si b tiene fixing: partir un fin de semana capitaliza a mitad de periodo.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end < start:
        raise ValueError("end debe ser >= start")
    r = rates.dropna().sort_index()
    if r.index[0] > start:
        raise ValueError(f"No hay tipo en o antes de {start.date()}")
    if end == start:
        return 1.0
    fechas = pd.DatetimeIndex([start]).append(r.index[(r.index > start) & (r.index < end)])
    tipos = r.reindex(fechas, method="ffill").to_numpy()
    dias = (fechas[1:].append(pd.DatetimeIndex([end])) - fechas).days.to_numpy()
    return float(np.prod(1 + tipos / 100 * dias / 360))


# ---------------------------------------------------------------------------
# Kenneth French: mercado (con dividendos, USD) y letra a 1 mes de EE. UU.
# EE. UU. diario desde 1926-07-01 (CRSP); Japón, Europa y Asia-Pacífico sin Japón
# diario desde 1990-07-02 (Bloomberg)
# ---------------------------------------------------------------------------
FRENCH_FTP = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FRENCH_DAILY_URL = FRENCH_FTP + "F-F_Research_Data_Factors_daily_CSV.zip"
FRENCH_MONTHLY_URL = FRENCH_FTP + "F-F_Research_Data_Factors_CSV.zip"
FRENCH_MISSING = -99.0  # French marca los datos que faltan con -99,99 o -999
# región -> (zip diario, zip mensual, nombre en caché del diario, del mensual)
FRENCH_REGIONES = {
    "us": ("F-F_Research_Data_Factors_daily_CSV.zip", "F-F_Research_Data_Factors_CSV.zip",
           "french_factors_daily.zip", "french_factors_monthly.zip"),
    "japan": ("Japan_3_Factors_Daily_CSV.zip", "Japan_3_Factors_CSV.zip",
              "french_japan_daily.zip", "french_japan_monthly.zip"),
    "europe": ("Europe_3_Factors_Daily_CSV.zip", "Europe_3_Factors_CSV.zip",
               "french_europe_daily.zip", "french_europe_monthly.zip"),
    "asia_pacific_ex_japan": ("Asia_Pacific_ex_Japan_3_Factors_Daily_CSV.zip", "Asia_Pacific_ex_Japan_3_Factors_CSV.zip",
                              "french_asia_pacific_ex_japan_daily.zip", "french_asia_pacific_ex_japan_monthly.zip"),
}


def get_french_zip(url: str, name: str, refresh: bool = False, raw_dir: Path = RAW_DIR) -> Path:
    """Ruta al zip de French en `data/raw/<name>`. Descarga si no hay caché o con `refresh=True`.

    Si la descarga falla y hay caché, se usa la caché (y se avisa).
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / name
    if path.exists() and not refresh:
        return path
    try:
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)):  # comprueba que es un zip antes de guardarlo
            pass
        path.write_bytes(resp.content)
    except Exception as err:  # noqa: BLE001
        if not path.exists():
            raise RuntimeError(f"No se pudo descargar {url}: {err}") from err
        log.warning("Usando caché de %s (descarga falló: %s)", name, err)
    return path


def french_csv_text(path: Path) -> str:
    """Texto del único CSV dentro del zip de French."""
    with zipfile.ZipFile(path) as z:
        csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"Se esperaba un CSV en {path.name} y hay {len(csvs)}")
        return z.read(csvs[0]).decode("latin-1")


def read_french_csv(text: str, date_digits: int) -> pd.DataFrame:
    """Primer bloque de datos de un CSV de factores de French, en tanto por uno.

    - Cabecera: la primera línea que contiene "Mkt-RF". Lo de antes (notas) y el pie se ignoran.
    - Filas: solo las de fecha con `date_digits` dígitos (8 = AAAAMMDD diario, 6 = AAAAMM mensual),
      hasta la siguiente cabecera. Así el bloque anual (AAAA) del fichero mensual no entra.
    - Valores <= -99 en Mkt-RF o RF (dato que falta en la notación de French): ValueError.
    - Fechas mensuales: día 1 del mes. Fechas desordenadas o repetidas: ValueError.
    - df.attrs["version"]: la línea de las notas que nombra la base de datos ("... 202610 CRSP
      database" en EE. UU., "... 202610 Bloomberg database" en los internacionales), o None.
    """
    lines = text.splitlines()
    try:
        cab = next(i for i, linea in enumerate(lines) if "Mkt-RF" in linea)
    except StopIteration:
        raise ValueError("No se encontró la cabecera con Mkt-RF") from None
    cols = [c.strip() for c in lines[cab].split(",")][1:]
    for requerida in ("Mkt-RF", "RF"):
        if requerida not in cols:
            raise ValueError(f"Falta la columna {requerida} en la cabecera")

    fechas, filas = [], []
    for linea in lines[cab + 1:]:
        if "Mkt-RF" in linea:  # empieza otro bloque (p. ej. el anual)
            break
        campos = [c.strip() for c in linea.split(",")]
        if not (campos[0].isdigit() and len(campos[0]) == date_digits):
            continue
        if len(campos) != len(cols) + 1:
            raise ValueError(f"Fila {campos[0]} con {len(campos) - 1} valores; se esperaban {len(cols)}")
        fechas.append(campos[0])
        filas.append([float(c) for c in campos[1:]])
    if not filas:
        raise ValueError(f"No hay filas con fechas de {date_digits} dígitos")

    formato = "%Y%m%d" if date_digits == 8 else "%Y%m"
    idx = pd.DatetimeIndex(pd.to_datetime(fechas, format=formato), name="date")
    if not idx.is_monotonic_increasing or idx.has_duplicates:
        raise ValueError("Fechas desordenadas o repetidas en el fichero de French")
    df = pd.DataFrame(filas, index=idx, columns=cols)
    faltan = (df[["Mkt-RF", "RF"]] <= FRENCH_MISSING).any(axis=1)
    if faltan.any():
        raise ValueError(f"Datos que faltan (<= -99) en Mkt-RF o RF: {list(df.index[faltan].date[:5])}")
    df = df / 100
    df.attrs["version"] = next((linea.strip() for linea in lines[:cab] if "database" in linea.lower()), None)
    return df


def _crsp_vintage(version: str | None) -> str | None:
    """AAAAMM y base de datos de la línea de versión ("... the 202610 CRSP database" -> "202610 CRSP";
    "... the 202610 Bloomberg database" -> "202610 Bloomberg")."""
    m = re.search(r"(\d{6})\s+(\S+)\s+database", version or "", flags=re.IGNORECASE)
    return f"{m.group(1)} {m.group(2)}" if m else None


def french_daily(raw: pd.DataFrame, raw_monthly: pd.DataFrame) -> pd.DataFrame:
    """Serie diaria con el tipo de la letra reconstruido desde el fichero mensual.

    raw y raw_monthly: salida de read_french_csv del diario (8 dígitos) y del mensual (6).

    El RF diario publicado viene redondeado a 2 decimales en %: por debajo de ≈1,3 % anual
    sale 0,00 y el efectivo pierde hasta ≈40 pb/año en algunas décadas. Según la nota del
    fichero, RF diario es el tipo simple que, compuesto en las sesiones del mes, da la letra a
    1 mes; así que se reconstruye sin redondear:
        rf_rec = (1 + RF_mes) ** (1 / sesiones_del_mes) − 1
    Columnas: r_mkt = (Mkt−RF) + rf_rec, rf = rf_rec, rf_publicado (el RF del fichero diario),
    tr_mkt = Π (1 + r_mkt) y cash = Π (1 + rf), desde la primera sesión.

    Si a un mes del diario le falta la letra mensual: ValueError. Si las versiones de CRSP de
    los dos ficheros no coinciden: aviso.
    """
    mes = raw.index.to_period("M")
    rf_mes = raw_monthly["RF"].copy()
    rf_mes.index = rf_mes.index.to_period("M")
    faltan = mes.unique().difference(rf_mes.index)
    if len(faltan):
        raise ValueError(f"Meses del diario sin letra mensual: {[str(p) for p in faltan[:5]]}")
    v_d, v_m = _crsp_vintage(raw.attrs.get("version")), _crsp_vintage(raw_monthly.attrs.get("version"))
    if v_d is None or v_d != v_m:
        log.warning("Versiones de CRSP/Bloomberg distintas o desconocidas: diario %s, mensual %s", v_d, v_m)

    sesiones = pd.Series(1, index=raw.index).groupby(mes).transform("size").to_numpy()
    rf_rec = (1 + rf_mes.reindex(mes).to_numpy()) ** (1 / sesiones) - 1
    df = pd.DataFrame({"r_mkt": raw["Mkt-RF"].to_numpy() + rf_rec, "rf": rf_rec,
                       "rf_publicado": raw["RF"].to_numpy()}, index=raw.index)
    df["tr_mkt"] = (1 + df["r_mkt"]).cumprod()
    df["cash"] = (1 + df["rf"]).cumprod()
    df.attrs["version"] = raw.attrs.get("version")
    df.attrs["version_mensual"] = raw_monthly.attrs.get("version")
    return df


def french_monthly(raw: pd.DataFrame) -> pd.DataFrame:
    """r_mkt = (Mkt−RF) + RF y rf mensuales."""
    df = pd.DataFrame({"r_mkt": raw["Mkt-RF"] + raw["RF"], "rf": raw["RF"]})
    df.attrs["version"] = raw.attrs.get("version")
    return df


def _french_paths(region: str, refresh: bool, raw_dir: Path, diario: bool) -> Path:
    if region not in FRENCH_REGIONES:
        raise ValueError(f"Región de French desconocida: {region}. Válidas: {list(FRENCH_REGIONES)}")
    zip_d, zip_m, cache_d, cache_m = FRENCH_REGIONES[region]
    if diario:
        return get_french_zip(FRENCH_FTP + zip_d, cache_d, refresh, raw_dir)
    return get_french_zip(FRENCH_FTP + zip_m, cache_m, refresh, raw_dir)


def load_french_daily(refresh: bool = False, raw_dir: Path = RAW_DIR, region: str = "us") -> pd.DataFrame:
    """Mercado (con dividendos, USD) y letra a 1 mes de EE. UU. de French, diario.

    region: "us" (desde 1926-07-01, CRSP), "japan", "europe" o "asia_pacific_ex_japan" (desde
    1990-07-02, Bloomberg). En todas, RF es la letra a 1 mes de EE. UU.
    Carga los dos ficheros, el diario y el mensual: el RF diario publicado está redondeado a
    2 decimales en % y pierde casi toda la letra cuando los tipos son bajos, así que el tipo
    diario se reconstruye desde la letra mensual (ver `french_daily`). Mkt−RF sale del diario.
    Los ficheros internacionales no traen la nota de cómo se calcula RF diario: que la
    reconstrucción vale se ha comprobado con los datos (data/README.md).
    Columnas r_mkt, rf, rf_publicado, tr_mkt y cash; la versión en df.attrs["version"].
    """
    path = _french_paths(region, refresh, raw_dir, diario=True)
    path_m = _french_paths(region, refresh, raw_dir, diario=False)
    return french_daily(read_french_csv(french_csv_text(path), 8),
                        read_french_csv(french_csv_text(path_m), 6))


def load_french_monthly(refresh: bool = False, raw_dir: Path = RAW_DIR, region: str = "us") -> pd.DataFrame:
    """r_mkt y rf mensuales de French (primer bloque del fichero, sin el anual), para validar el diario."""
    path = _french_paths(region, refresh, raw_dir, diario=False)
    return french_monthly(read_french_csv(french_csv_text(path), 6))


# ---------------------------------------------------------------------------
# Utilidades comunes de los mitos (cazador-mitos): corte por fecha e índice de efectivo
# ---------------------------------------------------------------------------
def cut_series(serie: pd.Series, end: str, name: str) -> pd.Series:
    """`serie` hasta `end` incluida. ValueError si los datos no llegan a esa fecha.

    Fijar la fecha de fin hace que las ventanas sean las mismas se ejecute cuando se ejecute.
    """
    fin = pd.Timestamp(end)
    if serie.index[-1] < fin:
        raise ValueError(f"{name}: los datos acaban el {serie.index[-1].date()} y el análisis "
                         f"necesita llegar al {fin.date()}. Actualiza la descarga o revisa la fecha de fin.")
    return serie[serie.index <= fin]


def cash_index(rates: pd.Series, dates: pd.DatetimeIndex) -> pd.Series:
    """Índice acumulado G del efectivo en el calendario `dates`, con G = 1 en la primera.

    G_i = G_{i−1} · cash_growth(rates, dates[i−1], dates[i]) (ACT/360, sin suelo en 0; fines de
    semana y festivos con el último tipo publicado). ValueError si los tipos no cubren el periodo.
    """
    rates = rates.dropna().sort_index()
    if len(dates) > 1 and rates.index[-1] < dates[-2]:
        raise ValueError(f"Los tipos acaban el {rates.index[-1].date()} y el índice de efectivo "
                         f"necesita un tipo del {dates[-2].date()}")
    g = np.ones(len(dates))
    for i in range(1, len(dates)):
        g[i] = g[i - 1] * cash_growth(rates, dates[i - 1], dates[i])
    return pd.Series(g, index=dates)
