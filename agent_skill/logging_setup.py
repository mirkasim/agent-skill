"""Per-scenario logging: a JSONL log of every LLM call plus a narrative session log."""

import json
import logging
import time
from pathlib import Path


class CallLogger:
    """Owns the two log files for one scenario directory.

    - ``logs/llm-interactions.jsonl`` — one structured JSON record per LLM call.
    - ``logs/session.log`` — narrative events (benchmark start, errors, etc.).
    """

    def __init__(self, project_dir: Path) -> None:
        self.scenario_name = project_dir.name
        self.logs_dir = project_dir / "logs"
        self.logs_dir.mkdir(exist_ok=True)
        self.llm_log_path = self.logs_dir / "llm-interactions.jsonl"
        self.session_log_path = self.logs_dir / "session.log"

        self._logger = logging.getLogger(f"agent-skill.{self.scenario_name}")
        # Avoid duplicate handlers when Streamlit reruns the script.
        if not any(
            isinstance(h, logging.FileHandler)
            and getattr(h, "baseFilename", None) == str(self.session_log_path)
            for h in self._logger.handlers
        ):
            fh = logging.FileHandler(self.session_log_path)
            fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            self._logger.addHandler(fh)
            self._logger.setLevel(logging.INFO)

    # ----- structured per-LLM-call log -----
    def log_llm_call(
        self,
        *,
        step: str,
        sample_id: str,
        model: str,
        prompt: str,
        response: str,
        elapsed_sec: float,
        tokens: int,
        error: str = "",
    ) -> None:
        """Append one JSON record to llm-interactions.jsonl."""
        record = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "scenario": self.scenario_name,
            "step": step,
            "sample_id": sample_id,
            "model": model,
            "elapsed_sec": round(float(elapsed_sec), 3),
            "tokens": int(tokens),
            "error": error,
            "prompt": prompt,
            "response": response,
        }
        try:
            with self.llm_log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception as e:  # never let a logging failure kill a benchmark
            self._logger.warning("Failed to write LLM log: %s", e)

    # ----- narrative session log -----
    def info(self, msg: str, *args) -> None:
        self._logger.info(msg, *args)

    def warning(self, msg: str, *args) -> None:
        self._logger.warning(msg, *args)
