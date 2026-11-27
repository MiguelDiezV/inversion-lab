"""Lógica del informe mensual (Fase 4). Solo calcula y propone: nunca opera.

Todas las cifras del informe salen de estas funciones. Si en el futuro se añade un
resumen redactado por IA, debe recibir solo el diccionario que devuelve `build_report_data`.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .backtest import Fees, fees_from_config
from .config import assets_by_role
from .fmt import eur, num, pct, pts
from .signals import Rule, compute_features, scores_on

DISCLAIMER = "Análisis automático con fines informativos; no es asesoramiento financiero"


# ---------------------------------------------------------------------------
# Cartera
# ---------------------------------------------------------------------------
@dataclass
class Portfolio:
    positions: dict[str, float]
    contribution: float
    valuation_date: str | None
    is_example: bool
    source: str

    @property
    def total(self) -> float:
        return float(sum(self.positions.values()))


def load_portfolio(root: Path, cfg: dict) -> Portfolio:
    """Lee `cartera.yaml`; si no existe, usa `cartera.example.yaml` y lo marca como ejemplo."""
    real = root / "cartera.yaml"
    path, is_example = (real, False) if real.exists() else (root / "cartera.example.yaml", True)
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    positions = {k: float(v or 0) for k, v in (data.get("posiciones") or {}).items()}
    unknown = [k for k in positions if k not in cfg["activos"]]
    if unknown:
        raise ValueError(f"Activos desconocidos en {path.name}: {unknown}. Usa los identificadores de config.yaml")
    if any(v < 0 for v in positions.values()):
        raise ValueError("Los importes de la cartera no pueden ser negativos")
    contribution = float(data.get("aportacion_mensual") or cfg["simulacion"]["aportacion_mensual"])
    return Portfolio(positions, contribution, data.get("fecha_valoracion"), is_example, path.name)


# ---------------------------------------------------------------------------
# Reparto de la aportación
# ---------------------------------------------------------------------------
def core_targets(cfg: dict, btc_available: bool = True) -> dict[str, float]:
    """Pesos objetivo del núcleo: 80/20 con el peso de Bitcoin detraído proporcionalmente."""
    w = dict(cfg["nucleo"]["pesos"])
    total = sum(w.values())
    w = {k: v / total for k, v in w.items()}
    btc = cfg["nucleo"]["peso_btc"] if btc_available else 0.0
    if btc > 0:
        w = {k: v * (1 - btc) for k, v in w.items()}
        w["btc"] = btc
    return w


def allocate_without_selling(current: dict[str, float], targets: dict[str, float], amount: float) -> dict[str, float]:
    """Reparte `amount` para acercarse a los pesos objetivo **sin vender nada**.

    Se calcula el importe ideal de cada activo tras aportar (peso × (total + aportación)) y se
    reparte la aportación en proporción a lo que le falta a cada uno. Si nada falta (caso
    degenerado), se reparte según los pesos objetivo.
    """
    if amount <= 0:
        return {k: 0.0 for k in targets}
    cur = {k: float(current.get(k, 0.0)) for k in targets}
    total_after = sum(cur.values()) + amount
    gaps = {k: max(targets[k] * total_after - cur[k], 0.0) for k in targets}
    s = sum(gaps.values())
    if s <= 1e-12:
        return {k: amount * targets[k] for k in targets}
    return {k: amount * g / s for k, g in gaps.items()}


# ---------------------------------------------------------------------------
# Señales del satélite con los datos más recientes
# ---------------------------------------------------------------------------
def snapshot(prices: pd.DataFrame, candidates: list[str], rule: Rule, min_history: int = 252) -> pd.DataFrame:
    """Métricas de cada candidato con datos hasta el último cierre disponible.

    Reutiliza exactamente el código del backtest: se añade un día laborable ficticio tras el
    último dato, de modo que las características "del día siguiente" usan todo lo conocido hoy.
    """
    next_day = prices.index[-1] + pd.offsets.BDay(1)
    ext = pd.concat([prices, pd.DataFrame(np.nan, index=[next_day], columns=prices.columns)])
    feats = compute_features(ext, months_list=sorted({3, 6, 12, rule.months} - {0}))
    rows = []
    for c in candidates:
        rows.append({
            "activo": c,
            "caida_12m": feats.drawdown.at[next_day, c],
            "bajo_ma200": feats.ma_gap.at[next_day, c],
            "rend_3m": feats.returns[3].at[next_day, c],
            "rend_6m": feats.returns[6].at[next_day, c],
            "rend_12m": feats.returns[12].at[next_day, c],
            "historia_dias": feats.history.at[next_day, c],
        })
    df = pd.DataFrame(rows).set_index("activo")
    sc = scores_on(feats, next_day, rule, candidates, min_history)
    df["cumple_regla"] = df.index.isin(sc.index)
    df["puntuacion"] = sc.reindex(df.index)
    df = df.sort_values(["cumple_regla", "puntuacion", "caida_12m"], ascending=[False, False, False])
    df["seleccionado"] = False
    df.loc[list(sc.index[: rule.top_k]), "seleccionado"] = True
    return df


def candidate_warnings(row: pd.Series, mcfg: dict) -> list[str]:
    out = []
    if pd.notna(row["rend_12m"]) and row["rend_12m"] <= mcfg["caida_fuerte_12m"]:
        out.append(f"se hunde: {pct(row['rend_12m'], 0, sign=True)} en 12 meses")
    if pd.notna(row["rend_3m"]) and row["rend_3m"] <= mcfg["tendencia_bajista_3m"]:
        out.append(f"sigue cayendo: {pct(row['rend_3m'], 0, sign=True)} en 3 meses")
    return out


# ---------------------------------------------------------------------------
# Datos completos del informe
# ---------------------------------------------------------------------------
def build_report_data(cfg: dict, prices: pd.DataFrame, portfolio: Portfolio, verdict: dict) -> dict:
    """Calcula todo lo que muestra el informe. Devuelve solo números y textos derivados de ellos."""
    mcfg = cfg["informe_mensual"]
    fees = fees_from_config(cfg)
    last_date = prices.index[-1]
    btc_ok = "btc" in prices.columns and not np.isnan(prices["btc"].iloc[-1])
    targets = core_targets(cfg, btc_available=btc_ok)
    core_ids = list(targets)
    sat_ids = assets_by_role(cfg, "satelite")

    validated = bool(verdict.get("satelite_validado", False))
    rule = Rule(**verdict["regla_vigente"])
    core_pct = cfg["simulacion"]["porcentaje_nucleo"] if validated else 1.0
    contribution = portfolio.contribution
    core_amount = contribution * core_pct
    sat_amount = contribution - core_amount

    snap = snapshot(prices, sat_ids, rule, cfg["datos"]["dias_min_historial_satelite"])
    chosen = list(snap.index[snap["seleccionado"]])
    if validated and not chosen:
        if rule.fallback == "core":
            core_amount += sat_amount
            sat_amount = 0.0
        # con "cash", el importe del satélite se aparta en liquidez hasta que haya señal

    current_core = {k: portfolio.positions.get(k, 0.0) for k in core_ids}
    core_total = sum(current_core.values())
    alloc = allocate_without_selling(current_core, targets, core_amount)

    def vehicle_fee(asset, amount):
        vehicle = cfg["activos"][asset]["vehiculo"]
        return fees.get(vehicle, Fees()).cost(amount)

    rows = []
    for a in core_ids:
        cur = current_core[a]
        amt = alloc[a]
        after = cur + amt
        rows.append({"activo": a, "nombre": cfg["activos"][a]["nombre"], "parte": "núcleo",
                     "producto": cfg["activos"][a]["ucits"], "actual": cur,
                     "peso_actual": cur / core_total if core_total else 0.0, "objetivo": targets[a],
                     "aportar": amt, "comision": vehicle_fee(a, amt),
                     "peso_tras_aportar": after / (core_total + core_amount) if core_total + core_amount else 0})
    if validated and sat_amount > 0:
        if chosen:
            for a in chosen:
                amt = sat_amount / len(chosen)
                rows.append({"activo": a, "nombre": cfg["activos"][a]["nombre"], "parte": "satélite",
                             "producto": cfg["activos"][a]["ucits"], "actual": portfolio.positions.get(a, 0.0),
                             "peso_actual": np.nan, "objetivo": np.nan, "aportar": amt,
                             "comision": vehicle_fee(a, amt), "peso_tras_aportar": np.nan})
        else:
            rows.append({"activo": "liquidez", "nombre": "Liquidez (sin señal este mes)", "parte": "satélite",
                         "producto": "cuenta", "actual": 0.0, "peso_actual": np.nan, "objetivo": np.nan,
                         "aportar": sat_amount, "comision": 0.0, "peso_tras_aportar": np.nan})
    plan = pd.DataFrame(rows)

    # Avisos
    warnings: list[str] = []
    total = portfolio.total
    if portfolio.is_example:
        warnings.append("No existe `cartera.yaml`: se han usado los **importes de ejemplo** de "
                        "`cartera.example.yaml`. Copia ese fichero como `cartera.yaml` con tus importes reales.")
    for _, r in plan[plan["parte"] == "núcleo"].iterrows():
        dev = r["peso_actual"] - r["objetivo"]
        if core_total and abs(dev) > mcfg["desviacion_aviso"]:
            txt = (f"**{r['nombre']}** pesa un {pct(r['peso_actual'], 1)} del núcleo frente al "
                   f"{pct(r['objetivo'], 1)} objetivo ({pts(dev, 1)}).")
            if dev > 0:
                months = months_to_rebalance(current_core, targets, contribution, r["activo"],
                                             tol=mcfg["desviacion_aviso"])
                txt += (" Con aportaciones no se puede bajar su peso de golpe: haría falta vender "
                        "(y en un ETP/ETF eso tributa)")
                txt += (f"; solo aportando a lo demás tardaría unos {months} meses (a precios constantes) en "
                        f"volver a ±{num(mcfg['desviacion_aviso'] * 100, 0)} pp." if months is not None else
                        "; solo aportando tardaría más de 10 años.")
            warnings.append(txt)
        if r["aportar"] > 0 and r["comision"] / r["aportar"] > mcfg["comision_aviso"]:
            warnings.append(
                f"La compra de **{r['nombre']}** ({eur(r['aportar'], 2)}) paga {eur(r['comision'], 2)} de comisión "
                f"({pct(r['comision'] / r['aportar'], 1)}). Conviene acumular y comprarlo cada pocos meses "
                f"(con importes de {eur(fees['etf'].minimum / mcfg['comision_aviso'])} o más la comisión baja "
                f"del {pct(mcfg['comision_aviso'], 0)}).")
    if total > 0:
        biggest = max(portfolio.positions, key=portfolio.positions.get)
        share = portfolio.positions[biggest] / total
        if share > mcfg["concentracion_max"]:
            warnings.append(f"Concentración: **{cfg['activos'][biggest]['nombre']}** supone el "
                            f"{pct(share, 0)} de la cartera. Es lo esperado en un núcleo global, pero conviene "
                            "saberlo.")
        usd = sum(v * mcfg["peso_usd_aprox"].get(k, 0.0) for k, v in portfolio.positions.items()) / total
        warnings.append(f"Divisa: aproximadamente el {pct(usd, 0)} de la cartera está en activos que cotizan "
                        "en dólares (sobre todo EE. UU. dentro de MSCI World, y Bitcoin). Los fondos en euros no "
                        "cubren ese riesgo: si el dólar cae frente al euro, la cartera baja aunque las bolsas no se "
                        "muevan.")
    data_age = (pd.Timestamp.today().normalize() - last_date).days
    if data_age > 5:
        warnings.append(f"Los datos de mercado tienen {data_age} días de antigüedad (último cierre "
                        f"{last_date.date()}). Puede que la descarga haya fallado.")

    # Candidatos: datos que justifican y avisos de "barato porque se hunde"
    snap = snap.copy()
    snap["avisos"] = [candidate_warnings(r, mcfg) for _, r in snap.iterrows()]
    snap["nombre"] = [cfg["activos"][a]["nombre"] for a in snap.index]
    snap["producto"] = [cfg["activos"][a]["ucits"] for a in snap.index]

    return {
        "fecha_datos": last_date.date().isoformat(),
        "mes": last_date.strftime("%Y-%m"),
        "cartera": portfolio,
        "satelite_validado": validated,
        "veredicto": verdict,
        "regla": rule,
        "aportacion": contribution,
        "importe_nucleo": float(plan.loc[plan["parte"] == "núcleo", "aportar"].sum()),
        "importe_satelite": float(plan.loc[plan["parte"] == "satélite", "aportar"].sum()),
        "plan": plan,
        "candidatos": snap,
        "avisos": warnings,
    }


def months_to_rebalance(current: dict[str, float], targets: dict[str, float], contribution: float,
                        asset: str, tol: float, max_months: int = 120, growth: float = 0.0) -> int | None:
    """Meses aportando solo a lo infraponderado hasta que `asset` vuelva a ±tol de su objetivo.

    Supone precios constantes (sin revalorización), lo que da una cota optimista si el activo
    sobreponderado sigue subiendo.
    """
    cur = dict(current)
    for m in range(1, max_months + 1):
        alloc = allocate_without_selling(cur, targets, contribution)
        cur = {k: (cur[k] + alloc[k]) * (1 + growth) for k in cur}
        tot = sum(cur.values())
        if abs(cur[asset] / tot - targets[asset]) <= tol:
            return m
    return None
