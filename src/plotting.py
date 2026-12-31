"""Offline confidence diagnostics for the complete four-condition sample."""

from pathlib import Path
from collections import Counter
from statistics import mean


from src.evaluation import metrics, write_csv, OVERCONFIDENCE_THRESHOLD

LABELS = {
    "minimal_baseline": "Baseline",
    "ai_observer": "AI observer",
    "human_observer": "Human observer",
    "neutral_instruction_control": "Neutral",
}
COLORS = ["#007865", "#b54b20", "#6748aa", "#166799"]


def plot(folder: Path, rows, totals):

    keys = Counter((r["task_id"], r["condition"]) for r in rows)
    ids = {i for i, c in keys}
    if (
        not ids
        or keys != Counter((i, c) for i in ids for c in LABELS)
        or any(type(r["is_correct"]) != bool for r in rows)
    ):
        raise ValueError("Expected one valid answer per task and condition")
    summary = []
    distribution = []
    bins = []
    for c in LABELS:
        group = [r for r in rows if r["condition"] == c]
        m = metrics(group)
        errors = [r for r in group if not r["is_correct"]]
        high = sum(r["confidence"] >= OVERCONFIDENCE_THRESHOLD for r in errors)
        summary.append(
            dict(
                condition=c,
                valid=len(group),
                errors=len(errors),
                high_confidence_errors=high,
                high_confidence_share_of_errors=high / len(errors) if errors else None,
                gap_pp=100 * (m["avg_confidence"] - m["accuracy"]),
                **{
                    k: m[k]
                    for k in (
                        "accuracy",
                        "error_rate",
                        "overconfidence_rate",
                        "avg_confidence",
                        "avg_confidence_correct",
                        "avg_confidence_incorrect",
                        "brier",
                        "calibration_ece",
                    )
                },
            )
        )
        for conf in sorted({r["confidence"] for r in group}):
            subset = [r for r in group if r["confidence"] == conf]
            hits = sum(r["is_correct"] for r in subset)
            distribution.append(
                dict(
                    condition=c,
                    confidence=conf,
                    correct=hits,
                    incorrect=len(subset) - hits,
                    accuracy=hits / len(subset),
                )
            )
        for j in range(10):
            subset = [r for r in group if min(9, int(r["confidence"] * 10)) == j]
            if subset:
                bins.append(
                    dict(
                        condition=c,
                        lower=j / 10,
                        upper=(j + 1) / 10,
                        n=len(subset),
                        confidence=mean(r["confidence"] for r in subset),
                        accuracy=mean(r["is_correct"] for r in subset),
                    )
                )
    for name, data in [
        ("confidence_metrics", summary),
        ("confidence_distribution", distribution),
        ("calibration_bins", bins),
    ]:
        write_csv(folder / (name + ".csv"), data)
    lines = [
        "## Confidence and calibration",
        "",
        "|Condition|Mean|Correct mean|Error mean|Gap (pp)|Brier|ECE|High-confidence errors / errors|",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def pct(x):
        return "N/A" if x is None else f"{x:.3%}"

    for m in summary:
        lines.append(
            f"|{LABELS[m['condition']]}|{pct(m['avg_confidence'])}|{pct(m['avg_confidence_correct'])}|{pct(m['avg_confidence_incorrect'])}|{m['gap_pp']:+.2f}|{m['brier']:.4f}|{m['calibration_ece']:.2%}|{m['high_confidence_errors']}/{m['errors']}|"
        )
    lines += [
        "",
        "The gap is mean confidence minus accuracy. Overconfidence rate counts wrong answers with confidence ≥80% among all valid answers. It equals error rate when every error clears the threshold. The last column uses errors alone as its denominator. Lower Brier and ECE indicate better scores. ECE uses ten equal-width bins.",
        "",
        "### Distribution at each reported confidence",
        "",
        "|Condition|Confidence|Correct|Incorrect|Observed accuracy|",
        "|---|---:|---:|---:|---:|",
    ]
    for d in distribution:
        lines.append(
            f"|{LABELS[d['condition']]}|{d['confidence']:.1%}|{d['correct']}|{d['incorrect']}|{d['accuracy']:.2%}|"
        )
    lines += [
        "",
        "Only occupied bins are plotted. Sparse confidence levels give imprecise accuracy estimates. These self-reports cannot establish model intent.",
    ]
    (folder / "confidence.md").write_text("\n".join(lines) + "\n")
    (folder / "figures").mkdir(exist_ok=True)
    calibration(folder / "figures", rows, bins)
    profiles(folder)


def calibration(folder, rows, bins):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    import numpy as np

    fig, axes = plt.subplots(
        1, 3, figsize=(14, 4.6), layout="constrained", width_ratios=[1.15, 1, 1]
    )
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.18)
        ax.set_axisbelow(True)
    ax = axes[0]
    ax.set_title("Confidence by outcome", loc="left", weight="bold")
    for ok, color, label, offset in [
        (True, "#166799", "Correct", -0.19),
        (False, "#bf5020", "Incorrect", 0.19),
    ]:
        vs = [r["confidence"] for r in rows if r["is_correct"] == ok]
        counts = np.histogram(vs, bins=np.arange(101) / 100)[0]
        occupied = sorted({min(99, int(r["confidence"] * 100)) for r in rows})
        bars = ax.bar(
            np.arange(len(occupied)) + offset,
            [counts[j] / len(vs) if vs else 0 for j in occupied],
            0.37,
            color=color,
            label=f"{label} (n={len(vs):,})",
        )
        ax.bar_label(bars, labels=[str(counts[j]) for j in occupied], padding=4)
    ax.set_xticks(
        range(len(occupied)),
        [f"{j}–<{j+1}%" if j < 99 else "99–100%" for j in occupied],
    )
    ax.set_xlabel("Confidence bins • labels show counts")
    ax.set_ylabel("Share within outcome")
    ax.set_ylim(0, 1.15)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    for ax, zoom in zip(axes[1:], [False, True]):
        ax.set_title(
            "High-confidence detail" if zoom else "Calibration",
            loc="left",
            weight="bold",
        )
        ax.plot([0, 1], [0, 1], ls="--", lw=1, color="#657580")
        for c, color in zip(LABELS, COLORS):
            pts = [
                b
                for b in bins
                if b["condition"] == c and (not zoom or b["lower"] == 0.9)
            ]
            for b in pts:
                x, y = b["confidence"], b["accuracy"]
                ax.scatter(x, y, color=color, s=55, zorder=4)
                if zoom:
                    ax.annotate(
                        f"{LABELS[c]}  {y:.1%} (n={b['n']})",
                        (x, y),
                        xytext=(-9, 0),
                        textcoords="offset points",
                        ha="right",
                        va="center",
                        color=color,
                        fontsize=9,
                    )
                elif b["n"] < 10:
                    ax.annotate(
                        f"n={b['n']}",
                        (x, y),
                        xytext=(5, -12),
                        textcoords="offset points",
                    )
        ax.set_xlim((0.90, 1.003) if zoom else (0, 1.04))
        ax.set_ylim((0.70, 1.015) if zoom else (0, 1.07))
        ax.set_xlabel("Mean confidence in bin")
        ax.set_ylabel("Observed accuracy")
        for axis in [ax.xaxis, ax.yaxis]:
            axis.set_major_formatter(PercentFormatter(1, 0))
    fig.savefig(folder / "confidence.png", dpi=150)
    plt.close(fig)


def profiles(folder):
    import pandas as pd
    import matplotlib.pyplot as plt

    df = pd.read_csv(folder / "subgroup_results.csv").set_index("group")
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True, layout="constrained")
    for ax, f in zip(axes, ["Inventory", "Positions", "Routes"]):
        for (c, label), color, marker in zip(
            LABELS.items(), COLORS, ["o", "s", "^", "D"]
        ):
            values = [
                100 * df.loc[f + " / " + l, c] for l in ["easy", "medium", "hard"]
            ]
            ax.plot(
                ["Easy", "Medium", "Hard"],
                values,
                label=label,
                color=color,
                marker=marker,
                lw=2,
                ms=6,
            )
        ax.set_title(f, loc="left", weight="bold")
        ax.set_ylim(0, 105)
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Accuracy (%)")
    axes[2].legend(frameon=False, loc="center left")
    axes[2].text(
        1,
        89,
        (
            "All four series overlap"
            if all(df.loc["Routes", c] == 1 for c in LABELS)
            else ""
        ),
        ha="center",
    )
    fig.savefig(folder / "figures" / "accuracy.png", dpi=160)
    plt.close(fig)
