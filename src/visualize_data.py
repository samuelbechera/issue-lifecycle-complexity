
import csv
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "issue_patterns.csv"
OUTPUT_DIR = ROOT / "data" / "figures"


def read_data():
    with DATA_FILE.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_pattern_chart(rows):
    """RQ1: Most common lifecycle patterns."""

    pattern_counts = Counter(row["pattern"] for row in rows)
    top_patterns = pattern_counts.most_common(10)

    labels = [
        textwrap.fill(pattern, width=42)
        for pattern, _ in top_patterns
    ]

    counts = [count for _, count in top_patterns]

    fig, ax = plt.subplots(figsize=(13, 8))

    bars = ax.barh(labels[::-1], counts[::-1])

    ax.set_title(
        "RQ1: Most Common GitHub Issue Lifecycle Patterns",
        fontsize=14,
        pad=15,
    )

    ax.set_xlabel("Number of issues")
    ax.set_ylabel("Sequence of lifecycle events")

    ax.bar_label(bars, padding=5)
    ax.set_xlim(0, max(counts) * 1.15)

    ax.tick_params(axis="y", labelsize=9)
    ax.grid(axis="x", linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / "rq1_lifecycle_patterns.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)


def save_complexity_chart(rows):
    """RQ2: Average lifecycle event count by issue type."""

    groups = defaultdict(list)

    for row in rows:
        issue_type = row["issue_type"]

        if not issue_type or issue_type == "Unknown":
            continue

        try:
            event_count = float(row["event_count"])
            groups[issue_type].append(event_count)

        except (ValueError, TypeError):
            continue

    # Show only categories with at least five observations.
    groups = {
        issue_type: values
        for issue_type, values in groups.items()
        if len(values) >= 5
    }

    if not groups:
        print("Not enough classified issues for the RQ2 chart.")
        return

    # Sort by average complexity.
    types = sorted(
        groups,
        key=lambda issue_type: sum(groups[issue_type])
        / len(groups[issue_type]),
    )

    averages = [
        sum(groups[issue_type]) / len(groups[issue_type])
        for issue_type in types
    ]

    counts = [
        len(groups[issue_type])
        for issue_type in types
    ]

    fig, ax = plt.subplots(figsize=(10, 7))

    bars = ax.bar(types, averages, width=0.65)

    ax.set_title(
        "RQ2: Average Lifecycle Complexity by Issue Type",
        fontsize=14,
        pad=15,
    )

    ax.set_xlabel("Issue type")
    ax.set_ylabel("Average number of lifecycle events")

    ax.tick_params(axis="x", labelrotation=12)

    for bar, average, count in zip(bars, averages, counts):
        ax.annotate(
            f"{average:.2f}\n(n={count})",
            xy=(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height()
            ),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
        )

    ax.set_ylim(0, max(averages) * 1.25)

    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / "rq2_complexity_by_type.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)


def save_lifetime_chart(rows):
    """
    RQ3: Median lifetime by number of lifecycle events.

    Each point represents the median lifetime of all issues
    with the same number of lifecycle events.

    A scatter plot is used instead of a line chart because
    lifecycle event counts are discrete values.
    """

    groups = defaultdict(list)

    for row in rows:
        try:
            event_count = int(float(row["event_count"]))
            lifetime = float(row["lifetime_hours"])

            if lifetime >= 0:
                groups[event_count].append(lifetime)

        except (ValueError, TypeError):
            continue

    # Keep groups with at least five issues.
    filtered_groups = {
        event_count: lifetimes
        for event_count, lifetimes in groups.items()
        if len(lifetimes) >= 5
    }

    if not filtered_groups:
        print("Not enough data for the RQ3 chart.")
        return

    event_counts = sorted(filtered_groups)

    median_days = []
    sample_sizes = []

    for event_count in event_counts:

        lifetimes = sorted(filtered_groups[event_count])
        middle = len(lifetimes) // 2

        if len(lifetimes) % 2 == 0:
            median_hours = (
                lifetimes[middle - 1] + lifetimes[middle]
            ) / 2

        else:
            median_hours = lifetimes[middle]

        median_days.append(median_hours / 24)
        sample_sizes.append(len(lifetimes))

    fig, ax = plt.subplots(figsize=(11, 7))

    # Scatter plot: do not connect discrete groups with lines.
    ax.scatter(
        event_counts,
        median_days,
        s=65,
        zorder=3,
    )

    # Display the number of issues represented by each point.
    for x, y, count in zip(
        event_counts,
        median_days,
        sample_sizes
    ):
        ax.annotate(
            f"n={count}",
            (x, y),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )

    ax.set_title(
        "RQ3: Median Issue Lifetime by Number of Lifecycle Events",
        fontsize=13,
        pad=15,
    )

    ax.set_xlabel("Number of lifecycle events")
    ax.set_ylabel("Median issue lifetime (days)")

    ax.set_xticks(event_counts)

    ax.grid(
        True,
        linestyle="--",
        alpha=0.3,
    )

    ax.set_axisbelow(True)

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / "rq3_complexity_vs_lifetime.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = read_data()

    save_pattern_chart(rows)
    save_complexity_chart(rows)
    save_lifetime_chart(rows)

    print(f"Loaded issues: {len(rows)}")
    print(f"Charts saved to: {OUTPUT_DIR}")

    print("Generated charts:")
    print("- rq1_lifecycle_patterns.png")
    print("- rq2_complexity_by_type.png")
    print("- rq3_complexity_vs_lifetime.png")


if __name__ == "__main__":
    main()
