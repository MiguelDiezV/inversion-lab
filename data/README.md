# Datos

## Fuentes
| dato | fuente principal | alternativa | notas |
|---|---|---|---|
| Precios de ETFs y Bitcoin | Yahoo Finance vía `yfinance` (cierre ajustado: incluye dividendos y splits) | Stooq (CSV diario) | En nov-2026 Stooq responde con un reto JavaScript anti-bots y no sirve para descargas automáticas. El código lo intenta igualmente y, si falla, usa la caché de `data/raw/`. |
| EUR/USD (USD por 1 EUR) | FRED `DEXUSEU` (desde 1999, sin clave): cambio de mediodía en Nueva York del mismo día | Yahoo `EURUSD=X` (desde dic-2003), solo después del último dato de FRED | Ver "Tipo de cambio EUR/USD" más abajo. Hasta el 27 dic 2026 la fuente principal era Yahoo. |

Los ficheros brutos se guardan en `data/raw/<ticker>.csv` (columnas `date, close, source`) y se reutilizan
salvo que se ejecute `python scripts/fase1_datos.py --refresh`. **No se incluyen en el repositorio** (los precios de Yahoo no se redistribuyen):
la primera ejecución de `scripts/fase1_datos.py` los descarga. Los datos procesados (`data/processed/`)
se regeneran siempre a partir de `data/raw/`.

## Tipo de cambio EUR/USD (USD por 1 EUR)
**Desde el 27 dic 2026, FRED es la fuente principal en todo el periodo** (`combine_fx`):
- Hasta el último dato de FRED: su valor. En sus festivos (fechas con dato de Yahoo y sin FRED; 234 hasta dic-2026), su último valor.
- Después del último dato de FRED: Yahoo de la sesión siguiente (d+1), que es el cambio de d (ver abajo); en la última fecha, el último dato de Yahoo. En dic-2026 son 3 sesiones (del 7 al 9 de diciembre; FRED acaba el día 4).
- Antes del primer dato de FRED, Yahoo del mismo día (con los datos actuales no ocurre: Yahoo empieza en 2003).
- En los tramos con Yahoo, un valor que se aleje más de un 2 % del FRED más cercano se descarta y se arrastra el anterior.
- Si falta una de las dos fuentes entera, se usa la otra.

**Por qué.** Antes la fuente principal era Yahoo, con FRED antes de dic-2003 y donde Yahoo se desviaba más de un 2 % (15 ticks erróneos). Comparando las dos series:

| años | n (media anual) | media \|ln Yahoo[d] − ln FRED[d]\| | media \|ln Yahoo[d] − ln FRED[d−1]\| | correlación de las variaciones diarias con FRED[d] / FRED[d−1] |
|---|---|---|---|---|
| 2004–2009 | 248 | 11–43 pb | 32–92 pb | 0,44–0,87 / −0,13–0,02 |
| 2010 | 250 | 36 pb | 44 pb | 0,53 / 0,40 |
| 2011–2026 | 249 | 22–54 pb | 9–25 pb | 0,04–0,33 / 0,63–0,86 |

Desde agosto de 2010 (el cambio se ve entre el 4 y el 6 de agosto), el valor que Yahoo fecha en d es, en la práctica, el de d−1: el precio de un ETF del día d se dividía por el cambio de la víspera y la serie diaria en euros ganaba ruido. FRED se elige porque su hora está documentada (*noon buying rates in New York*, publicación H.10 de la Reserva Federal), no por el efecto en ningún resultado. Antes de 2010 Yahoo y FRED tampoco coinciden (11–43 pb de media) porque se toman a horas distintas; el cambio de fuente mueve el tipo una media del 0,18 % en 2003–2010 y del 0,33 % desde agosto de 2010.

**Efecto en los datos procesados:** `precios_usd.csv` no cambia (salvo el redondeo de la caché, abajo); `precios_eur.csv` cambia solo por el divisor: `precios_eur = precios_usd / eurusd` exacto antes y después.

**Efecto en los resultados:** los publicados en `resultados/` e `informes/backtest.md` se calcularon antes de esta corrección. Repetidos el backtest y la sensibilidad con la divisa corregida, no cambia ninguna comprobación ni la conclusión.

### Limitaciones
- **Festivos de FRED con mercado abierto** (Columbus Day, Veterans Day…): el cambio no se mueve ese día y el movimiento del euro se acumula en la sesión siguiente. Por ejemplo, World en EUR sube un 15,1 % el 13 oct 2008 (festivo de FRED), solo por la parte en USD.
- **Cola con Yahoo:** depende de que Yahoo siga desfasado un día. Son pocas sesiones al final de la serie.
- **Redondeo de la caché:** `data/raw/` guarda 6 decimales. Unos `data/processed/` generados en la misma ejecución que descarga (con precisión completa) difieren de los regenerados desde la caché en hasta 1,1 × 10⁻⁷ relativo. Así estaban los datos de antes del 27 dic 2026.

## S&P 500 de Robert Shiller (1871–hoy, mensual, USD)
- **Fuente:** `ie_data.xls`, hoja "Data", de [shillerdata.com](https://shillerdata.com/) (datos de *Irrational Exuberance*).
  La página enlaza el fichero en `img1.wsimg.com` con un identificador que cambia en cada actualización, así que
  `shiller_url()` lo lee de la página en cada descarga. La copia antigua de Yale (`econ.yale.edu/~shiller/data/ie_data.xls`)
  dejó de actualizarse en 2023.
- **Caché:** `data/raw/shiller_ie_data.xls` (ignorado por git); `load_shiller(refresh=True)` la renueva. Si la descarga falla, se usa la caché.
- **Columnas:** `price` (P), `dividend` (D), `cpi` (CPI) y `tr_nominal`, índice de rentabilidad total nominal:
  `r_t = (P_t + D_t/12) / P_{t-1} − 1`, encadenado desde 1 en ene-1871. En términos reales: `tr_nominal / cpi`.
  Comprobado: deflactado con el CPI coincide con la columna "Real Total Return Price" de Shiller (diferencia < 1e-14).
- **Fechas:** `AAAA.MM`, donde los decimales son el mes: `1871.1` es octubre y `1871.01` enero. Se etiquetan con el día 1 del mes.
- **Final de la serie:** se quitan los últimos meses sin dividendo (en dic-2026 la serie acaba en sep-2026).

### Limitaciones
- **P es la media mensual de los cierres diarios, no el cierre de fin de mes** (salvo el último mes publicado, que es el cierre de un día concreto).
  Promediar suaviza la serie: la volatilidad mensual y las caídas máximas salen algo menores que con cierres, y los rendimientos
  de meses consecutivos quedan ligeramente autocorrelados. No es lo que vería un inversor que compra un día concreto del mes.
- **D es un dividendo anual (suma de 12 meses)** interpolado a partir de datos trimestrales o anuales; `D/12` reparte el dividendo
  por igual entre los meses. Los últimos meses de D son estimaciones que Shiller revisa.
- **Antes de 1926** el índice es la reconstrucción de Cowles, no el S&P 500 real; y en todo el periodo hay sesgo de supervivencia
  (el mercado de EE. UU. es el que mejor ha salido del siglo XX).
- **Sin costes, sin impuestos y en USD:** no es lo que vive un inversor en euros. El CPI es el de EE. UU.; los últimos meses de CPI son estimados.

## Tipo monetario del euro (EONIA → €STR, diario, % anual ACT/360)
- **Fuente:** API del portal de datos del BCE (`https://data-api.ecb.europa.eu/service/data/<clave>?format=csvdata`, sin clave de API).
  | tramo | serie | clave | desde |
  |---|---|---|---|
  | hasta 2019-09-30 | EONIA | `EON.D.EONIA_TO.RATE` | 1999-01-04 |
  | desde 2019-10-01 | €STR (tipo medio ponderado por volumen) | `EST.B.EU000A2X2A25.WT` | 2019-10-01 |
- **Fecha:** el día al que se refiere el tipo (el €STR se publica al día hábil siguiente).
- **Caché:** `data/raw/eur_overnight.csv` (ignorado por git); `get_euro_overnight(refresh=True)` la renueva. Si la descarga falla, se usa la caché.
- **Factor acumulado** `cash_growth(tipos, inicio, fin)`: `G = Π (1 + r_i/100 · d_i/360)`, con `d_i` los días naturales hasta el siguiente fixing
  (fines de semana y festivos con el tipo del último día hábil, como el índice compuesto del €STR). **Sin suelo en 0**: con tipos
  negativos G < 1 (jun-2014 → jul-2022: G = 0,970).

### Limitaciones
- **Salto de −8,5 pb en el empalme:** desde oct-2019 el EONIA se calculaba como €STR + 8,5 pb, así que el 2019-09-30 → 2019-10-01 el tipo baja de −0,451 % a −0,549 % sin que cambie el mercado.
- Es un tipo interbancario: un ahorrador no lo cobra tal cual (cuentas remuneradas y monetarios van por debajo, por comisiones o por tipos de cuenta) y la remuneración tributa. Es una cota alta de lo que rinde el efectivo de verdad.

## Mercado de EE. UU. y letra a 1 mes de Kenneth French (diario desde 1926-07-01, USD)
- **Fuente:** biblioteca de datos de [Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), factores Fama/French de 3 factores:
  - diario: `https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip`
  - mensual (para reconstruir el tipo diario y para validar): `https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip`
- **Qué contiene:** `Mkt-RF` es la rentabilidad del mercado de EE. UU. (todas las acciones de CRSP en NYSE, AMEX y NASDAQ, ponderadas por capitalización, **con dividendos reinvertidos**) menos `RF`, la letra del Tesoro a 1 mes. La letra viene de **Ibbotson Associates hasta mayo de 2024 y del ICE BofA US 1-Month Treasury Bill Index desde junio de 2024**. En el diario, `RF` es el tipo diario simple que, compuesto sobre las sesiones del mes, da el de la letra a 1 mes. Los datos vienen en %.
- **Columnas de `load_french_daily()`** (carga los dos ficheros, el diario y el mensual), en tanto por uno:
  - `rf`: tipo diario **reconstruido desde la letra mensual**, `rf = (1 + RF_mes)^(1/sesiones_del_mes) − 1`, sin redondear (ver "Redondeo de RF diario y corrección").
  - `r_mkt = (Mkt−RF) + rf`, con `Mkt−RF` del fichero diario.
  - `rf_publicado`: el `RF` del fichero diario, tal cual (redondeado).
  - `tr_mkt = Π (1 + r_mkt)` y `cash = Π (1 + rf)`, encadenados desde la primera sesión.
  - Si a un mes del diario le falta la letra mensual, da error; si las versiones de CRSP de los dos ficheros no coinciden, avisa.

  `load_french_monthly()` da `r_mkt` y `rf` mensuales (fecha = día 1 del mes; solo el primer bloque del fichero, sin el anual).
- **Versión:** `df.attrs["version"]` guarda la línea del fichero que dice con qué base de datos de CRSP se creó. **French revisa el histórico en cada actualización** (CRSP corrige datos y la fuente de la letra cambió en 2024), así que una descarga futura puede dar cifras algo distintas. La validación de abajo es de la versión *202610 CRSP database* (descargada el 27 dic 2026).
- **Caché:** `data/raw/french_factors_daily.zip` y `data/raw/french_factors_monthly.zip` (ignorados por git: no se redistribuyen); `refresh=True` los renueva. Si la descarga falla, se usa la caché.
- **Lectura:** cabecera = primera línea con `Mkt-RF`; filas con fecha de 8 dígitos (diario) o 6 (mensual) hasta la siguiente cabecera; notas y pie ignorados. Un valor <= −99 (dato que falta en la notación de French) en `Mkt-RF` o `RF` da error.
- **Validación:** `python scripts/validar_french.py`.

### Validación (versión 202610, 27 dic 2026)
**Calendario:** del 1926-07-01 al 2026-10-30, 26 360 sesiones. Dos huecos de más de 5 días naturales: el cierre bancario de 1933 (del 3 al 15 de marzo) y el 11-S (del 10 al 17 de septiembre de 2001). **1158 sesiones en sábado**, desde el 1926-07-10 hasta el 1952-05-24 (la bolsa de Nueva York abría los sábados). Ningún domingo.

#### Redondeo de RF diario y corrección
**`RF` diario viene redondeado a 2 decimales en %** (solo toma los valores 0,00, 0,01, …, 0,06). Un tipo diario por debajo de 0,005 % (≈ 1,3 % anual) sale 0: hay 315 meses en los que el diario publicado es 0 todas las sesiones y la letra mensual no. El error no se compensa entre meses, y `r_mkt` lo hereda si se construye como (Mkt−RF) + RF publicado.

La nota del fichero diario dice que *"the Tbill return is the simple daily rate that, over the number of trading days compounds to 1-month TBill rate"*. Por eso el tipo diario se reconstruye desde la letra mensual: `(1 + RF_mes)^(1/sesiones_del_mes) − 1`. Comprobación: redondeado a 2 decimales, el tipo reconstruido coincide con el publicado en el **99,09 % de las sesiones** (26 119 de 26 360). Los 12 meses que no coinciden se apartan exactamente 0,01 puntos por sesión:
- 9 están en el borde del redondeo (el reconstruido sin redondear queda a menos de 0,0003 puntos de x,xx5): 1950-09, 1955-04, 1963-11, 1965-12, 1967-05, 2000-12, 2004-08, 2026-01 y 2026-07.
- 1994-05 (0,0152 frente a 0,01 publicado) cuadraría con 22 sesiones en vez de 21.
- 1968-06 y 1968-09 (0,0252 frente a 0,02) son meses de la crisis administrativa de 1968, con la bolsa cerrada los miércoles (17 sesiones); cuadran si French divide entre 18 o más días. No está verificado.

**Antes y después** (diario encadenado por meses frente al fichero mensual, 1204 meses, de 1926-07 a 2026-10):
| serie | dif. media | dif. media abs. | dif. máx. abs. | anualizada diario | anualizada mensual | dif. |
|---|---|---|---|---|---|---|
| `r_mkt` con RF publicado (antes) | −0,69 pb/mes | 4,7 pb | 40,0 pb (1931-09) | 10,25 % | 10,34 % | −9,3 pb/año |
| `r_mkt` con RF reconstruido (después) | +0,12 pb/mes | 1,4 pb | 37,9 pb (1931-09) | 10,35 % | 10,34 % | +1,1 pb/año |
| `rf` publicado (antes) | −0,78 pb/mes | 4,4 pb | 13,0 pb (1931-03) | 3,19 % | 3,29 % | −9,7 pb/año |
| `rf` reconstruido (después) | 0 | 0 | 0 | 3,29 % | 3,29 % | 0 |

`rf` reconstruido cuadra con la letra mensual por construcción, así que **no es una prueba**. La prueba es `r_mkt`, cuyo `Mkt−RF` sale del fichero diario: su diferencia anualizada pasa de −9,3 a +1,1 pb/año, y por décadas (pb/año) pasa de ir de −38 a +13 a ir de −0,9 a +3,7:

| década | 1920s | 1930s | 1940s | 1950s | 1960s | 1970s | 1980s | 1990s | 2000s | 2010s | 2020s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `rf` publicado | −22,6 | −17,8 | −40,8 | −15,5 | −1,1 | −1,2 | −8,5 | −9,0 | −0,1 | −0,8 | +12,7 |
| `r_mkt` antes | −21,9 | −17,2 | −37,7 | −14,6 | +1,9 | +0,1 | −6,4 | −7,8 | −1,0 | −0,8 | +12,5 |
| `r_mkt` después | +0,8 | +0,9 | +3,7 | +1,2 | +3,6 | +1,6 | +2,6 | +1,3 | −0,9 | +0,1 | +0,3 |

Queda un residuo pequeño y casi siempre positivo (+1 a +4 pb/año en varias décadas), sin causa verificada. Meses con más de 15 pb de diferencia en `r_mkt`: 4 antes (1930-01, 1931-09, 1973-12 y 1989-05) y 3 después (1931-09: −37,9; 1973-12: +19,0; 1998-10: +17,2). **Septiembre de 1931 se aparta unos 40 pb del mensual con los dos tipos (−29,11 % o −29,09 % frente a −28,71 %), sin causa verificada.** El redondeo no lo explica (como mucho ≈ 13 pb en un mes); quizá el diario y el mensual salen de ficheros distintos de CRSP. No se corrige.

#### Frente a Yahoo
Rentabilidades mensuales con cierres de fin de mes; antes = con RF publicado, después = con RF reconstruido:
| serie | periodo | meses | correlación (antes → después) | anualizada French (antes → después) | anualizada Yahoo | dif. después |
|---|---|---|---|---|---|---|
| `^GSPC` (S&P 500 sin dividendos) | 1928-01 – 2026-10 | 1186 | 0,9894 → 0,9894 | 10,00 % → 10,10 % | 6,33 % | +3,77 pp/año |
| `^SP500TR` (S&P 500 con dividendos) | 1988-02 – 2026-10 | 465 | 0,9886 → 0,9888 | 11,44 % → 11,45 % | 11,42 % | +0,03 pp/año |

French supera a `^GSPC` por los dividendos y queda casi igual que `^SP500TR`. La correlación no llega a 0,99 porque no es el mismo índice: French es todo el mercado (con pequeñas empresas y NASDAQ) y el S&P 500 son grandes empresas. Los meses que más se separan son los de la burbuja de 1999–2000 y algunos de 1930–1933 y 1955. Con `^GSPC` en el mismo periodo que `^SP500TR` la correlación es la misma (0,988), así que no es un problema de los datos de Yahoo.

**Días extremos** (`r_mkt` de French frente a `^GSPC`, precio):
| día | French | `^GSPC` |
|---|---|---|
| 1929-10-28 | −11,23 % | −12,94 % |
| 1987-10-19 | −17,41 % | −20,47 % |
| 2020-03-16 | −11,99 % | −11,98 % |

En 1929 y 1987 French cae menos que el S&P 500 (todo el mercado, con NASDAQ, frente a grandes empresas); en 2020 coinciden.

### Limitaciones
- **El tipo diario es reconstruido**, no observado: reparte la letra mensual por igual entre las sesiones del mes (compuesto), como dice la nota del fichero. Dentro de un mes no recoge cambios de tipo. Con el `RF` publicado, el efectivo rendía 9,7 pb/año menos que la letra en toda la serie, y hasta 41 pb/año menos en los años 40.
- **Residuo de `r_mkt`** frente al mensual: +1,1 pb/año en toda la serie y septiembre de 1931 (≈ 40 pb), sin causa verificada.
- **Sesiones en sábado hasta 1952:** la "primera sesión del mes" puede caer en sábado.
- **En USD, sin costes ni impuestos**, y con el sesgo de supervivencia del mercado de EE. UU.

## Japón, Europa y Asia-Pacífico sin Japón de Kenneth French (diario desde 1990-07-02, USD)
- **Fuente:** misma biblioteca, factores de 3 factores por región: `Japan_3_Factors_Daily_CSV.zip` y `Japan_3_Factors_CSV.zip`, `Europe_3_Factors_Daily_CSV.zip` y `Europe_3_Factors_CSV.zip`, `Asia_Pacific_ex_Japan_3_Factors_Daily_CSV.zip` y `Asia_Pacific_ex_Japan_3_Factors_CSV.zip`.
- **Uso:** `load_french_daily(region="japan" | "europe" | "asia_pacific_ex_japan")` y `load_french_monthly(region=...)`. Caché en `data/raw/french_<región>_daily.zip` y `..._monthly.zip`; no se suben al repositorio.
- **Qué es:** mercado de cada región con dividendos, en USD (no en moneda local), y `RF` = la misma letra a 1 mes de EE. UU. que el fichero de EE. UU. Se construyen con datos de Bloomberg, no de CRSP (`df.attrs["version"]`: *202610 Bloomberg database*).
- **Mismo tratamiento que EE. UU.:** el `RF` diario viene redondeado a 2 decimales (solo valores 0,00 a 0,03 %; 87 meses con 0 todos los días y letra mensual > 0) y se reconstruye desde el mensual. Estos ficheros no traen la nota de cómo se calcula el `RF` diario: que la reconstrucción vale se comprueba abajo con los datos.

### Validación (versión 202610, 27 dic 2026; `python scripts/validar_french.py --region R`)
- **Calendario:** 9.480 sesiones de 1990-07-02 a 2026-10-30 en las tres regiones: exactamente todos los días de lunes a viernes, festivos incluidos (el 25 de diciembre está). `Mkt−RF` vale exactamente 0 solo en 47–54 días, así que en los festivos de un país la región sigue moviéndose con los demás.
- **Diario encadenado por meses frente al mensual** (436 meses, 1990-07 a 2026-10):

| región | `r_mkt` dif. media abs. (antes → después, pb/mes) | anualizada diario después | anualizada mensual | dif. (antes → después, pb/año) |
|---|---|---|---|---|
| Japón | 4,75 → 1,92 | 3,18 % | 3,19 % | −1,8 → −0,7 |
| Europa | 4,60 → 1,81 | 7,63 % | 7,62 % | −0,1 → +1,0 |
| Asia-Pacífico sin Japón | 5,60 → 3,14 | 8,57 % | 8,53 % | +2,5 → +3,6 |

Con el tipo reconstruido el error mensual típico baja a menos de la mitad en las tres; el anualizado queda a menos de 4 pb/año del fichero mensual. Los meses que más se separan van por parejas de signo contrario (Asia-Pacífico 1991-12 −105 pb y 1992-01 +105 pb; Japón 2019-06 +31 y 2019-07 −30): parece un día asignado a un mes distinto en el diario y en el mensual, que se compensa al mes siguiente. No está verificado.

### Limitaciones
- **Solo desde julio de 1990:** 36 años, con ventanas de 10 años solapadas; Japón empieza justo después del máximo de su burbuja (diciembre de 1989).
- **En USD:** incluye la divisa de cada región frente al dólar; no es lo que vive un inversor local ni uno en euros.
- **Calendario de lunes a viernes con festivos**, distinto del de EE. UU.; la letra se reparte entre esos días.
- **Mismas limitaciones de la letra reconstruida** que en EE. UU.

## Proceso
1. Descarga ticker a ticker con reintentos (la descarga en paralelo de Yahoo da errores de DNS/limitación).
2. Calendario de días laborables (lunes-viernes). Los festivos se rellenan con el último precio (máximo 5 días); nunca se rellena hacia atrás.
3. Bitcoin cotiza todos los días: se usan solo sus cierres de días laborables (UTC).
4. MSCI World: antes de 2017 se usa un proxy sintético 55 % SPY (S&P 500) + 45 % EFA (MSCI EAFE), rebalanceado a diario, empalmado con URTH desde 2017-01-02.
5. Conversión a euros: `precio_EUR = precio_USD / EURUSD` del mismo día.
6. Validación (`data/validacion.md`): orden y duplicados de fechas, fines de semana, huecos, precios no positivos, saltos diarios > 15 % (30 % Bitcoin, 5 % divisa) y precios repetidos.

## Proxies
La tabla completa (activo, proxy, fecha de inicio y producto UCITS equivalente) está en `data/validacion.md`, generada por el código.

| activo | proxy | datos en EUR desde |
|---|---|---|
| MSCI World (núcleo) | 55 % SPY + 45 % EFA → URTH (2017) | 2001-08 |
| MSCI Emerging Markets (núcleo) | EEM | 2003-04 |
| Bitcoin (núcleo) | BTC-USD | 2014-09 |
| 16 candidatos del satélite | ETFs de EE. UU. veteranos (SPY, IEV, EWJ, EPP, IWM, IWD, QUAL, USMV, DVY, XLK, XLV, XLF, XLP, XLE, XLI, VNQ) | 1999–2013 según el ETF |

## Limitaciones
- **Proxies en USD de ETFs estadounidenses**, no los productos UCITS que se comprarían. Los ETFs de EE. UU. sufren una retención del 15 % sobre dividendos extranjeros distinta de la de un UCITS irlandés, y los costes (TER) difieren. Afecta igual a todas las estrategias, pero no a todos los activos por igual.
- **MSCI World antes de 2017 es sintético**: pesos fijos 55/45, sin Canadá ni la deriva histórica del peso de EE. UU. Frente a URTH desde 2017: correlación mensual 0,994, tracking error 1,7 %/año, CAGR −0,4 %/año.
- **URTH 2012-2016** tiene precios poco fiables (correlación mensual 0,95 con el sintético frente a 0,996 después): por eso no se usa.
- **Bitcoin** de Yahoo desde sep-2014 (precio spot). Un ETP de Bitcoin comprable desde España no existe hasta ~2019-2020; antes es hipotético.
- **Sesgo de supervivencia**: los 16 candidatos son ETFs que existen y son populares hoy. Un inversor en 2004 no habría sabido que QUAL o USMV iban a existir, ni que estos sectores/regiones seguirían siendo relevantes. Los ETFs cerrados o fusionados no aparecen. Esto favorece al satélite.
- **Cierre ajustado de Yahoo**: Yahoo recalcula el histórico ajustado al pagarse dividendos, así que una descarga futura puede diferir ligeramente. Por eso los brutos se guardan en `data/raw/` (en local, no en el repositorio): con una descarga nueva (nov-2026) la XIRR fuera de muestra cambió en centésimas (B − A: −0,96 pp frente a −0,99 pp con Bitcoin) y el veredicto no varió.
- Los saltos > 15 % detectados (oct-2008, mar-2009, mar-2020, ene-2001) corresponden a movimientos reales de mercado y se mantienen.
