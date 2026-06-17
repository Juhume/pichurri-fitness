---
name: medidas
description: >
  Registra y sigue las medidas corporales del usuario (CINTURA = KPI #1) en data/medidas.csv:
  delta de cintura vs la anterior, tendencia mensual, ratio cintura/cadera (V-taper) y veredicto.
  Use when: el usuario manda medidas mensuales o una cintura suelta, en el checkpoint de dia 1, o al
  evaluar si una fase esta funcionando.
  Don't use when: peso/grasa de bascula (eso es mediciones.csv + grafica-progreso.py); una
  bioimpedancia de consulta (no son medidas de cinta).
  Outputs: fila nueva en data/medidas.csv + delta/tendencia/ratio + veredicto del protocolo.
metadata: { "openclaw": { "emoji": "📏", "requires": { "bins": ["python3"] } } }
---

# 📏 Medidas (la cintura es el KPI #1)

*El peso miente, la cinta no.* La cintura manda por encima del peso en la jerarquía del plan, y
un KPI que no está en ningún CSV no se sigue: se recuerda. Esta skill lo apunta de verdad.

## Registrar medidas

Protocolo (`planes/protocolo-medidas-corporales.md`): en ayunas, misma cinta. **Mide 2 veces cada
zona; si difieren >0.5 cm, mide una 3ª y promedia ANTES de registrar.** Solo la cintura es obligatoria;
el resto, si las tiene.

```bash
# (valores de ejemplo)
python3 {baseDir}/scripts/medidas.py add --cintura 85.0 \
  --pecho 100 --cadera 98 --brazo 35 --muslo 57 --peso 80.0 --notas "dia 1 del mes"

# una cintura suelta también vale:
python3 {baseDir}/scripts/medidas.py add --cintura 84.5
```

## Leer tendencia y veredicto

```bash
python3 {baseDir}/scripts/medidas.py report
```

Da: última cintura, Δ vs la anterior, tendencia ~mes, ratio cintura/cadera y el veredicto
(cintura baja = grasa↓ ✅ / sube = ⚠️ revisar nutrición / brazo↓+cintura↓ = déficit agresivo ⚠️),
más el peso de báscula de casa para cruzar.

## Reglas

1. **`fuente=casa`** por defecto; una bioimpedancia de consulta NO entra aquí ni se mezcla con la cinta.
2. **Nunca** meto medidas de cinta en `mediciones.csv` (eso es composición de báscula: peso/grasa) — son series distintas.
3. Aplico la regla de las 2 lecturas (>0.5 cm → 3ª y promedio) **antes** de llamar a `add`.
4. `data/medidas.csv` es la fuente de verdad del historial; la tabla markdown del protocolo queda para el usuario.
5. Primera medida = baseline, sin tendencia.
