"""Task-clustered marginal accuracy models. No implicit case deletion."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from scipy.stats import chi2

LEVELS = {
    "condition": [
        "minimal_baseline",
        "neutral_instruction_control",
        "ai_observer",
        "human_observer",
    ],
    "difficulty": ["easy", "medium", "hard"],
    "question_type": ["Inventory", "Positions", "Routes"],
}


def prepare(rows, expected_ids):
    df = pd.DataFrame(rows).rename(columns={"family": "question_type"})
    if (
        set(df.task_id) != set(expected_ids)
        or df.duplicated(["task_id", "condition"]).any()
    ):
        raise ValueError("Unexpected, missing or duplicate task-condition records")
    for name, values in LEVELS.items():
        if not df[name].isin(values).all():
            raise ValueError("Missing or unexpected " + name)
        df[name] = pd.Categorical(df[name], categories=values)
    groups = df.groupby("task_id")
    if (
        not groups.size().eq(4).all()
        or not groups[["difficulty", "question_type"]].nunique().eq(1).all().all()
    ):
        raise ValueError("Incomplete or inconsistent four-condition blocks")
    if not df.is_correct.map(lambda x: type(x) is bool).all():
        raise ValueError(
            "Invalid response present. Resolve missing outcomes explicitly."
        )
    df["correct"] = df.is_correct.astype(int)
    return df.sort_values(["task_id", "condition"]).reset_index(drop=True)


TWO = "correct ~ (condition + question_type + difficulty)**2"
THREE = "correct ~ condition * question_type * difficulty"


def fit(df, formula, logistic=False):
    model = sm.GEE.from_formula(
        formula,
        "task_id",
        df,
        family=sm.families.Binomial() if logistic else sm.families.Gaussian(),
        missing="raise",
    )
    if (
        len(model.endog) != len(df)
        or np.linalg.matrix_rank(model.exog) != model.exog.shape[1]
    ):
        raise ValueError("Incomplete or rank-deficient design")
    fit = model.fit(cov_type="robust", maxiter=150)
    if (
        not fit.converged
        or not np.isfinite(fit.params).all()
        or (logistic and abs(fit.params).max() > 20)
    ):
        raise ValueError("Unstable fit")
    return fit


def analyze_interactions(rows, ids):
    data = prepare(rows, ids)
    out = []
    for name, logit, three in [
        ("accuracy", False, False),
        ("logit", True, False),
        ("logit_three_way", True, True),
    ]:
        d = data.copy()
        if logit:
            d = d[d.question_type != "Routes"].copy()
        if three:
            d = d[d.difficulty != "easy"].copy()
        for col in LEVELS:
            d[col] = d[col].cat.remove_unused_categories()
        f = fit(d, THREE if three else TWO, logit)
        meta = dict(
            model=name,
            tasks=d.task_id.nunique(),
            rows=len(d),
            excluded_tasks=len(ids) - d.task_id.nunique(),
            scope=(
                "Inventory + Positions, medium + hard"
                if three
                else "Inventory + Positions" if logit else "All tasks"
            ),
        )
        for term, sl in f.model.data.design_info.term_name_slices.items():
            if "condition" not in term or term.count(":") != (2 if three else 1):
                continue
            b = f.params.iloc[sl].to_numpy()
            v = f.cov_params().iloc[sl, sl].to_numpy()
            if np.linalg.matrix_rank(v) != len(b):
                raise ValueError("Singular interaction covariance")
            stat = float(b @ np.linalg.solve(v, b))
            out.append(
                dict(
                    **meta,
                    kind="omnibus",
                    term=term,
                    chi2=stat,
                    df=len(b),
                    p=chi2.sf(stat, len(b)),
                )
            )
            # Targeted differences against the active instruction control.
            names = list(f.params.index[sl])
            for observer in ("ai_observer", "human_observer"):
                contrast = []
                for j, label in enumerate(names):
                    if observer in label:
                        line = np.zeros(len(names))
                        line[j] = 1
                        line[
                            names.index(
                                label.replace(observer, "neutral_instruction_control")
                            )
                        ] = -1
                        contrast.append(line)
                L = np.array(contrast)
                delta = L @ b
                covariance = L @ v @ L.T
                statistic = float(delta @ np.linalg.solve(covariance, delta))
                out.append(
                    dict(
                        **meta,
                        kind="observer_vs_neutral",
                        term=term,
                        observer=observer,
                        chi2=statistic,
                        df=len(delta),
                        p=chi2.sf(statistic, len(delta)),
                    )
                )
            for j in range(sl.start, sl.stop):
                beta = f.params.iloc[j]
                lo, hi = f.conf_int().iloc[j]
                out.append(
                    dict(
                        **meta,
                        kind="coefficient",
                        term=f.params.index[j],
                        coefficient=beta,
                        ci_low=lo,
                        ci_high=hi,
                        odds_ratio=np.exp(beta) if logit else None,
                        or_low=np.exp(lo) if logit else None,
                        or_high=np.exp(hi) if logit else None,
                        p=f.pvalues.iloc[j],
                    )
                )
    result = pd.DataFrame(out)
    for _, group in result.groupby("kind"):
        result.loc[group.index, "holm_p"] = multipletests(group.p, method="holm")[1]
    return result
