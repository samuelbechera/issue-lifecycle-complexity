import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ISSUES_FILE = ROOT / "data" / "issues.csv"
EVENTS_FILE = ROOT / "data" / "events.csv"


def parse_date(value):
    if not value:
        return None

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main():
    with ISSUES_FILE.open("r", newline="", encoding="utf-8") as file:
        issues = list(csv.DictReader(file))

    with EVENTS_FILE.open("r", newline="", encoding="utf-8") as file:
        events = list(csv.DictReader(file))

    events_by_issue = defaultdict(list)

    for event in events:
        key = (event["repository"], event["issue_number"])
        events_by_issue[key].append(event)

    checked = 0
    small_differences = 0
    large_differences = 0

    print("DIFFERENCES GREATER THAN 60 SECONDS\n")

    for issue in issues:
        key = (issue["repository"], issue["issue_number"])
        closed_at = parse_date(issue.get("closed_at"))

        if closed_at is None:
            continue

        close_events = [
            parse_date(event["created_at"])
            for event in events_by_issue[key]
            if event["event_type"] == "closed"
        ]

        close_events = [date for date in close_events if date]

        if not close_events:
            continue

        checked += 1
        last_close = max(close_events)

        difference = abs((last_close - closed_at).total_seconds())

        if difference <= 60:
            if difference > 0:
                small_differences += 1
            continue

        large_differences += 1

        print(
            f"{key[0]} #{key[1]} | "
            f"difference={difference:.0f} seconds"
        )
        print(f"  issues.csv: {closed_at}")
        print(f"  events.csv: {last_close}")

    print("\n" + "=" * 45)
    print(f"Issues checked: {checked}")
    print(f"Small differences (up to 60s): {small_differences}")
    print(f"Large differences (over 60s): {large_differences}")
    print("=" * 45)


if __name__ == "__main__":
    main()