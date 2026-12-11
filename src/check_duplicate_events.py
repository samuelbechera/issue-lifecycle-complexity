import csv
import os
import requests
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS_FILE = ROOT / "data" / "events.csv"

TOKEN = os.environ.get("GITHUB_TOKEN")

if not TOKEN:
    raise RuntimeError("GITHUB_TOKEN nie je nastavený v PowerShelli.")

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "Authorization": f"Bearer {TOKEN}",
})


def fingerprint(event):
    return (
        event.get("event_type", ""),
        event.get("created_at", ""),
        event.get("actor", ""),
        event.get("label", ""),
    )


def get_timeline(repository, issue_number):
    url = (
        f"https://api.github.com/repos/{repository}"
        f"/issues/{issue_number}/timeline"
    )

    params = {"per_page": 100}
    result = []

    while url:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()

        result.extend(response.json())

        url = response.links.get("next", {}).get("url")
        params = None

    return result


def main():
    with EVENTS_FILE.open("r", newline="", encoding="utf-8") as file:
        events = list(csv.DictReader(file))

    grouped = {}

    for event in events:
        key = (event["repository"], event["issue_number"])
        grouped.setdefault(key, []).append(event)

    suspicious = []

    for key, issue_events in grouped.items():
        counts = Counter(fingerprint(event) for event in issue_events)

        for fp, count in counts.items():
            if count > 1:
                suspicious.append((key, fp, count))

    print(f"Total events: {len(events)}")
    print(f"Duplicate groups: {len(suspicious)}")
    print("\nGITHUB API VERIFICATION\n")

    checked = set()

    for (repository, number), fp, local_count in suspicious:
        key = (repository, number)

        if key in checked:
            continue

        checked.add(key)

        print(f"\n{repository} #{number}")

        try:
            timeline = get_timeline(repository, number)
        except requests.RequestException as error:
            print(f"API error: {error}")
            continue

        api_groups = {}

        for event in timeline:
            api_fp = (
                event.get("event", ""),
                event.get("created_at", ""),
                (event.get("actor") or {}).get("login", ""),
                (event.get("label") or {}).get("name", ""),
            )

            api_groups.setdefault(api_fp, []).append(event)

        for duplicate_fp, count in [
            (item_fp, item_count)
            for (repo, issue), item_fp, item_count in suspicious
            if repo == repository and issue == number
        ]:
            matches = api_groups.get(duplicate_fp, [])

            print(f"  Event: {duplicate_fp[0]}")
            print(f"  Timestamp: {duplicate_fp[1]}")
            print(f"  Local count: {count}")
            print(f"  API matches: {len(matches)}")
            print(f"  API IDs: {[event.get('id') for event in matches]}")

            if len(matches) == 1:
                print("  Result: Possible duplicate in local CSV")
            elif len(matches) > 1:
                print("  Result: Multiple API events; compare IDs")
            else:
                print("  Result: No matching API event")

    print("\nVerification completed.")
    print("No CSV data was modified.")


if __name__ == "__main__":
    main()