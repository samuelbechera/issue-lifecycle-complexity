"""
Stage 2 of the v2 collector: timeline events of the sampled issues.

Reads the samples written by collect_issues_v2.py and downloads
GET /repos/{r}/issues/{n}/timeline for every sampled issue whose issue object
was retrieved, following Link rel=next until the last page (per_page=100).

One JSON Lines record per issue (all pages together) is appended to
extension_v2/data/raw/<dataset>/timelines/<repo>.jsonl. Events are
minimised: no comment bodies, no rename titles, no commit messages, accounts
pseudonymised. The script resumes: issues with a stored timeline are skipped.

Usage:
  python extension_v2/src/collect_events_v2.py --pilot
  python extension_v2/src/collect_events_v2.py --repos owner/name ... --approved-full-collection
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402
from collect_issues_v2 import parse_args  # same CLI  # noqa: E402

SCRIPT = "collect_events_v2.py"


def fetch_timelines(client, pz, cfg, full_name: str, root: Path) -> dict:
    s = c.slug(full_name)
    sample_path = root / "samples" / f"{s}.json"
    if not sample_path.exists():
        raise c.RequestFailed(None, full_name, "no sample found - run collect_issues_v2.py first")
    sample = json.loads(sample_path.read_text(encoding="utf-8"))
    issues = {r["number"]: r for r in c.jsonl_read(root / "issues" / f"{s}.jsonl")}
    out_path = root / "timelines" / f"{s}.jsonl"
    done = {r["number"] for r in c.jsonl_read(out_path) if r.get("status") in (200, 404, 410)}
    counts = {"already": len(done), "fetched": 0, "skipped_no_issue": 0, "unavailable": 0,
              "events": 0, "multi_page": 0}
    api_name = sample["full_name"]
    todo = [n for n in sample["numbers"] if n not in done]
    for i, n in enumerate(todo, 1):
        issue_rec = issues.get(n)
        if issue_rec is None or issue_rec.get("status") != 200:
            counts["skipped_no_issue"] += 1
            continue
        started = c.utc_now()
        events, pages, status = [], 0, 200
        try:
            for page, body, resp in c_paginate(client, f"/repos/{api_name}/issues/{n}/timeline",
                                                {"per_page": cfg["per_page"]}):
                pages = page
                if page == 1 and resp is not None and resp.status_code in (404, 410):
                    status = resp.status_code
                    break
                events.extend(c.minimize_event(e, pz) for e in body)
        except c.RequestFailed as error:
            print(f"  FAILED #{n}: {error}", flush=True)
            continue  # not stored -> retried on the next run
        rec = {"number": n, "repository_id": sample["repository_id"], "full_name": api_name,
               "run_id": client.run_id, "collected_at_start": started, "collected_at": c.utc_now(),
               "status": status, "pages": pages, "n_events": len(events), "events": events}
        c.jsonl_append(out_path, rec)
        if status == 200:
            counts["fetched"] += 1
            counts["events"] += len(events)
            counts["multi_page"] += pages > 1
        else:
            counts["unavailable"] += 1
        if i % 25 == 0 or i == len(todo):
            print(f"  timelines {len(done) + i}/{len(sample['numbers'])}", flush=True)
    return counts


def c_paginate(client, path, params):
    """Like GitHubClient.paginate, but a 404/410 on the first page is returned."""
    url, page_params, page = path, dict(params), 1
    while url:
        status, body, resp = client.get(url, page_params, allow_status=(404, 410))
        yield page, body, resp
        if status != 200:
            return
        url = resp.links.get("next", {}).get("url")
        page_params, page = None, page + 1


def main(argv=None):
    args = parse_args(argv)
    if not args.pilot and not args.approved_full_collection:
        sys.exit("Non-pilot collection needs --approved-full-collection (author approval).")
    dataset = args.dataset or ("pilot" if args.pilot else "full")
    c.require_originals_unchanged()
    cfg = c.load_config()
    repos = c.select_repositories(args.repos, args.pilot, args.allow_pending)
    root = c.raw_dir(dataset)
    run = c.new_run(SCRIPT, dataset, vars(args))
    run_path = root / "runs" / f"{run['run_id']}.json"
    client = c.GitHubClient(cfg, run["run_id"], root / "request_log" / f"{run['run_id']}.jsonl",
                            api_base=args.api_base)
    pz = c.Pseudonymizer(cfg)
    run["pseudonym_key_fingerprint"] = pz.key_fingerprint
    run["repositories"] = {}
    c.json_write(run_path, run)
    print(f"run {run['run_id']} dataset={dataset} repositories={len(repos)}", flush=True)
    failures = []
    for r in repos:
        print(f"\n== {r['full_name']}", flush=True)
        try:
            result = fetch_timelines(client, pz, cfg, r["full_name"], root)
            result["status"] = "ok"
        except c.RequestFailed as error:
            msg = str(error).replace(client._token, "***")
            print(f"  FAILED: {msg}", flush=True)
            result = {"status": "failed", "error": msg}
            failures.append(r["full_name"])
        run["repositories"][r["full_name"]] = result
        run["stats"] = client.stats
        c.json_write(run_path, run)
    run["finished_at"] = c.utc_now()
    run["stats"] = client.stats
    run["failed_repositories"] = failures
    c.json_write(run_path, run)
    c.require_originals_unchanged()
    print(f"\nfinished run {run['run_id']}; requests={client.stats['requests']}; failed={failures}")
    if failures:
        sys.exit(3)


if __name__ == "__main__":
    main()
