"""
Second pass of the collector (added 2026-11): `cross-referenced` timeline events.

The timelines collected on 2026-11-12/13 contain no `cross-referenced` events, although the public API
returns them (results/crossref_check/). This script downloads the timelines of the same 5 682 issues
again and keeps ONLY the `cross-referenced` entries (minimised and pseudonymised exactly like the first
pass, see v2_common.minimize_event). All other events stay as they were collected; the analysis later
uses only cross-references created before the original timeline collection of each issue.

Two modes:
  --test     fetches 5 issues for which the unauthenticated check found cross-references and prints
             whether the token returns them. Writes nothing. Run this first.
  --approved-full-collection
             all issues of data/processed/full/issues_v2.csv; resumes after an interruption.

Output (full mode): extension_v2/data/raw/full/crossrefs/<owner>__<repo>.jsonl, one record per issue,
plus a run manifest in data/raw/full/runs/ and a request log in data/raw/full/request_log/.

Usage (project root, PowerShell, GITHUB_TOKEN set in the current terminal only):
  .\\.venv\\Scripts\\python.exe -X utf8 extension_v2\\src\\collect_crossrefs_v2.py --test
  .\\.venv\\Scripts\\python.exe -X utf8 extension_v2\\src\\collect_crossrefs_v2.py --approved-full-collection
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402

SCRIPT = "collect_crossrefs_v2.py"
EVENT = "cross-referenced"


def issues_to_fetch():
    path = c.processed_dir("full") / "issues_v2.csv"
    with path.open(encoding="utf-8", newline="") as f:
        return [(r["full_name"], int(r["number"]), int(r["repository_id"])) for r in csv.DictReader(f)]


def test_issues():
    path = c.EXT_ROOT / "results" / "crossref_check" / "crossref_sample.csv"
    with path.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if int(r["live_crossrefs_before_close"]) > 0]
    return [(r["full_name"], int(r["number"]), int(r["live_crossrefs_total"])) for r in rows[:5]]


def fetch(client, full_name, number):
    """All timeline pages of one issue; returns (status, pages, n_events_total, cross-reference entries)."""
    url, params, page, total, keep = f"/repos/{full_name}/issues/{number}/timeline", {"per_page": 100}, 0, 0, []
    while url:
        status, body, resp = client.get(url, params, allow_status=(404, 410))
        page += 1
        if status != 200:
            return status, page, total, keep
        total += len(body)
        keep += [e for e in body if e.get("event") == EVENT]
        url = resp.links.get("next", {}).get("url")
        params = None
    return 200, page, total, keep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="5 issues, prints the result, writes nothing")
    ap.add_argument("--approved-full-collection", action="store_true")
    args = ap.parse_args(argv)
    if not (args.test or args.approved_full_collection):
        sys.exit("Choose --test (first) or --approved-full-collection.")
    cfg = c.load_config()

    if args.test:
        log = c.EXT_ROOT / "data" / "raw" / "full" / "request_log" / "crossref_test.jsonl"
        client = c.GitHubClient(cfg, "crossref_test", log)
        print("issue                                 cross-references: token / without token (2026-11-25)")
        ok = 0
        for full_name, number, expected in test_issues():
            status, _, _, keep = fetch(client, full_name, number)
            print(f"  {full_name}#{number:<8} HTTP {status}: {len(keep):>3} / {expected}")
            ok += len(keep) > 0
        print()
        if ok == 0:
            print("RESULT: the token returns NO cross-references. Do not run the full collection with this token;")
            print("        try a classic personal access token without any scopes.")
            sys.exit(1)
        print(f"RESULT: cross-references returned for {ok} of 5 issues. The full collection can be started.")
        return

    c.require_originals_unchanged()
    root = c.raw_dir("full")
    run = c.new_run(SCRIPT, "full", vars(args))
    run_path = root / "runs" / f"{run['run_id']}.json"
    client = c.GitHubClient(cfg, run["run_id"], root / "request_log" / f"{run['run_id']}.jsonl")
    pz = c.Pseudonymizer(cfg)
    run["pseudonym_key_fingerprint"] = pz.key_fingerprint
    c.json_write(run_path, run)
    todo = issues_to_fetch()
    out_dir = root / "crossrefs"
    done = set()
    for p in out_dir.glob("*.jsonl") if out_dir.exists() else []:
        done |= {(r["full_name"], r["number"]) for r in c.jsonl_read(p) if r.get("status") in (200, 404, 410)}
    print(f"run {run['run_id']}: {len(todo)} issues, {len(done)} already done", flush=True)
    counts = {"fetched": 0, "crossrefs": 0, "issues_with_crossrefs": 0, "failed": 0}
    for i, (full_name, number, repo_id) in enumerate(todo, 1):
        if (full_name, number) in done:
            continue
        started = c.utc_now()
        try:
            status, pages, total, keep = fetch(client, full_name, number)
        except c.RequestFailed as error:
            print(f"  FAILED {full_name}#{number}: {str(error).replace(client._token, '***')}", flush=True)
            counts["failed"] += 1
            continue                                   # not stored -> retried on the next run
        events = [c.minimize_event(e, pz) for e in keep]
        c.jsonl_append(out_dir / f"{c.slug(full_name)}.jsonl",
                       {"number": number, "repository_id": repo_id, "full_name": full_name, "run_id": run["run_id"],
                        "collected_at_start": started, "collected_at": c.utc_now(), "status": status, "pages": pages,
                        "n_timeline_events": total, "n_events": len(events), "events": events})
        counts["fetched"] += 1
        counts["crossrefs"] += len(events)
        counts["issues_with_crossrefs"] += bool(events)
        if i % 100 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)}  cross-references so far: {counts['crossrefs']}", flush=True)
            run["progress"] = counts; run["stats"] = client.stats; c.json_write(run_path, run)
    run.update({"finished_at": c.utc_now(), "progress": counts, "stats": client.stats})
    c.json_write(run_path, run)
    c.require_originals_unchanged()
    print(f"\nfinished: {counts}")
    if counts["failed"]:
        print("Some issues failed; run the same command again to retry them.")
        sys.exit(3)


if __name__ == "__main__":
    main()
