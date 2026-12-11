"""Comparison of the original study (v1) and dataset v2.

v1 values are read from the original result files in data/ (read-only, nothing
is recomputed or changed). v2 values are read from results/.
Output: results/v1_v2/v1_v2_comparison.csv
"""
from __future__ import annotations

import json

import pandas as pd

import common as c


def main():
    c.check_inputs()
    D = c.V1_DATA
    v1p = pd.read_csv(D / "issue_patterns.csv")
    v1kw = pd.read_csv(D / "kruskal_results.csv").set_index("metric")
    v1corr = pd.read_csv(D / "rq3_sensitivity_correlations.csv")
    v1pat = pd.read_csv(D / "rq3_pattern_lifetime_kruskal.csv").iloc[0]
    v1ov = pd.read_csv(D / "rq3_sensitivity_overall.csv").set_index("analysis")
    v1events = len(pd.read_csv(D / "events.csv"))

    R = c.RESULTS
    m = pd.read_csv(R / "metrics" / "issue_metrics.csv")
    cl = m[m.state == "closed"]
    rq1 = json.loads((R / "rq1" / "rq1_summary.json").read_text())
    rq1n = pd.read_csv(R / "rq1" / "rq1_named_patterns.csv").set_index("pattern")
    rq2 = pd.read_csv(R / "rq2" / "rq2_kruskal.csv")
    rq3 = pd.read_csv(R / "rq3" / "rq3_correlations.csv").set_index("metric")
    rq3w = pd.read_csv(R / "rq3" / "rq3_within_repository_v1method.csv")
    rq3s = json.loads((R / "rq3" / "rq3_summary.json").read_text())
    sens = pd.read_csv(R / "rq3" / "rq3_sensitivity_correlations.csv")
    km = pd.read_csv(R / "rq3" / "rq3_km_summary.csv").set_index("group")

    v1_vc = v1p.pattern.value_counts()
    v1_n = len(v1p)
    def v1_share(p): return v1_vc.get(p, 0) / v1_n
    def w(scope, metric, frame):
        return float(frame[(frame.scope == scope) & (frame.metric == metric)].spearman_rho.iloc[0])
    kw = lambda src, lvl, met, col: rq2[(rq2.source == src) & (rq2.level == lvl) & (rq2.metric == met)][col].iloc[0]
    v1m_row = sens[(sens.variant == "v1_metrics_and_lifetime") & (sens.metric == "event_count")].iloc[0]
    rows = [
        ("Design", "repositories", 7, 31, "v2: 24 new (6 language strata) + the 7 original"),
        ("Design", "issues analysed", v1_n, len(m), "v1: closed only; v2: 4 827 closed + 855 open"),
        ("Design", "closed issues", v1_n, len(cl), ""),
        ("Design", "timeline events", v1events, int(pd.read_csv(c.PROC / "events_v2.csv", usecols=["seq"]).shape[0]), ""),
        ("Design", "sampling", "≤ 500 most recent items per repo, closed only", "random ≤ 200 per repo from the 2024 cohort, all states", "not comparable populations"),
        ("Design", "lifetime rule", "last closed event", "closed_at − created_at (v1 rule as control)", ""),
        ("RQ1", "distinct patterns (closed)", int(v1_vc.size), rq1["profile"]["distinct_patterns"], ""),
        ("RQ1", "share of issues with a unique pattern", (v1_vc == 1).sum() / v1_n, rq1["profile"]["issues_with_unique_pattern_share"], ""),
        ("RQ1", "most frequent pattern", v1_vc.index[0], "CREATE -> COMMENT -> CLOSE", "same pattern"),
        ("RQ1", "share CREATE→COMMENT→CLOSE", v1_share("CREATE -> COMMENT -> CLOSE"), rq1n.loc["CREATE→COMMENT→CLOSE", "share"], ""),
        ("RQ1", "share CREATE→CLOSE", v1_share("CREATE -> CLOSE"), rq1n.loc["CREATE→CLOSE", "share"], ""),
        ("RQ1", "share CREATE→LABEL→CLOSE", v1_share("CREATE -> LABEL -> CLOSE"), rq1n.loc["CREATE→LABEL→CLOSE", "share"], ""),
        ("RQ1", "share CREATE→COMMENT→COMMENT→CLOSE", v1_share("CREATE -> COMMENT -> COMMENT -> CLOSE"), rq1n.loc["CREATE→COMMENT→COMMENT→CLOSE", "share"], ""),
        ("RQ1", "top-2 coverage", v1_vc.iloc[:2].sum() / v1_n, rq1["profile"]["top2"], ""),
        ("RQ1", "top-5 coverage", v1_vc.iloc[:5].sum() / v1_n, rq1["profile"]["top5"], ""),
        ("RQ1", "share with REOPEN", v1p.pattern.str.contains("REOPEN").mean(), rq1n.loc["any pattern with REOPEN", "share"], ""),
        ("RQ1", "share with discussion conversion", v1p.pattern.str.contains("CONVERT_TO_DISCUSSION").mean(), rq1n.loc["any pattern with CONVERT_TO_DISCUSSION", "share"], ""),
        ("RQ2", "issues with a type (closed)", "115 / 681 (16.9 %)",
         f"{int((pd.read_csv(R / 'rq2' / 'issue_types_v2.csv').merge(cl[['repository_id','number']]).extended_type != 'Unknown').sum())} / {len(cl)}",
         "v2 extended = native > label rules > title prefix (automatic)"),
        ("RQ2", "KW event_count: H / Holm p / ε²", f"{v1kw.loc['event_count','kruskal_h']:.2f} / {v1kw.loc['event_count','holm_adjusted_p']:.3f} / {v1kw.loc['event_count','epsilon_squared']:.3f}",
         f"{kw('label_type','fine','event_count','H'):.2f} / {kw('label_type','fine','event_count','p_holm'):.1e} / {kw('label_type','fine','event_count','epsilon_squared'):.3f}",
         "v2 label-based (fine level), 6 types with n ≥ 20"),
        ("RQ2", "KW distinct_event_types: H / Holm p / ε²", f"{v1kw.loc['distinct_event_types','kruskal_h']:.2f} / {v1kw.loc['distinct_event_types','holm_adjusted_p']:.3f} / {v1kw.loc['distinct_event_types','epsilon_squared']:.3f}",
         f"{kw('label_type','fine','distinct_event_types','H'):.2f} / {kw('label_type','fine','distinct_event_types','p_holm'):.1e} / {kw('label_type','fine','distinct_event_types','epsilon_squared'):.3f}", ""),
        ("RQ2", "within-repository effect (partial η², event_count)", "not computed in v1",
         f"{kw('label_type','fine','event_count','partial_eta_squared'):.3f}", "stratified by repository"),
        ("RQ3", "Spearman ρ event_count vs lifetime", w("all_issues_ignoring_repository", "event_count", v1corr), rq3.loc["event_count", "spearman_rho"], ""),
        ("RQ3", "Spearman ρ distinct_event_types vs lifetime", w("all_issues_ignoring_repository", "distinct_event_types", v1corr), rq3.loc["distinct_event_types", "spearman_rho"], ""),
        ("RQ3", "pooled within-repository ρ (event_count)", w("pooled_within_repository", "event_count", v1corr), w("pooled_within_repository", "event_count", rq3w), "same v1 method"),
        ("RQ3", "pooled within-repository ρ (distinct types)", w("pooled_within_repository", "distinct_event_types", v1corr), w("pooled_within_repository", "distinct_event_types", rq3w), ""),
        ("RQ3", "ρ event_count with v1 metric + v1 lifetime rules", w("all_issues_ignoring_repository", "event_count", v1corr), float(v1m_row.spearman_rho), "v2 data, v1 rules"),
        ("RQ3", "pattern groups KW ε² (top-5 + Other)", float(v1pat.epsilon_squared), rq3s["pattern_groups_primary"]["epsilon_squared"], ""),
        ("RQ3", "pattern groups stratified partial η²", float(v1ov.loc["stratified_all_repositories", "effect_size"]), rq3s["pattern_groups_primary"]["partial_eta_squared"], ""),
        ("RQ3", "median lifetime of closed issues (h)", float(v1p.lifetime_hours.median()), float(cl.lifetime_hours.median()), "closed only; biased by design in v1"),
        ("RQ3", "Kaplan-Meier median lifetime, all issues (h)", "not possible (no open issues)", float(km.loc["all issues", "km_median_h"]), "open issues censored"),
        ("RQ3", "time-varying Cox HR per log1p(cumulative events)", "not computed", rq3s["survival"]["cox_time_varying_stratified"]["log_cum_HR"], "strata = repository"),
    ]
    df = pd.DataFrame(rows, columns=["area", "quantity", "v1", "v2", "note"])
    out = c.out_dir("v1_v2")
    df.to_csv(out / "v1_v2_comparison.csv", index=False)
    print(df.to_string())


if __name__ == "__main__":
    main()
