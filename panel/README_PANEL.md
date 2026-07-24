# El panel — generador

Panel web del entrenamiento construido desde los datos del bot. Es un único HTML autocontenido:
`build_data.py` calcula `data.json`, `ensamblar.py` lo inyecta en `panel_template.html` y sale
`panel.html`, que se abre tal cual en el navegador (no necesita servidor). Para verlo desde el
móvil hay que servirlo en algún sitio: opciones en `docs/integraciones.md`.

Título y subtítulo: `config.json` → `panel`. El resto de lo personal (zonas de pulso, ruta de
«Curiosos», fechas del historial…) también sale de `config.json`; ver la tabla del README.

## Cómo se regenera

1. `build_data.py` (con `FITNESS_DIR` apuntando al workspace del agente; por defecto, la carpeta
   padre de `panel/`) → `data.json`: alias de ejercicios, conversión kg/lado → totales con barra
   de 20 kg, semanas ISO, PRs computados contra `prs.csv`, gate de recuperación, curva de peso,
   plan de carrera, auditoría y crons en vivo.
2. `ensamblar.py` inyecta `data.json`, el título y las fuentes en base64 (`fonts_b64.json`,
   opcional) en los marcadores `__DATA__`, `__TITULO__`, `__TITULO_CORTO__`, `__SUBTITULO__` y
   `__F_*__` de `panel_template.html` → `panel.html`.
3. `regenerar.sh` hace los dos pasos y, si se definen, copia `panel.html` de forma atómica a la
   carpeta servida (`PANEL_WWW`) y a una segunda (`PANEL_HA_WWW`, p. ej. el `www` de Home Assistant).

La puerta de cargas del gate lee el `data.json` anterior, así que la primera vez hay que correr
`build_data.py` dos veces (la primera la enseña «sin datos»).

### Regenerar con cada dato nuevo (opcional, systemd)

Un timer horario basta. Si además quieres que el panel cambie en cuanto el bot escribe un dato,
una unidad `.path` de systemd (de usuario) puede vigilar `data/` y lanzar la regeneración. Ejemplo
(ajusta las rutas a tu workspace):

```ini
# ~/.config/systemd/user/fitness-panel.service
[Service]
Type=oneshot
# espera 30 s para agrupar la ráfaga de un envío de Apple Health
ExecStartPre=/bin/sleep 30
ExecStart=%h/fitness/panel/regenerar.sh
Environment=PANEL_WWW=%h/www/fitness

# ~/.config/systemd/user/fitness-panel.timer      (red de seguridad: cada hora)
[Timer]
OnCalendar=hourly
[Install]
WantedBy=timers.target

# ~/.config/systemd/user/fitness-panel.path       (con cada dato nuevo)
[Path]
PathChanged=%h/fitness/data/sesiones.jsonl
PathChanged=%h/fitness/data/plan_semana.json
PathChanged=%h/fitness/data/recuperacion.csv
PathChanged=%h/fitness/data/mediciones.csv
[Install]
WantedBy=default.target
```

`systemctl --user enable --now fitness-panel.timer fitness-panel.path`. Mientras el servicio
espera, más cambios no lo relanzan. `regenerar.sh` no escribe en `data/`, así que no hay bucle.

### Fuentes (opcional)

Sin `fonts_b64.json` el panel usa la fuente del sistema. Para tener Barlow y Barlow Condensed
(SIL OFL) dentro del HTML, baja los cuatro `.woff2` (Barlow 400 y 600, Barlow Condensed 600 y 800)
y, desde `panel/`:

```bash
python3 -c 'import base64, json, sys; claves = ["Barlow|400", "Barlow|600", "Barlow Condensed|600", "Barlow Condensed|800"]; json.dump({k: base64.b64encode(open(f, "rb").read()).decode() for k, f in zip(claves, sys.argv[1:])}, open("fonts_b64.json", "w"))' \
  barlow-400.woff2 barlow-600.woff2 barlow-condensed-600.woff2 barlow-condensed-800.woff2
```

### Histórico anterior al bot (opcional)

Si el agente ya llevaba diarios en `memory/` antes de escribir `data/sesiones.jsonl`, se pueden
pasar a JSON estructurado una sola vez con el esquema de `instrucciones_extraccion.md`
(`panel/extract_*.json`, no versionados). `build_data.py` los lee y, a partir del último día
extraído, toma `data/sesiones.jsonl`. Sin extractos, todo sale de `sesiones.jsonl`.

## El gate NO se calcula aquí

`build_data.py` importa `skills/gate-recuperacion/scripts/gate.py` y llama a `evaluar()`. Ese script
es el ÚNICO sitio donde viven los umbrales de las **4 puertas** y también el único que deduplica
`recuperacion.csv`. Si hay que tocar una regla, se toca ahí y el panel se entera solo:

- **A · FC en reposo**: las 3 últimas lecturas ≥ media de 14 días + 5 lpm.
- **B · Sueño**: media de 4 noches < max(6,0, baseline 30 días − 0,75) — umbral PERSONAL, no un 6 ni
  un 6,5 fijos (el gráfico de sueño pinta el de hoy: `gate.sueno_umbral`).
- **C · Cargas**: estancadas 2 semanas (calculado con `cargas.py`; `--stall` lo anula).
- **D · Energía**: una cifra 1-5; se abre si el último registro de ≤ 7 días es ≤ 2. Un dato viejo no cuenta.

Deduplicación de `recuperacion.csv` (misma regla en bot y panel, en `gate.fusionar()`):
- **FC**: gana el primer valor no vacío.
- **Sueño**: gana el **MAYOR**. Los envíos de la tarde de Health Auto Export traen la noche
  recortada a su ventana; la cifra pequeña es un fragmento, no una corrección.

Un veredicto escrito como literal en `build_data.py` haría que el semáforo dijera lo mismo para
siempre, con los datos que fuera.

## Plan de carrera (opcional)

`data/plan_carrera.json` es la copia legible por máquina del plan de carrera: la carrera (`nombre`,
`fecha`, `km`, `objetivo`), las fases (con su diana semanal, p. ej. 3+3, 2+4 en la específica, 1+3
en el taper, y su volumen orientativo), la escalera de la larga por lunes, los hitos y,
opcionalmente, la zapatilla (`modelo`, `desde`, `aviso_km`). El formato completo es el que escribe
`example/generar_datos.py`. `build_data.py` construye con él `DATA.plan_carrera` (semanas con lo
hecho: km, larga, salto % sobre la última semana normal, ausencias; semana actual y siguiente;
salidas previstas leídas de `plan_semana.json`). El bot lo lee también en el plan del domingo.

Las fases salen del calendario del plan y la en curso se corta en `ULTIMO_DATO`: si dependieran de
que el bot las apuntara a mano, el panel se quedaría en la fase 0 semanas después de empezar la
siguiente. Las etapas anteriores al plan van, si se quieren, en `fases_previas` (con `label`,
`corto`, `s`, `e`, `tone`: `trabajo` | `descarga` | `reset` | `off`, y `detalle`).

**Sin `plan_carrera.json`**, el panel esconde «Camino a la carrera» y «Tirada larga, semana a
semana», la diana semanal sale de `config.json` → `objetivo_semanal` y «Curiosos» cuenta desde el
primer dato.

## Curva de peso guía

Los números viven en `data/curva_peso_guia.json`; el veredicto (EN CURVA / ALGO ENCIMA / POR DEBAJO /
FUERA / REVISAR / RÁPIDO) lo da `skills/pesaje-semanal/scripts/curva.py`. `build_data.py` los
importa (`DATA.curva_peso`) y el panel solo los pinta: línea discontinua con su pasillo de ±margen
en el gráfico de peso y «± kg vs curva guía» en la tarjeta de peso de Hoy.

## Las vistas

- **Hoy**: la sesión del día como titular y el semáforo del gate como condición (dos veredictos:
  gimnasio y correr); «Camino a la carrera» (perfil de etapa: la silueta es la escalera de la
  larga, fases debajo, banderines de hitos que esquivan solapes, marca de hoy, cuentas atrás y la
  metáfora «vas por el km X»); la semana en discos; últimas sesiones; vitales con sparkline; un
  «dato del día» que rota a diario y los avisos ordenados por gravedad.
- **Entreno**: running arriba — «Tirada larga, semana a semana» (prevista contra hecha), «Km por
  semana» con la franja de la fase y ▼ en saltos de más del 10 %, y «¿Funciona la base?» (ritmo de
  cada rodaje fácil llevado a un pulso fijo: ritmo × FC ÷ `running.fc_referencia`). Debajo el gym
  (% de la última sesión sobre la mejor) y el muro de récords plegado.
- **Cuerpo**: peso con conmutador «Curva guía» / «Todo»; cintura, energía, FC en reposo, sueño y molestias.
- **Curiosos**: novedades que salen solas al cruzar umbrales (cifras redondas de km y toneladas,
  récords de larga, semana, pasos y calor) y los km corridos llevados a una ruta
  (`config.json` → `ruta_curiosos`; por defecto, el Camino de Santiago francés), con equivalencias
  marcadas como aproximadas.
- **Registro**: calendario, dianas por semana (viajes en gris) y la historia del programa, que sale
  de las fases.
- **El bot**: hallazgos de `skills/auditoria-datos` con su antigüedad y la tabla de crons en vivo.

## La tabla de crons se consulta en vivo

`DATA.crons` sale de `openclaw cron list --all --json` en cada regeneración, filtrada a los del
agente (`config.json` → `crons.prefijo`, más el del parque si está configurado). Si el gateway no
responde, queda `None` y el panel dice que no pudo comprobarlo en vez de enseñar una foto vieja.
Ojo: bajo systemd el PATH es mínimo y `openclaw` lleva shebang `env node`, así que hay que meter
el bin de node en el PATH del subprocess (ya está hecho) o la tabla sale vacía cada hora.

Una tabla de crons escrita a mano afirmaría que un cron está activo aunque no se haya ejecutado nunca.

## Fechas: NO escribir ninguna a mano

`build_data.py` calcula `INICIO` (el primer dato, o `historial.inicio`) y `ULTIMO_DATO` (último día
con sesión, medición o recuperación, acotado a hoy), y de ahí salen el periodo, los días totales,
el fin de la fase en curso, el bucle de semanas ISO y el de huecos. Con una fecha escrita a mano,
el panel se regeneraría cada hora pero seguiría midiendo contra ella: la semana en curso no
existiría y sus sesiones se descartarían en silencio. Si añades un cálculo con fecha, sácala de
`ULTIMO_DATO` / `INICIO`.

El front usa `DATA.corte` (= `ULTIMO_DATO`), **no** `DATA.generado`: `generado` es la fecha de
compilación y la regeneración corre haya datos nuevos o no, así que siempre es hoy y el aviso de
«datos rancios» no saltaría jamás aunque el bot dejara de registrar. `generado` solo vale para el pie.

## Decisiones de datos que conviene recordar

- sentadilla/muerto/buenos días: kg/lado → total = 2×lado + 20 (barra). Prensa y gemelos en prensa:
  2×lado (sin barra). Mancuernas: por mano. Poleas: placa tal cual.
- hip thrust a veces llega como «kg/lado»: es barra (kg totales).
- «remo polea alta» == jalón al pecho (misma polea).
- recuperacion.csv trae duplicados: deduplicar por fecha (sueño: quedarse con el mayor, ver arriba).
- sesiones.jsonl: dos carreras con misma fecha, km y minutos son la misma (se cuenta una).
- Un registro antiguo mal apuntado (otro nombre, otra unidad) se corrige sin tocar los diarios:
  `config.json` → `correcciones`.
- OJO al extraer diarios: los parciales de mediodía (`YYYY-MM-DD-HHMM.md`) pueden meter sesiones
  fantasma que el diario final corrige. Contrastar cada día con su diario DEFINITIVO.
