
import csv
import requests
from pathlib import Path

REPOSITORIES = [
    "facebook/react",
    "pallets/flask",
    "django/django",
    "pytest-dev/pytest",
    "pytest-dev/pluggy",
    "psf/requests",
    "pydantic/pydantic",
    "encode/httpx",
    "tiangolo/fastapi",
    "scikit-learn/scikit-learn",
]

API_URL = "https://api.github.com/repos/{}/issues"
PER_PAGE = 100
MAX_PAGES = 5

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
})

all_issues = {}

output_path = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "issues.csv"
)

for repository in REPOSITORIES:
    print(f"\nCollecting: {repository}")
    page = 1
    repository_count = 0

    while page <= MAX_PAGES:
        params = {
            "state": "closed",
            "per_page": PER_PAGE,
            "page": page,
        }

        try:
            response = session.get(
                API_URL.format(repository),
                params=params,
                timeout=30,
            )
            response.raise_for_status()
        except requests.RequestException as error:
            print(f"Error collecting {repository}: {error}")
            break

        page_data = response.json()

        if not page_data:
            break

        page_issues = [
            issue for issue in page_data
            if "pull_request" not in issue
        ]

        for issue in page_issues:
            key = (repository, issue["number"])

            issue_type = issue.get("type")
            if isinstance(issue_type, dict):
                issue_type = issue_type.get("name", "")
            elif issue_type is None:
                issue_type = ""

            all_issues[key] = {
                "repository": repository,
                "issue_number": issue["number"],
                "title": issue["title"],
                "issue_type": issue_type,
                "created_at": issue["created_at"],
                "closed_at": issue["closed_at"],
                "comments": issue["comments"],
                "labels": ", ".join(
                    label["name"] for label in issue["labels"]
                ),
            }

        repository_count += len(page_issues)
        print(f"  Page {page}: {len(page_issues)} issues")

        if len(page_data) < PER_PAGE:
            break

        page += 1

    print(f"  Total collected: {repository_count}")

output_path.parent.mkdir(parents=True, exist_ok=True)

with output_path.open("w", newline="", encoding="utf-8") as csvfile:
    fieldnames = [
        "repository",
        "issue_number",
        "title",
        "issue_type",
        "created_at",
        "closed_at",
        "comments",
        "labels",
    ]

    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(all_issues.values())

print(f"\nRepositories: {len(REPOSITORIES)}")
print(f"Unique issues collected: {len(all_issues)}")
print(f"Saved to: {output_path}")
