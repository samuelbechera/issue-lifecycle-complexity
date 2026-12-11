"""Agreement of the second collection pass with the unauthenticated live check (added 2026-11-26).

The cross-references of the second pass (data/processed/full/crossrefs_v2.csv, collected with a
classic token by src/collect_crossrefs_v2.py) are compared per issue with the counts of the
unauthenticated live check of a10_crossref_check.py (results/crossref_check/crossref_sample.csv):
  * all cross-references stored for the issue vs. all cross-references created before 2026-11-12,
  * cross-references before closure.
Offline: reads only stored files.

Output: results/crossref_check/second_pass_agreement.json
"""
from __future__ import annotations

import json

import pandas as pd

import common as c


def main():
    out = c.out_dir("crossref_check")
    s = pd.read_csv(out / "crossref_sample.csv")
    s = s[s.http_status == 200]
    x = pd.read_csv(c.PROC / "crossrefs_v2.csv", low_memory=False)
    iss = pd.read_csv(c.PROC / "issues_v2.csv", usecols=["full_name", "number", "closed_at"])
    x = x.merge(iss, on=["full_name", "number"], how="left")
    x["before_close"] = pd.to_datetime(x.timestamp, utc=True) <= pd.to_datetime(x.closed_at, utc=True)
    per = x.groupby(["full_name", "number"]).agg(stored_total=("event", "size"),
                                                 stored_before_close=("before_close", "sum")).reset_index()
    d = s.merge(per, on=["full_name", "number"], how="left").fillna({"stored_total": 0, "stored_before_close": 0})
    res = {"issues_compared": int(len(d)),
           "same_total": int((d.stored_total == d.live_crossrefs_total).sum()),
           "same_before_close": int((d.stored_before_close == d.live_crossrefs_before_close).sum()),
           "crossrefs_live_total": int(d.live_crossrefs_total.sum()),
           "crossrefs_stored_total": int(d.stored_total.sum()),
           "differences": d.loc[(d.stored_total != d.live_crossrefs_total) |
                                (d.stored_before_close != d.live_crossrefs_before_close),
                                ["full_name", "number", "live_crossrefs_total", "stored_total"]].to_dict("records")}
    c.write_json(out / "second_pass_agreement.json", res)
    print(json.dumps({k: v for k, v in res.items() if k != "differences"}))


if __name__ == "__main__":
    main()
