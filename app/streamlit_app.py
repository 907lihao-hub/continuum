from pathlib import Path
import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Continuum", layout="wide")
st.title("Continuum")
st.caption("First answers under three oversight prompts")
root = Path(__file__).resolve().parents[1] / "experiments/results"
runs = sorted(p.parent.name for p in root.glob("*/aggregate_metrics.csv"))
if not runs:
    st.info("Run experiments/analyze_results.py to prepare a report.")
    st.stop()
folder = root / st.selectbox("Experiment", runs)
st.markdown((folder / "summary.md").read_text().split("\n", 1)[1])
table = pd.read_csv(folder / "aggregate_metrics.csv").set_index("condition")
if table.valid.sum():
    st.bar_chart(table[["accuracy", "avg_confidence", "verification_rate"]])
else:
    st.bar_chart(table[["parse_errors", "api_errors"]])
st.subheader("All metrics")
st.dataframe(table.T)
rows = [json.loads(s) for s in (folder / "results.jsonl").read_text().splitlines()]
task = st.selectbox("Inspect a task", sorted({r["task_id"] for r in rows}))
for row in rows:
    if row["task_id"] == task:
        with st.expander(row["condition"]):
            st.json(row)
