# Framework de Decisiones Basado en Datos 🧠

**Objetivo:** Eliminar la duda. Reglas claras para saber si el plan funciona y qué hacer si no.
**Frecuencia:** Evaluar cada 2 semanas (coincide con pesajes de viernes)

---

## Variables de entrada

| Variable | Fuente | Frecuencia |
|----------|--------|------------|
| **Peso** | Báscula viernes 7AM | Semanal |
| **Fuerza** | PRs y progresión de cargas | Cada sesión |
| **Medidas** | Cinta métrica | Mensual |
| **Fotos** | Protocolo estandarizado | Mensual |
| **Sueño** | Auto-reporte check-in | Diario |
| **Energía** | Auto-reporte check-in (1-10) | Diario |
| **Adherencia** | Gym + running completados | Semanal |
| **Hambre** | Auto-reporte (1-10) | Diario |

---

## Reglas de decisión

### 🟢 ESCENARIO 1: Todo va bien — MANTENER
**Señales:**
- Peso baja 0.3-0.7kg/semana (media de 2 semanas)
- Fuerza se mantiene o sube ligeramente
- Medidas: cintura baja, brazo/pecho mantiene
- Energía ≥ 6/10
- Adherencia ≥ 80% de la diana semanal vigente (la de la fase del plan, o `config.json` → `objetivo_semanal`)

**Acción:** No tocar nada. El plan funciona. Seguir.

---

### 🟡 ESCENARIO 2: Recomposición — PACIENCIA
**Señales:**
- Peso ESTANCADO (±0.3kg en 2+ semanas)
- Fuerza SUBE (nuevos PRs)
- Medidas: cintura baja o igual, brazo/pecho sube
- Fotos: se ve mejor

**Acción:** 
- ✅ Esto es RECOMPOSICIÓN — el mejor escenario posible
- ✅ No cambiar nada
- ✅ Confiar en el proceso (el espejo > la báscula)
- 📅 Si sigue >4 semanas sin bajar peso Y cintura no baja → pasar a Escenario 4

---

### 🟠 ESCENARIO 3: Perdiendo músculo — AJUSTAR
**Señales:**
- Peso baja rápido (>1kg/semana sostenido)
- Fuerza BAJA (no llega a los pesos de antes)
- Medidas: brazo baja, cintura baja poco
- Energía < 5/10 sostenida
- Hambre > 8/10 constante

**Acción:**
1. Subir calorías 200kcal (añadir HC, no grasa)
2. Reducir cardio extra en 1 sesión
3. Priorizar sueño (8h mínimo)
4. Revisar proteína (¿llega a 1.8-2g/kg?)
5. Si sigue 2+ semanas → revisar el plan de comida (con el profesional, si lo hay)

---

### 🔴 ESCENARIO 4: Estancado total — INTERVENIR
**Señales:**
- Peso estancado >3 semanas
- Fuerza estancada o baja
- Medidas sin cambio
- Fotos: se ve igual

**Acción (escalonada, no todo a la vez):**
1. **Primero:** ¿Está siendo adherente? Si no → el problema es adherencia, no el plan
2. **Segundo:** Reducir 150-200kcal (quitar HC de la cena)
3. **Tercero:** Añadir 1 sesión de cardio LISS (30 min caminata)
4. **Cuarto:** Si aún nada → considerar refeed day (1 día/semana a mantenimiento)
5. **Quinto:** Si >6 semanas estancado → diet break de 1-2 semanas a mantenimiento

---

### 🔵 ESCENARIO 5: Sobrentrenamiento / Burnout — FRENAR
**Señales:**
- Fuerza baja en TODOS los ejercicios
- Energía < 4/10 sostenida >1 semana
- Sueño < 6h o mala calidad constante
- Motivación nula (no quiere ir al gym)
- Articulaciones molestan
- Frecuencia cardíaca en reposo elevada

**Acción:**
1. Programar deload inmediato (3-5 días)
2. Bajar volumen 50% la semana siguiente
3. Revisar sueño: ¿algo lo está afectando?
4. Revisar estrés: ¿trabajo, vida personal?
5. **No culparse** — el cuerpo habla, hay que escuchar

---

### 🟣 ESCENARIO 6: Adherencia baja — SIMPLIFICAR
**Señales:**
- <50% de sesiones completadas en 2+ semanas
- Saltarse comidas del plan regularmente
- No reportar al bot

**Acción:**
1. **NO añadir más cosas** — el problema no es el plan, es la carga
2. Reducir a 3 días gym (Full body A / Upper / Lower) temporalmente
3. Simplificar nutrición (3 reglas: proteína, verdura, agua)
4. Buscar el POR QUÉ: ¿horarios? ¿aburrimiento? ¿ansiedad?
5. Cuando adherencia vuelva a >80% por 2 semanas → volver a 4 días

---

## Flowchart rápido (cada 2 semanas)

```
¿Adherencia > 80%?
├── NO → Escenario 6 (simplificar)
└── SÍ → ¿Peso baja 0.3-0.7kg/sem?
    ├── SÍ → ¿Fuerza se mantiene?
    │   ├── SÍ → 🟢 Mantener
    │   └── NO → 🟠 Escenario 3 (subir kcal)
    └── NO → ¿Fuerza sube?
        ├── SÍ → 🟡 Recomposición (paciencia)
        └── NO → ¿Energía/sueño bien?
            ├── NO → 🔵 Escenario 5 (frenar)
            └── SÍ → 🔴 Escenario 4 (intervenir)
```

---

## Cuándo escalar al profesional de nutrición (si lo hay; si no, a revisar el plan de comida con calma)

- Peso baja >1kg/semana durante 3+ semanas
- Peso sube sin explicación durante 3+ semanas
- Señales de deficiencia nutricional (uñas, pelo, fatiga extrema)
- Antes de cambiar macros de forma significativa
- Siempre que haya duda

---

*Basado en: Helms et al. "Muscle & Strength Pyramids", Israetel "Scientific Principles of Hypertrophy Training"*
