# Scenario 2 — Server Log Triage & Alert Drafting

A Streamlit demo that shows how a **`SKILL.md`** prompt scaffold improves an
agent's ability to triage server logs and emit standardized alerts.

The agent's task: read a log snippet, classify **severity**, extract the
**error code**, route it to a **team**, and emit a strict JSON alert. The app
runs the same task in two modes — *Raw* (a generic SRE instruction) and
*SKILL.md* (severity matrix, code regex, routing table, output schema) — then
compares them on **classification accuracy**, **structural validity**, and
**inference time**.

Each sample log carries a ground-truth label, so this scenario measures real
classification accuracy on top of structural validity, not just "did the output
look right".

This corresponds to **Scenario 2: Server Log Triage & Alert Drafting** described
in [`readme.txt`](readme.txt).

---

## Why this demo?

| Aspect            | Without SKILL.md                                                                  | With SKILL.md                                                                          |
| ----------------- | --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| LLM behavior      | Guesses severity thresholds, paraphrases team names, writes inconsistent alerts.  | Applies an explicit severity matrix, regex-based code extraction, and routing table.   |
| Time impact       | Slower — exploratory token generation and self-validation loops.                  | Faster — pattern-match plus template population.                                       |
| Small LLM (7B/8B) | Frequently misclassifies WARN vs ERROR, produces verbose / unstructured alerts.   | Follows the SKILL decision tree, outputs a parseable JSON alert with the right routing. |
| Demo metric       | Classification accuracy on 10 log samples + time per sample.                      | Accuracy jump (often ~60% → ~90%+) and ~40% lower latency.                              |

---

## Files in this folder

```
scenario-2/
├── SKILL.md            # the skill: severity matrix, code regex, team routing, schema
├── sample_input.json   # 10 log snippets, each with ground-truth severity/code/team
├── README.md           # you are here
├── readme.txt          # original scenario brief
└── logs/               # created at runtime (.gitignore'd)
```

The application code is shared across all scenarios — it lives in
[../agent_skill/](../agent_skill/) and is driven by the root
[../app.py](../app.py). To run, see the [root README](../README.md).
Pick **Scenario 2** from the sidebar after launching.

## How the agent works (progressive disclosure)

The SKILL is used **like a tool**, not pasted into every prompt. `SKILL.md`
starts with YAML frontmatter:

```yaml
---
name: log-triage
description: Triage a server log snippet — classify severity (CRITICAL/ERROR/WARN/INFO), extract the error code, route to the right team ...
---
```

When `use_skill=True`, the agent runs in two steps:

1. **Discovery call.** The LLM sees ONLY the skill's `name` + `description`
   (plus the user task + log) and is asked to reply with one token —
   `USE_SKILL` or `NO_SKILL`. This is cheap: the prompt is ~10× shorter than
   the full SKILL body.
2. **Activation call.** If the LLM picked `USE_SKILL`, it gets the full SKILL
   body in a follow-up call. If it picked `NO_SKILL`, the agent falls back to
   the same generic SRE-assistant prompt used in Raw mode.

This is the same pattern Claude uses for built-in skills: the model first
sees a tool-style signature and only loads the rulebook when it decides it
needs it. The benchmark records `skill_activated` per trial and a
`skill_activation_rate` aggregate so you can see how often the routing call
got it right.

Raw mode (`use_skill=False`) is unchanged: one call with the generic prompt.

The output parser is tolerant — it strips Markdown fences and falls back to
regex JSON-extraction — so Raw mode gets a fair shake when the model wraps its
JSON in commentary. Even so, Raw mode tends to:

- emit prose alerts instead of JSON,
- use synonyms for team names (`db` instead of `database`, `infrastructure` instead of `infra`),
- promote/demote severity (e.g. classifying a WARN cert-expiry as ERROR),
- skip the error code or fabricate one.

The SKILL closes those gaps explicitly.

## Logs

Every LLM call is logged so you can inspect what the agent actually sent and what came back.

- **`logs/llm-interactions.jsonl`** — one JSON record per call:

  ```json
  {
    "ts": "2026-05-11T14:02:11",
    "scenario": "scenario-2",
    "step": "discovery | activation | fallback | raw",
    "sample_id": "skill-trial3-db-conn-refused",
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

- Removing the **Severity Matrix** table — accuracy on borderline cases collapses.
- Removing the **enum constraint** on `team` — small models start using their own taxonomy.
- Adding a new error code prefix (e.g. `MQ-*` for message queues) and a matching log sample with ground truth.

## Troubleshooting

- **"Could not connect to Ollama"** — start `ollama serve` in another terminal.
- **HTTP 404 from Ollama** — the model isn't pulled yet. Run `ollama pull <model>`.
- **Classification accuracy stays low even with SKILL** — try lowering the temperature
  in `call_ollama` (already 0.1) or using a stronger model. Some 3B models simply
  cannot follow the schema regardless of scaffolding.
