
import csv
import os
import time
import requests
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "data" / "issues.csv"
OUTPUT_FILE = ROOT / "data" / "events.csv"

MAX_RETRIES = 4
REQUEST_DELAY = 1.0

token = os.environ.get("GITHUB_TOKEN")

if not token:
    raise RuntimeError(
        "GITHUB_TOKEN nie je nastavený. Nastav ho v termináli."
    )

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "Authorization": f"Bearer {token}",
})

with INPUT_FILE.open("r", newline="", encoding="utf-8") as file:
    issues = list(csv.DictReader(file))

fieldnames = [
    "repository",
    "issue_number",
    "event_type",
    "created_at",
    "actor",
    "label",
]

events_by_issue = {}

# Preserve timelines already collected for the same repository and issue.
if OUTPUT_FILE.exists():
    with OUTPUT_FILE.open("r", newline="", encoding="utf-8") as file:
        for event in csv.DictReader(file):
            key = (event["repository"], event["issue_number"])
            events_by_issue.setdefault(key, []).append(event)

failed_issues = []

for index, issue in enumerate(issues, start=1):
    repository = issue["repository"]
    issue_number = issue["issue_number"]
    key = (repository, issue_number)

    if key in events_by_issue:
        continue

    url = (
        f"https://api.github.com/repos/{repository}"
        f"/issues/{issue_number}/timeline"
    )

    print(
        f"[{index}/{len(issues)}] "
        f"{repository} issue #{issue_number}"
    )

    success = False

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = session.get(
                url,
                params={"per_page": 100},
                timeout=30,
            )

            if response.status_code == 200:
                timeline = response.json()

                events_by_issue[key] = [
                    {
                        "repository": repository,
                        "issue_number": issue_number,
                        "event_type": event.get("event", "unknown"),
                        "created_at": event.get("created_at", ""),
                        "actor": (event.get("actor") or {}).get("login", ""),
                        "label": (event.get("label") or {}).get("name", ""),
                    }
                    for event in timeline
                ]

                success = True
                break

            if response.status_code in (403, 429):
                remaining = response.headers.get("X-RateLimit-Remaining")
                reset = response.headers.get("X-RateLimit-Reset")

                if remaining == "0" and reset:
                    wait_seconds = max(
                        int(reset) - int(time.time()) + 5, 5
                    )
                else:
                    retry_after = response.headers.get("Retry-After")
                    wait_seconds = int(retry_after) if retry_after else 60

                print(f"Rate limit/access restriction; waiting {wait_seconds}s.")
                time.sleep(wait_seconds)
                continue

            if response.status_code >= 500:
                wait_seconds = 2 ** attempt
                print(f"Server error; retrying in {wait_seconds}s.")
                time.sleep(wait_seconds)
                continue

            print(f"HTTP {response.status_code}: {response.text[:200]}")
            break

        except requests.RequestException as error:
            wait_seconds = 2 ** attempt
            print(f"Request error: {error}; waiting {wait_seconds}s.")
            time.sleep(wait_seconds)

    if not success:
        failed_issues.append(key)
    else:
        # Save progress after each successful timeline.
        with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()

            for collected_events in events_by_issue.values():
                writer.writerows(collected_events)

    time.sleep(REQUEST_DELAY)

# Ensure the output file exists and contains all preserved events.
with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()

    for collected_events in events_by_issue.values():
        writer.writerows(collected_events)

print(f"\nIssues in input: {len(issues)}")
print(f"Issues with timelines: {len(events_by_issue)}")
print(f"Failed issues in this run: {len(failed_issues)}")
print(f"Total events: {sum(len(v) for v in events_by_issue.values())}")
print(f"Saved to: {OUTPUT_FILE}")

if failed_issues:
    print("Failed issues:")
    for repository, issue_number in failed_issues:
        print(f"  {repository} #{issue_number}")
