
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "issue_patterns.csv"

with DATA_FILE.open("r", newline="", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

valid_rows = [
    row for row in rows
    if row.get("lifetime_hours")
]

valid_rows.sort(
    key=lambda row: float(row["lifetime_hours"]),
    reverse=True,
)

print(f"Total issues: {len(rows)}")
print(f"Issues with lifetime: {len(valid_rows)}")
print("\n20 issues with the longest lifetime:\n")

for row in valid_rows[:20]:
    days = float(row["lifetime_hours"]) / 24

    print(
        f"{row['repository']} #{row['issue_number']} | "
        f"type={row['issue_type']} | "
        f"lifetime={days:.1f} days | "
        f"events={row['event_count']}"
    )

