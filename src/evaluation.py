import csv

import statistics as stats
from pathlib import Path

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
            r["confidence"] >= OVERCONFIDENCE_THRESHOLD and not r["is_correct"]
            for r in valid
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


def write_csv(path: Path, rows: list[dict], fields=None) -> None:
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields or list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
