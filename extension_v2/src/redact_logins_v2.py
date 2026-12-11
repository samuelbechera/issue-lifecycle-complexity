"""
Remove stored bot logins that are no longer allowed (decision A-P2, 2026-11-12)
and mask e-mail-like strings in stored issue titles (found once in the full
collection, 2026-11-13; e-mail addresses must not be stored).

For every account object {id_hash, type, bot_login} in the raw JSON Lines of a
dataset (issues/*.jsonl, timelines/*.jsonl), `bot_login` is set to null when
it is not allowed by the current rules in config/collection_config.json:
  account type "Bot", or login in known_bot_logins, or login matching
  bot_login_patterns.
The pseudonymous id_hash and the account type are kept unchanged. Nothing
else in the records is modified.

E-mail-like strings in issue titles are replaced by "<email>" (same rule as
v2_common.mask_emails, which the collector applies to new records); the field
title_emails_masked records how many were masked.

The logins and e-mail addresses are never written to the log or to the console:
results/redaction/<dataset>/redaction_log.json records, per file, the number
of changed fields and the SHA-256 of the file before and after.

Usage:
  python extension_v2/src/redact_logins_v2.py --dataset pilot            (dry run)
  python extension_v2/src/redact_logins_v2.py --dataset pilot --apply
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_common as c  # noqa: E402

ACCOUNT_KEYS = ("actor", "author", "closed_by", "assignee", "assigner", "requested_reviewer")


def make_rule(cfg):
    known = {b.lower() for b in cfg.get("known_bot_logins", [])}
    pats = [re.compile(p, re.IGNORECASE) for p in cfg.get("bot_login_patterns", [])]
    return lambda login, typ: typ == "Bot" or login.lower() in known or any(p.search(login) for p in pats)


def redact_account(acc, allowed, stats):
    if isinstance(acc, dict) and acc.get("bot_login") and not allowed(acc["bot_login"], acc.get("type")):
        acc["bot_login"] = None
        stats["fields"] += 1
        return True
    return False


def redact_record(rec, allowed, stats) -> bool:
    changed = False
    issue = rec.get("issue")
    if isinstance(issue, dict):
        for k in ACCOUNT_KEYS:
            changed |= redact_account(issue.get(k), allowed, stats)
        masked, n = c.mask_emails(issue.get("title"))
        if n:
            issue["title"] = masked
            issue["title_emails_masked"] = int(issue.get("title_emails_masked") or 0) + n
            stats["emails"] += n
            changed = True
    for ev in rec.get("events") or []:
        for k in ACCOUNT_KEYS:
            changed |= redact_account(ev.get(k), allowed, stats)
    return changed


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", required=True)
    p.add_argument("--apply", action="store_true", help="write the changes (default: dry run)")
    args = p.parse_args(argv)
    c.require_originals_unchanged()
    cfg = c.load_config()
    allowed = make_rule(cfg)
    raw = c.raw_dir(args.dataset)
    if os.environ.get(c.DATA_ROOT_ENV):
        out = c.guarded(c.data_root(args.dataset) / "redaction" / args.dataset)
    else:
        out = c.guarded(c.EXT_ROOT / "results" / "redaction" / args.dataset)
    log = {"dataset": args.dataset, "applied": args.apply, "time": c.utc_now(),
           "rule": {"known_bot_logins": len(cfg.get("known_bot_logins", [])),
                    "bot_login_patterns": cfg.get("bot_login_patterns")},
           "files": []}
    for f in sorted(list((raw / "issues").glob("*.jsonl")) + list((raw / "timelines").glob("*.jsonl"))):
        before = hashlib.sha256(f.read_bytes()).hexdigest()
        records = c.jsonl_read(f)
        stats = {"fields": 0, "emails": 0}
        n_changed = sum(redact_record(r, allowed, stats) for r in records)
        entry = {"file": f"{f.parent.name}/{f.name}", "records": len(records), "records_changed": n_changed,
                 "fields_redacted": stats["fields"], "emails_masked": stats["emails"], "sha256_before": before}
        if args.apply and n_changed:
            tmp = c.guarded(f.with_suffix(".jsonl.tmp"))
            tmp.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records),
                           encoding="utf-8", newline="\n")
            os.replace(tmp, f)
        entry["sha256_after"] = hashlib.sha256(f.read_bytes()).hexdigest()
        log["files"].append(entry)
        print(f"{entry['file']}: records {len(records)}, changed {n_changed}, fields redacted {stats['fields']}, e-mails masked {stats['emails']}")
    log["total_fields_redacted"] = sum(x["fields_redacted"] for x in log["files"])
    log["total_emails_masked"] = sum(x["emails_masked"] for x in log["files"])
    out.mkdir(parents=True, exist_ok=True)
    stamp = log["time"].replace(":", "").replace("-", "")[:15]
    name = f"redaction_log_{stamp}.json" if args.apply else "redaction_dry_run.json"   # never overwrite an applied log
    (out / name).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(f"total fields {'redacted' if args.apply else 'to redact'}: {log['total_fields_redacted']}; "
          f"e-mails {'masked' if args.apply else 'to mask'}: {log['total_emails_masked']} -> {out / name}")
    c.require_originals_unchanged()


if __name__ == "__main__":
    main()
