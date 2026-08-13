---
name: pesaje-semanal
description: >
  Pesaje de los viernes contra la CURVA GUIA de peso (scripts/curva.py, lo que manda mientras
  haya curva) y, como contexto, las gates del plan continuo (scripts/semana.py).
  Use when: cron fitness-pesaje (vie 7:00), el usuario manda el peso del viernes, o pregunta "como va la fase".
  Don't use when: un peso suelto entre semana sin querer decision; nutricion pura.
  Outputs: veredicto de la curva (EN CURVA / ALGO ENCIMA / POR DEBAJO / FUERA / REVISAR / RAPIDO) con la cifra.
metadata: { "openclaw": { "emoji": "⚖️", "requires": { "bins": ["python3"] } } }
---

# ⚖️ Pesaje semanal → curva guía y gates

Dos herramientas con dos papeles:

- **La curva guía** (`curva.py`): el peso de cada viernes contra una curva de peso con margen. Es
  lo que manda cuando hay un plan con curva (por ejemplo, un plan de carrera: en semanas de
  volumen alto no se persigue el peso, se sigue la curva). Vive en `data/curva_peso_guia.json`.
- **Las gates del plan continuo** (`semana.py`): sin plan con fecha, el pesaje del viernes decide
  si se pasa al siguiente bloque (tabla en `planes/framework-decisiones.md`). Con una curva
  vigente, se pueden correr como contexto, pero el veredicto que se da es el de la curva.

## Correr la curva

```bash
python3 {baseDir}/scripts/curva.py          # la primera palabra es el veredicto
python3 {baseDir}/scripts/curva.py --json   # para encadenar
```

Lee el peso de CASA de `data/mediciones.csv` y la curva de `data/curva_peso_guia.json` (único
sitio con los números; también la pintan el panel y la gráfica mensual). Veredictos:
**EN CURVA** (−1,0 a +0,5 kg) · **ALGO ENCIMA** (hasta el margen) · **FUERA** (por encima del
margen, lectura suelta: vigilar el viernes siguiente) · **REVISAR** (por encima del margen y
sostenido en pesajes que abarcan ≥ 14 días ≈ 3 viernes → revisar el plan de comida, con el
profesional de `config.json` → `nutricion.profesional` si lo hay; nunca recortar comida por las
bravas en semanas de volumen) · **POR DEBAJO** (< −1,0 al ritmo previsto: va por delante, nada
que cambiar) · **RÁPIDO** (mira la VELOCIDAD, no la distancia: bajar cada semana > 0,3 kg/sem más
deprisa que la guía durante ≥ 14 días; un déficit agresivo no compensa; con la guía plana = está
comiendo poco). Una semana suelta rápida solo sale como «Ojo» en el texto: suele ser agua.

Se da la cifra tal cual; nada de «sin concluir tendencia» a ojo con el peso muy fuera de la franja.

### El formato de la curva

```json
{
  "regla": {"margen_kg": 1.5, "sostenida_dias": 14, "rapido_exceso_kg_sem": 0.3,
            "accion": "…", "accion_rapido": "…"},
  "puntos": [["YYYY-MM-DD", 84.0], ["YYYY-MM-DD", 81.5], ["YYYY-MM-DD", 79.0]]
}
```

Entre dos puntos la guía es una recta; después del último, plana. Un tramo plano es
mantenimiento (un diet break, la fase específica de un plan de carrera). La curva se pacta con el
usuario (y con su profesional, si lo tiene) y solo cambia con su OK.

**Fuentes del peso:** `casa` es la báscula de casa. Si su app también apunta el peso (llega por
Apple Health con otro nombre de fuente), ponlo en `config.json` → `pesaje.fuentes_respaldo`: vale
los días sin dato `casa`.

## Correr la decisión del plan continuo

```bash
# la fuerza (cargas) sale de memory/ — no hay CSV de series — pásala explícita:
python3 {baseDir}/scripts/semana.py --strength up        # up | flat | down
# si tienes una estimación de adherencia:
python3 {baseDir}/scripts/semana.py --strength flat --adherencia 85
```

Imprime la **gate** disparada (VERDE / MESETA / DIET BREAK / ADHERENCIA BAJA / RECOMPOSICIÓN /
DATOS INSUFICIENTES) y las 4 entradas crudas que la deciden. Es **fina**: el cálculo de fatiga lo
delega en `gate-recuperacion`, no lo reimplementa.

## Las gates

| Señal | Gate | Acción |
|-------|------|--------|
| Cintura ↓ y cargas estables/↑ | VERDE | Siguiente bloque, mismo déficit |
| Cintura estancada 2+ sem, adherencia ≥80% | MESETA | Árbol de decisiones (`planes/decision-tree-plateaus.md`) → ajustar el plan de comida |
| Cargas ↓ + recuperación PROTEGER | DIET BREAK | 1-2 sem a mantenimiento |
| Adherencia <60% | ADHERENCIA BAJA | Simplificar el bloque, no apretar |

## Reglas

1. **Peso = báscula de CASA siempre.** Una bioimpedancia de consulta es OTRA curva, nunca entra en esta tendencia.
2. La jerarquía de KPIs manda: **cintura > peso**. Si chocan, gana la cintura.
3. No reimplemento la fatiga: llamo a `gate-recuperacion`. Si cambian sus umbrales, se cambian allí.
4. Con datos insuficientes (poco pesaje de casa, sin medidas) digo «DATOS INSUFICIENTES» y pido lo que falta — **no me invento una gate**.
5. Solo recomiendo; no toco entrenos ni nada de casa por mi cuenta.
