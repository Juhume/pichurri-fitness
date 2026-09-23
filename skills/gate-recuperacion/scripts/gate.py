#!/usr/bin/env python3
"""Puerta de fatiga del usuario (determinista).

Lee data/recuperacion.csv (fecha,fc_reposo,sueno_h,fuente) + data/subjetivo.csv y aplica
los umbrales del plan (planes/tracking-recovery-sleep.md):
  A) FC reposo >= media de 14 dias + 5 lpm, en los ultimos 3 dias registrados
  B) media de sueno de las ultimas 4 noches < max(6.0, baseline 30 dias - 0.75)
     (privacion aguda frente a TU normal: un absoluto como 6.5 h salta demasiados dias)
  C) cargas estancadas 2 semanas (auto via cargas.py; --stall la anula)
  D) energia subjetiva (1-5): el ultimo registro de los ultimos 7 dias es <= 2
     (una cifra, semanal o cuando los sensores saltan; un dato viejo no cuenta)
Veredicto: 2+ puertas = PROTEGER, 1 = VIGILAR, 0 = NORMAL.
Hay DOS veredictos:
  - el general (A+B+C+D), que manda en el GIMNASIO;
  - el de CARRERA (A+B+D, sin la puerta C), que manda en todo lo que sea correr: las cargas de
    gym estancadas no recortan ni frenan la carrera. Con un solo veredicto, un PROTEGER hecho
    de sueno + cargas recortaria la tirada larga cuando para correr es solo VIGILAR.
Imprime SIEMPRE las cifras que disparan el veredicto (mensaje auditable).
"""
import argparse
import csv
from datetime import datetime, date
from pathlib import Path
from statistics import mean

def workspace_root():
    """Sube hasta la raiz del workspace (la que tiene SOUL.md + data/)."""
    for d in Path(__file__).resolve().parents:
        if (d / "SOUL.md").exists() and (d / "data").is_dir():
            return d
    return Path(__file__).resolve().parents[3]


CSV = workspace_root() / "data" / "recuperacion.csv"

ACCION = {
    "PROTEGER": "Reduce volumen 20-30%, nada al fallo y prioriza dormir. Deload si persiste.",
    "VIGILAR":  "No frenes aún: entrena según el plan, pero vigila la puerta abierta — si se abre una segunda, toca proteger.",
    # con un plan de carrera el gym es de mantenimiento y hay semanas de descarga:
    # «busca PRs» contradiría al plan en cuanto se leyera junto al plan de la semana
    "NORMAL":   "Luz verde: el plan de la semana, tal cual.",
}

# Lo mismo para correr: lo que un plan de carrera hace con una semana de fatiga.
ACCION_CARRERA = {
    "PROTEGER": "Semana fácil entera: rodajes con un 20-30 % menos de minutos, larga más corta y suave, sin series ni tempo. Prioriza dormir.",
    "VIGILAR":  "Solo cae la calidad (series, tempo). Rodajes y larga se hacen como en el plan, suaves por pulso (zona 2, con su tope).",
    "NORMAL":   "El plan de carrera de la semana, tal cual.",
}


def fusionar(fc_prev, sueno_prev, fc_nuevo, sueno_nuevo):
    """Fusiona dos lecturas del MISMO dia. UNICA definicion de la regla.

      - FC   : gana el primer valor no vacio.
      - Sueno: gana el MAYOR. Health Auto Export agrega el sueno solo dentro de la ventana
               de cada envio: el primero de la manana trae la noche entera y los de la tarde
               la traen RECORTADA (el sleepStart avanza, el sleepEnd queda fijo, el total
               baja). La cifra grande es la noche completa; la pequena es un fragmento, NO
               una correccion. «Gana el menor» parece prudente y deja dias infravalorados.

    Devuelve (fc, sueno, hubo_conflicto).
    """
    fc = fc_prev if fc_prev is not None else fc_nuevo
    if sueno_prev is None:
        return fc, sueno_nuevo, False
    if sueno_nuevo is None:
        return fc, sueno_prev, False
    conflicto = abs(sueno_nuevo - sueno_prev) > 0.01
    return fc, max(sueno_prev, sueno_nuevo), conflicto


def load():
    """Lee el CSV y DEDUPLICA por fecha.

    recuperacion.csv trae fechas repetidas (Apple Health reenvia). Sin deduplicar, un dia
    repetido cuenta dos veces en la media de 14 dias y en los 4 dias de sueno: el veredicto
    se calcularia sobre 3 dias creyendo que son 4.

    La regla es LA MISMA que usa el panel (panel/build_data.py) a proposito: si los dos
    difieren, el bot y el panel dirian cosas distintas del mismo dia.
      - FC   : gana el primer valor no vacio.
      - Sueno: gana el MAYOR, y el dia queda marcado como conflicto. Los envios de la
               tarde de Auto Export traen la noche recortada a su ventana de export
               (p.ej. 7.8 h completa y 3.5 h recortada -> vale 7.8).
    """
    por_fecha = {}
    conflictos = []
    load.conflictos = []
    if not CSV.exists():   # workspace recien creado: aun no ha llegado nada de Apple Health
        return []
    with open(CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                fecha = datetime.strptime(r["fecha"].strip(), "%Y-%m-%d").date()
                fc_raw = r.get("fc_reposo", "").strip()
                sueno_raw = r.get("sueno_h", "").strip()
                fc = float(fc_raw) if fc_raw else None
                sueno = float(sueno_raw) if sueno_raw else None
                if fc is None and sueno is None:
                    continue
            except (ValueError, KeyError):
                continue
            if fecha in por_fecha:
                _, fc_prev, sueno_prev = por_fecha[fecha]
                fc, sueno, conflicto = fusionar(fc_prev, sueno_prev, fc, sueno)
                if conflicto:
                    conflictos.append(fecha.isoformat())
            por_fecha[fecha] = (fecha, fc, sueno)
    load.conflictos = sorted(set(conflictos))
    return [por_fecha[k] for k in sorted(por_fecha)]


def evaluar(stall=None):
    """Evalua las 4 puertas y devuelve el resultado estructurado.

    Unico sitio donde viven los umbrales. Quien necesite el gate (la CLI de abajo,
    el panel, semana.py) llama aqui: NO se reimplementa la fatiga en otro sitio.
    Devuelve None si no hay datos suficientes.
    """
    rows = load()
    if len(rows) < 3:
        return None

    fc_rows = [r for r in rows if r[1] is not None]
    if len(fc_rows) >= 3:
        last_fc_date = fc_rows[-1][0]
        window14 = [r for r in fc_rows if (last_fc_date - r[0]).days < 14]
        mean14 = mean(r[1] for r in window14)
        umbralA = mean14 + 5
        last3 = fc_rows[-3:]
        critA = all(r[1] >= umbralA for r in last3)
        fc3 = [int(r[1]) for r in last3]
        if critA:
            estadoA = f"🔴 ABIERTA — llevas 3 días seguidos con el pulso en {umbralA:.1f} o más"
        else:
            estadoA = (f"🟢 cerrada — al día más bajo le faltan {umbralA - min(fc3):.1f} lpm "
                       "para cruzar el umbral")
        fc_line = (
            "A · FC en reposo — ¿el corazón pide tregua?\n"
            "   Se abre si los últimos 3 días están TODOS en tu media de 14 días + 5 lpm o más\n"
            "   (un pulso en reposo que no baja es fatiga acumulada, no forma física).\n"
            f"   Media 14d: {mean14:.1f} lpm ({len(window14)} días) → umbral: {umbralA:.1f}. Últimos 3: {fc3}.\n"
            f"   {estadoA}"
        )
    else:
        mean14 = None
        critA = False
        fc3 = []
        fc_line = (
            "A · FC en reposo — ¿el corazón pide tregua?\n"
            f"   Aún no puedo evaluarla: solo {len(fc_rows)} día(s) con FC y necesito 3. No abre la puerta."
        )

    # Puerta B: un absoluto de 6.5 h salta casi la mitad de los dias en quien duerme algo
    # menos de media — alarma que salta a diario no informa. Por eso mide PRIVACION AGUDA: caer claramente bajo tu propio baseline (media 30 dias
    # - 0.75 h), con suelo duro en 6.0 h. El deficit cronico va al plan semanal, no aqui.
    sleep_rows = [r for r in rows if r[2] is not None]
    if len(sleep_rows) >= 4:
        last4 = sleep_rows[-4:]
        sleep4 = mean(r[2] for r in last4)
        last_s_date = sleep_rows[-1][0]
        win30 = [r for r in sleep_rows if (last_s_date - r[0]).days < 30]
        if len(win30) >= 7:
            base30 = mean(r[2] for r in win30)
            umbralB = max(6.0, base30 - 0.75)
            regla_b = (f"   Tu baseline (30 días): {base30:.2f} h → umbral: {umbralB:.2f} h "
                       "(el mayor de: baseline − 0.75, o el suelo de 6.0).\n")
        else:
            base30 = None
            umbralB = 6.5
            regla_b = (f"   Sin baseline fiable ({len(win30)} noches en 30 días, necesito 7) "
                       "→ umbral fijo: 6.50 h.\n")
        critB = sleep4 < umbralB
        if critB:
            estadoB = f"🔴 ABIERTA — {umbralB - sleep4:.2f} h por debajo del umbral"
        else:
            estadoB = f"🟢 cerrada — margen de +{sleep4 - umbralB:.2f} h sobre el umbral"
        noches = ", ".join(f"{r[2]:.1f}" for r in last4)
        sleep_line = (
            "B · Sueño — ¿duermes bastante menos que TU normal?\n"
            "   Se abre si la media de tus últimas 4 noches cae claramente bajo tu baseline\n"
            "   personal, con suelo duro en 6.0 h. Mide privación aguda; el objetivo de dormir\n"
            "   más en general va al plan semanal, no a esta alarma.\n"
            + regla_b +
            f"   Últimas 4 noches: {noches} h → media {sleep4:.2f} h.\n"
            f"   {estadoB}"
        )
    else:
        sleep4 = None
        base30 = None
        umbralB = None
        critB = False
        sleep_line = (
            "B · Sueño — ¿duermes bastante menos que TU normal?\n"
            f"   Aún no puedo evaluarla: solo {len(sleep_rows)} noche(s) con sueño y necesito 4. No abre la puerta."
        )

    # Puerta C: si no viene --stall explicito, se calcula (cargas.py). Antes se asumia
    # cerrada siempre, asi que el gate decidia con 2 puertas de 3.
    cargas_auto = None
    if stall is None:
        try:
            import cargas
            cargas_auto = cargas.evaluar()
        except Exception:
            cargas_auto = None
    if stall is not None:
        stall_known, critC, origen = True, bool(stall), 'manual'
    elif cargas_auto is not None:
        stall_known, critC, origen = True, cargas_auto['estancado'], 'auto'
    else:
        stall_known, critC, origen = False, False, 'desconocido'

    # Puerta D: energia subjetiva, UNA cifra 1-5 (5 = a tope). No se pide cada noche: el
    # usuario la da una vez por semana (plan del domingo), cuando la pide el heartbeat porque
    # la FC o el sueno se han movido, o cuando la dice por su cuenta.
    # Se abre si el ULTIMO registro tiene <= VIGENCIA_D dias y vale <= 2. Un registro mas
    # viejo NO cuenta: ensenar un dato de hace dos semanas como si fuera de hoy engana.
    VIGENCIA_D = 7
    subj = []
    try:
        import subjetivo
        subj = subjetivo.leer()
    except Exception:
        subj = []
    hoy = date.today()
    ultD = subj[-1] if subj else None
    edadD = (hoy - ultD[0]).days if ultD else None
    if ultD and edadD <= VIGENCIA_D:
        valorD = ultD[1]
        critD = valorD <= 2
        conocidoD = True
    else:
        valorD = None
        critD = False
        conocidoD = False

    flags = int(critA) + int(critB) + int(critC) + int(critD)
    verdict = "PROTEGER" if flags >= 2 else ("VIGILAR" if flags == 1 else "NORMAL")
    # carrera: las mismas puertas SIN la C (las cargas de gym no frenan la carrera)
    flags_run = int(critA) + int(critB) + int(critD)
    verdict_run = "PROTEGER" if flags_run >= 2 else ("VIGILAR" if flags_run == 1 else "NORMAL")

    disparadores = []
    if critA:
        disparadores.append(f"FC reposo ultimos 3 dias {fc3} >= media14+5 ({mean14 + 5:.1f})")
    if critB:
        disparadores.append(f"sueno 4 noches {sleep4:.2f}h < umbral {umbralB:.2f}h")
    if critC:
        disparadores.append("cargas estancadas 2 semanas")
    if critD:
        disparadores.append(f"energia {valorD:.0f}/5 ({ultD[0].isoformat()})")

    if origen == 'auto':
        cstate = ("estancadas" if critC else "sin estancar") + f" (auto: {cargas_auto['resumen']})"
    elif origen == 'manual':
        cstate = "estancadas" if critC else "sin estancar"
    else:
        cstate = "desconocido (sin series suficientes ni --stall; no abre la puerta)"

    intro_c = (
        "C · Cargas — ¿el gym sigue progresando?\n"
        "   Se abre si llevas ~2 semanas estancado: comparo tu mejor marca de cada ejercicio\n"
        "   en los últimos 14 días contra los 14 anteriores (si nada sube con sueño y pulso\n"
        "   bien, falla el estímulo o la recuperación).\n   "
    )
    if origen == 'auto':
        carga_line = intro_c + ("🔴 ABIERTA — " if critC else "🟢 cerrada — ") + cargas_auto['resumen']
    elif origen == 'manual':
        carga_line = intro_c + ("🔴 ABIERTA — fijada a mano con --stall 1" if critC else
                                "🟢 cerrada — fijada a mano con --stall 0 (p. ej. semana de descarga)")
    else:
        carga_line = intro_c + "⚪ sin datos suficientes para calcularla → por prudencia NO abre la puerta"

    intro_d = (
        "D · Energía — ¿cómo te encuentras TÚ? (una cifra, 1-5, 5 = a tope)\n"
        f"   Se abre si tu último registro (de los últimos {VIGENCIA_D} días) es 2 o menos: detecta lo\n"
        "   que el reloj no ve (un catarro que empieza o una semana de estrés).\n   "
    )
    if conocidoD:
        dato = f"energía {valorD:.0f}/5 el {ultD[0].isoformat()} (hace {edadD} d)"
        subj_line = intro_d + ("🔴 ABIERTA — " if critD else "🟢 cerrada — ") + dato
    else:
        viejo = (f" (el último es del {ultD[0].isoformat()}, hace {edadD} d: no cuenta)"
                 if ultD else "")
        subj_line = intro_d + ("⚪ sin dato reciente → no abre la puerta" + viejo +
                               ". Se pide el domingo con el plan semanal, o si la FC/el sueño saltan.")

    return {
        "verdict": verdict, "flags": flags, "accion": ACCION[verdict],
        "disparadores": disparadores,
        "carrera": {"verdict": verdict_run, "flags": flags_run, "accion": ACCION_CARRERA[verdict_run],
                    "disparadores": [x for x in disparadores if not x.startswith("cargas")]},
        "A": {"crit": critA, "media14": mean14, "n14": len(window14) if mean14 is not None else 0,
              "ult3": fc3, "umbral": round(mean14 + 5, 1) if mean14 is not None else None,
              "datos": mean14 is not None},
        "B": {"crit": critB, "media4": round(sleep4, 2) if sleep4 is not None else None,
              "umbral": round(umbralB, 2) if umbralB is not None else None,
              "base30": round(base30, 2) if base30 is not None else None,
              "datos": sleep4 is not None},
        "C": {"crit": critC, "conocido": stall_known, "estado": cstate, "origen": origen,
              "detalle": cargas_auto},
        "D": {"crit": critD, "conocido": conocidoD,
              "valor": valorD, "vigencia": VIGENCIA_D,
              "fecha": ultD[0].isoformat() if ultD else None, "edad": edadD,
              # 'media2' se mantiene por compatibilidad con consumidores viejos del dict
              "media2": valorD},
        "lineas": [fc_line, sleep_line, carga_line, subj_line],
    }


def main():
    ap = argparse.ArgumentParser(description="Puerta de fatiga determinista")
    ap.add_argument("--stall", type=int, default=None,
                    help="1 si las cargas llevan ~2 semanas estancadas (lo sabes de memory/), 0 si no")
    args = ap.parse_args()

    g = evaluar(stall=args.stall)
    if g is None:
        n = len(load())
        print(f"datos insuficientes, n={n} (necesito >=3 dias). Pideselos al usuario, no inventes la media.")
        return

    r = g["carrera"]
    # La primera palabra DEBE ser el veredicto general: semana.py hace out.split()[0].
    print(f"{g['verdict']} — {g['flags']} de 4 puertas de fatiga abiertas · "
          f"CORRER: {r['verdict']} ({r['flags']} de 3, sin la puerta de cargas)")
    print("Cada puerta es una alarma que se ABRE cuando su dato cruza el umbral del plan.")
    print("0 abiertas → NORMAL (aprieta) · 1 → VIGILAR (ojo) · 2+ → PROTEGER (afloja)")
    print("Dos veredictos: el GENERAL (4 puertas) manda en el gimnasio; el de CORRER (A, B y D,")
    print("sin la C de cargas: las cargas de gym no frenan la carrera) manda en todo lo que sea correr.")
    for linea in g["lineas"]:
        print()
        print(linea)
    print()
    print(f"→ Gimnasio ({g['verdict']}): {g['accion']}")
    print(f"→ Correr ({r['verdict']}): {r['accion']}")


if __name__ == "__main__":
    main()
