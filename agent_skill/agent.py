"""Progressive-disclosure agent. Scenario-agnostic.

In SKILL mode the agent does two LLM calls per sample:

1. **Discovery** — show the model only ``name`` + ``description`` and ask
   it to reply with ``USE_SKILL`` or ``NO_SKILL``.
2. **Activation** — if the model picked ``USE_SKILL``, send the full SKILL
   body. Otherwise, fall back to the same generic prompt used in Raw mode.

In Raw mode the agent does one call with the generic prompt — no SKILL.md.
"""

import re
from typing import Any, Dict

from .logging_setup import CallLogger
from .ollama_client import call_ollama
from .scenarios.base import Scenario


class Agent:
    def __init__(
        self,
        model: str,
        scenario: Scenario,
        *,
        use_skill: bool,
        call_logger: CallLogger,
    ) -> None:
        self.model = model
        self.scenario = scenario
        self.use_skill = use_skill
        self.call_logger = call_logger

    def run(self, sample: Dict[str, Any], *, sample_id: str) -> Dict[str, Any]:
        """Return a dict: output / time_sec / tokens / error / activated /
        discovery_time / discovery_tokens / discovery_output."""
        input_text = self.scenario.get_input_text(sample)

        # Raw mode: one call.
        if not self.use_skill:
            out, t, tok, err = call_ollama(
                self.model,
                self.scenario.build_fallback_prompt(input_text),
                call_logger=self.call_logger,
                step="raw",
                sample_id=sample_id,
            )
            return {
                "output": out,
                "time_sec": t,
                "tokens": tok,
                "error": err,
                "activated": None,
                "discovery_time": 0.0,
                "discovery_tokens": 0,
                "discovery_output": "",
            }

        # SKILL mode — Step 1: discovery.
        d_out, d_time, d_tokens, d_err = call_ollama(
            self.model,
            self.scenario.build_discovery_prompt(input_text),
            call_logger=self.call_logger,
            step="discovery",
            sample_id=sample_id,
        )
        if d_err:
            return {
                "output": "",
                "time_sec": d_time,
                "tokens": d_tokens,
                "error": d_err,
                "activated": None,
                "discovery_time": d_time,
                "discovery_tokens": d_tokens,
                "discovery_output": d_out,
            }

        activated = bool(re.search(r"\bUSE_SKILL\b", d_out, re.IGNORECASE))

        # SKILL mode — Step 2: activation (full SKILL body) or fallback prompt.
        if activated:
            a_prompt = self.scenario.build_activation_prompt(input_text)
            step = "activation"
        else:
            a_prompt = self.scenario.build_fallback_prompt(input_text)
            step = "fallback"

        a_out, a_time, a_tokens, a_err = call_ollama(
            self.model,
            a_prompt,
            call_logger=self.call_logger,
            step=step,
            sample_id=sample_id,
        )

        return {
            "output": a_out,
            "time_sec": d_time + a_time,
            "tokens": d_tokens + a_tokens,
            "error": a_err,
            "activated": activated,
            "discovery_time": d_time,
            "discovery_tokens": d_tokens,
            "discovery_output": d_out,
        }
