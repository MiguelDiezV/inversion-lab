# inversion-lab

Laboratorio para comprobar con datos si dedicar una parte pequeña de la aportación mensual
a un "satélite" de ETFs que estén "baratos" mejora a aportar siempre a un núcleo pasivo
(80 % MSCI World / 20 % MSCI Emerging Markets + una pequeña parte en Bitcoin).

**El sistema solo analiza y propone. Nunca compra, no se conecta a ningún broker y no maneja credenciales.**

## Instalación (Windows, desde cero)
```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Fase 1: datos
```powershell
python scripts/fase1_datos.py            # usa la caché de data/raw/ si existe
python scripts/fase1_datos.py --refresh  # vuelve a descargar todo
```
Genera `data/processed/precios_eur.csv` y `data/validacion.md`. Fuentes, proxies y limitaciones: [data/README.md](data/README.md).
El universo de activos y los parámetros están en [config.yaml](config.yaml).

## Tests
```powershell
python -m pytest
```

## Fase 2: backtest
```powershell
python scripts/fase2_backtest.py
```
Tarda ~2 minutos. Compara, con 100 €/mes:
- **A**: todo al núcleo (80 % MSCI World / 20 % MSCI EM; desde oct-2014, 5 % del núcleo en Bitcoin).
- **B**: 85 % al núcleo y 15 % a un satélite elegido por reglas de "comprar barato" (caída desde máximos, precio bajo la media de 200 días, peor rendimiento de N meses), con el dinero sin señal acumulado en liquidez o enviado al núcleo.

Las reglas se eligen con **walk-forward**: cada año de prueba (2014-2026) se elige la regla con mejor XIRR en el entrenamiento (2004 → año anterior) y se aplica ese año. Resultados en `resultados/` (`principal_*` con Bitcoin y `sin_btc_*` sin él); el veredicto, con criterios fijados de antemano, en `resultados/principal_veredicto.json`.

Código: `src/inversion_lab/` (`signals.py` reglas, `backtest.py` simulador, `walkforward.py` selección, `metrics.py` XIRR y riesgo, `fiscal.py` IRPF, `experiment.py` orquestación).

## Fase 3: informe del backtest
```powershell
python scripts/fase3_informe.py
```
Genera [informes/backtest.md](informes/backtest.md) y los gráficos de `informes/figuras/` a partir de `resultados/`.

## Fase 4: informe mensual
1. Copia `cartera.example.yaml` como `cartera.yaml` y pon tus importes actuales (está en `.gitignore`).
2. Ejecuta:
```powershell
python informe_mensual.py                  # actualiza datos y genera informes/AAAA-MM.md
python informe_mensual.py --sin-actualizar # sin descargar
```
El informe propone cuánto aportar a cada parte del núcleo para acercarse al 80/20 (+ Bitcoin) **sin vender**, muestra el satélite solo si el backtest lo validó (`resultados/principal_veredicto.json`) y lista avisos. Nunca compra ni se conecta al broker.

## Orden completo desde cero
```powershell
python scripts/fase1_datos.py
python scripts/fase2_backtest.py
python scripts/fase3_informe.py
python informe_mensual.py
python -m pytest
```

## Análisis de sensibilidad (opcional)
```powershell
python scripts/sensibilidad.py              # ~20 minutos: repite el experimento con otros supuestos
python scripts/sensibilidad.py --solo-informe  # solo rehace tabla y gráfico desde resultados/sensibilidad.csv
python scripts/fase3_informe.py              # incorpora la sección 9 a informes/backtest.md
```
