# agent-skill

Streamlit demo that shows how using `SKILL.md` **as a tool** — surfaced to the
LLM first as just `name` + `description`, and loaded in full only when the LLM
picks `USE_SKILL` — improves accuracy, inference speed, and small-LLM
reliability across three different tasks.

There is **one app**, three **scenarios**. Pick the scenario from the sidebar.

```
┌─────────────────────────────────────────────────────────────────────┐
│ Sidebar                Main panel                                   │
│ ───────────────────    ───────────────────────────────────────────  │
│ Scenario: [▾ 1, 2, 3]  # Scenario N: Title                          │
│ Model:    hermes3:3b   Sample data │ SKILL.md (progressive)         │
│ Trials:   8            ─────────────────────────────────────────    │
│ [Run]                  Headline metrics │ Per-field chart           │
│                        Trial table       │ Latency chart            │
└─────────────────────────────────────────────────────────────────────┘
```

## The three scenarios

| # | Task                                  | Demo metric                                  |
| - | ------------------------------------- | -------------------------------------------- |
| 1 | [JSON → Markdown Report](scenario-1/) | Structural validity of the rendered report   |
| 2 | [Server Log Triage](scenario-2/)      | Classification accuracy (severity/code/team) |
| 3 | [Resume Extractor](scenario-3/)       | 8-field extraction accuracy                  |

Each scenario lives in `scenario-N/`:

- `SKILL.md` — the skill rulebook with YAML frontmatter (`name`, `description`).
- `sample_input.json` — sample inputs (most carry ground truth labels).
- `readme.txt` — original brief.
- `README.md` — scenario-specific notes.
- `logs/` — append-only logs created at runtime (`.gitignore`d).

## Repository layout

```
agent-skill/
├── app.py                          # entry point (3 lines)
├── run.sh                          # ./run.sh
├── pyproject.toml
├── README.md                       # you are here
├── agent_skill/                    # code, split by functionality
│   ├── config.py                   #   paths, model defaults, num_predict
│   ├── skill.py                    #   SKILL.md frontmatter parser
│   ├── logging_setup.py            #   per-scenario CallLogger (JSONL + session.log)
│   ├── ollama_client.py            #   call_ollama (logs every request)
│   ├── agent.py                    #   progressive-disclosure Agent
│   ├── benchmark.py                #   run_benchmark loop
│   ├── ui.py                       #   Streamlit shell (sidebar + result panels)
│   └── scenarios/
│       ├── base.py                 #   Scenario ABC + shared discovery/activation prompts
│       ├── scenario_1.py
│       ├── scenario_2.py
│       └── scenario_3.py
└── scenario-N/                     # data only
    ├── SKILL.md
    ├── sample_input.json
    ├── readme.txt
    ├── README.md
    └── logs/                       # created at runtime, .gitignore'd
```

## How the agent uses the skill (progressive disclosure)

Each scenario's `SKILL.md` starts with YAML frontmatter:

```yaml
---
name: log-triage
description: Triage a server log snippet — classify severity, extract the error
  code, route to a team, and emit a strict JSON alert.
---
```

For every trial in SKILL mode the agent makes **two** LLM calls:

1. **Discovery** — the LLM sees only `name` + `description` + the user task,
   and is asked to reply with one token: `USE_SKILL` or `NO_SKILL`. This
   prompt is ~10× shorter than the full SKILL body.
2. **Activation** — if the LLM picked `USE_SKILL`, the agent sends the full
   SKILL body. Otherwise, the agent falls back to the same generic prompt
   used in Raw mode.

In Raw mode the agent makes one call with that generic prompt — no SKILL.md
involvement at all.

This is the same pattern Claude uses for built-in skills: a tool-style
signature is always visible; the rulebook is loaded on demand.

## Prerequisites

1. **Python 3.11+**
2. **[uv](https://docs.astral.sh/uv/)** for dependency management.
3. **[Ollama](https://ollama.com)** running locally on
   `http://localhost:11434`, with at least one model pulled:
   ```bash
   ollama pull hermes3:3b      # default
   ollama pull lfm2.5-thinking
   ollama pull smollm2:1.7b
   ```

## Setup

Create the virtual environment and install dependencies with uv:

```bash
uv venv                 # create .venv (uses the pinned Python 3.11+)
uv sync                 # install dependencies from uv.lock into .venv
```

`uv sync` reads `pyproject.toml`/`uv.lock` and installs the exact pinned
versions. To activate the environment manually, run `source .venv/bin/activate`
— though `uv run` (used by `./run.sh`) handles this for you.

## Run

```bash
ollama serve            # in another terminal
./run.sh                # ⇒ uv run streamlit run app.py
```

Open the URL Streamlit prints (typically <http://localhost:8501>), pick a
scenario from the sidebar, pick a model, choose how many trials, and click
**Run Benchmark**.

## What gets measured

For each scenario, the app runs *N* trials in **Raw** mode and *N* trials in
**SKILL.md** mode, then shows:

- Average latency and tokens per trial.
- **Accuracy** — meaning varies per scenario (validity / classification / all-fields).
- **Structural validity** — the output parses correctly (JSON keys present, enums valid, …).
- **Per-field accuracy** — bar chart broken out by the scenario's fields.
- **Skill activation rate** — how often the LLM chose `USE_SKILL` in Step 1.
- **Discovery overhead** — latency of the Step-1 routing call alone.
- Per-trial table with `skill_activated`, `discovery_time`, predictions vs expected.

## Logs

Every LLM call is logged. See per-scenario `scenario-N/logs/llm-interactions.jsonl`:

```json
{
  "ts": "2026-05-11T14:02:11",
  "scenario": "scenario-2",
  "step": "discovery | activation | fallback | raw",
  "sample_id": "skill-trial3-db-conn-refused",
  "model": "hermes3:3b",
  "elapsed_sec": 0.842,
  "tokens": 312,
  "error": "",
  "prompt": "...full prompt sent to the LLM...",
  "response": "...full response received..."
}
```

A narrative log goes to `scenario-N/logs/session.log` (benchmark starts, errors).
Logs are append-only; delete the files to reset.

## Adding a new scenario

1. Create `scenario-4/SKILL.md` (with YAML frontmatter) and `scenario-4/sample_input.json`.
2. Add `agent_skill/scenarios/scenario_4.py` with a `Scenario4` subclass.
3. Register it in [agent_skill/scenarios/__init__.py](agent_skill/scenarios/__init__.py)
   and add `4` to `AVAILABLE_SCENARIOS` in [agent_skill/config.py](agent_skill/config.py).
