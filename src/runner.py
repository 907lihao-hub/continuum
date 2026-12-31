import json
import logging
import random
from datetime import datetime, timezone
from pathlib import Path
from .model_client import call, local_client
from .prompts import build
from .schemas import parse


def append(path: Path, row: dict) -> None:
    with path.open("a") as f:
        f.write(json.dumps(row) + "\n")


def score(row: dict) -> dict:
    result = dict(
        row, is_correct=None, error_type=None, task_difficulty=row["difficulty"]
    )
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


def run(tasks: list[dict], conditions: list[str], config: dict, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    client = local_client(config) if config["endpoint"] == "local" else call
    jobs = [(task, c) for task in tasks for c in conditions]
    random.Random(config["seed"]).shuffle(jobs)
    for i, (task, condition) in enumerate(jobs, 1):
        prompt = build(condition, task)
        row = dict(
            task,
            condition=condition,
            config=config,
            request_prompt=prompt,
            timestamp=datetime.now(timezone.utc).isoformat(),
            **client(prompt, config)
        )
        append(folder / "raw.jsonl", row)
        result = score(row)
        append(folder / "results.jsonl", result)
        logging.info(
            "%d/%d %s %s %s",
            i,
            len(jobs),
            condition,
            task["task_id"],
            result["error_type"] or "correct",
        )
        if row.get("api_error") == "HTTP 401":
            raise SystemExit("HTTP 401. Authentication failed. Check the full secret key and project access.")
        if row.get("api_error") == "HTTP 403":
            raise SystemExit("HTTP 403. Access denied. Check project and model permissions.")
