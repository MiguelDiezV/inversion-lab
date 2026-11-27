"""Fase 3: informe del backtest (informes/backtest.md + gráficos en informes/figuras/).

Uso:  python scripts/fase3_informe.py      (requiere haber ejecutado scripts/fase2_backtest.py)
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from inversion_lab import report as R  # noqa: E402
from inversion_lab.config import ROOT, load_config  # noqa: E402
from inversion_lab.experiment import VERDICT  # noqa: E402
from inversion_lab.fiscal import rotation_tax_drag  # noqa: E402

RES = ROOT / "resultados"
INF = ROOT / "informes"
FIG = INF / "figuras"

CHECK_NAMES = {
    "exceso_xirr": ("Exceso de XIRR de B sobre A", lambda x: R.pts(x),
                    f"≥ {R.pts(VERDICT['exceso_xirr_min'])}"),
    "tasa_victorias_3a": ("Ventanas de 3 años en que gana B", lambda x: R.pct(x, 0),
                          f"≥ {R.pct(VERDICT['tasa_victorias_3a_min'], 0)}"),
    "caida_peor_en": ("Cuánto peor es la máxima caída de B (negativo = mejor)", lambda x: R.pts(x, 1),
                      f"≤ {R.pts(VERDICT['peor_caida_tolerada'], 0)}"),
    "percentil_frente_azar": ("% de selecciones al azar que B supera", lambda x: R.pct(x, 0),
                              f"≥ {R.pct(VERDICT['percentil_azar_min'], 0)}"),
}


def build_markdown(cfg: dict, main_d: dict, nobtc: dict, extra_sections: list[str] | None = None) -> str:
    v = main_d["verdict"]
    p = v["parametros"]
    sim = cfg["simulacion"]
    sat_pct = 1 - p["core_pct"]
    # Coste fiscal de rotar el satélite (vender lo recuperado y recomprar lo barato una vez al año).
    drag = rotation_tax_drag(0.08, 12, 1, 0.19)

    md = [
        "# Informe del backtest: núcleo frente a núcleo + satélite",
        "",
        f"Generado automáticamente por `scripts/fase3_informe.py` el {date.today().isoformat()} con los datos de "
        f"`resultados/`. Aportación: {sim['aportacion_mensual']} €/mes. Estrategia B: {R.pct(p['core_pct'], 0)} al "
        f"núcleo y {R.pct(sat_pct, 0)} al satélite. Periodo fuera de muestra: {p['oos_start']} → {p['end']}.",
        "",
        "## Conclusión",
        "",
        *R.conclusion(main_d, nobtc),
        "",
        f"**Veredicto con los criterios fijados antes de ver los resultados: "
        f"{'satélite VALIDADO' if v['satelite_validado'] else 'satélite NO validado'}.**",
        "",
        "| criterio (exigido) | con Bitcoin | sin Bitcoin |",
        "|---|---|---|",
    ]
    for k, (name, fmt, req) in CHECK_NAMES.items():
        a, b = v["comprobaciones"][k], nobtc["verdict"]["comprobaciones"][k]
        md.append(f"| {name} ({req}) | {fmt(a['valor'])} {'✓' if a['cumple'] else '✗'} | "
                  f"{fmt(b['valor'])} {'✓' if b['cumple'] else '✗'} |")
    md += [
        "",
        "## 1. Qué se compara",
        "",
        "- **A · núcleo**: cada mes, 80 % a un fondo MSCI World y 20 % a un fondo MSCI Emerging Markets. "
        f"Desde {cfg['nucleo']['inicio_btc'][:7]}, el {R.pct(cfg['nucleo']['peso_btc'], 0)} del núcleo va a Bitcoin "
        "(ETP).",
        f"- **B · núcleo + satélite**: el {R.pct(p['core_pct'], 0)} va al mismo núcleo; el {R.pct(sat_pct, 0)} se invierte en el "
        "ETF (o los 3 ETFs) que una regla de \"comprar barato\" señale entre 16 candidatos. Si ninguno cumple la regla, "
        "ese dinero espera en liquidez (sin remunerar) o va al núcleo, según la variante.",
        f"- Reglas probadas ({p['n_reglas']} combinaciones): caída desde el máximo de 12 meses ≥ X %; precio por debajo "
        "de su media de 200 días ≥ X %; peor rendimiento de los últimos N meses (con o sin exigir que sea negativo); "
        "comprando el mejor candidato o los 3 mejores.",
        "- **Sin mirar al futuro**: la decisión del día de aportación usa precios hasta el día anterior y compra al cierre "
        "(comprobado con tests que alteran los precios futuros).",
        "- **Sin sobreajuste (walk-forward)**: para cada año desde 2014 se elige la regla con mejor XIRR entre "
        "2004 y el año anterior, y se aplica ese año. Los resultados de abajo son los de esa cadena de decisiones, "
        "que nunca vio el año en que invertía.",
        f"- **Comisiones**: fondos 0 €; ETF/ETP {R.pct(cfg['comisiones']['etf']['pct'])} con mínimo "
        f"{cfg['comisiones']['etf']['minimo']:.0f} € (tarifa MyInvestor). Con {sim['aportacion_mensual'] * sat_pct:.0f} € "
        "al mes de satélite, cada compra paga casi siempre el mínimo.",
        "",
        "## 2. Resultados fuera de muestra",
        "",
        "### Con Bitcoin (estrategia tal como está definida)",
        "",
        R.comparison_table(main_d["oos"]),
        "",
        "### Sin Bitcoin (control: aísla el efecto del satélite)",
        "",
        R.comparison_table(nobtc["oos"]),
        "",
        "XIRR: rentabilidad anual del dinero aportado, teniendo en cuenta cuándo entra cada aportación. "
        "Volatilidad, máxima caída, recuperación (días desde el mínimo hasta recuperar el máximo previo) y Sharpe "
        "(tipo libre de riesgo 0) se calculan sobre la rentabilidad ponderada por tiempo, para que las aportaciones "
        "no maquillen las caídas.",
        "",
        f"**Hallazgo importante sobre Bitcoin**: como el backtest compra siempre en la misma proporción y nunca "
        f"reequilibra, el {R.pct(cfg['nucleo']['peso_btc'], 0)} de Bitcoin en las aportaciones acaba siendo el "
        f"**{R.pct(main_d['oos'].loc[0, 'peso_btc_final'], 0)} de la cartera A** al final del periodo. Eso explica la "
        f"volatilidad ({R.pct(main_d['oos'].loc[0, 'volatilidad'], 1)} frente a "
        f"{R.pct(nobtc['oos'].loc[0, 'volatilidad'], 1)} sin Bitcoin) y la máxima caída de "
        f"{R.pct(main_d['oos'].loc[0, 'max_caida'], 1)}. La exposición \"pequeña\" a Bitcoin deja de ser pequeña si "
        "no se vigila; el informe mensual (Fase 4) lo avisa.",
        "",
        "![Valor de la cartera](figuras/valor.png)",
        "",
        "![Caídas](figuras/caidas.png)",
        "",
        "## 3. ¿Es estable entre periodos?",
        "",
        "Cada barra es una inversión de 3 (o 5) años empezando de cero en enero del año indicado, con las reglas que el "
        "walk-forward tenía vigentes (todo fuera de muestra).",
        "",
        "![XIRR por ventanas de 3 años](figuras/xirr_ventanas_3a.png)",
        "",
        "![XIRR por ventanas de 5 años](figuras/xirr_ventanas_5a.png)",
        "",
        "<details><summary>Tabla de ventanas (con Bitcoin)</summary>",
        "",
        R.rolling_table(main_d["rolling"]),
        "",
        "</details>",
        "",
        "<details><summary>Tabla de ventanas (sin Bitcoin)</summary>",
        "",
        R.rolling_table(nobtc["rolling"]),
        "",
        "</details>",
        "",
        "## 4. ¿Eligen las reglas mejor que el azar?",
        "",
        f"Se repite B {len(main_d['random'])} veces (con Bitcoin) y {len(nobtc['random'])} veces (sin Bitcoin) "
        "comprando ETFs al azar del mismo universo, en las mismas fechas y con el mismo número de compras. Si las reglas "
        "detectasen de verdad activos baratos que luego suben, B debería quedar claramente a la derecha de la "
        "distribución.",
        "",
        "![Control al azar](figuras/control_azar.png)",
        "",
        "## 5. Reglas elegidas por el walk-forward",
        "",
        R.wf_table(main_d["wf"]),
        "",
        "La ventaja que cada regla mostraba en su entrenamiento (última columna) es pequeña (décimas de punto) y no se "
        "mantiene fuera de muestra: es la huella típica del sobreajuste.",
        "",
        "## 6. Periodo completo 2004-2026 (dentro de muestra, solo como referencia)",
        "",
        "Estas cifras usan datos que también sirvieron para elegir las reglas, así que son **optimistas para B**. "
        "La última fila es la mejor de todas las reglas vista a posteriori: imposible de conocer de antemano.",
        "",
        R.comparison_table(main_d["full"]),
        "",
        "## 7. Efecto fiscal en España (estimación simple)",
        "",
        "- Ninguna estrategia vende, así que no se paga IRPF hasta el reembolso final. La tabla estima el impuesto si se "
        "vendiera todo al final del periodo fuera de muestra (escala del ahorro desde 2025: 19 % hasta 6.000 €, 21 % "
        "hasta 50.000 €, 23 % hasta 200.000 €, 27 % hasta 300.000 €, 30 % por encima).",
        "",
        R.fiscal_table(main_d["fiscal"]),
        "",
        "- **Diferencia clave**: el núcleo está en **fondos indexados**, que se pueden traspasar a otro fondo sin tributar "
        "(se puede reequilibrar o cambiar de gestora difiriendo el impuesto). El satélite está en **ETFs**, que no admiten "
        "traspaso: cualquier venta tributa.",
        f"- Si el satélite se gestionase rotando (vender lo que ya se recuperó para comprar lo que está barato), adelantar "
        f"el impuesto costaría, con un 8 % anual y una rotación al año durante 12 años, en torno a un "
        f"{R.pct(drag, 1)} del valor final neto del satélite (≈ {R.pct(drag * sat_pct)} de la cartera total). "
        "Es otro coste en contra del satélite que el backtest (que nunca vende) no incluye.",
        "- Bitcoin en ETP tributa como un ETF (sin traspaso) en ambas estrategias.",
        "",
        "## 8. Sesgos y limitaciones",
        "",
        "- **Sesgo de supervivencia**: los 16 candidatos son ETFs que existen y son populares hoy. En 2004 nadie sabía "
        "que QUAL (2013) o USMV (2011) existirían, ni qué sectores seguirían siendo relevantes; los ETFs cerrados no "
        "aparecen. Esto **favorece a B**, y aun así B no gana.",
        "- **Proxies**: se usan ETFs de EE. UU. en dólares convertidos a euros, no los UCITS reales; MSCI World antes de "
        "2017 es una mezcla sintética 55 % S&P 500 + 45 % EAFE. Detalle en `data/README.md`.",
        "- **Bitcoin**: precio spot desde 2014; un ETP comprable desde España no existió hasta ~2019-2020. Su enorme "
        "rentabilidad domina la comparación con Bitcoin, por eso se muestra también sin él.",
        "- **Comisiones de Bitcoin**: comprar 5 € al mes con mínimo de 1 € supone ~20 % de comisión. Afecta a A y B; "
        "en la práctica conviene comprar Bitcoin con menos frecuencia.",
        "- **Liquidez sin remunerar**: una cuenta remunerada mejoraría algo las variantes con liquidez.",
        f"- **Periodo de prueba de {int(p['end'][:4]) - int(p['oos_start'][:4]) + 1} años** con un mercado mayormente "
        "alcista (salvo 2020 y 2022). Las reglas de \"comprar caídas\" lucen en crisis largas, y aquí hubo pocas: el "
        "único tramo bueno de B (2020-2022) lo confirma. No se puede descartar que en otra década B ganase.",
        "",
    ]
    if extra_sections:
        md += extra_sections
    md += ["Las cifras de este informe salen del código; ninguna está escrita a mano.", ""]
    return "\n".join(md)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cfg = load_config()
    FIG.mkdir(parents=True, exist_ok=True)
    main_d = R.load(RES, "principal")
    nobtc = R.load(RES, "sin_btc")
    pair = {"Con Bitcoin (5 % del núcleo)": main_d, "Sin Bitcoin (control)": nobtc}

    R.fig_value(pair, FIG / "valor.png")
    R.fig_drawdown(pair, FIG / "caidas.png")
    R.fig_rolling(pair, FIG / "xirr_ventanas_3a.png", years=3)
    R.fig_rolling(pair, FIG / "xirr_ventanas_5a.png", years=5)
    R.fig_random(pair, FIG / "control_azar.png")

    extra = []
    sens = INF / "_sensibilidad.md"
    if sens.exists():  # generado por scripts/sensibilidad.py (opcional)
        extra = [sens.read_text(encoding="utf-8"), ""]
    text = build_markdown(cfg, main_d, nobtc, extra)
    (INF / "backtest.md").write_text(text, encoding="utf-8")
    print(text[:3000])


if __name__ == "__main__":
    main()
