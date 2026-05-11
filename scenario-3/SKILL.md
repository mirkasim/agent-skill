---
name: resume-extractor
description: Extract a candidate's name, email, phone (E.164), current role, years of experience, canonical skills, education level, and seniority from a free-form resume into a single strict JSON object. Use when the input is a resume / CV in plain text.
---

# SKILL: Resume → Structured Candidate JSON Extractor

## Objective
Read a free-form resume and emit a single JSON object with eight canonicalized
fields. The output must be deterministic, parseable, and use only the values
allowed by the enums and taxonomy below.

**Treat the current year as 2026** for any "Present" / "Current" date math.

## Step-by-Step Instructions
1. Find the candidate's `name` from the top of the resume. Strip any honorific
   (`Dr.`, `Mr.`, `Ms.`, `Mrs.`) and Title Case the result (first letter of each
   word uppercase, rest lowercase). Example: `JANE DOE` → `Jane Doe`.
2. Find the `email` address (single match for `\S+@\S+\.\S+`). Lowercase it.
3. Find the `phone` and normalize it to **E.164 format**:
   - Start with `+`, then country code, then digits with **no separators**
     (no spaces, dashes, parentheses, or dots).
   - If no country code is present and the number looks North-American
     (e.g. `(415) 555-0142` or `415-555-0142`), prepend `+1`.
   - Examples: `+1 (415) 555-0142` → `+14155550142`; `+49 30 5550 1234` → `+493055501234`.
4. Determine `current_role` — the job title of the most recent role marked
   "Present" / "Current". Use the title verbatim.
5. Compute `years_experience` as an integer:
   - `2026 − <earliest start year of any paid role>`.
   - If the candidate is currently an intern with no prior paid role, use `0`.
   - Bootcamps and education do not count. Internships count as paid roles for
     the start-year calculation but yield seniority `intern` (see step 8).
6. Extract `skills` as an alphabetically sorted list, using **only** values
   from the **Skill Taxonomy** below. Include any taxonomy skill mentioned
   anywhere in the resume. Do not include skills outside the taxonomy.
7. Determine `education_level` as the **highest completed** degree, using the
   **Education Mapping** below. In-progress / "expected" degrees DO NOT count.
   If only a high-school diploma or coding bootcamp is completed, use
   `high_school`. If no education is mentioned, use `none`.
8. Determine `seniority` using this decision tree on the `current_role` title
   (case-insensitive). The first matching rule wins:
   1. title contains `intern` → `intern`
   2. title contains `principal` → `principal`
   3. title contains `staff` → `staff`
   4. title contains `senior` or `sr.` → `senior`
   5. title contains `lead` → `senior`
   6. title contains `junior` or `jr.` → `junior`
   7. otherwise, fall back to `years_experience`:
      - `0` → `intern`
      - `1–2` → `junior`
      - `3–6` → `mid`
      - `7–12` → `senior`
      - `13+` → `staff`
9. Emit a single JSON object with **exactly** these keys, in this order:
   `name`, `email`, `phone`, `current_role`, `years_experience`, `skills`,
   `education_level`, `seniority`.
10. Output ONLY the JSON object — no prose, no Markdown fences, no preamble.

## Skill Taxonomy (closed list — never go outside)
```
python, java, javascript, typescript, go, rust, c++, sql,
react, vue, angular, node, fastapi, django, flask, spring,
aws, gcp, azure, kubernetes, docker, terraform,
postgres, mysql, mongodb, redis,
machine_learning, nlp, computer_vision
```
Mapping hints (case-insensitive substring matches in the resume map to the
canonical token on the right):

- `Postgres`, `PostgreSQL` → `postgres`
- `Node.js`, `NodeJS` → `node`
- `K8s`, `Kubernetes` → `kubernetes`
- `ML`, `Machine Learning` → `machine_learning`
- `Computer Vision`, `CV` (only when clearly referring to vision, not Curriculum Vitae) → `computer_vision`
- `Natural Language Processing`, `NLP` → `nlp`

## Education Mapping
| Source phrase                                       | `education_level` |
| --------------------------------------------------- | ----------------- |
| `Ph.D.`, `PhD`, `Doctor of Philosophy`, `Doctorate` | `phd`             |
| `M.S.`, `MS`, `M.Sc.`, `MSc`, `M.Eng.`, `M.A.`, `Master`, `MBA` | `master` |
| `B.S.`, `BS`, `B.Sc.`, `BSc`, `B.A.`, `BA`, `B.Eng.`, `Bachelor` | `bachelor` |
| `Associate`, `A.A.`, `A.S.`                         | `associate`       |
| Coding bootcamp ONLY, or High School Diploma ONLY   | `high_school`     |
| Nothing mentioned                                   | `none`            |

If multiple completed degrees exist, pick the highest one.

## Output Schema (strict)
```json
{
  "name": "<string>",
  "email": "<string, lowercase>",
  "phone": "<string, E.164>",
  "current_role": "<string, verbatim title>",
  "years_experience": <integer>,
  "skills": ["<sorted list of canonical tokens>"],
  "education_level": "none | high_school | associate | bachelor | master | phd",
  "seniority": "intern | junior | mid | senior | staff | principal"
}
```

## Constraints
- Output MUST be a single valid JSON object and nothing else.
- Do NOT wrap the JSON in Markdown fences.
- Do NOT add extra keys, comments, or trailing prose.
- `education_level` and `seniority` values are restricted to the enums above.
- `skills` values are restricted to the taxonomy above and MUST be sorted.
- Never invent values; if a field is missing in the resume, use:
  `email` → `""`, `phone` → `""`, `current_role` → `""`,
  `years_experience` → `0`, `skills` → `[]`,
  `education_level` → `none`, `seniority` derived from the rules above.

## Example
Input:
```
JANE DOE
Senior Software Engineer
jane.doe@example.com | +1 (415) 555-0142 | San Francisco, CA

EXPERIENCE
Senior Software Engineer, Acme Corp (2019 - Present)
  Stack: Go, Python, PostgreSQL, AWS, Docker.
Software Engineer, Beta Labs (2015 - 2019)
  Built FastAPI billing services on AWS.

EDUCATION
B.S. Computer Science, Stanford University, 2015
```

Output:
```json
{"name":"Jane Doe","email":"jane.doe@example.com","phone":"+14155550142","current_role":"Senior Software Engineer","years_experience":11,"skills":["aws","docker","fastapi","go","postgres","python"],"education_level":"bachelor","seniority":"senior"}
```
