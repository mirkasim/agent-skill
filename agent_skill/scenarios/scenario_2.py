"""Scenario 2: Server Log Triage & Alert Drafting.

Input is a multi-line log snippet; output is a strict JSON alert.
Each sample carries ground truth (severity / error_code / team) → real accuracy.
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from .base import Scenario

REQUIRED_FIELDS = ("severity", "error_code", "team", "summary", "recommended_action")
ALLOWED_SEVERITY = {"CRITICAL", "ERROR", "WARN", "INFO"}
ALLOWED_TEAMS = {"database", "auth", "payments", "network", "infra"}

_JSON_OBJECT_RE = re.compile(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", re.DOTALL)


def _extract_json(output: str) -> Optional[Dict[str, Any]]:
    """Pull the first JSON object out of an LLM response. Tolerant of markdown fences."""
    if not output:
        return None
    candidate = output.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", candidate, re.DOTALL)
    if fence_match:
        candidate = fence_match.group(1)
    try:
        obj = json.loads(candidate)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    for m in _JSON_OBJECT_RE.finditer(candidate):
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue
    return None


class Scenario2(Scenario):
    NUMBER = 2
    TITLE = "Log Triage"
    INPUT_LABEL = "LOG"
    USER_TASK_BRIEF = (
        "Triage the server log snippet below — classify severity, extract the error code, "
        "route to a team, and emit a JSON alert."
    )

    # ----- per-sample extraction -----
    def get_input_text(self, sample: Dict[str, Any]) -> str:
        return sample["log"]

    # ----- prompts -----
    def build_fallback_prompt(self, input_text: str) -> str:
        return (
            "You are an SRE assistant. Analyze the server log snippet below and produce an alert. "
            "Tell me the severity, the error code (if any), which team should handle it, "
            "a one-sentence summary, and a recommended action. Be concise and professional.\n\n"
            f"LOG:\n{input_text}"
        )

    # ----- evaluation -----
    def evaluate(self, output: str, expected: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        parsed = _extract_json(output)
        # structural validity
        if parsed is None:
            struct_valid = False
        else:
            has_all = all(k in parsed for k in REQUIRED_FIELDS)
            sev_enum = str(parsed.get("severity", "")).upper() in ALLOWED_SEVERITY
            team_enum = str(parsed.get("team", "")).lower() in ALLOWED_TEAMS
            struct_valid = has_all and sev_enum and team_enum

        # classification accuracy vs ground truth
        if parsed is None or expected is None:
            sev_ok = code_ok = team_ok = False
        else:
            sev_ok = str(parsed.get("severity", "")).strip().upper() == expected["severity"].upper()
            code_ok = str(parsed.get("error_code", "")).strip().upper() == expected["error_code"].upper()
            team_ok = str(parsed.get("team", "")).strip().lower() == expected["team"].lower()

        return {
            "valid": struct_valid,
            "sev_ok": sev_ok,
            "code_ok": code_ok,
            "team_ok": team_ok,
            "all_ok": sev_ok and code_ok and team_ok,
            "predicted_severity": (parsed or {}).get("severity", "[parse-fail]"),
            "predicted_code": (parsed or {}).get("error_code", "[parse-fail]"),
            "predicted_team": (parsed or {}).get("team", "[parse-fail]"),
        }

    # ----- UI hooks -----
    def field_ok_columns(self) -> List[Tuple[str, str]]:
        return [
            ("sev_ok", "Severity"),
            ("code_ok", "Error Code"),
            ("team_ok", "Team"),
        ]

    def headline_acc_label(self) -> str:
        return "Classification Acc."
