# Informe del backtest: núcleo frente a núcleo + satélite

Generado automáticamente por `scripts/fase3_informe.py` el 2026-11-27 con los datos de `resultados/`. Aportación: 100 €/mes. Estrategia B: 85 % al núcleo y 15 % al satélite. Periodo fuera de muestra: 2014-01-01 → 2026-11-27.

## Conclusión

1. **Fuera de muestra (2014-01 → 2026-11), B pierde frente a A: −0,99 pp de XIRR anual** (17,07 % frente a 18,06 %); sin Bitcoin, +0,02 pp: empate práctico.
2. Como sin Bitcoin la diferencia casi desaparece, la desventaja con Bitcoin se debe sobre todo a que el núcleo de B es el 85 % y lleva menos Bitcoin, no a que el satélite elija mal.
3. Riesgo: con Bitcoin B cae menos (−43,1 % vs −48,6 %); sin Bitcoin cae más (−34,5 % vs −32,8 %). El Sharpe no mejora en ninguno de los dos casos.
4. **No es estable**: B gana en 2 de 10 ventanas de 3 años con Bitcoin y en 2 de 10 sin él; incluso la mejor regla elegida a posteriori solo gana +0,13 pp al año en todo el periodo 2004-2026.
5. **El satélite no se justifica**: aportar siempre al núcleo da lo mismo o más, con menos trabajo, menos comisiones y sin ETFs que no admiten traspaso.

**Veredicto con los criterios fijados antes de ver los resultados: satélite NO validado.**

| criterio (exigido) | con Bitcoin | sin Bitcoin |
|---|---|---|
| Exceso de XIRR de B sobre A (≥ +0,25 pp) | −0,99 pp ✗ | +0,02 pp ✗ |
| Ventanas de 3 años en que gana B (≥ 60 %) | 20 % ✗ | 20 % ✗ |
| Cuánto peor es la máxima caída de B (negativo = mejor) (≤ +2 pp) | −5,5 pp ✓ | +1,7 pp ✓ |
| % de selecciones al azar que B supera (≥ 75 %) | 78 % ✓ | 69 % ✗ |

**Análisis de sensibilidad** (sección 9): en 28 variantes (% de satélite, fecha de inicio, comisiones, liquidez remunerada; con y sin Bitcoin) el satélite cumple todos los criterios en 0. **Matiz que debilita la conclusión**: supera el umbral de ventaja en 3 (inicio del periodo de prueba 2016 sin Bitcoin +0,28 pp; inicio del periodo de prueba 2018 con Bitcoin +0,46 pp; inicio del periodo de prueba 2018 sin Bitcoin +0,56 pp), todos con periodos de prueba más cortos y recientes, donde pesa más la caída de 2020, y ganando en pocas ventanas de 3 años. No basta para validarlo, pero el satélite no es claramente peor en todos los periodos: con Bitcoin pierde sobre todo por llevar menos Bitcoin, y sin Bitcoin oscila alrededor de cero.

Términos: ver el [glosario](#glosario) al final.

## 1. Qué se compara

- **A · núcleo**: cada mes, 80 % a un fondo MSCI World y 20 % a un fondo MSCI Emerging Markets. Desde 2014-10, el 5 % del núcleo va a Bitcoin (ETP).
- **B · núcleo + satélite**: el 85 % va al mismo núcleo; el 15 % se invierte en el ETF (o los 3 ETFs) que una regla de "comprar barato" señale entre 16 candidatos. Si ninguno cumple la regla, ese dinero espera en liquidez (sin remunerar) o va al núcleo, según la variante.
- Reglas probadas (50 combinaciones): caída desde el máximo de 12 meses ≥ X %; precio por debajo de su media de 200 días ≥ X %; peor rendimiento de los últimos N meses (con o sin exigir que sea negativo); comprando el mejor candidato o los 3 mejores.
- **Sin mirar al futuro**: la decisión del día de aportación usa precios hasta el día anterior y compra al cierre (comprobado con tests que alteran los precios futuros).
- **Sin sobreajuste (walk-forward)**: para cada año desde 2014 se elige la regla con mejor XIRR entre 2004 y el año anterior, y se aplica ese año. Los resultados de abajo son los de esa cadena de decisiones, que nunca vio el año en que invertía.
- **Comisiones**: fondos 0 €; ETF/ETP 0,12 % con mínimo 1 € (tarifa MyInvestor). Con 15 € al mes de satélite, cada compra paga casi siempre el mínimo.

## 2. Resultados fuera de muestra

### Con Bitcoin (estrategia tal como está definida)

| estrategia | aportado | valor final | XIRR | vs A | volatilidad | máx. caída | recuperación | Sharpe | operaciones | comisiones | peso BTC al final | peso satélite al final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · núcleo | 15.500 € | 54.806 € | 18,06 % | +0,00 pp | 28,0 % | −48,6 % | 427 días | 0,71 | 456 | 146 € | 41 % | 0 % |
| B · walk-forward (todas las reglas) | 15.500 € | 50.968 € | 17,07 % | −0,99 pp | 26,1 % | −43,1 % | 427 días | 0,71 | 480 | 170 € | 36 % | 8 % |
| B · regla fija elegida en entrenamiento (bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez) | 15.500 € | 50.868 € | 17,04 % | −1,02 pp | 26,1 % | −43,2 % | 427 días | 0,71 | 484 | 174 € | 36 % | 10 % |
| B · walk-forward solo caída desde máximos, sin señal→liquidez | 15.500 € | 50.877 € | 17,04 % | −1,02 pp | 26,1 % | −43,2 % | 427 días | 0,70 | 499 | 189 € | 36 % | 10 % |
| B · walk-forward solo caída desde máximos, sin señal→núcleo | 15.500 € | 52.198 € | 17,39 % | −0,67 pp | 26,9 % | −45,3 % | 427 días | 0,71 | 515 | 205 € | 38 % | 4 % |
| B · walk-forward solo bajo media 200 días, sin señal→liquidez | 15.500 € | 50.868 € | 17,04 % | −1,02 pp | 26,1 % | −43,2 % | 427 días | 0,71 | 484 | 174 € | 36 % | 10 % |
| B · walk-forward solo bajo media 200 días, sin señal→núcleo | 15.500 € | 52.962 € | 17,59 % | −0,47 pp | 27,2 % | −46,0 % | 427 días | 0,71 | 527 | 217 € | 39 % | 5 % |
| B · walk-forward solo peor rendimiento, sin señal→liquidez | 15.500 € | 50.629 € | 16,98 % | −1,08 pp | 26,3 % | −43,7 % | 427 días | 0,70 | 558 | 248 € | 36 % | 9 % |
| B · walk-forward solo peor rendimiento, sin señal→núcleo | 15.500 € | 51.012 € | 17,08 % | −0,98 pp | 26,5 % | −44,3 % | 427 días | 0,70 | 571 | 261 € | 36 % | 8 % |

### Sin Bitcoin (control: aísla el efecto del satélite)

| estrategia | aportado | valor final | XIRR | vs A | volatilidad | máx. caída | recuperación | Sharpe | operaciones | comisiones | peso BTC al final | peso satélite al final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · núcleo | 15.500 € | 33.867 € | 11,41 % | +0,00 pp | 18,2 % | −32,8 % | 284 días | 0,65 | 310 | 0 € | 0 % | 0 % |
| B · walk-forward (todas las reglas) | 15.500 € | 33.912 € | 11,43 % | +0,02 pp | 17,8 % | −34,5 % | 291 días | 0,65 | 338 | 28 € | 0 % | 14 % |
| B · regla fija elegida en entrenamiento (bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez) | 15.500 € | 33.912 € | 11,43 % | +0,02 pp | 17,8 % | −34,5 % | 291 días | 0,65 | 338 | 28 € | 0 % | 14 % |
| B · walk-forward solo caída desde máximos, sin señal→liquidez | 15.500 € | 33.921 € | 11,43 % | +0,02 pp | 17,8 % | −34,9 % | 297 días | 0,65 | 353 | 43 € | 0 % | 15 % |
| B · walk-forward solo caída desde máximos, sin señal→núcleo | 15.500 € | 33.941 € | 11,44 % | +0,03 pp | 18,1 % | −34,0 % | 291 días | 0,66 | 418 | 108 € | 0 % | 10 % |
| B · walk-forward solo bajo media 200 días, sin señal→liquidez | 15.500 € | 33.912 € | 11,43 % | +0,02 pp | 17,8 % | −34,5 % | 291 días | 0,65 | 338 | 28 € | 0 % | 14 % |
| B · walk-forward solo bajo media 200 días, sin señal→núcleo | 15.500 € | 33.830 € | 11,40 % | −0,02 pp | 18,1 % | −33,5 % | 291 días | 0,66 | 411 | 101 € | 0 % | 9 % |
| B · walk-forward solo peor rendimiento, sin señal→liquidez | 15.500 € | 33.672 € | 11,33 % | −0,08 pp | 18,1 % | −34,1 % | 291 días | 0,64 | 412 | 102 € | 0 % | 14 % |
| B · walk-forward solo peor rendimiento, sin señal→núcleo | 15.500 € | 33.710 € | 11,35 % | −0,06 pp | 18,0 % | −33,7 % | 291 días | 0,65 | 441 | 131 € | 0 % | 13 % |

XIRR: rentabilidad anual del dinero aportado, teniendo en cuenta cuándo entra cada aportación. Volatilidad, máxima caída, recuperación (días desde el mínimo hasta recuperar el máximo previo) y Sharpe (tipo libre de riesgo 0) se calculan sobre la rentabilidad ponderada por tiempo, para que las aportaciones no maquillen las caídas.

**Hallazgo importante sobre Bitcoin**: como el backtest compra siempre en la misma proporción y nunca reequilibra, el 5 % de Bitcoin en las aportaciones acaba siendo el **41 % de la cartera A** al final del periodo. Eso explica la volatilidad (28,0 % frente a 18,2 % sin Bitcoin) y la máxima caída de −48,6 %. La exposición "pequeña" a Bitcoin deja de ser pequeña si no se vigila; el informe mensual (Fase 4) lo avisa.

![Valor de la cartera](figuras/valor.png)

![Caídas](figuras/caidas.png)

Qué compró el satélite: con las reglas elegidas por el walk-forward, B no encontró ningún activo que cumpliera la regla en 131 de 155 meses (con Bitcoin) y en 127 de 155 (sin Bitcoin); esos meses el dinero del satélite esperó en liquidez o fue al núcleo, según la regla vigente. Cuando compró, fue en estos ETFs:

![Activos comprados por el satélite](figuras/satelite_activos.png)

## 3. ¿Es estable entre periodos?

Cada barra es una inversión de 3 (o 5) años empezando de cero en enero del año indicado, con las reglas que el walk-forward tenía vigentes (todo fuera de muestra).

![XIRR por ventanas de 3 años](figuras/xirr_ventanas_3a.png)

![XIRR por ventanas de 5 años](figuras/xirr_ventanas_5a.png)

<details><summary>Tabla de ventanas (con Bitcoin)</summary>

| ventana | años | XIRR A | XIRR B | B − A |
|---|---:|---:|---:|---:|
| 2014-2016 | 3 | 13,39 % | 12,85 % | −0,55 pp |
| 2015-2017 | 3 | 60,13 % | 51,97 % | −8,15 pp |
| 2016-2018 | 3 | 6,19 % | 4,67 % | −1,52 pp |
| 2017-2019 | 3 | 13,20 % | 12,21 % | −0,99 pp |
| 2018-2020 | 3 | 16,58 % | 12,69 % | −3,89 pp |
| 2019-2021 | 3 | 26,44 % | 25,13 % | −1,31 pp |
| 2020-2022 | 3 | 2,17 % | 7,60 % | +5,43 pp |
| 2021-2023 | 3 | 6,35 % | 6,74 % | +0,39 pp |
| 2022-2024 | 3 | 18,70 % | 17,36 % | −1,34 pp |
| 2023-2025 | 3 | 15,51 % | 13,90 % | −1,61 pp |
| 2014-2018 | 5 | 9,92 % | 8,68 % | −1,25 pp |
| 2015-2019 | 5 | 19,31 % | 17,19 % | −2,12 pp |
| 2016-2020 | 5 | 24,39 % | 20,17 % | −4,21 pp |
| 2017-2021 | 5 | 22,61 % | 20,76 % | −1,85 pp |
| 2018-2022 | 5 | 6,49 % | 9,47 % | +2,98 pp |
| 2019-2023 | 5 | 11,02 % | 12,36 % | +1,34 pp |
| 2020-2024 | 5 | 16,31 % | 16,66 % | +0,35 pp |
| 2021-2025 | 5 | 12,48 % | 12,10 % | −0,37 pp |

</details>

<details><summary>Tabla de ventanas (sin Bitcoin)</summary>

| ventana | años | XIRR A | XIRR B | B − A |
|---|---:|---:|---:|---:|
| 2014-2016 | 3 | 10,77 % | 10,80 % | +0,03 pp |
| 2015-2017 | 3 | 10,23 % | 9,98 % | −0,25 pp |
| 2016-2018 | 3 | 1,63 % | 1,05 % | −0,58 pp |
| 2017-2019 | 3 | 12,14 % | 11,47 % | −0,67 pp |
| 2018-2020 | 3 | 11,71 % | 8,73 % | −2,98 pp |
| 2019-2021 | 3 | 20,62 % | 19,92 % | −0,70 pp |
| 2020-2022 | 3 | 3,09 % | 7,56 % | +4,47 pp |
| 2021-2023 | 3 | 6,40 % | 6,22 % | −0,18 pp |
| 2022-2024 | 3 | 15,77 % | 14,52 % | −1,25 pp |
| 2023-2025 | 3 | 15,16 % | 14,42 % | −0,74 pp |
| 2014-2018 | 5 | 4,53 % | 4,28 % | −0,26 pp |
| 2015-2019 | 5 | 10,76 % | 10,10 % | −0,66 pp |
| 2016-2020 | 5 | 10,40 % | 8,01 % | −2,39 pp |
| 2017-2021 | 5 | 15,65 % | 14,85 % | −0,81 pp |
| 2018-2022 | 5 | 6,23 % | 9,07 % | +2,84 pp |
| 2019-2023 | 5 | 9,08 % | 10,58 % | +1,50 pp |
| 2020-2024 | 5 | 13,44 % | 13,88 % | +0,44 pp |
| 2021-2025 | 5 | 12,08 % | 11,43 % | −0,65 pp |

</details>

## 4. ¿Eligen las reglas mejor que el azar?

Se repite B 200 veces (con Bitcoin) y 100 veces (sin Bitcoin) comprando ETFs al azar del mismo universo, en las mismas fechas y con el mismo número de compras. Si las reglas detectasen de verdad activos baratos que luego suben, B debería quedar claramente a la derecha de la distribución.

![Control al azar](figuras/control_azar.png)

## 5. Reglas elegidas por el walk-forward

| año de prueba | regla elegida (con datos 2004 → año anterior) | XIRR de B en entreno | ventaja sobre A en entreno |
|---|---|---:|---:|
| 2014 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 7,50 % | +0,23 pp |
| 2015 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 9,16 % | +0,48 pp |
| 2016 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 9,13 % | +0,53 pp |
| 2017 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 9,60 % | +0,55 pp |
| 2018 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 10,90 % | +0,12 pp |
| 2019 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 8,17 % | +0,39 pp |
| 2020 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 10,31 % | +0,35 pp |
| 2021 | caída desde máx. 12 m ≥ 30 %, compra 1, sin señal → núcleo | 10,85 % | −0,02 pp |
| 2022 | caída desde máx. 12 m ≥ 30 %, compra 1, sin señal → núcleo | 12,77 % | +0,02 pp |
| 2023 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 9,75 % | +0,40 pp |
| 2024 | bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez | 10,97 % | +0,14 pp |
| 2025 | caída desde máx. 12 m ≥ 30 %, compra 1, sin señal → núcleo | 12,96 % | +0,01 pp |
| 2026 | caída desde máx. 12 m ≥ 30 %, compra 1, sin señal → núcleo | 12,13 % | +0,00 pp |

La ventaja que cada regla mostraba en su entrenamiento (última columna) es pequeña (décimas de punto) y no se mantiene fuera de muestra: es la huella típica del sobreajuste.

## 6. Periodo completo 2004-2026 (dentro de muestra, solo como referencia)

Estas cifras usan datos que también sirvieron para elegir las reglas, así que son **optimistas para B**. La última fila es la mejor de todas las reglas vista a posteriori: imposible de conocer de antemano.

| estrategia | aportado | valor final | XIRR | vs A | volatilidad | máx. caída | recuperación | Sharpe | operaciones | comisiones | peso BTC al final | peso satélite al final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · núcleo | 27.500 € | 125.128 € | 11,62 % | +0,00 pp | 21,8 % | −52,9 % | 1256 días | 0,55 | 696 | 146 € | 18 % | 0 % |
| B · regla de 2014 aplicada desde 2004 + walk-forward | 27.500 € | 127.549 € | 11,75 % | +0,13 pp | 21,1 % | −53,1 % | 1243 días | 0,56 | 746 | 196 € | 14 % | 16 % |
| B · mejor regla de la cuadrícula a posteriori (bajo media 200 d ≥ 10 %, compra 1, sin señal → liquidez) — SOBREAJUSTADA | 27.500 € | 127.449 € | 11,74 % | +0,13 pp | 21,1 % | −53,1 % | 1243 días | 0,56 | 750 | 200 € | 14 % | 17 % |

## 7. Efecto fiscal en España (estimación simple)

- Ninguna estrategia vende, así que no se paga IRPF hasta el reembolso final. La tabla estima el impuesto si se vendiera todo al final del periodo fuera de muestra (escala del ahorro desde 2025: 19 % hasta 6.000 €, 21 % hasta 50.000 €, 23 % hasta 200.000 €, 27 % hasta 300.000 €, 30 % por encima).

| estrategia | valor bruto | ganancia | IRPF estimado | tipo efectivo | valor neto |
|---|---:|---:|---:|---:|---:|
| A · núcleo | 54.806 € | 39.306 € | 8.134 € | 20,7 % | 46.672 € |
| B · walk-forward | 50.968 € | 35.468 € | 7.328 € | 20,7 % | 43.640 € |

- **Diferencia clave**: el núcleo está en **fondos indexados**, que se pueden traspasar a otro fondo sin tributar (se puede reequilibrar o cambiar de gestora difiriendo el impuesto). El satélite está en **ETFs**, que no admiten traspaso: cualquier venta tributa.
- Si el satélite se gestionase rotando (vender lo que ya se recuperó para comprar lo que está barato), adelantar el impuesto costaría, con un 8 % anual y una rotación al año durante 12 años, en torno a un 4,7 % del valor final neto del satélite (≈ 0,71 % de la cartera total). Es otro coste en contra del satélite que el backtest (que nunca vende) no incluye.
- Bitcoin en ETP tributa como un ETF (sin traspaso) en ambas estrategias.

## 8. Sesgos y limitaciones

- **Sesgo de supervivencia**: los 16 candidatos son ETFs que existen y son populares hoy. En 2004 nadie sabía que QUAL (2013) o USMV (2011) existirían, ni qué sectores seguirían siendo relevantes; los ETFs cerrados no aparecen. Esto **favorece a B**, y aun así B no gana.
- **Proxies**: se usan ETFs de EE. UU. en dólares convertidos a euros, no los UCITS reales; MSCI World antes de 2017 es una mezcla sintética 55 % S&P 500 + 45 % EAFE. Detalle en `data/README.md`.
- **Bitcoin**: precio spot desde 2014; un ETP comprable desde España no existió hasta ~2019-2020. Su enorme rentabilidad domina la comparación con Bitcoin, por eso se muestra también sin él.
- **Comisiones de Bitcoin**: comprar 5 € al mes con mínimo de 1 € supone ~20 % de comisión. Afecta a A y B; en la práctica conviene comprar Bitcoin con menos frecuencia.
- **Liquidez sin remunerar**: una cuenta remunerada mejoraría algo las variantes con liquidez.
- **Periodo de prueba de 13 años** con un mercado mayormente alcista (salvo 2020 y 2022). Las reglas de "comprar caídas" lucen en crisis largas, y aquí hubo pocas: el único tramo bueno de B (2020-2022) lo confirma. No se puede descartar que en otra década B ganase.

## 9. Análisis de sensibilidad

Se repite el experimento completo (cuadrícula, walk-forward, ventanas y control al azar con 50 simulaciones) cambiando un supuesto cada vez. Generado por `scripts/sensibilidad.py`.

- De 28 combinaciones (escenario × con/sin Bitcoin), B gana a A en **11**, supera el umbral de +0,25 pp en **3** y cumple todos los criterios en **0**.
- Mejor caso para el satélite: inicio del periodo de prueba = 2018 (sin Bitcoin), +0,56 pp, ganando en el 17 % de las ventanas de 3 años.
- Peor caso: comisiones ETF/ETP = 0,25 % con mínimo 3 € (broker caro) (con Bitcoin), −1,33 pp.
- **Dónde se debilita la conclusión**: B supera el umbral de +0,25 pp en:
  - inicio del periodo de prueba = 2016, sin Bitcoin: +0,28 pp; pero solo gana en el 12 % de las ventanas de 3 años, su máxima caída es +2,3 pp peor.
  - inicio del periodo de prueba = 2018, con Bitcoin: +0,46 pp; pero solo gana en el 33 % de las ventanas de 3 años.
  - inicio del periodo de prueba = 2018, sin Bitcoin: +0,56 pp; pero solo gana en el 17 % de las ventanas de 3 años, su máxima caída es +2,3 pp peor.
  Es decir, la ventaja aparece con periodos de prueba más cortos y recientes, en los que pesa más la caída de 2020 (la ventana 2020-2022 es la única de 3 años en que B gana con claridad, ver sección 3); no se repite en el resto de ventanas.

![Sensibilidad](figuras/sensibilidad.png)

| supuesto | escenario | Bitcoin | XIRR A | XIRR B | B − A | B − A (regla fija) | ventanas 3 a ganadas | supera al azar | ¿validado? |
|---|---|---|---:|---:|---:|---:|---:|---:|:---:|
| % satélite | 5 % | con | 18,06 % | 17,72 % | −0,34 pp | −0,35 pp | 20 % | 70 % | no |
| % satélite | 5 % | sin | 11,41 % | 11,39 % | −0,02 pp | −0,02 pp | 10 % | 68 % | no |
| % satélite | 10 % | con | 18,06 % | 17,40 % | −0,66 pp | −0,68 pp | 20 % | 70 % | no |
| % satélite | 10 % | sin | 11,41 % | 11,41 % | +0,00 pp | +0,00 pp | 10 % | 70 % | no |
| % satélite | 15 % (base) | con | 18,06 % | 17,07 % | −0,99 pp | −1,02 pp | 20 % | 70 % | no |
| % satélite | 15 % (base) | sin | 11,41 % | 11,43 % | +0,02 pp | +0,02 pp | 20 % | 70 % | no |
| % satélite | 20 % | con | 18,06 % | 16,73 % | −1,33 pp | −1,37 pp | 20 % | 70 % | no |
| % satélite | 20 % | sin | 11,41 % | 11,45 % | +0,04 pp | +0,04 pp | 20 % | 70 % | no |
| inicio del periodo de prueba | 2010 | con | 14,59 % | 13,99 % | −0,60 pp | +0,03 pp | 14 % | 52 % | no |
| inicio del periodo de prueba | 2010 | sin | 11,52 % | 11,40 % | −0,13 pp | +0,07 pp | 14 % | 52 % | no |
| inicio del periodo de prueba | 2012 | con | 15,95 % | 15,10 % | −0,85 pp | −0,44 pp | 17 % | 42 % | no |
| inicio del periodo de prueba | 2012 | sin | 11,50 % | 11,28 % | −0,22 pp | +0,39 pp | 17 % | 44 % | no |
| inicio del periodo de prueba | 2014 (base) | con | 18,06 % | 17,07 % | −0,99 pp | −1,02 pp | 20 % | 70 % | no |
| inicio del periodo de prueba | 2014 (base) | sin | 11,41 % | 11,43 % | +0,02 pp | +0,02 pp | 20 % | 70 % | no |
| inicio del periodo de prueba | 2016 | con | 16,13 % | 15,65 % | −0,48 pp | −0,53 pp | 25 % | 90 % | no |
| inicio del periodo de prueba | 2016 | sin | 11,76 % | 12,05 % | +0,28 pp | +0,28 pp | 12 % | 90 % | no |
| inicio del periodo de prueba | 2018 | con | 12,96 % | 13,43 % | +0,46 pp | +0,36 pp | 33 % | 100 % | no |
| inicio del periodo de prueba | 2018 | sin | 12,16 % | 12,72 % | +0,56 pp | +0,56 pp | 17 % | 96 % | no |
| comisiones ETF/ETP | sin comisiones | con | 19,39 % | 18,52 % | −0,87 pp | −0,90 pp | 20 % | 74 % | no |
| comisiones ETF/ETP | sin comisiones | sin | 11,41 % | 11,47 % | +0,05 pp | +0,05 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,12 % sin mínimo (plan Premium) | con | 19,38 % | 18,51 % | −0,87 pp | −0,90 pp | 20 % | 74 % | no |
| comisiones ETF/ETP | 0,12 % sin mínimo (plan Premium) | sin | 11,41 % | 11,46 % | +0,05 pp | +0,05 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,12 % con mínimo 1 € (MyInvestor) (base) | con | 18,06 % | 17,07 % | −0,99 pp | −1,02 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,12 % con mínimo 1 € (MyInvestor) (base) | sin | 11,41 % | 11,43 % | +0,02 pp | +0,02 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,25 % con mínimo 3 € (broker caro) | con | 14,92 % | 13,58 % | −1,33 pp | −1,37 pp | 20 % | 70 % | no |
| comisiones ETF/ETP | 0,25 % con mínimo 3 € (broker caro) | sin | 11,41 % | 11,36 % | −0,05 pp | −0,05 pp | 10 % | 68 % | no |
| liquidez remunerada | 2 % anual | con | 18,06 % | 17,07 % | −0,99 pp | −1,01 pp | 20 % | 74 % | no |
| liquidez remunerada | 2 % anual | sin | 11,41 % | 11,45 % | +0,04 pp | +0,04 pp | 20 % | 70 % | no |


## Glosario

- **XIRR**: rentabilidad anual equivalente del dinero aportado, teniendo en cuenta la fecha de cada aportación. Es la métrica clave con aportaciones periódicas.
- **pp (puntos porcentuales)**: diferencia entre dos porcentajes. Pasar de 11,41 % a 11,43 % es +0,02 pp.
- **Fuera de muestra**: periodo que no se usó para elegir las reglas. Es la única prueba honesta.
- **Walk-forward**: cada año se eligen las reglas solo con los años anteriores y se aplican al siguiente, como habría hecho alguien en tiempo real.
- **Máxima caída**: mayor pérdida desde un máximo, medida sobre la rentabilidad (sin contar aportaciones).
- **Sharpe**: rentabilidad por unidad de volatilidad (más alto = mejor relación rentabilidad/riesgo).
- **Control al azar**: B repetido comprando ETFs al azar; sirve para saber si las reglas eligen mejor que la suerte.

Las cifras de este informe salen del código; ninguna está escrita a mano.
