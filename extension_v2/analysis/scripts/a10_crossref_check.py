"""Live check of the missing `cross-referenced` timeline events (added 2026-11-25).

The collected timelines contain no `cross-referenced` events. This script re-fetches the timelines
of a random sample of closed issues with UNAUTHENTICATED requests to the public GitHub REST API
(same endpoint, same API version) and records, per issue, only event counts:
  * how many cross-references exist before closure (these are missing from the patterns),
  * whether all other event types match the stored dataset.

Samples (seed 20261112): 80 random closed issues, and 40 random closed issues among those that
follow one of the five most frequent patterns (not already in the first sample).
No texts, titles or accounts are stored. The unauthenticated limit is 60 requests per hour, so the
script waits for the rate-limit reset; it resumes from its output file. Not part of run_all.py
(needs the network; the live data change over time). Since the second collection pass (2026-11-26)
the check uses the first-pass patterns (issue_metrics.csv: pattern_first_pass); a11_crossref_agreement.py
compares the second pass with this check.

Run (project root): .venv/Scripts/python.exe -X utf8 extension_v2/analysis/scripts/a10_crossref_check.py
Output: results/crossref_check/crossref_sample.csv, crossref_summary.json
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter

import numpy as np
import pandas as pd
import requests          # not in the analysis environment: run with the .venv of requirements.txt

import common as c

N_RANDOM, N_TOP5 = 80, 40
CUTOFF = "2026-11-12T00:00:00Z"          # collection started 2026-11-12; only older events are compared


def first_pass(m):
    """Patterns of the first collection pass (the check was designed and run on them, 2026-11-25)."""
    return m.assign(pattern=m.pattern_first_pass) if "pattern_first_pass" in m else m


def samples(m):
    cl = first_pass(m)
    cl = cl[cl.state == "closed"].sort_values(["full_name", "number"])
    a = cl.sample(120, random_state=c.SEED).head(N_RANDOM).assign(sample="random")
    top5 = cl.pattern.value_counts().head(5).index
    rest = cl[cl.pattern.isin(top5) & ~cl.index.isin(a.index)]
    b = rest.sample(N_TOP5, random_state=c.SEED).assign(sample="top5")
    return pd.concat([a, b])


def get(url):
    while True:
        r = requests.get(url, timeout=30, headers={"Accept": "application/vnd.github+json",
                                                   "X-GitHub-Api-Version": "2022-11-28",
                                                   "User-Agent": "msr-research-check"})
        if r.status_code in (403, 429):
            wait = max(30, int(r.headers.get("x-ratelimit-reset", time.time() + 600)) - time.time() + 5)
            print(f"rate limit, waiting {wait:.0f} s", flush=True)
            time.sleep(wait)
            continue
        return r


def timeline(repo, number):
    url, out = f"https://api.github.com/repos/{repo}/issues/{number}/timeline?per_page=100", []
    while url:
        r = get(url)
        if r.status_code != 200:
            return r.status_code, out
        out += r.json()
        url = r.links.get("next", {}).get("url")
    return 200, out


def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    mid = (p + z * z / (2 * n)) / d
    return [float(mid - h), float(mid + h)]


def main():
    m = first_pass(pd.read_csv(c.RESULTS / "metrics" / "issue_metrics.csv", low_memory=False))
    ev = pd.read_csv(c.PROC / "events_v2.csv", low_memory=False)
    out = c.out_dir("crossref_check")
    path = out / "crossref_sample.csv"
    done = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["full_name", "number"])
    seen = set(zip(done.full_name, done.number))
    rows = done.to_dict("records")
    counts = m[m.state == "closed"].pattern.value_counts()
    for r in samples(m).itertuples():
        if (r.full_name, r.number) in seen:
            continue
        status, live = timeline(r.full_name, r.number)
        closed = str(pd.Timestamp(r.closed_at).strftime("%Y-%m-%dT%H:%M:%SZ"))
        old = Counter(x["event"] for x in live if (x.get("created_at") or x.get("submitted_at") or "") < CUTOFF)
        stored = ev[(ev.full_name == r.full_name) & (ev.number == r.number) & (ev.timestamp < CUTOFF)]
        stored = Counter(stored.event)
        cross = [x["created_at"] for x in live if x["event"] == "cross-referenced"]
        n_cross = old.pop("cross-referenced", 0)
        rows.append({"sample": r.sample, "full_name": r.full_name, "number": r.number, "http_status": status,
                     "live_crossrefs_total": n_cross,
                     "live_crossrefs_before_close": sum(t <= closed for t in cross),
                     "other_events_match": old == stored,
                     "other_events_difference": json.dumps({"live_only": dict(old - stored), "stored_only": dict(stored - old)})
                     if old != stored else "",
                     "pattern_unique_in_dataset": bool(counts[r.pattern] == 1), "checked_at": pd.Timestamp.now("UTC").isoformat()})
        pd.DataFrame(rows).to_csv(path, index=False)
        time.sleep(0.5)

    d = pd.DataFrame(rows)
    keys = set(zip(samples(m).full_name, samples(m).number))
    d = d[np.array([k in keys for k in zip(d.full_name, d.number)]) & (d.http_status == 200).to_numpy()]
    res = {"requests_authenticated": False, "cutoff": CUTOFF}
    for name, s in d.groupby("sample"):
        k, n = int((s.live_crossrefs_before_close > 0).sum()), len(s)
        res[name] = {"n": n, "with_crossref_before_close": k, "share": k / n, "share_ci95_wilson": wilson(k, n),
                     "crossrefs_before_close": int(s.live_crossrefs_before_close.sum()),
                     "other_events_match": int(s.other_events_match.astype(bool).sum()),
                     "affected_already_unique": int(((s.live_crossrefs_before_close > 0) & s.pattern_unique_in_dataset.astype(bool)).sum()),
                     "not_unique": int((~s.pattern_unique_in_dataset.astype(bool)).sum()),
                     "not_unique_affected": int(((s.live_crossrefs_before_close > 0) & ~s.pattern_unique_in_dataset.astype(bool)).sum())}
    (out / "crossref_summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.exit(main())
