"""
Stage 1 of the v2 collector: repositories, cohort frame, random sample, issues.

For every selected repository:
  1. repository metadata (GET /repos/{r}, follows renames) and languages,
  2. the cohort frame: every issue (not PR) created in the cohort window,
     enumerated with the Search API in monthly slices (split further when a
     slice exceeds the 1 000-result search limit),
  3. a reproducible simple random sample of at most N issues
     (random.Random("<seed>:<repository_id>")),
  4. the issue records of the sampled issues, taken from the Search items
     (decision A-P1, 2026-11-12: no separate per-issue detail request).
     `closed_by` is not part of Search items; it is derived from the timeline
     by build_processed_v2.py.

All outputs are minimised (no bodies, no human logins) and written under
extension_v2/data/raw/<dataset>/. The script resumes: repositories whose
sample and issue records are complete are skipped; otherwise the cohort is
enumerated again and the sample is verified against the stored frame.

Usage (see docs/COLLECTOR_USAGE.md):
  python extension_v2/src/collect_issues_v2.py --pilot
  python extension_v2/src/collect_issues_v2.py --all --approved-full-collection
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402

SCRIPT = "collect_issues_v2.py"
RETRIEVED_KEY = "_retrieved_at"          # added by the collector, stripped before minimisation


def month_slices(start: datetime, end: datetime):
    cur = start
    while cur <= end:
        nxt = (cur.replace(day=1) + timedelta(days=32)).replace(day=1)
        yield cur, min(nxt - timedelta(seconds=1), end)
        cur = nxt


def fmt_q(ts: datetime) -> str:
    return ts.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def numbers_sha256(numbers) -> str:
    return hashlib.sha256(",".join(str(n) for n in sorted(numbers)).encode()).hexdigest()


def repository_metadata(client, full_name: str, out: Path, refresh: bool) -> dict:
    if out.exists() and not refresh:
        return json.loads(out.read_text(encoding="utf-8"))
    status, repo, resp = client.get(f"/repos/{full_name}", allow_status=(404, 451))
    if status != 200:
        raise c.RequestFailed(status, f"/repos/{full_name}", "repository not available")
    _, langs, _ = client.get(f"/repos/{repo['full_name']}/languages")
    record = c.minimize_repository(repo, langs)
    record.update({"requested_name": full_name, "redirected": bool(resp.history),
                   "collected_at": c.utc_now(), "run_id": client.run_id})
    c.json_write(out, record)
    return record


def search_slice(client, full_name, a, b, per_page, limit, log):
    """Return Search items for created:a..b, splitting the range when > limit.
    Every item gets RETRIEVED_KEY = time its page was received."""
    q = f"repo:{full_name} is:issue created:{fmt_q(a)}..{fmt_q(b)}"
    params = {"q": q, "per_page": per_page, "sort": "created", "order": "asc"}
    first = None
    items, incomplete = [], False
    for page, body, _ in client.paginate("/search/issues", params, resource="search"):
        if first is None:
            first = body.get("total_count", 0)
            if first > limit:
                if (b - a) <= timedelta(hours=1):
                    raise RuntimeError(f"slice {a}..{b} still has {first} results")
                mid = (a + (b - a) / 2).replace(microsecond=0)
                log.append({"from": fmt_q(a), "to": fmt_q(b), "total_count": first,
                            "action": "split", "queried_at": c.utc_now()})
                return (search_slice(client, full_name, a, mid, per_page, limit, log)
                        + search_slice(client, full_name, mid + timedelta(seconds=1), b, per_page, limit, log))
        incomplete = incomplete or bool(body.get("incomplete_results"))
        received = c.utc_now()
        for it in body.get("items", []):
            it[RETRIEVED_KEY] = received
        items.extend(body.get("items", []))
    log.append({"from": fmt_q(a), "to": fmt_q(b), "total_count": first, "returned": len(items),
                "incomplete_results": incomplete, "action": "collected", "queried_at": c.utc_now()})
    return items


def enumerate_cohort(client, cfg, full_name: str):
    """Enumerate the cohort with Search. Returns (frame, items_by_number, meta_part)."""
    start, end = c.parse_ts(cfg["cohort_start_utc"]), c.parse_ts(cfg["cohort_end_utc"])
    slices_log, items = [], []
    started = c.utc_now()
    for a, b in month_slices(start, end):
        items.extend(search_slice(client, full_name, a, b, cfg["per_page"],
                                  cfg["search_max_results_per_query"], slices_log))
    seen, frame, kept = set(), [], {}
    anomalies = {"duplicates": 0, "pull_requests": 0, "outside_window": []}
    for it in items:
        n = it.get("number")
        if n in seen:
            anomalies["duplicates"] += 1
            continue
        seen.add(n)
        created = c.parse_ts(it.get("created_at"))
        if "pull_request" in it:
            anomalies["pull_requests"] += 1
            continue
        if created is None or not (start <= created <= end):
            anomalies["outside_window"].append({"number": n, "created_at": it.get("created_at")})
            continue
        frame.append({"number": n, "created_at": it.get("created_at"), "state_at_frame": it.get("state"),
                      "updated_at": it.get("updated_at")})
        kept[n] = it
    frame.sort(key=lambda r: r["number"])
    total = sum(s["total_count"] or 0 for s in slices_log if s["action"] == "collected")
    meta_part = {"started_at": started, "finished_at": c.utc_now(), "slices": slices_log,
                 "search_total_count_sum": total, "items_returned": len(items),
                 "frame_size": len(frame), "anomalies": anomalies,
                 "frame_numbers_sha256": numbers_sha256(r["number"] for r in frame)}
    return frame, kept, meta_part


def save_frame(cfg, repo_meta, frame, meta_part, frame_path: Path, meta_path: Path, run_id: str) -> dict:
    tmp = c.guarded(frame_path.with_suffix(".jsonl.tmp"))
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in frame), encoding="utf-8")
    tmp.replace(frame_path)
    meta = {"status": "complete", "repository_id": repo_meta["repository_id"], "full_name": repo_meta["full_name"],
            "cohort_start_utc": cfg["cohort_start_utc"], "cohort_end_utc": cfg["cohort_end_utc"],
            "run_id": run_id, **meta_part,
            "frame_sha256": hashlib.sha256(frame_path.read_bytes()).hexdigest()}
    c.json_write(meta_path, meta)
    return meta


def draw_sample(cfg, repo_meta, frame, frame_meta, sample_path: Path, resample: bool) -> dict:
    numbers = sorted(r["number"] for r in frame)
    nsha = numbers_sha256(numbers)
    if sample_path.exists():
        existing = json.loads(sample_path.read_text(encoding="utf-8"))
        same = existing.get("frame_numbers_sha256", existing.get("frame_sha256")) in (nsha, frame_meta.get("frame_sha256"))
        if same:
            return existing
        if not resample:
            raise SampleChanged(f"{repo_meta['full_name']}: the cohort frame changed since the sample was drawn "
                                f"(stored sample from {existing.get('drawn_at')}). Refusing to change the sample "
                                "silently; review and use --resample.")
    k = min(cfg["max_issues_per_repository"], len(numbers))
    seed_string = f"{cfg['random_seed']}:{repo_meta['repository_id']}"
    chosen = sorted(random.Random(seed_string).sample(numbers, k)) if k else []
    record = {"repository_id": repo_meta["repository_id"], "full_name": repo_meta["full_name"],
              "seed_string": seed_string, "method": "random.Random(seed_string).sample(sorted(frame_numbers), k)",
              "frame_size": len(numbers), "sample_size": k, "frame_sha256": frame_meta["frame_sha256"],
              "frame_numbers_sha256": nsha, "drawn_at": c.utc_now(), "numbers": chosen}
    c.json_write(sample_path, record)
    return record


class SampleChanged(Exception):
    pass


def write_issue_records(client, pz, repo_meta, sample, items_by_number, issues_path: Path) -> dict:
    """Issue records for sampled issues from the Search items (no extra request)."""
    done = {r["number"] for r in c.jsonl_read(issues_path) if r.get("status") == 200}
    full_name = repo_meta["full_name"]
    counts = {"already": len(done), "written": 0, "missing_in_search": 0}
    for n in sample["numbers"]:
        if n in done:
            continue
        it = items_by_number.get(n)
        if it is None:                       # cannot happen when the frame hash matched; recorded, not invented
            counts["missing_in_search"] += 1
            c.jsonl_append(issues_path, {"number": n, "repository_id": repo_meta["repository_id"],
                                         "full_name": full_name, "collected_at": c.utc_now(),
                                         "run_id": client.run_id, "status": None, "source": "search",
                                         "issue": None, "error": "sampled issue not returned by Search"})
            continue
        retrieved = it.pop(RETRIEVED_KEY, None)
        repo_url = (it.get("repository_url") or "").lower()
        c.jsonl_append(issues_path, {
            "number": n, "repository_id": repo_meta["repository_id"], "full_name": full_name,
            "collected_at": retrieved, "run_id": client.run_id, "status": 200, "source": "search",
            "redirected": False, "final_url": None,
            "transferred": not repo_url.endswith(f"/repos/{full_name}".lower()),
            "issue": c.minimize_issue(it, pz)})
        counts["written"] += 1
    return counts


def collect_repository(client, pz, cfg, r, root, args) -> dict:
    name, s = r["full_name"], c.slug(r["full_name"])
    meta = repository_metadata(client, name, root / "repositories" / f"{s}.json", args.refresh_metadata)
    if meta["full_name"].lower() != name.lower():
        print(f"  NOTE: API full_name is {meta['full_name']} (config: {name})")
    frame_path, meta_path = root / "frames" / f"{s}.jsonl", root / "frames" / f"{s}.meta.json"
    sample_path, issues_path = root / "samples" / f"{s}.json", root / "issues" / f"{s}.jsonl"
    if sample_path.exists() and not (args.refresh_frame or args.resample):
        sample = json.loads(sample_path.read_text(encoding="utf-8"))
        done = {x["number"] for x in c.jsonl_read(issues_path) if x.get("status") == 200}
        if set(sample["numbers"]) <= done:
            print(f"  complete (frame {sample['frame_size']}, sample {sample['sample_size']}) - skipped", flush=True)
            return {"repository_id": meta["repository_id"], "frame_size": sample["frame_size"],
                    "sample_size": sample["sample_size"], "status": "already_complete"}
    frame, items, meta_part = enumerate_cohort(client, cfg, meta["full_name"])
    if meta_path.exists() and sample_path.exists() and not args.resample:
        old = json.loads(meta_path.read_text(encoding="utf-8"))
        old_sha = old.get("frame_numbers_sha256")
        if old_sha and old_sha != meta_part["frame_numbers_sha256"]:
            raise SampleChanged(f"{name}: cohort frame numbers changed since the sample was drawn; "
                                "review and use --resample.")
    frame_meta = save_frame(cfg, meta, frame, meta_part, frame_path, meta_path, client.run_id)
    sample = draw_sample(cfg, meta, frame, frame_meta, sample_path, args.resample)
    print(f"  frame {sample['frame_size']} issues, sample {sample['sample_size']}", flush=True)
    counts = write_issue_records(client, pz, meta, sample, items, issues_path)
    print(f"  issue records written {counts['written']} (already {counts['already']})", flush=True)
    return {"repository_id": meta["repository_id"], "frame_size": sample["frame_size"],
            "sample_size": sample["sample_size"], "status": "ok", **counts}


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--pilot", action="store_true", help="repositories with in_pilot=1 in the config")
    g.add_argument("--repos", nargs="+", help="explicit repositories from config/repositories_v2.csv")
    g.add_argument("--all", action="store_true", help="all repositories in the config")
    p.add_argument("--dataset", help="output namespace (default: pilot for --pilot, otherwise full)")
    p.add_argument("--approved-full-collection", action="store_true",
                   help="required for any non-pilot run (author approval)")
    p.add_argument("--allow-pending", action="store_true", help="include repositories with status != approved")
    p.add_argument("--refresh-metadata", action="store_true")
    p.add_argument("--refresh-frame", action="store_true")
    p.add_argument("--resample", action="store_true")
    p.add_argument("--api-base", help=argparse.SUPPRESS)          # test-suite only
    return p.parse_args(argv)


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
        print(f"\n== {r['full_name']} ({r['group']}, {r['stratum']})", flush=True)
        try:
            result = collect_repository(client, pz, cfg, r, root, args)
        except (c.RequestFailed, SampleChanged, RuntimeError) as error:
            # recorded and skipped; nothing is invented. A re-run resumes this repository.
            msg = str(error).replace(client._token, "***")
            print(f"  FAILED: {msg}", flush=True)
            result = {"status": "failed", "error": msg}
            failures.append(r["full_name"])
        run["repositories"][r["full_name"]] = {"group": r["group"], "stratum": r["stratum"], **result}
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
