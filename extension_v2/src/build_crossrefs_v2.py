"""
Processed table of the second collection pass: data/raw/full/crossrefs/*.jsonl -> data/processed/full/crossrefs_v2.csv

Only cross-references created before the ORIGINAL timeline collection of the issue (issues_v2.timeline_collected_at)
are kept, so that the combined data describe the same moment as the first pass. Columns follow events_v2.csv; `seq`
is 1 000 000 + position, so that a cross-reference with the same timestamp as another event is ordered after it.
The script appends the SHA-256 of the new file to data/processed/full/CHECKSUMS.sha256 (replacing an older entry).

Usage (project root):  .\\.venv\\Scripts\\python.exe -X utf8 extension_v2\\src\\build_crossrefs_v2.py
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402

COLUMNS = ["repository_id", "full_name", "number", "seq", "event", "event_id", "timestamp", "timestamp_source",
           "hours_since_creation", "actor_id_hash", "actor_type", "actor_bot_login", "source_type", "source_number",
           "source_repository_url", "source_is_pull_request", "collection_pass"]


def main():
    proc = c.processed_dir("full")
    with (proc / "issues_v2.csv").open(encoding="utf-8", newline="") as f:
        issues = {(int(r["repository_id"]), int(r["number"])): r for r in csv.DictReader(f)}
    raw = c.raw_dir("full") / "crossrefs"
    rows, seen, missing, after_cut = [], set(), 0, 0
    for path in sorted(raw.glob("*.jsonl")):
        for rec in c.jsonl_read(path):
            if rec.get("status") != 200:
                continue
            key = (int(rec["repository_id"]), int(rec["number"]))
            if key in seen or key not in issues:
                continue
            seen.add(key)
            it = issues[key]
            created, cut = c.parse_ts(it["created_at"]), c.parse_ts(it["timeline_collected_at"])
            for i, e in enumerate(rec["events"]):
                ts = c.parse_ts(e.get("created_at"))
                if ts is None or ts > cut:
                    after_cut += 1
                    continue
                a = e.get("actor") or {}
                rows.append({"repository_id": key[0], "full_name": it["full_name"], "number": key[1], "seq": 1_000_000 + i,
                             "event": e["event"], "event_id": "", "timestamp": e["created_at"], "timestamp_source": "created_at",
                             "hours_since_creation": round((ts - created).total_seconds() / 3600, 6),
                             "actor_id_hash": a.get("id_hash"), "actor_type": a.get("type"), "actor_bot_login": a.get("bot_login"),
                             "source_type": e.get("source_type"), "source_number": e.get("source_number"),
                             "source_repository_url": e.get("source_repository_url"),
                             "source_is_pull_request": e.get("source_is_pull_request"), "collection_pass": 2})
    missing = len(set(issues) - seen)
    out = c.guarded(proc / "crossrefs_v2.csv")
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["repository_id"], r["number"], r["timestamp"], r["seq"])))
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    ck = c.guarded(proc / "CHECKSUMS.sha256")
    lines = [l for l in ck.read_text(encoding="utf-8").splitlines() if l and not l.rstrip().endswith("crossrefs_v2.csv")]
    ck.write_bytes(("\n".join(lines + [f"{digest}  crossrefs_v2.csv"]) + "\n").encode("utf-8"))
    print(f"issues with a stored second-pass timeline: {len(seen)} of {len(issues)} (missing {missing})")
    print(f"cross-references kept: {len(rows)}; created after the original collection (dropped): {after_cut}")
    print(f"issues with at least one cross-reference: {len({(r['repository_id'], r['number']) for r in rows})}")
    if missing:
        sys.exit("Not all issues have a second-pass timeline - finish collect_crossrefs_v2.py first.")


if __name__ == "__main__":
    main()
