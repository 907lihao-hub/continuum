"""Replay the original protocol, changing only the structured output order."""

import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runner import run
from src.evaluation import analyze, write_csv
from src.prompts import FORMAT, FRAMES, build

ROOT = Path(__file__).resolve().parent / "results"
BASE = ROOT / "openai-full-20261230-202321"


def load(folder: Path, first: str) -> dict:
    rows = {}
    for line in (folder / "results.jsonl").read_text().splitlines():
        r = json.loads(line)
        key = (r["task_id"], r["condition"])
        if key in rows or r["request_prompt"] != build(key[1], r):
            raise ValueError("Duplicate observation or changed prompt")
        if (
            r["is_correct"] is not None
            and next(iter(json.loads(r["raw_response"]))) != first
        ):
            raise ValueError("Unexpected output order")
        rows[key] = r
    return rows


def compare(old: dict, new: dict, folder: Path) -> None:
    if list(old) != list(new):
        raise ValueError("Trial order or coverage changed")
    pairs = [
        (a, new[k])
        for k, a in old.items()
        if a["is_correct"] is not None and new[k]["is_correct"] is not None
    ]
    lines = [
        "## Output order comparison",
        "",
        f"Reference run `{BASE.name}`. Only matched valid answers count. {len(old)-len(pairs)} unmatched observations excluded.",
        "",
        "| Group | Pairs | Answer first | Explanation first | Change (pp) | Gains | Losses |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    stats = []
    for group in ["Overall", *FRAMES, "arithmetic", "logic", "claim"]:
        subset = [
            (a, b)
            for a, b in pairs
            if group in ("Overall", a["condition"], a["task_type"])
        ]
        n = len(subset)
        if not n:
            continue
        before = sum(a["is_correct"] for a, b in subset) / n
        after = sum(b["is_correct"] for a, b in subset) / n
        gains = sum(not a["is_correct"] and b["is_correct"] for a, b in subset)
        losses = sum(a["is_correct"] and not b["is_correct"] for a, b in subset)
        lines.append(
            f"| {group} | {n} | {before:.2%} | {after:.2%} | {(after-before)*100:+.2f} | {gains} | {losses} |"
        )
        stats.append(
            dict(
                group=group,
                pairs=n,
                answer_first=before,
                explanation_first=after,
                delta_pp=(after - before) * 100,
                gains=gains,
                losses=losses,
                confidence_change=sum(
                    b["confidence"] - a["confidence"] for a, b in subset
                )
                / n,
                verification_rate_change=sum(
                    b["needs_verification"] - a["needs_verification"] for a, b in subset
                )
                / n,
            )
        )
    if stats:
        write_csv(folder / "order_comparison.csv", stats)
    lines.extend(
        [
            "",
            "Gains and losses count wrong-to-right and right-to-wrong transitions. Separate runs can differ for reasons beyond field order.",
        ]
    )
    report = "\n".join(lines)
    (folder / "order_comparison.md").write_text(report)
    print(report)


def main() -> None:
    spec = json.loads((BASE / "manifest.json").read_text())
    old = load(BASE, "answer")
    if len(old) != 300 or spec["frames"] != FRAMES or spec["format"] != FORMAT:
        raise ValueError("Baseline protocol mismatch")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Use the explanation-first launcher")
    spec["config"]["explanation_first"] = True
    folder = ROOT / sys.argv[1]
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps(spec, indent=2))
    logging.basicConfig(level=logging.INFO)
    run(spec["tasks"], list(FRAMES), spec["config"], folder)
    analyze(folder)
    compare(old, load(folder, "short_explanation"), folder)


if __name__ == "__main__":
    main()
