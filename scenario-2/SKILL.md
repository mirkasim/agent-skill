---
name: log-triage
description: Triage a server log snippet — classify severity (CRITICAL/ERROR/WARN/INFO), extract the error code, route to the right team (database/auth/payments/network/infra), and emit a strict JSON alert. Use when the input is one or more server log lines.
---

# SKILL: Server Log Triage & Alert Drafting

## Objective
Read a server log snippet, classify the **severity**, extract the **error code**,
route it to the right **team**, and emit a standardized JSON alert. The output
must be deterministic, parseable, and contain only the fields specified below.

## Step-by-Step Instructions
1. Scan every line of the log snippet.
2. Determine `severity` using the **Severity Matrix** below — pick the **highest**
   severity that any line in the snippet matches.
3. Extract `error_code` using the **Error Code Patterns** below. If multiple match,
   use the one tied to the highest-severity line. If none match, output
   `"error_code": "NONE"`.
4. Determine `team` from the **Team Routing Table** below using the error code
   prefix or, if none, the dominant keyword.
5. Write a one-sentence `summary` (≤ 140 chars) describing the issue in plain English.
6. Write a one-sentence `recommended_action` (≤ 140 chars) — concrete, imperative.
7. Emit a single JSON object with **exactly** these keys, in this order:
   `severity`, `error_code`, `team`, `summary`, `recommended_action`.
8. Output ONLY the JSON object — no prose, no markdown fences, no preamble.

## Severity Matrix
Pick the **highest** severity that matches anywhere in the snippet.

| Severity   | Triggers (case-insensitive)                                                                 |
| ---------- | ------------------------------------------------------------------------------------------- |
| `CRITICAL` | `FATAL`, `CRITICAL`, `panic`, `OOMKilled`, `disk full`, `data loss`, segfault, kernel panic |
| `ERROR`    | `ERROR`, HTTP `5xx`, `Exception`, `connection refused`, `timeout` on a request, stack trace |
| `WARN`     | `WARN`, HTTP `4xx`, `deprecated`, `retry`, `slow query`, cert expiry, high latency          |
| `INFO`     | `INFO`, `started`, `listening`, normal lifecycle messages, no errors present                |

## Error Code Patterns
Match in order; first hit wins per line.

- `DB-\d+`            → database errors (e.g. `DB-1042`)
- `AUTH-\d+`          → authentication / authorization (e.g. `AUTH-401`)
- `PAY-\d+`           → payment gateway / billing (e.g. `PAY-504`)
- `NET-[A-Z_]+`       → network / upstream (e.g. `NET-TIMEOUT`)
- `INFRA-[A-Z_\-0-9]+`→ infrastructure (e.g. `INFRA-OOM-137`, `INFRA-DISK-FULL`)
- `HTTP/\d\.\d"\s(\d{3})` or `status=(\d{3})` → use `HTTP-<code>` (e.g. `HTTP-503`)
- otherwise → `NONE`

## Team Routing Table
Map the error code (or, if `NONE`, the dominant keyword) to a team. Use these
team names **exactly** — lowercase, no synonyms.

| Code prefix / keyword                              | Team        |
| -------------------------------------------------- | ----------- |
| `DB-*`, "mysql", "postgres", "slow query"          | `database`  |
| `AUTH-*`, "unauthorized", "forbidden", "token"     | `auth`      |
| `PAY-*`, "stripe", "billing", "charge"             | `payments`  |
| `NET-*`, "upstream", "DNS", `HTTP-5xx` from proxy  | `network`   |
| `INFRA-*`, "OOM", "disk", "kubelet", "node"        | `infra`     |
| no match                                           | `infra`     |

## Output Schema (strict)
```json
{
  "severity": "CRITICAL | ERROR | WARN | INFO",
  "error_code": "DB-1042 | AUTH-401 | PAY-504 | NET-TIMEOUT | INFRA-OOM-137 | HTTP-503 | NONE",
  "team": "database | auth | payments | network | infra",
  "summary": "<one sentence, ≤140 chars>",
  "recommended_action": "<one imperative sentence, ≤140 chars>"
}
```

## Constraints
- Output MUST be a single valid JSON object and nothing else.
- Do NOT wrap the JSON in markdown fences.
- Do NOT add extra keys, comments, or trailing text.
- `severity` and `team` values are restricted to the enums above.
- Never invent error codes; if you cannot find one, use `"NONE"`.

## Example
Input:
```
2025-11-08T03:14:09Z ERROR [orders] DB-1042 connection to mysql primary refused after 3 retries
2025-11-08T03:14:10Z ERROR [orders] failing health check, returning 503
```

Output:
```json
{"severity":"ERROR","error_code":"DB-1042","team":"database","summary":"Orders service cannot reach MySQL primary after 3 retries; health check failing.","recommended_action":"Page database on-call and verify MySQL primary connectivity and replica failover state."}
```
