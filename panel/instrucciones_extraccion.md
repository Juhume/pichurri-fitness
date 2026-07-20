# Instrucciones de extracción — diarios antiguos del agente

> Solo hace falta si el agente ya llevaba diarios en `memory/` antes de escribir
> `data/sesiones.jsonl`. Es el prompt para un agente extractor: lee un lote de diarios y escribe
> `panel/extract_0N.json` (uno por lote; `build_data.py` lee todos los `extract_0*.json`).

Eres un extractor de datos. Vas a leer diarios markdown escritos por un bot de fitness (formatos MUY heterogéneos según la época) y producir UN único archivo JSON con datos estructurados. NO inventes nada: extrae solo lo que está escrito.

## Salida

Escribe con la herramienta Write un archivo JSON (la ruta te la dan en el prompt) que sea un ARRAY de objetos día, uno por archivo leído (si un archivo no aporta nada — p.ej. solo charla operativa del bot — incluye el día igualmente con sessions:[] y day_summary breve). Orden cronológico.

## Esquema por día

```json
{
  "date": "YYYY-MM-DD",              // fecha del archivo (del nombre)
  "day_summary": "frase corta de qué pasó (entreno X / descanso / solo nutrición / charla operativa...)",
  "sessions": [
    {
      "kind": "gym" | "running" | "otro",   // otro = cualquier otro deporte (pádel, natación…)
      "name": "Upper A" | "Upper B" | "Lower A" | "Lower B" | "Full body" | "Zona 2" | "Intervalos" | "Sprint" | "desconocido",
      "status": "completada" | "parcial" | "prescrita_sin_confirmar",
      "session_date": "YYYY-MM-DD",  // SOLO si el texto dice claramente que el entreno fue OTRO día distinto al del archivo; si no, omite el campo
      "exercises": [
        {
          "name": "nombre del ejercicio tal cual aparece (en minúsculas)",
          "sets_reps": "4x8",         // notación tal cual: "4x8", "3x8-10", "3x10 + 1x8", "3x45s"...
          "weights": [54, 59, 64, 68, 73],  // pesos numéricos por serie si se pueden leer (flechas 54→59→64, barras 27.5/30/32.5, listas...). [] si peso corporal o no consta.
          "weight_unit": "kg" | "kg/lado" | "kg/mano" | "bw" | "desconocido",
          "top_weight": 73,           // mayor peso de ese día en ese ejercicio; null si bw/desconocido
          "is_pr": false,             // true SOLO si el texto lo marca como PR/récord
          "note": ""                  // SOLO si hay algo relevante (molestia, récord, recorte de series, técnica). Breve. Omite si vacío.
        }
      ],
      "running": {                    // solo para kind=running; incluye solo campos presentes
        "km": 8.05, "duracion_min": 48, "ritmo_min_km": "5:58", "fc_media": 152, "tipo": "zona2"
      }
    }
  ],
  "peso_kg": 80.0,                    // solo si ese día se registró un pesaje corporal (báscula)
  "molestias": ["<zona>, <qué molesta y con qué ejercicio>"],  // dolores/lesiones/incidencias físicas mencionadas ese día; omite si no hay
  "eventos": ["revisión del plan de comida", "empieza deload", "diet break", "PR 10 km"],  // hitos relevantes no rutinarios; omite si no hay
  "week_tracking": {"gym": "3/4", "running": "1/2"},  // si el archivo menciona el acumulado semanal; omite si no
  "nutricion": "ok" | "parcial" | "off"  // SOLO si el archivo permite juzgar la adherencia nutricional de ese día; omite si no consta
}
```

## Reglas críticas

1. **Unidades de peso — NO conviertas nunca.** Registra la unidad tal cual: "45 kg/lado" o "kg por lado" → weight_unit "kg/lado", top_weight 45. "25kg/mano" o "kg por mano" → "kg/mano". "110kg total" o sin apellido → "kg". Peso corporal/BW/dominadas sin lastre → "bw". La conversión la hago yo después.
2. **Progresiones dentro de sesión**: "54→59→64→68→73kg" o "90/110/110" o series enumeradas en sub-bullets → array weights en orden.
3. **Sesiones prescritas vs hechas**: si el bot solo PAUTA el entreno (plan para mañana, "queda prescrito...") y no hay confirmación de ejecución, status "prescrita_sin_confirmar". Si hay confirmación parcial ("completó 3 de 6"), "parcial".
4. **Archivos de sesión con timestamp** (p.ej. `YYYY-MM-DD-HHMM.md`): son volcados de conversación. Extrae SOLO datos de entreno/medidas que no estén ya en el archivo del día normal; si no aportan nada nuevo, day_summary "volcado de sesión sin datos nuevos" y sessions [].
5. **Workouts vía Apple Health** ("Traditional Strength Training", "Outdoor Run"...): son sesiones reales. kind según tipo; si el texto identifica el bloque ("correspondió a Lower B"), usa ese name. Extrae km/FC/duración para running. Si lista ejercicios con pesos, extráelos.
6. **Duplicados dentro del día**: si el mismo entreno aparece narrado dos veces (en vivo + resumen), extráelo UNA vez con los datos más completos.
7. **PRs**: is_pr true solo si el texto lo celebra como PR/récord/primera vez. También añádelo a "eventos" si es un hito (PR de distancia, etc.).
8. **No te dejes ejercicios**: core/planchas/gemelos cuentan como ejercicios. Elevaciones, face pulls, todo.
9. **JSON válido estricto**: sin comentarios, sin comas finales. Números con punto decimal. Strings en español, minúsculas para nombres de ejercicio.

## Retorno

Tu mensaje final: SOLO un resumen de 3-5 líneas — nº de días procesados, nº de sesiones gym/running extraídas, nº de ejercicios totales, y cualquier rareza del formato que te haya costado (para que el orquestador la revise). NO pegues el JSON en el mensaje.
