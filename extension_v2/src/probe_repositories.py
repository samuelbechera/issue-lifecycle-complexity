"""
Feasibility probe for the repository selection of extension_v2.

What it does (small, rate-limit-aware, no bulk collection):
  1. Repository metadata for every candidate (Search repositories API,
     several repositories per query).
  2. Per candidate, four Search issues queries for the cohort window
     (issues created 2024-01-01..2024-12-31): all issues, closed issues
     (with one page of up to 100 items as a feasibility sample),
     reason:completed and reason:"not planned".
  3. One timeline request per candidate (for the earliest sampled issue)
     to check criterion K6.
  4. A size frame per language (Search repositories, stars >= 10000).

Privacy: only aggregated numbers are written. No logins, bodies, titles
or comment texts are stored. The optional GITHUB_TOKEN is read from the
environment and never written anywhere.

Outputs (extension_v2/data/feasibility/):
  repository_probe_<date>.csv     one row per candidate
  language_frame_<date>.csv       repositories per language (name, stars)
  probe_log_<date>.json           every request: endpoint, query, status,
                                  total_count, incomplete_results, time

Does not read or write anything outside extension_v2/.
"""

import csv
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "feasibility"
DATE = datetime.now(timezone.utc).strftime("%Y-%m-%d")

COHORT = "2024-01-01..2024-12-31"
ACTIVITY_CUTOFF = "2026-05-12"

CANDIDATES = {
    # Original seven repositories (comparison group A)
    "encode/httpx": ("Python", "original"),
    "facebook/react": ("JavaScript/TypeScript", "original"),
    "pallets/flask": ("Python", "original"),
    "psf/requests": ("Python", "original"),
    "pydantic/pydantic": ("Python", "original"),
    "pytest-dev/pluggy": ("Python", "original"),
    "pytest-dev/pytest": ("Python", "original"),
    # New candidates
    "pandas-dev/pandas": ("Python", "candidate"),
    "numpy/numpy": ("Python", "candidate"),
    "python/mypy": ("Python", "candidate"),
    "psf/black": ("Python", "candidate"),
    "microsoft/TypeScript": ("JavaScript/TypeScript", "candidate"),
    "vuejs/core": ("JavaScript/TypeScript", "candidate"),
    "angular/angular": ("JavaScript/TypeScript", "candidate"),
    "vitejs/vite": ("JavaScript/TypeScript", "candidate"),
    "prettier/prettier": ("JavaScript/TypeScript", "candidate"),
    "spring-projects/spring-boot": ("Java", "candidate"),
    "elastic/elasticsearch": ("Java", "candidate"),
    "google/guava": ("Java", "candidate"),
    "junit-team/junit5": ("Java", "candidate"),
    "apache/kafka": ("Java", "candidate"),
    "fmtlib/fmt": ("C++", "candidate"),
    "catchorg/Catch2": ("C++", "candidate"),
    "nlohmann/json": ("C++", "candidate"),
    "google/googletest": ("C++", "candidate"),
    "ocornut/imgui": ("C++", "candidate"),
    "golang/go": ("Go", "candidate"),
    "gin-gonic/gin": ("Go", "candidate"),
    "prometheus/prometheus": ("Go", "candidate"),
    "spf13/cobra": ("Go", "candidate"),
    "caddyserver/caddy": ("Go", "candidate"),
    "tokio-rs/tokio": ("Rust", "candidate"),
    "rust-lang/rust": ("Rust", "candidate"),
    "serde-rs/serde": ("Rust", "candidate"),
    "clap-rs/clap": ("Rust", "candidate"),
    "BurntSushi/ripgrep": ("Rust", "candidate"),
}

FRAME_LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "C++", "Go", "Rust"]

TITLE_PREFIX = re.compile(
    r"^\s*\[?\s*(bug|feature|feature request|docs?|documentation|question|"
    r"enhancement|regression|proposal|rfc)\s*\]?\s*[:\]]",
    re.IGNORECASE,
)

session = requests.Session()
session.headers.update({
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "msr-feasibility-probe",
})
TOKEN = os.environ.get("GITHUB_TOKEN")
if TOKEN:
    session.headers["Authorization"] = f"Bearer {TOKEN}"

SEARCH_DELAY = 2.5 if TOKEN else 7.0   # 30/min vs 10/min search limit
log = []


def get(url, params=None, kind="core"):
    for attempt in range(1, 7):
        started = datetime.now(timezone.utc).isoformat()
        try:
            r = session.get(url, params=params, timeout=30)
        except requests.RequestException as error:
            wait = min(10 * 2 ** attempt, 300)
            log.append({"time": started, "kind": kind, "url": url, "params": params,
                        "status": None, "error": type(error).__name__})
            print(f"  network error {type(error).__name__}; waiting {wait}s", flush=True)
            time.sleep(wait)
            continue
        entry = {"time": started, "kind": kind, "url": url,
                 "params": params, "status": r.status_code}
        if r.status_code == 200:
            body = r.json()
            if isinstance(body, dict):
                entry["total_count"] = body.get("total_count")
                entry["incomplete_results"] = body.get("incomplete_results")
            log.append(entry)
            if kind == "search":
                time.sleep(SEARCH_DELAY)
            return r.status_code, body, r
        log.append(entry)
        if r.status_code in (403, 429):
            remaining = r.headers.get("x-ratelimit-remaining")
            reset = r.headers.get("x-ratelimit-reset")
            retry = r.headers.get("retry-after")
            if retry:
                wait = int(retry) + 1
            elif remaining == "0" and reset:
                wait = max(int(reset) - int(time.time()) + 5, 5)
            else:
                wait = 60 * attempt
            print(f"  rate limited ({r.status_code}); waiting {wait}s", flush=True)
            time.sleep(wait)
            continue
        if r.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        return r.status_code, None, r
    return None, None, None


def search_issues(q, per_page=1, sort=None):
    params = {"q": q, "per_page": per_page}
    if sort:
        params.update({"sort": sort, "order": "asc"})
    return get("https://api.github.com/search/issues", params, kind="search")


def repo_metadata(names):
    meta = {}
    batch = []
    for name in names:
        candidate = batch + [name]
        if len(" ".join(f"repo:{n}" for n in candidate)) > 230:
            meta.update(_meta_query(batch))
            batch = [name]
        else:
            batch = candidate
    if batch:
        meta.update(_meta_query(batch))
    return meta


def _meta_query(batch):
    q = " ".join(f"repo:{n}" for n in batch)
    status, body, _ = get("https://api.github.com/search/repositories",
                          {"q": q, "per_page": 100}, kind="search")
    out = {}
    for item in (body or {}).get("items", []):
        out[item["full_name"].lower()] = item
    return out


def main():
    global CANDIDATES, DATE
    OUT.mkdir(parents=True, exist_ok=True)
    # Supplement mode: `probe_repositories.py old/name=new/name ...` re-probes
    # renamed repositories under their current name (Search API does not
    # follow renames). Output files get the suffix "_supplement".
    # Additional frame candidates: `owner/name=Stratum` (right side has no "/").
    renames = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    if renames:
        supplement = {}
        for left, right in renames.items():
            if "/" in right:      # rename of an existing candidate
                stratum, group = CANDIDATES[left]
                supplement[right] = (stratum, group + f" (renamed from {left})")
            else:                 # new candidate from the language frame
                supplement[left] = (right, "frame_candidate")
        CANDIDATES = supplement
        DATE = DATE + "_supplement"
    names = list(CANDIDATES)
    print(f"Token: {'yes' if TOKEN else 'no'}; candidates: {len(names)}", flush=True)

    meta = repo_metadata(names)
    rows = []

    for i, name in enumerate(names, 1):
        stratum, group = CANDIDATES[name]
        print(f"[{i}/{len(names)}] {name}", flush=True)
        m = meta.get(name.lower(), {})
        row = {
            "repository": name,
            "full_name_api": m.get("full_name", ""),
            "group": group,
            "target_stratum": stratum,
            "api_language": m.get("language", ""),
            "stars": m.get("stargazers_count", ""),
            "archived": m.get("archived", ""),
            "fork": m.get("fork", ""),
            "has_issues": m.get("has_issues", ""),
            "pushed_at": m.get("pushed_at", ""),
            "license": (m.get("license") or {}).get("spdx_id", ""),
            "open_issues_and_prs": m.get("open_issues_count", ""),
        }
        base = f"repo:{name} is:issue created:{COHORT}"

        _, all_body, _ = search_issues(base)
        row["cohort_issues_all"] = (all_body or {}).get("total_count", "")

        _, closed_body, _ = search_issues(base + " is:closed", per_page=100, sort="created")
        closed_body = closed_body or {}
        row["cohort_issues_closed"] = closed_body.get("total_count", "")
        row["closed_incomplete_results"] = closed_body.get("incomplete_results", "")

        _, comp_body, _ = search_issues(base + " reason:completed")
        row["cohort_reason_completed"] = (comp_body or {}).get("total_count", "")
        _, np_body, _ = search_issues(base + ' reason:"not planned"')
        row["cohort_reason_not_planned"] = (np_body or {}).get("total_count", "")

        items = closed_body.get("items", [])
        n = len(items)
        row["sample_n"] = n
        if n:
            sr = Counter(str(it.get("state_reason")) for it in items)
            row["sample_state_reason"] = json.dumps(dict(sr), sort_keys=True)
            row["sample_type_key_present"] = sum("type" in it for it in items)
            row["sample_type_nonnull"] = sum(bool(it.get("type")) for it in items)
            row["sample_type_names"] = json.dumps(dict(Counter(
                (it.get("type") or {}).get("name") for it in items if it.get("type"))),
                sort_keys=True)
            row["sample_with_labels"] = sum(bool(it.get("labels")) for it in items)
            row["sample_title_prefix"] = sum(bool(TITLE_PREFIX.match(it.get("title") or "")) for it in items)
            row["sample_reporter_bot"] = sum((it.get("user") or {}).get("type") == "Bot" for it in items)
            row["sample_median_comments"] = sorted(it.get("comments", 0) for it in items)[n // 2]
            row["sample_body_present"] = sum(bool(it.get("body")) for it in items)

            first = items[0]["number"]
            status, tl, resp = get(
                f"https://api.github.com/repos/{name}/issues/{first}/timeline",
                {"per_page": 100})
            row["timeline_status"] = status
            if isinstance(tl, list):
                row["timeline_events_first_page"] = len(tl)
                row["timeline_event_types"] = json.dumps(dict(Counter(e.get("event") for e in tl)), sort_keys=True)
                closed = [e for e in tl if e.get("event") == "closed"]
                row["timeline_closed_has_state_reason_key"] = any("state_reason" in e for e in closed) if closed else ""
                row["timeline_has_next_page"] = "next" in resp.links
        rows.append(row)
        write_rows(rows)   # incremental: a crash keeps finished repositories
        write_log()

    frame_rows = []
    for lang in ([] if renames else FRAME_LANGUAGES):
        q = f'language:"{lang}" stars:>=10000 archived:false fork:false'
        _, body, _ = get("https://api.github.com/search/repositories",
                         {"q": q, "per_page": 100, "sort": "stars", "order": "desc"}, kind="search")
        body = body or {}
        for rank, item in enumerate(body.get("items", []), 1):
            frame_rows.append({"language": lang, "frame_total_count": body.get("total_count"),
                               "rank": rank, "repository": item["full_name"],
                               "stars": item["stargazers_count"], "has_issues": item["has_issues"],
                               "pushed_at": item["pushed_at"]})
    if frame_rows:
        with (OUT / f"language_frame_{DATE}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(frame_rows[0]))
            w.writeheader()
            w.writerows(frame_rows)

    write_log()
    print("done", flush=True)


def write_rows(rows):
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with (OUT / f"repository_probe_{DATE}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def write_log():
    with (OUT / f"probe_log_{DATE}.json").open("w", encoding="utf-8") as f:
        json.dump({"cohort": COHORT, "activity_cutoff": ACTIVITY_CUTOFF,
                   "authenticated": bool(TOKEN), "requests": log}, f, indent=1)


if __name__ == "__main__":
    sys.exit(main())
