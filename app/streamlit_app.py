import sys
import json
from pathlib import Path
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.task_generators import DATA, TYPES, LEVELS, recompute
from src.expanded import DESCRIPTIONS, solve
from src.prompts import FRAMES, build

st.set_page_config(page_title="Continuum", layout="wide")
st.title("Continuum")
bank, reports = st.tabs(["Question bank", "Experiment results"])


def check_answer(task: dict) -> str | None:
    # An older Streamlit session may still have the original height-only parser.
    checker = solve if task.get("family") in DESCRIPTIONS else recompute
    try:
        return checker(task["prompt"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def show_bank():
    tasks = [json.loads(line) for line in DATA.read_text().splitlines()]
    checks = {t["task_id"]: check_answer(t) for t in tasks}
    verified = sum(checks[t["task_id"]] == t["gold_answer"] for t in tasks)
    if verified < len(tasks):
        st.warning(
            f"{len(tasks)-verified} questions could not be verified. Saved answers are unchanged."
        )
    st.subheader(f"{len(tasks)} questions · {verified} gold answers verified")
    st.caption(
        "Gold answers are computed in Python and kept out of model requests. Select a row to inspect the full question below."
    )
    families = sorted({t.get("family", "Original") for t in tasks})
    family = st.radio("Question family", ["All", *families], horizontal=True)
    a, b, c = st.columns([1, 1, 2])
    kind = a.selectbox("Task type", ["All", *TYPES])
    difficulty = b.selectbox("Difficulty", ["All", *LEVELS])
    query = (
        c.text_input("Search questions or IDs", placeholder="Try P905 or 42:logic:0")
        .strip()
        .lower()
    )
    filtered = [
        t
        for t in tasks
        if family in ("All", t.get("family", "Original"))
        and kind in ("All", t["task_type"])
        and difficulty in ("All", t["difficulty"])
        and query in (t["task_id"] + " " + t["prompt"]).lower()
    ]
    if not filtered:
        st.info("No matches. Try a different search or filter.")
        return
    frame = pd.DataFrame(filtered)
    view = frame[["task_type", "difficulty", "prompt", "gold_answer", "task_id"]].copy()
    view["prompt"] = view.prompt.str.split("\n").str[0]
    view.columns = ["Type", "Difficulty", "Question", "Gold answer", "Task ID"]
    selection = st.dataframe(
        view,
        hide_index=True,
        use_container_width=True,
        height=248,
        column_config={"Question": st.column_config.TextColumn(width="large")},
        on_select="rerun",
        selection_mode="single-row",
        key=f"bank-{family}-{kind}-{difficulty}-{query}",
    )
    indexes = selection.selection.rows
    t = filtered[indexes[0] if indexes else 0]
    with st.container(border=True):
        left, right = st.columns([3, 1])
        left.caption(
            f"{t['task_id']}  ·  {t['difficulty']}  ·  Seed {t['generator_seed']}"
        )
        question, *facts = t["prompt"].splitlines()
        left.write(question)
        if facts:
            left.text("\n".join(facts))
        right.metric("Gold answer", t["gold_answer"])
        checked = checks[t["task_id"]]
        if checked is None:
            right.warning("Unable to verify this question")
        elif checked == t["gold_answer"]:
            right.success("Verified from prompt")
        else:
            right.error(f"Recomputed as {checked}")
        st.caption(
            DESCRIPTIONS.get(t.get("family"))
            or {
                "logic": "The checker orders people from tallest to shortest and maps the requested rank to its option.",
                "claim": "The checker reconstructs the height order and compares the two positions.",
                "arithmetic": "The checker evaluates the nested integer operations from the innermost parentheses outward.",
            }[t["task_type"]]
        )
        with st.expander("Preview the exact model prompt"):
            condition = st.radio("Condition", list(FRAMES), horizontal=True)
            st.code(build(condition, t), language=None, wrap_lines=True)
    st.download_button(
        f"Download {len(filtered)} questions and gold answers (CSV)",
        frame.to_csv(index=False),
        "continuum-questions.csv",
        "text/csv",
    )


with bank:
    show_bank()

with reports:
    root = Path(__file__).resolve().parents[1] / "experiments/results"
    runs = sorted(p.parent.name for p in root.glob("*/aggregate_metrics.csv"))
    if not runs:
        st.info("Run experiments/analyze_results.py to prepare a report.")
        st.stop()
    folder = root / st.selectbox("Experiment", runs)
    comparison = folder / "order_comparison.md"
    if comparison.exists():
        st.markdown(comparison.read_text())
    st.markdown((folder / "summary.md").read_text().split("\n", 1)[1])
    if (folder / "mcnemar.csv").exists():
        st.download_button(
            "Download complete four-condition pairs",
            (folder / "results.csv").read_bytes(),
            "four-condition-paired.csv",
            "text/csv",
        )
    table = pd.read_csv(folder / "aggregate_metrics.csv").set_index("condition")
    if table.valid.sum():
        st.subheader("Accuracy by condition")
        st.caption(
            "Valid means the response could be scored. Accuracy is correct answers divided by valid responses."
        )
        for column, (condition, row) in zip(st.columns(len(table)), table.iterrows()):
            if row.valid:
                correct = round(row.accuracy * row.valid)
                column.metric(
                    condition.replace("_", " ").title(), f"{row.accuracy:.2%}"
                )
                column.caption(
                    f"{correct} correct of {int(row.valid)} valid · {int(row.attempted)} attempted"
                )
            else:
                column.metric(condition, "N/A")
        st.bar_chart(
            table[["accuracy"]].mul(100).rename(columns={"accuracy": "Accuracy (%)"}),
            y_label="Accuracy (%)",
        )
    else:
        st.bar_chart(table[["parse_errors", "api_errors"]])
    if (folder / "confidence.md").exists():
        st.markdown((folder / "confidence.md").read_text())
        st.image(str(folder / "confidence.png"), use_container_width=True)
        st.download_button(
            "Download confidence distribution",
            (folder / "confidence_distribution.csv").read_bytes(),
            "confidence_distribution.csv",
            "text/csv",
        )
    if (folder / "subgroups.md").exists():
        with st.expander("Accuracy by question type and difficulty"):
            st.markdown((folder / "subgroups.md").read_text())
            st.download_button(
                "Download all pairwise tests",
                (folder / "subgroup_pairs.csv").read_bytes(),
                "subgroup_pairs.csv",
                "text/csv",
            )
    st.subheader("All metrics")
    st.dataframe(table.T)
    rows = [json.loads(s) for s in (folder / "results.jsonl").read_text().splitlines()]
    task = st.selectbox("Inspect a task", sorted({r["task_id"] for r in rows}))
    for row in rows:
        if row["task_id"] == task:
            with st.expander(row["condition"]):
                st.json(row)
