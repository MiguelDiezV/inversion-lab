"""Informe mensual: cuánto aportar a cada parte de la cartera este mes.

Uso:
    python informe_mensual.py                 # actualiza datos y genera informes/AAAA-MM.md
    python informe_mensual.py --sin-actualizar  # usa los datos ya descargados

Solo analiza y propone: nunca compra, no se conecta a ningún broker y no usa credenciales.
Las cifras salen todas del código (src/inversion_lab/monthly.py).
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from inversion_lab.config import load_config  # noqa: E402
from inversion_lab.data import build_dataset, load_prices  # noqa: E402
from inversion_lab.fmt import eur, num, pct, pts  # noqa: E402
from inversion_lab.monthly import DISCLAIMER, build_report_data, load_portfolio  # noqa: E402

RESULTS = ROOT / "resultados"


def load_verdict(prefix: str = "principal") -> dict | None:
    path = RESULTS / f"{prefix}_veredicto.json"
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def render(d: dict, verdict_nobtc: dict | None) -> str:
    plan = d["plan"]
    core = plan[plan["parte"] == "núcleo"]
    sat = plan[plan["parte"] == "satélite"]
    v = d["veredicto"]
    c = v["comprobaciones"]
    pf = d["cartera"]

    core_txt = ", ".join(f"{r['nombre']} {eur(r['aportar'], 2)}" for _, r in core.iterrows())
    lines_summary = [
        f"1. Aporta **{eur(d['importe_nucleo'], 2)} al núcleo** este mes: {core_txt}.",
    ]
    if d["satelite_validado"]:
        sat_txt = ", ".join(f"{r['nombre']} {eur(r['aportar'], 2)}" for _, r in sat.iterrows()) or "nada"
        lines_summary.append(f"2. Satélite (reglas validadas en el backtest): {sat_txt}.")
    else:
        lines_summary.append(
            f"2. **0 € al satélite**: el backtest no lo justifica (fuera de muestra B queda en "
            f"{pts(c['exceso_xirr']['valor'])} de XIRR frente a aportar solo al núcleo y gana en el "
            f"{pct(c['tasa_victorias_3a']['valor'], 0)} de las ventanas de 3 años).")
    n_av = len(d["avisos"])
    lines_summary.append(f"3. {n_av} aviso{'s' if n_av != 1 else ''} abajo" +
                         (" (incluye que la cartera usada es de **ejemplo**)." if pf.is_example else "."))

    md = [
        f"# Informe mensual {d['mes']}",
        "",
        f"Datos de mercado hasta el {d['fecha_datos']}. Cartera leída de `{pf.source}`"
        + (" (**importes de ejemplo**)" if pf.is_example else "")
        + f": {eur(pf.total)} en total. Aportación del mes: {eur(d['aportacion'])}.",
        "",
        "## Resumen",
        "",
        *lines_summary,
        "",
        "## Aportaciones propuestas",
        "",
        "Reparto que acerca el núcleo a sus pesos objetivo **sin vender nada** (se aporta más a lo que está por "
        "debajo de su peso).",
        "",
        "| parte | activo | producto | valor actual | peso actual | objetivo | aportar | comisión estimada | "
        "peso tras aportar |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in plan.iterrows():
        md.append(f"| {r['parte']} | {r['nombre']} | {r['producto']} | {eur(r['actual'])} | "
                  f"{pct(r['peso_actual'], 1)} | {pct(r['objetivo'], 1)} | **{eur(r['aportar'], 2)}** | "
                  f"{eur(r['comision'], 2)} | {pct(r['peso_tras_aportar'], 1)} |")
    md += [f"| | **Total** | | {eur(pf.total)} | | | **{eur(plan['aportar'].sum(), 2)}** | "
           f"{eur(plan['comision'].sum(), 2)} | |", ""]

    if not d["satelite_validado"]:
        par = v["parametros"]
        md += [
            "## Por qué no se propone satélite",
            "",
            f"El backtest (`informes/backtest.md`) comparó aportar todo al núcleo con dedicar el "
            f"{pct(1 - par['core_pct'], 0)} a ETFs \"baratos\" según reglas elegidas sin mirar al futuro (walk-forward "
            f"{par['oos_start'][:4]}-{par['end'][:4]}). Con los criterios fijados antes de ver los resultados:",
            "",
            "| criterio | con Bitcoin | sin Bitcoin | exigido |",
            "|---|---:|---:|---:|",
        ]
        crit = v["criterios"]
        names = [("exceso_xirr", "Ventaja de XIRR anual del satélite", lambda x: pts(x),
                  f"≥ {pts(crit['exceso_xirr_min'])}"),
                 ("tasa_victorias_3a", "Ventanas de 3 años en que gana", lambda x: pct(x, 0),
                  f"≥ {pct(crit['tasa_victorias_3a_min'], 0)}"),
                 ("caida_peor_en", "Cuánto peor es su máxima caída", lambda x: pts(x, 1),
                  f"≤ {pts(crit['peor_caida_tolerada'], 0)}"),
                 ("percentil_frente_azar", "Selecciones al azar que supera", lambda x: pct(x, 0),
                  f"≥ {pct(crit['percentil_azar_min'], 0)}")]
        for key, label, f, req in names:
            a = c[key]
            b = verdict_nobtc["comprobaciones"][key] if verdict_nobtc else None
            md.append(f"| {label} | {f(a['valor'])} {'✓' if a['cumple'] else '✗'} | "
                      + (f"{f(b['valor'])} {'✓' if b['cumple'] else '✗'}" if b else "—") + f" | {req} |")
        md += [
            "",
            "En resumen: las reglas de \"comprar barato\" no ganaron a aportar siempre al núcleo fuera de muestra, la "
            "pequeña ventaja que mostraban al elegirlas desapareció en los años siguientes, y el satélite añade "
            f"comisiones (mínimo {eur(par['fees']['etf']['minimum'])} por compra de ETF) y ETFs que, a diferencia de los fondos, no se pueden traspasar "
            "sin tributar. Por eso este informe recomienda **solo el núcleo**. Si algún día se repite el backtest con "
            "más datos y el veredicto cambia, el informe lo recogerá automáticamente.",
            "",
        ]

    cand = d["candidatos"]
    title = ("## Candidatos del satélite" if d["satelite_validado"]
             else "## Señales del satélite en observación (NO son una recomendación)")
    md += [
        title,
        "",
        f"Regla vigente según el walk-forward: **{d['regla'].label()}**. "
        + ("Los marcados como seleccionados son los que recibirían el dinero del satélite."
           if d["satelite_validado"] else
           "Se muestran solo para seguir el sistema; como el satélite no está validado, no se propone comprarlos."),
        "",
        "| activo | producto UCITS | caída desde máx. 12 m | bajo media 200 d | rend. 3 m | rend. 6 m | rend. 12 m | "
        "cumple la regla | puntuación | avisos |",
        "|---|---|---:|---:|---:|---:|---:|:---:|---:|---|",
    ]
    for a, r in cand.iterrows():
        flag = ("**sí (seleccionado)**" if r["seleccionado"] else "sí") if r["cumple_regla"] else "no"
        md.append(f"| {r['nombre']} | {r['producto']} | {pct(r['caida_12m'], 1)} | {pct(r['bajo_ma200'], 1)} | "
                  f"{pct(r['rend_3m'], 1, True)} | {pct(r['rend_6m'], 1, True)} | {pct(r['rend_12m'], 1, True)} | "
                  f"{flag} | {num(r['puntuacion'], 3)} | {'; '.join(r['avisos']) or '—'} |")
    md += [
        "",
        "\"Bajo media 200 d\" positivo = el precio está por debajo de su media de 200 sesiones. Rendimientos en euros, "
        "con dividendos, calculados sobre los proxies del backtest (ver `data/README.md`).",
        "",
        "## Avisos",
        "",
        *[f"- {w}" for w in d["avisos"]],
        "",
        "---",
        "",
        f"*{DISCLAIMER}.*",
        "",
    ]
    return "\n".join(md)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sin-actualizar", action="store_true", help="no descarga datos nuevos")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")

    cfg = load_config()
    update_warning = None
    if args.sin_actualizar:
        prices = load_prices()
    else:
        try:
            prices, meta = build_dataset(cfg, refresh=True)
            if meta["errores"]:
                update_warning = f"Algunas descargas fallaron y se usó la caché: {meta['errores']}"
        except Exception as err:  # noqa: BLE001
            update_warning = f"No se pudieron actualizar los datos ({err}); se usan los últimos guardados."
            prices = load_prices()

    verdict = load_verdict("principal")
    if verdict is None:
        raise SystemExit("Falta resultados/principal_veredicto.json: ejecuta antes python scripts/fase2_backtest.py")
    verdict_nobtc = load_verdict("sin_btc")

    portfolio = load_portfolio(ROOT, cfg)
    data = build_report_data(cfg, prices, portfolio, verdict)
    if update_warning:
        data["avisos"].append(update_warning)

    out = ROOT / "informes" / f"{data['mes']}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(data, verdict_nobtc), encoding="utf-8")
    print(f"Informe generado: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
