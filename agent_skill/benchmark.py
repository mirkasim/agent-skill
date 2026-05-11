"""Run N trials for one mode (raw or skill) and return per-trial + aggregate stats."""

from typing import Any, Dict, Tuple

import pandas as pd

from .agent import Agent
from .logging_setup import CallLogger
from .scenarios.base import Scenario


def run_benchmark(
    scenario: Scenario,
    model: str,
    use_skill: bool,
    trials: int,
    call_logger: CallLogger,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run ``trials`` iterations cycling through the scenario's samples.

    Returns ``(per_trial_df, aggregates_dict)``. On error, returns ``(empty_df, {"error": msg, ...})``.
    """
    agent = Agent(model, scenario, use_skill=use_skill, call_logger=call_logger)
    mode_label = "skill" if use_skill else "raw"
    call_logger.info("Benchmark start: mode=%s trials=%d model=%s", mode_label, trials, model)

    rows = []
    for i in range(trials):
        sample = scenario.samples[i % len(scenario.samples)]
        sample_id = f"{mode_label}-trial{i+1}-{scenario.get_sample_label(sample)}"
        r = agent.run(sample, sample_id=sample_id)

        if r["error"]:
            return pd.DataFrame(), {
                "avg_time": 0.0,
                "structural_validity": 0.0,
                "all_ok_rate": 0.0,
                "field_avg_accuracy": 0.0,
                "avg_tokens": 0.0,
                "skill_activation_rate": float("nan"),
                "error": r["error"],
            }

        eval_row = scenario.evaluate(r["output"], scenario.get_expected(sample))
        rows.append(
            {
                "trial": i + 1,
                "sample_id": sample_id,
                "time_sec": round(float(r["time_sec"]), 2),
                "tokens": int(r["tokens"]),
                "skill_activated": r["activated"],
                "discovery_time": round(float(r["discovery_time"]), 2),
                **eval_row,
                "output_preview": (r["output"][:160].replace("\n", " | ") + "...") if r["output"] else "[Empty]",
            }
        )

    df = pd.DataFrame(rows)
    field_cols = [k for k, _ in scenario.field_ok_columns()]
    field_avg = (
        float(df[field_cols].mean(numeric_only=True).mean()) if field_cols else float(df["valid"].mean())
    )
    activations = df["skill_activated"].dropna()
    activation_rate = float(activations.mean()) if not activations.empty else float("nan")

    return df, {
        "avg_time": float(df["time_sec"].mean()),
        "structural_validity": float(df["valid"].mean()),
        "all_ok_rate": float(df["all_ok"].mean()),
        "field_avg_accuracy": field_avg,
        "avg_tokens": float(df["tokens"].mean()),
        "skill_activation_rate": activation_rate,
        "error": "",
    }
