"""Exact conditional Cochran Q and paired comparisons for the recovered bank."""

import sys
from pathlib import Path
from collections import defaultdict
from itertools import combinations

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.four_condition import tests, CONDITIONS, read, REPORT, write_csv


def exact_q(blocks):
    """Permute labels within each task, pooling symmetric column totals."""
    sizes = sorted(sum(b) for b in blocks if 0 < sum(b) < 4)
    if not sizes:
        return None
    observed = sum(sum(col) ** 2 for col in zip(*blocks))
    offset = sum(sum(b) == 4 for b in blocks)
    states = {(offset,) * 4: 1}
    for k in sizes:
        nxt = defaultdict(int)
        choices = list(combinations(range(4), k))
        for state, count in states.items():
            for choice in choices:
                new = list(state)
                for j in choice:
                    new[j] += 1
                nxt[tuple(sorted(new))] += count
        states = nxt
    return sum(v for s, v in states.items() if sum(x * x for x in s) >= observed) / sum(
        states.values()
    )


def holm(rows):
    running = 0
    for j, r in enumerate(
        sorted(rows, key=lambda z: 1 if z["exact_p"] is None else z["exact_p"])
    ):
        if r["exact_p"] is None:
            r["global_holm"] = None
        else:
            running = max(running, min(1, (len(rows) - j) * r["exact_p"]))
            r["global_holm"] = running


def analyze(folder):
    tasks = defaultdict(dict)
    for r in read(folder / "results.jsonl"):
        key = r["task_id"]
        if type(r["is_correct"]) != bool or r["condition"] in tasks[key]:
            raise ValueError("Incomplete or duplicate trial")
        tasks[key][r["condition"]] = r
    blocks = {}
    for i, group in tasks.items():
        if (
            set(group) != set(CONDITIONS)
            or len(
                {
                    (r["family"], r["difficulty"], r["prompt"], r["gold_answer"])
                    for r in group.values()
                }
            )
            != 1
        ):
            raise ValueError("Mismatched block")
        t = group["solo"]
        blocks[i] = (
            t["family"],
            t["difficulty"],
            [int(group[c]["is_correct"]) for c in CONDITIONS],
        )
    if len(blocks) != 400:
        raise ValueError("Expected 400 tasks")
    families = ["Inventory", "Positions", "Routes"]
    levels = ["easy", "medium", "hard"]
    summary, pairs = [], []
    for f, l in (
        [(f, None) for f in families]
        + [(None, l) for l in levels]
        + [(f, l) for f in families for l in levels]
    ):
        subset = [
            b for x, y, b in blocks.values() if (not f or f == x) and (not l or l == y)
        ]
        group = " / ".join(filter(None, [f, l]))
        q, p, m = tests(subset)
        row = dict(
            group=group,
            n=len(subset),
            discordant=sum(0 < sum(b) < 4 for b in subset),
            Q=q,
            asymptotic_p=p,
            exact_p=exact_q(subset),
        )
        for c, col in zip(CONDITIONS, zip(*subset)):
            row[c + "_correct"] = sum(col)
            row[c] = sum(col) / len(col)
        summary.append(row)
        for t in m:
            t["within_group_holm"] = t.pop("holm_p")
            pairs.append(dict(group=group, **t))
    holm(summary)
    holm(pairs)
    write_csv(folder / "subgroups.csv", summary)
    write_csv(folder / "subgroup_pairs.csv", pairs)

    def fmt(x):
        return "—" if x is None else f"{x:.4g}"

    lines = [
        "# Accuracy by task family and difficulty",
        "",
        "400 matched questions · 1,600 valid responses. Inventory = arithmetic, Positions = swap tracking, Routes = directed reachability.",
        "",
        "|Group|Tasks|Discordant tasks|Solo|AI|Human|Neutral|Q|Exact p|Holm p|",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary:
        cells = (
            [r["group"], str(r["n"]), str(r["discordant"])]
            + [f"{r[c]:.1%}" for c in CONDITIONS]
            + [fmt(r[k]) for k in ["Q", "exact_p", "global_holm"]]
        )
        lines.append("|" + "|".join(cells) + "|")
    lines += [
        "",
        "## Pairwise differences surviving correction",
        "",
        "|Group|First|Second|First minus second (pp)|First alone correct|Second alone correct|Holm p|",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for r in pairs:
        if r["global_holm"] < 0.05:
            lines.append(
                "|{group}|{first}|{second}|{delta_pp:+.2f}|{first_only_correct}|{second_only_correct}|{global_holm:.4g}|".format(
                    **r
                )
            )
    lines += [
        "",
        "## Interpretation",
        "",
        "The largest observed gaps occurred on medium inventory and hard position swaps. Route tracing was perfect in every condition. A significant four-way test does not identify which pair differs. Comparing significance across groups does not test an interaction. These exploratory comparisons cannot establish causation or generalize beyond the templates.",
        "",
        "## Methods",
        "",
        "Each task is a matched block. The exact conditional test uses Cochran’s Q, enumerating equally likely placements of each task’s observed number of correct outcomes across four exchangeable condition labels. Only tasks with differing outcomes contribute. Dashes indicate no discordant tasks. Holm correction covers all 15 planned group tests, reserving slots for untestable groups. Separately, two-sided exact McNemar tests use Holm correction across all 90 comparisons at 0.05. The pairwise CSV also includes within-group adjustment for reference.",
    ]
    (folder / "subgroups.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    analyze(REPORT.parent / "four-condition-recovered")
