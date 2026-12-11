
import csv
from pathlib import Path
from collections import Counter


ROOT = Path(__file__).resolve().parent.parent
ISSUES_FILE = ROOT / "data" / "issues.csv"


# Explicit labels used to identify issue types.
LABEL_MAPPING = {
    "bug": "Bug",
    "bug v2": "Bug",
    "type: bug": "Bug",
    "type: regression": "Bug",
    "regression": "Bug",

    "feature request": "Feature",
    "feature": "Feature",
    "type: feature": "Feature",

    "enhancement": "Enhancement",
    "type: enhancement": "Enhancement",

    "docs": "Documentation",
    "documentation": "Documentation",
    "type: documentation": "Documentation",

    "question": "Question",
    "question/not a bug": "Question",
}


def classify_issue(labels):
    """
    Classify an issue using its GitHub labels.

    Only explicit labels are used.
    Ambiguous or missing labels result in Unknown.
    """

    if not labels:
        return "Unknown"

    label_list = [
        label.strip().lower()
        for label in labels.split(",")
        if label.strip()
    ]

    detected_types = {
        LABEL_MAPPING[label]
        for label in label_list
        if label in LABEL_MAPPING
    }

    # No recognized type.
    if not detected_types:
        return "Unknown"

    # Conflicting labels: do not guess.
    if len(detected_types) > 1:
        return "Unknown"

    return detected_types.pop()


def main():

    print("=" * 60)
    print("ISSUE CLASSIFICATION")
    print("=" * 60)

    with ISSUES_FILE.open(
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        issues = list(reader)

    if not fieldnames or "labels" not in fieldnames:
        raise ValueError("The issues.csv file does not contain a labels column.")

    if "issue_type" not in fieldnames:
        raise ValueError("The issues.csv file does not contain an issue_type column.")

    print(f"Loaded issues: {len(issues)}")

    # Classify every issue.
    for issue in issues:
        issue["issue_type"] = classify_issue(
            issue.get("labels", "")
        )

    # Save updated CSV.
    with ISSUES_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(issues)

    # Display classification results.
    type_counts = Counter(
        issue["issue_type"]
        for issue in issues
    )

    print("\nClassification results:")

    for issue_type, count in type_counts.most_common():
        percentage = count / len(issues) * 100
        print(
            f"{issue_type}: {count} "
            f"({percentage:.1f}%)"
        )

    print("\nClassification completed.")
    print(f"Updated file: {ISSUES_FILE}")


if __name__ == "__main__":
    main()
