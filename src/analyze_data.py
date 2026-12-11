import csv
import statistics
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from scipy.stats import kruskal, norm

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "issue_patterns.csv"
OUTPUT_PATH = ROOT / "data" / "analysis_summary.csv"
KRUSKAL_OUTPUT_PATH = ROOT / "data" / "kruskal_results.csv"
DUNN_OUTPUT_PATH = ROOT / "data" / "dunn_results.csv"

# Minimum number of observations required for an issue type.
MIN_GROUP_SIZE = 5

# Unknown is not a specific issue type.
EXCLUDED_TYPES = {"Unknown"}

ALPHA = 0.05


def read_data():
    with DATA_PATH.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    for row in rows:
        for column in (
            "lifetime_hours",
            "event_count",
            "distinct_event_types",
            "reopen_count",
        ):
            try:
                row[column] = float(row[column]) if row[column] else None
            except ValueError:
                row[column] = None

    return rows


def mean(values):
    return statistics.mean(values) if values else None


def median(values):
    return statistics.median(values) if values else None


def percentile(values, p):
    """Calculate percentile using linear interpolation."""
    if not values:
        return None

    values = sorted(values)

    if len(values) == 1:
        return values[0]

    position = (len(values) - 1) * p
    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return values[lower]

    fraction = position - lower

    return values[lower] + fraction * (
        values[upper] - values[lower]
    )


def average_ranks(values):
    """Assign average ranks to tied values."""
    indexed = sorted(enumerate(values), key=lambda item: item[1])
    ranks = [0.0] * len(values)

    i = 0

    while i < len(indexed):
        j = i

        while (
            j + 1 < len(indexed)
            and indexed[j + 1][1] == indexed[i][1]
        ):
            j += 1

        average_rank = ((i + 1) + (j + 1)) / 2

        for k in range(i, j + 1):
            original_index = indexed[k][0]
            ranks[original_index] = average_rank

        i = j + 1

    return ranks


def pearson_correlation(xs, ys):
    if len(xs) < 2 or len(xs) != len(ys):
        return None

    mx = statistics.mean(xs)
    my = statistics.mean(ys)

    numerator = sum(
        (x - mx) * (y - my)
        for x, y in zip(xs, ys)
    )

    denominator = math.sqrt(
        sum((x - mx) ** 2 for x in xs)
        * sum((y - my) ** 2 for y in ys)
    )

    if denominator == 0:
        return None

    return numerator / denominator


def spearman_correlation(xs, ys):
    if len(xs) < 2 or len(xs) != len(ys):
        return None

    ranks_x = average_ranks(xs)
    ranks_y = average_ranks(ys)

    return pearson_correlation(ranks_x, ranks_y)


def fmt(value, digits=2):
    return "N/A" if value is None else f"{value:.{digits}f}"


def calculate_correlations(rows, complexity_column):
    pairs = [
        (row[complexity_column], row["lifetime_hours"])
        for row in rows
        if row[complexity_column] is not None
        and row["lifetime_hours"] is not None
    ]

    if not pairs:
        return 0, None, None

    xs = [pair[0] for pair in pairs]
    ys = [pair[1] for pair in pairs]

    return (
        len(pairs),
        pearson_correlation(xs, ys),
        spearman_correlation(xs, ys),
    )


def holm_correction(p_values):
    """Calculate Holm-adjusted p-values."""
    count = len(p_values)

    if count == 0:
        return []

    indexed = sorted(
        enumerate(p_values),
        key=lambda item: item[1],
    )

    adjusted = [0.0] * count
    previous = 0.0

    for rank, (original_index, p_value) in enumerate(indexed):
        corrected = min(
            1.0,
            (count - rank) * p_value,
        )

        corrected = max(previous, corrected)
        adjusted[original_index] = corrected
        previous = corrected

    return adjusted


def calculate_kruskal(groups, column):
    """
    Perform Kruskal-Wallis test between eligible issue types.

    Returns the test statistic, p-value, effect size and sample counts.
    """
    eligible_groups = {}

    for issue_type, group in groups.items():

        if issue_type in EXCLUDED_TYPES:
            continue

        values = [
            row[column]
            for row in group
            if row[column] is not None
        ]

        if len(values) >= MIN_GROUP_SIZE:
            eligible_groups[issue_type] = values

    if len(eligible_groups) < 2:
        return None

    samples = list(eligible_groups.values())

    statistic, p_value = kruskal(*samples)

    total_n = sum(len(sample) for sample in samples)
    number_of_groups = len(samples)

    # Epsilon-squared effect size.
    if total_n > number_of_groups:
        epsilon_squared = (
            statistic - number_of_groups + 1
        ) / (total_n - number_of_groups)

        epsilon_squared = max(0.0, epsilon_squared)
    else:
        epsilon_squared = None

    return {
        "column": column,
        "groups": eligible_groups,
        "statistic": float(statistic),
        "p_value": float(p_value),
        "epsilon_squared": epsilon_squared,
        "total_n": total_n,
        "number_of_groups": number_of_groups,
    }


def calculate_dunn(groups):
    """
    Perform Dunn's pairwise post-hoc test.

    Uses pooled average ranks, tie correction and two-sided
    normal approximation p-values.
    """
    eligible_groups = {
        issue_type: values
        for issue_type, values in groups.items()
        if len(values) >= MIN_GROUP_SIZE
        and issue_type not in EXCLUDED_TYPES
    }

    if len(eligible_groups) < 2:
        return []

    # Combine all observations.
    all_values = []

    for values in eligible_groups.values():
        all_values.extend(values)

    total_n = len(all_values)

    # Calculate average ranks across all groups.
    pooled_ranks = average_ranks(all_values)

    # Calculate mean rank for each group.
    mean_ranks = {}
    group_sizes = {}

    position = 0

    for issue_type, values in eligible_groups.items():
        size = len(values)
        ranks = pooled_ranks[position:position + size]

        mean_ranks[issue_type] = statistics.mean(ranks)
        group_sizes[issue_type] = size

        position += size

    # Tie correction for equal values.
    tie_counts = Counter(all_values)

    tie_sum = sum(
        count ** 3 - count
        for count in tie_counts.values()
        if count > 1
    )

    if total_n <= 1:
        return []

    variance_component = (
        total_n * (total_n + 1) / 12
        - tie_sum / (12 * (total_n - 1))
    )

    if variance_component <= 0:
        return []

    results = []

    # Compare every possible pair of issue types.
    for type_a, type_b in combinations(eligible_groups.keys(), 2):
        n_a = group_sizes[type_a]
        n_b = group_sizes[type_b]

        rank_difference = (
            mean_ranks[type_a] - mean_ranks[type_b]
        )

        standard_error = math.sqrt(
            variance_component * (1 / n_a + 1 / n_b)
        )

        if standard_error == 0:
            continue

        z_value = rank_difference / standard_error

        # Two-sided p-value.
        p_value = 2 * norm.sf(abs(z_value))

        results.append({
            "type_a": type_a,
            "type_b": type_b,
            "n_a": n_a,
            "n_b": n_b,
            "mean_rank_a": mean_ranks[type_a],
            "mean_rank_b": mean_ranks[type_b],
            "z_value": float(z_value),
            "p_value": float(p_value),
        })

    # Holm correction across all pairwise comparisons.
    adjusted_p_values = holm_correction([
        result["p_value"]
        for result in results
    ])

    for result, adjusted_p in zip(results, adjusted_p_values):
        result["holm_adjusted_p"] = adjusted_p
        result["significant"] = adjusted_p < ALPHA

    return results


def main():
    rows = read_data()

    print("=" * 60)
    print("BASIC DATASET OVERVIEW")
    print("=" * 60)

    print(f"Total issues: {len(rows)}")

    print(
        "Repositories: "
        f"{len(set(row['repository'] for row in rows))}"
    )

    print("\nIssue type counts:")

    type_counts = Counter(
        row["issue_type"] or "Unknown"
        for row in rows
    )

    for issue_type, count in type_counts.most_common():
        print(f"{issue_type}: {count}")

    # RQ1: Most common lifecycle patterns.
    print("\n" + "=" * 60)
    print("RQ1: MOST COMMON LIFECYCLE PATTERNS")
    print("=" * 60)

    pattern_counts = Counter(row["pattern"] for row in rows)

    for pattern, count in pattern_counts.most_common(10):
        print(f"{count:3} issues | {pattern}")

    # RQ2: Complexity by issue type.
    print("\n" + "=" * 60)
    print("RQ2: COMPLEXITY BY ISSUE TYPE")
    print("=" * 60)

    groups = defaultdict(list)

    for row in rows:
        groups[row["issue_type"] or "Unknown"].append(row)

    for issue_type, group in sorted(groups.items()):
        events = [
            row["event_count"]
            for row in group
            if row["event_count"] is not None
        ]

        distinct = [
            row["distinct_event_types"]
            for row in group
            if row["distinct_event_types"] is not None
        ]

        lifetimes = [
            row["lifetime_hours"]
            for row in group
            if row["lifetime_hours"] is not None
        ]

        print(f"\n{issue_type} (n={len(group)})")
        print(f"  Average events: {fmt(mean(events))}")
        print(f"  Median events: {fmt(median(events))}")

        print(
            "  Average distinct event types: "
            f"{fmt(mean(distinct))}"
        )

        print(
            "  Median distinct event types: "
            f"{fmt(median(distinct))}"
        )

        print(f"  Median lifetime (hours): {fmt(median(lifetimes))}")
        print(f"  Average lifetime (hours): {fmt(mean(lifetimes))}")

    # Kruskal-Wallis tests for RQ2.
    print("\n" + "=" * 60)
    print("RQ2: KRUSKAL-WALLIS TEST")
    print("=" * 60)

    print(f"Minimum group size: {MIN_GROUP_SIZE}")
    print("Excluded type: Unknown")
    print("Small groups are excluded from the statistical tests.")

    kruskal_results = []

    for column, label in [
        ("event_count", "Lifecycle event count"),
        ("distinct_event_types", "Distinct lifecycle event types"),
    ]:
        result = calculate_kruskal(groups, column)

        print(f"\n{label}")

        if result is None:
            print("  Test could not be calculated.")
            continue

        print("  Groups included:")

        for issue_type, values in result["groups"].items():
            print(
                f"    {issue_type}: n={len(values)}, "
                f"median={fmt(median(values))}"
            )

        print(f"  Total observations: {result['total_n']}")
        print(f"  Kruskal-Wallis H: {fmt(result['statistic'], 4)}")
        print(f"  p-value: {fmt(result['p_value'], 6)}")
        print(
            "  Epsilon-squared effect size: "
            f"{fmt(result['epsilon_squared'], 4)}"
        )

        kruskal_results.append(result)

    # Holm correction for the two RQ2 tests.
    if kruskal_results:
        adjusted_p_values = holm_correction([
            result["p_value"]
            for result in kruskal_results
        ])

        print("\n  Holm correction:")

        for result, adjusted_p in zip(
            kruskal_results,
            adjusted_p_values,
        ):
            result["holm_adjusted_p"] = adjusted_p

            print(
                f"    {result['column']}: "
                f"adjusted p={fmt(adjusted_p, 6)}"
            )

    # Dunn post-hoc test for event_count.
    print("\n" + "=" * 60)
    print("RQ2: DUNN POST-HOC TEST")
    print("=" * 60)

    dunn_results = []

    event_count_result = next(
        (
            result
            for result in kruskal_results
            if result["column"] == "event_count"
        ),
        None,
    )

    if (
        event_count_result is not None
        and event_count_result.get("holm_adjusted_p", 1.0) < ALPHA
    ):
        print(
            "Kruskal-Wallis test for event_count is significant. "
            "Running pairwise Dunn tests."
        )

        dunn_results = calculate_dunn(
            event_count_result["groups"]
        )

        if dunn_results:
            for result in dunn_results:
                status = (
                    "SIGNIFICANT"
                    if result["significant"]
                    else "not significant"
                )

                print(
                    f"\n  {result['type_a']} vs {result['type_b']}"
                )
                print(
                    f"    Sample sizes: "
                    f"{result['n_a']} vs {result['n_b']}"
                )
                print(
                    f"    Mean ranks: "
                    f"{fmt(result['mean_rank_a'], 3)} vs "
                    f"{fmt(result['mean_rank_b'], 3)}"
                )
                print(f"    Z-statistic: {fmt(result['z_value'], 4)}")
                print(f"    p-value: {fmt(result['p_value'], 6)}")
                print(
                    "    Holm-adjusted p-value: "
                    f"{fmt(result['holm_adjusted_p'], 6)}"
                )
                print(f"    Result: {status}")
        else:
            print("No pairwise comparisons could be calculated.")
    else:
        print(
            "Dunn test was not performed because the "
            "Kruskal-Wallis test for event_count was not significant."
        )

    # RQ3: Complexity and issue lifetime.
    print("\n" + "=" * 60)
    print("RQ3: COMPLEXITY AND ISSUE LIFETIME")
    print("=" * 60)

    correlation_results = {}

    for column, label in [
        ("event_count", "Lifecycle event count"),
        ("distinct_event_types", "Distinct lifecycle event types"),
    ]:
        count, pearson, spearman = calculate_correlations(
            rows,
            column,
        )

        correlation_results[column] = (
            count,
            pearson,
            spearman,
        )

        print(f"\n{label}")
        print(f"  Issues included: {count}")
        print(f"  Pearson correlation: {fmt(pearson, 3)}")
        print(f"  Spearman correlation: {fmt(spearman, 3)}")

    # Overall descriptive statistics.
    print("\n" + "=" * 60)
    print("GENERAL STATISTICS")
    print("=" * 60)

    for column, label in [
        ("lifetime_hours", "Lifetime (hours)"),
        ("event_count", "Lifecycle events"),
        ("distinct_event_types", "Distinct event types"),
        ("reopen_count", "Reopens"),
    ]:
        values = [
            row[column]
            for row in rows
            if row[column] is not None
        ]

        print(f"\n{label}")
        print(f"  Count: {len(values)}")
        print(f"  Mean: {fmt(mean(values))}")
        print(f"  Median: {fmt(median(values))}")
        print(
            f"  90th percentile: "
            f"{fmt(percentile(values, 0.90))}"
        )

    # Save descriptive statistics by issue type.
    with OUTPUT_PATH.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "issue_type",
            "issue_count",
            "average_events",
            "median_events",
            "average_distinct_event_types",
            "median_distinct_event_types",
            "average_lifetime_hours",
            "median_lifetime_hours",
        ])

        for issue_type, group in sorted(groups.items()):
            events = [
                row["event_count"]
                for row in group
                if row["event_count"] is not None
            ]

            distinct = [
                row["distinct_event_types"]
                for row in group
                if row["distinct_event_types"] is not None
            ]

            lifetimes = [
                row["lifetime_hours"]
                for row in group
                if row["lifetime_hours"] is not None
            ]

            writer.writerow([
                issue_type,
                len(group),
                mean(events),
                median(events),
                mean(distinct),
                median(distinct),
                mean(lifetimes),
                median(lifetimes),
            ])

    # Save Kruskal-Wallis results separately.
    with KRUSKAL_OUTPUT_PATH.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "metric",
            "groups_included",
            "total_observations",
            "kruskal_h",
            "p_value",
            "holm_adjusted_p",
            "epsilon_squared",
        ])

        for result in kruskal_results:
            writer.writerow([
                result["column"],
                "; ".join(result["groups"].keys()),
                result["total_n"],
                result["statistic"],
                result["p_value"],
                result.get("holm_adjusted_p"),
                result["epsilon_squared"],
            ])

    # Save Dunn post-hoc results separately.
    with DUNN_OUTPUT_PATH.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "issue_type_a",
            "issue_type_b",
            "sample_size_a",
            "sample_size_b",
            "mean_rank_a",
            "mean_rank_b",
            "z_statistic",
            "p_value",
            "holm_adjusted_p",
            "significant",
        ])

        for result in dunn_results:
            writer.writerow([
                result["type_a"],
                result["type_b"],
                result["n_a"],
                result["n_b"],
                result["mean_rank_a"],
                result["mean_rank_b"],
                result["z_value"],
                result["p_value"],
                result["holm_adjusted_p"],
                result["significant"],
            ])

    print(f"\nSummary saved to: {OUTPUT_PATH}")
    print(f"Kruskal results saved to: {KRUSKAL_OUTPUT_PATH}")
    print(f"Dunn results saved to: {DUNN_OUTPUT_PATH}")


if __name__ == "__main__":
    main()