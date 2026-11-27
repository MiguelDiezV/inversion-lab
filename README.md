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
