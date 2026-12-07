"""Configuración del workspace: config.example.json + config.json del usuario.

config.example.json trae todos los valores por defecto y está versionado. Tu config.json (no
versionado) solo necesita las claves que quieras cambiar: se funde encima, sección a sección.
FITNESS_CONFIG apunta a otro fichero si lo prefieres.

Uso desde cualquier script del workspace:
    import fitness_config
    cfg = fitness_config.cargar()          # dict completo
    fitness_config.valor(cfg, 'running', 'fc_referencia')
"""
import json
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))
EJEMPLO = os.path.join(RAIZ, 'config.example.json')


def _fundir(base, encima):
    """Funde ``encima`` sobre ``base`` en profundidad (los dicts se mezclan, lo demás se sustituye)."""
    out = dict(base)
    for k, v in encima.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _fundir(out[k], v)
        else:
            out[k] = v
    return out


def _leer(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def cargar(raiz=None):
    """Devuelve la configuración efectiva. Las claves que empiezan por «_» son comentarios."""
    raiz = raiz or RAIZ
    cfg = _leer(EJEMPLO) if os.path.exists(EJEMPLO) else {}
    propia = os.environ.get('FITNESS_CONFIG') or os.path.join(raiz, 'config.json')
    if os.path.exists(propia):
        cfg = _fundir(cfg, _leer(propia))
    return cfg


def valor(cfg, *ruta, defecto=None):
    """Lee cfg['a']['b']… sin reventar si falta algún nivel."""
    v = cfg
    for k in ruta:
        if not isinstance(v, dict) or k not in v:
            return defecto
        v = v[k]
    return defecto if v is None else v
