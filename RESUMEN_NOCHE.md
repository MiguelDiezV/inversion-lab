# Resumen de la noche (27-nov-2026)

Parámetros: 100 €/mes, núcleo 85 % / satélite 15 %. Todo está en git (un commit por paso importante), con `PROGRESO.md`,
`RESUMENES.md` (resumen de cada fase) y `DECISIONES.md` (29 decisiones con su motivo).

## Qué he hecho
1. **Fase 1 · Datos**: 16 candidatos al satélite + núcleo (MSCI World, MSCI EM, Bitcoin) con proxies de Yahoo,
   pasados a euros (EUR/USD de Yahoo corregido con FRED), validados (sin huecos ni fechas raras; los saltos
   detectados son reales: 2001, 2008-09, 2020). Documentado en `data/README.md` y `data/validacion.md`.
2. **Fase 2 · Backtest**: 50 reglas de "comprar barato", elegidas con walk-forward anual (entrenamiento desde
   2004, prueba 2014-2026), con comisiones reales de MyInvestor, variantes liquidez/núcleo, ventanas móviles,
   control con compras al azar y repetición sin Bitcoin. Criterios de veredicto fijados antes de ver los resultados.
3. **Fase 3 · Informe**: `informes/backtest.md` con 7 gráficos, tablas, conclusión, fiscalidad, sesgos y glosario.
4. **Fase 4 · Informe mensual**: `python informe_mensual.py` → `informes/ejemplo_2026-11.md`, hecho con la cartera de
   ejemplo. Recomienda **solo el núcleo** y explica por qué no el satélite (lo lee del veredicto, no está fijo).
5. **Extras**: análisis de sensibilidad (28 variantes), 77 tests, revisión de código y lint, y comprobación de
   que todo se reproduce **idéntico byte a byte** en un clon limpio con un entorno virtual nuevo.

## Conclusión del backtest (5 líneas)
1. Fuera de muestra (2014-2026), el satélite pierde −0,99 pp de XIRR anual con Bitcoin (17,07 % vs 18,06 %) y empata sin él (+0,02 pp).
2. Con Bitcoin pierde sobre todo porque su núcleo es el 85 % y lleva menos Bitcoin; las reglas en sí no eligen mejor que el azar de forma clara.
3. No es estable: gana en 2 de 10 ventanas de 3 años; incluso la mejor regla vista a posteriori solo gana +0,13 pp/año en 2004-2026.
4. Sensibilidad: 0 de 28 variantes cumplen los criterios. **Matiz**: con el periodo de prueba empezando en 2016-2018 el satélite gana hasta +0,56 pp, pero solo gracias a la caída de 2020 y ganando en pocas ventanas.
5. **Veredicto: el satélite no se justifica**; aportar siempre al núcleo da lo mismo o más, con menos trabajo y comisiones.

**Hallazgo extra importante**: sin reequilibrar, el 5 % de Bitcoin en las aportaciones acaba siendo el **41 %** de
la cartera A en el backtest (por eso su caída máxima es −48,6 %). Y comprar 5 € de ETP al mes con mínimo de 1 €
cuesta un 20 % de comisión.

## Decisiones que tienes que revisar (las más importantes primero)
| # | Decisión | Por qué importa |
|---|---|---|
| D1 | Bitcoin = 5 % del núcleo | No lo especificaste. Cambia mucho los resultados "con Bitcoin". Está en `config.yaml > nucleo.peso_btc`. |
| D13 | Criterios del veredicto: ≥ +0,25 pp, gana en ≥ 60 % de ventanas de 3 años, caída no > 2 pp peor, mejor que el 75 % del azar | Son exigentes a propósito. Aun relajándolos, con −0,99 / +0,02 pp no cambiaría el veredicto. |
| D16 | Bitcoin se compra cada mes con comisión mínima de 1 € (~20 %) | Afecta a A y B por igual, pero en la vida real conviene comprarlo cada pocos meses. |
| D6 | Comisiones ETF: 0,12 %, mínimo 1 €, máximo 25 € (tarifa de MyInvestor buscada en internet; las fuentes no coincidían del todo) | Confírmalo en tu cuenta. La sensibilidad muestra que las comisiones apenas cambian la conclusión. |
| D12 | Periodo de prueba desde 2014 (entrenamiento 2004-2013) | Con inicios en 2016-2018 la conclusión se debilita (ver sección 9 del informe). |
| D23 | El informe mensual muestra las señales del satélite "en observación" aunque no las recomiende | Si prefieres no verlas, se puede quitar esa sección. |
| D3 | MSCI World antes de 2017 = 55 % S&P 500 + 45 % EAFE (sintético) | Aproximación razonable (correlación 0,994 con URTH), pero no es el índice real. |
| D4 | Lista de 16 candidatos (regiones, factores, 6 sectores, inmobiliario) | Tiene sesgo de supervivencia, que favorece al satélite. |

## Lo que ha quedado pendiente
- **Rellenar `cartera.yaml`** con tus importes reales (copia `cartera.example.yaml`) y volver a ejecutar `python informe_mensual.py`.
- **Comprobar los productos UCITS** de `config.yaml`: he puesto nombres de ETFs equivalentes, sin ISIN ni verificar que estén disponibles en MyInvestor.
- **Decidir qué hacer con el peso de Bitcoin**: el informe avisa si se desvía > 5 pp del objetivo, pero reducirlo exige vender (y tributar).
- Fuente alternativa de precios: Stooq bloquea las descargas automáticas (reto JavaScript). Si Yahoo falla, el sistema usa la caché y lo avisa, pero no hay una segunda fuente de precios que funcione.
- Ideas no hechas: backtest de A con reequilibrio por aportaciones (como hace el informe mensual), reglas basadas en valoración (PER, CAPE), y más simulaciones al azar en la sensibilidad (usé 50 por tiempo; 200 en el experimento principal).
- El repositorio git es solo local (no hay remoto ni se ha subido nada).

Todo es análisis automático con fines informativos; no es asesoramiento financiero.
