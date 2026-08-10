#!/usr/bin/env python3
"""Energia subjetiva del usuario (UNA cifra, 1-5, 5 = a tope, 1 = arrastrandome).

NO se pide cada noche: un registro diario acaba siendo casi siempre 4-5, no abre nunca la
puerta y cansa (y una escala de agujetas donde 5 = ninguna se entiende al reves). Se pide:
  - una vez por semana, con el plan del domingo ("energia de esta semana"),
  - cuando el heartbeat ve que la FC en reposo o el sueno se han movido,
  - o cuando el usuario lo dice por su cuenta ("estoy reventado" ~ 1-2).
Lo que el reloj no ve y esto si: un catarro que empieza o una semana de estres.

ESTE script es el UNICO modo correcto de guardarla: upsert por fecha en data/subjetivo.csv.
Las columnas agujetas/animo quedan por compatibilidad con registros antiguos; no se piden.

Uso:
  subjetivo.py --fecha YYYY-MM-DD --energia 4
  subjetivo.py --ver YYYY-MM-DD
  subjetivo.py --dry-run ...

La puerta D del gate lee este CSV via leer(); gate.py lo importa, no lo reimplementa.
"""
import argparse
import csv
import os
import tempfile
from datetime import datetime
from pathlib import Path


def workspace_root():
    for d in Path(__file__).resolve().parents:
        if (d / "SOUL.md").exists() and (d / "data").is_dir():
            return d
    return Path(__file__).resolve().parents[3]


CSV_PATH = workspace_root() / "data" / "subjetivo.csv"
CAMPOS = ["fecha", "energia", "agujetas", "animo"]


def leer():
    """Devuelve [(date, energia)] ordenado por fecha, deduplicado (gana el ultimo).

    Solo cuenta la ENERGIA: agujetas y animo ya no se piden.
    """
    por_fecha = {}
    if not CSV_PATH.exists():
        return []
    with open(CSV_PATH, newline="") as f:
        for r in csv.DictReader(f):
            try:
                fecha = datetime.strptime((r.get("fecha") or "").strip(), "%Y-%m-%d").date()
                energia = int((r.get("energia") or "").strip())
            except (ValueError, KeyError, TypeError):
                continue
            if 1 <= energia <= 5:
                por_fecha[fecha] = float(energia)
    return sorted(por_fecha.items())


def _filas():
    filas = {}
    if CSV_PATH.exists():
        with open(CSV_PATH, newline="") as f:
            for r in csv.DictReader(f):
                fecha = (r.get("fecha") or "").strip()
                if fecha:
                    filas[fecha] = {c: (r.get(c) or "").strip() for c in CAMPOS[1:]}
    return filas


def escribir(filas):
    fd, tmp = tempfile.mkstemp(dir=str(CSV_PATH.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(CAMPOS)
            for fecha in sorted(filas):
                d = filas[fecha]
                w.writerow([fecha, d["energia"], d.get("agujetas", ""), d.get("animo", "")])
        os.replace(tmp, CSV_PATH)
    except Exception:
        os.path.exists(tmp) and os.unlink(tmp)
        raise


def main():
    ap = argparse.ArgumentParser(description="Energia subjetiva (1-5, 5 = a tope)")
    ap.add_argument("--fecha", help="YYYY-MM-DD")
    ap.add_argument("--energia", type=int, help="1-5, 5 = a tope, 1 = arrastrandome")
    ap.add_argument("--agujetas", type=int, help=argparse.SUPPRESS)  # retirado: compatibilidad
    ap.add_argument("--animo", type=int, help=argparse.SUPPRESS)     # retirado: compatibilidad
    ap.add_argument("--ver", metavar="FECHA")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    filas = _filas()

    if args.ver:
        d = filas.get(args.ver)
        if not d:
            print(f"  {args.ver}: sin registro de energia")
        else:
            print(f"  {args.ver}: energia {d['energia']}/5")
        return 0

    if not args.fecha:
        ap.error("hace falta --fecha (o --ver)")
    try:
        datetime.strptime(args.fecha, "%Y-%m-%d")
    except ValueError:
        ap.error(f"fecha invalida: {args.fecha}")
    if args.energia is None:
        ap.error("hace falta --energia (1-5)")
    if not 1 <= args.energia <= 5:
        ap.error("la energia va de 1 a 5 (5 = a tope)")

    previa = filas.get(args.fecha)
    filas[args.fecha] = {"energia": str(args.energia), "agujetas": "", "animo": ""}
    verbo = "actualizado" if previa else "fila nueva"
    print(f"  {args.fecha}: {verbo} -> energia {args.energia}/5")
    if args.dry_run:
        print("  (--dry-run: no se ha escrito nada)")
        return 0
    escribir(filas)
    print(f"  subjetivo.csv: {len(filas)} dias")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
