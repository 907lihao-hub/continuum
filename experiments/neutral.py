"""Only replay tasks from the archived 400-question experiment."""

import sys, json, os, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.prompts import NEUTRAL, NEUTRAL_FRAME, FRAMES, FORMAT, build
from src.runner import run, score, append
from src.schemas import response_format

ROOT = Path(__file__).resolve().parent / "results"
BASE = ROOT / "new-400-20261230-205419"
OUT = ROOT / "neutral-400"
REPORT = ROOT / "four-condition-400"


def read(path):
    return (
        [json.loads(line) for line in path.read_text().splitlines()]
        if path.exists()
        else []
    )


def baseline():
    s = json.loads((BASE / "manifest.json").read_text())
    tasks = {t["task_id"]: t for t in s["tasks"]}
    if (
        len(tasks) != 400
        or len(s["tasks"]) != 400
        or s["format"] != FORMAT
        or s["frames"] != FRAMES
        or s["config"]
        != {
            "model": "gpt-5.4-mini-2026-03-17",
            "temperature": 0,
            "max_tokens": 300,
            "rates": [0.75, 4.5],
            "seed": 42,
            "endpoint": "https://api.openai.com/v1/chat/completions",
            "explanation_first": True,
        }
    ):
        raise ValueError("Unexpected baseline settings")
    original = read(BASE / "results.jsonl")
    validate(original, tasks, s["config"], FRAMES)
    return s, tasks, original


def validate(rows, tasks, config, conditions, complete=True):
    seen = set()
    for r in rows:
        i, c = r["task_id"], r["condition"]
        if (
            (i, c) in seen
            or c not in conditions
            or r["config"] != config
            or r["request_prompt"] != build(c, tasks[i])
            or any(r[k] != v for k, v in tasks[i].items())
        ):
            raise ValueError("Unexpected task, condition, prompt or configuration")
        seen.add((i, c))
    if complete and len(seen) != len(tasks) * len(conditions):
        raise ValueError("Incomplete run")


def collect():
    s, tasks, _ = baseline()
    OUT.mkdir(exist_ok=True)
    spec = dict(
        s,
        frames={NEUTRAL: NEUTRAL_FRAME},
        source=BASE.name,
        response_format=response_format(True),
    )
    path = OUT / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != spec:
        raise ValueError("Changed protocol")
    if not path.exists():
        path.write_text(json.dumps(spec, indent=2))
    raw = read(OUT / "raw.jsonl")
    validate(raw, tasks, s["config"], [NEUTRAL], False)
    parsed = read(OUT / "results.jsonl")
    if parsed != [score(r) for r in raw[: len(parsed)]]:
        raise ValueError("Parsed records differ from raw data")
    for r in raw[len(parsed) :]:
        append(OUT / "results.jsonl", score(r))
    done = {r["task_id"] for r in raw}
    pending = [t for i, t in tasks.items() if i not in done]
    if pending:
        if not os.getenv("OPENAI_API_KEY"):
            raise SystemExit("Use Neutral-400.command to enter the key privately.")
        logging.basicConfig(level=logging.INFO)
        run(pending, [NEUTRAL], s["config"], OUT)


if __name__ == "__main__":
    collect()
