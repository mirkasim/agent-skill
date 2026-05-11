"""Thin Ollama client. Logs every call (prompt + response + timing) via the CallLogger."""

import time
from typing import Tuple

import requests

from .config import DEFAULT_TEMPERATURE, NUM_PREDICT, OLLAMA_URL, REQUEST_TIMEOUT_SEC
from .logging_setup import CallLogger


def call_ollama(
    model: str,
    prompt: str,
    *,
    call_logger: CallLogger,
    temperature: float = DEFAULT_TEMPERATURE,
    step: str = "",
    sample_id: str = "",
) -> Tuple[str, float, int, str]:
    """Call Ollama and return (response_text, elapsed_sec, tokens, error_msg).

    ``tokens`` is ``eval_count + prompt_eval_count`` (total round-trip tokens).
    Every call — successful or not — is appended to the scenario's JSONL log.
    """
    start = time.perf_counter()
    response_text = ""
    tokens = 0
    error = ""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": temperature, "num_predict": NUM_PREDICT},
            },
            timeout=REQUEST_TIMEOUT_SEC,
        )
        response.raise_for_status()
        data = response.json()
        response_text = data.get("response", "").strip()
        tokens = data.get("eval_count", 0) + data.get("prompt_eval_count", 0)
    except requests.exceptions.ConnectionError:
        error = "Could not connect to Ollama at http://localhost:11434. Run `ollama serve` first."
    except requests.exceptions.HTTPError as e:
        error = f"HTTP error from Ollama: {e}. Is the model pulled? Try `ollama pull {model}`."
    except Exception as e:
        error = f"Error: {e}"
    elapsed = time.perf_counter() - start

    call_logger.log_llm_call(
        step=step,
        sample_id=sample_id,
        model=model,
        prompt=prompt,
        response=response_text,
        elapsed_sec=elapsed,
        tokens=tokens,
        error=error,
    )
    return response_text, elapsed, tokens, error
