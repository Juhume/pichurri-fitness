#!/usr/bin/env python3
"""Guarda la actividad diaria que manda Apple Health (pasos, energia activa, distancia).

Por que existe: el webhook de Health Auto Export trae pasos y gasto activo cada dia; sin un
fichero donde guardarlos, el bot los menciona en el diario en prosa ("288 pasos entre las 15:26
y 15:54") y ahi mueren. Se pierden meses de actividad incidental.

La app manda INCREMENTOS por lote, no totales del dia: hay que ACUMULAR. Por eso el modo por
defecto suma. Y por eso acepta --lote: si el mismo lote se procesa dos veces (reintento, o el bot
repitiendo el turno) no se cuenta dos veces.

Uso:
    registrar_actividad.py --fecha YYYY-MM-DD --pasos 288 --kj 216.04 --lote 15:26-15:54
    registrar_actividad.py --fecha YYYY-MM-DD --km 1.2 --lote 16:00-16:30
    registrar_actividad.py --fecha YYYY-MM-DD --pasos 9500 --set     # corregir el total del dia
    registrar_actividad.py --ver YYYY-MM-DD
"""
import argparse
import csv
import json
import os
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE, 'data', 'actividad.csv')
LOTES_PATH = os.path.join(BASE, 'data', 'actividad_lotes.json')
CAMPOS = ['fecha', 'pasos', 'energia_kj', 'km', 'fuente']


def _f(v):
    v = (v or '').strip()
    return float(v) if v else 0.0


def leer():
    filas = {}
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, newline='') as f:
            for r in csv.DictReader(f):
                fecha = (r.get('fecha') or '').strip()
                if not fecha:
                    continue
                filas[fecha] = {'pasos': _f(r.get('pasos')), 'energia_kj': _f(r.get('energia_kj')),
                                'km': _f(r.get('km')), 'fuente': (r.get('fuente') or '').strip()}
    return filas


def escribir(filas):
    destino = os.path.dirname(CSV_PATH)
    os.makedirs(destino, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=destino, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(CAMPOS)
            for fecha in sorted(filas):
                d = filas[fecha]
                w.writerow([fecha,
                            int(round(d['pasos'])) if d['pasos'] else '',
                            round(d['energia_kj'], 2) if d['energia_kj'] else '',
                            round(d['km'], 2) if d['km'] else '',
                            d['fuente'] or 'Apple Health'])
        os.replace(tmp, CSV_PATH)
    except Exception:
        os.path.exists(tmp) and os.unlink(tmp)
        raise


def lotes():
    if os.path.exists(LOTES_PATH):
        try:
            with open(LOTES_PATH) as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {}


def main():
    ap = argparse.ArgumentParser(description='Actividad diaria de Apple Health (acumula incrementos)')
    ap.add_argument('--fecha', help='YYYY-MM-DD')
    ap.add_argument('--pasos', type=float, default=None)
    ap.add_argument('--kj', type=float, default=None, help='energia activa en kJ')
    ap.add_argument('--km', type=float, default=None, help='distancia del dia (andar + correr)')
    ap.add_argument('--fuente', default='Apple Health')
    ap.add_argument('--lote', default=None,
                    help='id del lote (p.ej. el rango horario). Evita contar dos veces el mismo envio')
    ap.add_argument('--set', dest='sobrescribir', action='store_true',
                    help='fija el TOTAL del dia en vez de sumar (para corregir)')
    ap.add_argument('--ver', metavar='FECHA', help='muestra un dia y sale')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    filas = leer()

    if args.ver:
        d = filas.get(args.ver)
        if not d:
            print(f'  {args.ver}: sin datos de actividad')
        else:
            print(f"  {args.ver}: {int(d['pasos'])} pasos · {d['energia_kj']:.0f} kJ · {d['km']:.2f} km")
        return 0

    if not args.fecha:
        ap.error('hace falta --fecha (o --ver)')
    if all(v is None for v in (args.pasos, args.kj, args.km)):
        ap.error('nada que registrar: da --pasos, --kj y/o --km')

    reg = lotes()
    if args.lote:
        aplicados = reg.get(args.fecha, [])
        if args.lote in aplicados:
            print(f'  {args.fecha}: el lote "{args.lote}" ya estaba aplicado, no lo cuento dos veces')
            return 0

    prev = filas.get(args.fecha) or {'pasos': 0.0, 'energia_kj': 0.0, 'km': 0.0, 'fuente': args.fuente}
    nuevo = dict(prev)
    cambios = []
    for clave, valor, etq, dec in (('pasos', args.pasos, 'pasos', 0),
                                   ('energia_kj', args.kj, 'kJ', 0),
                                   ('km', args.km, 'km', 2)):
        if valor is None:
            continue
        antes = prev[clave]
        nuevo[clave] = valor if args.sobrescribir else antes + valor
        verbo = 'fijado a' if args.sobrescribir else f'+{valor:.{dec}f} →'
        cambios.append(f"{etq} {verbo} {nuevo[clave]:.{dec}f}"
                       + ('' if args.sobrescribir else f" (antes {antes:.{dec}f})"))
    nuevo['fuente'] = args.fuente
    filas[args.fecha] = nuevo

    print(f"  {args.fecha}: " + ' · '.join(cambios))
    if args.dry_run:
        print('  (--dry-run: no se ha escrito nada)')
        return 0

    escribir(filas)
    if args.lote:
        reg.setdefault(args.fecha, []).append(args.lote)
        # solo se guardan los lotes de los ultimos 14 dias: no hace falta memoria infinita
        recientes = sorted(reg)[-14:]
        with open(LOTES_PATH, 'w') as f:
            json.dump({k: reg[k] for k in recientes}, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(f"  actividad.csv: {len(filas)} días")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
