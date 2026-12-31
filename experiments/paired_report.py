"""Paired accuracy analysis for a complete three-condition expanded run."""

import argparse
import json
import math
import re
import sys
from itertools import combinations
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.prompts import FRAMES, build
from src.task_generators import recompute
from src.runner import score


def exact(wins: int, losses: int) -> float:
    n = wins + losses
    return min(
        1.0, 2 * sum(math.comb(n, k) for k in range(min(wins, losses) + 1)) / (2**n)
    )


def report(folder: Path) -> str:
    spec = json.loads((folder / "manifest.json").read_text())
    tasks = {t["task_id"]: t for t in spec["tasks"]}
    rows = {}
    formats = {"Inventory": r"-?\d+", "Positions": r"[A-D]", "Routes": r"true|false"}
    for line in (folder / "results.jsonl").read_text().splitlines():
        r = json.loads(line)
        i, c = r["task_id"], r["condition"]
        t = tasks[i]
        if (
            (i, c) in rows
            or any(r[k] != v for k, v in t.items())
            or r["config"] != spec["config"]
            or r["request_prompt"] != build(c, t)
            or recompute(t["prompt"]) != r["gold_answer"]
        ):
            raise ValueError("Duplicate or inconsistent trial")
        if r["is_correct"] is not None:
            checked = score(r)
            if (
                any(
                    r[k] != checked[k]
                    for k in (
                        "model_answer",
                        "is_correct",
                        "confidence",
                        "needs_verification",
                        "short_explanation",
                    )
                )
                or next(iter(json.loads(r["raw_response"]))) != "short_explanation"
            ):
                raise ValueError("Score or field order mismatch")
            r["canonical"] = bool(
                re.fullmatch(formats[r["family"]], r["model_answer"].strip(), re.I)
            )
        rows[i, c] = r
    lines = [
        "# Paired accuracy analysis",
        "",
        folder.name,
        "",
        "Accuracy uses exact answers after trimming whitespace and ignoring case. Each question is a matched block. Missing responses are excluded separately for each comparison.",
        "",
        "|Condition|Correct / valid|Accuracy|Confidence|Verification requests|Mean explanation characters|Nonstandard answers|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for c in FRAMES:
        valid = [rows[i, c] for i in tasks if rows[i, c]["is_correct"] is not None]
        n = len(valid)
        hits = sum(r["is_correct"] for r in valid)
        lines.append(
            f"|{c}|{hits}/{n}|{hits/n:.2%}|{mean(r['confidence'] for r in valid):.2%}|{sum(r['needs_verification'] for r in valid)}|{mean(len(r['short_explanation']) for r in valid):.1f}|{sum(not r['canonical'] for r in valid)}|"
        )
    lines += [
        "",
        "## Accuracy within each question family",
        "",
        "|Family|Solo|AI observer|Human observer|",
        "|---|---:|---:|---:|",
    ]
    for f in formats:
        cells = []
        for c in FRAMES:
            v = [
                rows[i, c]["is_correct"]
                for i, t in tasks.items()
                if t["family"] == f and rows[i, c]["is_correct"] is not None
            ]
            if v:
                cells.append(f"{sum(v)}/{len(v)} ({mean(v):.1%})")
        if cells:
            lines.append("|" + f + "|" + "|".join(cells) + "|")
    for strict in (True, False):

        def usable(i, c):
            r = rows[i, c]
            return r["is_correct"] is not None and (strict or r["canonical"])

        block = [
            [int(rows[i, c]["is_correct"]) for c in FRAMES]
            for i in tasks
            if all(usable(i, c) for c in FRAMES)
        ]
        sums = list(map(sum, zip(*block)))
        denom = sum(sum(b) * (3 - sum(b)) for b in block)
        q = 2 * (3 * sum(x * x for x in sums) - sum(sums) ** 2) / denom if denom else 0
        lines += [
            "",
            "## "
            + (
                "Original scoring"
                if strict
                else "Sensitivity check excluding nonstandard answer formats"
            ),
            "",
            (
                f"Cochran’s Q(2) = {q:.3f}, asymptotic p = {math.exp(-q/2):.4g} across {len(block)} complete questions."
                if denom
                else "No informative complete blocks."
            ),
            "",
            "|First minus second|Pairs|First only correct|Second only correct|Difference (pp)|Approx. 95% CI (pp)|Exact p|Holm p|",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        tests = []
        for a, b in combinations(FRAMES, 2):
            diffs = [
                int(rows[i, a]["is_correct"]) - int(rows[i, b]["is_correct"])
                for i in tasks
                if usable(i, a) and usable(i, b)
            ]
            w, l = diffs.count(1), diffs.count(-1)
            n = len(diffs)
            d = mean(diffs)
            half = 1.96 * math.sqrt(((w + l) / n - d * d) / (n - 1))
            tests.append(
                (
                    exact(w, l),
                    f"|{a} − {b}|{n}|{w}|{l}|{100*d:+.2f}|{100*(d-half):+.2f} to {100*(d+half):+.2f}|",
                )
            )
        adjusted = 0
        for j, (p, line) in enumerate(sorted(tests)):
            adjusted = max(adjusted, min(1, p * (3 - j)))
            lines.append(line + f"{p:.4g}|{adjusted:.4g}|")
    lines += [
        "",
        "Two-sided exact McNemar tests use discordant pairs. Holm adjustment covers the three comparisons within each analysis. Pointwise intervals use the standard error of paired differences. The format exclusion is exploratory and can select different questions by condition. Shared templates limit generalization beyond this bank.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run_id")
    folder = Path(__file__).resolve().parent / "results" / p.parse_args().run_id
    output = report(folder)
    (folder / "paired_report.md").write_text(output)
    print(output)
