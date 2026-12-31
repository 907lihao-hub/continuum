"""Input integrity and metadata shared by live collection and offline replay."""

import hashlib, json, platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import yaml
from .prompts import CONDITIONS
from .schemas import response_format
from .task_generators import solve

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/final_experiment.yaml"
TASKS = ROOT / "data/tasks.jsonl"
REPORT = ROOT / "results/reported_run"


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    with Path(path).open() as f:
        return [json.loads(s) for s in f]


def write(path, items):
    with Path(path).open("w") as f:
        for item in items:
            f.write(json.dumps(item) + "\n")


def inputs(path=CONFIG):
    config = yaml.safe_load(Path(path).read_text())
    if (
        config != yaml.safe_load(CONFIG.read_text())
        or config["endpoint"] != "https://api.openai.com/v1/chat/completions"
    ):
        raise ValueError("Only the final experiment configuration is supported")
    if list(config["frames"]) != list(CONDITIONS) or json.dumps(
        config["response_format"]
    ) != json.dumps(response_format(True)):
        raise ValueError("Wrong conditions or schema order")
    tasks = read(TASKS)
    if (
        len(tasks) != 400
        or len({t["task_id"] for t in tasks}) != 400
        or any(solve(t["prompt"]) != t["gold_answer"] for t in tasks)
    ):
        raise ValueError("Invalid task bank")
    return config, tasks


def hashes(cfg):
    return dict(
        task_sha256=sha(TASKS),
        config_sha256=sha(CONFIG),
        prompt_sha256=hashlib.sha256(
            json.dumps([cfg["frames"], cfg["format"]]).encode()
        ).hexdigest(),
    )


def metadata(cfg, tasks, conditions, mode):
    return dict(
        mode=mode,
        timestamp=now(),
        model=cfg["model"],
        temperature=cfg["temperature"],
        max_tokens=cfg["max_tokens"],
        shuffle_seed=cfg["seed"],
        api_seed=None,
        conditions=list(conditions),
        task_ids=[t["task_id"] for t in tasks],
        python=platform.python_version(),
        packages={
            x.split("==")[0]: version(x.split("==")[0])
            for x in (ROOT / "requirements.txt").read_text().splitlines()
            if x.strip()
        },
        **hashes(cfg),
    )


def finish(folder, meta, rows):
    meta.update(
        valid_responses=sum(r["is_correct"] is not None for r in rows),
        failed_requests=sum(r["error_type"] == "api_error" for r in rows),
        parse_errors=sum(r["error_type"] == "parse_error" for r in rows),
        returned_models=sorted(
            {r["returned_model"] for r in rows if r.get("returned_model")}
        ),
        raw_sha256=sha(folder / "raw_responses.jsonl"),
        record_count=len(rows),
    )
    (folder / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n")


def protect(path):
    path = Path(path).resolve()
    if path == REPORT.resolve() or REPORT.resolve() in path.parents:
        raise ValueError("Reported results are read-only")
    return path
