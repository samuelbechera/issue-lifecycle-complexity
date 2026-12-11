"""Step 1: audit of dataset v2 before the analysis (read-only).

Outputs: results/audit/audit_summary.json, audit_by_repository.csv,
         audit_event_types.csv, audit_flags.csv
"""
from __future__ import annotations

import json

import pandas as pd

import common as c


def main():
    integrity = c.check_inputs()
    iss, ev, repos, labels = c.load()
    out = c.out_dir("audit")
    closed, open_ = iss[iss.state == "closed"], iss[iss.state == "open"]
    val = pd.read_csv(c.RESULTS / "validation" / "full" / "checks.csv").set_index("check_id")

    flags = {
        "converted_to_discussion (T10)": int(val.loc["T10", "count"]),
        "closed minus reopened != 1 (T11)": int(val.loc["T11", "count"]),
        "v1 lifetime != primary (I19)": int(val.loc["I19", "count"]),
        "closed_by not derivable (I20)": int(val.loc["I20", "count"]),
        "comments != commented events (T13)": int(val.loc["T13", "count"]),
        "events before creation (T07)": int(val.loc["T07", "count"]),
        "last closed event > 5 s after closed_at (T09)": int(val.loc["T09", "count"]),
        "issues with tied timestamps (T14)": int(val.loc["T14", "count"]),
        "events after closed_at (T08)": int(val.loc["T08", "count"]),
    }
    summary = {
        **integrity,
        "repositories": int(iss.full_name.nunique()), "issues": len(iss), "events": len(ev),
        "closed": len(closed), "open": len(open_),
        "state_reason_closed": closed.state_reason.fillna("null").value_counts().to_dict(),
        "state_reason_open": open_.state_reason.fillna("null").value_counts().to_dict(),
        "issues_with_labels": int((iss.labels_count > 0).sum()),
        "issues_with_native_type": int(iss.type_name.notna().sum()),
        "native_types": iss.type_name.value_counts().to_dict(),
        "lifetime_hours_closed": closed.lifetime_hours.describe().round(3).to_dict(),
        "open_observed_days": (open_.observed_hours / 24).describe().round(1).to_dict(),
        "open_with_closed_at": int(open_.closed_at.notna().sum()),
        "open_with_lifetime": int(open_.lifetime_hours.notna().sum()),
        "timelines_ok": int((iss.timeline_status == 200).sum()),
        "title_emails_masked": int(iss.title_emails_masked.fillna(0).sum()),
        "events_without_timestamp": int(ev.ts.isna().sum()),
        "bot_event_share": round(float(ev.is_bot.mean()), 4),
        "validation_flags": flags,
        "validation_severity": pd.read_csv(c.RESULTS / "validation" / "full" / "checks.csv").severity.value_counts().to_dict(),
    }
    c.write_json(out / "audit_summary.json", summary)

    per = iss.groupby(["group", "stratum", "full_name"]).agg(
        issues=("number", "size"), closed=("state", lambda s: int((s == "closed").sum())),
        open=("state", lambda s: int((s == "open").sum())), with_labels=("labels_count", lambda s: int((s > 0).sum())),
        native_type=("type_name", lambda s: int(s.notna().sum())), timeline_events=("timeline_n_events", "sum"),
        median_lifetime_h=("lifetime_hours", "median")).reset_index()
    per.to_csv(out / "audit_by_repository.csv", index=False)

    et = ev.groupby(["event", "norm"]).size().rename("events").reset_index()
    et["class_v2"] = et.norm.map(lambda n: "lifecycle" if n in c.LIFECYCLE else
                                 ("auxiliary" if n in c.AUX else ("close/reopen" if n in ("CLOSE", "REOPEN") else "unclassified")))
    et.loc[et.norm == "REOPEN", "class_v2"] = "lifecycle"
    et["class_v1"] = ev.groupby(["event", "norm"]).norm_v1.first().map(
        lambda n: "lifecycle" if n in c.V1_LIFECYCLE else ("auxiliary" if n in c.V1_AUX else
                                                           ("close" if n == "CLOSE" else "unclassified (not counted)"))).values
    et.sort_values("events", ascending=False).to_csv(out / "audit_event_types.csv", index=False)
    pd.DataFrame([{"flag": k, "issues_or_events": v} for k, v in flags.items()]).to_csv(out / "audit_flags.csv", index=False)
    print(json.dumps({k: summary[k] for k in ("repositories", "issues", "events", "closed", "open")}))


if __name__ == "__main__":
    main()
