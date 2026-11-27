# Informe mensual 2026-11

Datos de mercado hasta el 2026-11-27. Cartera leída de `cartera.example.yaml` (**importes de ejemplo**): 8.200 € en total. Aportación del mes: 100 €.

## Resumen

1. Aporta **100,00 € al núcleo** este mes: MSCI World 28,05 €, MSCI Emerging Markets 71,95 €, Bitcoin 0,00 €.
2. **0 € al satélite**: el backtest no lo justifica (fuera de muestra B queda en −0,99 pp de XIRR frente a aportar solo al núcleo y gana en el 20 % de las ventanas de 3 años).
3. 3 avisos abajo (incluye que la cartera usada es de **ejemplo**).

## Aportaciones propuestas

Reparto que acerca el núcleo a sus pesos objetivo **sin vender nada** (se aporta más a lo que está por debajo de su peso).

| parte | activo | producto | valor actual | peso actual | objetivo | aportar | comisión estimada | peso tras aportar |
|---|---|---|---:|---:|---:|---:|---:|---:|
| núcleo | MSCI World | Fondo indexado MSCI World (p. ej. Fidelity MSCI World Index, Vanguard Global Stock Index) | 6.200 € | 75,6 % | 76,0 % | **28,05 €** | 0,00 € | 75,0 % |
| núcleo | MSCI Emerging Markets | Fondo indexado MSCI Emerging Markets (p. ej. Vanguard Emerging Markets Stock Index) | 1.300 € | 15,9 % | 19,0 % | **71,95 €** | 0,00 € | 16,5 % |
| núcleo | Bitcoin | 21Shares Bitcoin Core ETP | 700 € | 8,5 % | 5,0 % | **0,00 €** | 0,00 € | 8,4 % |
| | **Total** | | 8.200 € | | | **100,00 €** | 0,00 € | |

## Por qué no se propone satélite

El backtest (`informes/backtest.md`) comparó aportar todo al núcleo con dedicar el 15 % a ETFs "baratos" según reglas elegidas sin mirar al futuro (walk-forward 2014-2026). Con los criterios fijados antes de ver los resultados:

| criterio | con Bitcoin | sin Bitcoin | exigido |
|---|---:|---:|---:|
| Ventaja de XIRR anual del satélite | −0,99 pp ✗ | +0,02 pp ✗ | ≥ +0,25 pp |
| Ventanas de 3 años en que gana | 20 % ✗ | 20 % ✗ | ≥ 60 % |
| Cuánto peor es su máxima caída | −5,5 pp ✓ | +1,7 pp ✓ | ≤ +2 pp |
| Selecciones al azar que supera | 78 % ✓ | 69 % ✗ | ≥ 75 % |

En resumen: las reglas de "comprar barato" no ganaron a aportar siempre al núcleo fuera de muestra, la pequeña ventaja que mostraban al elegirlas desapareció en los años siguientes, y el satélite añade comisiones (mínimo 1 € por compra de ETF) y ETFs que, a diferencia de los fondos, no se pueden traspasar sin tributar. Por eso este informe recomienda **solo el núcleo**. Si algún día se repite el backtest con más datos y el veredicto cambia, el informe lo recogerá automáticamente.

## Señales del satélite en observación (NO son una recomendación)

Regla vigente según el walk-forward: **caída desde máx. 12 m ≥ 30 %, compra 1, sin señal → núcleo**. Se muestran solo para seguir el sistema; como el satélite no está validado, no se propone comprarlos.

| activo | producto UCITS | caída desde máx. 12 m | bajo media 200 d | rend. 3 m | rend. 6 m | rend. 12 m | cumple la regla | puntuación | avisos |
|---|---|---:|---:|---:|---:|---:|:---:|---:|---|
| Tecnología | SPDR S&P US Technology Select Sector UCITS ETF | 21,2 % | 5,6 % | −10,2 % | −14,6 % | +11,4 % | no | — | sigue cayendo: −10 % en 3 meses |
| Energía | SPDR S&P US Energy Select Sector UCITS ETF | 11,5 % | −6,9 % | +0,0 % | +11,0 % | +43,6 % | no | — | — |
| Japón | iShares Core MSCI Japan IMI UCITS ETF | 10,3 % | 0,7 % | −3,1 % | −1,5 % | +14,8 % | no | — | — |
| Industrial | SPDR S&P US Industrials Select Sector UCITS ETF | 8,3 % | 1,2 % | +0,0 % | −1,7 % | +11,8 % | no | — | — |
| Small caps EE. UU. | SPDR Russell 2000 US Small Cap UCITS ETF | 7,2 % | −0,6 % | −1,9 % | −2,2 % | +12,8 % | no | — | — |
| EE. UU. S&P 500 | iShares Core S&P 500 UCITS ETF (Acc) | 6,4 % | −2,2 % | −0,3 % | +0,5 % | +11,5 % | no | — | — |
| Pacífico ex-Japón | iShares MSCI Pacific ex-Japan UCITS ETF | 5,7 % | 0,2 % | −3,0 % | +2,1 % | +12,1 % | no | — | — |
| Europa | iShares Core MSCI Europe UCITS ETF (Acc) | 4,2 % | −1,9 % | −0,5 % | +2,5 % | +11,7 % | no | — | — |
| Factor calidad | iShares Edge MSCI World Quality Factor UCITS ETF | 3,3 % | −5,5 % | +3,6 % | +5,5 % | +15,8 % | no | — | — |
| Financiero | SPDR S&P US Financials Select Sector UCITS ETF | 3,1 % | −9,5 % | +4,8 % | +15,2 % | +12,7 % | no | — | — |
| Value EE. UU. | iShares Edge MSCI USA Value Factor UCITS ETF | 2,7 % | −10,2 % | +5,7 % | +12,5 % | +29,5 % | no | — | — |
| Salud | SPDR S&P US Health Care Select Sector UCITS ETF | 2,2 % | −19,3 % | +13,6 % | +28,7 % | +29,9 % | no | — | — |
| Mínima volatilidad | iShares Edge MSCI World Minimum Volatility UCITS ETF | 1,9 % | −9,0 % | +6,5 % | +11,7 % | +16,2 % | no | — | — |
| Dividendos EE. UU. | SPDR S&P US Dividend Aristocrats UCITS ETF | 1,4 % | −7,7 % | +5,0 % | +11,2 % | +22,7 % | no | — | — |
| Inmobiliario (REIT) | iShares Developed Markets Property Yield UCITS ETF | 1,1 % | −6,4 % | +6,0 % | +7,0 % | +17,9 % | no | — | — |
| Consumo básico | SPDR S&P US Consumer Staples Select Sector UCITS ETF | 0,2 % | −14,4 % | +15,3 % | +20,5 % | +28,3 % | no | — | — |

"Bajo media 200 d" positivo = el precio está por debajo de su media de 200 sesiones. Rendimientos en euros, con dividendos, calculados sobre los proxies del backtest (ver `data/README.md`).

## Avisos

- No existe `cartera.yaml`: se han usado los **importes de ejemplo** de `cartera.example.yaml`. Copia ese fichero como `cartera.yaml` con tus importes reales.
- Concentración: **MSCI World** supone el 76 % de la cartera. Es lo esperado en un núcleo global, pero conviene saberlo.
- Divisa: aproximadamente el 61 % de la cartera está en activos que cotizan en dólares (sobre todo EE. UU. dentro de MSCI World, y Bitcoin). Los fondos en euros no cubren ese riesgo: si el dólar cae frente al euro, la cartera baja aunque las bolsas no se muevan.

---

*Análisis automático con fines informativos; no es asesoramiento financiero.*
