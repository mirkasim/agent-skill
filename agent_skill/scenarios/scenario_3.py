"""Scenario 3: Resume → Structured Candidate JSON Extractor.

Input is a free-form resume; output is a strict JSON object with eight
canonicalized fields. Each sample carries 8-field ground truth.
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from .base import Scenario

REQUIRED_FIELDS = (
    "name",
    "email",
    "phone",
    "current_role",
    "years_experience",
    "skills",
    "education_level",
    "seniority",
)
ALLOWED_EDUCATION = {"none", "high_school", "associate", "bachelor", "master", "phd"}
ALLOWED_SENIORITY = {"intern", "junior", "mid", "senior", "staff", "principal"}

_JSON_OBJECT_RE = re.compile(r"\{[\s\S]*\}")


def _extract_json(output: str) -> Optional[Dict[str, Any]]:
    if not output:
        return None
    candidate = output.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", candidate)
    if fence_match:
        candidate = fence_match.group(1)
    try:
        obj = json.loads(candidate)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        pass
    m = _JSON_OBJECT_RE.search(candidate)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            return None
    return None


def _norm_phone(s: Any) -> str:
    return re.sub(r"[\s\-\(\)\.]+", "", str(s or "")).strip()


def _norm_text(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def _as_int(v: Any) -> Optional[int]:
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def _as_skill_set(v: Any) -> set:
    if not isinstance(v, list):
        return set()
    return {str(x).strip().lower() for x in v if str(x).strip()}


class Scenario3(Scenario):
    NUMBER = 3
    TITLE = "Resume Extractor"
    INPUT_LABEL = "RESUME"
    USER_TASK_BRIEF = (
        "Read the resume below and produce a structured candidate summary as JSON "
        "(name, email, phone, current_role, years_experience, skills, education_level, seniority)."
    )

    # ----- per-sample extraction -----
    def get_input_text(self, sample: Dict[str, Any]) -> str:
        return sample["resume"]

    # ----- prompts -----
    def build_fallback_prompt(self, input_text: str) -> str:
        return (
            "You are an HR assistant. Read the resume below and produce a JSON object "
            "summarizing the candidate. Include name, email, phone, current_role, "
            "years_experience, skills, education_level, and seniority.\n\n"
            f"RESUME:\n{input_text}"
        )

    # ----- evaluation -----
    def evaluate(self, output: str, expected: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        parsed = _extract_json(output)

        # structural validity
        if parsed is None:
            struct_valid = False
        else:
            has_all = all(k in parsed for k in REQUIRED_FIELDS)
            edu_enum = str(parsed.get("education_level", "")).lower() in ALLOWED_EDUCATION
            sen_enum = str(parsed.get("seniority", "")).lower() in ALLOWED_SENIORITY
            struct_valid = has_all and edu_enum and sen_enum

        # per-field comparison vs ground truth
        if parsed is None or expected is None:
            per = {f"{k}_ok": False for k in REQUIRED_FIELDS}
            all_ok = False
        else:
            name_ok = _norm_text(parsed.get("name")) == _norm_text(expected["name"])
            email_ok = _norm_text(parsed.get("email")) == _norm_text(expected["email"])
            phone_ok = _norm_phone(parsed.get("phone")) == _norm_phone(expected["phone"])
            role_ok = _norm_text(parsed.get("current_role")) == _norm_text(expected["current_role"])
            yoe_ok = _as_int(parsed.get("years_experience")) == int(expected["years_experience"])
            skills_ok = _as_skill_set(parsed.get("skills")) == set(expected["skills"])
            edu_ok = _norm_text(parsed.get("education_level")) == _norm_text(expected["education_level"])
            sen_ok = _norm_text(parsed.get("seniority")) == _norm_text(expected["seniority"])
            per = {
                "name_ok": name_ok,
                "email_ok": email_ok,
                "phone_ok": phone_ok,
                "current_role_ok": role_ok,
                "years_experience_ok": yoe_ok,
                "skills_ok": skills_ok,
                "education_level_ok": edu_ok,
                "seniority_ok": sen_ok,
            }
            all_ok = all(per.values())

        return {
            "valid": struct_valid,
            "all_ok": all_ok,
            **per,
            "predicted_education": (parsed or {}).get("education_level", "[parse-fail]"),
            "predicted_seniority": (parsed or {}).get("seniority", "[parse-fail]"),
        }

    # ----- UI hooks -----
    def field_ok_columns(self) -> List[Tuple[str, str]]:
        return [
            ("name_ok", "name"),
            ("email_ok", "email"),
            ("phone_ok", "phone"),
            ("current_role_ok", "current_role"),
            ("years_experience_ok", "years_experience"),
            ("skills_ok", "skills"),
            ("education_level_ok", "education_level"),
            ("seniority_ok", "seniority"),
        ]

    def headline_acc_label(self) -> str:
        return "All-Fields Acc."
