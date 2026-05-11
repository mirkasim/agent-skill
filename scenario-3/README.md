# Scenario 3 — Resume → Structured Candidate JSON Extractor

A Streamlit demo that shows how a **`SKILL.md`** prompt scaffold improves an
agent's ability to turn a free-form resume into a strict, canonicalized JSON
object.

The agent's task: read a resume, extract eight fields (`name`, `email`, `phone`,
`current_role`, `years_experience`, `skills`, `education_level`, `seniority`),
canonicalize each (E.164 phone, closed enums, sorted closed-taxonomy skills),
and emit a single bare JSON object. The app runs the same task in two modes —
*Raw* (a generic HR-assistant instruction) and *SKILL.md* (full extraction
rulebook with phone-format rule, education map, seniority decision tree, skill
taxonomy) — then compares them on **per-field accuracy**, **all-eight-correct**
rate, **structural validity**, and **inference time**.

Each sample resume carries a per-field ground-truth label, so this scenario
measures real extraction accuracy across eight independent dimensions.

This corresponds to **Scenario 3: Resume → Structured Candidate JSON Extractor**
described in [`readme.txt`](readme.txt).

---

## Why this demo?

| Aspect            | Without SKILL.md                                                                    | With SKILL.md                                                                              |
| ----------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| LLM behavior      | Invents fields, keeps raw phone formatting, paraphrases degrees, lists every keyword as a skill. | Applies an explicit phone E.164 rule, education enum mapping, closed skill taxonomy, and a seniority decision tree. |
| Time impact       | Slower — the model burns tokens deliberating about which fields to include.         | Faster — the model is doing rule-matching and enum lookup, not invention.                  |
| Small LLM (7B/8B) | Frequently outputs Markdown prose, hallucinates phone digits, mixes degree synonyms, includes off-taxonomy skills. | Produces a parseable JSON with all 8 fields normalized; per-field accuracy jumps sharply.  |
| Demo metric       | Per-field accuracy + "all 8 correct" rate + time per sample on 8 sample resumes.    | Sharp uplift on canonicalized fields (phone, education_level, seniority, skills).          |

---

## Files in this folder

```
scenario-3/
├── SKILL.md            # the skill: extraction rules, phone format, education map, seniority tree, skill taxonomy
├── sample_input.json   # 8 resumes, each with 8-field ground truth
├── README.md           # you are here
├── readme.txt          # original scenario brief
└── logs/               # created at runtime (.gitignore'd)
```

The application code is shared across all scenarios — it lives in
[../agent_skill/](../agent_skill/) and is driven by the root
[../app.py](../app.py). To run, see the [root README](../README.md).
Pick **Scenario 3** from the sidebar after launching.

## How the agent works (progressive disclosure)

The SKILL is used **like a tool**, not pasted into every prompt. `SKILL.md`
starts with YAML frontmatter:

```yaml
---
name: resume-extractor
description: Extract a candidate's name, email, phone (E.164), current role, ...
---
```

When `use_skill=True`, the agent runs in two steps:

1. **Discovery call.** The LLM sees ONLY the skill's `name` + `description`
   (plus the user task + resume) and is asked to reply with one token —
   `USE_SKILL` or `NO_SKILL`. This is cheap: the prompt is ~10× shorter than
   the full SKILL body.
2. **Activation call.** If the LLM picked `USE_SKILL`, it gets the full SKILL
   body in a follow-up call. If it picked `NO_SKILL`, the agent falls back to
   the same generic HR-assistant prompt used in Raw mode.

This is the same pattern Claude uses for built-in skills: the model first
sees a tool-style signature and only loads the rulebook when it decides it
needs it. The benchmark records `skill_activated` per trial and a
`skill_activation_rate` aggregate so you can see how often the routing call
got it right.

Raw mode (`use_skill=False`) is unchanged: one call with the generic prompt.

The output parser is tolerant — it strips Markdown fences and falls back to
regex JSON-extraction — so Raw mode gets a fair shake. Even so, Raw mode tends to:

- emit Markdown prose around the JSON,
- keep the phone in the source format (`+1 (415) 555-0142` instead of `+14155550142`),
- use degree synonyms (`"BSc"` instead of `"bachelor"`, `"PhD"` instead of `"phd"`),
- promote/demote seniority based on vibes rather than the title rules,
- include off-taxonomy skills (`"agile"`, `"communication"`, `"jQuery"`).

The SKILL closes those gaps explicitly.

## Scoring details

Each predicted field is compared against the per-resume ground truth:

| Field              | Comparison                                                                  |
| ------------------ | --------------------------------------------------------------------------- |
| `name`             | Case-insensitive whitespace-normalized equality.                            |
| `email`            | Case-insensitive whitespace-normalized equality.                            |
| `phone`            | Equality after stripping spaces, dashes, dots, parentheses.                 |
| `current_role`     | Case-insensitive whitespace-normalized equality.                            |
| `years_experience` | Strict integer equality.                                                    |
| `skills`           | Set equality after lowercasing.                                             |
| `education_level`  | Strict enum equality.                                                       |
| `seniority`        | Strict enum equality.                                                       |

`all_ok` is `True` only when every one of the eight predictions matches.

## Logs

Every LLM call is logged so you can inspect what the agent actually sent and what came back.

- **`logs/llm-interactions.jsonl`** — one JSON record per call:

  ```json
  {
    "ts": "2026-05-11T14:02:11",
    "scenario": "scenario-3",
    "step": "discovery | activation | fallback | raw",
    "sample_id": "skill-trial3-senior-backend",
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

- Removing the **Skill Taxonomy** section — small models start emitting `"agile"`, `"communication"`, `"problem-solving"`.
- Removing the **seniority decision tree** — the model starts guessing seniority from the company name or vibes.
- Removing the **phone E.164 rule** — phone accuracy collapses to ~0% even on big models.
- Adding a new field (e.g. `location`) and a matching ground-truth column.

## Troubleshooting

- **"Could not connect to Ollama"** — start `ollama serve` in another terminal.
- **HTTP 404 from Ollama** — the model isn't pulled yet. Run `ollama pull <model>`.
- **`years_experience` keeps failing even with SKILL** — the SKILL anchors "Present" to year **2026**. If you want to use a different anchor, edit the line in `SKILL.md` and re-run.
- **`skills` accuracy stuck at 0** — small models tend to add `"agile"`/`"sql"` even when not in the resume. Try a stronger model or tighten the SKILL's "do not include skills outside the taxonomy" line.
