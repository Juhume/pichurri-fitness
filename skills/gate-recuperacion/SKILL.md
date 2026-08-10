---
name: gate-recuperacion
description: >
  Evalua la puerta de fatiga del usuario de forma DETERMINISTA: lee data/recuperacion.csv y
  data/subjetivo.csv y aplica los umbrales del plan (FC reposo media 14d + sueno vs baseline
  personal + estancamiento de cargas + energia subjetiva) para no hacer la cuenta a ojo cada noche.
  Use when: llega un dato de recuperacion (Apple Health), en el check-in nocturno, al cuadrar el
  plan del domingo, o si el usuario reporta cansancio, mal sueno o su energia (1-5).
  Don't use when: hay menos de 3 dias registrados (di "datos insuficientes", no inventes media);
  decisiones de nutricion o macros (eso no es esta puerta).
  Outputs: veredicto NORMAL / VIGILAR / PROTEGER con las cifras EXACTAS que lo disparan y la accion del plan.
  Incluye ademas scripts/registrar.py: el UNICO modo correcto de ESCRIBIR en
  data/recuperacion.csv (upsert por fecha). Nunca anadir filas a mano.
metadata: { "openclaw": { "emoji": "🔋", "requires": { "bins": ["python3"] } } }
---

# 🔋 Gate de recuperación (apretar o proteger)

Convierte dos principios de mi alma — *«cruzo tres capas antes de prescribir»* y *«proteger >
apretar»* — en cálculo determinista. **Esta cuenta no la hago a ojo nunca.**

## Correr la puerta

```bash
python3 {baseDir}/scripts/gate.py           # las 4 puertas; la de cargas se calcula sola
python3 {baseDir}/scripts/gate.py --stall 1 # anulación manual (ver abajo)
```

**La puerta C no se juzga a ojo.** `gate.py` llama a `scripts/cargas.py`, que compara el mejor
levantamiento de los últimos 14 días contra el de los 14 anteriores, ejercicio por ejercicio. Si
dependiera de que alguien pasara `--stall 1` a mano, nadie lo haría y el gate decidiría con 2
puertas de 3.

`--stall` sigue existiendo y **manda sobre el cálculo**. Es OBLIGATORIO pasar `--stall 0`
cuando la semana anterior se entrenó reducido **a propósito**, y eso cubre DOS casos: la
**semana de descarga** programada y la **semana en PROTEGER** (compruébalo en memory/). Si no
lo pasas, la bajada intencionada de cargas reabre la puerta C y el gate se retroalimenta:
proteger → cargas bajas → «estancado» → seguir protegiendo. Explícalo en el diario.

```bash
python3 {baseDir}/scripts/cargas.py --detalle   # ver el desglose ejercicio a ejercicio
```

La salida ya trae las cifras que disparan el veredicto — **pégalas tal cual**, no las resumas.

## Dos veredictos: gimnasio y correr

La primera línea trae los dos: `PROTEGER — 2 de 4 … · CORRER: VIGILAR (1 de 3, sin la puerta de cargas)`.

- **General (4 puertas)** → manda en el **gimnasio**. Es la primera palabra (semana.py la lee así).
- **CORRER (A, B y D, sin la C)** → manda en **toda sesión de carrera**: las cargas de gym
  estancadas no recortan ni frenan la carrera. Con un solo veredicto, un PROTEGER hecho de sueño
  + cargas recortaría la tirada larga cuando, para correr, es solo VIGILAR.

Al final salen las dos acciones: `→ Gimnasio (…)` y `→ Correr (…)`. Desde Python:
`evaluar()['carrera']` = `{verdict, flags, accion, disparadores}`. El panel pinta la luz de correr
cuando la sesión del día es de carrera.

## Escribir en el CSV (nunca a mano)

```bash
python3 {baseDir}/scripts/registrar.py --fecha YYYY-MM-DD --fc 55 --sueno 7.2 --fuente "Apple Health"
python3 {baseDir}/scripts/registrar.py --limpiar     # normaliza el fichero entero
python3 {baseDir}/scripts/registrar.py --dry-run ... # dice qué haría, sin tocar nada
python3 {baseDir}/scripts/subjetivo.py --fecha YYYY-MM-DD --energia 4   # puerta D: una cifra 1-5, 5 = a tope
```

Hace *upsert* por fecha, así que es idempotente: repetir el mismo dato no duplica nada. Añadir
filas con `echo >>` llena el CSV de días repetidos con valores contradictorios (un mismo día con
la noche completa y un fragmento a la vez).

**Regla de fusión** (vive en `gate.fusionar()`, importada por los dos scripts para que no puedan
divergir): FC → gana el primer valor no vacío. Sueño → **gana el mayor**: los envíos de la tarde
de Health Auto Export traen la misma noche **recortada** a su ventana de export (el `sleepStart`
avanza, el `sleepEnd` queda fijo, el total baja), así que la cifra grande es la noche completa y
la pequeña un fragmento — nunca una corrección. «Gana el menor» parece prudente y deja días
infravalorados. Cuando hay conflicto lo dice: **copia esa línea al diario del día**.

## Las cuatro puertas

Cada puerta es una **alarma de fatiga**: se ABRE cuando su dato cruza el umbral. No son notas
ni porcentajes — son señales binarias, y el veredicto solo cuenta cuántas hay abiertas:
**0 = NORMAL** (luz verde: el plan, tal cual) · **1 = VIGILAR** (no frenes, pero mira esa puerta)
· **2+ = PROTEGER** (el cuerpo va por detrás del plan: afloja volumen y prioriza dormir).

- **A — FC en reposo** (¿el corazón pide tregua?): los últimos 3 días registrados ≥ media de
  14 días + 5 lpm. Un pulso en reposo que no baja es fatiga acumulada, no forma física.
- **B — Sueño** (¿duermes bastante menos que TU normal?): media de las últimas 4 noches
  **< max(6.0, baseline 30 días − 0.75)**. Mide privación aguda contra el baseline personal: un
  absoluto como 6,5 h salta casi la mitad de los días en quien duerme algo menos de media, y una
  alarma que salta a diario no informa. El déficit crónico de sueño es real, pero es objetivo del
  plan semanal, no de esta alarma.
- **C — Cargas** (¿el gym sigue progresando?): estancadas 2 semanas — `cargas.py` compara el
  mejor levantamiento de los últimos 14 días contra los 14 anteriores, ejercicio a ejercicio
  (`--stall 0` OBLIGATORIO tras descarga o semana en PROTEGER, ver arriba).
- **D — Energía** (¿cómo se encuentra?): el **último registro de los últimos 7 días ≤ 2** (una
  cifra 1-5, 5 = a tope, con `scripts/subjetivo.py`). Se pide el domingo con el plan semanal y
  cuando la FC o el sueño se mueven, no cada noche: un registro diario acaba siendo casi siempre
  4-5 y no abre nunca la puerta. Un registro viejo NO cuenta: sin dato reciente la puerta no abre
  y la salida lo dice. Detecta lo que el reloj no ve: un catarro que empieza o una semana de estrés.

La salida del script explica cada puerta con su umbral, sus cifras y el margen que llevas — por
eso se pega tal cual.

## Reglas

1. **Nunca digo PROTEGER ni VIGILAR sin enseñar las cifras** que lo disparan — el script ya las imprime.
2. Si no sé el estancamiento de cargas, lo trato como 0 y **lo digo** («puerta C sin datos»).
3. Con menos de 3 días registrados NO doy veredicto: pido los datos.
4. `data/recuperacion.csv` es **Apple Health** → aquí NO aplica la regla casa ≠ bioimpedancia (esa es solo de `mediciones.csv`).
5. Pura lectura y consejo: esta skill **no enciende nada**. Bajar el entreno sí está bien.
6. La fuente de verdad de los umbrales es `AGENTS.md` → Tools → «Recuperación y fatiga»; si cambian ahí, cámbialos también en `scripts/gate.py` y en la presentación de `panel/build_data.py`.
