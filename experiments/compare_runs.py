from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import argparse
import pandas as pd
from src.runner import load_run

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs=2, type=Path)
    a = p.parse_args()

    def series(path):
        return (
            pd.DataFrame(load_run(path)[0])
            .set_index(["task_id", "condition"])
            .is_correct
        )

    data = pd.concat([series(d) for d in a.runs], keys=["first", "second"], axis=1)
    matched = data.dropna().astype(int)
    print("Unmatched or invalid:", len(data) - len(matched))
    print(
        matched.assign(delta=matched.second - matched["first"])
        .groupby(level=1)
        .agg({"first": "mean", "second": "mean", "delta": ["mean", "size"]})
    )
