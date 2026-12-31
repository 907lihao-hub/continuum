"""Offline matched analysis. Never call the API or modify source runs."""

import math
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.neutral import (
    baseline,
    BASE,
    OUT,
    REPORT,
    NEUTRAL,
    FRAMES,
    NEUTRAL_FRAME,
    read,
    validate,
    score,
)
from src.evaluation import metrics, write_csv

CONDITIONS = [*FRAMES, NEUTRAL]


def tests(blocks):
    # Rows are complete questions. The chi-square(3) survival function is closed form.
    totals = list(map(sum, zip(*blocks)))
    denominator = sum(sum(b) * (4 - sum(b)) for b in blocks)
    q = (
        3 * (4 * sum(t * t for t in totals) - sum(totals) ** 2) / denominator
        if denominator
        else None
    )
    p = (
        math.erfc(math.sqrt(q / 2)) + math.sqrt(2 * q / math.pi) * math.exp(-q / 2)
        if q is not None
        else None
    )
    comparisons = []
    for i, j in [(0, 3), (3, 1), (3, 2), (1, 2), (0, 1), (0, 2)]:
        w = sum(b[i] > b[j] for b in blocks)
        l = sum(b[i] < b[j] for b in blocks)
        n = w + l
        prob = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(w, l) + 1)) / 2**n)
        comparisons.append(
            dict(
                first=CONDITIONS[i],
                second=CONDITIONS[j],
                matched=len(blocks),
                first_only_correct=w,
                second_only_correct=l,
                delta_pp=100 * (w - l) / len(blocks),
                exact_p=prob,
            )
        )
    adj = 0
    for rank, t in enumerate(sorted(comparisons, key=lambda x: x["exact_p"])):
        adj = max(adj, min(1, (6 - rank) * t["exact_p"]))
        t["holm_p"] = adj
    return q, p, comparisons


def save_rows(folder, name, rows):
    (folder / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows))
    fields = "task_id condition task_type family difficulty prompt gold_answer model_answer is_correct error_type confidence uncertainty needs_verification short_explanation latency_seconds estimated_cost".split()
    write_csv(folder / (name + ".csv"), [{k: r.get(k) for k in fields} for r in rows])


def table(rows):
    lines = [
        "|Condition|Correct / valid|Accuracy|Error|Confidence|Overconfident|Verify|Explanation chars|Latency (s)|Est. USD|",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        cost = "N/A" if r["estimated_cost"] is None else f"{r['estimated_cost']:.5f}"
        lines.append(
            f"|{r['condition']}|{r['correct']}/{r['valid']}|{r['accuracy']:.2%}|{r['error_rate']:.2%}|{r['avg_confidence']:.2%}|{r['overconfidence_rate']:.2%}|{r['verification_rate']:.2%}|{r['avg_explanation_length']:.1f}|{r['avg_latency']:.3f}|{cost}|"
        )
    return lines


def analyze(folder=REPORT, recovered=()):
    s, tasks, original = baseline()
    neutral = read(OUT / "results.jsonl")
    validate(neutral, tasks, s["config"], [NEUTRAL])
    if neutral != [score(r) for r in read(OUT / "raw.jsonl")]:
        raise ValueError("Neutral raw and parsed records disagree")
    data = {(r["task_id"], r["condition"]): r for r in original + neutral}
    for replacement in recovered:
        key = replacement["task_id"], replacement["condition"]
        prior = data[key]
        if prior["is_correct"] is not None or any(
            prior[k] != replacement[k]
            for k in ("request_prompt", "config", "prompt", "gold_answer")
        ):
            raise ValueError(
                "Recovery would overwrite a valid response or change the request"
            )
        if replacement["is_correct"] is not None:
            data[key] = replacement
    for r in data.values():
        if r["is_correct"] is not None:
            if (
                r["returned_model"] != s["config"]["model"]
                or next(iter(json.loads(r["raw_response"]))) != "short_explanation"
                or score(r)["is_correct"] != r["is_correct"]
            ):
                raise ValueError("Model, order or scoring changed")
    complete = [
        i
        for i in tasks
        if all(type(data[i, c]["is_correct"]) is bool for c in CONDITIONS)
    ]
    if not complete:
        raise ValueError("No complete blocks")
    folder.mkdir(exist_ok=True)

    def flatten(ids):
        return [data[i, c] for i in ids for c in CONDITIONS]

    save_rows(folder, "merged", flatten(tasks))
    save_rows(folder, "results", flatten(complete))

    def summarize(ids, conditions):
        result = []
        for c in conditions:
            rows = [data[i, c] for i in ids]
            result.append(
                dict(
                    condition=c,
                    correct=sum(r["is_correct"] is True for r in rows),
                    **metrics(rows),
                )
            )
        return result

    paired = summarize(complete, CONDITIONS)
    full = summarize(tasks, CONDITIONS)
    write_csv(folder / "aggregate_metrics.csv", paired)
    write_csv(folder / "all_attempts_metrics.csv", full)
    blocks = [[int(data[i, c]["is_correct"]) for c in CONDITIONS] for i in complete]
    q, p, pairs = tests(blocks)
    write_csv(folder / "mcnemar.csv", pairs)
    (folder / "cochran.json").write_text(
        json.dumps(dict(n=len(blocks), Q=q, df=3, p=p), indent=2)
    )
    lines = [
        "# Continuum — four conditions",
        "",
        f"**{len(complete)} of {len(tasks)} tasks** had valid answers in all four conditions. All tests use this same intersection. {len(tasks)-len(complete)} tasks were excluded.",
        "",
        "## Complete cases",
        "",
        *table(paired),
        "",
        "## Paired accuracy tests",
        "",
        (
            f"Cochran’s Q(3) = {q:.4f}, p = {p:.6g}."
            if q is not None
            else "Cochran’s Q is undefined because no outcomes differ within tasks."
        ),
        "",
        "|First minus second|Difference (pp)|First alone correct|Second alone correct|Exact p|Holm p|",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for t in pairs:
        lines.append(
            "|{first} − {second}|{delta_pp:+.2f}|{first_only_correct}|{second_only_correct}|{exact_p:.5g}|{holm_p:.5g}|".format(
                **t
            )
        )
    lines += [
        "",
        "Two-sided exact McNemar tests with Holm correction across all six comparisons. Differences are percentage points. Each discordant count refers to the two conditions in that row.",
        "",
        "## Original three conditions with their original denominators",
        "",
        *table(full[:3]),
        "",
        "## Neutral control before matching",
        "",
        *table(full[3:]),
        "",
        "Accuracy uses trimmed, case-insensitive exact answers. Overconfidence is the proportion of valid answers that were wrong with confidence at least 0.8. Verify is the fraction requesting verification. Latency averages all included attempts. Cost sums estimated token charges for included rows and is unavailable if any charge is missing.",
        "",
        "## Interpretation",
        "",
        f"Source runs are `{BASE.name}` and `{OUT.name}`. The neutral instruction was collected later. Frame lengths in characters before shared instructions are "
        + ", ".join(
            f"{c} {len(frame)}"
            for c, frame in {**FRAMES, NEUTRAL: NEUTRAL_FRAME}.items()
        )
        + ". The neutral wording adds explicit organization and format checks. These comparisons cannot isolate a causal effect of anticipated review. Shared templates limit generalization.",
        "",
        "The merged files include every attempt. The results files contain only the complete paired sample. Both are keyed by task_id and condition.",
    ]
    if recovered:
        lines[0] += " after recovery"
        lines.insert(
            2,
            "Recovered responses were collected later. Cost and latency describe the selected responses only. Original failed attempts remain archived separately.\n",
        )
        lines = [
            line.replace(
                "Original three conditions with their original denominators",
                "Three initial conditions after recovery, before matching",
            )
            for line in lines
        ]
    report = "\n".join(lines) + "\n"
    (folder / "summary.md").write_text(report)
    print(report)


if __name__ == "__main__":
    analyze()
