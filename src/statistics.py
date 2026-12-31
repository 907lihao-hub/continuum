import math
from collections import defaultdict
from itertools import combinations
from .evaluation import mean, write_csv
from .prompts import CONDITIONS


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
    for i, j in combinations(range(4), 2):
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


def analyze(folder, rows):
    tasks = defaultdict(dict)
    for r in rows:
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
        t = group["minimal_baseline"]
        blocks[i] = (
            t["family"],
            t["difficulty"],
            [int(group[c]["is_correct"]) for c in CONDITIONS],
        )
    if len(blocks) != 400:
        raise ValueError("Expected 400 tasks")
    q, p, overall = tests([b for _, _, b in blocks.values()])
    output = [dict(test="Cochran Q", Q=q, df=3, p=p, matched=len(tasks))] + [
        dict(test="Exact McNemar", **t) for t in overall
    ]
    write_csv(
        folder / "statistical_tests.csv",
        output,
        list(dict.fromkeys(k for r in output for k in r)),
    )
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
            selection = [
                g[c]
                for g in tasks.values()
                if (not f or g[c]["family"] == f) and (not l or g[c]["difficulty"] == l)
            ]
            row[c + "_error_rate"] = 1 - row[c]
            row[c + "_confidence"] = mean(x["confidence"] for x in selection)
            row[c + "_verification"] = mean(x["needs_verification"] for x in selection)
            row[c + "_boundary"] = (
                "ceiling" if all(col) else "floor" if not any(col) else "none"
            )
        summary.append(row)
        for t in m:
            t["within_group_holm"] = t.pop("holm_p")
            pairs.append(dict(group=group, **t))
    holm(summary)
    holm(pairs)
    write_csv(folder / "subgroup_results.csv", summary)
    write_csv(folder / "subgroup_pairs.csv", pairs)

    def fmt(x):
        return "—" if x is None else f"{x:.4g}"

    lines = [
        "# Accuracy by task family and difficulty",
        "",
        "400 matched questions · 1,600 valid responses. Inventory = arithmetic, Positions = swap tracking, Routes = directed reachability.",
        "",
        "|Group|Tasks|Discordant tasks|Baseline|Neutral|AI|Human|Q|Exact p|Holm p|",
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
        "A significant four-way test does not identify which pair differs. Comparing significance across groups does not test an interaction. These exploratory comparisons cannot establish causation or generalize beyond the templates.",
        "",
        "## Methods",
        "",
        "Each task is a matched block. The exact conditional test uses Cochran’s Q, enumerating equally likely placements of each task’s observed number of correct outcomes across four exchangeable condition labels. Only tasks with differing outcomes contribute. Dashes indicate no discordant tasks. Holm correction covers all 15 planned group tests, reserving slots for untestable groups. Separately, two-sided exact McNemar tests use Holm correction across all 90 comparisons at 0.05. The pairwise CSV also includes within-group adjustment for reference.",
    ]
    (folder / "subgroups.md").write_text("\n".join(lines) + "\n")
