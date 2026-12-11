import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "issue_patterns.csv"


def main():
    with FILE.open("r", newline="", encoding="utf-8") as file:
        issues = list(csv.DictReader(file))

    reopened_issues = [
        issue for issue in issues
        if int(issue["reopen_count"]) > 0
    ]

    print(f"Issues with reopened events: {len(reopened_issues)}\n")

    for issue in reopened_issues:
        print(
            f'{issue["repository"]} #{issue["issue_number"]} '
            f'| reopen_count={issue["reopen_count"]}'
        )
        print(f'Lifetime: {issue["lifetime_hours"]} hours')
        print(f'Event count: {issue["event_count"]}')
        print(f'Pattern: {issue["pattern"]}\n')


if __name__ == "__main__":
    main()