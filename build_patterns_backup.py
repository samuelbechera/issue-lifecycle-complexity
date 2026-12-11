import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ISSUES_FILE = ROOT / "data" / "issues.csv"
EVENTS_FILE = ROOT / "data" / "events.csv"
OUTPUT_FILE = ROOT / "data" / "issue_patterns.csv"


# Events used to calculate lifecycle complexity.
LIFECYCLE_EVENTS = {
    "COMMENT",
    "COMMENT_DELETE",
    "LABEL",
    "UNLABEL",
    "ASSIGN",
    "UNASSIGN",
    "REOPEN",
    "MILESTONE",
    "MILESTONE_REMOVE",
    "RENAME",
    "LOCK",
    "UNLOCK",
    "CONVERT_TO_DISCUSSION",
    "MARK_DUPLICATE",
    "ISSUE_TYPE_ADDED",
    "PROJECT_STATUS_CHANGED",
    "CONNECTED",
    "ADDED_TO_PROJECT",
    "PIN",
    "UNPIN",
    "TRANSFER",
}

# Events retained in lifecycle patterns but excluded from complexity metrics.
AUXILIARY_EVENTS = {
    "REFERENCE",
    "CROSS_REFERENCE",
    "MENTION",
    "SUBSCRIBE",
    "UNSUBSCRIBE",
    "USER_BLOCKED",
    "OTHER",
}


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def parse_date(value):
    if not value:
        return None

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def normalize_event(event_type):
    mapping = {
        "commented": "COMMENT",
        "comment_deleted": "COMMENT_DELETE",
        "labeled": "LABEL",
        "unlabeled": "UNLABEL",
        "assigned": "ASSIGN",
        "unassigned": "UNASSIGN",
        "reopened": "REOPEN",
        "closed": "CLOSE",
        "milestoned": "MILESTONE",
        "demilestoned": "MILESTONE_REMOVE",
        "renamed": "RENAME",
        "referenced": "REFERENCE",
        "cross-referenced": "CROSS_REFERENCE",
        "mentioned": "MENTION",
        "subscribed": "SUBSCRIBE",
        "unsubscribed": "UNSUBSCRIBE",
        "locked": "LOCK",
        "unlocked": "UNLOCK",
        "converted_to_discussion": "CONVERT_TO_DISCUSSION",
        "marked_as_duplicate": "MARK_DUPLICATE",
        "user_blocked": "USER_BLOCKED",
        "project_v2_item_status_changed": "PROJECT_STATUS_CHANGED",
        "issue_type_added": "ISSUE_TYPE_ADDED",
        "connected": "CONNECTED",
        "added_to_project_v2": "ADDED_TO_PROJECT",
        "pinned": "PIN",
        "unpinned": "UNPIN",
        "transferred": "TRANSFER",
    }

    return mapping.get(event_type, "OTHER")


def classify_issue(issue):
    """
    Classify issues using explicit GitHub issue types and meaningful labels.
    Status, component, and workflow labels are not treated as issue types.
    """
    raw_type = (issue.get("issue_type") or "").strip()

    if raw_type:
        value = raw_type.lower()

        type_mapping = {
            "bug": "Bug",
            "regression": "Bug",
            "documentation": "Documentation",
            "docs": "Documentation",
            "enhancement": "Enhancement",
            "feature": "Feature",
            "feature request": "Enhancement",
            "proposal": "Feature",
            "question": "Question",
            "task": "Task",
        }

        return type_mapping.get(value, raw_type)

    labels = issue.get("labels", "")

    label_names = [
        label.strip().lower()
        for label in labels.split(",")
        if label.strip()
    ]

    for label in label_names:
        if label.startswith("type:"):
            value = label.split(":", 1)[1].strip()

            type_mapping = {
                "bug": "Bug",
                "regression": "Bug",
                "docs": "Documentation",
                "documentation": "Documentation",
                "enhancement": "Enhancement",
                "feature request": "Enhancement",
                "proposal": "Feature",
                "feature": "Feature",
                "task": "Task",
                "question": "Question",
            }

            if value in type_mapping:
                return type_mapping[value]

    if any(label in {"bug", "bug v2"} for label in label_names):
        return "Bug"

    if any(
        label in {"docs", "documentation"}
        for label in label_names
    ):
        return "Documentation"

    if any(
        label in {"enhancement", "feature request"}
        for label in label_names
    ):
        return "Enhancement"

    if any(
        label in {"question", "question/not a bug"}
        for label in label_names
    ):
        return "Question"

    return "Unknown"


def main():
    issues = read_csv(ISSUES_FILE)
    events = read_csv(EVENTS_FILE)

    events_by_issue = defaultdict(list)

    for event in events:
        key = (event["repository"], event["issue_number"])
        events_by_issue[key].append(event)

    results = []

    for issue in issues:
        key = (issue["repository"], issue["issue_number"])

        created_at = parse_date(issue["created_at"])
        closed_at = parse_date(issue["closed_at"])

        issue_events = []

        for event in events_by_issue[key]:
            event_date = parse_date(event["created_at"])

            # Exclude events after the recorded closure.
            if (
                closed_at is not None
                and event_date is not None
                and event_date > closed_at
            ):
                continue

            issue_events.append(event)

        issue_events.sort(
            key=lambda event: event["created_at"] or ""
        )

        normalized_events = [
            normalize_event(event["event_type"])
            for event in issue_events
        ]

        sequence = ["CREATE"] + normalized_events

        # Add final closure if it is missing from the timeline.
        if closed_at is not None:
            if not normalized_events or normalized_events[-1] != "CLOSE":
                sequence.append("CLOSE")

        lifetime_hours = None

        if created_at and closed_at:
            lifetime_hours = round(
                (closed_at - created_at).total_seconds() / 3600,
                2,
            )

        # Count selected lifecycle events.
        # CREATE and CLOSE are sequence boundaries, not complexity events.
        relevant_events = [
            event
            for event in normalized_events
            if event in LIFECYCLE_EVENTS
        ]

        results.append({
            "repository": issue["repository"],
            "issue_number": issue["issue_number"],
            "issue_type": classify_issue(issue),
            "lifetime_hours": lifetime_hours,
            "event_count": len(relevant_events),
            "distinct_event_types": len(set(relevant_events)),
            "reopen_count": relevant_events.count("REOPEN"),
            "pattern": " -> ".join(sequence),
        })

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        fieldnames = [
            "repository",
            "issue_number",
            "issue_type",
            "lifetime_hours",
            "event_count",
            "distinct_event_types",
            "reopen_count",
            "pattern",
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    type_counts = defaultdict(int)

    for result in results:
        type_counts[result["issue_type"]] += 1

    print(f"Processed issues: {len(results)}")
    print(f"Issue type counts: {dict(type_counts)}")
    print(
        "Lifecycle events included in metrics: "
        f"{sorted(LIFECYCLE_EVENTS)}"
    )
    print(
        "Auxiliary events excluded from metrics: "
        f"{sorted(AUXILIARY_EVENTS)}"
    )
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()