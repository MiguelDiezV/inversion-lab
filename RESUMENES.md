# Resúmenes por fase

## Fase 1: Datos (completada)
**Qué he hecho**
- `config.yaml` con el universo: núcleo (MSCI World, MSCI EM, Bitcoin) y 16 candidatos al satélite, cada uno con su proxy de Yahoo y su producto UCITS equivalente.
- `src/inversion_lab/data.py`: descarga ticker a ticker con reintentos, caché en `data/raw/`, alternativa Stooq (bloqueada por anti-bots: documentado) y FRED para EUR/USD; proxy sintético de MSCI World; conversión a euros.
- `src/inversion_lab/validate.py` y `data/validacion.md`: sin fechas duplicadas, sin fines de semana, sin huecos, sin precios no positivos. 18 saltos diarios > umbral, todos movimientos reales (2001, 2008-09, 2020).
- `data/README.md` con fuentes, proxies y limitaciones. 10 tests con pytest (conversión de divisa, alineado, empalme, validación).

**Resultados clave**
- Datos en EUR: MSCI World (sintético) desde 2001-08, MSCI EM desde 2003-04, Bitcoin desde 2014-09; candidatos desde 1999-2013.
- El backtest puede empezar en **enero de 2004** (EM necesita unos meses de historia; los candidatos necesitan 1 año para las señales).
- Proxy sintético de MSCI World vs URTH: correlación mensual 0,994, tracking error 1,7 %/año.

**Decisiones tomadas por mí** (ver `DECISIONES.md` D1-D7): BTC 5 % del núcleo, empalme de URTH en 2017, comisiones reales de MyInvestor, lista de candidatos.

## Fase 2: Backtest (completada)
**Qué he hecho**
- Simulador de aportaciones mensuales (`backtest.py`) con comisiones reales de MyInvestor, liquidez y Bitcoin desde 2014.
- 50 reglas de "comprar barato" (`signals.py`), todas calculadas con precios hasta el día anterior.
- Walk-forward anual (`walkforward.py`): cada año de 2014 a 2026 se elige la regla con mejor XIRR en 2004 → año anterior. También partición simple, variantes por familia y destino de la liquidez, ventanas móviles de 3 y 5 años, control con compras al azar y repetición sin Bitcoin.
- Métricas: valor final, aportado, XIRR, volatilidad, máxima caída, recuperación, Sharpe, operaciones y comisiones. Estimación fiscal al liquidar.
- 47 tests (XIRR, máxima caída, divisa, **ausencia de mirar al futuro** con precios futuros alterados, contabilidad del dinero, comisiones, IRPF).

**Resultados clave (fuera de muestra, ene-2014 → nov-2026, 15.500 € aportados)** — cifras actualizadas con los datos definitivos del 27-nov-2026 (la primera ejecución daba −1,00 pp; diferencia por el cierre del último día).
| | A núcleo | B walk-forward | diferencia |
|---|---|---|---|
| Con Bitcoin (5 % del núcleo) | XIRR 18,06 %, 54.806 € | XIRR 17,07 %, 50.968 € | **−0,99 pp/año** |
| Sin Bitcoin (control) | XIRR 11,41 %, 33.867 € | XIRR 11,43 %, 33.912 € | +0,02 pp/año |
- Con Bitcoin, la mayor parte de la pérdida de B viene de que su núcleo es el 85 %: lleva un 15 % menos de Bitcoin.
- Sin Bitcoin, empate: B gana en solo 2 de 10 ventanas de 3 años (las que incluyen 2020-2022).
- Ninguna de las 6 variantes (3 familias × liquidez/núcleo) gana a A con Bitcoin; sin Bitcoin, la mejor gana +0,03 puntos.
- Incluso **a posteriori** (mejor de las 50 reglas en 2004-2026, sobreajustada) la ventaja es de solo +0,13 pp/año con Bitcoin y +0,42 pp/año sin él.
- Riesgo: con Bitcoin, B tiene menos volatilidad (26,1 % vs 28,0 %) y menor caída máxima (−43,1 % vs −48,6 %) porque lleva menos BTC. Sin Bitcoin, volatilidad casi igual (17,8 % vs 18,2 %) y caída máxima 1,7 puntos peor (−34,5 % vs −32,8 %). Sharpe igual o peor en ambos casos.
- **Veredicto (criterios fijados de antemano): satélite NO validado.**

**Decisiones tomadas por mí**: D8-D17 en `DECISIONES.md` (criterios del veredicto, cuadrícula, periodo de prueba, controles sin BTC y al azar).

## Fase 3: Informe del backtest (completada)
**Qué he hecho**
- `informes/backtest.md`, generado por código (`scripts/fase3_informe.py` + `src/inversion_lab/report.py`): conclusión de 5 líneas, veredicto con los criterios fijados de antemano, tablas comparativas con y sin Bitcoin, estabilidad por ventanas, control al azar, reglas elegidas cada año, periodo completo (marcado como dentro de muestra), fiscalidad y sesgos.
- 5 gráficos en `informes/figuras/`: valor, caídas, XIRR por ventanas de 3 y 5 años, control al azar. Paleta validada para daltonismo; B con línea discontinua además del color.

**Conclusión del backtest**
1. Fuera de muestra (2014-2026), B pierde −0,99 pp de XIRR con Bitcoin; sin Bitcoin, +0,02 pp (empate).
2. La desventaja con Bitcoin viene de que B lleva menos Bitcoin, no de que el satélite elija mal.
3. Con Bitcoin B cae menos; sin Bitcoin cae algo más. Sharpe igual o peor.
4. No es estable: B gana en 2 de 10 ventanas de 3 años. La mejor regla a posteriori solo gana +0,13 pp/año.
5. El satélite no se justifica.

**Hallazgo extra**: sin reequilibrar, el 5 % de Bitcoin acaba siendo el 41 % de la cartera A (por eso su caída máxima es −48,6 %).

**Decisión que normalmente te pediría**: ¿hacer la Fase 4? Según tus instrucciones la hago igualmente, recomendando solo el núcleo.

## Fase 4: Informe mensual (completada, recomendando solo el núcleo)
**Qué he hecho**
- `informe_mensual.py` (raíz) + `src/inversion_lab/monthly.py`: actualiza datos (si falla, usa la caché y lo avisa), lee `cartera.yaml` (o `cartera.example.yaml` si no existe, avisándolo), y genera `informes/AAAA-MM.md`.
- Reparto de la aportación **sin vender**: aporta más a lo que está por debajo de su peso objetivo (76 % World / 19 % EM / 5 % BTC).
- Como el backtest no valida el satélite (lo lee de `resultados/principal_veredicto.json`), el informe pone **0 € al satélite**, explica por qué con la tabla de criterios, y muestra las señales de la regla vigente solo "en observación". Si un día el veredicto cambia, el informe pasa a proponer el satélite automáticamente.
- Avisos: cartera de ejemplo, desviación > 5 pp de un peso (con meses estimados para corregirla solo aportando), comisión > 2 % de una compra (Bitcoin), concentración > 60 %, exposición aproximada al dólar, datos antiguos, y en los candidatos "se hunde" (−30 % en 12 m) o "sigue cayendo" (−10 % en 3 m).
- `cartera.yaml` en `.gitignore`; `cartera.example.yaml` con importes de ejemplo. Pie obligatorio en cada informe.
- 16 tests nuevos (64 en total).

**Resultado con la cartera de ejemplo (nov-2026)**: 100 € → 28,05 € MSCI World, 71,95 € MSCI EM, 0 € Bitcoin (está sobreponderado: 8,5 % vs 5 %), 0 € satélite. Ninguno de los 16 candidatos cumple la regla vigente (caída ≥ 30 %).

## Paso 5a: Análisis de sensibilidad (completado)
- 28 variantes (14 escenarios × con/sin Bitcoin). **Ninguna cumple los criterios de validación.**
- % de satélite: con Bitcoin, cuanto más satélite, peor (−0,34 pp al 5 %, −1,33 pp al 20 %), por llevar menos Bitcoin. Sin Bitcoin, todo entre −0,02 y +0,04 pp: empate.
- Comisiones: casi no influyen (sin comisiones B mejora solo ~0,1 pp). El problema no es el coste sino que las reglas no aciertan.
- Liquidez al 2 %: sin efecto apreciable.
- **Fecha de inicio — aquí la conclusión se debilita**: con inicio en 2010 o 2012, B pierde también sin Bitcoin (−0,13 y −0,22 pp). Con inicio en 2016 (sin BTC, +0,28 pp) y 2018 (+0,46 pp con BTC, +0,56 pp sin BTC), B supera el umbral de ventaja; pero solo gana en el 12-33 % de las ventanas de 3 años y su caída máxima es 2,3 pp peor sin Bitcoin. Es una ventaja que depende de la caída de 2020.
- Lo he dejado escrito en el informe junto al veredicto (`informes/backtest.md`, sección 9 y nota bajo la conclusión).

## Paso 5b: Más tests y revisión del código (completado)
- 13 tests nuevos (77 en total): selección del walk-forward y sus filtros, liquidez remunerada, caché y fuentes alternativas sin red, precios estancados, calendario con huecos, formatos.
- Errores encontrados y corregidos durante la noche: frase de riesgo incorrecta en el resumen de la Fase 2; formato "p." roto por la coma decimal; recorte que borró dos funciones del informe (detectado al ejecutar, restaurado); etiquetas del eje X del gráfico de sensibilidad mal redondeadas; descargas que reescribían 90.000 líneas por ruido de redondeo de Yahoo.

## Paso 5c: Gráficos e informe más claros (completado)
- Nuevo gráfico: en qué ETFs acabó el dinero del satélite (sobre todo energía: 70 % con Bitcoin, 44 % sin él).
- Gráfico de sensibilidad (ventaja por escenario frente al umbral exigido).
- Formato español en todo; valores finales en la leyenda (antes se solapaban); márgenes; colores coherentes (azul = A, naranja = B en todos los gráficos).
- Informe: tabla de criterios justo tras el veredicto, nota de sensibilidad visible arriba, glosario al final.
- Informe mensual: eliminadas tres cifras que estaban escritas a mano en el texto (15 %, 2014-2026, mínimo 1 €); ahora salen de los parámetros.
