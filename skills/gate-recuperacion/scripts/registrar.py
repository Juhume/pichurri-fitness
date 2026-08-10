#!/usr/bin/env python3
"""Escribe en data/recuperacion.csv SIN duplicar (upsert por fecha).

Por que existe: con una instruccion como "anadir fila a data/recuperacion.csv", cada envio de
Apple Health mete una linea nueva. El mismo dia acaba dos veces y con valores distintos (la
noche completa y un fragmento de la misma noche). Limpiarlo solo al LEER, en dos sitios a la vez
(gate.py y el build del panel), deja el fichero ensuciandose.

Aqui se aplica LA MISMA regla que gate.fusionar() — importada, no reimplementada:
  FC    -> gana el primer valor no vacio
  Sueno -> gana el MAYOR (los envios de la tarde de Auto Export traen la noche recortada
           a su ventana; la cifra grande es la noche completa), y se reporta como conflicto

Uso:
  registrar.py --fecha YYYY-MM-DD --fc 55 --sueno 7.2 --fuente "Apple Health"   (valores de ejemplo)
  registrar.py --limpiar        # normaliza el fichero entero (dedup + orden por fecha)
  registrar.py --dry-run ...    # dice que haria, sin tocar nada

Imprime SIEMPRE lo que ha hecho, para que quede en el diario del dia.
"""
import argparse
import csv
import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate import CSV, fusionar  # noqa: E402  (la regla vive alli, no aqui)

CAMPOS = ["fecha", "fc_reposo", "sueno_h", "fuente"]


def _num(v):
    v = (v or "").strip()
    return float(v) if v else None


def _fmt(v):
    """Sin decimales de mas: 52.0 -> 52, 3.04 -> 3.04."""
    if v is None:
        return ""
    return f"{v:.2f}".rstrip("0").rstrip(".")


def leer():
    """Devuelve dict fecha -> (fc, sueno, fuente) ya fusionado, y la lista de conflictos."""
    filas, conflictos, n_leidas = {}, [], 0
    if not os.path.exists(CSV):
        return filas, conflictos, 0
    with open(CSV, newline="") as f:
        for r in csv.DictReader(f):
            fecha = (r.get("fecha") or "").strip()
            try:
                datetime.strptime(fecha, "%Y-%m-%d")
            except ValueError:
                continue
            n_leidas += 1
            fc, sueno = _num(r.get("fc_reposo")), _num(r.get("sueno_h"))
            fuente = (r.get("fuente") or "").strip()
            if fecha in filas:
                fc_p, sueno_p, fuente_p = filas[fecha]
                fc, sueno, conflicto = fusionar(fc_p, sueno_p, fc, sueno)
                if conflicto:
                    conflictos.append(fecha)
                fuente = fuente_p or fuente
            filas[fecha] = (fc, sueno, fuente)
    return filas, conflictos, n_leidas


def escribir(filas):
    """Reescritura atomica: si algo peta a media escritura, el CSV original sigue intacto."""
    destino = os.path.dirname(os.path.abspath(CSV))
    fd, tmp = tempfile.mkstemp(dir=destino, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(CAMPOS)
            for fecha in sorted(filas):
                fc, sueno, fuente = filas[fecha]
                w.writerow([fecha, _fmt(fc), _fmt(sueno), fuente])
        os.replace(tmp, CSV)
    except Exception:
        os.path.exists(tmp) and os.unlink(tmp)
        raise


def main():
    ap = argparse.ArgumentParser(description="Upsert en recuperacion.csv (sin duplicar)")
    ap.add_argument("--fecha", help="YYYY-MM-DD")
    ap.add_argument("--fc", type=float, default=None, help="FC en reposo (lpm)")
    ap.add_argument("--sueno", type=float, default=None, help="Horas de sueno")
    ap.add_argument("--fuente", default="Apple Health")
    ap.add_argument("--limpiar", action="store_true", help="Normaliza el fichero entero")
    ap.add_argument("--dry-run", action="store_true", help="No escribe; solo dice que haria")
    args = ap.parse_args()

    if not args.limpiar and not args.fecha:
        ap.error("hace falta --fecha (o --limpiar)")
    if args.fecha:
        try:
            datetime.strptime(args.fecha, "%Y-%m-%d")
        except ValueError:
            ap.error(f"fecha invalida: {args.fecha} (formato YYYY-MM-DD)")
        if args.fc is None and args.sueno is None:
            ap.error("nada que registrar: da --fc y/o --sueno")

    filas, conflictos_previos, n_leidas = leer()
    duplicados = n_leidas - len(filas)
    cambios = []

    if duplicados:
        cambios.append(f"{duplicados} fila(s) duplicada(s) fusionadas")
    if conflictos_previos:
        cambios.append("conflicto de sueno en " + ", ".join(sorted(set(conflictos_previos)))
                       + " (se queda el mayor)")

    if args.fecha:
        fc_n, sueno_n = args.fc, args.sueno
        if args.fecha in filas:
            fc_p, sueno_p, fuente_p = filas[args.fecha]
            fc, sueno, conflicto = fusionar(fc_p, sueno_p, fc_n, sueno_n)
            if (fc, sueno) == (fc_p, sueno_p):
                cambios.append(f"{args.fecha}: ya estaba, sin cambios")
            else:
                detalle = []
                if fc != fc_p:
                    detalle.append(f"FC {_fmt(fc_p) or '-'} -> {_fmt(fc)}")
                if sueno != sueno_p:
                    detalle.append(f"sueno {_fmt(sueno_p) or '-'} -> {_fmt(sueno)}"
                                   + (" (CONFLICTO: gana el mayor)" if conflicto else ""))
                cambios.append(f"{args.fecha}: actualizado -> " + "; ".join(detalle))
            filas[args.fecha] = (fc, sueno, fuente_p or args.fuente)
        else:
            filas[args.fecha] = (fc_n, sueno_n, args.fuente)
            cambios.append(f"{args.fecha}: fila nueva (FC={_fmt(fc_n) or '-'}, "
                           f"sueno={_fmt(sueno_n) or '-'})")

    if not cambios:
        cambios.append("nada que hacer: el fichero ya estaba limpio")

    print("\n".join("  " + c for c in cambios))
    if args.dry_run:
        print("  (--dry-run: no se ha escrito nada)")
        return
    escribir(filas)
    print(f"  recuperacion.csv reescrito: {len(filas)} dias, ordenado por fecha")


if __name__ == "__main__":
    main()
