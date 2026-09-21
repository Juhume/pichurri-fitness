#!/usr/bin/env python3
"""Fusiona los extractos de los diarios del agente + CSVs de data/ → data.json para el panel.

FITNESS_DIR apunta al workspace del agente (por defecto, la carpeta padre de panel/).
Lo personal (fechas, zonas de pulso, título, ruta de «Curiosos»…) sale de config.json:
ver config.example.json y la tabla «Configuration» del README.
"""
import json, glob, csv, re, datetime, collections, statistics, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
FIT = os.environ.get('FITNESS_DIR', os.path.dirname(BASE))
sys.path.insert(0, FIT)
import fitness_config  # noqa: E402
CFG = fitness_config.cargar(FIT)
def cfg(*ruta, defecto=None):
    return fitness_config.valor(CFG, *ruta, defecto=defecto)

# ---------- 1. Cargar y fusionar extractos ----------
days = {}
for f in sorted(glob.glob(os.path.join(BASE, 'extract_0*.json'))):
    for d in json.load(open(f)):
        date = d['date']
        if date in days:
            prev = days[date]
            prev['sessions'] = (prev.get('sessions') or []) + (d.get('sessions') or [])
            for k in ('molestias', 'eventos'):
                if d.get(k):
                    prev[k] = (prev.get(k) or []) + d[k]
            for k in ('peso_kg', 'week_tracking', 'nutricion'):
                if d.get(k) and not prev.get(k):
                    prev[k] = d[k]
        else:
            days[date] = d

# Días nuevos desde data/sesiones.jsonl (lo escribe el bot en cada sesión). Si hay extractos de
# diarios antiguos, solo se usan fechas posteriores al último extracto para no duplicar.
last_extract = max(days) if days else ''
jsonl_path = os.path.join(FIT, 'data/sesiones.jsonl')
_runs_vistos = set()
if os.path.exists(jsonl_path):
    for line in open(jsonl_path):
        line = line.strip()
        if not line: continue
        try: s = json.loads(line)
        except json.JSONDecodeError: continue
        date = s.get('date')
        if not date or date <= last_extract: continue
        # la misma carrera apuntada dos veces (p. ej. como "Outdoor Run" y como "Zona 2", misma
        # fecha, km y minutos) inflaría la semana: se cuenta una
        _r = s.get('running') or {}
        if s.get('kind') == 'running' and _r.get('km') is not None:
            _k = (date, _r.get('km'), _r.get('min'))
            if _k in _runs_vistos: continue
            _runs_vistos.add(_k)
        days.setdefault(date, {'date': date, 'day_summary': 'sesiones.jsonl', 'sessions': []})
        days[date].setdefault('sessions', []).append({
            'kind': s.get('kind', 'gym'), 'name': s.get('name', 'desconocido'),
            'status': s.get('status', 'completada'), 'exercises': s.get('exercises') or [],
            'running': s.get('running'), 'notas': s.get('notas') or ''})

# Reasignar sesiones con session_date explícita
moved = []
for date, d in list(days.items()):
    keep = []
    for s in d.get('sessions') or []:
        sd = s.pop('session_date', None)
        if sd and sd != date:
            moved.append((sd, s))
        else:
            keep.append(s)
    d['sessions'] = keep
for sd, s in moved:
    days.setdefault(sd, {'date': sd, 'day_summary': '', 'sessions': []})
    days[sd].setdefault('sessions', []).append(s)

# Reconciliar prescritas vs completadas del mismo día/kind
for d in days.values():
    ss = d.get('sessions') or []
    done_kinds = {(s.get('kind'), s.get('name')) for s in ss if s.get('status') in ('completada', 'parcial')}
    done_kind_only = {s.get('kind') for s in ss if s.get('status') in ('completada', 'parcial')}
    d['sessions'] = [s for s in ss if not (
        s.get('status') == 'prescrita_sin_confirmar' and s.get('kind') in done_kind_only)]

# ---------- 2. Alias de ejercicios ----------
def norm(s):
    s = s.lower().strip()
    for a, b in [('á','a'),('é','e'),('í','i'),('ó','o'),('ú','u'),('ü','u'),('ñ','__enye__'),('°','')]:
        s = s.replace(a, b)
    return s.replace('__enye__','ñ')

ALIAS = {}
def reg(canon, *names):
    for n in names: ALIAS[norm(n)] = canon

reg('Sentadilla (barra)', 'sentadilla', 'sentadilla barra', 'sentadilla con barra')
reg('Prensa', 'prensa')
reg('Peso muerto', 'peso muerto', 'peso muerto convencional')
reg('Hip thrust', 'hip thrust')
reg('Buenos días', 'buenos días', 'buenos dias', 'buenos dias barra', 'buenos días con barra', 'buenos dias con barra')
reg('Búlgara', 'sentadilla bulgara', 'búlgara', 'sentadilla búlgara', 'sentadilla bulgara con mancuernas', 'bulgara')
reg('Extensiones de cuádriceps', 'extensiones cuadriceps', 'extensiones cuádriceps', 'extensión de cuádriceps',
    'extensión cuádriceps', 'extensiones de cuadriceps', 'extensiones', 'extension de cuadriceps', 'extension cuadriceps')
reg('Curl isquios (máquina)', 'curl isquios', 'curl isquios maquina', 'maquina isquios')
reg('Curl isquios monopodal', 'curl isquios monopodal', 'isquios monopodal')
reg('Gemelos de pie (máquina)', 'gemelos', 'gemelos maquina', 'gemelos en máquina', 'gemelos máquina',
    'maquina gemelos', 'gemelos de pie', 'gemelos maquina (de pie)', 'gemelos en maquina', 'gemelos sentado')
reg('Gemelos en prensa', 'gemelos en prensa', 'gemelos prensa')
reg('Dominadas', 'dominadas')
reg('Fondos en paralelas', 'fondos', 'fondos en paralelas', 'fondos (o alternativa)')
reg('Press militar mancuernas', 'press militar mancuernas', 'press hombro mancuernas')
reg('Press vertical en máquina', 'press vertical en maquina', 'press militar en maquina')
reg('Press Arnold', 'press arnold')
reg('Press inclinado mancuernas', 'press inclinado mancuernas', 'press inclinado con mancuernas', 'press inclinado')
reg('Press inclinado máquina (discos)', 'press inclinado en máquina cargada a discos')
reg('Press francés', 'press frances diamante', 'press francés', 'press frances')
reg('Tríceps en polea', 'polea triceps', 'tríceps polea', 'triceps en polea',
    'tríceps en polea', 'triceps polea', 'tríceps', 'extensión de tríceps', 'extension de triceps')
# "extensión tríceps cable" a secas se trata como la versión sobre la cabeza
reg('Tríceps sobre cabeza (polea)', 'extensión tríceps oh cable', 'extensión de tríceps sobre cabeza en polea',
    'extension triceps sobre cabeza (cable)', 'triceps sobre cabeza en polea',
    'extension de triceps sobre cabeza en polea', 'extension triceps cable')
reg('Curl bíceps', 'curl biceps mancuernas', 'curl', 'curl bíceps inclinado', 'curl inclinado',
    'curl inclinado banco 45', 'curl inclinado banco 45°', 'curl inclinado banco', 'curl biceps inclinado')
reg('Jalón al pecho (polea)', 'jalón al pecho', 'jalon al pecho ancho', 'jalon al pecho agarre ancho', 'jalón',
    'jalon', 'remo polea alta', 'polea alta divergente')
reg('Jalón máquina (discos)', 'jalon en maquina con discos por lado')
reg('Remo cable sentado', 'remo cable sentado', 'remo cable', 'remos', 'remo maquina (diverging seated row)')
reg('Remo mancuerna', 'remo mancuerna', 'remo mancuerna unilateral', 'remo mancuerna (banco)')
reg('Face pull', 'face pull', 'face pulls', 'face pulls polea', 'face pull en polea', 'face pulls (polea)')
reg('Elevaciones laterales', 'elevaciones laterales', 'elevaciones laterales (polea)', 'elevaciones laterales polea',
    'laterales', 'elevaciones')
reg('Pájaros', 'pajaros mancuernas', 'pájaros', 'pájaros mancuernas', 'pajaros con mancuernas', 'pajaros')
reg('Core', 'plancha abdominal', 'plancha', 'planchas', 'core', 'elevaciones de piernas', 'elevaciones piernas',
    'elevaciones piernas colgado', 'elevaciones de pierna', 'elevaciones de piernas / core')
reg('Otros', 'sentadilla goblet')

# Convención de unidad por canónico: cómo llevar cada dato a UNA escala comparable
CONV = {
    'Sentadilla (barra)':   ('barra',  'kg totales (barra incluida)'),
    'Peso muerto':          ('barra',  'kg totales (barra incluida)'),
    'Buenos días':          ('barra',  'kg totales (barra incluida)'),
    'Prensa':               ('porlado','kg totales (suma de ambos lados)'),
    'Gemelos en prensa':    ('porlado','kg totales (suma de ambos lados)'),
    'Hip thrust':           ('asis',   'kg (barra)'),
    'Búlgara':              ('mano',   'kg por mano'),
    'Press militar mancuernas': ('mano','kg por mano'),
    'Press Arnold':         ('mano',   'kg por mano'),
    'Press inclinado mancuernas': ('mano','kg por mano'),
    'Remo mancuerna':       ('mano',   'kg por mano'),
    'Pájaros':              ('mano',   'kg por mano'),
    'Curl bíceps':          ('mano',   'kg por mano'),
    'Press francés':        ('asis',   'kg (barra EZ)'),
    'Extensiones de cuádriceps': ('stack','kg (placas)'),
    'Curl isquios (máquina)':    ('stack','kg (placas)'),
    'Curl isquios monopodal':    ('stack','kg (placas)'),
    'Gemelos de pie (máquina)':  ('stack','kg (placas)'),
    'Jalón al pecho (polea)':    ('stack','kg (placas)'),
    'Remo cable sentado':        ('stack','kg (placas)'),
    'Face pull':                 ('stack','kg (placas — ojo: la polea cambia según el día)'),
    'Elevaciones laterales':     ('stack','kg (polea/mancuerna según el día)'),
    'Tríceps en polea':          ('stack','kg (placas)'),
    'Tríceps sobre cabeza (polea)': ('stack','kg (placas)'),
    'Press vertical en máquina': ('porlado','kg totales (suma de ambos lados)'),
    'Press inclinado máquina (discos)': ('porlado','kg totales (suma de ambos lados)'),
    'Jalón máquina (discos)':    ('porlado','kg totales (suma de ambos lados)'),
    'Dominadas':            ('reps',  'repeticiones totales'),
    'Fondos en paralelas':  ('reps',  'repeticiones totales'),
    'Core':                 ('reps',  ''),
}
GRUPO = {
    'Sentadilla (barra)': 'pierna', 'Prensa': 'pierna', 'Extensiones de cuádriceps': 'pierna',
    'Búlgara': 'pierna', 'Peso muerto': 'pierna', 'Hip thrust': 'pierna', 'Buenos días': 'pierna',
    'Curl isquios (máquina)': 'pierna', 'Curl isquios monopodal': 'pierna',
    'Gemelos de pie (máquina)': 'pierna', 'Gemelos en prensa': 'pierna',
    'Press inclinado mancuernas': 'empuje', 'Press militar mancuernas': 'empuje', 'Press Arnold': 'empuje',
    'Press vertical en máquina': 'empuje', 'Press inclinado máquina (discos)': 'empuje',
    'Press francés': 'empuje', 'Tríceps en polea': 'empuje', 'Tríceps sobre cabeza (polea)': 'empuje',
    'Fondos en paralelas': 'empuje', 'Elevaciones laterales': 'empuje',
    'Dominadas': 'tirón', 'Jalón al pecho (polea)': 'tirón', 'Jalón máquina (discos)': 'tirón',
    'Remo cable sentado': 'tirón', 'Remo mancuerna': 'tirón', 'Face pull': 'tirón',
    'Pájaros': 'tirón', 'Curl bíceps': 'tirón', 'Core': 'core', 'Otros': 'otros',
}

def parse_reps_total(sets_reps):
    if not sets_reps: return None
    s = str(sets_reps).lower().replace('×','x')
    if 's' in s and 'x' in s and re.search(r'x\s*\d+\s*s', s): return None  # 3x45s = tiempo
    total = 0; found = False
    for m in re.finditer(r'(\d+)\s*x\s*(\d+)(?:-\d+)?', s):
        total += int(m.group(1)) * int(m.group(2)); found = True
    return total if found else None

# Correcciones puntuales de registros antiguos (config.json → correcciones), verificadas contra el
# diario original: un ejercicio apuntado con otro nombre o con la unidad equivocada. Vacías por defecto.
RECLASS = {(c['fecha'], c['ejercicio']): c['a'] for c in cfg('correcciones', 'reclasificar', defecto=[])}
UNIT_PATCH = {(c['fecha'], c['ejercicio']): c['unidad'] for c in cfg('correcciones', 'unidades', defecto=[])}

def to_scale(canon, weights, unit, top):
    """→ (valor_normalizado, convertido:boolean)"""
    kind = CONV.get(canon, ('asis', 'kg'))[0]
    vals = [w for w in (weights or []) if isinstance(w, (int, float))]
    v = max(vals) if vals else (top if isinstance(top, (int, float)) else None)
    if v is None: return None, False
    u = (unit or 'kg').lower()
    if kind == 'barra':
        if 'lado' in u: return v * 2 + 20, True
        return v, False
    if kind == 'porlado':
        if 'lado' in u: return v * 2, True
        return v, False
    return v, False  # mano / stack / asis: tal cual

# kilos movidos en una serie de ejercicios (para los datos curiosos, no para el gate): peso real
# de cada serie × repeticiones. Barra por lado → 2×lado + 20; prensa por lado → 2×lado; mancuernas
# por mano → las dos; máquinas y poleas, la placa. Si no se sabe cuántas repeticiones, no cuenta.
def volumen_ejercicio(canon, weights, unit, sets_reps):
    kind = CONV.get(canon, ('asis', 'kg'))[0]
    u = (unit or 'kg').lower()
    if kind == 'reps' or u == 'bw':
        return 0.0
    m = re.search(r'(\d+)\s*x\s*(\d+)', str(sets_reps or '').lower().replace('×', 'x'))
    ws = [w for w in (weights or []) if isinstance(w, (int, float))]
    if not m or not ws:
        return 0.0
    series, reps = int(m.group(1)), int(m.group(2))
    if len(ws) == 1:
        ws = ws * series
    def real(w):
        if kind == 'barra' and 'lado' in u: return 2 * w + 20
        if kind == 'porlado' and 'lado' in u: return 2 * w
        if 'mano' in u: return 2 * w
        return w
    return float(sum(real(w) * reps for w in ws[:series]))

volumen_gym = collections.defaultdict(float)  # fecha -> kg movidos

# ---------- 3. Recorrer sesiones ----------
ex_series = collections.defaultdict(list)   # canon -> puntos
calendar = {}                                # date -> [{kind,name}]
sessions_flat = []
molestias = []
eventos = []
week_tracking_claims = {}

for date in sorted(days):
    d = days[date]
    if d.get('molestias'):
        seen = set()
        for m in d['molestias']:
            if m[:60] not in seen:
                molestias.append({'date': date, 'texto': m}); seen.add(m[:60])
    if d.get('eventos'):
        for e in d['eventos']: eventos.append({'date': date, 'texto': e})
    if d.get('week_tracking'): week_tracking_claims[date] = d['week_tracking']
    for s in d.get('sessions') or []:
        st = s.get('status')
        if st == 'prescrita_sin_confirmar': continue
        kind = s.get('kind'); name = s.get('name') or 'desconocido'
        # las caminatas son NEAT, no sesiones: fuera de las stats
        if kind == 'otro' and 'caminata' in name.lower(): continue
        # los Outdoor Walk de Apple Health a veces llegan como kind 'running': tampoco son sesiones
        # (inflarían el conteo de salidas y los km semanales de la regla del 10 %)
        if 'walk' in name.lower() or 'caminata' in name.lower(): continue
        if kind == 'running' and name == 'desconocido':
            tipo = ((s.get('running') or {}).get('tipo') or '').lower()
            name = {'zona2': 'Zona 2', 'intervalos': 'Intervalos', 'sprint': 'Sprint',
                    'threshold': 'Threshold'}.get(tipo, 'Rodaje')
        calendar.setdefault(date, []).append({'kind': kind, 'name': name})
        run = s.get('running') or None
        nex = 0
        for e in s.get('exercises') or []:
            canon = ALIAS.get(norm(e.get('name', '')))
            if canon is None: canon = 'Otros'
            canon = RECLASS.get((date, canon), canon)
            nex += 1
            _unit = UNIT_PATCH.get((date, canon), e.get('weight_unit'))
            volumen_gym[date] += volumen_ejercicio(canon, e.get('weights'), _unit, e.get('sets_reps'))
            val, convd = to_scale(canon, e.get('weights'), _unit, e.get('top_weight'))
            reps = parse_reps_total(e.get('sets_reps'))
            if CONV.get(canon, ('',))[0] == 'reps':
                val = reps; convd = False
            if val is not None:
                ex_series[canon].append({
                    'date': date, 'v': round(val, 2), 'raw': e.get('weights') or [],
                    'unit': e.get('weight_unit'), 'sets': e.get('sets_reps'), 'conv': convd,
                    'pr_texto': bool(e.get('is_pr')), 'note': e.get('note') or ''})
        sessions_flat.append({'date': date, 'kind': kind, 'name': name, 'status': st,
                              'n_ej': nex, 'running': run, 'notas': s.get('notas') or ''})

# dedup: mismo día + mismo canon → conservar el mayor
for canon, pts in ex_series.items():
    bydate = {}
    for p in pts:
        k = p['date']
        if k not in bydate or (p['v'] or 0) > (bydate[k]['v'] or 0): bydate[k] = p
    ex_series[canon] = [bydate[k] for k in sorted(bydate)]

# PRs computados (máximo histórico batido)
for canon, pts in ex_series.items():
    mx = None
    for p in pts:
        p['pr_comp'] = mx is not None and p['v'] > mx or (mx is None and False)
        mx = p['v'] if mx is None or p['v'] > mx else mx

# ---------- 4. CSVs ----------
def read_csv(path):
    """Filas del CSV, o [] si aún no existe (un workspace recién creado no tiene datos)."""
    if not os.path.exists(path): return []
    with open(path, newline='') as fh: return list(csv.DictReader(fh))

mediciones = read_csv(os.path.join(FIT, 'data/mediciones.csv'))
prs_csv = read_csv(os.path.join(FIT, 'data/prs.csv'))
recu_raw = read_csv(os.path.join(FIT, 'data/recuperacion.csv'))

recu = {}
recu_dups = []
for r in recu_raw:
    dte = r['fecha']
    fc = float(r['fc_reposo']) if r['fc_reposo'] else None
    sh = float(r['sueno_h']) if r['sueno_h'] else None
    if dte in recu:
        recu_dups.append(dte)
        prev = recu[dte]
        prev['fc'] = prev['fc'] or fc
        # duplicado de sueño: gana el MAYOR (los envíos de la tarde de Health Auto Export traen
        # la noche recortada a su ventana de export; la cifra grande es la noche completa, la
        # pequeña un fragmento — no una corrección). Misma regla que gate.py — si divergen, el
        # bot y el panel dirían cosas distintas del mismo día.
        if sh and prev['sueno'] and abs(sh - prev['sueno']) > 0.01:
            prev['sueno'] = max(prev['sueno'], sh); prev['conflicto'] = True
        elif sh and not prev['sueno']:
            prev['sueno'] = sh
    else:
        recu[dte] = {'date': dte, 'fc': fc, 'sueno': sh, 'conflicto': False}
recu_list = [recu[k] for k in sorted(recu)]

def rolling(vals, dates, n=7):
    out = []
    for i in range(len(vals)):
        window = [v for v in vals[max(0, i - n + 1):i + 1] if v is not None]
        out.append(round(statistics.mean(window), 2) if len(window) >= 3 else None)
    return out

fcs = [r['fc'] for r in recu_list]; suenos = [r['sueno'] for r in recu_list]
fc_roll = rolling(fcs, None); sueno_roll = rolling(suenos, None)
for r, a, b in zip(recu_list, fc_roll, sueno_roll):
    r['fc7'] = a; r['sueno7'] = b

# ---------- inicio y corte real de los datos ----------
# Única fuente de verdad de "desde dónde" y "hasta dónde llegan los datos". Ninguna fecha escrita
# a mano: un panel que se regenera cada hora pero mide contra una fecha fija miente en silencio.
HOY = datetime.date.today().isoformat()
_primeros = [min(days) if days else '', min(calendar) if calendar else '',
             min((m['fecha'] for m in mediciones if m.get('fecha')), default=''),
             min((r['date'] for r in recu_list if r.get('date')), default='')]
INICIO = cfg('historial', 'inicio') or min([p for p in _primeros if p] or [HOY])
_ultimos = [max(days) if days else '', max(calendar) if calendar else '',
            max((m['fecha'] for m in mediciones if m.get('fecha')), default=''),
            max((r['date'] for r in recu_list if r.get('date')), default='')]
# una errata con fecha futura no debe estirar los ejes ni inventar huecos
ULTIMO_DATO = min(max([u for u in _ultimos if u] + [INICIO]), HOY)

# ---------- fases del plan de carrera (opcional) ----------
# Salen de data/plan_carrera.json, la copia legible por máquina del plan de carrera (fases, escalera
# de la larga por semana, hitos), que también lee el bot. Si no hay plan de carrera, el fichero no
# existe y el panel esconde lo que depende de él. Las fases se calculan desde el calendario: si
# dependieran de que el bot las apuntara a mano, se quedarían atrás sin que nadie lo notara.
PLAN_CARRERA = None
try:
    with open(os.path.join(FIT, 'data/plan_carrera.json'), encoding='utf-8') as _f:
        PLAN_CARRERA = json.load(_f)
except (OSError, ValueError):
    pass
FASES_CARRERA = [{**f, 'diana': tuple(f['diana'])} for f in (PLAN_CARRERA or {}).get('fases', [])]

def fases_carrera_hasta(corte):
    """Fases ya empezadas; la en curso se corta en ``corte`` (hasta donde llegan los datos)."""
    out = []
    for f in FASES_CARRERA:
        if f['s'] > corte:
            break
        en_curso = f['e_plan'] >= corte
        out.append({'label': f['label'], 'corto': f.get('corto', ''), 's': f['s'],
                    'e': corte if en_curso else f['e_plan'],
                    'e_plan': f['e_plan'], 'tone': 'trabajo', 'detalle': f['detalle']})
    return out

# ---------- ausencias ----------
# Días en los que el usuario está fuera (viajes, vacaciones). Sin esto, una semana de vacaciones
# se pintaría igual que una semana en la que no apareció: discos vacíos y a la lista de incumplidas.
AUSENCIAS = []
try:
    with open(os.path.join(FIT, 'data/ausencias.json')) as _f:
        AUSENCIAS = json.load(_f).get('ausencias') or []
except (OSError, ValueError, json.JSONDecodeError):
    pass

def ausencia_en(desde_iso, hasta_iso):
    """Si el rango [desde, hasta] pisa una ausencia, devuelve esa ausencia."""
    for a in AUSENCIAS:
        if a['desde'] <= hasta_iso and a['hasta'] >= desde_iso:
            return a
    return None

def dias_ausente(desde_iso, hasta_iso):
    d0 = datetime.date.fromisoformat(desde_iso)
    d1 = datetime.date.fromisoformat(hasta_iso)
    n = 0
    for a in AUSENCIAS:
        a0 = max(d0, datetime.date.fromisoformat(a['desde']))
        a1 = min(d1, datetime.date.fromisoformat(a['hasta']))
        if a0 <= a1:
            n += (a1 - a0).days + 1
    return n

# ---------- 5. Semanas ISO y rachas ----------
def wk(datestr):
    y, w, _ = datetime.date.fromisoformat(datestr).isocalendar()
    return f'{y}-W{w:02d}'

weeks = collections.OrderedDict()
_d_ini = datetime.date.fromisoformat(INICIO)
d0 = _d_ini - datetime.timedelta(days=_d_ini.weekday()); d1 = datetime.date.fromisoformat(ULTIMO_DATO)
cur = d0
while cur <= d1:
    y, w, _ = cur.isocalendar()
    weeks[f'{y}-W{w:02d}'] = {'week': f'{y}-W{w:02d}', 'monday': cur.isoformat(), 'gym': 0, 'run': 0, 'otro': 0}
    cur += datetime.timedelta(days=7)
for s in sessions_flat:
    k = wk(s['date'])
    if k in weeks:
        if s['kind'] == 'gym': weeks[k]['gym'] += 1
        elif s['kind'] == 'running': weeks[k]['run'] += 1
        else: weeks[k]['otro'] += 1
weeks_list = list(weeks.values())

# Marca las semanas tocadas por una ausencia: no se juzgan con la diana semanal. Una semana de
# vacaciones no es una semana fallada, y contarla como tal solo sirve para hacer sentir mal.
def objetivos_semanales(lunes):
    """Diana del plan vigente para una semana que empieza en ``lunes``."""
    # Dentro de una fase del plan de carrera manda su diana (p. ej. en la específica el gym baja a 2
    # y el running sube a 4; en el taper el gym es 1 — está prescrito, no es incumplimiento). Fuera
    # de las fases, la diana general de config.json → objetivo_semanal.
    for f in FASES_CARRERA:
        if f['s'] <= lunes <= f['e_plan']:
            return f['diana']
    return int(cfg('objetivo_semanal', 'gym', defecto=3)), int(cfg('objetivo_semanal', 'running', defecto=3))

for w in weeks_list:
    dom = (datetime.date.fromisoformat(w['monday']) + datetime.timedelta(days=6)).isoformat()
    a = ausencia_en(w['monday'], dom)
    w['ausencia'] = a['corto'] if a else None
    w['dias_fuera'] = dias_ausente(w['monday'], dom)
    # una semana que aún no ha terminado NO se juzga: quedan días por delante
    w['en_curso'] = dom > ULTIMO_DATO
    g_min, r_min = objetivos_semanales(w['monday'])
    w['diana'] = f'{g_min}+{r_min}'
    w['ok'] = None if (a or w['en_curso']) else (w['gym'] >= g_min and w['run'] >= r_min)

ok_weeks = sum(1 for w in weeks_list if w['ok'])
# La serie fiable empieza cuando el registro pasa a ser completo (config.json → historial.fiable_desde,
# p. ej. el día en que los entrenos empezaron a llegar solos de Apple Health). Un ratio sobre TODO el
# histórico castigaría un fallo de registro como si fuera de entrenamiento.
FIABLE_DESDE = max(cfg('historial', 'fiable_desde') or INICIO, INICIO)
weeks_fiables = [w for w in weeks_list
                 if w['monday'] >= FIABLE_DESDE and w['ausencia'] is None and not w['en_curso']]
ok_fiables = sum(1 for w in weeks_fiables if w['ok'])
semanas_ausencia = sum(1 for w in weeks_list if w['ausencia'])

# huecos de registro (días sin archivo)
have = set(days.keys())
gaps = []
cur = datetime.date.fromisoformat(INICIO); run_start = None
while cur <= datetime.date.fromisoformat(ULTIMO_DATO):
    iso = cur.isoformat()
    if iso not in have:
        if run_start is None: run_start = iso
    else:
        if run_start:
            gaps.append({'desde': run_start, 'hasta': (cur - datetime.timedelta(days=1)).isoformat()})
            run_start = None
    cur += datetime.timedelta(days=1)
gap_days = sum((datetime.date.fromisoformat(g['hasta']) - datetime.date.fromisoformat(g['desde'])).days + 1 for g in gaps)

# racha de días consecutivos con sesión hecha
sdates = sorted({s['date'] for s in sessions_flat})
best = curlen = 0; prev = None
for ds in sdates:
    dd = datetime.date.fromisoformat(ds)
    curlen = curlen + 1 if prev and (dd - prev).days == 1 else 1
    best = max(best, curlen); prev = dd

# ---------- 6. Running ----------
runs = []
for s in sessions_flat:
    if s['kind'] != 'running' or not s['running']: continue
    r = s['running']
    # dos esquemas conviven: el del parser de diarios (ritmo_min_km/duracion_min) y el de
    # sesiones.jsonl (ritmo/min)
    ritmo = r.get('ritmo') or r.get('ritmo_min_km')
    ritmo_num = None
    if ritmo:
        m = re.match(r"(\d+)[:'](\d+)", str(ritmo))
        if m: ritmo_num = int(m.group(1)) + int(m.group(2)) / 60
    # temperatura: el bot la guarda como campo `temp`; en registros antiguos puede venir solo en las
    # notas («… 33,3 °C …»). Explica los ritmos
    _mt = re.search(r'(\d{1,2}(?:[.,]\d)?)\s*°\s*C', s.get('notas') or '')
    temp = r.get('temp') if r.get('temp') is not None else (float(_mt.group(1).replace(',', '.')) if _mt else None)
    fc = r.get('fc_media')
    # eficiencia aeróbica: metros recorridos por cada latido (velocidad / FC). Con el mismo
    # pulso, más metros = mejor base; junta ritmo y FC en un solo número comparable
    mpl = round((1000 / ritmo_num) / fc, 3) if ritmo_num and fc else None
    # hora de salida: las notas de Apple Health traen el tramo («… 18:38–19:32 …»)
    _mh = re.search(r'\b(\d{1,2}):(\d{2})\s*[-–]\s*\d{1,2}:\d{2}', s.get('notas') or '')
    hora = f'{int(_mh.group(1)):02d}:{_mh.group(2)}' if _mh else None
    runs.append({'date': s['date'], 'name': s['name'], 'km': r.get('km'), 'min': r.get('min') or r.get('duracion_min'),
                 'ritmo': ritmo, 'ritmo_num': round(ritmo_num, 2) if ritmo_num else None,
                 'fc': fc, 'tipo': (r.get('tipo') or s['name'] or '').lower(), 'temp': temp, 'mpl': mpl, 'hora': hora})
km_total = round(sum(r['km'] for r in runs if r['km']), 1)

# ---------- 7. PRs: csv + computados no registrados ----------
prs = []
for r in prs_csv:
    prs.append({'date': r['fecha'], 'ejercicio': r['ejercicio'], 'marca': r['marca'],
                'unidad': r['unidad'], 'nota': r['notas'], 'fuente': 'prs.csv'})
last_pr_date = max((p['date'] for p in prs), default=None)

PRMAP = {  # ejercicio en prs.csv -> (canon, valor comparable en la escala del panel)
    'jalón al pecho': 'Jalón al pecho (polea)', 'curl isquios': 'Curl isquios (máquina)',
    'gemelos de pie': 'Gemelos de pie (máquina)', 'press inclinado mancuerna': 'Press inclinado mancuernas',
    'sentadilla': 'Sentadilla (barra)', 'prensa': 'Prensa',
    'extensiones cuádriceps': 'Extensiones de cuádriceps', 'press francés': 'Press francés',
    'peso muerto': 'Peso muerto', 'remo mancuerna': 'Remo mancuerna',
    'remo cable sentado': 'Remo cable sentado', 'extensión tríceps cable': 'Tríceps sobre cabeza (polea)',
    'press arnold': 'Press Arnold', 'fondos en paralelas': 'Fondos en paralelas', 'dominadas': 'Dominadas',
}
csv_best = {}  # canon -> (mejor marca en el CSV, fecha de esa marca)
for r in prs_csv:
    canon = PRMAP.get(r['ejercicio'])
    if not canon: continue
    try: v = float(r['marca'])
    except ValueError: continue
    if canon not in csv_best or v > csv_best[canon][0]:
        csv_best[canon] = (v, r['fecha'])

prs_sin_registrar = []
for canon, pts in ex_series.items():
    if CONV.get(canon, ('',))[0] == 'reps': continue
    if canon not in csv_best: continue
    best_csv, best_csv_date = csv_best[canon]
    for p in pts:
        if p['date'] > best_csv_date and p['v'] > best_csv:
            prs_sin_registrar.append({'date': p['date'], 'ejercicio': canon, 'valor': p['v'],
                                      'unidad': CONV[canon][1], 'previo_csv': best_csv})
            break

# ---------- 8. Estadísticas globales ----------
n_gym = sum(1 for s in sessions_flat if s['kind'] == 'gym')
n_run = sum(1 for s in sessions_flat if s['kind'] == 'running')
n_ex_reg = sum(len(v) for v in ex_series.values())
dom_total = sum(p['v'] for p in ex_series.get('Dominadas', []) if p['v'])
weekday_count = collections.Counter(datetime.date.fromisoformat(s['date']).weekday() for s in sessions_flat)

# peso: tendencia últimas 4 semanas (casa)
casa = [m for m in mediciones if m['fuente'] == 'casa' and m['peso_kg']]
peso_actual = float(casa[-1]['peso_kg']) if casa else None
peso_prev = float(casa[-3]['peso_kg']) if len(casa) >= 3 else None

# ---------- gate de recuperación ----------
# NO se reimplementa aquí: se delega en el script determinista del bot, que es el único sitio
# donde viven los umbrales (FC >= media14+5 las 3 últimas · sueño 4d < 6,5 h · cargas estancadas).
# Antes el veredicto entero ('VIGILAR', '1 de 3', 'dormir > apretar', el motivo) estaba escrito
# a mano aquí: el semáforo habría dicho lo mismo para siempre, con los datos que fuera.
sys.path.insert(0, os.path.join(FIT, 'skills', 'gate-recuperacion', 'scripts'))
import gate as gate_skill

_MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
def _fes(s):
    """'2026-09-10' → '10 sep' (las fechas que ve el usuario, en su idioma)."""
    try:
        d = datetime.date.fromisoformat(s)
        return f'{d.day} {_MES[d.month - 1]}'
    except (TypeError, ValueError):
        return s or ''

def _num(x, dec=2):
    return f'{x:.{dec}f}'.rstrip('0').rstrip('.').replace('.', ',') if x is not None else '—'

gv = gate_skill.evaluar()          # None si no hay datos suficientes
NIVEL_DE = {'NORMAL': 'ok', 'VIGILAR': 'vigilar', 'PROTEGER': 'alerta'}

if gv is None:
    gate = {'fc_media14': None, 'fc_n': 0, 'fc_ult3': [], 'sueno_media4': None,
            'nivel': 'vigilar', 'veredicto': 'SIN DATOS', 'flags': 0, 'puertas': 'sin datos',
            'accion': 'Faltan días de recuperación: apunta sueño y FC en reposo.',
            'motivo': 'No hay suficientes días registrados para evaluar las puertas',
            'puertas_det': []}
else:
    A, B, C = gv['A'], gv['B'], gv['C']
    D = gv.get('D', {'crit': False, 'conocido': False, 'media2': None})
    abiertas = [p for p, o in (('el sueño', B['crit']), ('la FC en reposo', A['crit']),
                               ('las cargas', C['crit']), ('la energía', D['crit'])) if o]
    # frase completa y autoexplicativa: "1 de 4" a secas no dice de qué habla
    if not abiertas:
        motivo = 'Las 4 puertas de fatiga, cerradas'
    elif len(abiertas) == 1:
        motivo = f'1 de las 4 puertas de fatiga abierta: {abiertas[0]}'
    else:
        motivo = (f'{len(abiertas)} de las 4 puertas de fatiga abiertas: '
                  + ', '.join(abiertas[:-1]) + ' y ' + abiertas[-1])
    gate = {
        'fc_media14': A['media14'], 'fc_n': A['n14'], 'fc_ult3': A['ult3'],
        'sueno_media4': B['media4'], 'sueno_umbral': B['umbral'],
        'nivel': NIVEL_DE[gv['verdict']], 'veredicto': gv['verdict'], 'flags': gv['flags'],
        'puertas': f"{gv['flags']} de 4",
        'accion': gv['accion'],
        'motivo': motivo,
        # una fila por puerta, con su regla en cristiano: el semáforo tiene que poder explicarse solo
        'puertas_det': [
            {'label': 'Sueño', 'abierta': B['crit'], 'hay_datos': B['datos'],
             'valor': f"{_num(B['media4'])} h de media (4 noches)" if B['datos'] else 'sin datos',
             'regla': (f"se abre por debajo de {_num(B['umbral'])} h = tu baseline 30 d − 0.75 (suelo 6.0)"
                       if B.get('base30') is not None else f"se abre por debajo de {_num(B['umbral'])} h")},
            {'label': 'FC en reposo', 'abierta': A['crit'], 'hay_datos': A['datos'],
             'valor': (' / '.join(str(v) for v in A['ult3']) + ' lpm (últimas 3)') if A['datos'] else 'sin datos',
             'regla': (f"se abre si las tres pasan de {_num(A['umbral'], 1)} = media 14 d + 5") if A['datos'] else 'faltan días con FC'},
            {'label': 'Cargas', 'abierta': C['crit'], 'hay_datos': C['conocido'],
             'valor': (('estancadas' if C['crit'] else 'sin estancar')
                       + (f" · {C['detalle']['resumen']}" if C.get('detalle') else ''))
                      if C['conocido'] else 'sin dato — se asume cerrada',
             'regla': ('se abre si en 14 días no sube ninguna carga'
                       + (' (calculado)' if C.get('origen') == 'auto' else ''))},
            # una cifra, semanal (domingo) o cuando saltan la FC o el sueño; un registro de más de
            # 7 días no cuenta: enseñar un dato viejo como si fuera de hoy engaña
            {'label': 'Energía', 'abierta': D['crit'], 'hay_datos': D['conocido'],
             'valor': (f"{_num(D.get('valor'), 0)}/5 el {_fes(D.get('fecha'))} (hace {D.get('edad')} d)" if D['conocido']
                       else ('sin dato reciente' + (f" (el último, del {_fes(D['fecha'])}, tiene {D['edad']} días)" if D.get('fecha') else '')
                             + ' — se pide el domingo con el plan')),
             'regla': f"se abre si el último registro (≤ {D.get('vigencia', 7)} días) es 2 o menos; una cifra 1-5"},
        ],
    }
# veredicto solo para CORRER (A+B+D, sin la puerta de cargas: las cargas de gym estancadas no
# frenan la carrera). El panel lo usa para el semáforo cuando la sesión de hoy es de carrera.
if gv is not None and gv.get('carrera'):
    _cv = gv['carrera']
    gate['carrera'] = {'nivel': NIVEL_DE[_cv['verdict']], 'veredicto': _cv['verdict'],
                       'flags': _cv['flags'], 'accion': _cv['accion']}
# chips de contexto junto al semáforo. El del parque (integración opcional, docs/integraciones.md)
# lo escribe el cron que vigila sus alertas: data/parque_estado.txt («abierto», «cerrado»...).
# Sin parque configurado (config.json → parque.nombre) no hay chip, aunque quede el fichero.
gate['chips'] = []
_nom = cfg('parque', 'nombre')
if _nom:
    try:
        _parque = open(os.path.join(FIT, 'data/parque_estado.txt'), encoding='utf-8').read().strip()
        gate['chips'].append({'tone': 'ok' if _parque == 'abierto' else 'warn', 'txt': f'{_nom}: {_parque}'})
    except OSError:
        pass

# ---------- actividad diaria (Apple Health) ----------
# Pasos, energía activa y distancia. Llegan en incrementos y los acumula
# scripts/registrar_actividad.py; aquí solo se leen.
actividad = []
for _r in read_csv(os.path.join(FIT, 'data/actividad.csv')):
    try:
        actividad.append({
            'date': _r['fecha'],
            'pasos': int(float(_r['pasos'])) if _r.get('pasos') else None,
            'kj': float(_r['energia_kj']) if _r.get('energia_kj') else None,
            'km': float(_r['km']) if _r.get('km') else None,
        })
    except (ValueError, KeyError):
        continue
actividad.sort(key=lambda x: x['date'])

# ---------- estado REAL de los crons ----------
# La vista "El bot" tenía la tabla de crons escrita a mano en la plantilla, con el estado 'ok'
# fijo: afirmaba que fitness-plan-semanal estaba activo cuando no se había ejecutado NUNCA.
# El estado se consulta en vivo; la descripción de qué hace cada uno sí es documentación.
# Descripciones de las plantillas de docs/crons.md. Un cron con otro nombre sale con «—».
CRON_PREFIJO = cfg('crons', 'prefijo', defecto='fitness')
CRON_PARQUE = cfg('parque', 'cron') if cfg('parque', 'nombre') else None
CRON_DESC = {
    'heartbeat-fitness': 'Seguimiento proactivo cada 2 horas',
    'fitness-checkin': 'Check-in nocturno',
    'fitness-pesaje': 'Recordatorio de báscula + medidas',
    'fitness-plan-semanal': 'Plan de la semana (reescribe plan_semana.json)',
    'fitness-foto-progreso': 'Foto mensual de progreso',
    'fitness-informe-mensual': 'Informe mensual con gráficas',
}
if CRON_PARQUE:
    CRON_DESC[CRON_PARQUE] = '¿Está abierto el parque donde se corre?'

DIAS_CRON = {'0': 'domingo', '1': 'lunes', '2': 'martes', '3': 'miércoles',
             '4': 'jueves', '5': 'viernes', '6': 'sábado'}

def _cron_human(expr):
    try:
        mi, ho, dom, mes, dow = expr.split()[:5]
        hhmm = f'{int(ho):02d}:{int(mi):02d}'
    except (ValueError, IndexError):
        return expr
    if dom != '*' and dow == '*':
        return f'día {dom} · {hhmm}'
    if dow == '*':
        return f'diario · {hhmm}'
    return f'{DIAS_CRON.get(dow, dow)} · {hhmm}'

def _leer_crons():
    """Estado en vivo. Si el gateway no responde devuelve None: el panel lo dirá,
    en vez de enseñar una foto vieja como si fuera de ahora."""
    import subprocess, shutil, glob
    exe = shutil.which('openclaw')
    if not exe:
        # bajo systemd no hay nvm en el PATH: usar el openclaw del Node MÁS NUEVO del nvm.
        # No fijar la versión a mano: tras subir Node, el openclaw viejo sigue en disco y puede
        # fallar cada hora en silencio.
        cands = glob.glob(os.path.expanduser('~/.nvm/versions/node/v*/bin/openclaw'))
        def _ver(path):
            return tuple(int(x) for x in path.split('/node/v')[1].split('/')[0].split('.'))
        exe = max(cands, key=_ver) if cands else None
    if not exe or not os.path.exists(exe):
        return None
    # bajo systemd el PATH es mínimo y `openclaw` es un script con shebang `env node`:
    # sin el bin de node delante, el subprocess falla y la tabla saldría vacía cada hora
    env = dict(os.environ)
    env['PATH'] = os.path.dirname(exe) + os.pathsep + env.get('PATH', '')
    # si ~/.openclaw es un symlink, algunas versiones del CLI quieren el directorio real de estado:
    # se pasa con OPENCLAW_STATE_DIR en el entorno (regenerar.sh lo hereda)
    try:
        out = subprocess.run([exe, 'cron', 'list', '--all', '--json'],
                             capture_output=True, text=True, timeout=45, env=env)
        jobs = json.loads(out.stdout).get('jobs', [])
    except Exception:
        return None
    res = []
    for j in jobs:
        nombre = j.get('name') or ''
        if not ((CRON_PREFIJO and nombre.startswith(CRON_PREFIJO)) or nombre.endswith('-' + CRON_PREFIJO)
                or (CRON_PARQUE and nombre == CRON_PARQUE)):
            continue
        st = j.get('state') or {}
        lr = st.get('lastRunAtMs')
        res.append({
            'nombre': nombre,
            'cuando': _cron_human((j.get('schedule') or {}).get('expr', '')),
            'que': CRON_DESC.get(nombre, '—'),
            'agente': j.get('agentId') or None,
            'activo': bool(j.get('enabled')),
            'ultima': datetime.datetime.fromtimestamp(lr / 1000).strftime('%Y-%m-%d %H:%M') if lr else None,
            'estado': st.get('lastRunStatus') or ('nunca' if not lr else None),
        })
    return sorted(res, key=lambda c: c['nombre'])

crons = _leer_crons()

# avisos data-driven para la vista Hoy (los dependientes de la fecha del cliente se calculan en el panel)
medidas_rows = read_csv(os.path.join(FIT, 'data/medidas.csv'))

# antigüedad de los hallazgos abiertos (la lleva skills/auditoria-datos): un crítico que se
# repite igual cada semana se vuelve paisaje, así que aquí se dice desde cuándo lleva abierto
_edades = {}
try:
    with open(os.path.join(FIT, 'data/auditoria_estado.json')) as _f:
        for _k, _v in json.load(_f).items():
            _d = datetime.date.fromisoformat(_v['desde'])
            _edades[_k] = (datetime.date.today() - _d).days
except (OSError, ValueError, KeyError, json.JSONDecodeError):
    pass

def _antiguedad(clave):
    n = _edades.get(clave)
    if not n:
        return ''
    return (f' <b>Abierto desde hace {n} días.</b>' if n > 21
            else f' (abierto desde hace {n} días).')

avisos = []
if not medidas_rows:
    avisos.append({'sev': 'crit', 'txt': '<b>Cintura sin datos:</b> el KPI nº 1 del plan sigue con cero medidas apuntadas.'
                                         + _antiguedad('cintura-sin-datos')
                                         + ' Un dato el viernes con el pesaje y listo.'})

plan_semana = None
plan_path = os.path.join(FIT, 'data/plan_semana.json')
if os.path.exists(plan_path):
    try:
        _p = json.load(open(plan_path))
        if isinstance(_p, dict) and isinstance(_p.get('dias'), dict): plan_semana = _p
    except (json.JSONDecodeError, OSError): pass

# bloque de auditoría recalculable (los números que la vista Bot pinta)
# Los 4 últimos viernes EN CASA: un viernes de viaje no es un pesaje olvidado (sin esto, un viaje
# acaba con el aviso en «bloqueante»). Lo que cuenta es el PESO, que es lo que se compara con la
# curva guía; el % de grasa de la báscula no es KPI.
ult_viernes = []
_hoy = datetime.date.today()
_v = _hoy - datetime.timedelta(days=(_hoy.weekday() - 4) % 7)
_cintura_fechas = {m.get('fecha') for m in read_csv(os.path.join(FIT, 'data/medidas.csv')) if m.get('cintura')}
for i in range(12):
    if len([x for x in ult_viernes if x['estado'] != 'fuera']) >= 4:
        break
    f = (_v - datetime.timedelta(days=7 * i)).isoformat()
    if ausencia_en(f, f):
        ult_viernes.append({'fecha': f, 'estado': 'fuera'})
        continue
    fila = next((m for m in mediciones if m['fecha'] == f and m.get('peso_kg')), None)
    estado = 'falta' if fila is None else ('ok' if f in _cintura_fechas else 'solo_peso')
    ult_viernes.append({'fecha': f, 'estado': estado})
ult_viernes.reverse()
_cinturas = sorted(f for f in _cintura_fechas if f)
auditoria = {
    'recalculado': datetime.date.today().isoformat(),
    'cintura_n': len(read_csv(os.path.join(FIT, 'data/medidas.csv'))),
    'prs_csv_ultima': last_pr_date,
    'recu_dup_fechas': sorted(set(recu_dups)),
    'fc_ausente_14d': sum(1 for r in recu_list[-14:] if r['fc'] is None),
    'viernes': ult_viernes,
    'cintura_ultima': _cinturas[-1] if _cinturas else None,
    'huecos_desde_rebaseline': [g for g in gaps if g['desde'] >= FIABLE_DESDE],
}

# ---------- curva de peso guía ----------
# Los números viven en data/curva_peso_guia.json y el veredicto en
# skills/pesaje-semanal/scripts/curva.py: aquí solo se pinta, no se recalcula.
curva_peso = None
try:
    sys.path.insert(0, os.path.join(FIT, 'skills', 'pesaje-semanal', 'scripts'))
    import curva as curva_skill
    _pts, _regla = curva_skill.cargar_curva()
    _corte_d = datetime.date.fromisoformat(ULTIMO_DATO)
    _serie = [{'x': d.isoformat(), 'y': kg} for d, kg in _pts if d <= _corte_d]
    _g = curva_skill.guia(_corte_d, _pts)
    if _serie and _g is not None and _serie[-1]['x'] < ULTIMO_DATO:
        _serie.append({'x': ULTIMO_DATO, 'y': round(_g, 2)})
    curva_peso = {'serie': _serie, 'puntos': [[d.isoformat(), kg] for d, kg in _pts],
                  'margen': _regla['margen_kg'], 'estado': curva_skill.evaluar()}
except Exception as _e:  # sin curva el panel lo dice; no se inventa nada
    print('curva guía no disponible:', _e)

# ---------- plan de carrera: lo previsto contra lo hecho, semana a semana ----------
def _km_semana(lunes):
    dom = (datetime.date.fromisoformat(lunes) + datetime.timedelta(days=6)).isoformat()
    rr = [r for r in runs if r['km'] and lunes <= r['date'] <= dom]
    return round(sum(r['km'] for r in rr), 2), (max(rr, key=lambda r: r['km']) if rr else None), len(rr)

_semanas = []
_prev_normal = None          # km de la última semana normal (la regla del 10 % no compara con una descarga)
for w in (PLAN_CARRERA or {}).get('semanas', []):
    pasada = w['lunes'] <= ULTIMO_DATO
    km, larga, n = _km_semana(w['lunes']) if pasada else (None, None, 0)
    dom = (datetime.date.fromisoformat(w['lunes']) + datetime.timedelta(days=6)).isoformat()
    en_curso = w['lunes'] <= HOY <= dom
    salto = None
    if pasada and not en_curso and km and _prev_normal:
        salto = round((km / _prev_normal - 1) * 100)
    fuera = ausencia_en(w['lunes'], dom)
    _semanas.append({**w, 'km': km, 'n_runs': n, 'en_curso': en_curso, 'pasada': pasada and not en_curso,
                     'larga_hecha': larga['km'] if larga else None,
                     'larga_fecha': larga['date'] if larga else None,
                     'salto_pct': salto, 'ausencia': fuera['corto'] if fuera else None})
    if pasada and not en_curso and w['tipo'] not in ('descarga', 'test', 'taper', 'carrera') and km:
        _prev_normal = km
_sem_actual = next((w for w in _semanas if w['en_curso']), None)
_sem_sig = None
if _sem_actual:
    _i = _semanas.index(_sem_actual)
    _sem_sig = _semanas[_i + 1] if _i + 1 < len(_semanas) else None

# km previstos esta semana, leídos del plan que escribió el bot («4,5-5 km», «6 km»: se toma
# el tope de cada rango). Orientativo: si el bot no pone km, no hay cifra.
def _km_de_texto(txt):
    m = re.findall(r'(\d+(?:[.,]\d+)?)\s*(?:-\s*(\d+(?:[.,]\d+)?))?\s*km\b', txt or '')
    if not m:
        return None
    a, b = m[0]
    return float((b or a).replace(',', '.'))
_plan_km = None
# salidas previstas esta semana: los rodajes van en MINUTOS y la larga en KM, así que se cuentan
# salidas en vez de sumar km que no vienen escritos
_plan_runs = []
if plan_semana:
    for _f, _d in sorted(plan_semana['dias'].items()):
        _txt = (_d.get('plan') or '')
        if re.search(r'running|rodaje|z2|zona 2|tirada|larga|correr|test', _txt.lower()) and not re.match(r'\s*descanso', _txt.lower()):
            _mm = re.search(r'(\d+)\s*(?:-\s*(\d+))?\s*min', _txt)
            _plan_runs.append({'fecha': _f, 'larga': bool(re.search(r'tirada|larga', _txt.lower())),
                               'km': _km_de_texto(_txt) if re.search(r'tirada|larga', _txt.lower()) else None,
                               'min': (f"{_mm.group(1)}-{_mm.group(2)}" if _mm and _mm.group(2) else (_mm.group(1) if _mm else None)),
                               'estado': _d.get('estado')})
    _vals = [r['km'] for r in _plan_runs if r['km']]
    _plan_km = round(sum(_vals), 1) if _vals else None

plan_carrera = None if not PLAN_CARRERA else {
    'carrera': PLAN_CARRERA['carrera'],
    'fases': PLAN_CARRERA['fases'],
    'semanas': _semanas,
    'hitos': PLAN_CARRERA['hitos'],
    'semana_actual': _sem_actual,
    'semana_siguiente': _sem_sig,
    'plan_km_semana': _plan_km,
    'plan_runs': _plan_runs,
}

# cintura y energía, en serie (el panel las pinta; antes solo se contaban)
medidas = [{'fecha': m['fecha'], 'cintura': float(m['cintura'])}
           for m in read_csv(os.path.join(FIT, 'data/medidas.csv')) if m.get('cintura')]
energia = []
for m in read_csv(os.path.join(FIT, 'data/subjetivo.csv')):
    try:
        energia.append({'fecha': m['fecha'], 'valor': int(m['energia'])})
    except (ValueError, KeyError, TypeError):
        pass

# ---------- km de la zapatilla de entreno ----------
# Opcional, en plan_carrera.json → "zapatilla": {"modelo", "desde", "aviso_km"}. El plan pide avisar
# del 2º par hacia 600-700 km.
ZAPATILLA = dict(PLAN_CARRERA['zapatilla']) if (PLAN_CARRERA or {}).get('zapatilla') else None
if ZAPATILLA:
    ZAPATILLA['km'] = round(sum(r['km'] for r in runs if r['km'] and r['date'] >= ZAPATILLA['desde']), 1)

_lunes_actual = (datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday())).isoformat()
_gym_actual, _run_actual = objetivos_semanales(_lunes_actual)

DATA = {
    'generado': datetime.date.today().isoformat(),
    'periodo': {'desde': INICIO, 'hasta': ULTIMO_DATO},
    'corte': ULTIMO_DATO,   # último día CON datos; 'generado' es solo cuándo se compiló
    # La semana actual puede empezar después del último dato: no la derives de ``weeks``.
    'objetivo_semanal_actual': {'monday': _lunes_actual, 'gym': _gym_actual, 'run': _run_actual,
                                'diana': f'{_gym_actual}+{_run_actual}'},
    'build': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),   # sello para detectar caché
    'stats': {
        'dias_total': (datetime.date.fromisoformat(ULTIMO_DATO) - datetime.date.fromisoformat(INICIO)).days,
        'dias_con_diario': len(days), 'gym': n_gym, 'running': n_run,
        'km': km_total, 'ejercicios_reg': n_ex_reg, 'dominadas_total': int(dom_total),
        'prs_csv': len(prs), 'semanas_ok': ok_weeks, 'semanas_total': len(weeks_list),
        # la diana que se enseña arriba: solo el tramo con registro fiable y sin vacaciones
        'semanas_ok_fiable': ok_fiables, 'semanas_total_fiable': len(weeks_fiables),
        'fiable_desde': FIABLE_DESDE, 'semanas_ausencia': semanas_ausencia,
        'racha': best, 'peso_actual': peso_actual, 'peso_prev': peso_prev,
        'weekday': [weekday_count.get(i, 0) for i in range(7)],
    },
    # las fases anteriores al plan de carrera son historia de cada uno: van en plan_carrera.json →
    # "fases_previas" (opcional). Las del plan salen de su calendario; la en curso llega hasta
    # donde llegan los datos
    'fases': list((PLAN_CARRERA or {}).get('fases_previas') or []) + fases_carrera_hasta(ULTIMO_DATO),
    'calendar': calendar,
    'weeks': weeks_list,
    'gaps': gaps, 'gap_days': gap_days,
    'ejercicios': {canon: {'grupo': GRUPO.get(canon, 'otros'), 'unidad': CONV.get(canon, ('', 'kg'))[1],
                           'modo': CONV.get(canon, ('asis',))[0], 'puntos': pts}
                   for canon, pts in sorted(ex_series.items()) if canon not in ('Otros',) and len(pts) >= 1},
    'prs': prs, 'prs_sin_registrar': prs_sin_registrar,
    'runs': runs,
    'mediciones': mediciones,
    'recuperacion': recu_list, 'recu_dups': sorted(set(recu_dups)),
    'gate': gate,
    'crons': crons,          # None = no se pudo consultar el gateway
    'ausencias': AUSENCIAS,
    'actividad': actividad,  # pasos / energía activa / km por día (Apple Health)
    'molestias': molestias,
    'week_claims': week_tracking_claims,
    'avisos': avisos,
    'plan_semana': plan_semana,
    'auditoria': auditoria,
    'curva_peso': curva_peso,
    'zapatilla': ZAPATILLA,
    'plan_carrera': plan_carrera,
    'medidas': medidas,
    'energia': energia,
    'volumen_gym': {d: round(v) for d, v in sorted(volumen_gym.items()) if v},
    # lo de config.json que pinta la plantilla (título, zonas de pulso, ruta de «Curiosos»...)
    'config': {
        'panel': cfg('panel', defecto={}),
        'running': cfg('running', defecto={}),
        'ruta_curiosos': cfg('ruta_curiosos', defecto={}),
        'nutricion': cfg('nutricion', defecto={}),
        'objetivo_semanal': cfg('objetivo_semanal', defecto={}),
        'objetivo_grasa_pct': cfg('composicion', 'objetivo_grasa_pct'),
        'parque': cfg('parque', 'nombre'),
    },
}

# Hallazgos de la vista «El bot»: los calcula skills/auditoria-datos sobre ESTOS datos, con su
# antigüedad. Escritos a mano seguirían diciendo que la cintura no tiene «ni un dato» semanas
# después de dejar de ser verdad.
# guardar=False: la antigüedad la avanza el cron del domingo, no la regeneración horaria.
try:
    sys.path.insert(0, os.path.join(FIT, 'skills', 'auditoria-datos', 'scripts'))
    import auditar as auditar_skill
    _items = auditar_skill.hallazgos(DATA, datetime.date.today())
    _items, _ = auditar_skill.con_edad(_items, datetime.date.today(), guardar=False)
    DATA['hallazgos'] = _items
except Exception as _e:
    print('auditoría no disponible:', _e)
    DATA['hallazgos'] = None

out = os.path.join(BASE, 'data.json')
with open(out, 'w', encoding='utf-8') as _f:
    json.dump(DATA, _f, ensure_ascii=False)
print('OK →', out, f'{os.path.getsize(out)/1024:.0f} KB')
print('ejercicios con serie:', len(DATA['ejercicios']))
for c, e in sorted(DATA['ejercicios'].items(), key=lambda x: -len(x[1]['puntos']))[:20]:
    print(f"  {len(e['puntos']):3} {c} [{e['modo']}]")
print('PRs sin registrar:', json.dumps(prs_sin_registrar, ensure_ascii=False, indent=1))
print('semanas diana OK:', ok_weeks, '/', len(weeks_list), '| racha:', best, 'días | huecos:', len(gaps), f'({gap_days} días)')
print('gate:', gate)
