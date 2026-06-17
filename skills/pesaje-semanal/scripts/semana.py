#!/usr/bin/env python3
"""Pesaje del viernes -> decision de las gates del plan continuo (THIN gate-mapper).

Junta 4 entradas y las mapea a la tabla de gates de planes/framework-decisiones.md:
  - tendencia de peso (bascula de CASA, nunca una bioimpedancia de consulta) de ~2-3 semanas
  - tendencia de cintura (skill medidas)
  - recuperacion (delega en gate-recuperacion/scripts/gate.py — NO reimplementa la fatiga)
  - fuerza/cargas (la pasa el agente: --strength up|flat|down, leida de memory/)
"""
import argparse
import csv
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def workspace_root():
    for d in Path(__file__).resolve().parents:
        if (d / "SOUL.md").exists() and (d / "data").is_dir():
            return d
    return Path(__file__).resolve().parents[3]


WS = workspace_root()
sys.path.insert(0, str(WS))
import fitness_config  # noqa: E402

PROFESIONAL = fitness_config.valor(fitness_config.cargar(str(WS)), "nutricion", "profesional")
CON_QUIEN = f" con {PROFESIONAL}" if PROFESIONAL else ""


def fnum(v):
    try:
        return float(v) if v not in (None, "", "-") else None
    except (ValueError, TypeError):
        return None


def rows(name):
    p = WS / "data" / name
    if not p.exists():
        return []
    with open(p) as f:
        return list(csv.DictReader(f))


def weight_trend():
    casa = [(datetime.strptime(r["fecha"], "%Y-%m-%d").date(), fnum(r["peso_kg"]))
            for r in rows("mediciones.csv")
            if (r.get("fuente") or "").strip() == "casa" and fnum(r.get("peso_kg"))]
    casa.sort()
    win = [x for x in casa if (casa[-1][0] - x[0]).days <= 21] if casa else []
    if len(win) < 2:
        return None, f"insuficiente (n={len(win)} pesajes de casa en 21 dias)"
    days = (win[-1][0] - win[0][0]).days or 1
    kg_wk = (win[-1][1] - win[0][1]) / days * 7
    return kg_wk, f"{kg_wk:+.2f} kg/sem (casa, {len(win)} pesajes)"


def cintura_trend():
    m = [(r["fecha"], fnum(r["cintura"])) for r in rows("medidas.csv")
         if fnum(r.get("cintura")) and (r.get("fuente") or "casa").strip() == "casa"]
    m.sort()
    if len(m) < 2:
        return None, "sin tendencia (necesito 2+ medidas)"
    d = m[-1][1] - m[-2][1]
    return d, f"{d:+.1f} cm vs {m[-2][0]}"


def recovery():
    gate = WS / "skills" / "gate-recuperacion" / "scripts" / "gate.py"
    try:
        out = subprocess.run([sys.executable, str(gate)], capture_output=True,
                             text=True, timeout=20).stdout.strip()
        return out.split()[0] if out else "?"
    except Exception:
        return "?"


def main():
    ap = argparse.ArgumentParser(description="Pesaje viernes -> gate del plan continuo")
    ap.add_argument("--strength", choices=["up", "flat", "down"], default=None,
                    help="tendencia de cargas (de memory/, no hay CSV de series)")
    ap.add_argument("--adherencia", type=int, default=None, help="%% adherencia estimado 0-100")
    a = ap.parse_args()

    kg_wk, kg_txt = weight_trend()
    cin, cin_txt = cintura_trend()
    rec = recovery()
    st, adh = a.strength, a.adherencia

    if adh is not None and adh < 60:
        gate, accion = "ADHERENCIA BAJA", "El plan no cabe en tu vida: simplifica el bloque, no aprietes."
    elif st == "down" and rec == "PROTEGER":
        gate, accion = "DIET BREAK", f"Cargas cayendo + fatiga: 1-2 semanas a mantenimiento (coordinalo{CON_QUIEN}). Se entrena normal."
    elif cin is not None and cin <= -0.3 and st in ("up", "flat", None):
        gate, accion = "VERDE", "Todo funciona: siguiente bloque, mismo deficit."
    elif cin is not None and -0.3 < cin < 0.3:
        if adh is None or adh >= 80:
            gate, accion = "MESETA", f"Cintura estancada con buena adherencia: arbol de decisiones (decision-tree-plateaus.md) -> ajustar el plan de comida{CON_QUIEN}."
        else:
            gate, accion = "REVISAR ADHERENCIA", "Cintura plana y adherencia floja: cierra adherencia antes de tocar el plan."
    elif kg_wk is not None and abs(kg_wk) < 0.15 and st == "up":
        gate, accion = "RECOMPOSICION", "Peso plano pero fuerza subiendo: paciencia, el espejo manda mas que la bascula."
    else:
        gate, accion = "DATOS INSUFICIENTES", "Faltan entradas para una gate clara: recoge cintura/peso/fuerza y repite."

    print(f"GATE: {gate}")
    print(f"  Peso (casa):  {kg_txt}")
    print(f"  Cintura:      {cin_txt}")
    print(f"  Recuperacion: {rec}")
    print(f"  Fuerza:       {st or 'desconocida (--strength no dado)'}")
    print(f"  Adherencia:   {adh if adh is not None else 'no dada'}")
    print(f"  Accion:       {accion}")


if __name__ == "__main__":
    main()
