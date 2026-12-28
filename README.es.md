# inversion-lab

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Tests: 135 passing](https://img.shields.io/badge/tests-135%20passing-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey.svg)](LICENSE)

🇬🇧 [English version](README.md)

> **Proyecto educativo. No es asesoramiento financiero.**

**Pregunta:** si inviertes una cantidad fija cada mes, ¿destinar una parte a activos que parecen
"baratos" gana a aportar siempre al mismo fondo indexado?

Este repositorio lo responde con un backtest de aportaciones mensuales validado fuera de muestra.
También genera un informe mensual que aplica el resultado. El sistema solo analiza y propone: nunca
compra, no se conecta a ningún broker y no maneja credenciales.

## Resultado

Fuera de muestra (ene-2014 → nov-2026, 100 €/mes, 15.500 € aportados):

| | A · solo núcleo | B · núcleo 85 % + satélite "barato" 15 % | B − A |
|---|---:|---:|---:|
| Con Bitcoin (5 % del núcleo) | 54.806 € · XIRR 18,06 % | 50.968 € · XIRR 17,07 % | **−0,99 pp/año** |
| Sin Bitcoin | 33.867 € · XIRR 11,41 % | 33.912 € · XIRR 11,43 % | **+0,02 pp/año** |

- **El satélite no se justifica.** Con Bitcoin pierde, sobre todo porque su núcleo es solo el 85 % y por tanto lleva menos Bitcoin; sin Bitcoin empata.
- **No es estable.** B gana solo en 2 de 10 ventanas móviles de 3 años. Incluso la mejor de las 50 reglas, elegida a posteriori, solo añade +0,13 pp/año en 2004-2026.
- **No es robusto.** No supera los criterios en ninguna de las 28 variantes de sensibilidad. Matiz: si el periodo de prueba empieza en 2016-2018, B gana hasta +0,56 pp/año, pero depende de la caída de 2020 y gana en pocas ventanas.
- **Los criterios para aprobarlo se fijaron antes de ver los resultados.** B tenía que superar a A en ≥ +0,25 pp/año, ganar en ≥ 60 % de las ventanas de 3 años, tener una caída máxima no más de 2 pp peor que la de A y superar al ≥ 75 % de las selecciones al azar.

| Valor de la cartera (A frente a B) | Diferencia de XIRR en ventanas de 3 años | Sensibilidad |
|---|---|---|
| ![Valor de la cartera](informes/figuras/valor.png) | ![Ventanas de 3 años](informes/figuras/xirr_ventanas_3a.png) | ![Sensibilidad](informes/figuras/sensibilidad.png) |

Informe completo, con 7 gráficos, tablas, fiscalidad y glosario: [informes/backtest.md](informes/backtest.md).

## Método

- **Datos y proxies.** Cierres diarios ajustados de Yahoo Finance (`yfinance`), pasados a euros. Desde el 27 dic 2026 el EUR/USD sale de FRED `DEXUSEU`, y Yahoo solo se usa después del último dato de FRED. Los resultados publicados se calcularon con la fuente anterior (Yahoo, corregido con FRED); repetidos con la nueva, no cambia ninguna comprobación ni la conclusión ([data/README.md](data/README.md#tipo-de-cambio-eurusd-usd-por-1-eur)).
  - **MSCI World:** antes de 2017 es una mezcla sintética de 55 % SPY + 45 % EFA, empalmada con URTH desde 2017.
  - **MSCI EM:** EEM.
  - **Bitcoin:** BTC-USD.
  - **Candidatos del satélite:** 16 ETFs estadounidenses con mucho historial (regiones, factores, sectores e inmobiliario).
  - **Comprobaciones:** validación automática de huecos, saltos y fechas.
  - Detalles: [data/README.md](data/README.md).
- **Estrategias comparadas.**
  - **A:** el 100 % al núcleo (80 % MSCI World / 20 % MSCI EM; desde oct-2014, el 5 % del núcleo va a Bitcoin).
  - **B:** el 85 % al mismo núcleo y el 15 % al ETF (o ETFs) que elija una regla de "comprar barato". Hay 50 reglas: caída desde el máximo de 12 meses, distancia por debajo de la media de 200 días y peor rendimiento de N meses, comprando el mejor candidato o los 3 mejores. Si ningún candidato cumple la regla, el dinero del satélite de ese mes espera en liquidez o va al núcleo.
- **Validación walk-forward.** Para cada año de prueba desde 2014 se elige la regla con mejor XIRR entre 2004 y el año anterior, y se aplica ese año. También se muestra una partición simple entrenamiento/prueba.
- **Sin mirar al futuro.** Las señales usan precios hasta el día anterior y las compras se hacen al cierre del primer día hábil del mes. Los tests alteran los precios futuros y comprueban que las decisiones no cambian.
- **Métricas.**
  - **XIRR:** la rentabilidad ponderada por el dinero, la adecuada con aportaciones mensuales.
  - **Métricas de riesgo** (volatilidad, caída máxima y recuperación, Sharpe): calculadas sobre rentabilidades ponderadas por tiempo.
  - **Costes:** comisiones (0,12 % con mínimo de 1 € en ETF/ETP, 0 € en fondos indexados) e IRPF del ahorro.
- **Controles.**
  - Repetición sin Bitcoin.
  - 200 selecciones al azar con el mismo calendario.
  - Ventanas móviles de 3 y 5 años.
  - Análisis de sensibilidad que cambia el % de satélite (5-20 %), el inicio del periodo de prueba (2010-2018), las comisiones y la remuneración de la liquidez.

## Limitaciones

- **Sesgo de supervivencia.** Los 16 candidatos son ETFs que existen y son populares hoy, y eso favorece al satélite.
- **Proxies.** Son ETFs de EE. UU. en dólares pasados a euros, no los productos UCITS que compraría un inversor europeo; la retención sobre dividendos y los costes son distintos. El MSCI World anterior a 2017 es una mezcla sintética con pesos fijos.
- **Una sola fuente de precios.** Solo Yahoo Finance da precios. La alternativa gratuita (Stooq) bloquea ahora las descargas automáticas, y Yahoo revisa los cierres ajustados, así que una descarga nueva puede diferir un poco de los resultados guardados.
- **Sin reequilibrio en el backtest.** Las aportaciones siguen pesos fijos y nunca se vende nada. Por eso Bitcoin llega a ser el 41 % de la cartera A, lo que explica su caída máxima de −48,6 %. El informe mensual sí reparte las aportaciones hacia los pesos objetivo, pero esa política no se ha probado en el backtest.

## Cómo ejecutarlo desde cero

Necesita Python 3.11 o superior. Los comandos son para PowerShell en Windows; en macOS/Linux, activa el entorno con `source .venv/bin/activate`.

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt

python scripts/fase1_datos.py      # 1. descarga precios (Yahoo/FRED) en data/raw/, los pasa a euros y los valida
python scripts/fase2_backtest.py   # 2. backtest + walk-forward (~2 min) -> resultados/
python scripts/fase3_informe.py    # 3. informe + gráficos -> informes/backtest.md, informes/figuras/
python informe_mensual.py          # 4. informe mensual -> informes/AAAA-MM.md (local, ignorado por git; ejemplo: informes/ejemplo_2026-11.md)
python -m pytest                   # tests (135)
```

- **Los datos de mercado no se incluyen.** Los precios de Yahoo no se redistribuyen, así que `data/raw/` está en `.gitignore` y el paso 1 los descarga. Las ejecuciones siguientes de `fase1_datos.py` reutilizan esa caché, y `--refresh` lo vuelve a descargar todo.
- **Informe mensual.** Lee `cartera.yaml` (tus importes; está en `.gitignore`). Si no existe, usa [cartera.example.yaml](cartera.example.yaml) y lo indica en el informe. Para usar tus importes reales, copia el ejemplo como `cartera.yaml`. El informe propone cuánto aportar a cada parte del núcleo para acercarse a sus pesos objetivo **sin vender** y muestra el satélite solo si el backtest lo validó. Si ya tienes los datos descargados, `python informe_mensual.py --sin-actualizar` no vuelve a descargarlos.
- **Análisis de sensibilidad (opcional).** `python scripts/sensibilidad.py` tarda unos 20 minutos. Después, `python scripts/fase3_informe.py` añade su sección al informe.
- **Los tests no necesitan red.** Usan precios sintéticos.

## Estructura del repositorio

```
inversion-lab/
├── config.yaml               # activos, proxies, pesos, comisiones, tramos de IRPF, umbrales del informe
├── cartera.example.yaml      # cartera de ejemplo (cópiala como cartera.yaml, que está en .gitignore)
├── informe_mensual.py        # punto de entrada del informe mensual
├── scripts/
│   ├── fase1_datos.py        # descarga, conversión a euros, validación
│   ├── fase2_backtest.py     # experimento principal (con y sin Bitcoin)
│   ├── fase3_informe.py      # informe del backtest y gráficos
│   └── sensibilidad.py       # análisis de sensibilidad
├── src/inversion_lab/
│   ├── data.py               # descarga Yahoo/FRED, caché, divisa, proxy sintético, empalmes
│   ├── validate.py           # control de calidad de los datos
│   ├── signals.py            # reglas de "comprar barato" y variables (retrasadas un día)
│   ├── backtest.py           # simulador de aportaciones mensuales con comisiones
│   ├── walkforward.py        # cuadrícula de reglas, selección walk-forward, control al azar
│   ├── experiment.py         # experimento completo y veredicto con criterios fijados de antemano
│   ├── metrics.py            # XIRR, TWR, caídas, volatilidad, Sharpe
│   ├── fiscal.py             # IRPF del ahorro
│   ├── monthly.py            # reparto mensual sin vender, avisos
│   ├── report.py, fmt.py     # gráficos, tablas, formato numérico en español
│   └── config.py
├── tests/                    # 135 tests de pytest (mirar al futuro, métricas, simulador, datos, informe mensual)
├── data/                     # README con fuentes y proxies, informe de validación (sin datos brutos)
├── resultados/               # resultados del experimento (CSV/JSON)
├── informes/                 # informe del backtest, informe mensual, gráficos
├── DECISIONES.md             # 29 decisiones de diseño con su motivo
├── RESUMENES.md, PROGRESO.md, RESUMEN_NOCHE.md   # resúmenes por fase y registro de progreso
└── LICENSE
```

## Licencia

[MIT](LICENSE) © Miguel Diez

> **Proyecto educativo. No es asesoramiento financiero.**
