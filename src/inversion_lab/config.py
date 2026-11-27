"""Carga de la configuración del proyecto."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path | None = None) -> dict:
    """Lee `config.yaml` (por defecto el de la raíz del proyecto)."""
    path = Path(path) if path else ROOT / "config.yaml"
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    return cfg


def assets_by_role(cfg: dict, role: str) -> list[str]:
    """Identificadores de los activos con un rol dado ('nucleo' o 'satelite')."""
    return [k for k, v in cfg["activos"].items() if v["rol"] == role]
