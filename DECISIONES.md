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

## Fase 2: backtest
| # | Decisión | Motivo |
|---|---|---|
| D8 | **El núcleo se compra siempre en la proporción fija** (80/20 + BTC); sin reequilibrar en el backtest. | Es la estrategia "sin pensar" del enunciado. El reequilibrio con aportaciones queda para el informe mensual (Fase 4). |
| D9 | **Aportación el primer día laborable de cada mes, compra al cierre de ese día; las señales usan precios hasta el día anterior.** | Garantiza que no se mira al futuro (hay tests). |
| D10 | **Satélite: se reparte a partes iguales entre los `top_k` mejor puntuados (k = 1 o 3).** La liquidez acumulada **no rinde nada**. | Simple y prudente. Una cuenta remunerada mejoraría algo la variante "liquidez", pero en 2014-2021 los tipos eran ~0 %. |
| D11 | **Cuadrícula de 50 reglas**: caída ≥ 10/15/20/25/30 %, bajo MA200 ≥ 0/5/10 %, peor rendimiento a 3/6/12 meses (con y sin exigir que sea negativo), × k ∈ {1, 3} × destino sin señal ∈ {liquidez, núcleo}. | Cubre los ejemplos del enunciado con pocos parámetros por familia. |
| D12 | **Walk-forward anual con ventana creciente desde 2004; prueba 2014-2026** (10 años de entrenamiento mínimo). Métrica de selección: XIRR de B en el entrenamiento. También se reporta la partición simple (regla fija elegida con 2004-2013). | El enunciado pide destacar el resultado fuera de muestra. 2014 deja 10 años de entrenamiento (incluye 2008) y 13 de prueba. |
| D13 | **Criterios del veredicto fijados antes de ver resultados** (`experiment.py: VERDICT`): exceso de XIRR ≥ +0,25 puntos, gana en ≥ 60 % de las ventanas de 3 años, máxima caída no > 2 puntos peor, y elige mejor que el 75 % de selecciones al azar. Se exige todo. | Evita mover la portería a posteriori. Son exigentes a propósito: el satélite añade complejidad, comisiones y ETFs que no admiten traspaso. |
| D14 | **Controles añadidos**: (a) todo el experimento repetido **sin Bitcoin**; (b) 200 simulaciones que compran activos **al azar** con el mismo calendario que B. | (a) En B el núcleo es el 85 %, así que B lleva un 15 % menos de Bitcoin; con la subida de BTC eso solo ya penaliza a B y confunde la comparación. (b) Separa "elegir bien" de "invertir en otros activos". |
| D15 | **Sharpe con tipo libre de riesgo 0**; volatilidad, máxima caída y recuperación sobre el índice ponderado por tiempo (no sobre el valor, que crece con las aportaciones). | La comparación A vs B es relativa; el tipo libre de riesgo apenas la cambia. |
| D16 | **Bitcoin se compra cada mes** (5 € en A, 4,25 € en B) con la comisión mínima de 1 €: ~20 % de coste por compra. | Es lo que implica literalmente la configuración. Afecta igual a A y B. **Aviso práctico**: en la realidad conviene comprar BTC con menos frecuencia (p. ej. trimestral o semestral) o tener el plan sin mínimos. |
| D17 | **Fiscalidad**: como ninguna estrategia vende, solo se estima el impuesto al liquidar todo al final (escala del ahorro 2025) y el coste de rotar posiciones del satélite (ETFs sin traspaso). | Es la "estimación simple" pedida. |

## Fase 3: informe
| # | Decisión | Motivo |
|---|---|---|
| D18 | **El informe muestra en paralelo "con Bitcoin" y "sin Bitcoin"**, y la conclusión usa ambos. | Con Bitcoin la comparación mezcla dos efectos (menos BTC en B y el satélite en sí). |
| D19 | **Se añade el peso final de Bitcoin y del satélite** a las tablas. | El 5 % de BTC sin reequilibrar llega al 41 % de la cartera: cambia el perfil de riesgo y el usuario debería saberlo. |
| D20 | Formato numérico español (coma decimal, "pp" = puntos porcentuales). | Informes en español. |

## Fase 4: informe mensual
| # | Decisión | Motivo |
|---|---|---|
| D21 | **He hecho la Fase 4 sin tu aprobación**, como pediste, recomendando **solo el núcleo**. | Instrucción explícita de la sesión nocturna. |
| D22 | **El informe lee el veredicto del backtest** (`resultados/principal_veredicto.json`) en vez de tenerlo fijo: si no está validado, 0 € al satélite; si lo estuviera, aplicaría la regla vigente del walk-forward con el 85/15. | Las cifras salen del código; si en el futuro el veredicto cambia, el informe se adapta sin tocarlo. |
| D23 | **Las señales del satélite se muestran igualmente**, en una sección "en observación (NO son una recomendación)". | Permite ver que el sistema funciona sin proponer compras no validadas. Si prefieres que no aparezcan, se puede quitar la sección. |
| D24 | **Reparto sin vender**: la aportación va en proporción a lo que le falta a cada activo para su peso objetivo tras aportar. Objetivos del núcleo: 76 % World / 19 % EM / 5 % BTC. | Vender tributa (ETP) o, en fondos, obliga a traspasos; con aportaciones se corrige poco a poco. |
| D25 | **Umbrales de aviso** (en `config.yaml > informe_mensual`): desviación de peso > 5 pp, comisión > 2 % de la compra, activo > 60 % de la cartera, candidato con −30 % en 12 meses o −10 % en 3 meses. Exposición al dólar estimada con pesos aproximados de EE. UU. (MSCI World ~70 %). | Valores razonables y conservadores; el peso de EE. UU. es aproximado y está marcado así. |
| D26 | **Al actualizar datos, el informe mensual sobrescribe `data/raw/`**. Los brutos se guardan con 6 decimales para que git no registre ruido de redondeo de Yahoo. Los resultados del backtest corresponden a los datos del commit en que se generaron. | Yahoo devuelve diferencias de ~10⁻⁶ en cada descarga; sin redondear, cada actualización reescribía 90.000 líneas. |

## Mejoras de solidez (paso 5)
| # | Decisión | Motivo |
|---|---|---|
| D27 | **Sensibilidad**: satélite 5/10/15/20 %; inicio del periodo de prueba 2010/2012/2014/2016/2018 (el entrenamiento siempre empieza en 2004); comisiones 0 / 0,12 % sin mínimo / 0,12 % mín. 1 € / 0,25 % mín. 3 €; liquidez al 2 %. Cada una con y sin Bitcoin (28 casos), control al azar con 50 simulaciones. | Lo pedido en 5a más la liquidez remunerada, que era una limitación señalada. |
| D28 | **La conclusión se mantiene pero se matiza en el informe**: con inicios de prueba en 2016-2018, B supera el umbral de ventaja (hasta +0,56 pp sin Bitcoin), aunque gana en pocas ventanas y cae más. Lo he puesto junto al veredicto, no solo en la sección 9. | Instrucción explícita: si los nuevos análisis debilitan la conclusión, decirlo. |
| D29 | En el gráfico de sensibilidad, "con/sin Bitcoin" va en negro/blanco y no en azul/naranja. | En el resto del informe azul = A y naranja = B; reutilizarlos con otro significado confundiría. |
