# Protocolo de Fotos de Progreso 📸

**Frecuencia:** Día 1 de cada mes (mismo día que medidas)
**Objetivo:** Documentación visual del progreso. Las fotos no mienten.

---

## Fotos obligatorias (4 fotos)

| # | Pose | Descripción |
|---|------|-------------|
| 1 | **Frontal relajado** | De frente, brazos a los lados, postura natural |
| 2 | **Frontal doble bíceps** | De frente, flexionando ambos brazos (clásica) |
| 3 | **Lateral** | Perfil derecho, brazos a los lados |
| 4 | **Espalda relajado** | De espaldas, brazos a los lados |

### Fotos opcionales (si hay ganas)
| # | Pose | Para qué |
|---|------|----------|
| 5 | Lateral flexionado | Ver grosor de brazo/pecho |
| 6 | Espalda doble bíceps | Ver espalda + definición |
| 7 | Piernas (frontal) | Desarrollo cuádriceps |

---

## Condiciones estandarizadas

### Timing
- ⏰ **Cuándo:** Mañana, ayunas, post-orinar (mismo momento que medidas)
- 🚫 **NO después de:** entrenar, comer mucho, tomar creatina del día, o ducharse (la piel cambia)

### Ropa
- Bañador/slip/boxer corto (siempre el MISMO)
- Sin camiseta

### Iluminación
- Luz natural si es posible (ventana de frente)
- Si artificial: siempre la MISMA luz, en el MISMO sitio
- **NUNCA:** Flash directo (aplana todo) ni luz cenital dura (crea sombras falsas)

### Posición
- Misma distancia a la cámara (~2 metros)
- Cámara a la altura del pecho/ombligo
- **Truco:** Marcar con cinta/referencia en el suelo dónde ponerse
- Fondo limpio (pared blanca ideal, o siempre el mismo sitio)

### Cámara
- Cámara trasera del móvil (mejor calidad que la frontal)
- Temporizador de 10 segundos o pedir a alguien que haga la foto
- Si solo: apoyar el móvil y usar timer
- Modo retrato OFF (queremos la foto real, no procesada)

---

## Plantilla de envío

```
📸 FOTOS PROGRESO — [Fecha]

[4 fotos]

Peso del día: ___kg
Sensación: [cómo me veo / cómo me siento]
```

---

## Cuándo

- El **día 1 de cada mes** (cron `fitness-foto-progreso`). La primera es la **foto de referencia**.
- Al cerrar cada fase o mesociclo, la foto de ese mes es la que se compara con la de referencia.

---

## Comparación

- El bot guardará todas las fotos y hará comparativa visual
- Comparar SIEMPRE con la misma pose (frontal relajado con frontal relajado)
- No comparar fotos con distinta luz/hora → engaña
- La mejor comparación: la de referencia contra la de hace 3 meses y la de hoy (mismas condiciones)

---

## Privacidad

- Las fotos se quedan en el chat privado con el bot
- No se comparten con nadie
- Son SOLO para tracking personal
