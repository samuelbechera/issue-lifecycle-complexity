import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "issue_patterns.csv"


def main():
    with FILE.open("r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if (
                row["repository"] == "pallets/flask"
                and row["issue_number"] == "5929"
            ):
                print("ISSUE: pallets/flask #5929")
                print("Lifetime hours:", row["lifetime_hours"])
                print("Event count:", row["event_count"])
                print("Reopen count:", row["reopen_count"])
                print("Pattern:", row["pattern"])
                return

    print("Issue not found.")


if __name__ == "__main__":
    main()