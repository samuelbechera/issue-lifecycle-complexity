"""
Descriptive summary of a collected v2 dataset (no statistical tests).

Input : data/processed/<dataset>/*.csv, data/raw/<dataset>/{runs,request_log,frames}
Output: results/summary/<dataset>/
          per_repository.csv   one row per repository
          totals.json          dataset totals, request and timing statistics
          tables.md            the same as Markdown tables (copied into the reports)

Usage: python extension_v2/src/summarize_collection_v2.py --dataset full
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---:" if pd.api.types.is_numeric_dtype(df[x]) else "---" for x in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else (f"{v:,.1f}".replace(",", " ") if isinstance(v, float) else
                                                               (f"{v:,}".replace(",", " ") if isinstance(v, int) else str(v)))
                                       for v in r) + " |")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", required=True)
    args = p.parse_args(argv)
    c.require_originals_unchanged()
    proc, raw = c.processed_dir(args.dataset), c.raw_dir(args.dataset)
    out = c.guarded(c.EXT_ROOT / "results" / "summary" / args.dataset)
    out.mkdir(parents=True, exist_ok=True)
    repos = pd.read_csv(proc / "repositories_v2.csv")
    iss = pd.read_csv(proc / "issues_v2.csv")
    ev = pd.read_csv(proc / "events_v2.csv", low_memory=False)

    rows = []
    for _, r in repos.sort_values(["group", "stratum", "full_name"], ascending=[False, True, True]).iterrows():
        g = iss[iss.full_name == r.full_name]
        e = ev[ev.full_name == r.full_name]
        cl, op = g[g.state == "closed"], g[g.state == "open"]
        bot = (e.actor_type == "Bot") | e.actor_bot_login.notna()
        sr = cl.state_reason.fillna("null").value_counts()
        rows.append({
            "repository": r.full_name, "group": r.group, "stratum": r.stratum, "language_api": r.language,
            "frame": int(r.frame_size), "sample": int(r.sample_size), "issues": len(g),
            "closed": len(cl), "open": len(op),
            "completed": int(sr.get("completed", 0)), "not_planned": int(sr.get("not_planned", 0)),
            "duplicate": int(sr.get("duplicate", 0)), "reason_null": int(sr.get("null", 0)),
            "with_type": int(g.type_name.notna().sum()), "with_labels": int((g.labels_count > 0).sum()),
            "events": len(e), "max_events": int(g.timeline_n_events.max()) if len(g) else 0,
            "multi_page": int((g.timeline_pages > 1).sum()), "bot_event_share": round(float(bot.mean()), 3) if len(e) else None,
            "open_24h": int((g.state_at_24h == "open").sum()), "open_48h": int((g.state_at_48h == "open").sum()),
            "median_lifetime_h": round(float(cl.lifetime_hours.median()), 1) if len(cl) else None,
            "median_lifetime_v1_h": round(float(cl.lifetime_v1_hours.median()), 1) if len(cl) else None,
            "timeline_missing": int((g.timeline_status != 200).sum()),
        })
    per = pd.DataFrame(rows)
    per.to_csv(out / "per_repository.csv", index=False)

    # requests and timing from the collector request logs
    logs = []
    for f in sorted((raw / "request_log").glob("*.jsonl")):
        if f.name.startswith("compare_"):
            continue
        d = pd.DataFrame([json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()])
        d["log"] = f.stem
        logs.append(d)
    req = pd.concat(logs, ignore_index=True) if logs else pd.DataFrame()
    runs = pd.read_csv(proc / "collection_runs_v2.csv")
    totals = {
        "repositories": int(len(repos)), "issues": int(len(iss)), "closed": int((iss.state == "closed").sum()),
        "open": int((iss.state == "open").sum()), "events": int(len(ev)),
        "state_reason_closed": {str(k): int(v) for k, v in iss[iss.state == "closed"].state_reason.fillna("null").value_counts().items()},
        "state_reason_open": {str(k): int(v) for k, v in iss[iss.state == "open"].state_reason.fillna("null").value_counts().items()},
        "open_at_24h": int((iss.state_at_24h == "open").sum()), "open_at_48h": int((iss.state_at_48h == "open").sum()),
        "landmark_undetermined_24h": int(iss.state_at_24h.isna().sum()),
        "closed_by_derived": int(iss[(iss.state == "closed")].closed_by_id_hash.notna().sum()),
        "requests_total": int(len(req)),
        "requests_by_resource": {str(k): int(v) for k, v in req.resource.value_counts().items()} if len(req) else {},
        "requests_by_status": {str(k): int(v) for k, v in req.status.fillna(-1).astype(int).value_counts().items()} if len(req) else {},
        "detail_requests": int(req.url.str.contains(r"/repos/[^/]+/[^/]+/issues/\d+$", regex=True).sum()) if len(req) else 0,
        "runs": runs[["run_id", "script", "started_at", "finished_at", "requests", "retries", "network_errors",
                      "rate_limit_waits", "rate_limit_wait_seconds", "http_errors_json"]].to_dict("records"),
    }
    for run in totals["runs"]:
        if isinstance(run["finished_at"], str):
            run["duration_min"] = round((pd.Timestamp(run["finished_at"]) - pd.Timestamp(run["started_at"])).total_seconds() / 60, 1)
    (out / "totals.json").write_text(json.dumps(totals, indent=1, default=str), encoding="utf-8")
    md = ["## Per repository", "", md_table(per), "", "## Totals", "", "```json", json.dumps(totals, indent=1, default=str), "```"]
    (out / "tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"written {out}")
    c.require_originals_unchanged()


if __name__ == "__main__":
    main()
