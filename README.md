# Pichurri Fitness

A template for an AI fitness coach that lives in Telegram, reads your health data on its own and doesn't wait for you to write first. Built for [OpenClaw](https://github.com/openclaw/openclaw).

![The training panel, rendered from the synthetic dataset in example/](docs/panel-ejemplo.png)

<sub>The training panel, built from the synthetic dataset in <code>example/</code>. None of these numbers belong to a real person.</sub>

## What it is

An OpenClaw agent workspace: personality, operating rules, skills, scheduled jobs and a web panel. Drop it into OpenClaw, connect a Telegram bot, fill in `USER.md` and `config.json`, and you get a coach that:

- plans the training week and writes it down, so the panel and the agent agree on what's next;
- logs gym sessions and runs, from chat or straight from Apple Health;
- watches recovery (resting heart rate, sleep against *your* baseline, stalled loads, energy) and tells you when to back off, with the numbers;
- checks the Friday weigh-in against a guide curve instead of reacting to one reading;
- audits its own data (unlogged PRs, series that went quiet, crons that never ran) and escalates instead of nagging;
- optionally follows a race plan, a nutrition professional's plan, your calendar and your home (Home Assistant).

Prompts, docs, data labels and code comments are in **Spanish**; only this README is in English. The agent talks to the user in Spanish.

## Why I built it

My problem was never wanting to train: it was logging and consistency. I wanted a coach that reads the data by itself, only speaks up when something matters and never makes up a number. This repo is the reusable core of the agent I use every day, with everything personal moved out to a config file and two private context files.

## Architecture

```mermaid
flowchart TB
    subgraph phone["Your phone"]
        tg["Telegram"]
        hae["Health Auto Export<br/>(Apple Health, optional)"]
    end

    subgraph host["Your server (always on)"]
        cron["Crons + heartbeat<br/>(docs/crons.md)"]
        gw["OpenClaw gateway"]
        ext["Optional: Home Assistant ·<br/>calendar CLI · park alerts"]

        subgraph ws["Agent workspace (this repo)"]
            ctx["SOUL · IDENTITY · AGENTS<br/>+ USER · MEMORY (private)"]
            skills["skills/ + scripts/<br/>deterministic Python"]
            cfg["config.json (private)<br/>over config.example.json"]
            data[("data/ · memory/<br/>CSV · JSONL · daily notes")]
            panel["panel/<br/>build_data → ensamblar"]
        end
    end

    llm["LLM<br/>(any model OpenClaw supports)"]
    view["panel.html<br/>(browser or home-screen app)"]

    tg <-->|chat| gw
    hae -->|webhook| gw
    cron -->|scheduled turns| gw
    gw <--> llm
    gw -.->|shell| ext
    gw -->|loads every session| ctx
    gw -->|runs| skills
    gw -->|"notes, weekly plan"| data
    cfg --> skills
    skills -->|atomic writes| data
    cfg --> panel
    data --> panel
    panel --> view
```

Every message, webhook payload and scheduled job becomes a turn for the same agent. The agent loads its context files, decides what to do and calls a script when the answer has to be exact. Structured data goes to `data/` and free-form notes to `memory/`. The panel is rebuilt from `data/` (hourly, or on every change with a systemd `.path` unit).

## How it works: the model talks, the scripts decide

Anything that has to be right every time — whether to back off this week, whether the weight trend is on track, whether a data series has gone quiet — lives in small, deterministic Python scripts. The model calls them, reads the verdict and explains it. It never computes these from memory.

**Context.** OpenClaw loads `SOUL.md` (who the coach is and how it thinks), `IDENTITY.md`, `AGENTS.md` (operating rules, data layout, tools) plus the private `USER.md` and `MEMORY.md` at the start of every session.

**Skills.** Each folder under `skills/` has a `SKILL.md` telling the model when and how to use it, plus the scripts that do the work:

| Skill | What it decides |
|---|---|
| `gate-recuperacion` | The recovery gate. Four "doors": resting heart rate climbing, sleep below a *personal* baseline, loads stalled for two weeks, low self-reported energy. 0 open → normal week, 1 → watch, 2+ → protect (deload). A second verdict for running ignores the gym-load door. |
| `pesaje-semanal` | The Friday weigh-in against a guide curve with a tolerance band. It asks to review the food plan only after several weeks outside the band, never on a single reading, and it flags losing weight too fast. |
| `medidas` | Body measurements (waist first), recorded with a fixed protocol so readings are comparable. |
| `auditoria-datos` | Audits the agent's own data: unlogged PRs, missing weigh-ins, duplicates, crons that never ran. Findings escalate with age (new → insist → blocking) instead of repeating the same nag every week. |

**Writers, not edits.** The recovery, energy and activity series are written by small scripts (`registrar.py`, `subjetivo.py`, `registrar_actividad.py`) that update one day in place and replace the file atomically (temp file + `os.replace`); the model never edits a CSV by hand. Activity that arrives in increments carries a batch id, so a retried payload is not counted twice.

**Proactivity.** Scheduled jobs (heartbeat, nightly check-in, Friday weigh-in, Sunday plan, monthly report and photo reminder) are templates in [`docs/crons.md`](docs/crons.md). Most of them stay silent (`NO_REPLY`) unless there is something worth saying.

**The panel.** `panel/build_data.py` reads `data/`, imports the same skill scripts (the gate, the weight curve and the audit are never re-implemented) and writes `data.json`. `panel/ensamblar.py` injects it into `panel_template.html`, producing one self-contained `panel.html` with views for today, training, body, fun facts, the training log and the bot's own health. Engineering notes (Spanish) in [`panel/README_PANEL.md`](panel/README_PANEL.md).

## Quick start (synthetic data, no OpenClaw needed)

You need Python 3 (tested with 3.12). No dependencies.

```bash
git clone https://github.com/Juhume/pichurri-fitness.git
cd pichurri-fitness

# 1. Generate a fake but complete dataset in ./data (fixed seed, anchored to today)
python3 example/generar_datos.py

# 2. Ask the deterministic pieces for their verdicts
python3 skills/gate-recuperacion/scripts/gate.py
python3 skills/pesaje-semanal/scripts/curva.py

# 3. Build the panel (twice: the gym-load door reads the previous data.json,
#    so the first run shows it as "no data")
python3 panel/build_data.py
python3 panel/build_data.py
python3 panel/ensamblar.py

# 4. Run the data audit (it reads panel/data.json, so it goes last)
python3 skills/auditoria-datos/scripts/auditar.py

# 5. Open panel/panel.html in a browser
```

Without OpenClaw running, the panel and the audit just report that they could not check the crons. The web fonts are not included, so the panel uses the system font.

## Configuration

Everything personal lives in two private files: `USER.md` (context for the model; template in [`USER.example.md`](USER.example.md)) and `config.json` (numbers for the scripts and the panel). `config.json` only needs the keys you change: it is merged over [`config.example.json`](config.example.json), section by section. Both are git-ignored.

| Key | Default | Purpose |
|---|---|---|
| `panel.titulo` | `"Cuaderno de entreno"` | Panel title (tab, header, footer) |
| `panel.titulo_corto` | `"Entreno"` | Name when added to the iPhone home screen |
| `panel.subtitulo` | `"Pichurri Fitness"` | Small label next to the title |
| `historial.inicio` | `null` → first data point | Where the panel's history starts |
| `historial.fiable_desde` | `null` → same as `inicio` | Date logging became complete (e.g. when Apple Health took over). The weekly-target ratio only counts from here |
| `objetivo_semanal.gym` / `.running` | `3` / `3` | Weekly target when there is no race plan, or outside its phases |
| `running.zona_facil` | `[130, 148]` | Easy heart-rate zone (bpm), drawn on the last-run card |
| `running.tope_facil` | `150` | Heart-rate cap for easy runs |
| `running.fc_referencia` | `145` | Reference heart rate for the "pace at a fixed heart rate" efficiency chart |
| `running.rango_rodajes_faciles` | `[125, 152]` | Which runs count as easy for that chart |
| `pesaje.fuentes_respaldo` | `[]` | Other `fuente` names in `mediciones.csv` that are the same home scale (e.g. its app) |
| `composicion.objetivo_grasa_pct` | `null` | Body-fat direction line in the monthly chart (`null` = no line) |
| `nutricion.profesional` | `null` | Who reviews the food plan, e.g. `"tu nutricionista"`. `null` = generic wording |
| `crons.prefijo` | `"fitness"` | Which OpenClaw crons the panel and the audit watch (`fitness-*` and `*-fitness`) |
| `parque.nombre` / `.cron` / `.api_alertas` | `null` / `"parque-vigilancia"` / `null` | Optional park-closure check. `nombre: null` turns it off |
| `ruta_curiosos.nombre` / `.paradas` / `.visibles` / `.nota` | The Camino de Santiago (French Way) | The route your running kilometres are mapped onto in the fun-facts view |
| `correcciones.reclasificar` / `.unidades` | `[]` | One-off fixes for old mislogged entries (another exercise name, another unit) without touching the logs |

The heart-rate values are examples: set your own. A race plan, if you have one, is a separate file (`data/plan_carrera.json`, format in `example/generar_datos.py`); without it the panel hides the race views.

Environment variables, all optional:

| Variable | Default | Purpose |
|---|---|---|
| `FITNESS_DIR` | the repo root | Workspace the panel reads from. The skill scripts find it on their own (the folder with `SOUL.md` and `data/`) |
| `FITNESS_CONFIG` | `config.json` | Another config file |
| `PANEL_WWW` / `PANEL_HA_WWW` | unset | Folders where `panel/regenerar.sh` publishes the panel (atomically). Unset = build it locally only |
| `OBJETIVO_GRASA` | unset | Overrides `composicion.objetivo_grasa_pct` in the monthly chart |

## Optional integrations

None of these is needed; each one adds data or a channel. Setup notes (Spanish) in [`docs/integraciones.md`](docs/integraciones.md).

| Integration | What it adds |
|---|---|
| Apple Health via Health Auto Export | Workouts, sleep, resting heart rate, weight and steps arrive on their own |
| Park alerts (`parque-vigilancia`) | A daily check on whether the park you run in is closed by weather alerts. The documented example is Madrid's open API |
| Publishing the panel | Tailscale Serve, any static server, or Home Assistant's `www` folder |
| Home Assistant (`ha` wrapper) | Shopping list on request, voice announcements, local hourly forecast |
| Calendar CLI | Checks free slots and books the approved sessions |
| Open-Meteo | 7-day forecast to place runs (no key needed) |

## Setting it up in OpenClaw

1. **Workspace.** Clone the repo where the agent will live and create the private files:
   ```bash
   git clone https://github.com/Juhume/pichurri-fitness.git ~/fitness
   cd ~/fitness
   mkdir -p data memory          # the scripts find the workspace by SOUL.md + data/
   cp USER.example.md USER.md    # and fill it in
   touch MEMORY.md
   echo '{}' > config.json       # add only the keys you want to change
   ```
   Rename the agent in `IDENTITY.md` if you like.
2. **Telegram bot.** Create a bot with [@BotFather](https://t.me/BotFather) and register it:
   ```bash
   openclaw channels add --channel telegram --account fitness --token <BOT_TOKEN>
   ```
3. **Agent.** Add the agent on that workspace and route the bot to it:
   ```bash
   openclaw agents add fitness --workspace ~/fitness --non-interactive --bind telegram:fitness
   ```
4. **Crons.** Create the scheduled jobs from the templates in [`docs/crons.md`](docs/crons.md), with your times, time zone and chat id. Run each one by hand once: a cron that has never run is not tested.
5. **Panel.** Schedule `panel/regenerar.sh` (hourly timer, or a systemd `.path` unit on `data/`; examples in [`panel/README_PANEL.md`](panel/README_PANEL.md)) and set `PANEL_WWW` if you want to serve it.
6. **Integrations.** Add the ones you want from [`docs/integraciones.md`](docs/integraciones.md) and delete the sections you don't use from `AGENTS.md`.

The commands match the OpenClaw 2026.9 CLI; flags change between versions, so check `--help`.

## Repository structure

```
.
├── SOUL.md                 # personality and coaching principles
├── IDENTITY.md             # name, character, emoji
├── AGENTS.md               # operating rules, data layout, tools
├── USER.example.md         # template for the private USER.md
├── config.example.json     # every setting with its default (your config.json goes on top)
├── fitness_config.py       # loads and merges the two
├── skills/
│   ├── gate-recuperacion/  # recovery gate: gate.py, cargas.py, registrar.py, subjetivo.py
│   ├── pesaje-semanal/     # weekly weigh-in: curva.py, semana.py
│   ├── medidas/            # body measurements: medidas.py
│   └── auditoria-datos/    # self-audit: auditar.py
├── scripts/
│   ├── registrar_actividad.py  # steps, active energy and distance from Apple Health
│   └── grafica-progreso.py     # monthly progress chart (needs matplotlib)
├── planes/                 # generic protocols: warm-up, measurements, photos, recovery and sleep, plateaus, weak points, decisions
├── panel/                  # build_data.py, ensamblar.py, panel_template.html, regenerar.sh
├── docs/
│   ├── crons.md            # scheduled-job templates and why they work that way
│   └── integraciones.md    # optional integrations
└── example/generar_datos.py  # synthetic dataset to run everything without real data
```

## What's not included

| Left out | Why |
|---|---|
| `USER.md`, `MEMORY.md`, `memory/`, `config.json` | Your context, the agent's memory and your settings. Git-ignored. |
| `data/`, `panel/data.json`, `panel/panel.html` | Real measurements: weight, sleep, heart rate, sessions. Git-ignored. |
| Personal plans | A race plan or a nutrition plan is yours: it goes in `planes/` (and `data/plan_carrera.json`) in your own copy. |
| `panel/fonts_b64.json` | A base64 blob of the web fonts (Barlow, SIL OFL), optional. Without it the panel uses the system font; how to build it is in `panel/README_PANEL.md`. |
| The `ha` wrapper and a calendar CLI | External tools; `docs/integraciones.md` describes what they need to do. |

The agent is not a doctor and says so: anything that sounds medical goes to a professional.

## License

[MIT](LICENSE). Use it, change it, make it yours.

---

*Made by Julio Huerta ([@Juhume](https://github.com/Juhume)). The story behind it: [juhume.com/en/projects/pichurri-fitness](https://www.juhume.com/en/projects/pichurri-fitness/).*
