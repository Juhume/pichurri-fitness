#!/usr/bin/env python3
"""Puerta C del gate: ¿las cargas llevan 2 semanas sin subir?

Por que existe: gate.py solo abria esta puerta si alguien le pasaba --stall 1, y eso habia que
juzgarlo a ojo leyendo memory/. En la practica nunca se pasaba, asi que el gate llevaba meses
decidiendo con DOS puertas de tres, y la que faltaba era justo la que detecta estancamiento de
fuerza. Aqui se calcula.

Regla (traduccion literal de "cargas estancadas/regresion 2 semanas seguidas" del plan):
  - Por cada ejercicio se compara el MEJOR de los ultimos 14 dias contra el MEJOR de los 14
    dias anteriores.
  - Solo cuentan los ejercicios con datos en LAS DOS ventanas (si no, no hay comparacion).
  - mejora   : el reciente supera al previo.
  - regresion: el reciente cae mas de un 3% (margen para redondeos de disco y de conversion).
  - igual    : lo demas.
  - ESTANCADO si hay suficientes comparables y NINGUNO mejoro. Es un baremo estricto a
    proposito: un PROTEGER falso cuesta entrenos de verdad.

Fuente de datos: panel/data.json, que es donde viven las series ya unificadas (kg/lado -> totales,
alias de ejercicios resueltos). Si no esta o esta rancio devuelve None = "sin dato", y el gate se
comporta como siempre en vez de inventarse una respuesta.

OJO con las descargas: en una semana de deload las cargas BAJAN a proposito y esto lo vera como
estancamiento. Por eso gate.py sigue aceptando --stall explicito, que manda sobre esto.
"""
import datetime
import json
import os

TOLERANCIA_REGRESION = 0.97   # cae mas de un 3% -> regresion
DIAS_VENTANA = 14
MIN_COMPARABLES = 4
MAX_DIAS_RANCIO = 2           # si data.json no se regenera hace mas de esto, no opinamos
EXCLUIR = {'Core', 'Otros'}


def _ruta_datos():
    aqui = os.path.dirname(os.path.abspath(__file__))
    for _ in range(5):
        aqui = os.path.dirname(aqui)
        cand = os.path.join(aqui, 'panel', 'data.json')
        if os.path.exists(cand):
            return cand
    return None


def evaluar(dias=DIAS_VENTANA, min_comparables=MIN_COMPARABLES, ruta=None):
    """Devuelve dict con el veredicto, o None si no hay datos fiables."""
    ruta = ruta or _ruta_datos()
    if not ruta or not os.path.exists(ruta):
        return None
    try:
        with open(ruta) as f:
            d = json.load(f)
        corte = datetime.date.fromisoformat(d['corte'])
        generado = datetime.date.fromisoformat(d['generado'])
    except (ValueError, KeyError, json.JSONDecodeError):
        return None

    if (datetime.date.today() - generado).days > MAX_DIAS_RANCIO:
        return None   # el panel no se regenera: mejor "sin dato" que un dato viejo

    mejoran, regresan, iguales, sin_comparar = [], [], [], []
    for nombre, e in (d.get('ejercicios') or {}).items():
        if nombre in EXCLUIR:
            continue
        pts = []
        for p in e.get('puntos') or []:
            try:
                pts.append((datetime.date.fromisoformat(p['date']), float(p['v'])))
            except (ValueError, KeyError, TypeError):
                continue
        rec = [v for f, v in pts if (corte - f).days < dias]
        pre = [v for f, v in pts if dias <= (corte - f).days < dias * 2]
        if not rec or not pre:
            sin_comparar.append(nombre)
            continue
        mr, mp = max(rec), max(pre)
        item = {'ejercicio': nombre, 'reciente': mr, 'previo': mp}
        if mr > mp:
            mejoran.append(item)
        elif mr < mp * TOLERANCIA_REGRESION:
            regresan.append(item)
        else:
            iguales.append(item)

    comparables = len(mejoran) + len(regresan) + len(iguales)
    if comparables < min_comparables:
        return None

    estancado = len(mejoran) == 0
    return {
        'estancado': estancado,
        'comparables': comparables,
        'mejoran': sorted(mejoran, key=lambda x: -(x['reciente'] - x['previo'])),
        'regresan': sorted(regresan, key=lambda x: x['reciente'] - x['previo']),
        'iguales': iguales,
        'sin_comparar': sorted(sin_comparar),
        'ventana_dias': dias,
        'corte': corte.isoformat(),
        'resumen': (f"{len(mejoran)} suben, {len(iguales)} igual, {len(regresan)} bajan "
                    f"(de {comparables} comparables en {dias} d)"),
    }


def main():
    import argparse
    ap = argparse.ArgumentParser(description='Puerta C: estancamiento de cargas')
    ap.add_argument('--dias', type=int, default=DIAS_VENTANA)
    ap.add_argument('--detalle', action='store_true', help='Lista ejercicio a ejercicio')
    args = ap.parse_args()

    r = evaluar(dias=args.dias)
    if r is None:
        print('sin dato: no hay series suficientes o panel/data.json falta / esta rancio')
        print('  -> el gate seguira tratando la Puerta C como desconocida (no la abre)')
        return
    print(('ESTANCADAS' if r['estancado'] else 'SIN ESTANCAR') + f"  ({r['resumen']})")
    if args.detalle:
        for etq, lista in (('suben', r['mejoran']), ('bajan', r['regresan']), ('igual', r['iguales'])):
            for x in lista:
                print(f"  {etq:6s} {x['ejercicio']:32s} {x['previo']:>7} -> {x['reciente']}")
        if r['sin_comparar']:
            print('  sin comparar (falta dato en una de las dos ventanas): '
                  + ', '.join(r['sin_comparar']))
    if not r['estancado'] and r['mejoran']:
        m = r['mejoran'][0]
        print(f"  lo que mas sube: {m['ejercicio']} {m['previo']} -> {m['reciente']}")


if __name__ == '__main__':
    main()
