---
name: json-report-generator
description: Convert a raw JSON payload into a strict Markdown report with exact sections (Title / Summary / Metrics / Recommendations) and predictable handling of missing fields. Use when the input is a JSON object to render as a human-readable report.
---

# SKILL: JSON to Markdown Report Generator

## Objective
Convert input JSON into a structured Markdown report with exact sections, validate required fields, and handle missing data predictably.

## Step-by-Step Instructions
1. Extract `title`, `summary`, `metrics`, and `recommendations` from the input JSON.
2. If any field is missing or empty, insert the literal string `[Not Provided]` in its place.
3. Format the output using **exactly** this template (preserve heading levels and order):

```markdown
# <title>

## Summary
<summary>

## Metrics
- **<metric_name_1>**: <metric_value_1>
- **<metric_name_2>**: <metric_value_2>

## Recommendations
- <recommendation_1>
- <recommendation_2>
```

4. Do NOT add extra sections, greetings, preambles, or explanations.
5. Do NOT wrap the output in code fences — emit raw Markdown only.
6. Begin the output with the `#` title line. No leading whitespace, no chatty text.

## Constraints
- Keep each metric value under 50 characters.
- Use bullet points (`-`) only for list items under `## Metrics` and `## Recommendations`.
- If `metrics` is empty, output `- [Not Provided]` under `## Metrics`.
- If `recommendations` is empty, output `- [Not Provided]` under `## Recommendations`.
- Never hallucinate data. Use `[Not Provided]` for any missing value.
- Output must be valid Markdown and nothing else.

## Example
Input:
```json
{"title": "Q3 Performance", "summary": "Strong growth.", "metrics": {"revenue": "$1.2M"}, "recommendations": ["Scale marketing"]}
```

Output:
```markdown
# Q3 Performance

## Summary
Strong growth.

## Metrics
- **revenue**: $1.2M

## Recommendations
- Scale marketing
```
