import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS_FILE = ROOT / "data" / "events.csv"


def main():
    with EVENTS_FILE.open("r", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    counts = Counter(
        row.get("event_type", "UNKNOWN")
        for row in rows
    )

    print("=" * 60)
    print("EVENT TYPE DISTRIBUTION")
    print("=" * 60)
    print(f"Total event records: {len(rows)}")

    for event_type, count in counts.most_common():
        print(f"{event_type}: {count}")

    print("\nEvent types found:", len(counts))


if __name__ == "__main__":
    main()