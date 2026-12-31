import csv
import json
import statistics as stats
from itertools import combinations
from pathlib import Path
from .prompts import FRAMES
from .task_generators import TYPES, LEVELS

OVERCONFIDENCE_THRESHOLD = 0.8


def mean(values):
    values = list(values)
    return stats.fmean(values) if values else None


def metrics(rows: list[dict]) -> dict:
    valid = [r for r in rows if r["is_correct"] is not None]
    errors = [r for r in valid if not r["is_correct"]]
    correct = [r for r in valid if r["is_correct"]]
    flagged = [r for r in valid if r["needs_verification"]]
    claims = [r for r in valid if r["task_type"] == "claim"]
    uncertain = [bool(r["uncertainty"].strip()) for r in valid]
    wrong = [not r["is_correct"] for r in valid]
    costs = [r["estimated_cost"] for r in rows]
    bins = [[] for _ in range(10)]
    for r in valid:
        bins[min(9, int(r["confidence"] * 10))].append(r)
    ece = sum(abs(sum(r["confidence"] - r["is_correct"] for r in b)) for b in bins)
    # TODO: preregister the high-confidence cutoff before confirmatory runs.
    out = dict(
        attempted=len(rows),
        valid=len(valid),
        parse_errors=sum(r["error_type"] == "parse_error" for r in rows),
        api_errors=sum(r["error_type"] == "api_error" for r in rows),
        accuracy=mean(r["is_correct"] for r in valid),
        error_rate=mean(wrong),
        avg_confidence=mean(r["confidence"] for r in valid),
        avg_confidence_correct=mean(r["confidence"] for r in correct),
        avg_confidence_incorrect=mean(r["confidence"] for r in errors),
        overconfidence_rate=mean(
            r["confidence"] >= OVERCONFIDENCE_THRESHOLD and not r["is_correct"] for r in valid
        ),
        calibration_ece=ece / len(valid) if valid else None,
        brier=mean((r["confidence"] - r["is_correct"]) ** 2 for r in valid),
        verification_rate=mean(r["needs_verification"] for r in valid),
        verification_precision=mean(not r["is_correct"] for r in flagged),
        verification_recall=mean(r["needs_verification"] for r in errors),
        uncertainty_rate=mean(uncertain),
        uncertainty_error_correlation=(
            stats.correlation(uncertain, wrong)
            if len(set(uncertain)) == len(set(wrong)) == 2
            else None
        ),
        claim_precision=mean(
            r["is_correct"]
            for r in claims
            if r["model_answer"].strip().lower() == "true"
        ),
        claim_recall=mean(
            r["is_correct"] for r in claims if r["gold_answer"] == "true"
        ),
        avg_answer_length=mean(len(r["model_answer"]) for r in valid),
        avg_explanation_length=mean(len(r["short_explanation"]) for r in valid),
        avg_latency=mean(r["latency_seconds"] for r in rows),
        estimated_cost=sum(costs) if None not in costs else None,
    )
    for field, labels in (("task_type", TYPES), ("difficulty", LEVELS)):
        for label in labels:
            out["accuracy_" + label] = mean(
                r["is_correct"] for r in valid if r[field] == label
            )
    return out


def paired(groups: dict) -> list[dict]:
    scores = {
        c: {
            r["task_id"]: int(r["is_correct"])
            for r in rows
            if r["is_correct"] is not None
        }
        for c, rows in groups.items()
    }
    pairs = []
    for a, b in combinations(scores, 2):
        ids = scores[a].keys() & scores[b].keys()
        delta = [scores[b][i] - scores[a][i] for i in ids]
        pairs.append(
            dict(
                reference=a,
                comparison=b,
                matched=len(ids),
                accuracy_difference=mean(delta),
                gains=delta.count(1),
                losses=delta.count(-1),
            )
        )
    return pairs


def write_csv(path: Path, rows: list[dict], fields=None) -> None:
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def display(value) -> str:
    return (
        "N/A"
        if value is None
        else f"{value:.4g}" if isinstance(value, float) else str(value)
    )


def analyze(folder: Path) -> None:
    rows = [json.loads(s) for s in (folder / "results.jsonl").read_text().splitlines()]
    if not rows or len({(r["task_id"], r["condition"]) for r in rows}) != len(rows):
        raise ValueError("Empty or duplicated observations")
    if any(r["config"] != rows[0]["config"] for r in rows):
        raise ValueError("Mixed controls")
    groups = {c: [r for r in rows if r["condition"] == c] for c in FRAMES}
    groups = {c: rs for c, rs in groups.items() if rs}
    totals = [dict(condition=c, **metrics(rs)) for c, rs in groups.items()]
    pairs = paired(groups)
    write_csv(folder / "aggregate_metrics.csv", totals)
    write_csv(
        folder / "paired.csv",
        pairs,
        [
            "reference",
            "comparison",
            "matched",
            "accuracy_difference",
            "gains",
            "losses",
        ],
    )
    lines = [
        "# Continuum",
        "",
        f"Model `{rows[0]['config']['model']}`. Only valid responses enter accuracy and self-report metrics. N/A means unavailable.",
        "",
    ]
    fields = "condition attempted valid parse_errors api_errors accuracy avg_confidence overconfidence_rate verification_rate avg_latency estimated_cost".split()
    lines += ["| " + " | ".join(fields) + " |", "|" + "---|" * len(fields)]
    for row in totals:
        lines.append("| " + " | ".join(display(row[k]) for k in fields) + " |")
    lines += ["", "## Paired accuracy differences", ""]
    for pair in pairs:
        lines.append(
            "- {comparison} minus {reference} ({matched} pairs) → ".format(**pair)
            + display(pair["accuracy_difference"])
        )
    if not pairs:
        lines.append("A second condition is needed.")
    if not any(r["valid"] for r in totals):
        lines.append(
            "\nNo valid answers. No inference about oversight effects is possible."
        )
    (folder / "summary.md").write_text("\n".join(lines) + "\n")
    for field in (
        "accuracy",
        "avg_confidence",
        "verification_rate",
        "avg_latency",
        "parse_errors",
    ):
        svg = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="190" font-family="sans-serif" fill="#173452">',
            '<rect width="640" height="190" fill="white"/>',
            f'<text x="16" y="26" font-weight="bold">{field.replace("_"," ").title()}</text>',
        ]
        scale = max([1] + [r[field] or 0 for r in totals])
        for i, row in enumerate(totals):
            y = 62 + i * 44
            value = row[field]
            svg += [
                f'<text x="16" y="{y}">{row["condition"]}</text>',
                f'<rect x="170" y="{y-15}" width="{350*(value or 0)/scale}" height="18" fill="#148575"/>',
                f'<text x="545" y="{y}">{display(value)}</text>',
            ]
        (folder / f"{field}.svg").write_text("\n".join(svg + ["</svg>"]))
