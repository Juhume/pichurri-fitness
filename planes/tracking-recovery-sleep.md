# Tracking de Sueño y Recovery 😴

**Objetivo:** Integrar sueño y recuperación en los check-ins diarios.
**El rendimiento en el gym se construye FUERA del gym.**

---

## Check-in nocturno ampliado (22:30)

El check-in diario ahora incluye estas preguntas adicionales:

### Preguntas de recovery
```
📋 CHECK-IN NOCTURNO

1. ¿Qué entrenaste hoy? (o día de descanso)
2. ¿Qué comiste? (resumen rápido)
3. ¿Cuánta agua bebiste? (vasos/litros aprox)
4. SUEÑO anoche: ¿cuántas horas dormiste? (aprox)
5. CALIDAD sueño: 1-10 (1=fatal, 10=perfecto)
6. ENERGÍA hoy: 1-10
7. ESTRÉS hoy: 1-10 (1=zen, 10=al límite)
8. ¿Alguna molestia física? (articular, muscular)
9. Nota libre (algo que quieras comentar)
```

### Versión rápida (si tiene prisa)
```
📋 CHECK-IN RÁPIDO
Sueño: __h | Calidad: __/10 | Energía: __/10 | Estrés: __/10
Entreno: [sí/no] | Molestias: [sí/no]
```

---

## Métricas de sueño a trackear

| Métrica | Fuente | Objetivo |
|---------|--------|----------|
| Horas de sueño | Auto-reporte / Apple Watch | 7-8h mínimo |
| Calidad (1-10) | Auto-reporte | ≥ 7/10 media semanal |
| Hora de acostarse | Auto-reporte | ≤ 23:30 entre semana |
| Hora de despertar | Auto-reporte | Consistente (±30min) |

---

## Banderas de alerta

### 🟡 Alerta leve (1 semana)
- Media de sueño < 7h
- Calidad media < 6/10
- Energía media < 6/10

**Acción:** Recordar importancia del sueño. Sugerir higiene del sueño.

### 🔴 Alerta seria (2+ semanas)
- Media de sueño < 6h
- Calidad media < 5/10
- Energía media < 5/10
- Estrés medio > 7/10

**Acción:**
1. Reducir volumen de entrenamiento 20%
2. Eliminar intervalos (solo zona 2)
3. Priorizar sueño sobre entreno (mejor dormir 8h que entrenar con 5h de sueño)
4. Sugerir: sin pantallas 30min antes de dormir
5. Si es estrés laboral/personal → ajustar expectativas del plan

---

## Reglas de ajuste por recovery

| Recovery score (media semanal) | Ajuste |
|-------------------------------|--------|
| Energía ≥ 7, Sueño ≥ 7h, Estrés ≤ 5 | **Push it** — buscar PRs, volumen al máximo |
| Energía 5-7, Sueño 6-7h, Estrés 5-7 | **Normal** — plan estándar |
| Energía < 5, Sueño < 6h, Estrés > 7 | **Back off** — reducir volumen 20-30%, nada al fallo |

---

## Registro semanal (lo rellena el bot)

```
📊 RESUMEN SEMANAL RECOVERY — Semana __

| Día | Sueño (h) | Calidad | Energía | Estrés | Molestias |
|-----|-----------|---------|---------|--------|-----------|
| Lun |           |         |         |        |           |
| Mar |           |         |         |        |           |
| Mié |           |         |         |        |           |
| Jue |           |         |         |        |           |
| Vie |           |         |         |        |           |
| Sáb |           |         |         |        |           |
| Dom |           |         |         |        |           |

Media sueño: __h | Media calidad: __/10 | Media energía: __/10 | Media estrés: __/10
```

---

## Consejos de higiene del sueño (para recordar cuando haga falta)

1. **Hora fija** de acostarse y levantarse (±30min)
2. **Sin pantallas** 30 min antes de dormir (o modo nocturno)
3. **Habitación fría** (18-20°C ideal)
4. **Oscuridad total** (persianas, antifaz si necesario)
5. **Cafeína:** Última toma antes de las 14:00
6. **No entrenar** después de las 21:00 si afecta al sueño
