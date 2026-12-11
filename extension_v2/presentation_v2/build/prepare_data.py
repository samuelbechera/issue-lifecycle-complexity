"""Collect the numbers shown in the presentation from the final, audited results.

Reads only: extension_v2/results/** (and paper_v2/tables/numbers_used.json)
Writes only: extension_v2/presentation_v2/build/deck_data.json

No statistic is re-estimated: values are copied from the stored results; the only computations are
descriptive (medians per group, shares) and evaluating the stored Cox model HR(t) = exp(b0 + b1 ln t)
at chosen ages.

Run (project root):
  extension_v2\\.venv-analysis\\Scripts\\python.exe -X utf8 extension_v2\\presentation_v2\\build\\prepare_data.py
"""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parent
EXT = HERE.parent.parent
RES = EXT / "results"

m = pd.read_csv(RES / "metrics" / "issue_metrics.csv")
cl = m[m.state == "closed"]
top = pd.read_csv(RES / "rq1" / "rq1_top20_patterns.csv")
r1 = json.load(open(RES / "rq1" / "rq1_summary.json", encoding="utf-8"))
sens = pd.read_csv(RES / "rq1" / "rq1_sensitivity_summary.csv").set_index("variant")
cls = pd.read_csv(RES / "rq2_validation" / "classifications_A_B.csv")
agree = pd.read_csv(RES / "rq2_validation" / "agreement_summary.csv")
sv = pd.read_csv(RES / "rq2_validation" / "rq2_sensitivity_by_classification.csv")
gee = pd.read_csv(RES / "rq2_validation" / "rq2_gee_by_classification.csv")
corr = pd.read_csv(RES / "rq3" / "rq3_correlations.csv").set_index("metric")
r3 = json.load(open(RES / "rq3" / "rq3_summary.json", encoding="utf-8"))
per = pd.read_csv(RES / "rq3" / "rq3_per_repository_spearman.csv")
km = pd.read_csv(RES / "rq3" / "rq3_km_summary.csv").set_index("group")
within = pd.read_csv(RES / "rq3" / "rq3_within_repository_v1method.csv").set_index(["metric", "scope"])

D = {}
# dataset
D["dataset"] = {"repositories": int(m.full_name.nunique()), "issues": len(m), "closed": len(cl),
                "open": int((m.state == "open").sum()),
                "events": int(pd.read_csv(RES / "audit" / "audit_event_types.csv").events.sum()),
                "strata": {s: int((m[(m.group == "B") & (m.stratum == s)]).shape[0]) for s in
                           ["C++", "Go", "Java", "JavaScript/TypeScript", "Python", "Rust"]},
                "additional": int((m.group == "A").sum()),
                "median_life_closed_h": round(float(cl.lifetime_hours.median()), 1),
                "km_median_h": round(float(km.loc["all issues", "km_median_h"]), 1)}
# RQ1
D["rq1"] = {"top5": [{"pattern": r.pattern, "n": int(r.issues), "share_pct": round(100 * r.share, 1),
                      "ci": [round(100 * r.ci95_low_repo_bootstrap, 1), round(100 * r.ci95_high_repo_bootstrap, 1)]}
                     for _, r in top.head(5).iterrows()],
            "distinct": r1["profile"]["distinct_patterns"], "once": r1["profile"]["patterns_once"],
            "unique_share_pct": round(100 * r1["profile"]["issues_with_unique_pattern_share"], 1),
            "top5_pct": round(100 * r1["profile"]["top5"], 1),
            "cramers_v": round(r1["repository_test"]["cramers_v"], 2), "perm_p": round(r1["repository_test"]["p_permutation"], 4),
            "collapsed_top1_pct": round(100 * sens.loc["collapsed_repeats", "top1"], 1),
            "collapsed_top2_pct": round(100 * (sens.loc["collapsed_repeats", "top2"] - sens.loc["collapsed_repeats", "top1"]), 1),
            "collapsed_top1": sens.loc["collapsed_repeats", "top1_pattern"],
            "unique_range_pct": [round(100 * sens.issues_with_unique_pattern_share.min(), 1),
                                 round(100 * sens.issues_with_unique_pattern_share.max(), 1)]}
# primary-representation shares of the two patterns compared on the robustness slide
vc = cl.pattern.value_counts(normalize=True)
vcc = cl.pattern_collapsed.value_counts(normalize=True)
D["rq1"]["flip"] = {"COMMENT": [round(100 * vc["CREATE -> COMMENT -> CLOSE"], 1), round(100 * vcc["CREATE -> COMMENT -> CLOSE"], 1)],
                    "LABEL->COMMENT": [round(100 * vc["CREATE -> LABEL -> COMMENT -> CLOSE"], 1),
                                       round(100 * vcc["CREATE -> LABEL -> COMMENT -> CLOSE"], 1)]}
# RQ2
a = agree.set_index("comparison").loc["A (extended) vs B (all issues, incl. Unknown)"]
d2 = cl.merge(cls[["full_name", "number", "consensus_merged", "A_ext"]], on=["full_name", "number"])
allA = m.merge(cls[["full_name", "number", "A_ext"]], on=["full_name", "number"])
types = ["Bug", "Feature/Enhancement", "Documentation", "Question", "Other"]
sp = sv[sv.variant == "consensus_merged_FE"].set_index("metric")
rr = lambda v, o, t: gee[(gee.variant == v) & (gee.outcome == o) & (gee.type_vs_Bug == t)].iloc[0]
q = rr("consensus_merged_FE", "event_count", "Question")
fe = rr("consensus_merged_FE", "event_count", "Feature/Enhancement")
feb = rr("B_alternative_merged_FE", "event_count", "Feature/Enhancement")
v9 = ["A_original_extended", "A_labels_only", "B_alternative", "B_strong_evidence", "consensus_A_and_B",
      "consensus_merged_FE", "A_original_merged_FE", "B_alternative_merged_FE", "unambiguous_labels_A_and_B"]
gq = gee[gee.variant.isin(v9) & (gee.type_vs_Bug == "Question")]
D["rq2"] = {"A_typed_all_pct": round(100 * (allA.A_ext != "Unknown").mean(), 1),
            "agreement_pct": round(100 * a.percent_agreement, 1), "kappa": round(a.cohen_kappa, 2),
            "kappa_ci": a.kappa_ci95_repo_bootstrap,
            "consensus_typed": int((d2.consensus_merged != "Unknown").sum()),
            "consensus_typed_pct": round(100 * (d2.consensus_merged != "Unknown").mean(), 1),
            "unknown_pct": round(100 * (d2.consensus_merged == "Unknown").mean(), 1),
            "medians": {t: [float(d2[d2.consensus_merged == t].event_count.median()),
                            float(d2[d2.consensus_merged == t].event_count_nolabel.median())] for t in types},
            "n": {t: int((d2.consensus_merged == t).sum()) for t in types},
            "eta2H": round(sp.loc["event_count", "epsilon_squared"], 3),
            "eta2H_nolabel": round(sp.loc["event_count_nolabel", "epsilon_squared"], 3),
            "partial_eta2": round(sp.loc["event_count", "partial_eta_squared"], 3),
            "strat_p_nolabel": round(sp.loc["event_count_nolabel", "stratified_p_holm"], 3),
            "rr_question": [round(q.rate_ratio, 2), round(q.ci95_low, 2), round(q.ci95_high, 2)],
            "rr_question_range": [round(gq.rate_ratio.min(), 2), round(gq.rate_ratio.max(), 2)],
            "rr_fe_consensus": [round(fe.rate_ratio, 2), round(fe.ci95_low, 2), round(fe.ci95_high, 2)],
            "rr_fe_B": [round(feb.rate_ratio, 2), round(feb.ci95_low, 2), round(feb.ci95_high, 2)]}
# RQ3
me = r3["meta_analysis_random_effects"]["event_count"]
pe = per[per.metric == "event_count"].sort_values("rho")
g = cl.assign(e=cl.event_count.clip(upper=15)).groupby("e").lifetime_hours.agg(["size", "median"])
s = r3["survival"]
ph = s["ph_check_time_interaction"]
win = pd.DataFrame(s["age_windows"])
ro = pd.DataFrame(s["recent_vs_old"])
ages = [("< 1 h", "0-1h"), ("1–24 h", "1-24h"), ("1–7 dní", "1-7d"), ("7–30 dní", "7-30d"), ("30 dní–1 rok", "30-365d"), ("> 1 rok", ">365d")]


def hr(lag, w):
    g = win[(win.lag_h == lag) & (win.window == w)]
    return round(float(g.HR.iloc[0]), 2) if len(g) else None


def split(lag):
    r = ro[(ro.lag_h == lag) & (ro.recent_window_h == 720)].iloc[0]
    return {k: round(float(r[k]), 2) for k in ("HR_recent", "HR_recent_low", "HR_recent_high", "HR_old", "HR_old_low", "HR_old_high")}


D["rq3"] = {"rho": round(corr.loc["event_count", "spearman_rho"], 2), "rho_ci": corr.loc["event_count", "rho_ci95_boot_repository"],
            "within": round(within.loc[("event_count", "pooled_within_repository"), "spearman_rho"], 2),
            "meta": round(me["pooled_rho_random"], 2), "meta_ci": [round(x, 2) for x in me["ci95"]],
            "I2": round(me["I2"], 2), "pi": [round(x, 2) for x in me["prediction_interval95"]],
            "per_repo": [{"repo": r.repository.split("/")[1] if not r.repository.endswith("/core") else "vue core",
                          "rho": round(r.rho, 2)} for r in pe.itertuples()],
            "life_by_events": [{"events": ("15+" if int(i) == 15 else str(int(i))), "n": int(r["size"]),
                                "median_h": round(float(r["median"]), 1)} for i, r in g.iterrows()],
            "km_median_h": round(float(km.loc["all issues", "km_median_h"]), 1),
            "S24": round(100 * km.loc["all issues", "S_24h"], 1), "S30d": round(100 * km.loc["all issues", "S_30d"], 1),
            "S1y": round(100 * km.loc["all issues", "S_365d"], 1),
            "hr": round(s["cox_time_varying_stratified"]["log_cum_HR"], 2),
            "hr_ci": [round(x, 2) for x in s["cox_time_varying_stratified"]["log_cum_HR_ci95_repo_bootstrap"]],
            "hr_lag1": round(s["cox_time_varying_lag_1h"]["log_cum_HR"], 2),
            "hr_lag24": round(s["cox_time_varying_lag_24h"]["log_cum_HR"], 2),
            "hr_lag24_ci": [round(x, 2) for x in s["cox_time_varying_lag_24h"]["log_cum_HR_ci95_repo_bootstrap"]],
            "beta1": round(ph["log_cum_x_logt_coef"], 2),
            "hr_w": [{"age": lab, "no_lag": hr(0, w), "lag1": hr(1, w), "lag24": hr(24, w)} for lab, w in ages],
            "split": split(0), "split_lag24": split(24)}
(HERE / "deck_data.json").write_text(json.dumps(D, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: (v if k != "rq3" else {kk: vv for kk, vv in v.items() if kk not in ("per_repo", "life_by_events")}) for k, v in D.items()},
                 ensure_ascii=False, indent=0)[:4000])
