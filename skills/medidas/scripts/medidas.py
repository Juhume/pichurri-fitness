#!/usr/bin/env python3
"""Medidas corporales del usuario — CINTURA = KPI #1.

data/medidas.csv: fecha,pecho,cintura,cadera,brazo_d,muslo_d,peso_kg,fuente,notas
  add    -> anade una fila (cintura obligatoria, resto opcional).
  report -> delta de cintura vs la anterior, tendencia ~mes, ratio cintura/cadera (V-taper)
            y veredicto segun planes/protocolo-medidas-corporales.md (texto; no toca la tabla md).
La bascula de casa y una bioimpedancia de consulta NO se mezclan (igual que mediciones.csv).
"""
import argparse
import csv
from datetime import datetime, date
from pathlib import Path


def workspace_root():
    for d in Path(__file__).resolve().parents:
        if (d / "SOUL.md").exists() and (d / "data").is_dir():
            return d
    return Path(__file__).resolve().parents[3]


WS = workspace_root()
CSV = WS / "data" / "medidas.csv"
MED = WS / "data" / "mediciones.csv"
COLS = ["fecha", "pecho", "cintura", "cadera", "brazo_d", "muslo_d", "peso_kg", "fuente", "notas"]


def fnum(v):
    try:
        return float(v) if v not in (None, "", "-") else None
    except (ValueError, TypeError):
        return None


def load(path):
    if not path.exists():
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def cmd_add(a):
    fecha = a.fecha or date.today().isoformat()
    row = {"fecha": fecha, "pecho": a.pecho or "", "cintura": a.cintura, "cadera": a.cadera or "",
           "brazo_d": a.brazo or "", "muslo_d": a.muslo or "", "peso_kg": a.peso or "",
           "fuente": a.fuente, "notas": a.notas or ""}
    nuevo = not CSV.exists()
    with open(CSV, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if nuevo:
            w.writeheader()
        w.writerow(row)
    print(f"registrada: {fecha}  cintura={a.cintura}cm  fuente={a.fuente}" + ("  (baseline)" if nuevo else ""))


def cmd_report(a):
    rows = [r for r in load(CSV) if (r.get("fuente") or "casa").strip() == a.fuente]
    rows = [r for r in rows if fnum(r.get("cintura")) is not None]
    rows.sort(key=lambda r: r["fecha"])
    if not rows:
        print("sin medidas registradas (fuente casa). Pideselas al usuario: cintura primero.")
        return
    last = rows[-1]
    c = fnum(last["cintura"])
    extra = f", peso={last['peso_kg']}kg" if fnum(last.get("peso_kg")) else ""
    print(f"Ultima ({last['fecha']}): cintura={c}cm{extra}")
    if len(rows) == 1:
        print("baseline registrada, sin tendencia aun.")
        return

    prev = rows[-2]
    d = c - fnum(prev["cintura"])
    print(f"Delta cintura vs {prev['fecha']}: {d:+.1f}cm")

    ld = datetime.strptime(last["fecha"], "%Y-%m-%d").date()
    base = None
    for r in rows[:-1]:
        if (ld - datetime.strptime(r["fecha"], "%Y-%m-%d").date()).days >= 28:
            base = r
    if base:
        print(f"Tendencia ~mes ({base['fecha']} -> hoy): {c - fnum(base['cintura']):+.1f}cm")

    cad = fnum(last.get("cadera"))
    if cad:
        print(f"Ratio cintura/cadera (V-taper): {c / cad:.3f}")

    brazo, pbrazo = fnum(last.get("brazo_d")), fnum(prev.get("brazo_d"))
    if d <= -0.3:
        v = "cintura BAJA -> perdiendo grasa ✅"
        if brazo is not None and pbrazo is not None and brazo < pbrazo:
            v = "brazo baja + cintura baja -> deficit demasiado agresivo, ojo musculo ⚠️"
    elif d >= 0.3:
        v = "cintura SUBE -> posible ganancia de grasa, revisar nutricion ⚠️"
    else:
        v = "cintura PLANA -> si el peso tampoco baja, meseta o recomposicion (cruza con pesaje-semanal) 🟡"
    print(f"Veredicto: {v}")

    casa = [r for r in load(MED) if (r.get("fuente") or "").strip() == "casa" and fnum(r.get("peso_kg"))]
    if casa:
        casa.sort(key=lambda r: r["fecha"])
        print(f"(peso bascula casa mas reciente: {casa[-1]['peso_kg']}kg el {casa[-1]['fecha']})")


def main():
    ap = argparse.ArgumentParser(description="Medidas corporales (cintura = KPI #1)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pa = sub.add_parser("add", help="anadir una fila de medidas")
    pa.add_argument("--fecha")
    pa.add_argument("--cintura", required=True)
    pa.add_argument("--pecho")
    pa.add_argument("--cadera")
    pa.add_argument("--brazo")
    pa.add_argument("--muslo")
    pa.add_argument("--peso")
    pa.add_argument("--fuente", default="casa")
    pa.add_argument("--notas")
    pa.set_defaults(fn=cmd_add)
    pr = sub.add_parser("report", help="tendencia y veredicto")
    pr.add_argument("--fuente", default="casa")
    pr.set_defaults(fn=cmd_report)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
