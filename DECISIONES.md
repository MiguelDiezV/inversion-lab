# Decisiones tomadas sin consultar (para revisar)

Criterio general: la opción más prudente y que menos favorezca artificialmente al satélite.

## Fase 1: datos
| # | Decisión | Motivo |
|---|---|---|
| D1 | **Bitcoin = 5 % del núcleo** (World 76 %, EM 19 % cuando hay BTC; 80/20 antes). | El prompt dice "pequeña exposición" sin cifra. 5 % es pequeño pero visible. Configurable en `config.yaml` (`nucleo.peso_btc`). |
| D2 | **Bitcoin entra en el núcleo desde oct-2014** (primer mes completo con datos en Yahoo). | "Desde que exista" en los datos. Un ETP comprable desde España llegó más tarde (~2019-2020), así que antes es hipotético. |
| D3 | **MSCI World antes de 2017 = 55 % SPY + 45 % EFA**, y URTH solo desde 2017. | URTH (2012) tiene precios poco fiables en 2012-2016. Pesos 55/45 aproximan el peso de EE. UU. en MSCI World en 2004-2011 (~50-55 %). Tracking frente a URTH 2017-2026: correlación mensual 0,994. |
| D4 | **16 candidatos al satélite**: S&P 500, Europa, Japón, Pacífico ex-Japón, small caps EE. UU., value EE. UU., calidad, mínima volatilidad, dividendos y 6 sectores SPDR (tecnología, salud, financiero, consumo básico, energía, industrial) e inmobiliario. | ETFs amplios con UCITS equivalente y el histórico más largo posible. No incluyo oro, materias primas, bonos ni emergentes (ya están en el núcleo). |
| D5 | **Tipo de cambio**: Yahoo, corregido con FRED si difiere > 2 % y completado con FRED antes de dic-2003. | Yahoo tiene ticks erróneos conocidos en EURUSD=X; FRED es la fuente oficial (Reserva Federal). |
| D6 | **Comisiones**: fondos indexados 0 €; ETF/ETP 0,12 % con mínimo 1 € y máximo 25 € por operación (tarifa MyInvestor consultada en nov-2026). Sin coste de cambio de divisa (los UCITS se compran en EUR). | Es la tarifa real del broker del usuario. El mínimo de 1 € pesa mucho con 15 €/mes de satélite; por eso habrá análisis de sensibilidad con otras comisiones. |
| D7 | **Los datos brutos (`data/raw/`) se suben a git**; los procesados no. | Yahoo recalcula el histórico ajustado; guardar los brutos hace el backtest reproducible exactamente. Son ~5 MB. |
