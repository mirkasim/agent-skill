"""Streamlit UI. Driven by a sidebar scenario selector + a generic benchmark view."""

import time

import pandas as pd
import streamlit as st

from .benchmark import run_benchmark
from .config import AVAILABLE_SCENARIOS, DEFAULT_MODEL
from .logging_setup import CallLogger
from .scenarios import load_scenario


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def render_app() -> None:
    st.set_page_config(page_title="SKILL.md Agent Demo", layout="wide")

    # ----- sidebar: scenario picker + model + trials -----
    with st.sidebar:
        st.header("Setup")
        scenario_num = st.selectbox(
            "Scenario",
            list(AVAILABLE_SCENARIOS),
            index=0,
            format_func=lambda n: f"Scenario {n}",
            key="scenario_num",
        )
        scenario = load_scenario(scenario_num)
        st.caption(f"**{scenario.TITLE}**")

        model = st.text_input(
            "Ollama Model",
            value=DEFAULT_MODEL,
            help="Any Ollama model tag, e.g. hermes3:3b, qwen2.5:7b, lfm2.5-thinking:1.2b",
        )
        trials = st.slider("Trials per mode", 3, 20, 8)
        run_btn = st.button("Run Benchmark", type="primary", use_container_width=True)

    call_logger = CallLogger(scenario.project_dir)

    _render_header(scenario)
    _render_sample_and_skill_panels(scenario, call_logger)

    if run_btn:
        _render_benchmark_results(scenario, model, trials, call_logger)


# ---------------------------------------------------------------------------
# Page sections
# ---------------------------------------------------------------------------
def _render_header(scenario) -> None:
    st.title(f"Scenario {scenario.NUMBER}: {scenario.TITLE}")
    st.markdown(
        "Demonstrates how a `SKILL.md` used as a **tool** — surfaced to the LLM first as just "
        "`name` + `description`, and only loaded in full when the LLM picks `USE_SKILL` — improves "
        "**accuracy**, **inference speed**, and **small-LLM reliability**."
    )
    st.caption(f"Skill loaded: **{scenario.skill_name}** — {scenario.skill_description}")


def _render_sample_and_skill_panels(scenario, call_logger: CallLogger) -> None:
    col_cfg, col_skill = st.columns([1, 1])

    with col_cfg:
        st.subheader("Sample data")
        with st.expander("Sample inputs", expanded=False):
            st.json(scenario.samples)

        with st.expander("Logs"):
            st.caption(
                "Every LLM call (prompt + response + timing + tokens + error) is appended to "
                "`logs/llm-interactions.jsonl`. Narrative session events go to `logs/session.log`."
            )
            st.code(str(call_logger.llm_log_path), language="text")
            try:
                size = call_logger.llm_log_path.stat().st_size if call_logger.llm_log_path.exists() else 0
            except OSError:
                size = 0
            st.caption(f"Current size: {size:,} bytes")

    with col_skill:
        st.subheader("SKILL.md (progressive disclosure)")
        st.markdown(
            "**Step 1 — Discovery.** The LLM only sees `name` + `description` and decides "
            "`USE_SKILL` / `NO_SKILL`. **Step 2 — Activation.** Only if the LLM chose `USE_SKILL` "
            "does it see the full SKILL body below."
        )
        if scenario.samples:
            example_input = scenario.get_input_text(scenario.samples[0])
            with st.expander("What the LLM sees in Step 1 (example for sample 0)", expanded=False):
                st.code(scenario.build_discovery_prompt(example_input), language="text")
        with st.expander("Full SKILL.md body (only sent in Step 2)", expanded=False):
            st.code(scenario.skill_body, language="markdown")


def _render_benchmark_results(scenario, model: str, trials: int, call_logger: CallLogger) -> None:
    with st.spinner(f"Running {trials} trials for both Raw and SKILL.md modes..."):
        pbar = st.progress(0, text="Starting...")
        pbar.progress(10, text="Running Raw mode...")
        df_raw, stats_raw = run_benchmark(scenario, model, False, trials, call_logger)
        pbar.progress(60, text="Running SKILL.md mode...")
        df_skill, stats_skill = run_benchmark(scenario, model, True, trials, call_logger)
        pbar.progress(100, text="Benchmark complete.")
        time.sleep(0.3)
        pbar.empty()

    if stats_raw.get("error") or stats_skill.get("error"):
        st.error(stats_raw.get("error") or stats_skill.get("error"))
        return

    df_raw = df_raw.assign(mode="Raw")
    df_skill = df_skill.assign(mode="SKILL.md")
    df_combined = pd.concat([df_raw, df_skill], ignore_index=True)

    _render_headline_metrics(scenario, stats_raw, stats_skill, df_skill)
    _render_per_field_chart(scenario, df_raw, df_skill)
    _render_trial_table(scenario, df_combined)
    _render_latency_chart(df_combined)
    _render_observations()


# ---------------------------------------------------------------------------
# Result panels
# ---------------------------------------------------------------------------
def _render_headline_metrics(scenario, stats_raw, stats_skill, df_skill) -> None:
    acc_label = scenario.headline_acc_label()
    c1, c2, c3, c4 = st.columns(4)
    time_improvement = (
        (stats_raw["avg_time"] - stats_skill["avg_time"]) / stats_raw["avg_time"] * 100
        if stats_raw["avg_time"] > 0
        else 0.0
    )
    all_delta_pct = (stats_skill["all_ok_rate"] - stats_raw["all_ok_rate"]) * 100

    c1.metric("Avg Time (Raw)", f"{stats_raw['avg_time']:.2f}s")
    c2.metric(
        "Avg Time (SKILL)",
        f"{stats_skill['avg_time']:.2f}s",
        f"{time_improvement:.1f}% faster" if time_improvement > 0 else f"{time_improvement:.1f}%",
    )
    c3.metric(f"{acc_label} (Raw)", f"{stats_raw['all_ok_rate']:.0%}")
    c4.metric(
        f"{acc_label} (SKILL)",
        f"{stats_skill['all_ok_rate']:.0%}",
        f"+{all_delta_pct:.1f} pts" if all_delta_pct >= 0 else f"{all_delta_pct:.1f} pts",
    )

    d1, d2, d3 = st.columns(3)
    d1.metric("Structural Validity (Raw)", f"{stats_raw['structural_validity']:.0%}")
    d2.metric("Structural Validity (SKILL)", f"{stats_skill['structural_validity']:.0%}")
    d3.metric("Per-Field Avg (SKILL)", f"{stats_skill['field_avg_accuracy']:.0%}")

    e1, e2 = st.columns(2)
    activation_rate = stats_skill.get("skill_activation_rate", float("nan"))
    avg_discovery = float(df_skill["discovery_time"].mean()) if "discovery_time" in df_skill else 0.0
    e1.metric(
        "Skill Activation Rate",
        "n/a" if activation_rate != activation_rate else f"{activation_rate:.0%}",
        help="How often the LLM chose USE_SKILL in the discovery step.",
    )
    e2.metric(
        "Avg Discovery Overhead",
        f"{avg_discovery:.2f}s",
        help="Latency of the Step-1 discovery call (counted inside the SKILL avg-time).",
    )


def _render_per_field_chart(scenario, df_raw, df_skill) -> None:
    cols = scenario.field_ok_columns()
    if not cols:
        return
    st.subheader("Per-field accuracy")
    data = {label: [df_raw[key].mean(), df_skill[key].mean()] for key, label in cols}
    chart_df = pd.DataFrame(data, index=["Raw", "SKILL.md"])
    st.bar_chart(chart_df.T)


def _render_trial_table(scenario, df_combined) -> None:
    st.subheader("Trial Details")
    st.caption(
        "`skill_activated` shows whether the LLM chose `USE_SKILL` in the Step-1 discovery call. "
        "`discovery_time` is the latency of that routing call alone."
    )
    color_cols = [c for c in scenario.color_columns() if c in df_combined.columns]
    styled = df_combined.style.map(
        lambda v: "background-color: #d4edda"
        if v is True
        else ("background-color: #f8d7da" if v is False else ""),
        subset=color_cols,
    )
    st.dataframe(styled, use_container_width=True)


def _render_latency_chart(df_combined) -> None:
    st.subheader("Time per trial")
    st.bar_chart(df_combined.pivot(index="trial", columns="mode", values="time_sec"))


def _render_observations() -> None:
    with st.expander("What to observe"):
        st.markdown(
            """
            - **Skill activation rate**: how often the LLM picked `USE_SKILL` after seeing only
              the skill's `name` + `description`. A capable model picks USE_SKILL on every
              in-domain task; weak models sometimes pick NO_SKILL and fall back to the generic
              prompt, which shows up as accuracy drops on those trials.
            - **Structural validity vs accuracy**: structural validity means the output parses;
              accuracy means it matches the ground truth. SKILL helps both, but the gap is
              widest on canonicalized fields (enums, regex-normalized strings).
            - **Time**: SKILL mode pays a small discovery-overhead per trial. You only pay the
              full SKILL cost when the LLM actually picks the skill.
            - **Small LLMs**: 7B/8B (and smaller) models gain the most — the SKILL acts as their
              decision tree.
            """
        )
