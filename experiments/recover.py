"""Recover only archived transport failures, with no writes to source runs."""

import sys, os, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.neutral import (
    baseline,
    read,
    validate,
    NEUTRAL,
    OUT,
    BASE,
    ROOT,
    score,
    append,
)
from experiments.four_condition import analyze
from src.runner import run

RETRY = ROOT / "recovery-only"
DEST = ROOT / "four-condition-recovered"


def key(r):
    return r["task_id"], r["condition"]


def recover():
    s, tasks, old = baseline()
    neutral = read(OUT / "results.jsonl")
    validate(neutral, tasks, s["config"], [NEUTRAL])
    for path, rows in [(BASE, old), (OUT, neutral)]:
        if [score(r) for r in read(path / "raw.jsonl")] != rows:
            raise ValueError("Source records do not match")
    failed = {key(r): r for r in old + neutral if r["is_correct"] is None}
    if len(failed) != 3 or not all(
        r.get("api_error") == "ConnectionResetError" for r in failed.values()
    ):
        raise ValueError("Unexpected recovery set")
    RETRY.mkdir(exist_ok=True)
    raw = read(RETRY / "raw.jsonl")
    parsed = read(RETRY / "results.jsonl")
    if parsed != [score(r) for r in raw[: len(parsed)]]:
        raise ValueError("Recovery files disagree")
    for r in raw[len(parsed) :]:
        append(RETRY / "results.jsonl", score(r))
    done = {key(r) for r in raw}
    if len(done) != len(raw) or not done <= failed.keys():
        raise ValueError("Unexpected retry records")
    logging.basicConfig(level=logging.INFO)
    for i, c in failed.keys() - done:
        if not os.getenv("OPENAI_API_KEY"):
            raise SystemExit("Use Recover.command")
        print(i, c, flush=True)
        run([tasks[i]], [c], s["config"], RETRY)
    recovered = read(RETRY / "results.jsonl")
    if {key(r) for r in recovered} != failed.keys():
        raise ValueError("Missing recovery attempts")
    analyze(DEST, recovered)


if __name__ == "__main__":
    recover()
