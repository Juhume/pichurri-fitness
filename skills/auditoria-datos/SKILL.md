---
name: auditoria-datos
description: >
  Audita MIS PROPIOS datos de forma determinista: si prs.csv va por detras de lo que
  levanta el usuario, si la cintura se sigue sin apuntar, si el pesaje del viernes llego,
  si recuperacion.csv tiene duplicados o le falta la FC, y si mis crons corrieron.
  Lleva ademas cuanto tiempo lleva ABIERTO cada problema, para escalar en vez de repetir.
  Use when: en el plan del domingo (obligatorio), cuando el usuario pregunte si puede fiarse
  de los datos, o antes de un informe mensual.
  Don't use when: para decidir el entreno de hoy (eso es gate-recuperacion).
  Outputs: hallazgos por gravedad, con su coste, su arreglo, los dias que llevan abiertos
  y el nivel de escalado (nuevo / insistir / bloqueante).
metadata: { "openclaw": { "emoji": "🔍", "requires": { "bins": ["python3"] } } }
---

# 🔍 Auditoría de mis datos

Soy buen coach y mal archivero. Esto es lo que me da ojos sobre lo segundo.

El caso que lo justifica: un PR batido puede pasar **meses** sin llegar a `prs.csv` (la marca real,
muy por encima de la apuntada) hasta que alguien lo ve mirando a mano. Mientras, el informe
mensual sale con una marca falsa.

## Correrla

```bash
python3 {baseDir}/scripts/auditar.py          # informe legible
python3 {baseDir}/scripts/auditar.py --json   # para encadenar
```

Lee `panel/data.json`, que ya cruza diarios, CSVs y series unificadas. **No recalcula nada por su
cuenta**: si ese fichero falta o lleva más de 2 días sin regenerarse, lo dice y no opina — que es
justo lo que hay que hacer cuando no sabes.

## Escalar, no repetir

Guarda en `data/auditoria_estado.json` desde cuándo está abierto cada problema. Un crítico que se
repite igual cada semana deja de leerse; por eso el tono cambia con la edad:

| Días abierto | Nivel | Cómo lo digo |
|---|---|---|
| < 7 | `nuevo` | lo menciono y sigo |
| 7–21 | `insistir` | lo digo **con el coste concreto**: no "falta la cintura", sino "llevo 2 semanas decidiendo gates sin el KPI nº 1" |
| > 21 | `bloqueante` | lo declaro **bloqueante** con su coste. Con un plan de carrera las fases van por calendario: no frena el cambio de fase, frena la decisión que dependa de ese dato |

Cuando un problema se arregla desaparece del estado y la auditoría lo dice en la última línea
(«Resueltos desde la última auditoría»). Eso también se cuenta: cerrar cosas motiva más que
recordarlas.

## Qué mira

- **PRs**: `prs.csv` contra las series reales (`prs_sin_registrar` del panel).
- **Pesaje**: los últimos 4 viernes EN CASA (los de viaje, según `data/ausencias.json`, salen como `fuera` y no cuentan) — `ok` (peso + cintura), `solo_peso` o `falta`. Solo es hallazgo si faltan **2 o más pesos** (sin peso no hay veredicto de la curva guía).
- **Cintura** (KPI nº 1): crítico si `data/medidas.csv` está vacío; aviso si el último dato tiene más de 21 días.
- **Recuperación**: fechas duplicadas y días sin FC en los últimos 14.
- **Puerta C**: si el gate se está quedando ciego de cargas.
- **Crons**: alguno sin ejecutarse nunca, en fallo, o deshabilitado. Solo los del agente: los que
  empiezan por el prefijo de `config.json` → `crons.prefijo` (o acaban en `-<prefijo>`), más el del
  parque si está configurado. El nombre exacto de cada uno da igual.
- **El propio panel**: si lleva días sin regenerarse (entonces todo lo anterior es sospechoso).

## Regla

Los hallazgos **no se resumen ni se suavizan**: pega el bloque tal cual en el diario del día y
lleva a Telegram solo lo que esté en `insistir` o `bloqueante`, más lo que se haya resuelto.
