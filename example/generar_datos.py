#!/usr/bin/env python3
"""Genera DATOS SINTÉTICOS para probar las skills y el panel sin datos reales.

Nada de lo que sale de aquí es de una persona: son series inventadas con una semilla fija,
ancladas a la fecha de hoy para que el gate, la curva y el panel tengan datos «recientes».
Escribe la misma estructura de ficheros que mantiene el agente en `data/`.

Uso (desde la raíz del repo):
    python3 example/generar_datos.py            # escribe en ./data
    python3 example/generar_datos.py --dir otra/carpeta
    python3 example/generar_datos.py --force    # sobrescribe una carpeta data/ que ya exista
"""
import argparse
import csv
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

NOTA = "DATOS SINTÉTICOS generados por example/generar_datos.py: no son de ninguna persona."
rnd = random.Random(42)

# ---------------------------------------------------------------- calendario del plan
HOY = date.today()
LUNES_HOY = HOY - timedelta(days=HOY.weekday())
INICIO_PLAN = LUNES_HOY - timedelta(weeks=17)          # «hoy» cae en la 2ª semana de construcción

# Escalera de la tirada larga (km) por semana. Es una progresión genérica de media maratón:
# base, construcción y específica con descargas cada 3-4 semanas, dos tests de 10K y taper.
FASES = [
    # id, label, corto, semanas, diana (gym, run), km_semana, detalle
    ("habito", "Media maratón · Fase 0 (hábito)", "Hábito", 3, (3, 3), (12, 15), "3 carreras suaves por semana, sin larga."),
    ("base", "Media maratón · Fase 1 (base)", "Base", 13, (3, 3), (15, 30), "Base aeróbica: 3 gym + 3 rodajes en Z2. Test de 10K al final."),
    ("construccion", "Media maratón · Fase 2 (construcción)", "Construcción", 12, (3, 3), (30, 40), "Calidad una vez por semana, larga de 12 a 16 km. Test de 10K al final."),
    ("especifica", "Media maratón · Fase 3 (específica)", "Específica", 7, (2, 4), (40, 50), "Series y tempo a ritmo de media, larga hasta 19 km. Gym de mantenimiento."),
    ("taper", "Media maratón · Taper", "Taper", 2, (1, 3), (18, 30), "Volumen −40 % y −60 %. Carrera el domingo."),
]
LARGAS = {
    "habito": [None, None, None],
    "base": [6, 7, 8, 6, 8, 9, 10, 8, 11, 12, 13, 9, None],
    "construccion": [12, 13, 14, 10, 13, 14, 15, 15, 11, 15, 16, None],
    "especifica": [14, 16, 17, 18, 13, 19, 15],
    "taper": [12, 21.1],
}
TIPOS = {
    "base": {3: "descarga", 7: "descarga", 11: "descarga", 12: "test"},
    "construccion": {3: "descarga", 8: "descarga", 11: "test"},
    "especifica": {4: "descarga", 5: "reina"},
    "taper": {0: "taper", 1: "carrera"},
}


def plan_carrera():
    fases, semanas, lunes = [], [], INICIO_PLAN
    for fid, label, corto, n, diana, kms, detalle in FASES:
        s = lunes
        for i in range(n):
            tipo = "habito" if fid == "habito" else TIPOS.get(fid, {}).get(i, "normal")
            larga = LARGAS[fid][i]
            semanas.append({"lunes": lunes.isoformat(), "fase": fid,
                            "sem": None if fid == "habito" else i + 1, "de": None if fid == "habito" else n,
                            "larga_km": larga, "tipo": tipo, "nota": "",
                            "rodaje_min": None if fid == "habito" else (35 if tipo in ("descarga", "test", "carrera") else 40 + 5 * min(3, i // 4))})
            lunes += timedelta(weeks=1)
        fases.append({"id": fid, "label": label, "corto": corto, "s": s.isoformat(),
                      "e_plan": (lunes - timedelta(days=1)).isoformat(), "diana": list(diana),
                      "km_semana": list(kms), "detalle": detalle})
    carrera = lunes - timedelta(days=1)
    sabado = lambda fid, idx: (date.fromisoformat(fases[[f["id"] for f in fases].index(fid)]["s"])
                               + timedelta(weeks=idx, days=5)).isoformat()
    hitos = [
        {"fecha": (INICIO_PLAN + timedelta(days=3)).isoformat(), "tipo": "inicio", "corto": "Inicio", "titulo": "Arranca el plan de la media"},
        {"fecha": sabado("base", 12), "tipo": "test", "corto": "Test 1", "titulo": "Test 1: 10K cronometrado", "detalle": "sábado · ≤ 50:00 = en camino"},
        {"fecha": sabado("construccion", 3), "tipo": "dieta", "corto": "Diet break", "titulo": "Diet break + descarga"},
        {"fecha": sabado("construccion", 11), "tipo": "test", "corto": "Test 2", "titulo": "Test 2: 10K cronometrado", "detalle": "sábado · decide el ritmo de carrera"},
        {"fecha": (date.fromisoformat(sabado("especifica", 5)) + timedelta(days=1)).isoformat(), "tipo": "reina", "corto": "Reina", "titulo": "La larga reina"},
        {"fecha": carrera.isoformat(), "tipo": "carrera", "corto": "Meta", "titulo": "Media maratón"},
    ]
    return {
        "_nota": NOTA,
        "carrera": {"nombre": "Media maratón de ejemplo · 21,1 km", "fecha": carrera.isoformat(), "km": 21.1, "objetivo": "5:00/km · 1h45:30"},
        "fases": fases, "semanas": semanas, "hitos": hitos,
        "zapatilla": {"modelo": "zapatillas de ejemplo", "desde": (INICIO_PLAN + timedelta(days=10)).isoformat(), "aviso_km": 600},
        "fases_previas": [{"label": "Etapa de gym (ejemplo)", "corto": "Gym", "s": (INICIO_PLAN - timedelta(weeks=8)).isoformat(),
                           "e": (INICIO_PLAN - timedelta(days=1)).isoformat(), "tone": "trabajo",
                           "detalle": "Bloque de fuerza antes del plan de media."}],
    }


# ---------------------------------------------------------------- series sintéticas
def ausencias():
    desde = LUNES_HOY - timedelta(weeks=8, days=-2)
    return {"_nota": NOTA, "ausencias": [{
        "desde": desde.isoformat(), "hasta": (desde + timedelta(days=4)).isoformat(),
        "etiqueta": "Viaje de ejemplo", "corto": "Viaje", "gimnasio": False,
        "motivo": "ejemplo de semana fuera: no se juzga con la diana", "nota": ""}]}


def fuera(d, aus):
    return any(a["desde"] <= d.isoformat() <= a["hasta"] for a in aus["ausencias"])


EJERCICIOS = {
    # nombre tal cual lo escribe el bot, unidad, serie, peso inicial, subida por semana
    "Upper A": [("press inclinado mancuernas", "kg/mano", "3x8", 20, 0.4), ("jalón al pecho", "kg", "3x10", 55, 0.6),
                ("remo cable sentado", "kg", "3x10", 50, 0.6), ("elevaciones laterales", "kg/mano", "3x12", 7, 0.1),
                ("dominadas", "bw", "3x6", None, 0)],
    "Lower A": [("sentadilla", "kg/lado", "4x6", 30, 0.5), ("prensa", "kg/lado", "3x10", 60, 1.0),
                ("curl isquios", "kg", "3x10", 35, 0.4), ("gemelos", "kg", "3x12", 80, 0.8)],
    "Upper B": [("press militar mancuernas", "kg/mano", "3x8", 14, 0.3), ("jalón al pecho", "kg", "3x10", 55, 0.6),
                ("remo mancuerna", "kg/mano", "3x10", 22, 0.3), ("face pull", "kg", "3x15", 20, 0.2)],
    "Lower B": [("peso muerto", "kg/lado", "3x5", 40, 0.6), ("extensiones cuadriceps", "kg", "3x12", 45, 0.5),
                ("hip thrust", "kg", "3x10", 70, 1.0), ("gemelos", "kg", "3x12", 80, 0.8)],
}


def redondea(x, paso=2.5):
    return round(round(x / paso) * paso, 2)


def sesiones(plan, aus):
    semanas = {w["lunes"]: w for w in plan["semanas"]}
    out, rot = [], 0
    d = INICIO_PLAN
    while d < HOY:
        lunes = (d - timedelta(days=d.weekday())).isoformat()
        w = semanas.get(lunes, {})
        n_sem = (d - INICIO_PLAN).days // 7
        if not fuera(d, aus):
            wd = d.weekday()
            if wd in (0, 2, 4) and not (w.get("fase") == "especifica" and wd == 4):
                nombre = ["Upper A", "Lower A", "Upper B", "Lower B"][rot % 4]
                rot += 1
                ejs = []
                for ej, unidad, series, p0, sube in EJERCICIOS[nombre]:
                    e = {"name": ej, "sets_reps": series, "weight_unit": unidad}
                    if p0 is not None:
                        top = redondea(p0 + sube * n_sem * (0.6 if w.get("tipo") == "descarga" else 1) + rnd.uniform(-1, 1), 1 if unidad == "kg/mano" else 2.5)
                        n = int(series.split("x")[0])
                        e["weights"] = [redondea(top * 0.9, 0.5)] + [top] * (n - 1)
                    ejs.append(e)
                out.append({"date": d.isoformat(), "kind": "gym", "name": nombre, "exercises": ejs})
            elif wd in (1, 3):
                minutos = w.get("rodaje_min") or 30
                ritmo = 6.4 - 0.012 * n_sem + rnd.uniform(-0.15, 0.15)
                km = round(minutos / ritmo, 2)
                out.append({"date": d.isoformat(), "kind": "running", "name": "Zona 2",
                            "running": _run(km, ritmo, 140 + rnd.randint(-4, 5))})
            elif wd == 6 and w.get("tipo") not in (None,):
                km = w.get("larga_km") or (10 if w.get("tipo") == "test" else 6)
                ritmo = (5.15 if w.get("tipo") == "test" else 6.5 - 0.01 * n_sem) + rnd.uniform(-0.1, 0.1)
                nombre = "10K test" if w.get("tipo") == "test" else ("Tirada larga" if w.get("larga_km") else "Rodaje")
                out.append({"date": d.isoformat(), "kind": "running", "name": nombre,
                            "running": _run(float(km), ritmo, (165 if w.get("tipo") == "test" else 144) + rnd.randint(-3, 3))})
        d += timedelta(days=1)
    return out


def _run(km, ritmo, fc):
    m, s = int(ritmo), int(round((ritmo - int(ritmo)) * 60))
    if s == 60:
        m, s = m + 1, 0
    return {"km": round(km, 2), "min": round(km * ritmo, 1), "ritmo": f"{m}:{s:02d}", "fc_media": fc,
            "temp": round(rnd.uniform(6, 22), 1), "humedad": rnd.randint(35, 80)}


def curva():
    p0 = INICIO_PLAN + timedelta(days=4)
    puntos = [[p0.isoformat(), 84.0], [(p0 + timedelta(weeks=12)).isoformat(), 81.5],
              [(p0 + timedelta(weeks=27)).isoformat(), 79.0], [(p0 + timedelta(weeks=37)).isoformat(), 79.0]]
    return {"_nota": NOTA, "regla": {
        "margen_kg": 1.5, "sostenida_dias": 14, "rapido_exceso_kg_sem": 0.3,
        "accion": "desviación > margen durante ~3 semanas → revisar el plan de comida; nunca recortar comida por las bravas en semanas de volumen alto",
        "accion_rapido": "bajar cada semana >0,3 kg/sem más deprisa que la guía durante ~2 semanas → RÁPIDO: comer el plan entero y revisarlo"},
        "puntos": puntos}


def guia_en(d, puntos):
    pts = [(date.fromisoformat(a), b) for a, b in puntos]
    for (d0, k0), (d1, k1) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            return k0 + (k1 - k0) * (d - d0).days / (d1 - d0).days
    return pts[-1][1] if d > pts[-1][0] else pts[0][1]


def escribir_csv(path, campos, filas):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(campos)
        w.writerows(filas)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", default=str(Path(__file__).resolve().parents[1] / "data"))
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    out = Path(a.dir)
    if out.exists() and any(out.iterdir()) and not a.force:
        sys.exit(f"{out} ya tiene ficheros: no los piso sin --force")
    out.mkdir(parents=True, exist_ok=True)

    plan, aus, cv = plan_carrera(), ausencias(), curva()
    ses = sesiones(plan, aus)
    for nombre, obj in (("plan_carrera.json", plan), ("ausencias.json", aus), ("curva_peso_guia.json", cv)):
        (out / nombre).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out / "sesiones.jsonl", "w", encoding="utf-8") as f:
        for s in ses:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    # recuperación: 120 días de FC en reposo y sueño (Apple Health)
    rec = []
    for i in range(120, 0, -1):
        d = HOY - timedelta(days=i)
        rec.append([d.isoformat(), 54 + rnd.choice([-2, -1, 0, 0, 1, 2]), round(rnd.gauss(7.0, 0.55), 2), "Apple Health"])
    escribir_csv(out / "recuperacion.csv", ["fecha", "fc_reposo", "sueno_h", "fuente"], rec)

    # peso del viernes (báscula de casa) siguiendo la curva guía con ruido + dos bioimpedancias de
    # consulta (fuente «nutricionista»: opcional, el panel las pinta aparte)
    med, d = [], INICIO_PLAN + timedelta(days=4)
    while d < HOY:
        if not fuera(d, aus):
            med.append([d.isoformat(), round(guia_en(d, cv["puntos"]) + rnd.uniform(-0.6, 0.9), 1), "", "", "", "casa"])
        d += timedelta(weeks=1)
    for semanas_atras, grasa in ((14, 20.5), (2, 19.4)):
        d = LUNES_HOY - timedelta(weeks=semanas_atras, days=-1)
        med.append([d.isoformat(), round(guia_en(d, cv["puntos"]) + 0.4, 1), grasa, round(36 + rnd.uniform(-0.3, 0.3), 1), 7, "nutricionista"])
    med.sort()
    escribir_csv(out / "mediciones.csv", ["fecha", "peso_kg", "grasa_pct", "musculo_kg", "visceral", "fuente"], med)

    # cintura mensual (KPI nº 1)
    cint = []
    for k, cm in zip(range(4, 0, -1), (89.0, 88.2, 87.6, 87.1)):
        d = (HOY.replace(day=1) - timedelta(days=30 * (k - 1))).replace(day=1)
        cint.append([d.isoformat(), "", cm, "", "", "", "", "casa", "ejemplo"])
    escribir_csv(out / "medidas.csv", ["fecha", "pecho", "cintura", "cadera", "brazo_d", "muslo_d", "peso_kg", "fuente", "notas"], cint)

    # energía subjetiva: una cifra los domingos
    subj = []
    for k, e in zip(range(4, 0, -1), (4, 3, 4, 4)):
        d = LUNES_HOY - timedelta(weeks=k - 1, days=1)
        if d < HOY:
            subj.append([d.isoformat(), e, "", ""])
    escribir_csv(out / "subjetivo.csv", ["fecha", "energia", "agujetas", "animo"], subj)

    # pasos y energía activa por día
    act = []
    for i in range(90, 0, -1):
        d = HOY - timedelta(days=i)
        pasos = rnd.randint(5500, 14000)
        act.append([d.isoformat(), pasos, round(pasos * 0.045 + rnd.uniform(200, 600), 2), round(pasos * 0.00075, 2), "Apple Health"])
    escribir_csv(out / "actividad.csv", ["fecha", "pasos", "energia_kj", "km", "fuente"], act)

    # PRs registrados al principio (las sesiones posteriores los superan: la auditoría lo detecta)
    p = (INICIO_PLAN + timedelta(days=20)).isoformat()
    prs = [[p, "sentadilla", 85, "kg", "ejemplo"], [p, "prensa", 120, "kg", "ejemplo"],
           [p, "jalón al pecho", 57.5, "kg", "ejemplo"], [p, "peso muerto", 100, "kg", "ejemplo"],
           [p, "remo cable sentado", 52.5, "kg", "ejemplo"], [p, "press inclinado mancuerna", 21, "kg/mano", "ejemplo"]]
    escribir_csv(out / "prs.csv", ["fecha", "ejercicio", "marca", "unidad", "notas"], prs)

    # el plan vivo de esta semana
    plantilla = ["Upper A · press inclinado, jalón, remo sentado, laterales, dominadas",
                 "Rodaje Z2 40 min, conversacional",
                 "Lower A · sentadilla, prensa, curl isquios, gemelos",
                 "Rodaje Z2 40 min + 4 rectas",
                 "Upper B · press militar, jalón, remo mancuerna, face pull",
                 "Descanso",
                 "Tirada larga 13 km a ritmo cómodo"]
    hechos = {(s["date"], s["kind"]) for s in ses}
    dias = {}
    for i, txt in enumerate(plantilla):
        d = LUNES_HOY + timedelta(days=i)
        kind = "gym" if txt.startswith(("Upper", "Lower")) else "running"
        estado = "pendiente" if d >= HOY else ("hecho" if (d.isoformat(), kind) in hechos or txt == "Descanso" else "saltado")
        dias[d.isoformat()] = {"plan": txt, "estado": estado}
    (out / "plan_semana.json").write_text(json.dumps(
        {"semana": LUNES_HOY.isoformat(), "actualizado": HOY.isoformat(), "nota": NOTA, "dias": dias},
        ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"datos sintéticos en {out}: {len(ses)} sesiones, {len(rec)} días de recuperación, {len(med)} pesajes")


if __name__ == "__main__":
    main()
