import pandas as pd
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

ISSUES_FILE = DATA_DIR / "issues.csv"
EVENTS_FILE = DATA_DIR / "events.csv"
OUTPUT_FILE = DATA_DIR / "issue_patterns.csv"


# Events included in lifecycle complexity metrics.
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


# Auxiliary events are preserved in patterns,
# but excluded from complexity metrics.
AUXILIARY_EVENTS = {
    "REFERENCE",
    "CROSS_REFERENCE",
    "MENTION",
    "SUBSCRIBE",
    "UNSUBSCRIBE",
    "USER_BLOCKED",
    "OTHER",
}


def normalize_event_type(event_type):
    """
    Normalize GitHub event names into consistent event types.
    """

    if pd.isna(event_type):
        return "OTHER"

    event_type = str(event_type).strip().lower()

    mapping = {
        "created": "CREATE",
        "closed": "CLOSE",
        "reopened": "REOPEN",

        "issue_comment": "COMMENT",
        "commented": "COMMENT",
        "comment_deleted": "COMMENT_DELETE",

        "labeled": "LABEL",
        "unlabeled": "UNLABEL",

        "assigned": "ASSIGN",
        "unassigned": "UNASSIGN",

        "milestoned": "MILESTONE",
        "demilestoned": "MILESTONE_REMOVE",

        "renamed": "RENAME",

        "locked": "LOCK",
        "unlocked": "UNLOCK",

        "converted_to_discussion": "CONVERT_TO_DISCUSSION",
        "marked_as_duplicate": "MARK_DUPLICATE",

        "added_to_project": "ADDED_TO_PROJECT",
        "removed_from_project": "OTHER",

        "connected": "CONNECTED",

        "pinned": "PIN",
        "unpinned": "UNPIN",

        "transferred": "TRANSFER",

        "referenced": "REFERENCE",
        "cross-referenced": "CROSS_REFERENCE",
        "mentioned": "MENTION",

        "subscribed": "SUBSCRIBE",
        "unsubscribed": "UNSUBSCRIBE",

        "user_blocked": "USER_BLOCKED",
    }

    return mapping.get(event_type, event_type.upper())


def main():

    print("Loading CSV files...")

    issues = pd.read_csv(ISSUES_FILE)
    events = pd.read_csv(EVENTS_FILE)

    print(f"Loaded issues: {len(issues)}")
    print(f"Loaded events: {len(events)}")

    # Convert timestamps.
    issues["created_at"] = pd.to_datetime(
        issues["created_at"],
        utc=True,
        errors="coerce"
    )

    issues["closed_at"] = pd.to_datetime(
        issues["closed_at"],
        utc=True,
        errors="coerce"
    )

    events["created_at"] = pd.to_datetime(
        events["created_at"],
        utc=True,
        errors="coerce"
    )

    # Normalize event types.
    events["normalized_type"] = events["event_type"].apply(
        normalize_event_type
    )

    # Remove events without a valid timestamp.
    events = events.dropna(subset=["created_at"])

    # Group events by issue.
    grouped_events = {
        key: group.sort_values("created_at", kind="stable")
        for key, group in events.groupby(
            ["repository", "issue_number"]
        )
    }

    results = []

    print("Building issue lifecycle patterns...")

    for _, issue in issues.iterrows():

        repository = issue["repository"]
        issue_number = issue["issue_number"]

        created_at = issue["created_at"]
        closed_at = issue["closed_at"]

        key = (repository, issue_number)

        issue_events = grouped_events.get(key)

        if issue_events is None:
            normalized_events = []
        else:
            normalized_events = []

            for _, event in issue_events.iterrows():

                normalized_events.append({
                    "type": event["normalized_type"],
                    "date": event["created_at"],
                })

        # Determine the final closing timestamp.
        close_events = [
            event
            for event in normalized_events
            if event["type"] == "CLOSE"
        ]

        if close_events:
            final_closed_at = max(
                event["date"] for event in close_events
            )
        else:
            final_closed_at = closed_at

        # Keep only events before or at the final closure.
        if final_closed_at is not None and pd.notna(final_closed_at):

            normalized_events = [
                event
                for event in normalized_events
                if event["date"] <= final_closed_at
            ]

        # Build the lifecycle sequence.
        sequence = ["CREATE"]

        for event in normalized_events:

            # Add the final CLOSE separately at the end.
            # Earlier CLOSE events are preserved.
            if (
                final_closed_at is not None
                and pd.notna(final_closed_at)
                and event["type"] == "CLOSE"
                and event["date"] == final_closed_at
            ):
                continue

            sequence.append(event["type"])

        # Always place the final closure at the end.
        if final_closed_at is not None and pd.notna(final_closed_at):
            sequence.append("CLOSE")

        # Calculate issue lifetime.
        if (
            pd.notna(created_at)
            and final_closed_at is not None
            and pd.notna(final_closed_at)
        ):
            lifetime_hours = (
                final_closed_at - created_at
            ).total_seconds() / 3600
        else:
            lifetime_hours = None

        # Count lifecycle events only.
        lifecycle_event_types = [
            event["type"]
            for event in normalized_events
            if event["type"] in LIFECYCLE_EVENTS
        ]

        event_count = len(lifecycle_event_types)

        distinct_event_types = len(
            set(lifecycle_event_types)
        )

        reopen_count = lifecycle_event_types.count("REOPEN")

        # Handle missing issue types.
        issue_type = issue.get("issue_type", "Unknown")

        if pd.isna(issue_type) or str(issue_type).strip() == "":
            issue_type = "Unknown"

        # Store the result.
        results.append({

            "repository": repository,

            "issue_number": issue_number,

            "title": issue.get("title", ""),

            "issue_type": issue_type,

            "lifetime_hours": lifetime_hours,

            "event_count": event_count,

            "distinct_event_types": distinct_event_types,

            "reopen_count": reopen_count,

            "pattern": " -> ".join(sequence),

        })

    # Create output DataFrame.
    output = pd.DataFrame(results)

    # Save results.
    output.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8"
    )

    print("\nPattern generation completed.")

    print(f"Original issues: {len(issues)}")
    print(f"Generated patterns: {len(output)}")
    print(f"Output saved to: {OUTPUT_FILE}")

    print("\nMost common lifecycle patterns:")

    print(
        output["pattern"]
        .value_counts()
        .head(10)
        .to_string()
    )


if __name__ == "__main__":
    main()