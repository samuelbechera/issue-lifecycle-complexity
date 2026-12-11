"""
Sensitivity analysis for RQ3: are the differences in lifetime between lifecycle
pattern groups explained by differences between repositories?

The pattern groups are those of src/analyze_rq3_patterns.py (the five most
frequent patterns and Other).

Methods
-------
1. Repository x pattern table: issues and median lifetime per cell.
2. Kruskal-Wallis within each repository, for groups with at least
   MIN_CELL_SIZE issues there.
3. Stratified rank test (van Elteren's generalization, i.e. the
   Cochran-Mantel-Haenszel mean-score statistic with modified ridit scores).
   Lifetimes are ranked within each repository and scaled by 1 / (n_h + 1), so
   issues are compared only with issues of the same repository. With one
   stratum the statistic equals the tie-corrected Kruskal-Wallis H, which the
   script checks.
4. Stratified permutation test: group labels are shuffled only within
   repositories. It does not rely on the chi-squared approximation, which
   matters because many cells are sparse.
5. Pairwise stratified comparisons, leave-one-repository-out runs, and
   within-repository correlations.

Assumption of the stratified tests: within one repository, the lifetimes are
exchangeable across groups under the null hypothesis. The tests do not make
issues within a repository independent of each other.

Reads data/issue_patterns.csv (read-only). Writes new files only:
  data/rq3_sensitivity_cells.csv
  data/rq3_sensitivity_per_repository.csv
  data/rq3_sensitivity_overall.csv
  data/rq3_sensitivity_pairwise.csv
  data/rq3_sensitivity_group_scores.csv
  data/rq3_sensitivity_correlations.csv

Run from the project root:
  .venv/Scripts/python.exe src/analyze_rq3_sensitivity.py
"""

import sys

# Keep src/ free of __pycache__ when the project modules are imported.
sys.dont_write_bytecode = True

import csv
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2, chi2_contingency, kruskal, norm, rankdata, spearmanr

from analyze_data import holm_correction
from analyze_rq3_patterns import OTHER, build_groups

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Smallest group compared by Kruskal-Wallis within one repository.
MIN_CELL_SIZE = 5

PERMUTATIONS = 10000
SEED = 20261104


def load():
    rows = pd.read_csv(DATA / "issue_patterns.csv")
    records = rows.to_dict("records")
    groups = build_groups([
        {**record, "lifetime_hours": str(record["lifetime_hours"])}
        for record in records
    ])
    order = list(groups.keys())
    top = set(order) - {OTHER}

    rows["group"] = rows["pattern"].where(rows["pattern"].isin(top), OTHER)
    return rows, order


def ridit(values):
    """Within-stratum ranks (average for ties) scaled by 1 / (n + 1)."""
    return rankdata(values) / (len(values) + 1)


def prepare(data, order):
    """Precompute fixed scores, group codes and covariance per stratum."""
    codes = {group: index for index, group in enumerate(order)}
    size = len(order)
    strata = []
    variance = np.zeros((size, size))

    for _, stratum in data.groupby("repository"):
        count = len(stratum)

        if count < 2:
            continue

        scores = ridit(stratum["lifetime_hours"].to_numpy())
        group_codes = stratum["group"].map(codes).to_numpy()
        sizes = np.bincount(group_codes, minlength=size).astype(float)
        spread = np.mean((scores - scores.mean()) ** 2)

        variance += (spread / (count - 1)) * (
            count * np.diag(sizes) - np.outer(sizes, sizes)
        )

        strata.append({
            "scores": scores,
            "codes": group_codes,
            "sizes": sizes,
            "mean": scores.mean(),
        })

    return strata, variance


def deviation(strata, size, generator=None):
    """Sum over strata of observed minus expected group score totals."""
    total = np.zeros(size)

    for stratum in strata:
        scores = (
            stratum["scores"]
            if generator is None
            else generator.permutation(stratum["scores"])
        )
        total += (
            np.bincount(stratum["codes"], weights=scores, minlength=size)
            - stratum["sizes"] * stratum["mean"]
        )

    return total


def stratified_test(data, order, permutations=PERMUTATIONS, seed=SEED):
    """Return Q, df, the chi-squared p-value and the permutation p-value."""
    size = len(order)
    strata, variance = prepare(data, order)
    inverse = np.linalg.pinv(variance)
    observed = deviation(strata, size)
    statistic = float(observed @ inverse @ observed)
    degrees = int(np.linalg.matrix_rank(variance))

    generator = np.random.default_rng(seed)
    exceed = 0

    for _ in range(permutations):
        shuffled = deviation(strata, size, generator)
        # A small tolerance keeps exact ties from being lost to rounding.
        if shuffled @ inverse @ shuffled >= statistic - 1e-12:
            exceed += 1

    return {
        "statistic": statistic,
        "degrees_of_freedom": degrees,
        "chi2_p": float(chi2.sf(statistic, degrees)) if degrees else None,
        "permutation_p": (exceed + 1) / (permutations + 1),
    }


def partial_eta_squared(data, order):
    """Share of within-repository rank variance explained by pattern group."""
    scores = np.zeros(len(data))
    repository = data["repository"].to_numpy()

    for name in np.unique(repository):
        mask = repository == name
        scores[mask] = ridit(data["lifetime_hours"].to_numpy()[mask])

    repository_dummies = pd.get_dummies(repository, dtype=float).to_numpy()
    group_dummies = pd.get_dummies(
        pd.Categorical(data["group"], categories=order), dtype=float
    ).to_numpy()[:, 1:]

    def residual_sum(design):
        beta, *_ = np.linalg.lstsq(design, scores, rcond=None)
        return float(np.sum((scores - design @ beta) ** 2))

    within = residual_sum(repository_dummies)
    full = residual_sum(np.hstack([repository_dummies, group_dummies]))

    return (within - full) / within


def plain_kruskal(data, column="group"):
    samples = [group["lifetime_hours"].to_numpy() for _, group in data.groupby(column)]
    statistic, p_value = kruskal(*samples)
    total = sum(len(sample) for sample in samples)
    count = len(samples)

    return {
        "H": float(statistic),
        "df": count - 1,
        "p": float(p_value),
        "epsilon_squared": max(0.0, (statistic - count + 1) / (total - count)),
        "n": total,
    }


def self_check(data, order):
    """With one stratum, the statistic must equal Kruskal-Wallis H."""
    single = data.assign(repository="all")
    strata, variance = prepare(single, order)
    observed = deviation(strata, len(order))
    statistic = float(observed @ np.linalg.pinv(variance) @ observed)
    expected = plain_kruskal(data)["H"]

    if abs(statistic - expected) > 1e-6:
        raise AssertionError(f"Self-check failed: {statistic} vs {expected}")

    return statistic, expected


def cell_table(data, order):
    rows = []

    for repository, stratum in data.groupby("repository"):
        for group in order:
            cell = stratum[stratum["group"] == group]["lifetime_hours"]
            rows.append({
                "repository": repository,
                "pattern_group": group,
                "issues": len(cell),
                "share_of_repository_percent": 100 * len(cell) / len(stratum),
                "median_lifetime_hours": float(cell.median()) if len(cell) else "",
                "eligible_within_repository": len(cell) >= MIN_CELL_SIZE,
            })

    return rows


def per_repository(data, order):
    rows = []

    for repository, stratum in data.groupby("repository"):
        sizes = stratum["group"].value_counts()
        eligible = [g for g in order if sizes.get(g, 0) >= MIN_CELL_SIZE]
        row = {
            "repository": repository,
            "issues": len(stratum),
            "groups_with_any_issue": int((sizes > 0).sum()),
            "eligible_groups": len(eligible),
            "eligible_issues": int(sum(sizes[g] for g in eligible)),
            "eligible_group_sizes": "; ".join(f"{g}={sizes[g]}" for g in eligible),
            "kruskal_h": "",
            "degrees_of_freedom": "",
            "p_value": "",
            "holm_adjusted_p": "",
            "epsilon_squared": "",
        }

        if len(eligible) >= 2:
            result = plain_kruskal(stratum[stratum["group"].isin(eligible)])
            row.update({
                "kruskal_h": result["H"],
                "degrees_of_freedom": result["df"],
                "p_value": result["p"],
                "epsilon_squared": result["epsilon_squared"],
            })

        rows.append(row)

    tested = [row for row in rows if row["p_value"] != ""]
    adjusted = holm_correction([row["p_value"] for row in tested])

    for row, value in zip(tested, adjusted):
        row["holm_adjusted_p"] = value

    return rows


def overall(data, order):
    rows = []
    original = plain_kruskal(data)
    repository_effect = plain_kruskal(data, "repository")

    rows.append({
        "analysis": "original_kruskal_wallis (groups, ignoring repository)",
        "repositories": data["repository"].nunique(),
        "issues": original["n"],
        "statistic": original["H"],
        "degrees_of_freedom": original["df"],
        "chi2_p": original["p"],
        "permutation_p": "",
        "effect_size": original["epsilon_squared"],
        "effect_size_type": "epsilon_squared",
    })
    rows.append({
        "analysis": "repository_effect_kruskal_wallis (repositories, ignoring groups)",
        "repositories": data["repository"].nunique(),
        "issues": repository_effect["n"],
        "statistic": repository_effect["H"],
        "degrees_of_freedom": repository_effect["df"],
        "chi2_p": repository_effect["p"],
        "permutation_p": "",
        "effect_size": repository_effect["epsilon_squared"],
        "effect_size_type": "epsilon_squared",
    })

    table = pd.crosstab(data["repository"], data["group"])
    chi_statistic, chi_p, chi_df, expected = chi2_contingency(table)
    cramers_v = np.sqrt(chi_statistic / (len(data) * (min(table.shape) - 1)))

    rows.append({
        "analysis": "group_repository_association (chi-squared; descriptive, "
                    f"{int((expected < 5).sum())} of {expected.size} expected "
                    "counts are below 5)",
        "repositories": data["repository"].nunique(),
        "issues": len(data),
        "statistic": float(chi_statistic),
        "degrees_of_freedom": int(chi_df),
        "chi2_p": float(chi_p),
        "permutation_p": "",
        "effect_size": float(cramers_v),
        "effect_size_type": "cramers_v",
    })

    def stratified_row(label, subset):
        result = stratified_test(subset, order)
        return {
            "analysis": label,
            "repositories": subset["repository"].nunique(),
            "issues": len(subset),
            "statistic": result["statistic"],
            "degrees_of_freedom": result["degrees_of_freedom"],
            "chi2_p": result["chi2_p"],
            "permutation_p": result["permutation_p"],
            "effect_size": partial_eta_squared(subset, order),
            "effect_size_type": "partial_eta_squared_of_within_repository_ranks",
        }

    rows.append(stratified_row("stratified_all_repositories", data))

    for repository in sorted(data["repository"].unique()):
        subset = data[data["repository"] != repository]
        rows.append(stratified_row(f"stratified_without[{repository}]", subset))

        plain = plain_kruskal(subset)
        rows.append({
            "analysis": f"unstratified_without[{repository}]",
            "repositories": subset["repository"].nunique(),
            "issues": plain["n"],
            "statistic": plain["H"],
            "degrees_of_freedom": plain["df"],
            "chi2_p": plain["p"],
            "permutation_p": "",
            "effect_size": plain["epsilon_squared"],
            "effect_size_type": "epsilon_squared",
        })

    return rows


def pairwise(data, order):
    rows = []

    for first, second in combinations(order, 2):
        subset = data[data["group"].isin([first, second])]
        contributing = []
        superiority = weights = 0.0

        for repository, stratum in subset.groupby("repository"):
            a = stratum.loc[stratum["group"] == first, "lifetime_hours"].to_numpy()
            b = stratum.loc[stratum["group"] == second, "lifetime_hours"].to_numpy()

            if len(a) and len(b):
                contributing.append((repository, len(a), len(b)))
                difference = a[:, None] - b[None, :]
                probability = np.mean((difference > 0) + 0.5 * (difference == 0))
                weight = len(a) * len(b) / (len(a) + len(b))
                superiority += weight * probability
                weights += weight

        row = {
            "group_a": first,
            "group_b": second,
            "strata_with_both_groups": len(contributing),
            "strata_with_both_at_least_min_cell": sum(
                a >= MIN_CELL_SIZE and b >= MIN_CELL_SIZE
                for _, a, b in contributing
            ),
            "issues_a_in_shared_strata": sum(a for _, a, _ in contributing),
            "issues_b_in_shared_strata": sum(b for _, _, b in contributing),
            "strata": "; ".join(f"{r} ({a}/{b})" for r, a, b in contributing),
            "z": "",
            "p_normal": "",
            "holm_p_normal": "",
            "permutation_p": "",
            "holm_permutation_p": "",
            "probability_a_longer_than_b": "",
        }

        if contributing:
            shared = subset[subset["repository"].isin([r for r, _, _ in contributing])]
            pair = [first, second]
            strata, variance = prepare(shared, pair)
            observed = deviation(strata, 2)
            z_value = observed[0] / np.sqrt(variance[0, 0])

            row.update({
                "z": float(z_value),
                "p_normal": float(2 * norm.sf(abs(z_value))),
                "permutation_p": stratified_test(shared, pair)["permutation_p"],
                "probability_a_longer_than_b": superiority / weights,
            })

        rows.append(row)

    tested = [row for row in rows if row["z"] != ""]

    for source, target in [
        ("p_normal", "holm_p_normal"),
        ("permutation_p", "holm_permutation_p"),
    ]:
        for row, value in zip(tested, holm_correction([row[source] for row in tested])):
            row[target] = value

    return rows


def group_scores(data, order):
    scored = data.copy()
    scored["score"] = scored.groupby("repository")["lifetime_hours"].transform(ridit)
    raw = rankdata(data["lifetime_hours"]) / (len(data) + 1)
    scored["raw_score"] = raw
    rows = []

    for group in order:
        selection = scored[scored["group"] == group]
        rows.append({
            "pattern_group": group,
            "issues": len(selection),
            "repositories": selection["repository"].nunique(),
            "median_lifetime_hours": float(selection["lifetime_hours"].median()),
            "mean_overall_percentile": float(selection["raw_score"].mean()),
            "mean_within_repository_percentile": float(selection["score"].mean()),
        })

    return rows


def correlations(data):
    rows = []
    generator = np.random.default_rng(SEED)

    for column in ["event_count", "distinct_event_types"]:
        repository_rows = []

        for repository, stratum in data.groupby("repository"):
            result = spearmanr(stratum[column], stratum["lifetime_hours"])
            repository_rows.append({
                "metric": column,
                "scope": repository,
                "issues": len(stratum),
                "spearman_rho": float(result.statistic),
                "p_value": float(result.pvalue),
                "holm_adjusted_p": "",
                "p_type": "t_approximation",
            })

        adjusted = holm_correction([row["p_value"] for row in repository_rows])

        for row, value in zip(repository_rows, adjusted):
            row["holm_adjusted_p"] = value

        overall_result = spearmanr(data[column], data["lifetime_hours"])
        rows.append({
            "metric": column,
            "scope": "all_issues_ignoring_repository",
            "issues": len(data),
            "spearman_rho": float(overall_result.statistic),
            "p_value": float(overall_result.pvalue),
            "holm_adjusted_p": "",
            "p_type": "t_approximation",
        })

        # Correlation of ranks centered within repositories.
        strata = []
        for _, stratum in data.groupby("repository"):
            x = ridit(stratum[column].to_numpy())
            y = ridit(stratum["lifetime_hours"].to_numpy())
            strata.append((x - x.mean(), y - y.mean()))

        def statistic(pairs):
            top = sum(float(x @ y) for x, y in pairs)
            bottom = np.sqrt(
                sum(float(x @ x) for x, _ in pairs)
                * sum(float(y @ y) for _, y in pairs)
            )
            return top / bottom

        observed = statistic(strata)
        exceed = 0

        for _ in range(PERMUTATIONS):
            shuffled = [(x, generator.permutation(y)) for x, y in strata]
            if abs(statistic(shuffled)) >= abs(observed) - 1e-12:
                exceed += 1

        rows.append({
            "metric": column,
            "scope": "pooled_within_repository",
            "issues": len(data),
            "spearman_rho": observed,
            "p_value": (exceed + 1) / (PERMUTATIONS + 1),
            "holm_adjusted_p": "",
            "p_type": "stratified_permutation",
        })
        rows.extend(repository_rows)

    return rows


def write_csv(name, rows):
    path = DATA / name

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return name


def show(rows, columns):
    print(pd.DataFrame(rows)[columns].to_string(index=False))


def main():
    pd.set_option("display.width", 220)
    pd.set_option("display.max_colwidth", 70)
    pd.set_option("display.float_format", lambda value: f"{value:.4g}")

    data, order = load()

    statistic, expected = self_check(data, order)
    print(f"Self-check, one stratum: Q={statistic:.6f}, Kruskal-Wallis H={expected:.6f}")

    cells = cell_table(data, order)
    repositories = per_repository(data, order)
    summary = overall(data, order)
    pairs = pairwise(data, order)
    scores = group_scores(data, order)
    correlation_rows = correlations(data)

    print("\nIssues per repository x pattern group")
    print(pd.crosstab(data["repository"], data["group"])[order].to_string())

    print("\nMedian lifetime (hours) per repository x pattern group")
    print(
        data.pivot_table(
            index="repository",
            columns="group",
            values="lifetime_hours",
            aggfunc="median",
        )[order].round(1).to_string()
    )

    eligible = sum(cell["eligible_within_repository"] for cell in cells)
    print(f"\nCells with at least {MIN_CELL_SIZE} issues: {eligible} of {len(cells)}")

    print("\nWithin-repository Kruskal-Wallis")
    show(repositories, [
        "repository", "issues", "eligible_groups", "eligible_issues",
        "kruskal_h", "p_value", "holm_adjusted_p", "epsilon_squared",
    ])

    print("\nOverall")
    show(summary, [
        "analysis", "issues", "statistic", "degrees_of_freedom",
        "chi2_p", "permutation_p", "effect_size",
    ])

    print("\nGroup scores")
    show(scores, [
        "pattern_group", "issues", "repositories", "median_lifetime_hours",
        "mean_overall_percentile", "mean_within_repository_percentile",
    ])

    print("\nPairwise stratified comparisons")
    show(pairs, [
        "group_a", "group_b", "strata_with_both_groups",
        "strata_with_both_at_least_min_cell", "issues_a_in_shared_strata",
        "issues_b_in_shared_strata", "z", "holm_p_normal",
        "holm_permutation_p", "probability_a_longer_than_b",
    ])

    print("\nCorrelations")
    show(correlation_rows, [
        "metric", "scope", "issues", "spearman_rho", "p_value",
        "holm_adjusted_p", "p_type",
    ])

    saved = [
        write_csv("rq3_sensitivity_cells.csv", cells),
        write_csv("rq3_sensitivity_per_repository.csv", repositories),
        write_csv("rq3_sensitivity_overall.csv", summary),
        write_csv("rq3_sensitivity_pairwise.csv", pairs),
        write_csv("rq3_sensitivity_group_scores.csv", scores),
        write_csv("rq3_sensitivity_correlations.csv", correlation_rows),
    ]

    print("\nSaved:", ", ".join(saved))


if __name__ == "__main__":
    main()
