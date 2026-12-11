"""Supplementary analyses (NOT research questions; context for RQ1-RQ3).

A. First 24 / 48 hours (related to RQ3): activity measured only in [0, L];
   landmark analysis on issues still open at L (no future information).
B. Closure reasons (completed / not_planned / duplicate).
C. Repository profiles and language strata (descriptive; 4 repositories per stratum).
Outputs: results/supplementary/*
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from lifelines import AalenJohansenFitter, CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import proportional_hazard_test
from scipy.stats import kruskal

import common as c

warnings.filterwarnings("ignore")
LANDMARKS = (24, 48)


def early_features(m, ev, iss):
    """Activity in [0, L] per issue; for issues closed before L the window ends at closure."""
    author = iss.set_index(["repository_id", "number"]).author_id_hash
    e = ev.merge(m[["repository_id", "number", "created_at", "closed_at", "state"]], on=["repository_id", "number"])
    e["t"] = (e.ts - pd.to_datetime(e.created_at, utc=True)).dt.total_seconds() / 3600
    e = e[e.t >= 0]
    e["author"] = [author.get((r, n)) for r, n in zip(e.repository_id, e.number)]
    closed_t = (pd.to_datetime(m.closed_at, utc=True) - pd.to_datetime(m.created_at, utc=True)).dt.total_seconds() / 3600
    T = dict(zip(zip(m.repository_id, m.number), closed_t.where(m.state == "closed")))
    e["T"] = [T.get((r, n)) for r, n in zip(e.repository_id, e.number)]
    e = e[~((e.event == "closed") & e["T"].notna() & ((e.t - e["T"]).abs() * 3600 <= c.CLOSE_TOLERANCE_S))]
    e = e[e["T"].isna() | (e.t < e["T"])]                     # nothing after the final closure
    e["life"] = e.norm.isin(c.LIFECYCLE)
    e["nonauthor_comment"] = (e.event == "commented") & (e.actor_id_hash != e.author)
    rows = []
    feats = m[["repository_id", "number", "full_name", "group", "stratum", "state", "time_hours", "closed_event",
               "state_reason", "state_at_24h", "state_at_48h"]].copy()
    g = e.groupby(["repository_id", "number"])
    first_c = e[e.nonauthor_comment].groupby(["repository_id", "number"]).t.min()
    first_l = e[(e.event == "labeled") & (e.t > 1 / 60)].groupby(["repository_id", "number"]).t.min()
    key = list(zip(feats.repository_id, feats.number))
    feats["t_first_nonauthor_comment"] = [first_c.get(k, np.nan) for k in key]
    feats["t_first_triage_label"] = [first_l.get(k, np.nan) for k in key]
    feats["t0_events"] = [int(x) for x in pd.Series(key).map(e[e.t <= 1 / 60].groupby(["repository_id", "number"]).size()).fillna(0)]
    for L in LANDMARKS:
        w = e[e.t <= L]
        agg = w.groupby(["repository_id", "number"]).agg(
            ev=("life", "sum"), com=("event", lambda s: int((s == "commented").sum())),
            nonauthor_com=("nonauthor_comment", "sum"), labels=("event", lambda s: int((s == "labeled").sum())),
            types=("norm", lambda s: s[s.isin(c.LIFECYCLE)].nunique()), bot=("is_bot", "sum"))
        for col in agg.columns:
            feats[f"{col}_{L}h"] = [int(agg[col].get(k, 0)) for k in key]
    return feats


def landmark(feats, L, out):
    risk = feats[feats[f"state_at_{L}h"] == "open"].copy()
    risk["residual_h"] = risk.time_hours - L
    risk = risk[risk.residual_h > 0]
    risk["log_ev"] = np.log1p(risk[f"ev_{L}h"])
    risk["any_nonauthor_comment"] = (risk[f"nonauthor_com_{L}h"] > 0).astype(int)
    risk["any_label"] = (risk[f"labels_{L}h"] > 0).astype(int)
    risk["any_bot"] = (risk[f"bot_{L}h"] > 0).astype(int)
    res = {"landmark_h": L, "risk_set": len(risk), "closed_after_L": int(risk.closed_event.sum()),
           "excluded_closed_before_L": int((feats[f"state_at_{L}h"] == "closed").sum())}
    models = {}
    for name, cols in (("univariable", ["log_ev"]), ("multivariable", ["log_ev", "any_nonauthor_comment", "any_label", "any_bot"])):
        d = risk[["residual_h", "closed_event", "full_name", *cols]]
        f = CoxPHFitter().fit(d, duration_col="residual_h", event_col="closed_event", strata=["full_name"],
                              robust=True)
        sm = f.summary[["coef", "exp(coef)", "exp(coef) lower 95%", "exp(coef) upper 95%", "p"]]
        sm.assign(model=name, landmark_h=L).to_csv(out / f"landmark_{L}h_{name}.csv")
        try:
            ph = proportional_hazard_test(f, d, time_transform="rank")
            ph_tab = ph.summary.assign(model=name, landmark_h=L)
            ph_tab.to_csv(out / f"landmark_{L}h_{name}_ph_test.csv")
            ph_min_p = float(ph_tab.p.min())
        except Exception as ex:
            ph_min_p = f"failed: {type(ex).__name__}"
        models[name] = {"terms": {k: {"HR": float(v["exp(coef)"]), "ci95": [float(v["exp(coef) lower 95%"]), float(v["exp(coef) upper 95%"])],
                                      "p": float(v["p"])} for k, v in sm.iterrows()},
                        "concordance": float(f.concordance_index_), "ph_test_min_p": ph_min_p,
                        "se": "robust sandwich; strata = repository"}
    res["models"] = models
    # KM by activity category in [0, L]
    cats = pd.cut(risk[f"ev_{L}h"], [-1, 0, 2, 5, np.inf], labels=["0", "1–2", "3–5", "≥6"])
    curves, med = [], []
    for k in ["0", "1–2", "3–5", "≥6"]:
        sub = risk[cats == k]
        if len(sub) < 10:
            continue
        f = KaplanMeierFitter().fit(sub.residual_h, sub.closed_event)
        sf = f.survival_function_.reset_index(); sf.columns = ["residual_h", "survival"]; sf["category"] = k
        curves.append(sf)
        med.append({"landmark_h": L, "events_in_window": k, "n": len(sub), "closed": int(sub.closed_event.sum()),
                    "km_median_residual_h": float(f.median_survival_time_), "S_30d_after_L": float(f.predict(720))})
    pd.concat(curves).to_csv(out / f"landmark_{L}h_km_curves.csv", index=False)
    pd.DataFrame(med).to_csv(out / f"landmark_{L}h_km_by_activity.csv", index=False)
    return res


def main():
    c.check_inputs()
    iss, ev, repos, labels = c.load()
    m = pd.read_csv(c.RESULTS / "metrics" / "issue_metrics.csv")
    types = pd.read_csv(c.RESULTS / "rq2" / "issue_types_v2.csv")[["repository_id", "number", "extended_type"]]
    out = c.out_dir("supplementary")
    summary = {}

    # A. early activity
    feats = early_features(m, ev, iss)
    feats.to_csv(out / "early_activity_features.csv", index=False)
    desc = []
    for L in LANDMARKS:
        for st, g in feats.groupby(f"state_at_{L}h"):
            desc.append({"landmark_h": L, "state_at_L": st, "issues": len(g), **{f"median_{k}": float(g[f"{k}_{L}h"].median())
                         for k in ("ev", "com", "nonauthor_com", "labels", "types")},
                         "share_any_nonauthor_comment": float((g[f"nonauthor_com_{L}h"] > 0).mean()),
                         "share_any_label": float((g[f"labels_{L}h"] > 0).mean())})
    pd.DataFrame(desc).to_csv(out / "early_activity_by_state.csv", index=False)
    per_repo_state = feats.groupby("full_name").agg(issues=("number", "size"),
        closed_before_24h=("state_at_24h", lambda s: float((s == "closed").mean())),
        closed_before_48h=("state_at_48h", lambda s: float((s == "closed").mean()))).reset_index()
    per_repo_state.to_csv(out / "early_state_by_repository.csv", index=False)
    # time to first non-author comment / triage label (KM; censored at closure or collection)
    ttf = []
    for col, label in (("t_first_nonauthor_comment", "first non-author comment"), ("t_first_triage_label", "first label after 1 min")):
        obs = feats[col].notna()
        dur = feats[col].where(obs, feats.time_hours)
        f = KaplanMeierFitter().fit(dur.clip(lower=1e-6), obs.astype(int))
        ttf.append({"measure": label, "issues": len(feats), "observed": int(obs.sum()), "km_median_h": float(f.median_survival_time_),
                    "share_within_24h": float(1 - f.predict(24)), "share_within_48h": float(1 - f.predict(48))})
    pd.DataFrame(ttf).to_csv(out / "time_to_first_activity.csv", index=False)
    summary["landmarks"] = {f"{L}h": landmark(feats, L, out) for L in LANDMARKS}
    summary["time_to_first_activity"] = ttf

    # B. closure reasons
    cl = m[m.state == "closed"].copy()
    reason_repo = pd.crosstab(cl.full_name, cl.state_reason, normalize="index").reset_index()
    reason_repo.to_csv(out / "closure_reasons_by_repository.csv", index=False)
    rr = []
    for reason, g in cl.groupby("state_reason"):
        rr.append({"state_reason": reason, "n": len(g), "repositories": g.full_name.nunique(),
                   "median_lifetime_h": g.lifetime_hours.median(), "median_event_count": g.event_count.median(),
                   "median_distinct_types": g.distinct_event_types.median(), "median_comment_count": g.comment_count.median(),
                   "share_CREATE_CLOSE": float((g.pattern == "CREATE -> CLOSE").mean()),
                   "share_discussion": float(g.is_discussion.mean())})
    pd.DataFrame(rr).to_csv(out / "closure_reasons_summary.csv", index=False)
    import sys
    sys.path.insert(0, str(c.V1_SRC))
    import analyze_rq3_sensitivity as v1s
    tests = []
    two = cl[cl.state_reason.isin(["completed", "not_planned"])]
    for metric in ("event_count", "distinct_event_types", "lifetime_hours"):
        H, p = kruskal(*[g[metric] for _, g in two.groupby("state_reason")])
        fr = pd.DataFrame({"repository": two.full_name.to_numpy(), "group": two.state_reason.to_numpy(), "lifetime_hours": two[metric].to_numpy()})
        st = v1s.stratified_test(fr, ["completed", "not_planned"], permutations=2000, seed=c.SEED)
        tests.append({"metric": metric, "groups": "completed vs not_planned", "n": len(two), "H": H, "p": p,
                      "epsilon_squared": c.epsilon_squared(H, len(two), 2), "stratified_perm_p": st["permutation_p"],
                      "partial_eta_squared": v1s.partial_eta_squared(fr, ["completed", "not_planned"]),
                      "median_completed": two[two.state_reason == "completed"][metric].median(),
                      "median_not_planned": two[two.state_reason == "not_planned"][metric].median()})
    t = pd.DataFrame(tests); t["p_holm"] = c.holm(t.p); t["stratified_p_holm"] = c.holm(t.stratified_perm_p)
    t.to_csv(out / "closure_reasons_tests.csv", index=False)
    # cumulative incidence (Aalen-Johansen), open issues censored
    m2 = m.copy()
    m2["cause"] = m2.state_reason.map({"completed": 1, "not_planned": 2, "duplicate": 3}).where(m2.state == "closed", 0).fillna(0).astype(int)
    cif = []
    for code, name in ((1, "completed"), (2, "not_planned")):
        aj = AalenJohansenFitter(calculate_variance=False, seed=c.SEED).fit(m2.time_hours.clip(lower=1e-6), m2.cause, event_of_interest=code)
        cf = aj.cumulative_density_.reset_index(); cf.columns = ["time_hours", "cif"]; cf["cause"] = name
        cif.append(cf)
    pd.concat(cif).to_csv(out / "closure_cumulative_incidence.csv", index=False)

    # C. repository profiles + language strata
    rq1 = pd.read_csv(c.RESULTS / "rq1" / "rq1_per_repository.csv")
    km = pd.read_csv(c.RESULTS / "rq3" / "rq3_km_by_repository.csv").rename(columns={"group": "full_name"}) \
        if (c.RESULTS / "rq3" / "rq3_km_by_repository.csv").exists() else None
    t2 = m.merge(types, on=["repository_id", "number"])
    prof = []
    for name, g in t2.groupby("full_name"):
        gc = g[g.state == "closed"]
        row = {"full_name": name, "group": g.group.iloc[0], "stratum": g.stratum.iloc[0], "issues": len(g),
               "closed": len(gc), "open": int((g.state == "open").sum()), "median_lifetime_closed_h": gc.lifetime_hours.median(),
               "median_event_count_closed": gc.event_count.median(), "median_distinct_types_closed": gc.distinct_event_types.median(),
               "share_completed": float((gc.state_reason == "completed").mean()), "share_not_planned": float((gc.state_reason == "not_planned").mean()),
               "share_typed": float((g.extended_type != "Unknown").mean()),
               **{f"share_{t_}": float((g.extended_type == t_).mean()) for t_ in ("Bug", "Feature", "Enhancement", "Documentation", "Question", "Other")}}
        prof.append(row)
    prof = pd.DataFrame(prof).merge(rq1[["full_name", "most_common_pattern", "most_common_share", "top5_coverage", "unique_share"]], on="full_name")
    if km is not None:
        prof = prof.merge(km[["full_name", "km_median_h"]], on="full_name", how="left")
    prof.to_csv(out / "repository_profiles.csv", index=False)
    b = prof[prof.group == "B"]
    lang = b.groupby("stratum").agg(repositories=("full_name", "size"), issues=("issues", "sum"),
                                    median_of_repo_median_lifetime_h=("median_lifetime_closed_h", "median"),
                                    min_repo_median_lifetime_h=("median_lifetime_closed_h", "min"),
                                    max_repo_median_lifetime_h=("median_lifetime_closed_h", "max"),
                                    median_of_repo_median_events=("median_event_count_closed", "median"),
                                    median_share_not_planned=("share_not_planned", "median")).reset_index()
    lang.to_csv(out / "language_strata_repository_level.csv", index=False)
    lang_tests = []
    for metric in ("median_lifetime_closed_h", "median_event_count_closed", "share_not_planned"):
        H, p = kruskal(*[g[metric] for _, g in b.groupby("stratum")])
        lang_tests.append({"metric (repository-level)": metric, "repositories": len(b), "strata": b.stratum.nunique(),
                           "H": H, "p": p, "epsilon_squared": c.epsilon_squared(H, len(b), b.stratum.nunique()),
                           "note": "exploratory; n = 4 repositories per stratum"})
    t = pd.DataFrame(lang_tests); t["p_holm"] = c.holm(t.p); t.to_csv(out / "language_strata_tests.csv", index=False)
    c.write_json(out / "supplementary_summary.json", summary)
    print({L: {k: v for k, v in summary["landmarks"][L].items() if k != "models"} for L in summary["landmarks"]})
    print(summary["landmarks"]["24h"]["models"]["univariable"])


if __name__ == "__main__":
    main()
