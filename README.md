# inversion-lab

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Tests: 135 passing](https://img.shields.io/badge/tests-135%20passing-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey.svg)](LICENSE)

🇪🇸 [Versión en español](README.es.md)

> **Educational project. Not financial advice.**

**Question:** when you invest a fixed amount every month, does sending part of it to assets that look
"cheap" beat always buying the same index fund?

This repo answers that with a monthly-contribution backtest validated out of sample. It also builds
a monthly report that applies the result. The system only analyses and proposes: it never trades,
never connects to a broker and never handles credentials.

## Result

Out of sample (Jan 2014 → Nov 2026, €100/month, €15,500 contributed):

| | A · core only | B · core 85 % + "cheap" satellite 15 % | B − A |
|---|---:|---:|---:|
| With Bitcoin (5 % of the core) | €54,806 · XIRR 18.06 % | €50,968 · XIRR 17.07 % | **−0.99 pp/year** |
| Without Bitcoin | €33,867 · XIRR 11.41 % | €33,912 · XIRR 11.43 % | **+0.02 pp/year** |

- **The satellite is not justified.** It loses with Bitcoin, mostly because its core is only 85 % and so holds less Bitcoin, and it ties without Bitcoin.
- **It is not stable.** B wins in only 2 of 10 rolling 3-year windows. Even the best of the 50 rules, picked with hindsight, adds just +0.13 pp/year over 2004–2026.
- **It is not robust.** It fails the pass criteria in all 28 sensitivity variants. Caveat: when the test period starts in 2016–2018, B gains up to +0.56 pp/year, but that relies on the 2020 crash and few winning windows.
- **The pass criteria were fixed before seeing the results.** B had to beat A by ≥ +0.25 pp/year, win ≥ 60 % of 3-year windows, have a max drawdown no more than 2 pp worse than A's, and beat ≥ 75 % of random picks.

| Portfolio value (A vs B) | Rolling 3-year XIRR difference | Sensitivity |
|---|---|---|
| ![Portfolio value](informes/figuras/valor.png) | ![Rolling 3-year windows](informes/figuras/xirr_ventanas_3a.png) | ![Sensitivity](informes/figuras/sensibilidad.png) |

Full report (in Spanish), with 7 charts, tables, tax effects and a glossary: [informes/backtest.md](informes/backtest.md).

## Method

- **Data and proxies.** Daily adjusted closes from Yahoo Finance (`yfinance`), converted to EUR. Since 27 Dec 2026 the EUR/USD source is FRED `DEXUSEU`, and Yahoo is only used after FRED's last data point. The published results were computed with the previous source (Yahoo, patched with FRED). Rerun with the new one, no check and no conclusion changes ([data/README.md](data/README.md#tipo-de-cambio-eurusd-usd-por-1-eur)).
  - **MSCI World:** before 2017 it is a synthetic 55 % SPY + 45 % EFA blend, spliced with URTH from 2017.
  - **MSCI EM:** EEM.
  - **Bitcoin:** BTC-USD.
  - **Satellite candidates:** 16 long-lived US ETFs covering regions, factors, sectors and real estate.
  - **Checks:** automated validation of gaps, jumps and dates.
  - Details: [data/README.md](data/README.md).
- **Strategies compared.**
  - **A:** 100 % to the core (80 % MSCI World / 20 % MSCI EM; from Oct 2014, 5 % of the core goes to Bitcoin).
  - **B:** 85 % to the same core and 15 % to the ETF(s) chosen by a "buy cheap" rule. The rule grid has 50 rules: drawdown from the 12-month high, distance below the 200-day moving average, and worst N-month return, with top-1 or top-3 picks. When no candidate qualifies, that month's satellite money waits in cash or goes to the core.
- **Walk-forward validation.** For each test year from 2014, the rule with the best XIRR on 2004 → previous year is selected and applied to that year. A simple train/test split is also reported.
- **No look-ahead.** Signals use prices up to the previous day, and purchases happen at the close of the first business day of the month. Tests scramble future prices and check that decisions do not change.
- **Metrics.**
  - **XIRR:** the money-weighted return, which suits monthly contributions.
  - **Risk metrics** (volatility, max drawdown and recovery, Sharpe): computed from time-weighted returns.
  - **Costs:** fees (0.12 % with a €1 minimum on ETFs/ETPs, €0 on index funds) and Spanish capital-gains tax.
- **Controls.**
  - A rerun without Bitcoin.
  - 200 random picks with the same timing.
  - Rolling 3- and 5-year windows.
  - A sensitivity analysis varying the satellite share (5–20 %), test start year (2010–2018), fees and cash yield.

## Limitations

- **Survivorship bias.** The 16 candidates are ETFs that exist and are popular today, which favours the satellite.
- **Proxies.** These are US-listed ETFs in USD converted to EUR, not the UCITS products a European investor would buy. Dividend withholding and fees differ. MSCI World before 2017 is a fixed-weight synthetic blend.
- **A single price source.** Only Yahoo Finance supplies prices. The free fallback (Stooq) currently blocks automated downloads, and Yahoo revises adjusted closes, so a new download can differ slightly from the stored results.
- **No rebalancing in the backtest.** Contributions follow fixed weights and nothing is ever sold. As a result, Bitcoin grows to 41 % of portfolio A, which drives A's −48.6 % max drawdown. The monthly report does steer contributions towards target weights, but that policy was not backtested.

## How to run it from scratch

Requires Python 3.11+. The commands are for Windows PowerShell; on macOS/Linux, activate with `source .venv/bin/activate`.

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt

python scripts/fase1_datos.py      # 1. download prices (Yahoo/FRED) into data/raw/, convert to EUR, validate
python scripts/fase2_backtest.py   # 2. backtest + walk-forward (~2 min) -> resultados/
python scripts/fase3_informe.py    # 3. report + charts -> informes/backtest.md, informes/figuras/
python informe_mensual.py          # 4. monthly report -> informes/AAAA-MM.md (local, git-ignored; sample: informes/ejemplo_2026-11.md)
python -m pytest                   # tests (135)
```

- **Market data is not included.** Yahoo prices are not redistributed, so `data/raw/` is git-ignored and step 1 downloads it. Re-running `fase1_datos.py` reuses that cache, and `--refresh` downloads everything again.
- **Monthly report.** It reads `cartera.yaml` (your holdings, git-ignored). If that file is missing, it uses [cartera.example.yaml](cartera.example.yaml) and says so. To use real amounts, copy the example to `cartera.yaml`.
- **Optional sensitivity analysis.** `python scripts/sensibilidad.py` takes about 20 minutes. Then re-run `python scripts/fase3_informe.py` to add its section to the report.
- **Tests need no network.** They use synthetic prices.

## Repository structure

```
inversion-lab/
├── config.yaml               # assets, proxies, weights, fees, tax brackets, report thresholds
├── cartera.example.yaml      # example holdings (copy to cartera.yaml, which is git-ignored)
├── informe_mensual.py        # monthly report entry point
├── scripts/
│   ├── fase1_datos.py        # download, EUR conversion, validation
│   ├── fase2_backtest.py     # main experiment (with and without Bitcoin)
│   ├── fase3_informe.py      # backtest report and charts
│   └── sensibilidad.py       # sensitivity analysis
├── src/inversion_lab/
│   ├── data.py               # Yahoo/FRED download, cache, FX, synthetic proxy, splicing
│   ├── validate.py           # data quality checks
│   ├── signals.py            # "buy cheap" rules and features (lagged one day)
│   ├── backtest.py           # monthly-contribution simulator with fees
│   ├── walkforward.py        # rule grid, walk-forward selection, random control
│   ├── experiment.py         # full experiment and pre-registered verdict
│   ├── metrics.py            # XIRR, TWR, drawdown, volatility, Sharpe
│   ├── fiscal.py             # Spanish capital-gains tax
│   ├── monthly.py            # monthly allocation without selling, warnings
│   ├── report.py, fmt.py     # charts, tables, Spanish number formatting
│   └── config.py
├── tests/                    # 135 pytest tests (look-ahead, metrics, simulator, data, monthly report)
├── data/                     # README with sources/proxies, validation report (raw data not included)
├── resultados/               # experiment outputs (CSV/JSON)
├── informes/                 # backtest report, monthly report, figures
├── DECISIONES.md             # 29 logged design decisions with their rationale
├── RESUMENES.md, PROGRESO.md, RESUMEN_NOCHE.md   # phase summaries and progress log
└── LICENSE
```

The reports, code comments and decision log are in Spanish. Identifiers are in English.

## License

[MIT](LICENSE) © Miguel Diez

> **Educational project. Not financial advice.**
