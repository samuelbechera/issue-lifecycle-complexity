"""
Build the processed CSV tables of a v2 dataset from its raw JSON Lines.

Input : extension_v2/data/raw/<dataset>/
Output: extension_v2/data/processed/<dataset>/
          repositories_v2.csv   one row per repository
          issue_frame_v2.csv    the full cohort frame (sampling frame) + in_sample flag
          issues_v2.csv         one row per sampled issue
          issue_labels_v2.csv   issue x current label (long format, no comma splitting)
          events_v2.csv         one row per timeline entry
          collection_runs_v2.csv one row per collector run
          CHECKSUMS.sha256

Nothing is corrected. Derived columns (lifetime, state at 24 h / 48 h) are
computed by documented rules; every fallback is flagged in its own column.
Column definitions: docs/DATA_DICTIONARY.md.

Usage: python extension_v2/src/build_processed_v2.py --dataset pilot
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402

LANDMARKS_H = (24, 48)

REPOSITORY_COLUMNS = (
    "repository_id,full_name,requested_name,owner_name,owner_type,language,stargazers_count,forks_count,"
    "has_issues,archived,fork,license_spdx,created_at,pushed_at,redirected,collected_at,languages_bytes_json,"
    "group,stratum,original_name,frame_status,frame_size,search_total_count_sum,search_items_returned,"
    "search_slices,search_slices_split,search_incomplete_results,frame_duplicates_dropped,frame_prs_dropped,"
    "frame_outside_window_dropped,frame_built_at,sample_size,sample_seed_string,sample_frame_sha256").split(",")
ISSUE_COLUMNS = (
    "repository_id,full_name,group,stratum,number,issue_fetch_status,issue_source,transferred,issue_collected_at,"
    "timeline_status,timeline_pages,timeline_n_events,timeline_collected_at,issue_id,title,title_emails_masked,state,state_reason,"
    "created_at,updated_at,closed_at,comments,locked,active_lock_reason,author_association,assignees_count,"
    "milestone_title,type_key_present,type_name,is_pull_request,body_present,body_length,reactions_total,"
    "sub_issues_total,html_url,author_id_hash,author_type,author_bot_login,closed_by_id_hash,closed_by_type,"
    "closed_by_bot_login,closed_by_source,closed_by_api_id_hash,labels_count,n_closed_events,n_reopened_events,"
    "last_closed_event_at,is_open,lifetime_hours,lifetime_v1_hours,lifetime_v1_source,n_closed_events_after_closed_at,"
    "censored_at,observed_hours,closed_at_vs_last_close_s,state_at_24h,"
    "state_at_24h_rule,state_at_48h,state_at_48h_rule").split(",")
EVENT_COLUMNS = (
    "repository_id,full_name,number,seq,event,event_id,timestamp,timestamp_source,hours_since_creation,"
    "actor_id_hash,actor_type,actor_bot_login,author_association,label_name,state_reason,commit_id,lock_reason,"
    "issue_type_name,prev_issue_type_name,milestone_title,source_type,source_number,source_repository_url,"
    "source_is_pull_request,performed_via_app,body_length,renamed,updated_at").split(",")
RUN_COLUMNS = (
    "run_id,script,dataset,started_at,finished_at,python,platform,requests_version,pseudonym_key_fingerprint,"
    "requests,retries,network_errors,rate_limit_waits,rate_limit_wait_seconds,http_errors_json,repositories").split(",")


def acct(prefix: str, a: dict | None) -> dict:
    a = a or {}
    return {f"{prefix}_id_hash": a.get("id_hash"), f"{prefix}_type": a.get("type"),
            f"{prefix}_bot_login": a.get("bot_login")}


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    c.guarded(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def event_timestamp(e: dict) -> tuple[str | None, str]:
    for key in ("created_at", "submitted_at", "committer_date"):
        if e.get(key):
            return e[key], key
    return None, "none"


def state_at(created, closed_at, state, transitions, t):
    """State ('open'/'closed') at time t and the rule used.

    transitions: list of (timestamp, 'closed'|'reopened') from the timeline.
    Rule 1 (timeline): replay closed/reopened events with timestamp <= t.
    Rule 2 (closed_at_fallback): closed issue without any closed event in the
            timeline -> closed iff closed_at <= t.
    """
    if transitions:
        cur = "open"
        for ts, kind in transitions:
            if ts <= t:
                cur = "closed" if kind == "closed" else "open"
        return cur, "timeline"
    if state == "closed" and closed_at is not None:
        return ("closed" if closed_at <= t else "open"), "closed_at_fallback"
    return "open", "timeline"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", required=True)
    args = p.parse_args(argv)
    c.require_originals_unchanged()
    raw, out = c.raw_dir(args.dataset), c.processed_dir(args.dataset)
    config = {r["full_name"].lower(): r for r in c.load_repositories()}

    repos, frames, issues, labels, events, runs = [], [], [], [], [], []
    for meta_path in sorted((raw / "repositories").glob("*.json")):
        s = meta_path.stem
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cfg_row = config.get(meta["requested_name"].lower(), {})
        fmeta_path = raw / "frames" / f"{s}.meta.json"
        fmeta = json.loads(fmeta_path.read_text(encoding="utf-8")) if fmeta_path.exists() else {}
        sample_path = raw / "samples" / f"{s}.json"
        sample = json.loads(sample_path.read_text(encoding="utf-8")) if sample_path.exists() else {"numbers": []}
        in_sample = set(sample["numbers"])
        an = fmeta.get("anomalies", {})
        repos.append({
            **{k: meta.get(k) for k in ("repository_id", "full_name", "requested_name", "owner_name",
                                        "owner_type", "language", "stargazers_count", "forks_count",
                                        "has_issues", "archived", "fork", "license_spdx", "created_at",
                                        "pushed_at", "redirected", "collected_at")},
            "languages_bytes_json": json.dumps(meta.get("languages_bytes"), sort_keys=True),
            "group": cfg_row.get("group"), "stratum": cfg_row.get("stratum"),
            "original_name": cfg_row.get("original_name") or None,
            "frame_status": fmeta.get("status"), "frame_size": fmeta.get("frame_size"),
            "search_total_count_sum": fmeta.get("search_total_count_sum"),
            "search_items_returned": fmeta.get("items_returned"),
            "search_slices": len([x for x in fmeta.get("slices", []) if x["action"] == "collected"]),
            "search_slices_split": len([x for x in fmeta.get("slices", []) if x["action"] == "split"]),
            "search_incomplete_results": any(x.get("incomplete_results") for x in fmeta.get("slices", [])),
            "frame_duplicates_dropped": an.get("duplicates"), "frame_prs_dropped": an.get("pull_requests"),
            "frame_outside_window_dropped": len(an.get("outside_window", [])),
            "frame_built_at": fmeta.get("finished_at"), "sample_size": sample.get("sample_size"),
            "sample_seed_string": sample.get("seed_string"), "sample_frame_sha256": sample.get("frame_sha256"),
        })
        for fr in c.jsonl_read(raw / "frames" / f"{s}.jsonl"):
            frames.append({"repository_id": meta["repository_id"], "full_name": meta["full_name"],
                           "number": fr["number"], "created_at": fr["created_at"],
                           "state_at_frame": fr["state_at_frame"], "in_sample": int(fr["number"] in in_sample)})

        issue_recs = {r["number"]: r for r in c.jsonl_read(raw / "issues" / f"{s}.jsonl")}
        tl_recs = {r["number"]: r for r in c.jsonl_read(raw / "timelines" / f"{s}.jsonl")}
        for n in sample["numbers"]:
            ir, tr = issue_recs.get(n), tl_recs.get(n)
            it = (ir or {}).get("issue") or {}
            row = {"repository_id": meta["repository_id"], "full_name": meta["full_name"],
                   "group": cfg_row.get("group"), "stratum": cfg_row.get("stratum"), "number": n,
                   "issue_fetch_status": (ir or {}).get("status"), "issue_source": (ir or {}).get("source", "detail" if ir else None),
                   "transferred": (ir or {}).get("transferred"),
                   "issue_collected_at": (ir or {}).get("collected_at"),
                   "timeline_status": (tr or {}).get("status"), "timeline_pages": (tr or {}).get("pages"),
                   "timeline_n_events": (tr or {}).get("n_events"),
                   "timeline_collected_at": (tr or {}).get("collected_at")}
            for k in ("issue_id", "title", "title_emails_masked", "state", "state_reason", "created_at", "updated_at", "closed_at",
                      "comments", "locked", "active_lock_reason", "author_association", "assignees_count",
                      "milestone_title", "type_key_present", "type_name", "is_pull_request", "body_present",
                      "body_length", "reactions_total", "sub_issues_total", "html_url"):
                row[k] = it.get(k)
            row.update(acct("author", it.get("author")))
            # closed_by from the API issue object exists only in detail records (pilot); kept for checking only
            api_cb = it.get("closed_by") or {}
            row["closed_by_api_id_hash"] = api_cb.get("id_hash")
            row["labels_count"] = len(it.get("labels") or [])
            for lab in it.get("labels") or []:
                labels.append({"repository_id": meta["repository_id"], "full_name": meta["full_name"],
                               "number": n, "label": lab})

            created = c.parse_ts(it.get("created_at"))
            closed_at = c.parse_ts(it.get("closed_at"))
            transitions, close_ts, close_actors = [], [], []
            for seq, e in enumerate((tr or {}).get("events") or [], 1):
                ts, ts_src = event_timestamp(e)
                tsd = c.parse_ts(ts)
                a = e.get("actor") or {}
                events.append({
                    "repository_id": meta["repository_id"], "full_name": meta["full_name"], "number": n,
                    "seq": seq, "event": e.get("event"), "event_id": e.get("id"), "timestamp": ts,
                    "timestamp_source": ts_src,
                    "hours_since_creation": round((tsd - created).total_seconds() / 3600, 6) if tsd and created else None,
                    "actor_id_hash": a.get("id_hash"), "actor_type": a.get("type"), "actor_bot_login": a.get("bot_login"),
                    **{k: e.get(k) for k in ("author_association", "label_name", "state_reason", "commit_id",
                                             "lock_reason", "issue_type_name", "prev_issue_type_name",
                                             "milestone_title", "source_type", "source_number",
                                             "source_repository_url", "source_is_pull_request",
                                             "performed_via_app", "body_length", "renamed", "updated_at")},
                })
                if e.get("event") in ("closed", "reopened") and tsd is not None:
                    transitions.append((tsd, e["event"]))
                    if e["event"] == "closed":
                        close_ts.append(tsd)
                        close_actors.append((tsd, seq, a))
            transitions.sort(key=lambda x: x[0])
            final_close = max(close_ts) if close_ts else None
            row["n_closed_events"] = len(close_ts)
            row["n_reopened_events"] = sum(1 for _, k in transitions if k == "reopened")
            row["last_closed_event_at"] = final_close.strftime("%Y-%m-%dT%H:%M:%SZ") if final_close else None
            row["is_open"] = int(it.get("state") == "open") if it else None
            # closed_by derived from the timeline (decision A-P1): actor of the last `closed` entry
            # (pilot: equal to the API closed_by in 340/340). Null when not derivable - never invented.
            if it.get("state") == "closed" and close_actors:
                cb = sorted(close_actors, key=lambda x: (x[0], x[1]))[-1][2]
                row.update(acct("closed_by", cb))
                row["closed_by_source"] = "timeline_last_closed_event"
            else:
                row.update(acct("closed_by", None))
                row["closed_by_source"] = None
            # lifetime only for closed issues; open issues are censored (no closing date imputed)
            # primary (decision A-P3): closed_at - created_at
            is_closed = it.get("state") == "closed"
            row["lifetime_hours"] = (round((closed_at - created).total_seconds() / 3600, 6)
                                     if is_closed and closed_at and created else None)
            # control variant v1: last closed event, else closed_at
            end_v1 = (final_close or closed_at) if is_closed else None
            row["lifetime_v1_source"] = ("last_closed_event" if final_close else "closed_at") if is_closed else None
            row["lifetime_v1_hours"] = round((end_v1 - created).total_seconds() / 3600, 6) if end_v1 and created else None
            if is_closed and closed_at:
                row["n_closed_events_after_closed_at"] = sum(1 for ts in close_ts if (ts - closed_at).total_seconds() > 5)
            obs_end = c.parse_ts((tr or {}).get("collected_at") or (ir or {}).get("collected_at"))
            row["censored_at"] = (tr or ir or {}).get("collected_at") if it.get("state") == "open" else None
            row["observed_hours"] = round((obs_end - created).total_seconds() / 3600, 3) if obs_end and created else None
            if final_close and closed_at:
                row["closed_at_vs_last_close_s"] = round((final_close - closed_at).total_seconds())
            for L in LANDMARKS_H:
                if created is None or tr is None or tr.get("status") != 200:
                    row[f"state_at_{L}h"], row[f"state_at_{L}h_rule"] = None, "no_timeline"
                    continue
                t = created + timedelta(hours=L)
                st, rule = state_at(created, closed_at, it.get("state"), transitions, t)
                observed = obs_end is not None and obs_end >= t
                row[f"state_at_{L}h"] = st if observed else None
                row[f"state_at_{L}h_rule"] = rule if observed else "not_observed_yet"
            issues.append(row)

    for run_path in sorted((raw / "runs").glob("*.json")):
        r = json.loads(run_path.read_text(encoding="utf-8"))
        st = r.get("stats") or {}
        runs.append({"run_id": r["run_id"], "script": r["script"], "dataset": r["dataset"],
                     "started_at": r["started_at"], "finished_at": r.get("finished_at"),
                     "python": r["python"], "platform": r["platform"], "requests_version": r["requests_version"],
                     "pseudonym_key_fingerprint": r.get("pseudonym_key_fingerprint"),
                     "requests": st.get("requests"), "retries": st.get("retries"),
                     "network_errors": st.get("network_errors"), "rate_limit_waits": st.get("rate_limit_waits"),
                     "rate_limit_wait_seconds": round(st.get("rate_limit_wait_seconds") or 0, 1),
                     "http_errors_json": json.dumps(st.get("http_errors") or {}, sort_keys=True),
                     "repositories": ";".join(r.get("repositories", {}).keys())})

    def fields(rows, first):
        seen = list(first)
        for r in rows:
            for k in r:
                if k not in seen:
                    seen.append(k)
        return seen

    tables = {   # fixed column order = schema in docs/DATA_DICTIONARY.md
        "repositories_v2.csv": (repos, REPOSITORY_COLUMNS),
        "issue_frame_v2.csv": (frames, ["repository_id", "full_name", "number", "created_at", "state_at_frame", "in_sample"]),
        "issues_v2.csv": (issues, ISSUE_COLUMNS),
        "issue_labels_v2.csv": (labels, ["repository_id", "full_name", "number", "label"]),
        "events_v2.csv": (events, EVENT_COLUMNS),
        "collection_runs_v2.csv": (runs, RUN_COLUMNS),
    }
    for name, (rows, first) in tables.items():
        write_csv(out / name, rows, fields(rows, first))
        print(f"{name}: {len(rows)} rows")
    lines = [f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}" for n in tables]
    # LF line endings so that `sha256sum -c CHECKSUMS.sha256` works on every platform
    (out / "CHECKSUMS.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    c.require_originals_unchanged()


if __name__ == "__main__":
    main()
