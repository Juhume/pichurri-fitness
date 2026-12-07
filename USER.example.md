# USER.md — plantilla

> El `USER.md` real no va al repo (está en `.gitignore`): es el contexto personal del usuario.
> OpenClaw lo carga en cada sesión junto a `AGENTS.md`, `SOUL.md`, `IDENTITY.md` y `MEMORY.md`.
> Copia esta plantilla a `USER.md` y rellena lo que quieras que el coach sepa; lo que no sepas,
> déjalo en blanco: el agente lo preguntará en vez de suponerlo.
>
> Lo que los scripts y el panel necesitan como número (zonas de pulso, objetivo semanal, fechas
> del historial, título del panel…) va en `config.json`, no aquí. Aquí va el contexto.

## Quién es

- Nombre o cómo quiere que le llame:
- Zona horaria (IANA, p. ej. `Europe/Lisbon`):
- Ubicación para el tiempo (latitud, longitud aproximadas):
- Idioma y tono preferidos (de tú, con humor, seco…):

## Objetivos

- Objetivo principal (y por qué):
- Objetivo de composición corporal (dirección, sin fecha):
- Carrera o evento, si lo hay (nombre, fecha, distancia, objetivo de tiempo). Si lo hay, su plan va
  en `planes/plan-carrera.md` y su copia para el panel en `data/plan_carrera.json`.
- Qué significa para él «que vaya bien» dentro de tres meses:

## Datos físicos (última medición y fuente)

- Edad:
- Altura:
- Peso (báscula de casa):
- Cintura:
- FC en reposo habitual y FC máxima, si las conoce (las zonas van en `config.json` → `running`):

## Experiencia y material

- Años entrenando, deportes, nivel:
- Dónde entrena (gimnasio, casa) y qué material tiene (barra, mancuernas hasta X kg, poleas, bandas…):
- Dónde corre (calle, parque, cinta, pista). Si es un parque que cierra por alertas, ver
  `docs/integraciones.md` → «¿Está abierto el parque?».
- Programa actual (split, días, ejercicios clave):

## Horarios y preferencias

- Días y horas en que puede entrenar; duración máxima de una sesión:
- Días fijos que no se tocan (y por qué):
- Horas en las que NO quiere mensajes (y si se pueden usar avisos por voz en casa):
- Qué le motiva y qué le quema (mensajes largos, tono de reproche, gráficas…):

## Nutrición

- Cómo come y qué le cuesta:
- ¿Registra comidas? (Si decide no hacerlo, el agente no le recuerda cada noche que no hay comidas apuntadas.)
- ¿Trabaja con un profesional (dietista, nutricionista)? Si sí: cómo quiere que se le nombre
  (va en `config.json` → `nutricion.profesional`), dónde está su plan vigente (`planes/…`) y cada
  cuánto se revisa. La curva de peso guía se pacta con él.
- Alergias, intolerancias o alimentos que no toma:

## Suplementación

- Qué toma, en qué dosis y desde cuándo:

## Salud

- Lo que el coach deba saber para no recomendar nada contraindicado (condiciones, medicación que
  afecte al entreno, al pulso o al peso). El agente no diagnostica: ante cualquier duda médica,
  manda al profesional.
- Lesiones previas, molestias recurrentes y ejercicios que evitar:

## Lo que suele fallar

- El problema principal (registro, constancia, sueño, viajes, estrés…):
- Lo que ya probó y no funcionó:

## Integraciones que tiene

- Apple Health / Health Auto Export: sí / no
- Báscula con app (nombre de su fuente en Salud):
- Calendario (qué CLI usa el agente):
- Home Assistant (lista de la compra, altavoces):

## Notas

-
