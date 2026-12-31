from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import argparse
from src.runner import live
from src.provenance import CONFIG
from src.prompts import CONDITIONS

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, default=CONFIG)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=CONDITIONS)
    p.add_argument("--n-tasks", type=int, default=400)
    a = p.parse_args()

    def status(i, n, row):
        print(
            f"{i}/{n}",
            row["condition"],
            row["task_id"],
            row.get("api_error") or row["error_type"] or "correct",
            flush=True,
        )

    rows = live(a.output_dir, a.config, a.conditions, a.n_tasks, progress=status)
    if any(r["is_correct"] is None for r in rows):
        raise SystemExit("Incomplete live sample. See metadata.json.")
