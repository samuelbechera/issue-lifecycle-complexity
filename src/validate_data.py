import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ISSUES_FILE = ROOT / "data" / "issues.csv"
PATTERNS_FILE = ROOT / "data" / "issue_patterns.csv"


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def main():
    issues = read_csv(ISSUES_FILE)
    patterns = read_csv(PATTERNS_FILE)

    print("=" * 60)
    print("DATA VALIDATION")
    print("=" * 60)

    print(f"Original issues: {len(issues)}")
    print(f"Pattern records: {len(patterns)}")

    issue_keys = [
        (row["repository"], row["issue_number"])
        for row in issues
    ]

    pattern_keys = [
        (row["repository"], row["issue_number"])
        for row in patterns
    ]

    issue_duplicates = [
        key for key, count in Counter(issue_keys).items()
        if count > 1
    ]

    pattern_duplicates = [
        key for key, count in Counter(pattern_keys).items()
        if count > 1
    ]

    print(f"Duplicate issues: {len(issue_duplicates)}")
    print(f"Duplicate pattern records: {len(pattern_duplicates)}")

    issue_key_set = set(issue_keys)
    pattern_key_set = set(pattern_keys)

    missing_patterns = issue_key_set - pattern_key_set
    unexpected_patterns = pattern_key_set - issue_key_set

    print(f"Issues without patterns: {len(missing_patterns)}")
    print(f"Patterns without source issues: {len(unexpected_patterns)}")

    invalid_lifetimes = 0
    missing_lifetimes = 0
    invalid_patterns = 0

    for row in patterns:
        lifetime = row.get("lifetime_hours", "")
        pattern = row.get("pattern", "")

        if not lifetime:
            missing_lifetimes += 1
        else:
            try:
                if float(lifetime) < 0:
                    invalid_lifetimes += 1
            except ValueError:
                invalid_lifetimes += 1

        if not pattern or not pattern.startswith("CREATE"):
            invalid_patterns += 1

    print(f"Missing lifetimes: {missing_lifetimes}")
    print(f"Invalid lifetimes: {invalid_lifetimes}")
    print(f"Invalid lifecycle patterns: {invalid_patterns}")

    type_counts = Counter(
        row.get("issue_type", "Unknown")
        for row in patterns
    )

    print("\nIssue type counts:")
    for issue_type, count in type_counts.most_common():
        print(f"{issue_type}: {count}")

    print("\nValidation completed.")


if __name__ == "__main__":
    main()