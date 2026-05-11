"""Scenario 1: API Response → Structured Markdown Report.

Input is a JSON dict; output is a Markdown report with fixed sections.
There is no ground truth, so ``all_ok`` equals structural validity.
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from .base import Scenario


class Scenario1(Scenario):
    NUMBER = 1
    TITLE = "JSON → Markdown Report"
    INPUT_LABEL = "INPUT JSON"
    USER_TASK_BRIEF = (
        "Convert the JSON below into a structured Markdown report covering title, "
        "summary, metrics, and recommendations."
    )

    # ----- per-sample extraction -----
    def get_input_text(self, sample: Dict[str, Any]) -> str:
        return f"```json\n{json.dumps(sample, indent=2)}\n```"

    def get_expected(self, sample: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return None  # no ground truth in this scenario

    def get_sample_label(self, sample: Dict[str, Any]) -> str:
        title = str(sample.get("title", ""))
        return super().get_sample_label({"title": title})

    # ----- prompts -----
    def build_fallback_prompt(self, input_text: str) -> str:
        return (
            "Please convert this JSON into a clean, well-structured Markdown report. "
            "Include title, summary, metrics, and recommendations. "
            "Handle missing fields gracefully and keep the output professional.\n\n"
            f"{input_text}"
        )

    # ----- evaluation -----
    def evaluate(self, output: str, expected: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        checks = {
            "has_title": bool(re.search(r"^#\s+.+", output, re.MULTILINE)),
            "has_summary": "## Summary" in output,
            "has_metrics": "## Metrics" in output,
            "has_recs": "## Recommendations" in output,
            "no_fluff": not bool(
                re.match(
                    r"^\s*(Here is|Sure|I've converted|Okay|Let me|Based on|Below is)",
                    output,
                    re.IGNORECASE,
                )
            ),
        }
        valid = all(checks.values())
        return {
            **checks,
            "valid": valid,
            "all_ok": valid,  # no ground truth → all_ok mirrors validity
        }

    # ----- UI hooks -----
    def field_ok_columns(self) -> List[Tuple[str, str]]:
        return [
            ("has_title", "has_title"),
            ("has_summary", "has_summary"),
            ("has_metrics", "has_metrics"),
            ("has_recs", "has_recs"),
            ("no_fluff", "no_fluff"),
        ]
