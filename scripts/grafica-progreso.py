#!/usr/bin/env python3
"""Gráfica de progreso corporal: peso contra la curva guía del plan y % de grasa.

Lee data/mediciones.csv (fecha,peso_kg,grasa_pct,musculo_kg,visceral,fuente) y la curva guía
de data/curva_peso_guia.json (la misma que usan skills/pesaje-semanal/scripts/curva.py y el
panel), y genera data/progreso.png. Las fuentes se pintan por separado (báscula de casa y una
bioimpedancia de consulta no son comparables). Necesita matplotlib.

Sin bandas de «objetivo para tal fecha»: una meta con fecha escrita en la gráfica se queda
muerta en cuanto pasa la fecha, y sigue ahí meses.
"""
import csv
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
import fitness_config  # noqa: E402

CFG = fitness_config.cargar(str(BASE))
CSV = BASE / "data" / "mediciones.csv"
OUT = BASE / "data" / "progreso.png"
CURVA = BASE / "data" / "curva_peso_guia.json"

# % de grasa objetivo: dirección de fondo, sin fecha (el % de báscula es contexto, no KPI).
# config.json → composicion.objetivo_grasa_pct (o la variable OBJETIVO_GRASA); sin él no se pinta.
_obj = os.environ.get("OBJETIVO_GRASA") or fitness_config.valor(CFG, "composicion", "objetivo_grasa_pct")
OBJETIVO_GRASA = float(_obj) if _obj not in (None, "") else None
# las fuentes de respaldo (config.json → pesaje.fuentes_respaldo) son la misma báscula de casa:
# no se pintan aparte
FUENTES = ("casa", "nutricionista")

rows = []
with open(CSV) as f:
    for r in csv.DictReader(f):
        try:
            rows.append({
                "fecha": datetime.strptime(r["fecha"].strip(), "%Y-%m-%d"),
                "peso": float(r["peso_kg"]) if r.get("peso_kg") else None,
                "grasa": float(r["grasa_pct"]) if r.get("grasa_pct") else None,
                "fuente": (r.get("fuente") or "casa").strip(),
            })
        except (ValueError, KeyError) as e:
            print(f"fila ignorada: {r} ({e})", file=sys.stderr)

rows = [r for r in rows if r["fuente"] in FUENTES]
if not rows:
    sys.exit("mediciones.csv vacío — nada que graficar")
rows.sort(key=lambda x: x["fecha"])

curva, MARGEN = [], 1.5
try:
    with open(CURVA, encoding="utf-8") as f:
        _c = json.load(f)
    curva = [(datetime.strptime(d, "%Y-%m-%d"), kg) for d, kg in _c["puntos"]]
    MARGEN = float(_c.get("regla", {}).get("margen_kg", MARGEN))
except (OSError, ValueError, KeyError) as e:
    print(f"sin curva guía: {e}", file=sys.stderr)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
fig.suptitle("Progreso corporal — curva guía del plan", fontsize=13, fontweight="bold")

estilos = {"nutricionista": dict(marker="o", ls="-"), "casa": dict(marker="s", ls="--")}
for fuente in sorted({r["fuente"] for r in rows}):
    serie = [r for r in rows if r["fuente"] == fuente]
    est = estilos.get(fuente, dict(marker="x", ls=":"))
    fechas = [r["fecha"] for r in serie]
    ax1.plot(fechas, [r["peso"] for r in serie], label=f"peso ({fuente})", **est)
    ax2.plot(fechas, [r["grasa"] for r in serie], label=f"grasa ({fuente})", color="tab:red", **est)

if curva:
    # la guía hasta un mes más allá del último dato (entera, hasta su final, aplastaría la gráfica)
    tope = max(rows[-1]["fecha"], datetime.now()) + timedelta(days=31)
    tramo = [p for p in curva if p[0] <= tope]
    siguiente = next((p for p in curva if p[0] > tope), None)
    if siguiente and tramo:
        (d0, k0), (d1, k1) = tramo[-1], siguiente
        tramo.append((tope, k0 + (k1 - k0) * (tope - d0).days / (d1 - d0).days))
    ax1.plot([p[0] for p in tramo], [p[1] for p in tramo], color="gray", ls=(0, (6, 4)),
             lw=1.6, label=f"curva guía del plan (margen ±{MARGEN:g} kg)".replace(".", ","))
    ax1.fill_between([p[0] for p in tramo], [p[1] - MARGEN for p in tramo], [p[1] + MARGEN for p in tramo],
                     color="gray", alpha=0.10)
ax1.set_ylabel("Peso (kg)")
ax1.legend(loc="best", fontsize=8)
ax1.grid(alpha=0.3)

if OBJETIVO_GRASA is not None:
    ax2.axhline(OBJETIVO_GRASA, color="tab:green", ls=":", label=f"dirección {OBJETIVO_GRASA:g} % (sin fecha)")
ax2.set_ylabel("Grasa (%)")
ax2.legend(loc="best", fontsize=8)
ax2.grid(alpha=0.3)
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))

fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(OUT, dpi=120)
print(f"OK → {OUT} ({len(rows)} mediciones)")
