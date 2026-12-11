"""
Quality control of a v2 dataset. Reports, never corrects.

Input : extension_v2/data/processed/<dataset>/*.csv (+ raw frame metadata)
Output: extension_v2/results/validation/<dataset>/
          checks.csv      one row per check: id, severity, status, count, description
          anomalies.csv   one row per affected record (repository, number, detail)
          summary.json    counts per repository (issues, open/closed, events, ...)
          summary.md      human-readable report

Severity: error = data integrity problem that blocks analysis until explained;
warning = must be documented / handled by an explicit analysis rule;
info = descriptive.

Usage: python extension_v2/src/validate_dataset_v2.py --dataset pilot
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402

FORBIDDEN_COLUMNS = re.compile(r"(^|_)(login|email|e_mail|body|name_of_user)$", re.IGNORECASE)
ALLOWED_COLUMNS = {"actor_bot_login", "author_bot_login", "closed_by_bot_login", "body_present", "body_length",
                   "owner_name", "full_name", "requested_name", "original_name"}
TOKEN_PATTERN = re.compile(rb"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{20,})")


class Report:
    def __init__(self):
        self.checks, self.anomalies = [], []

    def check(self, cid, severity, description, rows=None, count=None, detail_fn=None):
        n = count if count is not None else (0 if rows is None else len(rows))
        self.checks.append({"check_id": cid, "severity": severity if n else "ok",
                            "count": int(n), "description": description})
        if rows is not None and len(rows):
            for _, r in rows.iterrows():
                self.anomalies.append({"check_id": cid, "severity": severity,
                                       "full_name": r.get("full_name"), "number": r.get("number"),
                                       "detail": detail_fn(r) if detail_fn else ""})


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", required=True)
    args = p.parse_args(argv)
    c.require_originals_unchanged()
    cfg = c.load_config()
    proc, raw = c.processed_dir(args.dataset), c.raw_dir(args.dataset)
    out = c.guarded(c.EXT_ROOT / "results" / "validation" / args.dataset) \
        if not c.os.environ.get(c.DATA_ROOT_ENV) else c.guarded(c.data_root(args.dataset) / "validation" / args.dataset)
    out.mkdir(parents=True, exist_ok=True)

    repos = pd.read_csv(proc / "repositories_v2.csv")
    frame = pd.read_csv(proc / "issue_frame_v2.csv")
    iss = pd.read_csv(proc / "issues_v2.csv")
    ev = pd.read_csv(proc / "events_v2.csv", low_memory=False)
    R = Report()
    start, end = pd.Timestamp(cfg["cohort_start_utc"]), pd.Timestamp(cfg["cohort_end_utc"])
    for col in ("created_at", "updated_at", "closed_at", "last_closed_event_at", "issue_collected_at",
                "timeline_collected_at"):
        iss[col] = pd.to_datetime(iss[col], utc=True, errors="coerce")
    ev["ts"] = pd.to_datetime(ev["timestamp"], utc=True, errors="coerce")

    # --- sample and frame -------------------------------------------------
    for _, r in repos.iterrows():
        expected = min(cfg["max_issues_per_repository"], int(r["frame_size"]))
        got = int((iss.full_name == r["full_name"]).sum())
        R.checks.append({"check_id": f"S01:{r['full_name']}", "severity": "ok" if got == expected == r["sample_size"] else "error",
                         "count": got, "description": f"sampled issues = min({cfg['max_issues_per_repository']}, frame {int(r['frame_size'])}) = {expected}"})
        gap = int(r["search_total_count_sum"]) - int(r["search_items_returned"])
        R.checks.append({"check_id": f"S02:{r['full_name']}", "severity": "warning" if gap else "ok", "count": gap,
                         "description": "Search total_count minus items returned (search index completeness)"})
        R.checks.append({"check_id": f"S03:{r['full_name']}", "severity": "warning" if r["search_incomplete_results"] else "ok",
                         "count": int(bool(r["search_incomplete_results"])), "description": "Search returned incomplete_results=true"})
        dropped = int(r["frame_duplicates_dropped"]) + int(r["frame_prs_dropped"]) + int(r["frame_outside_window_dropped"])
        R.checks.append({"check_id": f"S04:{r['full_name']}", "severity": "warning" if dropped else "ok", "count": dropped,
                         "description": f"frame items dropped: duplicates {r['frame_duplicates_dropped']}, PRs {r['frame_prs_dropped']}, outside window {r['frame_outside_window_dropped']}"})
    R.check("S05", "error", "duplicate (repository, number) in the frame",
            frame[frame.duplicated(["repository_id", "number"], keep=False)])
    sampled_not_in_frame = iss.merge(frame[frame.in_sample == 1][["repository_id", "number", "state_at_frame"]], how="left",
                                     on=["repository_id", "number"], indicator=True)
    R.check("S06", "error", "sampled issue missing from the frame", sampled_not_in_frame[sampled_not_in_frame._merge == "left_only"])
    # benefit of the per-issue detail request: state in the Search index vs the live issue object
    sf = sampled_not_in_frame[(sampled_not_in_frame._merge == "both") & (sampled_not_in_frame.issue_fetch_status == 200)]
    R.check("S07", "info", "state in the Search frame differs from the live issue object (detail request benefit)",
            sf[sf.state_at_frame != sf.state], detail_fn=lambda r: f"frame={r.state_at_frame}, issue={r.state}")

    # --- issues -----------------------------------------------------------------
    R.check("I01", "error", "duplicate (repository, number) among sampled issues", iss[iss.duplicated(["repository_id", "number"], keep=False)])
    R.check("I02", "warning", "issue object not retrievable (404/410) - kept in sample, flagged",
            iss[iss.issue_fetch_status != 200], detail_fn=lambda r: f"HTTP {r.issue_fetch_status}")
    ok = iss[iss.issue_fetch_status == 200].copy()
    R.check("I03", "warning", "issue transferred to another repository after frame was built",
            ok[ok.transferred.astype(str) == "True"])
    R.check("I04", "error", "pull request in the sample", ok[ok.is_pull_request.astype(str) == "True"])
    for col in ("issue_id", "created_at", "state", "updated_at"):
        R.check(f"I05:{col}", "error", f"missing required value: {col}", ok[ok[col].isna()])
    R.check("I06", "error", "created_at outside the cohort window",
            ok[(ok.created_at < start) | (ok.created_at > end)], detail_fn=lambda r: str(r.created_at))
    closed, open_ = ok[ok.state == "closed"], ok[ok.state == "open"]
    R.check("I07", "error", "closed issue without closed_at", closed[closed.closed_at.isna()])
    R.check("I08", "error", "open issue with closed_at (closing date must not exist)", open_[open_.closed_at.notna()],
            detail_fn=lambda r: str(r.closed_at))
    R.check("I09", "warning", "closed issue with null state_reason", closed[closed.state_reason.isna()])
    R.check("I10", "warning", "closed issue with state_reason 'reopened'", closed[closed.state_reason == "reopened"])
    R.check("I11", "info", "open issue with non-null state_reason (expected 'reopened' only)",
            open_[open_.state_reason.notna()], detail_fn=lambda r: str(r.state_reason))
    R.check("I12", "error", "closed_at before created_at", closed[closed.closed_at < closed.created_at])
    R.check("I13", "error", "updated_at before created_at", ok[ok.updated_at < ok.created_at])
    R.check("I14", "warning", "updated_at after collection time", ok[ok.updated_at > ok.issue_collected_at])
    R.check("I15", "error", "primary lifetime (closed_at - created_at) missing for closed issue", closed[closed.lifetime_hours.isna()])
    R.check("I16", "error", "lifetime present for open issue (must be empty: censored)", open_[open_.lifetime_hours.notna()])
    R.check("I17", "error", "v1 control lifetime present for open issue (must be empty)", open_[open_.lifetime_v1_hours.notna()])
    R.check("I18", "error", "negative lifetime", closed[closed.lifetime_hours < 0])
    dif = closed[(closed.lifetime_v1_hours - closed.lifetime_hours).abs() * 3600 > 5]
    R.check("I19", "info", "v1 control lifetime differs from primary lifetime by > 5 s", dif,
            detail_fn=lambda r: f"+{(r.lifetime_v1_hours - r.lifetime_hours):.2f} h")
    R.check("I20", "info", "closed issue whose closed_by could not be derived (null, not invented)",
            closed[closed.closed_by_id_hash.isna()])
    api = closed[closed.closed_by_api_id_hash.notna()]
    R.check("I21", "warning", "closed_by from the timeline differs from the API issue object (pilot detail records)",
            api[api.closed_by_api_id_hash != api.closed_by_id_hash])
    R.checks.append({"check_id": "I22", "severity": "info", "count": int(len(api)),
                     "description": f"closed issues with API closed_by available for comparison (sources: {ok.issue_source.value_counts().to_dict()})"})

    # --- timelines ----------------------------------------------------------------
    R.check("T01", "error", "issue retrieved but no stored timeline", ok[ok.timeline_status.isna()])
    R.check("T02", "warning", "timeline not retrievable", ok[(ok.timeline_status.notna()) & (ok.timeline_status != 200)])
    R.check("T03", "info", "timeline with more than one page (pagination exercised)", ok[ok.timeline_pages > 1],
            detail_fn=lambda r: f"{int(r.timeline_pages)} pages, {int(r.timeline_n_events)} events")
    key = ["repository_id", "number"]
    with_id = ev[ev.event_id.notna()]
    R.check("T04", "error", "duplicate event id within an issue", with_id[with_id.duplicated(key + ["event_id"], keep=False)],
            detail_fn=lambda r: f"{r.event} id={r.event_id}")
    comp = [x for x in ev.columns if x not in ("seq", "ts")]
    R.check("T05", "warning", "identical event rows (all fields except position)", ev[ev.duplicated(comp, keep=False)],
            detail_fn=lambda r: f"{r.event} {r.timestamp}")
    no_ts = ev[ev.ts.isna()]
    R.check("T06", "warning", "timeline entries without any timestamp", no_ts, detail_fn=lambda r: str(r.event))
    m = ev.merge(ok[key + ["created_at", "closed_at", "state", "last_closed_event_at"]], on=key, how="left")
    R.check("T07", "warning", "event before issue creation", m[m.ts < m.created_at],
            detail_fn=lambda r: f"{r.event} {r.timestamp} < {r.created_at}")
    after = m[(m.state == "closed") & (m.ts > m.closed_at)]
    R.check("T08", "info", "events after closed_at of a closed issue (kept; excluded by analysis rule)", after,
            detail_fn=lambda r: f"{r.event} +{(r.ts - r.closed_at).total_seconds() / 3600:.1f} h")
    diff = closed[closed.closed_at_vs_last_close_s.abs() > 5] if "closed_at_vs_last_close_s" in closed else closed.iloc[0:0]
    R.check("T09", "warning", "last closed event differs from closed_at by > 5 s", diff,
            detail_fn=lambda r: f"{r.closed_at_vs_last_close_s:+.0f} s")
    R.check("T10", "warning", "closed issue without a closed event in the timeline", closed[closed.n_closed_events == 0])
    R.check("T11", "warning", "closed events minus reopened events != 1 for a closed issue",
            closed[(closed.n_closed_events - closed.n_reopened_events != 1) & (closed.n_closed_events > 0)],
            detail_fn=lambda r: f"closed={r.n_closed_events}, reopened={r.n_reopened_events}")
    R.check("T12", "warning", "open issue whose timeline ends in a closed state",
            open_[open_.n_closed_events > open_.n_reopened_events])
    commented = ev[ev.event == "commented"].groupby(key).size().rename("commented_events")
    cc = ok.join(commented, on=key).fillna({"commented_events": 0})
    R.check("T13", "warning", "issue.comments != number of 'commented' timeline entries",
            cc[cc.comments != cc.commented_events], detail_fn=lambda r: f"comments={r.comments}, timeline={int(r.commented_events)}")
    ties = ev.dropna(subset=["ts"]).groupby(key + ["ts"]).size()
    tied_issues = ties[ties > 1].reset_index()[key].drop_duplicates()
    R.checks.append({"check_id": "T14", "severity": "info", "count": len(tied_issues),
                     "description": f"issues with >= 2 events sharing a timestamp ({int(ties[ties > 1].sum())} events)"})
    closed_ev = ev[ev.event == "closed"]
    R.check("T15", "info", "closed events without state_reason field value", closed_ev[closed_ev.state_reason.isna()],
            detail_fn=lambda r: str(r.timestamp))

    # --- types and labels ----------------------------------------------------------
    R.checks.append({"check_id": "C01", "severity": "info", "count": int(ok.type_name.notna().sum()),
                     "description": f"issues with a native issue type (type key present in {int((ok.type_key_present.astype(str) == 'True').sum())}/{len(ok)})"})
    type_ev = ev[ev.event.astype(str).str.startswith("issue_type")].groupby(key).size().rename("type_events")
    tt = ok.join(type_ev, on=key)
    R.check("C02", "warning", "issue_type_* timeline event but no current type (type removed?)",
            tt[tt.type_events.notna() & tt.type_name.isna()])

    # --- landmarks -------------------------------------------------------------------
    for L in (24, 48):
        col, rule = f"state_at_{L}h", f"state_at_{L}h_rule"
        R.checks.append({"check_id": f"L{L}", "severity": "info", "count": int((ok[col] == "open").sum()),
                         "description": f"issues open at {L} h (closed: {int((ok[col] == 'closed').sum())}, "
                                        f"undetermined: {int(ok[col].isna().sum())}, fallback rule used: {int((ok[rule] == 'closed_at_fallback').sum())})"})
        R.check(f"L{L}F", "warning", f"state at {L} h derived from closed_at fallback (no closed event)",
                ok[ok[rule] == "closed_at_fallback"])

    # --- requests ------------------------------------------------------------------------
    detail_re = re.compile(r"/repos/[^/]+/[^/]+/issues/\d+$")
    n_req = n_detail = n_non200 = 0
    collector_logs = [f for f in (raw / "request_log").glob("*.jsonl") if not f.name.startswith("compare_")]
    for f in collector_logs:
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            n_req += 1
            n_detail += bool(detail_re.search(r["url"]))
            n_non200 += r.get("status") != 200
    search_only = (ok.issue_source == "search").all() if len(ok) else True
    R.checks.append({"check_id": "R01", "severity": "error" if (search_only and n_detail) else ("info" if n_detail else "ok"),
                     "count": n_detail, "description": f"per-issue detail requests in collector logs ({n_req} requests in {len(collector_logs)} logs; "
                                                        f"must be 0 when all issue records come from Search)"})
    R.checks.append({"check_id": "R02", "severity": "info" if n_non200 else "ok", "count": n_non200,
                     "description": "responses other than HTTP 200 (retried or recorded)"})

    # --- privacy -------------------------------------------------------------------------
    bad_cols = []
    for f in sorted(proc.glob("*.csv")):
        cols = pd.read_csv(f, nrows=0).columns
        bad_cols += [f"{f.name}:{x}" for x in cols if FORBIDDEN_COLUMNS.search(x) and x not in ALLOWED_COLUMNS]
    R.checks.append({"check_id": "P01", "severity": "error" if bad_cols else "ok", "count": len(bad_cols),
                     "description": f"columns that could hold logins/e-mails/bodies: {bad_cols}"})
    token_hits = [str(f) for f in list(raw.rglob("*")) + list(proc.rglob("*"))
                  if f.is_file() and TOKEN_PATTERN.search(f.read_bytes())]
    R.checks.append({"check_id": "P02", "severity": "error" if token_hits else "ok", "count": len(token_hits),
                     "description": "files containing a GitHub token pattern"})
    raw_text_keys = 0
    for f in raw.rglob("*.jsonl"):
        if f.parent.name == "request_log":
            continue
        txt = f.read_text(encoding="utf-8")
        raw_text_keys += len(re.findall(r'"(login|email|body)":', txt))
    R.checks.append({"check_id": "P03", "severity": "error" if raw_text_keys else "ok", "count": raw_text_keys,
                     "description": "raw records with login/email/body keys (must be 0 after minimisation)"})
    email_hits = 0
    for f in list(proc.glob("*.csv")) + [x for x in raw.rglob("*.jsonl") if x.parent.name != "request_log"]:
        email_hits += len(c.EMAIL_RE.findall(f.read_text(encoding="utf-8", errors="replace")))
    R.checks.append({"check_id": "P05", "severity": "error" if email_hits else "ok", "count": email_hits,
                     "description": "e-mail-like strings in processed CSVs and raw records (must be 0; titles are masked)"})
    known = {b.lower() for b in cfg.get("known_bot_logins", [])}
    pats = [re.compile(x, re.IGNORECASE) for x in cfg.get("bot_login_patterns", [])]

    def allowed(login, typ):
        return typ == "Bot" or str(login).lower() in known or any(p_.search(str(login)) for p_ in pats)
    stored = pd.concat([ev[["actor_bot_login", "actor_type"]].rename(columns={"actor_bot_login": "l", "actor_type": "t"}),
                        iss[["author_bot_login", "author_type"]].rename(columns={"author_bot_login": "l", "author_type": "t"}),
                        iss[["closed_by_bot_login", "closed_by_type"]].rename(columns={"closed_by_bot_login": "l", "closed_by_type": "t"})])
    stored = stored[stored.l.notna()]
    bad_logins = stored[[not allowed(l_, t_) for l_, t_ in zip(stored.l, stored.t)]]
    R.checks.append({"check_id": "P04", "severity": "error" if len(bad_logins) else "ok", "count": int(len(bad_logins)),
                     "description": f"stored bot logins not allowed by the current rules (type Bot, known_bot_logins, "
                                    f"patterns {cfg.get('bot_login_patterns')}); logins are not printed; "
                                    f"distinct allowed logins stored: {stored.l.nunique()}"})

    # --- summary ---------------------------------------------------------------------------
    summary = {}
    for name, g in iss.groupby("full_name"):
        e = ev[ev.full_name == name]
        summary[name] = {
            "frame_size": int(repos.loc[repos.full_name == name, "frame_size"].iloc[0]),
            "sampled": len(g), "retrieved": int((g.issue_fetch_status == 200).sum()),
            "open": int((g.state == "open").sum()), "closed": int((g.state == "closed").sum()),
            "state_reason": {str(k): int(v) for k, v in g.state_reason.fillna("null").value_counts().items()},
            "native_type": {str(k): int(v) for k, v in g.type_name.dropna().value_counts().items()},
            "with_labels": int((g.labels_count > 0).sum()),
            "timeline_entries": len(e), "timelines": int((g.timeline_status == 200).sum()),
            "multi_page_timelines": int((g.timeline_pages > 1).sum()),
            "max_events_one_issue": int(g.timeline_n_events.max()) if len(g) else 0,
            "event_types": {str(k): int(v) for k, v in e.event.value_counts().items()},
            "bot_events": int((e.actor_type == "Bot").sum() + ((e.actor_type != "Bot") & e.actor_bot_login.notna()).sum()),
            "open_at_24h": int((g.state_at_24h == "open").sum()), "open_at_48h": int((g.state_at_48h == "open").sum()),
            "median_lifetime_h_closed_only": float(g.lifetime_hours.median()) if g.lifetime_hours.notna().any() else None,
        }
    checks = pd.DataFrame(R.checks)
    anomalies = pd.DataFrame(R.anomalies, columns=["check_id", "severity", "full_name", "number", "detail"])
    checks.to_csv(out / "checks.csv", index=False)
    anomalies.to_csv(out / "anomalies.csv", index=False)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True), encoding="utf-8")
    lines = [f"# Validation report: dataset `{args.dataset}`", "", f"Generated {c.utc_now()} by validate_dataset_v2.py. Nothing was corrected.", "",
             "| check | severity | count | description |", "|---|---|---:|---|"]
    lines += [f"| {r.check_id} | {r.severity} | {r.count} | {r.description} |" for r in checks.itertuples()]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sev = checks.severity.value_counts().to_dict()
    print(f"checks: {sev}; anomaly rows: {len(anomalies)}; report: {out}")
    c.require_originals_unchanged()


if __name__ == "__main__":
    main()
