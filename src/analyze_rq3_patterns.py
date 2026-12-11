"""
RQ3: compare issue lifetime across the most frequent lifecycle patterns.

Reads data/issue_patterns.csv (read-only) and writes three new files:
  data/rq3_pattern_lifetime_groups.csv
  data/rq3_pattern_lifetime_kruskal.csv
  data/rq3_pattern_lifetime_dunn.csv

No existing dataset or result file is modified.
"""

import csv
import statistics
from collections import Counter
from pathlib import Path

from scipy.stats import kruskal

from analyze_data import ALPHA, calculate_dunn, percentile

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "issue_patterns.csv"
GROUPS_OUTPUT = ROOT / "data" / "rq3_pattern_lifetime_groups.csv"
KRUSKAL_OUTPUT = ROOT / "data" / "rq3_pattern_lifetime_kruskal.csv"
DUNN_OUTPUT = ROOT / "data" / "rq3_pattern_lifetime_dunn.csv"

TOP_PATTERNS = 5
OTHER = "Other"

# Common rule of thumb for the chi-squared approximation
# of the Kruskal-Wallis test.
MIN_GROUP_SIZE = 5


def read_rows():
    with DATA_PATH.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    return [row for row in rows if row["lifetime_hours"]]


def build_groups(rows):
    counts = Counter(row["pattern"] for row in rows)
    top = [pattern for pattern, _ in counts.most_common(TOP_PATTERNS)]

    # The cut-off must not depend on the arbitrary order of tied patterns.
    if len(counts) > TOP_PATTERNS:
        ranked = counts.most_common(TOP_PATTERNS + 1)
        if ranked[TOP_PATTERNS - 1][1] == ranked[TOP_PATTERNS][1]:
            raise ValueError("The top-pattern cut-off is tied.")

    groups = {pattern: [] for pattern in top + [OTHER]}

    for row in rows:
        key = row["pattern"] if row["pattern"] in top else OTHER
        groups[key].append(row)

    return groups


def describe(groups, total):
    summary = []

    for pattern, group in groups.items():
        lifetimes = [float(row["lifetime_hours"]) for row in group]
        repositories = Counter(row["repository"] for row in group)
        top_repository, top_count = repositories.most_common(1)[0]

        summary.append({
            "pattern": pattern,
            "n": len(group),
            "share_percent": 100 * len(group) / total,
            "median_hours": statistics.median(lifetimes),
            "q1_hours": percentile(lifetimes, 0.25),
            "q3_hours": percentile(lifetimes, 0.75),
            "mean_hours": statistics.mean(lifetimes),
            "repositories": len(repositories),
            "top_repository": top_repository,
            "top_repository_share_percent": 100 * top_count / len(group),
            "large_enough": len(group) >= MIN_GROUP_SIZE,
        })

    return summary


def run_kruskal(samples):
    statistic, p_value = kruskal(*samples.values())

    total_n = sum(len(values) for values in samples.values())
    group_count = len(samples)

    epsilon_squared = max(
        0.0,
        (statistic - group_count + 1) / (total_n - group_count),
    )

    return {
        "total_observations": total_n,
        "groups": group_count,
        "degrees_of_freedom": group_count - 1,
        "kruskal_h": float(statistic),
        "p_value": float(p_value),
        "epsilon_squared": epsilon_squared,
        "significant": p_value < ALPHA,
    }


def write_csv(path, rows, fieldnames):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = read_rows()
    groups = build_groups(rows)
    summary = describe(groups, len(rows))

    print(f"Issues analyzed: {len(rows)}\n")

    for item in summary:
        print(
            f"n={item['n']:>3} ({item['share_percent']:.1f}%) | "
            f"median={item['median_hours'] / 24:.3f} d | "
            f"IQR={item['q1_hours'] / 24:.3f}-"
            f"{item['q3_hours'] / 24:.3f} d | "
            f"repos={item['repositories']} | "
            f"top={item['top_repository']} "
            f"{item['top_repository_share_percent']:.1f}% | "
            f"{item['pattern']}"
        )

    too_small = [item["pattern"] for item in summary if not item["large_enough"]]
    print(f"\nGroups below n={MIN_GROUP_SIZE}: {too_small or 'none'}")

    samples = {
        pattern: [float(row["lifetime_hours"]) for row in group]
        for pattern, group in groups.items()
    }

    result = run_kruskal(samples)
    print("\nKruskal-Wallis:", result)

    dunn = calculate_dunn(samples) if result["significant"] else []

    if not result["significant"]:
        print("Dunn test not performed: Kruskal-Wallis is not significant.")

    for item in dunn:
        print(
            f"{item['type_a']} vs {item['type_b']}: "
            f"z={item['z_value']:.3f}, p={item['p_value']:.6f}, "
            f"Holm p={item['holm_adjusted_p']:.6f}, "
            f"significant={item['significant']}"
        )

    write_csv(GROUPS_OUTPUT, summary, list(summary[0].keys()))
    write_csv(KRUSKAL_OUTPUT, [result], list(result.keys()))
    write_csv(
        DUNN_OUTPUT,
        dunn,
        [
            "type_a",
            "type_b",
            "n_a",
            "n_b",
            "mean_rank_a",
            "mean_rank_b",
            "z_value",
            "p_value",
            "holm_adjusted_p",
            "significant",
        ],
    )

    print(f"\nSaved: {GROUPS_OUTPUT.name}, {KRUSKAL_OUTPUT.name}, {DUNN_OUTPUT.name}")


if __name__ == "__main__":
    main()
