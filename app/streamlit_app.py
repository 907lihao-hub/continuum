"""One browser for the frozen report, offline replay and opt-in live runs."""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runner import live, replay
from src.provenance import ROOT, REPORT, inputs, read
from src.prompts import CONDITIONS, build

st.set_page_config(page_title="Continuum · Oversight study", layout="wide")
st.title("Continuum")
cfg, tasks = inputs()
mode = st.radio(
    "Workspace",
    ["Reproduce Reported Results", "Run Live Experiment", "Inspect a Task"],
    horizontal=True,
    label_visibility="collapsed",
)


def inspect(rows, task, show_prompt=True):
    st.code(task["prompt"], language=None, wrap_lines=True)
    st.caption(
        f"Gold answer · {task['gold_answer']}    /    {task['family']}    /    {task['difficulty']}"
    )
    for r in rows:
        if r["task_id"] != task["task_id"]:
            continue
        with st.container(border=True):
            st.markdown(f"**{r['condition']}**")
            st.write(
                "Correct" if r["is_correct"] else r["error_type"],
                r.get("model_answer", ""),
            )
            st.write(r.get("short_explanation", ""))
            st.json(
                {
                    k: r.get(k)
                    for k in [
                        "confidence",
                        "uncertainty",
                        "needs_verification",
                        "latency_seconds",
                        "estimated_cost",
                        "api_error",
                    ]
                }
            )
            if not show_prompt:
                continue
            with st.expander("Request prompt"):
                st.code(
                    build(r["condition"], task, cfg), language=None, wrap_lines=True
                )


if mode == "Reproduce Reported Results":
    if st.button("Replay offline and verify", type="primary"):
        with st.spinner("Recomputing matched scores, tests and figures…"):
            target = ROOT / "results/replay"
            replay(target)
            st.session_state.reproduced = True
    verified = st.session_state.get("reproduced", False)
    folder = ROOT / "results/replay" if verified else REPORT
    if verified:
        st.success("Replayed reported results · all task scores and tables matched")
    else:
        st.caption("Committed reported results · replay needs no API key")

    def table(name):
        return pd.read_csv(folder / (name + ".csv"))

    m = table("aggregate_metrics")
    for col, r in zip(st.columns(len(m)), m.itertuples()):
        col.metric(r.condition.replace("_", " ").capitalize(), f"{r.accuracy:.2%}")
        col.caption(f"{r.correct} correct / {r.valid} valid")
    st.image(str(folder / "figures/accuracy.png"), use_container_width=True)
    overview, sub, inter, conf, cases = st.tabs(
        ["Overall", "Subgroups", "Interactions", "Confidence", "Cases"]
    )
    with overview:
        st.dataframe(m.set_index("condition").T, use_container_width=True)
        st.write("Cochran’s Q and exact McNemar tests · Holm across six pairs")
        st.dataframe(table("statistical_tests"), hide_index=True)
    with sub:
        st.markdown((folder / "subgroups.md").read_text())
        for name in ["subgroup_results", "subgroup_pairs"]:
            st.dataframe(table(name), hide_index=True)
    with inter:
        st.write(
            "Task-clustered GEE · accuracy differences on the full bank and log-odds sensitivity checks on subsets. See scope and excluded task counts."
        )
        df = table("interaction_tests")
        for kind, group in df.groupby("kind", sort=False):
            st.subheader(kind.replace("_", " ").capitalize())
            st.dataframe(group.dropna(axis=1, how="all"), hide_index=True)
        st.download_button(
            "Download interaction tests",
            (folder / "interaction_tests.csv").read_bytes(),
            "interaction_tests.csv",
        )
    with conf:
        st.image(str(folder / "figures/confidence.png"), use_container_width=True)
        st.markdown((folder / "confidence.md").read_text())
    with cases:
        rows = read(folder / "task_results.jsonl")
        panel = pd.DataFrame(rows).pivot(
            index="task_id", columns="condition", values="is_correct"
        )
        for label, mask in [
            ("Disagreement", panel.nunique(axis=1) > 1),
            ("All correct", panel.all(axis=1)),
            ("All incorrect", ~panel.any(axis=1)),
        ]:
            if mask.any():
                i = panel.index[mask][0]
                with st.expander(f"{label} · {i}"):
                    inspect(
                        rows,
                        next(t for t in tasks if t["task_id"] == i),
                        show_prompt=False,
                    )
elif mode == "Run Live Experiment":
    st.subheader("Live run · paid API requests")
    st.caption(
        f"{cfg['model']} · temperature {cfg['temperature']} · up to {cfg['max_tokens']} tokens per response"
    )
    chosen = st.multiselect("Conditions", CONDITIONS, default=list(CONDITIONS))
    n = st.number_input("Questions from the shared bank", 1, len(tasks), 1)
    with st.form("launch", clear_on_submit=True):
        key = st.text_input("OpenAI API key", type="password")
        submit = st.form_submit_button(f"Start live run · {len(chosen)*n} requests")
    if submit and not (key and chosen):
        st.warning("Provide a key and select at least one condition.")
    elif submit:
        out = ROOT / "results" / datetime.now().strftime("live_run_%Y%m%d_%H%M%S_%f")
        progress = st.progress(0)

        def update(i, total, r):
            progress.progress(i / total, text=f"{i} / {total} · {r['condition']}")
            if r["is_correct"] is None:
                st.warning(f"{r['task_id']} · {r.get('api_error',r['error_type'])}")

        live(out, conditions=chosen, n=n, key=key, progress=update)
        st.session_state.latest = out
    if "latest" in st.session_state:
        out = st.session_state.latest
        st.write("Live run", out.name)
        st.dataframe(pd.read_csv(out / "aggregate_metrics.csv"))
        st.json((out / "metadata.json").read_text(), expanded=False)
else:
    source = st.selectbox(
        "Source",
        [REPORT, *sorted((ROOT / "results").glob("live_run_*/task_results.jsonl"))],
        format_func=lambda p: "Reported run" if p == REPORT else p.parent.name,
    )
    rows = read(REPORT / "task_results.jsonl" if source == REPORT else source)
    available = {r["task_id"] for r in rows}
    i = st.selectbox(
        "Task ID", [t["task_id"] for t in tasks if t["task_id"] in available]
    )
    if i:
        inspect(rows, next(t for t in tasks if t["task_id"] == i))
