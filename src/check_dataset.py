
import csv
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES_FILE = ROOT / "data" / "issues.csv"
PATTERNS_FILE = ROOT / "data" / "issue_patterns.csv"


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


issues = read_csv(ISSUES_FILE)
patterns = read_csv(PATTERNS_FILE)

issues_by_repo = Counter(row["repository"] for row in issues)
types_by_repo = defaultdict(Counter)
patterns_by_repo = defaultdict(list)

for row in issues:
    issue_type = (row.get("issue_type") or "").strip() or "Unknown"
    types_by_repo[row["repository"]][issue_type] += 1

for row in patterns:
    patterns_by_repo[row["repository"]].append(row)

print("=" * 65)
print("DATASET DISTRIBUTION BY REPOSITORY")
print("=" * 65)

for repository, count in issues_by_repo.most_common():
    print(f"\n{repository}: {count} issues")
    print(f"Types: {dict(types_by_repo[repository])}")

print("\n" + "=" * 65)
print("ISSUE TYPE COVERAGE")
print("=" * 65)

known_types = sum(
    count for issue_type, count in Counter(
        (row.get("issue_type") or "").strip() or "Unknown"
        for row in issues
    ).items()
    if issue_type != "Unknown"
)

print(f"Total issues: {len(issues)}")
print(f"Known types: {known_types}")
print(f"Unknown types: {len(issues) - known_types}")
print(f"Pattern records: {len(patterns)}")

issue_keys = {
    (row["repository"], row["issue_number"])
    for row in issues
}
pattern_keys = {
    (row["repository"], row["issue_number"])
    for row in patterns
}

print(f"Issues missing patterns: {len(issue_keys - pattern_keys)}")
print(f"Patterns without matching issues: {len(pattern_keys - issue_keys)}")
