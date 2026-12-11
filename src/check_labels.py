
import csv
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES_FILE = ROOT / "data" / "issues.csv"

labels_by_repo = defaultdict(Counter)

with ISSUES_FILE.open("r", newline="", encoding="utf-8") as file:
    for issue in csv.DictReader(file):
        repository = issue["repository"]

        for label in issue.get("labels", "").split(","):
            label = label.strip()

            if label:
                labels_by_repo[repository][label] += 1

for repository, labels in sorted(labels_by_repo.items()):
    print(f"\n{'=' * 55}")
    print(f"{repository}")
    print(f"Unique labels: {len(labels)}")
    print("Most common labels:")

    if not labels:
        print("  No labels")
        continue

    for label, count in labels.most_common(20):
        print(f"  {label}: {count}")
