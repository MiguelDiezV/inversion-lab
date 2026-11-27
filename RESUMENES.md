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
