import json, random, os
from .model_client import call
from .schemas import parse
from .prompts import build, CONDITIONS
from .provenance import (
    CONFIG,
    REPORT,
    inputs,
    metadata,
    finish,
    read,
    write,
    protect,
    now,
    sha,
    hashes,
)
from .evaluation import metrics, write_csv


def score(row: dict) -> dict:
    result = dict(row, is_correct=None, error_type=None)
    if "api_error" in row:
        return dict(result, error_type="api_error")
    try:
        result.update(parse(row["raw_response"]))
    except (ValueError, TypeError, RecursionError) as exc:
        return dict(result, error_type="parse_error", parse_error=str(exc))
    result["is_correct"] = (
        result["model_answer"].strip().casefold() == row["gold_answer"].casefold()
    )
    if not result["is_correct"]:
        result["error_type"] = "wrong_answer"
    return result


def evaluate(raw, task, cfg):
    if raw["request_prompt"] != build(raw["condition"], task, cfg):
        raise ValueError("Archived prompt mismatch")
    usage = raw.get("usage", {})
    a, b = cfg["rates"]
    cost = (
        (a * usage["prompt_tokens"] + b * usage["completion_tokens"]) / 1e6
        if "prompt_tokens" in usage and "completion_tokens" in usage
        else None
    )
    result = score(dict(raw, **task, estimated_cost=cost))
    result.pop("raw_response")
    result.pop("request_prompt")
    return result


def aggregate(folder, rows, conditions):
    out = []
    for c in conditions:
        group = [r for r in rows if r["condition"] == c]
        if group:
            out.append(
                dict(
                    condition=c,
                    correct=sum(r["is_correct"] is True for r in group),
                    **metrics(group),
                )
            )
    if out:
        write_csv(folder / "aggregate_metrics.csv", out)
    return out


def live(folder, config=CONFIG, conditions=CONDITIONS, n=400, key=None, progress=None):
    key = key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError("Missing OPENAI_API_KEY")
    cfg, tasks = inputs(config)
    if (
        not conditions
        or len(set(conditions)) != len(conditions)
        or not set(conditions) <= set(CONDITIONS)
        or not 1 <= n <= len(tasks)
    ):
        raise ValueError("Invalid condition selection or task count")
    folder = protect(folder)
    folder.mkdir(parents=True, exist_ok=False)
    frozen = json.loads((REPORT / "metadata.json").read_text())
    if any(frozen[k] != v for k, v in hashes(cfg).items()):
        raise ValueError("Live inputs differ from the reported protocol")
    tasks = tasks[:n]
    meta = metadata(cfg, tasks, conditions, "live")
    jobs = [(t, c) for t in tasks for c in conditions]
    random.Random(cfg["seed"]).shuffle(jobs)
    rows = []
    with (
        (folder / "raw_responses.jsonl").open("x") as rawfile,
        (folder / "task_results.jsonl").open("x") as parsed,
    ):
        try:
            for task, c in jobs:
                prompt = build(c, task, cfg)
                raw = dict(
                    task_id=task["task_id"],
                    condition=c,
                    request_prompt=prompt,
                    timestamp=now(),
                    **call(prompt, cfg, key),
                )
                print(json.dumps(raw), file=rawfile, flush=True)
                row = evaluate(raw, task, cfg)
                print(json.dumps(row), file=parsed, flush=True)
                rows.append(row)
                if progress:
                    progress(len(rows), len(jobs), row)
                if raw.get("api_error") in ("HTTP 401", "HTTP 403"):
                    break
        finally:
            meta["unattempted"] = len(jobs) - len(rows)
            finish(folder, meta, rows)
            aggregate(folder, rows, conditions)
    return rows


def load_run(source):
    cfg, tasks = inputs()
    lookup = {t["task_id"]: t for t in tasks}
    meta = json.loads((source / "metadata.json").read_text())
    if (
        any(meta[k] != v for k, v in hashes(cfg).items())
        or sha(source / "raw_responses.jsonl") != meta["raw_sha256"]
    ):
        raise ValueError("Source hash mismatch")
    rows = [
        evaluate(r, lookup[r["task_id"]], cfg)
        for r in read(source / "raw_responses.jsonl")
    ]
    expected = {(i, c) for i in meta["task_ids"] for c in meta["conditions"]}
    if (
        len(rows) != len(expected)
        or {(r["task_id"], r["condition"]) for r in rows} != expected
    ):
        raise ValueError("Duplicate or missing task-condition pairs")
    if sum(r["is_correct"] is not None for r in rows) != meta["valid_responses"]:
        raise ValueError("Validity count differs from metadata")
    return rows, meta


def analyze(source, folder):
    from .statistics import analyze as statistics
    from .interaction_analysis import analyze_interactions
    from .plotting import plot

    rows, meta = load_run(source)
    folder = protect(folder)
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "task_results.jsonl", rows)
    totals = aggregate(folder, rows, meta["conditions"])
    if (
        set(meta["conditions"]) != set(CONDITIONS)
        or len(meta["task_ids"]) != 400
        or meta["valid_responses"] != 1600
    ):
        raise ValueError(
            "Descriptive statistics only. Full inference requires 400 complete four-condition blocks."
        )
    statistics(folder, rows)
    analyze_interactions(rows, meta["task_ids"]).to_csv(
        folder / "interaction_tests.csv", index=False, float_format="%.12g"
    )
    plot(folder, rows, totals)
    return totals


def replay(folder):
    import pandas as pd

    totals = analyze(REPORT, folder)
    for path in REPORT.glob("*.csv"):
        pd.testing.assert_frame_equal(
            pd.read_csv(path), pd.read_csv(folder / path.name), rtol=1e-8, atol=1e-11
        )
    if read(REPORT / "task_results.jsonl") != read(folder / "task_results.jsonl"):
        raise ValueError("Task scores differ from report")
    return totals
