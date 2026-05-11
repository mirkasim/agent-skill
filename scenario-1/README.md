# agent-skill

A small Streamlit demo that shows how a **`SKILL.md`** prompt scaffold improves
the speed, predictability, and small-LLM reliability of an AI agent.

The agent's task: **convert a raw JSON payload into a structured Markdown report**.
The app runs the same task in two modes — *Raw* (a generic instruction) and
*SKILL.md* (an explicit step-by-step rulebook + template) — then compares the
two on time, token count, and structural validity.

This corresponds to **Scenario 1: API Response → Structured Report Generator**
described in [`readme.txt`](readme.txt).

---

## Why this demo?

| Aspect            | Without SKILL.md                                       | With SKILL.md                                          |
| ----------------- | ------------------------------------------------------ | ------------------------------------------------------ |
| LLM behavior      | Infers structure, reasons about formatting and validation, generates verbose chain-of-thought. | Follows explicit step-by-step mapping rules, fills a fixed template, applies deterministic validation. |
| Time impact       | Slower — more tokens spent on open-ended reasoning.    | 30–60% faster — the model skips pattern discovery.     |
| Small LLM (7B/8B) | Struggles with consistent section ordering, often hallucinates fields or skips validation. | Highly predictable; SKILL acts as a prompt scaffold + rulebook. |
| Demo metric       | Output structure variance across N runs + execution time. | Near-identical structure every run + lower latency.    |

---

## Files in this folder

```
scenario-1/
├── SKILL.md            # the skill rulebook (with YAML frontmatter)
├── sample_input.json   # sample JSON payloads
├── README.md           # you are here
├── readme.txt          # original scenario brief
└── logs/               # created at runtime (.gitignore'd)
```

The application code is shared across all scenarios — it lives in
[../agent_skill/](../agent_skill/) and is driven by the root
[../app.py](../app.py). To run, see the [root README](../README.md).
Pick **Scenario 1** from the sidebar after launching.

## How the agent works (progressive disclosure)

The SKILL is used **like a tool**, not pasted into every prompt. `SKILL.md`
starts with YAML frontmatter:

```yaml
---
name: json-report-generator
description: Convert a raw JSON payload into a strict Markdown report with exact sections ...
---
```

When `use_skill=True`, the agent runs in two steps:

1. **Discovery call.** The LLM sees ONLY the skill's `name` + `description`
   (plus the user task + JSON) and is asked to reply with one token —
   `USE_SKILL` or `NO_SKILL`. This is cheap: the prompt is much shorter than
   the full SKILL body.
2. **Activation call.** If the LLM picked `USE_SKILL`, it gets the full SKILL
   body in a follow-up call. If it picked `NO_SKILL`, the agent falls back to
   the same generic prompt used in Raw mode.

This is the same pattern Claude uses for built-in skills: the model first
sees a tool-style signature and only loads the rulebook when it decides it
needs it. The benchmark records `skill_activated` per trial and a
`skill_activation_rate` aggregate so you can see how often the routing call
got it right.

Raw mode (`use_skill=False`) is unchanged: one call with the generic prompt.

The validator (in [../agent_skill/scenarios/scenario_1.py](../agent_skill/scenarios/scenario_1.py))
checks that the model's output:

- starts with a `#` title,
- contains `## Summary`, `## Metrics`, and `## Recommendations` sections,
- does not begin with chatty preambles ("Sure", "Here is", "Below is", …).

These are the exact properties that `SKILL.md` enforces — so the validator
measures how well each mode follows the spec.

## Logs

Every LLM call is logged so you can inspect what the agent actually sent and what came back.

- **`logs/llm-interactions.jsonl`** — one JSON record per call:

  ```json
  {
    "ts": "2026-05-11T14:02:11",
    "scenario": "scenario-1",
    "step": "discovery | activation | fallback | raw",
    "sample_id": "skill-trial3-q3-performance-review",
    "model": "lfm2.5-thinking",
    "elapsed_sec": 0.842,
    "tokens": 312,
    "error": "",
    "prompt": "...full prompt sent to the LLM...",
    "response": "...full response received..."
  }
  ```

  `step` distinguishes the discovery (routing) call from the activation (full-SKILL)
  call, the fallback (when the LLM picked NO_SKILL), and Raw-mode calls.

- **`logs/session.log`** — a narrative text log; each benchmark run starts with a
  `Benchmark start: mode=... trials=... model=...` line.

Useful one-liners:

```bash
# Pretty-print the last 3 calls
tail -n 3 logs/llm-interactions.jsonl | jq

# How many activations vs fallbacks?
jq -r '.step' logs/llm-interactions.jsonl | sort | uniq -c

# Average elapsed by step
jq -s 'group_by(.step) | map({step: .[0].step, n: length, avg: (map(.elapsed_sec) | add/length)})' logs/llm-interactions.jsonl
```

Logs are append-only; delete the files if you want a clean slate.
The `logs/` directory is `.gitignore`d.

## Editing the SKILL

`SKILL.md` is the whole point of the demo. Try:

- Removing the explicit template block and re-running — accuracy drops sharply on small models.
- Tightening the constraints (e.g. add "metric values must be ≤ 30 chars") — see how the model adapts.
- Swapping in your own JSON shape and rewriting the SKILL to match.

## Troubleshooting

See the [root README's prerequisites](../README.md#prerequisites) for Ollama
setup. Common issues:

- **"Could not connect to Ollama"** — start `ollama serve` in another terminal.
- **HTTP 404 from Ollama** — the model isn't pulled yet. Run `ollama pull <model>`.
