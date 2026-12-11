"""
Reproduce the dataset-level statistics used in the paper.

Reads (read-only):
  data/issues.csv, data/events.csv, data/issue_patterns.csv

Writes (new files only):
  data/dataset_statistics.csv                 one row per statistic, with its
                                              definition and the value stated
                                              in the paper, where there is one
  data/dataset_statistics_by_repository.csv   per-repository summary
  data/dataset_statistics_bot_actors.csv      accounts matched as bots

Event reconstruction follows src/build_patterns.py and reuses its event
normalization and event categories. Label classification reuses the mapping
from src/classify_issues.py.

Run from the project root:
  .venv/Scripts/python.exe src/dataset_statistics.py
"""

import sys

# Keep src/ free of __pycache__ when the project modules are imported.
sys.dont_write_bytecode = True

import csv
from collections import Counter
from pathlib import Path

import pandas as pd
from scipy.stats import pearsonr, spearmanr

from build_patterns import (
    AUXILIARY_EVENTS,
    LIFECYCLE_EVENTS,
    normalize_event_type,
)
from classify_issues import LABEL_MAPPING

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

OUTPUT_STATISTICS = DATA / "dataset_statistics.csv"
OUTPUT_REPOSITORIES = DATA / "dataset_statistics_by_repository.csv"
OUTPUT_BOTS = DATA / "dataset_statistics_bot_actors.csv"

ISSUE_KEY = ["repository", "issue_number"]

# per_page value used by src/collect_events.py.
TIMELINE_PAGE_LIMIT = 100

# Tolerance used to decide that two timestamps describe the same action.
SAME_ACTION_SECONDS = 1

# Minimum number of issues for a median shown in the paper (RQ3 figure).
MIN_ISSUES_PER_EVENT_COUNT = 5


class Statistics:
    """Collect statistics together with their definitions."""

    def __init__(self):
        self.rows = []

    def add(self, section, name, value, definition, paper=None):
        """
        Register a statistic.

        paper is the value as printed in the article. The comparison uses
        the same number of decimals as the printed value.
        """
        matches = ""

        if paper is not None:
            text = str(paper).replace(",", "")
            decimals = len(text.split(".")[1]) if "." in text else 0
            matches = f"{float(value):.{decimals}f}" == f"{float(text):.{decimals}f}"

        self.rows.append({
            "section": section,
            "statistic": name,
            "value": value,
            "value_in_paper": "" if paper is None else paper,
            "matches_paper": matches,
            "definition": definition,
        })


def is_bot(actor):
    """
    Name-based heuristic: the login contains "[bot]" or ends with "bot".

    It can miss automation run from ordinary accounts and can match a person
    whose login happens to end with "bot". The matched accounts are written
    to data/dataset_statistics_bot_actors.csv for manual review.
    """
    login = str(actor).strip().lower()
    return "[bot]" in login or login.endswith("bot")


def label_status(labels):
    """Explain why an issue is or is not classified, as classify_issues does."""
    if pd.isna(labels) or not str(labels).strip():
        return "no_labels"

    names = [
        label.strip().lower()
        for label in str(labels).split(",")
        if label.strip()
    ]
    detected = {LABEL_MAPPING[name] for name in names if name in LABEL_MAPPING}

    if not detected:
        return "no_recognized_label"

    return "conflicting_labels" if len(detected) > 1 else "classified"


def load_events(issues):
    """Attach normalized type, final closure and event category to events."""
    events = pd.read_csv(DATA / "events.csv")
    events["time"] = pd.to_datetime(events["created_at"], utc=True, errors="coerce")
    events["type"] = events["event_type"].apply(normalize_event_type)

    # Final closure: last recorded closing event, otherwise closed_at.
    last_close = (
        events[events["type"] == "CLOSE"]
        .groupby(ISSUE_KEY)["time"]
        .max()
        .rename("last_close")
    )

    events = events.merge(last_close, how="left", on=ISSUE_KEY)
    events = events.merge(
        issues[ISSUE_KEY + ["closed_time"]],
        how="left",
        on=ISSUE_KEY,
    )
    events["final_closure"] = events["last_close"].fillna(events["closed_time"])

    def category(row):
        if row["time"] > row["final_closure"]:
            return "after_final_closure"
        if row["type"] == "CLOSE":
            return "closing"
        if row["type"] in LIFECYCLE_EVENTS:
            return "counted_lifecycle"
        if row["type"] in AUXILIARY_EVENTS:
            return "auxiliary"
        return "uncategorized"

    events["category"] = events.apply(category, axis=1)
    events["bot"] = events["actor"].apply(is_bot)

    return events


def add_dataset(stats, issues, events, patterns):
    stats.add(
        "dataset", "issues", len(issues),
        "Rows in data/issues.csv (closed issues without pull requests).",
        "681",
    )
    stats.add(
        "dataset", "repositories", issues["repository"].nunique(),
        "Distinct repositories in data/issues.csv.",
        "7",
    )
    stats.add(
        "dataset", "retrieved_events", len(events),
        "Rows in data/events.csv.",
        "4,257",
    )

    sizes = issues.groupby("repository").size()
    stats.add(
        "dataset", "min_issues_per_repository", int(sizes.min()),
        "Smallest number of issues in one repository.",
        "75",
    )
    stats.add(
        "dataset", "max_issues_per_repository", int(sizes.max()),
        "Largest number of issues in one repository.",
        "145",
    )

    spans = issues.groupby("repository")["created_time"].agg(
        lambda times: (times.max() - times.min()).days
    )
    stats.add(
        "time_span", "min_creation_span_days", int(spans.min()),
        "Per repository: whole days between the oldest and newest issue "
        "creation; the smallest value across repositories.",
        "97",
    )
    stats.add(
        "time_span", "max_creation_span_days", int(spans.max()),
        "As above; the largest value across repositories.",
        "2,555",
    )
    stats.add(
        "time_span", "earliest_issue_creation",
        issues["created_time"].min().strftime("%Y-%m-%d"),
        "Oldest created_at in data/issues.csv.",
    )
    stats.add(
        "time_span", "latest_issue_creation",
        issues["created_time"].max().strftime("%Y-%m-%d"),
        "Newest created_at in data/issues.csv.",
    )
    stats.add(
        "time_span", "latest_issue_closure",
        issues["closed_time"].max().strftime("%Y-%m-%d"),
        "Newest closed_at in data/issues.csv; the paper states 15 October 2026.",
    )

    ordered = all(
        group["created_time"].is_monotonic_decreasing
        for _, group in issues.groupby("repository", sort=False)
    )
    stats.add(
        "time_span", "issues_stored_newest_first", ordered,
        "True if, in every repository, the rows of data/issues.csv run from "
        "the newest to the oldest created_at.",
    )


def add_event_decomposition(stats, events, patterns):
    counts = events["category"].value_counts()

    definitions = [
        (
            "after_final_closure", "973",
            "Events with a timestamp later than the final closure of the "
            "issue. Final closure is the last recorded closing event or, if "
            "none exists, closed_at. Excluded from patterns and metrics.",
        ),
        (
            "closing", "648",
            "Closing events up to the final closure. Not counted in the "
            "complexity metrics.",
        ),
        (
            "auxiliary", "832",
            "Events up to the final closure whose normalized type is in "
            "AUXILIARY_EVENTS of build_patterns.py. They remain in patterns "
            "but are not counted in the metrics.",
        ),
        (
            "counted_lifecycle", "1,804",
            "Events up to the final closure whose normalized type is in "
            "LIFECYCLE_EVENTS of build_patterns.py. Basis of both metrics.",
        ),
    ]

    for category, paper, definition in definitions:
        stats.add("event_decomposition", category, int(counts.get(category, 0)),
                  definition, paper)

    stats.add(
        "event_decomposition", "uncategorized",
        int(counts.get("uncategorized", 0)),
        "Events up to the final closure in no category. Expected to be 0.",
    )
    stats.add(
        "event_decomposition", "retained_up_to_final_closure",
        int(len(events) - counts.get("after_final_closure", 0)),
        "All events minus those after the final closure.",
        "3,284",
    )
    stats.add(
        "event_decomposition", "decomposition_sums_to_total",
        int(counts.sum()) == len(events),
        "True if the categories add up to the retrieved events.",
    )
    stats.add(
        "event_decomposition", "counted_equals_issue_patterns",
        int(counts.get("counted_lifecycle", 0)) == int(patterns["event_count"].sum()),
        "True if the reconstruction equals the sum of event_count in "
        "data/issue_patterns.csv.",
    )

    post_closure_project = events[
        events["type"].isin(["PROJECT_V2_ITEM_STATUS_CHANGED", "ADDED_TO_PROJECT_V2"])
    ]
    stats.add(
        "event_decomposition", "project_v2_events_before_closure",
        int((post_closure_project["category"] != "after_final_closure").sum()),
        "project_v2 events up to the final closure. These types are not in "
        "LIFECYCLE_EVENTS, so a non-zero value would affect the metrics.",
    )

    values = patterns["event_count"]
    stats.add("complexity", "mean_events_per_issue", float(values.mean()),
              "Mean of event_count.", "2.65")
    stats.add("complexity", "median_events_per_issue", float(values.median()),
              "Median of event_count.", "2")
    stats.add("complexity", "issues_without_counted_events", int((values == 0).sum()),
              "Issues with event_count = 0.", "124")
    stats.add("complexity", "issues_without_counted_events_percent",
              float(100 * (values == 0).mean()),
              "As above, percentage of all issues.", "18.2")


def add_closure(stats, issues, events, patterns):
    with_close = set(
        map(tuple, events.loc[events["type"] == "CLOSE", ISSUE_KEY].values)
    )
    missing = [
        key for key in map(tuple, issues[ISSUE_KEY].values)
        if key not in with_close
    ]

    stats.add(
        "closure", "issues_without_closing_event", len(missing),
        "Issues with no closed event in data/events.csv. Lifetime is then "
        "calculated from closed_at.",
        "47",
    )

    indexed = issues.set_index(ISSUE_KEY)
    pattern_lookup = patterns.set_index(ISSUE_KEY)
    grouped = dict(tuple(events.groupby(ISSUE_KEY)))

    converted = same_action = 0
    max_difference = 0.0

    for key in missing:
        group = grouped[key]
        issue = indexed.loc[key]
        conversions = group.loc[group["type"] == "CONVERT_TO_DISCUSSION", "time"]
        locks = group.loc[group["type"] == "LOCK", "time"]

        if len(conversions):
            converted += 1

        if len(conversions) and len(locks):
            spread = max(conversions.max(), locks.max(), issue["closed_time"]) - min(
                conversions.max(), locks.max(), issue["closed_time"]
            )
            same_action += spread.total_seconds() <= SAME_ACTION_SECONDS

        expected = (issue["closed_time"] - issue["created_time"]).total_seconds() / 3600
        max_difference = max(
            max_difference,
            abs(float(pattern_lookup.loc[key, "lifetime_hours"]) - expected),
        )

    stats.add(
        "closure", "of_which_converted_to_discussion", converted,
        "Issues without a closing event that have a conversion event.",
        "47",
    )
    stats.add(
        "closure", "of_which_lock_conversion_closure_within_1s", same_action,
        "Issues without a closing event whose last lock, last conversion and "
        "closed_at lie within one second of each other.",
        "47",
    )
    stats.add(
        "closure", "max_lifetime_difference_from_closed_at_hours", max_difference,
        "Largest difference between lifetime_hours and closed_at - created_at "
        "among issues without a closing event. Expected to be 0.",
    )

    for repository, count in Counter(key[0] for key in missing).most_common():
        stats.add(
            "closure", f"issues_without_closing_event[{repository}]", count,
            "Issues without a closing event in this repository.",
        )

    timeline_sizes = events.groupby(ISSUE_KEY).size()
    stats.add(
        "collection", "longest_stored_timeline", int(timeline_sizes.max()),
        "Largest number of rows in data/events.csv for one issue.",
        "80",
    )
    stats.add(
        "collection", "timelines_at_page_limit",
        int((timeline_sizes >= TIMELINE_PAGE_LIMIT).sum()),
        "Issues with at least 100 stored rows. collect_events.py requests only "
        "the first page of 100 entries, so these could be truncated.",
        "0",
    )


def add_classification(stats, issues, patterns):
    status = issues["labels"].apply(label_status)
    counts = status.value_counts()
    types = patterns["issue_type"].value_counts()

    stats.add(
        "classification", "unknown_issues", int(types["Unknown"]),
        "Issues with issue_type = Unknown.",
        "566",
    )
    stats.add(
        "classification", "unknown_issues_percent",
        float(100 * types["Unknown"] / len(patterns)),
        "As above, percentage of all issues.",
        "83.1",
    )
    stats.add("classification", "unknown_no_labels", int(counts.get("no_labels", 0)),
              "Issues with an empty labels field.", "502")
    stats.add("classification", "unknown_no_recognized_label",
              int(counts.get("no_recognized_label", 0)),
              "Issues with labels, none of which is in LABEL_MAPPING.", "63")
    stats.add("classification", "unknown_conflicting_labels",
              int(counts.get("conflicting_labels", 0)),
              "Issues whose labels map to more than one type.", "1")
    stats.add(
        "classification", "classified_issues", int(len(patterns) - types["Unknown"]),
        "Issues with a type other than Unknown.",
        "115",
    )

    for issue_type, count in types.items():
        stats.add("classification", f"issues_of_type[{issue_type}]", int(count),
                  "Issues of this type.")

    classified = patterns[patterns["issue_type"] != "Unknown"]
    has_label = classified["pattern"].str.split(" -> ").apply(lambda p: "LABEL" in p)
    stats.add(
        "classification", "classified_issues_with_label_event", int(has_label.sum()),
        "Classified issues whose lifecycle pattern contains a LABEL event.",
        "111",
    )

    bugs = patterns[patterns["issue_type"] == "Bug"]["repository"].value_counts()
    stats.add(
        "classification", "bug_issues_in_largest_repository", int(bugs.iloc[0]),
        f"Bug issues in the repository with the most Bug issues ({bugs.index[0]}).",
        "48",
    )


def add_patterns(stats, patterns):
    counts = Counter(patterns["pattern"])
    total = len(patterns)
    ranked = counts.most_common()

    stats.add("patterns", "distinct_patterns", len(counts),
              "Distinct values of pattern.", "269")

    singletons = sum(count == 1 for count in counts.values())
    stats.add("patterns", "patterns_occurring_once", singletons,
              "Patterns observed for exactly one issue.", "221")
    stats.add("patterns", "patterns_occurring_once_percent_of_issues",
              100 * singletons / total,
              "Those issues as a percentage of all issues.", "32.5")

    for rank, paper in enumerate(["18.5", "15.0", "4.1", "3.7", "3.5"], start=1):
        pattern, count = ranked[rank - 1]
        stats.add("patterns", f"rank_{rank}_issues", count, f"Issues with: {pattern}")
        stats.add("patterns", f"rank_{rank}_percent", 100 * count / total,
                  f"Share of all issues with: {pattern}", paper)

    for top, paper in [(2, "33.5"), (5, "44.8"), (10, "52.6")]:
        stats.add(
            "patterns", f"top_{top}_coverage_percent",
            100 * sum(count for _, count in ranked[:top]) / total,
            f"Share of all issues covered by the {top} most frequent patterns.",
            paper,
        )

    reopened = patterns["reopen_count"] > 0
    stats.add("patterns", "reopened_issues", int(reopened.sum()),
              "Issues with reopen_count > 0.", "11")
    stats.add("patterns", "reopened_issues_percent", float(100 * reopened.mean()),
              "As above, percentage of all issues.", "1.6")


def add_lifetime(stats, patterns):
    hours = patterns["lifetime_hours"]

    stats.add("lifetime", "mean_lifetime_hours", float(hours.mean()),
              "Mean of lifetime_hours.", "886.5")
    stats.add("lifetime", "median_lifetime_hours", float(hours.median()),
              "Median of lifetime_hours.", "12.2")

    medians = patterns.groupby("repository")["lifetime_hours"].median()
    stats.add("lifetime", "min_repository_median_hours", float(medians.min()),
              f"Smallest median lifetime of a repository ({medians.idxmin()}).", "1.5")
    stats.add("lifetime", "max_repository_median_hours", float(medians.max()),
              f"Largest median lifetime of a repository ({medians.idxmax()}).", "284.3")

    grouped = patterns.groupby("event_count")["lifetime_hours"]
    sizes = grouped.size()
    days = grouped.median() / 24

    papers = {8: "4.6", 13: "61.4"}

    for event_count in sizes[sizes >= MIN_ISSUES_PER_EVENT_COUNT].index:
        stats.add(
            "lifetime_by_event_count",
            f"median_days[events={int(event_count)}]",
            float(days[event_count]),
            f"Median lifetime in days of the {int(sizes[event_count])} issues "
            f"with this event_count. Only counts with at least "
            f"{MIN_ISSUES_PER_EVENT_COUNT} issues are listed.",
            papers.get(int(event_count)),
        )

    mid = days[[4, 5, 6, 7]]
    stats.add("lifetime_by_event_count", "min_median_days[events=4..7]",
              float(mid.min()), "Smallest of the medians for 4 to 7 events.", "8.3")
    stats.add("lifetime_by_event_count", "max_median_days[events=4..7]",
              float(mid.max()), "Largest of the medians for 4 to 7 events.", "12.3")
    stats.add("lifetime_by_event_count", "max_median_days[events=0..3]",
              float(days[[0, 1, 2, 3]].max()),
              "Largest of the medians for 0 to 3 events; the paper states that "
              "these remain below one day.")


def add_correlations(stats, patterns):
    lifetime = patterns["lifetime_hours"]

    for column, name, papers in [
        ("event_count", "events", ("0.222", "0.495")),
        ("distinct_event_types", "distinct_types", ("0.056", "0.311")),
    ]:
        pearson = pearsonr(patterns[column], lifetime)
        spearman = spearmanr(patterns[column], lifetime)

        stats.add("correlation", f"pearson_r[{name}]", float(pearson.statistic),
                  f"Pearson's r between {column} and lifetime_hours "
                  f"(n={len(patterns)}).", papers[0])
        stats.add("correlation", f"pearson_p[{name}]", float(pearson.pvalue),
                  "Two-sided p-value of Pearson's r.")
        stats.add("correlation", f"spearman_rho[{name}]", float(spearman.statistic),
                  f"Spearman's rho between {column} and lifetime_hours, with "
                  "average ranks for ties.", papers[1])
        stats.add("correlation", f"spearman_p[{name}]", float(spearman.pvalue),
                  "Two-sided p-value of Spearman's rho.")


def add_bots(stats, events):
    counted = events["category"] == "counted_lifecycle"

    stats.add("bots", "bot_events", int(events["bot"].sum()),
              "Retrieved events whose actor login contains \"[bot]\" or ends "
              "with \"bot\" (case-insensitive).", "279")
    stats.add("bots", "bot_events_percent", float(100 * events["bot"].mean()),
              "As above, percentage of all retrieved events.", "6.6")
    stats.add("bots", "bot_counted_events", int((events["bot"] & counted).sum()),
              "Counted lifecycle events that were created by matched accounts.", "36")
    stats.add("bots", "bot_counted_events_percent",
              float(100 * (events["bot"] & counted).sum() / counted.sum()),
              "As above, percentage of the counted lifecycle events.", "2.0")
    stats.add("bots", "issues_with_bot_event",
              int(events[events["bot"]].groupby(ISSUE_KEY).ngroups),
              "Issues with at least one event created by a matched account.")
    stats.add("bots", "matched_accounts", int(events.loc[events["bot"], "actor"].nunique()),
              "Distinct matched accounts; listed in "
              "data/dataset_statistics_bot_actors.csv.")


def add_ties(stats, events, patterns):
    tied = events.duplicated(ISSUE_KEY + ["created_at"], keep=False)

    stats.add(
        "timestamp_ties", "events_sharing_timestamp", int(tied.sum()),
        "Retrieved events with exactly the same created_at as at least one "
        "other event of the same issue.",
        "1,228",
    )
    stats.add(
        "timestamp_ties", "events_sharing_timestamp_percent",
        float(100 * tied.mean()),
        "As above, percentage of all retrieved events.",
        "28.8",
    )

    # A tie changes a pattern only if different event types share a timestamp.
    # The final closure is placed last by build_patterns.py, so it is left out.
    in_pattern = events[
        (events["category"] != "after_final_closure")
        & ~((events["type"] == "CLOSE") & (events["time"] == events["final_closure"]))
    ]
    types_per_time = in_pattern.groupby(ISSUE_KEY + ["created_at"])["type"].nunique()
    ambiguous = {key[:2] for key in types_per_time[types_per_time > 1].index}

    stats.add(
        "timestamp_ties", "issues_with_order_dependent_pattern", len(ambiguous),
        "Issues in which at least two different event types within the pattern "
        "share a timestamp, so their relative order rests on the stored order. "
        "Ties among events of one type and ties with the final closure cannot "
        "change a pattern and are not included.",
    )
    stats.add(
        "timestamp_ties", "issues_with_order_dependent_pattern_percent",
        100 * len(ambiguous) / len(patterns),
        "As above, percentage of all issues.",
    )

    ranked = Counter(patterns["pattern"]).most_common(5)
    keys = list(map(tuple, patterns[ISSUE_KEY].values))

    for rank, (pattern, count) in enumerate(ranked, start=1):
        affected = sum(
            key in ambiguous
            for key, value in zip(keys, patterns["pattern"])
            if value == pattern
        )
        stats.add(
            "timestamp_ties", f"order_dependent_issues_in_rank_{rank}_pattern",
            affected,
            f"Issues with an order-dependent pattern among the {count} issues "
            f"with: {pattern}",
        )


def add_duplicates(stats, events):
    columns = ISSUE_KEY + ["event_type", "created_at", "actor", "label"]
    extra = events.duplicated(columns)

    stats.add(
        "duplicates", "identical_event_rows", int(extra.sum()),
        "Rows identical to an earlier row in all stored columns (the first "
        "occurrence is not counted). Identical rows are not necessarily "
        "collection errors, because the stored columns omit event identifiers.",
        "19",
    )
    stats.add(
        "duplicates", "identical_rows_that_are_auxiliary",
        int(events.loc[extra, "type"].isin(AUXILIARY_EVENTS).sum()),
        "Identical rows with an auxiliary event type; the paper states that "
        "all of them are auxiliary.",
        "19",
    )


def repository_summary(issues, events, patterns):
    rows = []

    for repository, group in issues.groupby("repository"):
        selected = patterns[patterns["repository"] == repository]
        repository_events = events[events["repository"] == repository]
        types = selected["issue_type"].value_counts()

        rows.append({
            "repository": repository,
            "issues": len(group),
            "retrieved_events": len(repository_events),
            "counted_events": int(selected["event_count"].sum()),
            "bot_events": int(repository_events["bot"].sum()),
            "first_created": group["created_time"].min().strftime("%Y-%m-%d"),
            "last_created": group["created_time"].max().strftime("%Y-%m-%d"),
            "creation_span_days": (
                group["created_time"].max() - group["created_time"].min()
            ).days,
            "median_lifetime_hours": float(selected["lifetime_hours"].median()),
            "bug": int(types.get("Bug", 0)),
            "documentation": int(types.get("Documentation", 0)),
            "enhancement": int(types.get("Enhancement", 0)),
            "feature": int(types.get("Feature", 0)),
            "question": int(types.get("Question", 0)),
            "unknown": int(types.get("Unknown", 0)),
        })

    return rows


def bot_actor_rows(events):
    rows = []

    for actor, group in events[events["bot"]].groupby("actor"):
        rows.append({
            "actor": actor,
            "events": len(group),
            "counted_events": int((group["category"] == "counted_lifecycle").sum()),
        })

    return sorted(rows, key=lambda row: row["events"], reverse=True)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    issues = pd.read_csv(DATA / "issues.csv")
    patterns = pd.read_csv(DATA / "issue_patterns.csv")

    issues["created_time"] = pd.to_datetime(issues["created_at"], utc=True)
    issues["closed_time"] = pd.to_datetime(issues["closed_at"], utc=True)

    events = load_events(issues)

    stats = Statistics()
    add_dataset(stats, issues, events, patterns)
    add_event_decomposition(stats, events, patterns)
    add_closure(stats, issues, events, patterns)
    add_classification(stats, issues, patterns)
    add_patterns(stats, patterns)
    add_lifetime(stats, patterns)
    add_correlations(stats, patterns)
    add_bots(stats, events)
    add_ties(stats, events, patterns)
    add_duplicates(stats, events)

    write_csv(OUTPUT_STATISTICS, stats.rows)
    write_csv(OUTPUT_REPOSITORIES, repository_summary(issues, events, patterns))
    write_csv(OUTPUT_BOTS, bot_actor_rows(events))

    section = None

    for row in stats.rows:
        if row["section"] != section:
            section = row["section"]
            print(f"\n[{section}]")

        check = ""
        if row["matches_paper"] != "":
            check = f"  paper={row['value_in_paper']} match={row['matches_paper']}"

        value = row["value"]
        shown = f"{value:.6g}" if isinstance(value, float) else value
        print(f"  {row['statistic']}: {shown}{check}")

    compared = [row for row in stats.rows if row["matches_paper"] != ""]
    mismatched = [row for row in compared if not row["matches_paper"]]

    print(f"\nCompared with paper: {len(compared)}; mismatches: {len(mismatched)}")

    for row in mismatched:
        print(f"  MISMATCH {row['statistic']}: {row['value']} vs {row['value_in_paper']}")

    print(f"\nSaved: {OUTPUT_STATISTICS.name}, {OUTPUT_REPOSITORIES.name}, {OUTPUT_BOTS.name}")


if __name__ == "__main__":
    main()
