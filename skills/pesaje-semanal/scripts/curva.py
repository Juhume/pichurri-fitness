#!/usr/bin/env python3
"""Peso del viernes contra la curva guía del plan (determinista).

Por qué existe: una regla como «desviación > 1,5 kg sobre la guía durante 3 semanas → revisar la
comida» escrita solo en prosa no la aplica nadie: el modelo no hace la cuenta y contesta «sin
concluir tendencia» con el peso muy por encima de la franja.

Los números de la curva viven SOLO en data/curva_peso_guia.json (los lee también el panel).
Peso = báscula de CASA (fuente 'casa' en data/mediciones.csv). Si la báscula tiene app que
también apunta el peso, su fuente va en config.json → pesaje.fuentes_respaldo: vale los días sin
dato 'casa'. Una bioimpedancia de consulta (fuente 'nutricionista') es otra curva y no entra.

Veredictos (sobre el ÚLTIMO pesaje de casa):
  REVISAR        desviación > margen sostenida: los pesajes seguidos por encima abarcan
                 >= sostenida_dias (≈ 3 viernes) → revisar el plan de comida (con el
                 profesional de config.json → nutricion.profesional, si lo hay)
  FUERA          desviación > margen (una lectura suelta: vigilar el siguiente viernes)
  RÁPIDO         mira la VELOCIDAD, no la distancia: cada semana baja más de
                 rapido_exceso_kg_sem por encima del ritmo de la guía, y así durante
                 >= sostenida_dias seguidos. Un déficit agresivo es mala idea
  ALGO ENCIMA    +0,5 < desviación <= margen
  POR DEBAJO     desviación < -1,0 pero al ritmo previsto: va por delante, nada que cambiar
  EN CURVA       desviación entre -1,0 y +0,5 kg

Por qué RÁPIDO mira la velocidad y no la distancia: una primera semana con una bajada grande
(casi todo agua) deja el peso por debajo de la guía y, aunque luego baje justo a su ritmo,
saldría «RÁPIDO» cada viernes. Una semana suelta rápida solo se anota; hace falta que se repita.

Uso:
  curva.py            # informe legible (la primera palabra es el veredicto)
  curva.py --json     # para encadenar (panel, otros scripts)
"""
import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path


def workspace_root():
    for d in Path(__file__).resolve().parents:
        if (d / "SOUL.md").exists() and (d / "data").is_dir():
            return d
    return Path(__file__).resolve().parents[3]


WS = workspace_root()
sys.path.insert(0, str(WS))
import fitness_config  # noqa: E402

CFG = fitness_config.cargar(str(WS))
PROFESIONAL = fitness_config.valor(CFG, "nutricion", "profesional")
FUENTES_RESPALDO = {f.strip().lower() for f in fitness_config.valor(CFG, "pesaje", "fuentes_respaldo", defecto=[])}
CURVA = WS / "data" / "curva_peso_guia.json"
MEDICIONES = WS / "data" / "mediciones.csv"
NOTA_POR_DEBAJO = -1.0
NOTA_ENCIMA = 0.5
PASO_MIN_DIAS = 6   # el ritmo se mide de un pesaje al anterior que tenga ≥ 6 días (≈ de viernes a viernes)


def es(x, signo=True):
    """Número a la española (coma decimal): el texto acaba en Telegram y en el panel."""
    return (f"{x:+.2f}" if signo else f"{x:.2f}").replace(".", ",")


def revisar_con():
    """«revisar el plan de comida», con quién si config.json lo dice."""
    return "revisar el plan de comida" + (f" con {PROFESIONAL}" if PROFESIONAL else "")


def cargar_curva():
    with open(CURVA, encoding="utf-8") as f:
        c = json.load(f)
    puntos = [(date.fromisoformat(d), float(kg)) for d, kg in c["puntos"]]
    return sorted(puntos), c["regla"]


def guia(fecha, puntos):
    """Peso guía en `fecha` (interpolación lineal). None antes del primer punto."""
    if fecha < puntos[0][0]:
        return None
    for (d0, k0), (d1, k1) in zip(puntos, puntos[1:]):
        if d0 <= fecha <= d1:
            return k0 + (k1 - k0) * (fecha - d0).days / (d1 - d0).days
    return puntos[-1][1]


def pesajes_casa():
    """Peso de la báscula de casa por día. Las fuentes de respaldo (config.json →
    pesaje.fuentes_respaldo) son esa MISMA báscula por otra vía, p. ej. su app vía Apple Health:
    valen si ese día el usuario no dictó el peso, pero 'casa' manda."""
    casa, respaldo = {}, {}
    if not MEDICIONES.exists():
        return []
    with open(MEDICIONES, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fuente = (r.get("fuente") or "").strip().lower()
            destino = casa if fuente == "casa" else respaldo if fuente in FUENTES_RESPALDO else None
            if destino is None:
                continue
            try:
                destino[date.fromisoformat(r["fecha"].strip())] = float(r["peso_kg"])
            except (ValueError, KeyError, TypeError):
                continue
    return sorted({**respaldo, **casa}.items())


def pasos_ritmo(filas):
    """Ritmo de bajada por tramos, del último pesaje hacia atrás, en kg/sem (positivo = baja).
    Cada tramo va de un pesaje al anterior que tenga al menos PASO_MIN_DIAS: con pesajes
    diarios (app de la báscula) salen tramos semanales; con un hueco largo, un tramo largo normalizado."""
    pasos, i = [], len(filas) - 1
    while i > 0:
        d1 = date.fromisoformat(filas[i]["fecha"])
        j = next((k for k in range(i - 1, -1, -1)
                  if (d1 - date.fromisoformat(filas[k]["fecha"])).days >= PASO_MIN_DIAS), None)
        if j is None:
            break
        a, b = filas[j], filas[i]
        sem = (d1 - date.fromisoformat(a["fecha"])).days / 7
        pasos.append({"desde": a["fecha"], "hasta": b["fecha"],
                      "real": round((a["peso"] - b["peso"]) / sem, 2),
                      "guia": round((a["guia"] - b["guia"]) / sem, 2)})
        i = j
    pasos.reverse()
    return pasos


def txt_ritmo(p):
    return (f"{es(-p['real'])} kg/sem del {p['desde'][8:]}/{p['desde'][5:7]} al "
            f"{p['hasta'][8:]}/{p['hasta'][5:7]} (guía {es(-p['guia'])})")


def evaluar():
    if not CURVA.exists():
        return {"veredicto": "SIN CURVA", "filas": [], "margen": None,
                "texto": "no hay curva guía: crea data/curva_peso_guia.json (ver skills/pesaje-semanal/SKILL.md)"}
    puntos, regla = cargar_curva()
    margen = float(regla["margen_kg"])
    sostenida = int(regla["sostenida_dias"])
    exceso = float(regla.get("rapido_exceso_kg_sem", 0.3))
    filas = []
    for d, kg in pesajes_casa():
        g = guia(d, puntos)
        if g is not None:
            filas.append({"fecha": d.isoformat(), "peso": kg, "guia": round(g, 2),
                          "desv": round(kg - g, 2)})
    if not filas:
        return {"veredicto": "SIN DATOS", "filas": [], "margen": margen,
                "texto": "no hay pesajes de casa desde que arranca la curva guía"}

    ult = filas[-1]
    # racha final de pesajes por encima del margen
    racha = []
    for f in reversed(filas):
        if f["desv"] > margen:
            racha.append(f)
        else:
            break
    racha.reverse()
    span = ((date.fromisoformat(racha[-1]["fecha"]) - date.fromisoformat(racha[0]["fecha"])).days
            if racha else 0)

    # racha final de tramos bajando más deprisa que la guía (+ exceso)
    pasos = pasos_ritmo(filas)
    rapidos = []
    for p in reversed(pasos):
        if p["real"] - p["guia"] > exceso:
            rapidos.append(p)
        else:
            break
    rapidos.reverse()
    span_rapido = ((date.fromisoformat(rapidos[-1]["hasta"]) - date.fromisoformat(rapidos[0]["desde"])).days
                   if rapidos else 0)
    ultimo_paso = pasos[-1] if pasos else None
    aviso = (f". Ojo: la última semana fue rápida, {txt_ritmo(ultimo_paso)}. Una suelta suele ser agua: "
             f"RÁPIDO solo si se repite hasta cubrir {sostenida} días" if rapidos and span_rapido < sostenida else "")

    d = ult["desv"]
    if d > margen and span >= sostenida:
        ver = "REVISAR"
        texto = (f"{es(d)} kg sobre la guía y sostenido desde el {racha[0]['fecha']} "
                 f"({len(racha)} pesajes, {span} días): toca {revisar_con()}")
    elif d > margen:
        ver = "FUERA"
        texto = (f"{es(d)} kg sobre la guía (margen de {es(margen, False)}). "
                 + ("Primera lectura fuera: " if len(racha) == 1 else f"{len(racha)} lecturas fuera en {span} días: ")
                 + f"si sigue así hasta cubrir {sostenida} días, toca {revisar_con()}")
    elif span_rapido >= sostenida:
        a, b = rapidos[0], rapidos[-1]
        sem = span_rapido / 7
        f0 = next(f for f in filas if f["fecha"] == a["desde"])
        real, gu = (f0["peso"] - ult["peso"]) / sem, (f0["guia"] - ult["guia"]) / sem
        ver = "RÁPIDO"
        if gu < 0.05:  # la guía está plana: diet break o mantenimiento de la fase específica
            texto = (f"bajando {es(real, False)} kg/sem desde el {a['desde']} ({span_rapido} días) con la guía en "
                     "mantenimiento: está comiendo por debajo de lo que gasta. Subir la comida para rendir "
                     f"({revisar_con()}), no celebrarlo")
        else:
            texto = (f"bajando {es(real, False)} kg/sem desde el {a['desde']} ({span_rapido} días; la guía, "
                     f"{es(gu, False)}): más deprisa de lo previsto. Un déficit agresivo no compensa: "
                     f"comer el plan entero, sin saltarse tomas, y {revisar_con()}")
    elif d > NOTA_ENCIMA:
        ver = "ALGO ENCIMA"
        texto = f"{es(d)} kg sobre la guía, dentro del margen de {es(margen, False)}"
    elif d < NOTA_POR_DEBAJO:
        ver = "POR DEBAJO"
        texto = f"{es(d)} kg bajo la guía: vas por delante, nada que cambiar"
    else:
        ver = "EN CURVA"
        texto = f"{es(d)} kg respecto a la guía: en la curva"
    texto += aviso
    return {"veredicto": ver, "texto": texto, "ultimo": ult, "filas": filas,
            "racha_dias": span, "margen": margen, "sostenida_dias": sostenida,
            "ritmo": {"pasos": pasos, "racha_rapida_dias": span_rapido, "exceso_kg_sem": exceso}}


def main():
    ap = argparse.ArgumentParser(description="Peso de casa contra la curva guía del plan")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    r = evaluar()
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    print(f"{r['veredicto']} — {r['texto']}")
    for f in r["filas"][-6:]:
        print(f"   {f['fecha']}: {es(f['peso'], False)} kg · guía {es(f['guia'], False)} · {es(f['desv'])}")
    for p in r.get("ritmo", {}).get("pasos", [])[-3:]:
        print(f"   ritmo {txt_ritmo(p)}")
    if "ritmo" in r:
        print("   Curva: data/curva_peso_guia.json · regla: >"
              f"{es(r['margen'], False)} kg sostenido ~3 semanas → {revisar_con()} (sin recortar comida por las bravas) · "
              f"RÁPIDO = >{es(r['ritmo']['exceso_kg_sem'], False)} kg/sem sobre el ritmo de la guía durante "
              f"{r['sostenida_dias']} días")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
