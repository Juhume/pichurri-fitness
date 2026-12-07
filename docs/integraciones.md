# Integraciones opcionales

Nada de esto hace falta para que el agente funcione: con Telegram y los scripts del repo basta.
Cada integración añade datos o canales. Si no la montas, borra su sección de `AGENTS.md`: una
herramienta que el agente cree tener y no tiene es una herramienta que se inventa.

## Apple Health (Health Auto Export)

Es la que más cambia el sistema: los entrenos, el sueño, la FC en reposo, el peso y los pasos
entran solos, sin depender de que el usuario los dicte.

- En el iPhone, la app **Health Auto Export** con una automatización *REST API* que mande los datos
  (workouts, sleep, resting heart rate, weight, step count, active energy) en JSON a un endpoint
  que los entregue al agente como un turno (en OpenClaw, un webhook o hook del gateway: mira su
  documentación para tu versión).
- Recomendado: *Summarize* + *Time Grouping: Day* con un rango de varios días (p. ej. los últimos
  7). Así cada envío trae totales oficiales por día y una sincronización perdida se cura sola.
- Qué hace el agente con cada envío está en `AGENTS.md` → «Datos de Apple Health»: escritores
  deterministas con *upsert* por fecha (`registrar.py`, `registrar_actividad.py`), nunca filas a mano.
- Si la báscula tiene app que vuelca el peso en Salud, su nombre de fuente va en `config.json` →
  `pesaje.fuentes_respaldo`.
- Cuando el registro pasa a ser automático, pon esa fecha en `config.json` →
  `historial.fiable_desde`: la diana del panel solo cuenta desde ahí.

## ¿Está abierto el parque? (`parque-vigilancia`)

Para quien corre en un parque que se cierra por alertas meteorológicas. Un cron diario (por la
tarde) mira la previsión y, solo si trae viento fuerte o tormenta, consulta la API de alertas del
parque; escribe el estado en `data/parque_estado.txt` (`abierto`, `alerta`, `cerrado`…) y avisa
por Telegram si hoy no conviene correr allí. Si el tiempo está tranquilo, `NO_REPLY` sin gastar.

```json
"parque": {
  "nombre": "Parque de ejemplo",
  "cron": "parque-vigilancia",
  "api_alertas": "https://…"
}
```

Con `nombre` puesto, el panel enseña el estado junto al semáforo de Hoy y la auditoría vigila el cron.

**El ejemplo es Madrid.** El Ayuntamiento publica las alertas de sus parques históricos en una API
ArcGIS abierta (`ALERTAS_PARQUES`). El parque aparece por su nombre oficial en `ZONA_VERDE`:

```bash
curl -s "https://sigma.madrid.es/hosted/rest/services/MEDIO_AMBIENTE/ALERTAS_PARQUES/MapServer/0/query?where=ZONA_VERDE+LIKE+'%25<parque>%25'&outFields=ZONA_VERDE,ALERTA_DESCRIPCION,HORARIO_INCIDENCIA,FECHA_INCIDENCIA,PREVISION_APERTURA&f=json"
```

- Si la API no devuelve la fila del parque → abierto, sin alerta. Compara siempre
  `FECHA_INCIDENCIA` con hoy: puede traer alertas de otro día.
- Escala `ALERTA_DESCRIPCION` (1-6): 1 = abierto · 2 = incidencias · 3 = amarilla (precaución, se
  corre) · 4 = naranja (zonas deportivas cerradas y se recomienda no permanecer: **no correr**,
  aunque la verja siga abierta) · 5 = roja (cerrará) · 6 = cerrado. `HORARIO_INCIDENCIA` dice la
  franja afectada.
- Para correr solo importa ≥ 4: el agente lo dice en una línea y propone alternativa (cinta, otra
  ruta, mover la hora). Con ≤ 3, running normal.

En otra ciudad, la idea es la misma con su fuente de alertas; lo que el panel necesita es solo el
fichero `data/parque_estado.txt` con una palabra.

## Publicar el panel

`panel/regenerar.sh` deja `panel/panel.html` y, con `PANEL_WWW`, lo copia de forma atómica a una
carpeta servida. Cómo servirla:

- **Tailscale Serve** (solo dentro de tu tailnet, con HTTPS): sirve la carpeta con
  `tailscale serve --bg <carpeta>` (o con `--set-path /fitness` si compartes el host con más cosas;
  `tailscale serve --help` para tu versión). En el iPhone, «Añadir a pantalla de inicio» lo deja
  como una app.
- **Un servidor estático cualquiera** en la LAN: `python3 -m http.server -d <carpeta> 8080`, Caddy, nginx…
- **Home Assistant**: con `PANEL_HA_WWW` apuntando a `config/www/fitness/`, se ve en
  `http://<ha>:8123/local/fitness/index.html`. **Ojo: `/local/` no pide login**; úsalo solo en una
  red de confianza.

El panel lleva datos de salud: no lo publiques en abierto en internet.

## Home Assistant (`ha`)

`AGENTS.md` espera un pequeño wrapper `ha` en el PATH del agente, por encima de la API REST de Home
Assistant (con un token de larga duración). El repo no lo incluye; esto es lo que se le pide:

| Comando | Qué hace | Servicio de HA |
|---|---|---|
| `ha lista ver` | lista lo pendiente de la lista de la compra | `todo.get_items` (con respuesta) sobre una entidad `todo.*` |
| `ha lista añade "<item>"` | apunta algo | `todo.add_item` |
| `ha lista quita "<item>"` | lo quita (o lo marca comprado) | `todo.remove_item` / `todo.update_item` |
| `ha di "mensaje" [sala]` | aviso por voz en los altavoces (p. ej. Alexa) | un `script` tuyo que anuncie en los `media_player` |
| `ha forecast horaria\|diaria` | previsión local | `weather.get_forecasts` (con respuesta) |

`weather.get_forecasts` y `todo.get_items` solo devuelven datos si se llaman pidiendo respuesta
(`?return_response`); llamados como un servicio normal dan error.

## Calendario

El agente puede mirar huecos y crear los entrenos en el calendario con un CLI. El ejemplo de
`AGENTS.md` usa `gog` (un CLI de Google Workspace): `gog calendar events --days 7` y
`gog calendar create primary --summary … --from <ISO> --to <ISO>`. Cualquier otro CLI vale si
cambias esos comandos.

Trampa conocida: una app OAuth de Google en modo *Testing* caduca los tokens a los 7 días. Por eso
la orden es: si el CLI falla, el agente lo dice en una línea y sigue; no insiste cada semana.

## Tiempo

Open-Meteo no necesita clave. Pon la latitud y longitud del usuario en `USER.md` y el agente usa la
llamada de `AGENTS.md` → «Tiempo» para colocar los rodajes (con calor, mejor temprano o tarde).
