# Protocolo de Medidas Corporales Mensuales 📏

**Frecuencia:** 1 vez al mes (día 1 de cada mes, o lo más cerca posible)
**Objetivo:** Trackear cambios reales en composición corporal más allá del peso.
**El peso miente. La cinta métrica no.**

---

## Medidas a tomar

| # | Zona | Cómo medir | Referencia anatómica |
|---|------|------------|----------------------|
| 1 | **Pecho** | Cinta alrededor del torso a la altura de los pezones | Brazos relajados a los lados |
| 2 | **Cintura** | Cinta a la altura del ombligo | De pie, sin meter barriga, sin hinchar |
| 3 | **Cadera** | Cinta alrededor de la parte más ancha de los glúteos | De pie, pies juntos |
| 4 | **Brazo (bíceps)** | Cinta alrededor del punto más grueso del bíceps | Brazo DERECHO, relajado (no flexionado) |
| 5 | **Muslo** | Cinta alrededor del punto más grueso del muslo | Pierna DERECHA, de pie, peso repartido |

### Medida bonus (opcional pero recomendada)
| # | Zona | Cómo medir |
|---|------|------------|
| 6 | **Cuello** | Cinta justo debajo de la nuez |
| 7 | **Antebrazo** | Punto más grueso, brazo derecho |

---

## Condiciones estandarizadas

- ⏰ **Cuándo:** Por la mañana, en ayunas, post-orinar (igual que el pesaje)
- 🌡️ **Antes de:** entrenar, comer, o beber agua significativamente
- 📏 **Cinta:** Usar la MISMA cinta siempre (flexible, de costura)
- 📐 **Tensión:** Cinta pegada a la piel sin comprimir (que no se hunda)
- 🔄 **Repetir:** Medir 2 veces cada zona. Si hay >0.5cm de diferencia, medir una 3ª vez y promediar
- 📱 **Registro:** Mandar medidas al bot inmediatamente

---

## Plantilla de registro

```
📏 MEDIDAS MENSUALES — [Fecha]

Pecho: ___cm
Cintura: ___cm
Cadera: ___cm
Brazo (D): ___cm
Muslo (D): ___cm
Peso: ___kg

Notas: [cómo te ves, cómo te sientes]
```

---

## Cuándo medir

- **Cintura:** cada viernes, con el pesaje (cron `fitness-pesaje`).
- **Todas las zonas:** el día 1 de cada mes. La primera medida es la **baseline**.
- **Checkpoints:** al cerrar cada fase o mesociclo, comparar contra la baseline y contra el cierre anterior.

---

## ¿Qué esperar?

### Señales positivas
- ✅ Cintura baja → Perdiendo grasa
- ✅ Brazo/pecho sube o mantiene → Manteniendo/ganando músculo
- ✅ Muslo mantiene → No estás perdiendo pierna en el déficit
- ✅ Ratio cintura/cadera baja → Mejor "V-taper"

### Señales de alerta
- ⚠️ Cintura sube → Posible ganancia de grasa, revisar nutrición
- ⚠️ Brazo baja + cintura baja → Déficit demasiado agresivo, perdiendo músculo
- ⚠️ Todo baja → Demasiado déficit o pérdida de agua
- ⚠️ Nada cambia en 2 meses → Algo no funciona, revisar plan

---

## Historial de medidas

> **Fuente de verdad:** `data/medidas.csv` (skill `medidas`). Registrar con `medidas add --cintura ...`
> y leer tendencia/veredicto con `medidas report`. Esta tabla es solo un resumen humano opcional.

| Fecha | Pecho | Cintura | Cadera | Brazo(D) | Muslo(D) | Peso |
|-------|-------|---------|--------|----------|----------|------|
| YYYY-MM-01 | - | - | - | - | - | - |

*(Se irá rellenando mensualmente)*

---

## Material necesario

- **Cinta métrica flexible** (de costura/sastre — no la metálica de ferretería)
- Si no tiene: comprar una en cualquier mercería o Amazon (~3€)
- Alternativa: usar un cordón/cable y medir contra regla (peor pero funciona)
