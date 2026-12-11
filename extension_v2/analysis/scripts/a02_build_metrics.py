"""Step 2: lifecycle reconstruction and complexity metrics per issue.

Output: results/metrics/issue_metrics.csv (one row per issue, 5 682)
        results/metrics/metrics_meta.json
Definitions: analysis/METRIC_DEFINITIONS.md
"""
from __future__ import annotations

import json

import pandas as pd

import common as c

MS = {"MENTION", "SUBSCRIBE"}


def discussion_variant(tokens):
    """Closing via conversion to a discussion as one token (LOCK/CONVERT at the end merged)."""
    if "CONVERT_TO_DISCUSSION" not in tokens:
        return tokens, "CLOSE"
    t = list(tokens)
    while t and t[-1] in ("LOCK", "CONVERT_TO_DISCUSSION"):
        t.pop()
    return t, "CLOSE_AS_DISCUSSION"


def main():
    c.check_inputs()
    iss, ev, repos, labels = c.load()
    by_issue = {k: g for k, g in ev.groupby(["repository_id", "number"])}
    empty = ev.iloc[0:0]
    rows = []
    for issue in iss.itertuples(index=False):
        e = by_issue.get((issue.repository_id, issue.number), empty)
        toks, final, post, kept = c.reconstruct(issue, e, "v2")
        toks_v1, final_v1, post_v1, kept_v1 = c.reconstruct(issue, e, "v1")
        life = [t for t in toks if t in c.LIFECYCLE]
        life_v1 = [t for t in toks_v1 if t in c.V1_LIFECYCLE]
        kept_life = kept[kept.norm.isin(c.LIFECYCLE)]
        # tie groups (same timestamp) for the tie-order sensitivity analysis
        tie_ids = kept.groupby("ts", sort=True).ngroup().tolist() if len(kept) else []
        d_toks, d_final = discussion_variant(toks)
        alt = kept.sort_values(["ts", "norm"], kind="stable")
        closes_final = int(((e.event == "closed") & (e.ts >= issue.closed_at - pd.Timedelta(seconds=c.CLOSE_TOLERANCE_S))
                            & (e.ts <= issue.closed_at + pd.Timedelta(seconds=c.CLOSE_TOLERANCE_S))).sum()) if issue.state == "closed" else 0
        rows.append({
            "repository_id": issue.repository_id, "full_name": issue.full_name, "number": issue.number,
            "group": issue.group, "stratum": issue.stratum, "state": issue.state, "state_reason": issue.state_reason,
            "created_at": issue.created_at, "closed_at": issue.closed_at, "censored_at": issue.censored_at,
            "lifetime_hours": issue.lifetime_hours, "lifetime_v1_hours": issue.lifetime_v1_hours,
            "observed_hours": issue.observed_hours,
            "time_hours": issue.lifetime_hours if issue.state == "closed" else issue.observed_hours,
            "closed_event": int(issue.state == "closed"),
            "labels_count": issue.labels_count, "type_name": issue.type_name, "author_association": issue.author_association,
            "state_at_24h": issue.state_at_24h, "state_at_48h": issue.state_at_48h,
            # primary complexity (v2 rules)
            "event_count": len(life), "distinct_event_types": len(set(life)),
            "pattern_length": len(toks), "pattern_diversity": round(c.entropy_bits(life), 6),
            "reopen_count": life.count("REOPEN"), "comment_count": life.count("COMMENT"),
            "label_events": sum(t in ("LABEL", "UNLABEL") for t in life),
            "event_count_nolabel": sum(t not in ("LABEL", "UNLABEL") for t in life),
            "event_count_human": int((~kept_life.is_bot).sum()),
            "aux_count": sum(t in c.AUX for t in toks), "post_close_events": post,
            "final_close_entries": closes_final,
            "is_discussion": int("CONVERT_TO_DISCUSSION" in toks or (e.event == "converted_to_discussion").any()),
            # v1 control variant
            "event_count_v1": len(life_v1), "distinct_event_types_v1": len(set(life_v1)),
            # patterns (closed: ... -> CLOSE, open: ... -> OPEN)
            "pattern": c.pattern_string(toks, final),
            "pattern_v1": c.pattern_string(toks_v1, final_v1),
            "pattern_no_ms": c.pattern_string([t for t in toks if t not in MS], final),
            "pattern_no_aux": c.pattern_string([t for t in toks if t not in c.AUX], final),
            "pattern_collapsed": c.pattern_string(c.collapse(toks), final),
            "pattern_both": c.pattern_string(c.collapse([t for t in toks if t not in MS]), final),
            "pattern_discussion": c.pattern_string(d_toks, d_final),
            "pattern_tie_alpha": c.pattern_string(list(alt.norm), final),
            "pattern_first_pass": c.pattern_string(list(kept[kept.collection_pass != 2].norm), final),
            "crossref_count": int((kept.collection_pass == 2).sum()),
            "tokens_json": json.dumps(toks), "tie_ids_json": json.dumps(tie_ids),
        })
    m = pd.DataFrame(rows)
    out = c.out_dir("metrics")
    m.to_csv(out / "issue_metrics.csv", index=False)
    c.write_json(out / "metrics_meta.json", {"issues": len(m), "closed": int((m.state == "closed").sum()),
                                             "rules": "see analysis/METRIC_DEFINITIONS.md", **c.environment()})
    cl = m[m.state == "closed"]
    print("issues", len(m), "closed", len(cl), "median event_count", cl.event_count.median(),
          "distinct patterns (closed)", cl.pattern.nunique())


if __name__ == "__main__":
    main()
