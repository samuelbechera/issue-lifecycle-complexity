"""Step 0: the v2 implementation of the v1 reconstruction rule must reproduce v1.

Applies common.reconstruct(rule="v1") to the original v1 data (data/issues.csv,
data/events.csv, read-only) and compares the patterns, event_count and
distinct_event_types with the published data/issue_patterns.csv.
Output: results/metrics/v1_rule_reproduction.json. Exits with an error on mismatch.
"""
from __future__ import annotations

import sys

import pandas as pd

import common as c


def main():
    c.check_inputs()
    iss = pd.read_csv(c.V1_DATA / "issues.csv")
    ev = pd.read_csv(c.V1_DATA / "events.csv")
    pat = pd.read_csv(c.V1_DATA / "issue_patterns.csv").set_index(["repository", "issue_number"])
    iss["created_at"] = pd.to_datetime(iss.created_at, utc=True)
    iss["closed_at"] = pd.to_datetime(iss.closed_at, utc=True)
    iss["state"] = "closed"
    ev["ts"] = pd.to_datetime(ev.created_at, utc=True)
    ev["seq"] = range(len(ev))                       # stored order = API order (v1 stable sort)
    ev["event"] = ev.event_type
    ev["norm"] = ev.event_type.map(c.v2_normalize)
    ev["norm_v1"] = ev.event_type.map(c.v1_normalize)
    groups = {k: g for k, g in ev.groupby(["repository", "issue_number"])}
    same_pattern = same_metrics = 0
    for i in iss.itertuples():
        toks, final, _, _ = c.reconstruct(i, groups[(i.repository, i.issue_number)], "v1")
        life = [t for t in toks if t in c.V1_LIFECYCLE]
        ref = pat.loc[(i.repository, i.issue_number)]
        same_pattern += c.pattern_string(toks, final) == ref.pattern
        same_metrics += len(life) == ref.event_count and len(set(life)) == ref.distinct_event_types
    result = {"issues": len(iss), "patterns_identical": same_pattern, "metrics_identical": same_metrics}
    c.write_json(c.out_dir("metrics") / "v1_rule_reproduction.json", result)
    print(result)
    if same_pattern != len(iss) or same_metrics != len(iss):
        sys.exit("v1 rule NOT reproduced")


if __name__ == "__main__":
    main()
