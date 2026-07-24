#!/usr/bin/env python3
"""Auto-auditoria de los datos del agente de fitness.

Por que existe: un PR batido puede pasar MESES sin llegar a prs.csv (el CSV sigue con la marca
vieja) sin que nadie se entere hasta que alguien mira a mano. El bot es buen coach y mal
archivero; esto le da los ojos que le faltan sobre sus propios datos.

Ademas lleva la ANTIGUEDAD de cada problema en data/auditoria_estado.json, para que un critico
no pueda repetirse igual semana tras semana hasta volverse ruido:
    < 7 dias  -> mencionar
    7-21      -> insistir, con el coste concreto de no tenerlo
    > 21      -> declararlo BLOQUEANTE: se dice con su coste en el mensaje del domingo
                 (con un plan de carrera las fases van por calendario: no frena el cambio de fase)

No reimplementa los calculos: lee panel/data.json, que ya cruza diarios, CSVs y series
unificadas en cada regeneracion. Si ese fichero falta o esta rancio, lo dice y no opina.

Uso:
    auditar.py               # informe legible
    auditar.py --json        # para encadenar
    auditar.py --no-guardar  # no actualiza la antiguedad (para pruebas)
"""
import argparse
import datetime
import json
import os

NIVEL_ORDEN = {'crit': 0, 'warn': 1, 'info': 2}
MAX_DIAS_RANCIO = 2


def _raiz():
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        d = os.path.dirname(d)
        if os.path.isdir(os.path.join(d, 'data')) and os.path.exists(os.path.join(d, 'SOUL.md')):
            return d
    return None


RAIZ = _raiz()
DATOS = os.path.join(RAIZ, 'panel', 'data.json') if RAIZ else None
ESTADO = os.path.join(RAIZ, 'data', 'auditoria_estado.json') if RAIZ else None


def _fecha(s):
    try:
        return datetime.date.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def hallazgos(d, hoy):
    """Lista de problemas detectados. Cada uno con id estable para poder seguir su edad."""
    out = []
    A = d.get('auditoria') or {}

    if (A.get('cintura_n') or 0) == 0:
        out.append({'id': 'cintura-sin-datos', 'sev': 'crit',
                    'titulo': 'El KPI nº 1 (cintura) no tiene ni un dato',
                    'detalle': 'data/medidas.csv solo tiene la cabecera.',
                    'coste': 'los gates de bloque se estan decidiendo sin su metrica principal',
                    'arreglo': 'pedirla en el pesaje del viernes y escribirla en data/medidas.csv'})

    prs = d.get('prs_sin_registrar') or []
    if prs:
        det = '; '.join(f"{p['ejercicio']} lleva en {p['valor']} desde {p['date']} "
                        f"y prs.csv dice {p['previo_csv']}" for p in prs[:4])
        out.append({'id': 'prs-desfasados', 'sev': 'warn',
                    'titulo': f'prs.csv va por detras de la realidad ({len(prs)})',
                    'detalle': det,
                    'coste': 'el informe mensual bebe de ese CSV y sale con marcas falsas',
                    'arreglo': 'anadir la fila que falte a data/prs.csv'})

    # Viernes EN CASA (build_data marca 'fuera' los de viaje segun data/ausencias.json).
    # Solo cuenta que falte el PESO: es lo que se compara con la curva guia. Un viernes suelto
    # en un mes no es un problema de datos; dos si.
    viernes = A.get('viernes') or []
    en_casa = [v for v in viernes if v.get('estado') != 'fuera']
    malos = [v for v in en_casa if v.get('estado') == 'falta']
    if len(malos) >= 2:
        out.append({'id': 'pesaje-incompleto', 'sev': 'warn',
                    'titulo': f'{len(malos)} de los ultimos {len(en_casa)} viernes en casa sin pesaje',
                    'detalle': ' · '.join(f"{v['fecha']} {v['estado']}" for v in viernes),
                    'coste': 'sin el peso del viernes no se puede comparar con la curva guia del plan',
                    'arreglo': 'reclamarlo en el check-in del viernes si a las 22:30 no esta'})

    cint = _fecha(A.get('cintura_ultima'))
    if cint and (hoy - cint).days > 21:
        out.append({'id': 'cintura-rancia', 'sev': 'warn',
                    'titulo': f'La cintura lleva {(hoy - cint).days} dias sin medirse',
                    'detalle': f'ultimo dato: {cint.isoformat()} (data/medidas.csv).',
                    'coste': 'es el KPI n.º 1: sin ella el peso no distingue grasa de agua o musculo',
                    'arreglo': 'pedirla con el pesaje del viernes'})

    dups = A.get('recu_dup_fechas') or []
    if dups:
        out.append({'id': 'recu-duplicados', 'sev': 'warn',
                    'titulo': f'recuperacion.csv con {len(dups)} fecha(s) duplicada(s)',
                    'detalle': ', '.join(dups),
                    'coste': 'un dia repetido descuadra las medias del gate',
                    'arreglo': 'python3 skills/gate-recuperacion/scripts/registrar.py --limpiar'})

    falta_fc = A.get('fc_ausente_14d')
    if falta_fc is not None and falta_fc >= 7:
        out.append({'id': 'recu-fc-ausente', 'sev': 'warn',
                    'titulo': f'Falta la FC en reposo en {falta_fc} de los ultimos 14 dias',
                    'detalle': 'probablemente noches sin reloj.',
                    'coste': 'la Puerta A del gate decide con menos de la mitad de los dias',
                    'arreglo': 'preguntarle al usuario si duerme con el reloj puesto'})

    g = d.get('gate') or {}
    C = next((p for p in (g.get('puertas_det') or []) if p['label'] == 'Cargas'), None)
    if C and not C.get('hay_datos'):
        out.append({'id': 'gate-puerta-c-ciega', 'sev': 'info',
                    'titulo': 'La Puerta C (cargas) no tiene datos para opinar',
                    'detalle': C.get('valor', ''),
                    'coste': 'el gate decide con 2 puertas de 3',
                    'arreglo': 'comprobar que el panel se regenera y que hay series en dos ventanas'})

    crons = d.get('crons')
    if crons is None:
        out.append({'id': 'crons-sin-verificar', 'sev': 'info',
                    'titulo': 'No se pudo consultar el estado de los crons',
                    'detalle': 'el gateway de OpenClaw no respondio al generar el panel.',
                    'coste': 'nadie esta vigilando si mis propios crons corren',
                    'arreglo': 'openclaw cron list'})
    else:
        nunca = [c for c in crons if c.get('activo') and c.get('estado') == 'nunca']
        fallo = [c for c in crons if c.get('activo') and c.get('estado') not in ('ok', 'nunca', None)]
        off = [c for c in crons if not c.get('activo')]
        if nunca:
            out.append({'id': 'cron-nunca-ejecutado', 'sev': 'crit',
                        'titulo': f'{len(nunca)} cron(es) sin ejecutarse NUNCA',
                        'detalle': ', '.join(f"{c['nombre']} ({c['cuando']})" for c in nunca),
                        'coste': 'un cron no probado no esta probado: puede fallar el dia que toque',
                        'arreglo': 'lanzarlo a mano con openclaw cron run (ojo si reescribe ficheros)'})
        if fallo:
            out.append({'id': 'cron-fallando', 'sev': 'crit',
                        'titulo': f'{len(fallo)} cron(es) con la ultima ejecucion en fallo',
                        'detalle': ', '.join(f"{c['nombre']} -> {c['estado']}" for c in fallo),
                        'coste': 'lo que hiciera ese cron no se esta haciendo',
                        'arreglo': 'openclaw cron runs <id> para ver por que'})
        if off:
            out.append({'id': 'cron-deshabilitado', 'sev': 'info',
                        'titulo': f'{len(off)} cron(es) deshabilitado(s)',
                        'detalle': ', '.join(c['nombre'] for c in off),
                        'coste': 'puede ser a proposito; conviene saberlo',
                        'arreglo': 'openclaw cron enable <id> si no era a proposito'})

    gen = _fecha(d.get('generado'))
    if gen and (hoy - gen).days > MAX_DIAS_RANCIO:
        out.append({'id': 'panel-rancio', 'sev': 'crit',
                    'titulo': f'El panel no se regenera desde hace {(hoy - gen).days} dias',
                    'detalle': f'ultimo build: {d.get("generado")}.',
                    'coste': 'todo lo que digo de los datos podria estar viejo, incluido esto',
                    'arreglo': 'systemctl --user status fitness-panel.timer'})

    out.sort(key=lambda h: NIVEL_ORDEN.get(h['sev'], 9))
    return out


def con_edad(items, hoy, guardar=True):
    """Anota desde cuando esta abierto cada hallazgo y su nivel de escalado."""
    estado = {}
    if ESTADO and os.path.exists(ESTADO):
        try:
            with open(ESTADO) as f:
                estado = json.load(f)
        except json.JSONDecodeError:
            estado = {}

    vivos = set()
    for h in items:
        vivos.add(h['id'])
        prev = estado.get(h['id'])
        desde = _fecha(prev.get('desde')) if prev else None
        if desde is None:
            desde = hoy
        h['desde'] = desde.isoformat()
        h['dias_abierto'] = (hoy - desde).days
        h['escalado'] = ('bloqueante' if h['dias_abierto'] > 21
                         else 'insistir' if h['dias_abierto'] >= 7 else 'nuevo')
        estado[h['id']] = {'desde': desde.isoformat(), 'visto': hoy.isoformat(),
                           'sev': h['sev'], 'titulo': h['titulo']}

    resueltos = [k for k in estado if k not in vivos]
    for k in resueltos:
        estado.pop(k)

    if guardar and ESTADO:
        with open(ESTADO, 'w') as f:
            json.dump(estado, f, ensure_ascii=False, indent=2, sort_keys=True)
    return items, resueltos


def main():
    ap = argparse.ArgumentParser(description='Auto-auditoria de los datos del bot')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--no-guardar', action='store_true', help='no actualiza la antiguedad')
    args = ap.parse_args()

    if not DATOS or not os.path.exists(DATOS):
        print('sin datos: no encuentro panel/data.json. No audito a ciegas.')
        return 1
    with open(DATOS) as f:
        d = json.load(f)

    hoy = datetime.date.today()
    items, resueltos = hallazgos(d, hoy), None
    items, resueltos = con_edad(items, hoy, guardar=not args.no_guardar)

    if args.json:
        print(json.dumps({'hallazgos': items, 'resueltos': resueltos,
                          'corte': d.get('corte')}, ensure_ascii=False, indent=2))
        return 0

    ETIQ = {'crit': 'CRITICO', 'warn': 'AVISO', 'info': 'MENOR'}
    ESC = {'nuevo': '', 'insistir': '  [INSISTIR]', 'bloqueante': '  [BLOQUEANTE]'}
    if not items:
        print(f'Todo en orden. Datos hasta {d.get("corte")}.')
    for h in items:
        edad = 'detectado hoy' if h['dias_abierto'] == 0 else f"abierto desde hace {h['dias_abierto']} d"
        print(f"[{ETIQ[h['sev']]}] {h['titulo']}{ESC[h['escalado']]}")
        print(f"    {h['detalle']}")
        print(f"    cuesta : {h['coste']}")
        print(f"    arreglo: {h['arreglo']}")
        print(f"    ({edad}, desde {h['desde']})")
    if resueltos:
        print('\nResueltos desde la ultima auditoria: ' + ', '.join(sorted(resueltos)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
