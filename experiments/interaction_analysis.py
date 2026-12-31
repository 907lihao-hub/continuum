from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import argparse
from src.runner import load_run
from src.provenance import REPORT, ROOT, protect
from src.interaction_analysis import analyze_interactions

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, default=REPORT)
    a = p.parse_args()
    rows, meta = load_run(a.run)
    if len(meta["task_ids"]) != 400:
        raise SystemExit("Interaction models require the complete bank")
    result = analyze_interactions(rows, meta["task_ids"])
    out = protect(
        a.run / "analysis" if a.run.resolve() != REPORT else ROOT / "results/replay"
    )
    out.mkdir(parents=True, exist_ok=True)
    result.to_csv(out / "interaction_tests.csv", index=False, float_format="%.12g")
    print(result.query("kind=='omnibus'").to_string(index=False))
