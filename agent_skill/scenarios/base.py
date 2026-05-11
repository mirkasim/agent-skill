"""Scenario base class. Holds the SKILL.md + sample loading and the shared prompt builders.

Concrete subclasses provide: the user task brief, the fallback prompt, input
extraction, evaluation of the LLM output, and the per-trial display columns.
"""

import json
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..skill import parse_skill_metadata


class Scenario(ABC):
    # --- subclass overrides ---
    NUMBER: int = 0
    TITLE: str = ""           # short title for the page heading, e.g. "Log Triage"
    INPUT_LABEL: str = ""     # how the input is labelled in prompts, e.g. "LOG"
    USER_TASK_BRIEF: str = "" # one-sentence summary used in the discovery prompt

    def __init__(self, project_dir: Path) -> None:
        self.project_dir = project_dir
        self.skill_md = (project_dir / "SKILL.md").read_text(encoding="utf-8")
        self.skill_name, self.skill_description, self.skill_body = parse_skill_metadata(self.skill_md)
        self.samples: List[Dict[str, Any]] = json.loads(
            (project_dir / "sample_input.json").read_text(encoding="utf-8")
        )

    # ============================================================
    # Per-sample extraction (subclass overrides)
    # ============================================================
    @abstractmethod
    def get_input_text(self, sample: Dict[str, Any]) -> str:
        """Extract the text payload (JSON / log / resume) from a sample."""

    def get_expected(self, sample: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Return the ground-truth dict if the sample has one, else None."""
        return sample.get("expected")

    def get_sample_label(self, sample: Dict[str, Any]) -> str:
        """A short slug used inside ``sample_id`` in the logs."""
        return sample.get("id") or _slug(str(sample.get("title", "")))

    # ============================================================
    # Prompt construction
    # ============================================================
    def build_discovery_prompt(self, input_text: str) -> str:
        """Step 1 (shared across scenarios): show only NAME + DESCRIPTION and ask USE/NO."""
        return (
            "You have access to one skill that you may load before answering the user task.\n\n"
            f"  name: {self.skill_name}\n"
            f"  description: {self.skill_description}\n\n"
            "Decide whether this skill applies to the task below. Reply with EXACTLY one token, "
            "with no other text:\n"
            "  USE_SKILL   — load the full skill rulebook and use it.\n"
            "  NO_SKILL    — you can answer the task without it.\n\n"
            f"USER TASK:\n{self.USER_TASK_BRIEF}\n\n"
            f"{self.INPUT_LABEL}:\n{input_text}"
        )

    def build_activation_prompt(self, input_text: str) -> str:
        """Step 2 (shared): full SKILL body prepended to the task."""
        return (
            f"{self.skill_body}\n\n"
            "---\n\n"
            f"Apply the SKILL above to the following {self.INPUT_LABEL.lower()}. "
            "Return ONLY the output specified by the skill — no explanations, no fences.\n\n"
            f"{self.INPUT_LABEL}:\n{input_text}"
        )

    @abstractmethod
    def build_fallback_prompt(self, input_text: str) -> str:
        """Generic prompt used in Raw mode AND when the LLM picks NO_SKILL."""

    # ============================================================
    # Evaluation of the LLM output
    # ============================================================
    @abstractmethod
    def evaluate(self, output: str, expected: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Return a dict of evaluation flags to merge into the per-trial row.

        Must include:
          - ``valid`` (bool): structural validity of the output
          - ``all_ok`` (bool): every measured field matched ground truth (== valid if no GT)
        May include arbitrary ``<field>_ok`` bools and ``predicted_<field>`` strings.
        """

    # ============================================================
    # UI hooks
    # ============================================================
    def field_ok_columns(self) -> List[Tuple[str, str]]:
        """Return [(column_key, display_label), ...] for the per-field accuracy bar chart.

        Empty list means "no per-field chart for this scenario" (only structural validity).
        """
        return []

    def color_columns(self) -> List[str]:
        """All boolean columns to colorize in the trial table."""
        return ["valid", "all_ok"] + [k for k, _ in self.field_ok_columns()]

    def headline_acc_label(self) -> str:
        """Label for the headline accuracy metric (varies by scenario)."""
        return "Validity"


# ----- helpers -----
def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "sample"
