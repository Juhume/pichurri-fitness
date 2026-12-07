# Tareas programadas del agente (plantillas)

El agente no espera a que le escriban: estas son sus tareas en OpenClaw (`openclaw cron list`).
Son **plantillas**: créalas con tus horas, tu zona horaria y tu chat de Telegram. Todas corren con
el agente del workspace (aquí, `fitness`) y entregan su respuesta por Telegram. Casi todas tienen
una salida silenciosa: si no hay nada que decir, responden `NO_REPLY` y no llega ningún mensaje.

| Tarea | Cuándo | Qué hace |
|---|---|---|
| `heartbeat-fitness` | cada 2 horas | Repasa entrenos sin registrar, recuperación, molestias y días sin ningún dato. Solo escribe si encuentra algo. |
| `fitness-checkin` | cada día, 22:30 | Corre `gate-recuperacion`. Habla solo si sale PROTEGER (y dice cómo queda la sesión de mañana), si es viernes y falta el pesaje, o si tocaba sesión y no está registrada. |
| `fitness-pesaje` | viernes, 7:00 | Pide la cintura (KPI nº 1) y el peso con el protocolo de `planes/protocolo-medidas-corporales.md`. Con la respuesta registra los datos y da el veredicto de `curva.py`. Calla si ese día está de viaje (`data/ausencias.json`). |
| `fitness-plan-semanal` | domingo, 20:00 | Balance de la semana contra la diana (de la fase o de `config.json`), regla del 10 % en los km, gate y auditoría de datos. Propone la semana siguiente y reescribe `data/plan_semana.json`. |
| `fitness-foto-progreso` | día 1, 10:00 | Recuerda la foto mensual con el protocolo de `planes/protocolo-fotos-progreso.md`. |
| `fitness-informe-mensual` | día 1, 20:30 | Completa los CSV si faltan datos, genera la gráfica de progreso y manda un análisis del mes: tendencia, PRs, adherencia, recuperación y el ajuste prioritario. |
| `parque-vigilancia` *(opcional)* | cada día, por la tarde | Si la previsión trae viento fuerte o tormenta, consulta las alertas del parque donde se corre, escribe `data/parque_estado.txt` y avisa si hoy no conviene correr allí. Si no, `NO_REPLY` sin gastar. Ver `docs/integraciones.md`. |

Las tareas que piensan más (el plan del domingo y el informe mensual) pueden fijar un modelo y un
esfuerzo de razonamiento mayores en su propia definición.

## Nombres

El panel y la auditoría vigilan los crons cuyo nombre empieza por `config.json` → `crons.prefijo`
(por defecto `fitness`) o acaba en `-<prefijo>` (como `heartbeat-fitness`), más el del parque
(`parque.cron`) si está configurado. Puedes llamarlos como quieras dentro de esa regla; los de la
tabla salen con su descripción en la vista «El bot», los demás con «—».

## Un ejemplo

```bash
openclaw cron add --name fitness-checkin --agent fitness \
  --cron "30 22 * * *" --tz <ZONA_IANA> --session isolated \
  --announce --channel telegram --to <TU_CHAT_ID> \
  --message "Check-in nocturno: sigue la orden «Check-in nocturno» de AGENTS.md. Si no hay nada que decir, NO_REPLY."
```

Opciones de OpenClaw 2026.9; cambian entre versiones, así que compruébalas con `openclaw cron add --help`.
El texto de cada cron debe apuntar a la orden permanente de `AGENTS.md` en vez de repetirla: así
la regla vive en un solo sitio. Para el heartbeat, su lista de comprobaciones va en el scratch del
cron (`openclaw cron scratch <id>`).

## Por qué así

- **Los recordatorios son crons de verdad, no promesas.** El agente no promete nada que no exista
  como tarea (`openclaw cron list`).
- **Los crons fallan en silencio.** Una colección de crons puede morir entera sin que nadie se
  entere. Por eso el panel consulta su estado en vivo en cada regeneración y la auditoría de datos
  (`skills/auditoria-datos`) avisa de los que no se han ejecutado nunca, fallan o están
  deshabilitados. Un cron que no se ha ejecutado nunca no está probado: lánzalo a mano una vez.
- **Hablar solo cuando hay algo.** Un check-in que manda un resumen cada noche deja de leerse a la
  semana. Por eso calla por defecto.
