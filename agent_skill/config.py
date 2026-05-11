"""Project-wide constants and path helpers."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "lfm2.5-thinking:1.2b"
#DEFAULT_MODEL = "smollm2:1.7b"
#DEFAULT_MODEL = "hermes3:3b"

# Sampling parameters for Ollama. num_predict is sized to comfortably fit a
# thinking model's <think>...</think> block plus the final answer.
DEFAULT_TEMPERATURE = 0.1
NUM_PREDICT = 32000
REQUEST_TIMEOUT_SEC = 120

AVAILABLE_SCENARIOS = (1, 2, 3)


def scenario_dir(num: int) -> Path:
    """Return the directory holding a scenario's data files (SKILL.md, sample_input.json, logs/)."""
    return PROJECT_ROOT / f"scenario-{num}"
