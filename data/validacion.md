# Validación de datos

Generado por `scripts/fase1_datos.py`. Precios en EUR, días laborables, festivos rellenados hacia delante (máx. 5 días).

Tipo de cambio: {'fx_fuente': 'fred (Yahoo de la sesión siguiente después del último dato de FRED)', 'fx_ultimo_fred': '2026-12-04', 'fx_dias_festivo_fred_arrastrado': 234, 'fx_dias_yahoo_antes_de_fred': 0, 'fx_dias_yahoo_cola': 3, 'fx_ticks_yahoo_descartados': 0}

| serie | inicio | fin | observaciones | fechas_duplicadas | fines_de_semana | huecos | hueco_max_dias | precios_no_positivos | saltos | max_dias_precio_repetido |
|---|---|---|---|---|---|---|---|---|---|---|
| world | 2001-08-28 | 2026-12-09 | 6597 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| em | 2003-04-14 | 2026-12-09 | 6173 | 0 | 0 | 0 | 0 | 0 | 3 | 1 |
| btc | 2014-09-17 | 2026-12-09 | 3191 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| sp500 | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| europa | 2000-07-28 | 2026-12-09 | 6879 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| japon | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| pacifico | 2001-10-26 | 2026-12-09 | 6554 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| small_us | 2000-05-26 | 2026-12-09 | 6924 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| value_us | 2000-05-26 | 2026-12-09 | 6924 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| calidad | 2013-07-18 | 2026-12-09 | 3495 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| minvol | 2011-10-20 | 2026-12-09 | 3950 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| dividendos | 2003-11-07 | 2026-12-09 | 6024 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| tecnologia | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| salud | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| financiero | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 5 | 2 |
| consumo_basico | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| energia | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 4 | 1 |
| industrial | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| inmobiliario | 2004-09-29 | 2026-12-09 | 5791 | 0 | 0 | 0 | 0 | 0 | 5 | 1 |
| eurusd | 1999-01-04 | 2026-12-09 | 7288 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

Saltos diarios por encima del umbral (15 % ETFs, 30 % Bitcoin, 5 % EUR/USD):

- world: 2008-10-13 → +15.1%
- em: 2008-10-13 → +22.8%
- em: 2008-10-15 → -15.6%
- em: 2008-10-28 → +20.6%
- btc: 2020-03-12 → -36.0%
- japon: 2008-10-13 → +15.8%
- pacifico: 2008-10-13 → +16.6%
- tecnologia: 2001-01-03 → +16.0%
- financiero: 2008-10-28 → +15.4%
- financiero: 2008-12-01 → -16.3%
- financiero: 2009-01-21 → +15.4%
- financiero: 2009-03-23 → +16.4%
- financiero: 2009-04-09 → +16.8%
- energia: 2008-10-13 → +16.5%
- energia: 2020-03-09 → -20.8%
- energia: 2020-03-24 → +15.7%
- energia: 2020-11-09 → +15.0%
- inmobiliario: 2008-10-28 → +15.4%
- inmobiliario: 2008-12-01 → -19.1%
- inmobiliario: 2008-12-11 → -16.0%
- inmobiliario: 2009-03-23 → +16.2%
- inmobiliario: 2020-03-16 → -18.3%

## Tabla de proxies

| activo | rol | proxy (Yahoo) | fuente | datos desde | producto real (UCITS) |
|---|---|---|---|---|---|
| world | nucleo | URTH desde 2017-01-02 (antes: 55% SPY + 45% EFA) | yahoo | 2001-08-28 | Fondo indexado MSCI World (p. ej. Fidelity MSCI World Index, Vanguard Global Stock Index) |
| em | nucleo | EEM | yahoo | 2003-04-14 | Fondo indexado MSCI Emerging Markets (p. ej. Vanguard Emerging Markets Stock Index) |
| btc | nucleo | BTC-USD | yahoo | 2014-09-17 | 21Shares Bitcoin Core ETP |
| sp500 | satelite | SPY | yahoo | 1999-01-04 | iShares Core S&P 500 UCITS ETF (Acc) |
| europa | satelite | IEV | yahoo | 2000-07-28 | iShares Core MSCI Europe UCITS ETF (Acc) |
| japon | satelite | EWJ | yahoo | 1999-01-04 | iShares Core MSCI Japan IMI UCITS ETF |
| pacifico | satelite | EPP | yahoo | 2001-10-26 | iShares MSCI Pacific ex-Japan UCITS ETF |
| small_us | satelite | IWM | yahoo | 2000-05-26 | SPDR Russell 2000 US Small Cap UCITS ETF |
| value_us | satelite | IWD | yahoo | 2000-05-26 | iShares Edge MSCI USA Value Factor UCITS ETF |
| calidad | satelite | QUAL | yahoo | 2013-07-18 | iShares Edge MSCI World Quality Factor UCITS ETF |
| minvol | satelite | USMV | yahoo | 2011-10-20 | iShares Edge MSCI World Minimum Volatility UCITS ETF |
| dividendos | satelite | DVY | yahoo | 2003-11-07 | SPDR S&P US Dividend Aristocrats UCITS ETF |
| tecnologia | satelite | XLK | yahoo | 1999-01-04 | SPDR S&P US Technology Select Sector UCITS ETF |
| salud | satelite | XLV | yahoo | 1999-01-04 | SPDR S&P US Health Care Select Sector UCITS ETF |
| financiero | satelite | XLF | yahoo | 1999-01-04 | SPDR S&P US Financials Select Sector UCITS ETF |
| consumo_basico | satelite | XLP | yahoo | 1999-01-04 | SPDR S&P US Consumer Staples Select Sector UCITS ETF |
| energia | satelite | XLE | yahoo | 1999-01-04 | SPDR S&P US Energy Select Sector UCITS ETF |
| industrial | satelite | XLI | yahoo | 1999-01-04 | SPDR S&P US Industrials Select Sector UCITS ETF |
| inmobiliario | satelite | VNQ | yahoo | 2004-09-29 | iShares Developed Markets Property Yield UCITS ETF |

Proxy sintético de `world` frente al real (solapamiento, rendimientos mensuales): correlación 0.994, tracking error 1.66%/año, diferencia de CAGR -0.39%/año.
