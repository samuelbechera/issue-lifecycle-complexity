"""RQ3: Is issue lifecycle complexity associated with issue lifetime?

A. Correlations (closed issues; primary lifetime = closed_at - created_at)
B. Lifetime by the most frequent lifecycle patterns (closed issues)
C. Repository dependence: pooled within-repository rank correlation (v1 method),
   per-repository correlations + random-effects meta-analysis, stratified test,
   linear mixed model with repository random intercept
D. Survival analysis on ALL issues (open = right-censored at collection):
   Kaplan-Meier, log-rank, time-varying Cox model (cumulative lifecycle events
   up to time t, no future information), stratified by repository; PH check with
   the interaction x(t)*log t evaluated at the event time of each risk set and
   hazard ratios per window of issue age (cox_tv.py; corrected 2026-11-25, see
   paper_v2/audit/AUDIT_CHANGELOG.md); recent vs. earlier activity; landmarks.
E. Sensitivity analyses.
Outputs: results/rq3/*
"""
from __future__ import annotations

import sys
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from lifelines import CoxTimeVaryingFitter, KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test
from scipy.stats import kruskal, pearsonr, spearmanr
from statsmodels.duration.hazard_regression import PHReg

import common as c
import cox_tv

sys.path.insert(0, str(c.V1_SRC))
import analyze_data as v1a                       # noqa: E402  (v1 Dunn, unchanged)
import analyze_rq3_sensitivity as v1s            # noqa: E402  (v1 stratified test, unchanged)

warnings.filterwarnings("ignore", category=RuntimeWarning)
METRICS = ["event_count", "distinct_event_types", "pattern_length", "reopen_count", "comment_count",
           "pattern_diversity", "event_count_nolabel", "event_count_human"]


def boot_spearman(x, y, groups, n=c.N_BOOT, seed=c.SEED):
    """95% CI: issue-level bootstrap and repository-cluster bootstrap."""
    rng = np.random.default_rng(seed)
    x, y = np.asarray(x), np.asarray(y)
    idx_all = np.arange(len(x))
    issue_b, cluster_b = [], []
    labels = np.asarray(groups)
    uniq = np.unique(labels)
    members = {g: np.where(labels == g)[0] for g in uniq}
    for _ in range(n):
        i = rng.choice(idx_all, len(idx_all))
        issue_b.append(spearmanr(x[i], y[i]).statistic)
        pick = rng.choice(uniq, len(uniq))
        j = np.concatenate([members[g] for g in pick])
        cluster_b.append(spearmanr(x[j], y[j]).statistic)
    q = lambda v: (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5)))
    return q(issue_b), q(cluster_b)


def correlations(cl, life_col, label, boot=True):
    rows = []
    for m_ in METRICS:
        x, y = cl[m_], cl[life_col]
        s = spearmanr(x, y); p = pearsonr(x, y); pl = pearsonr(np.log1p(x), np.log1p(y))
        row = {"population": label, "lifetime": life_col, "metric": m_, "n": len(cl),
               "spearman_rho": s.statistic, "spearman_p": s.pvalue,
               "rho_ci95_fisher": "{:.3f}–{:.3f}".format(*c.fisher_ci(s.statistic, len(cl))),
               "pearson_r_raw": p.statistic, "pearson_p_raw": p.pvalue,
               "pearson_r_log1p": pl.statistic, "pearson_p_log1p": pl.pvalue}
        if boot:
            (a, b), (ca, cb) = boot_spearman(x, y, cl.full_name)
            row.update({"rho_ci95_boot_issue": f"{a:.3f}–{b:.3f}", "rho_ci95_boot_repository": f"{ca:.3f}–{cb:.3f}"})
        rows.append(row)
    df = pd.DataFrame(rows)
    df["spearman_p_holm"] = c.holm(df.spearman_p)
    return df


def meta_analysis(per):
    """DerSimonian-Laird random effects on Fisher z of per-repository rho."""
    per = per[per.n > 3].copy()
    z = np.arctanh(per.rho.clip(-0.999, 0.999)); v = 1 / (per.n - 3); w = 1 / v
    zf = (w * z).sum() / w.sum(); Q = (w * (z - zf) ** 2).sum(); k = len(per)
    tau2 = max(0.0, (Q - (k - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    ws = 1 / (v + tau2); zr = (ws * z).sum() / ws.sum(); se = np.sqrt(1 / ws.sum())
    i2 = max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0
    pred_se = np.sqrt(se ** 2 + tau2)
    return {"k": k, "pooled_rho_random": float(np.tanh(zr)), "ci95": [float(np.tanh(zr - 1.96 * se)), float(np.tanh(zr + 1.96 * se))],
            "prediction_interval95": [float(np.tanh(zr - 1.96 * pred_se)), float(np.tanh(zr + 1.96 * pred_se))],
            "tau2": float(tau2), "I2": float(i2), "Q": float(Q)}


def pattern_groups(cl, col, top_n=5):
    top = list(cl[col].value_counts().sort_index(kind="stable").sort_values(ascending=False, kind="stable").head(top_n).index)
    g = cl[col].where(cl[col].isin(top), "Other")
    order = top + ["Other"]
    samples = [cl.loc[g == k, "lifetime_hours"].to_numpy() for k in order]
    H, p = kruskal(*samples)
    n = len(cl)
    desc = pd.DataFrame([{"pattern_group": k, "n": int((g == k).sum()), "median_lifetime_h": float(np.median(s)),
                          "q1_h": float(np.percentile(s, 25)), "q3_h": float(np.percentile(s, 75)),
                          "largest_repo_share": float(cl[g == k].full_name.value_counts(normalize=True).iloc[0]),
                          "repositories": int(cl[g == k].full_name.nunique())} for k, s in zip(order, samples)])
    dunn = pd.DataFrame(v1a.calculate_dunn({k: list(s) for k, s in zip(order, samples)}))
    v1_frame = pd.DataFrame({"repository": cl.full_name.to_numpy(), "group": g.to_numpy(), "lifetime_hours": cl.lifetime_hours.to_numpy()})
    strat = v1s.stratified_test(v1_frame, order, permutations=c.N_PERM, seed=c.SEED)
    peta = v1s.partial_eta_squared(v1_frame, order)
    per_repo = []
    for name, sub in v1_frame.groupby("repository"):
        cnt = sub.group.value_counts(); keep = [k for k in order if cnt.get(k, 0) >= 5]
        if len(keep) >= 2:
            h, pp = kruskal(*[sub.loc[sub.group == k, "lifetime_hours"] for k in keep])
            per_repo.append({"repository": name, "groups": len(keep), "n": int(sub.group.isin(keep).sum()), "H": h, "p": pp})
    per_repo = pd.DataFrame(per_repo)
    if len(per_repo):
        per_repo["p_holm"] = c.holm(per_repo.p)
    test = {"pattern_column": col, "H": float(H), "df": len(order) - 1, "p": float(p), "n": n,
            "epsilon_squared": c.epsilon_squared(H, n, len(order)), "stratified_Q": strat["statistic"],
            "stratified_df": strat["degrees_of_freedom"], "stratified_perm_p": strat["permutation_p"],
            "partial_eta_squared": float(peta)}
    return desc, dunn, test, per_repo


def counting_process(m, ev, lag_hours: float = 0.0):
    """(start, stop] rows with cumulative lifecycle events observed before each interval.

    lag_hours > 0: an event counts only lag_hours after it happened (removes closing-time activity)."""
    end = m.set_index(["repository_id", "number"])
    life = ev[ev.norm.isin(c.LIFECYCLE)][["repository_id", "number", "ts"]]
    rows = []
    created = end.created_at
    for (rid, num), r in end.iterrows():
        T = r.time_hours
        if not np.isfinite(T) or T <= 0:
            T = max(T, 1 / 3600) if np.isfinite(T) else np.nan
        if not np.isfinite(T):
            continue
        rows.append((rid, num, T, r.closed_event, r.full_name))
    base = pd.DataFrame(rows, columns=["repository_id", "number", "T", "event", "full_name"])
    lt = life.merge(base, on=["repository_id", "number"])
    lt = lt.merge(m[["repository_id", "number", "created_at"]], on=["repository_id", "number"])
    lt["t"] = (pd.to_datetime(lt.ts, utc=True) - pd.to_datetime(lt.created_at, utc=True)).dt.total_seconds() / 3600
    lt = lt[lt.t >= 0]
    lt["t"] = lt.t + lag_hours
    lt = lt[(lt.t >= 0) & (lt.t < lt["T"])]
    cp = []
    times = lt.groupby(["repository_id", "number"]).t.apply(lambda s: np.sort(s.to_numpy()))
    for r in base.itertuples(index=False):
        ts = times.get((r.repository_id, r.number), np.array([]))
        cuts = np.unique(ts[ts > 0])
        n0 = int((ts == 0).sum())                     # events at creation (templates, bots) count from t = 0
        start, count = 0.0, n0
        for t in cuts:
            cp.append((r.repository_id, r.number, r.full_name, start, t, 0, count))
            count += int((ts == t).sum()); start = t
        cp.append((r.repository_id, r.number, r.full_name, start, r.T, int(r.event), count))
    d = pd.DataFrame(cp, columns=["repository_id", "number", "full_name", "start", "stop", "event", "cum_events"])
    d["id"] = d.repository_id.astype(str) + "#" + d.number.astype(str)
    d["log_cum"] = np.log1p(d.cum_events)
    return d


def recent_old_process(m, ev, window_h, lag_hours=0.0):
    """(start, stop] rows with two covariates: log(1 + lifecycle events of the last window_h hours) and
    log(1 + lifecycle events before that). lag_hours as in counting_process."""
    d = counting_process(m, ev, lag_hours)
    base = d.groupby("id").agg(T=("stop", "max"), event=("event", "max"), full_name=("full_name", "first"),
                               repository_id=("repository_id", "first"), number=("number", "first")).reset_index()
    life = ev[ev.norm.isin(c.LIFECYCLE)][["repository_id", "number", "ts"]]
    life = life.merge(m[["repository_id", "number", "created_at"]], on=["repository_id", "number"])
    life["t"] = (life.ts - life.created_at).dt.total_seconds() / 3600
    life = life[life.t >= 0]
    times = (life.t + lag_hours).groupby([life.repository_id, life.number]).apply(lambda s: np.sort(s.to_numpy()))
    rows = []
    for r in base.itertuples(index=False):
        t = times.get((r.repository_id, r.number), np.array([]))
        t = t[t < r.T]
        cuts = np.unique(np.concatenate([t, t + window_h]))
        b = np.concatenate([[0.0], cuts[(cuts > 0) & (cuts < r.T)], [r.T]])
        n = np.searchsorted(t, b[:-1], side="right")
        o = np.searchsorted(t + window_h, b[:-1], side="right")
        for j in range(len(b) - 1):
            rows.append((r.id, r.full_name, b[j], b[j + 1], int(r.event and j == len(b) - 2),
                         np.log1p(n[j] - o[j]), np.log1p(o[j])))
    return pd.DataFrame(rows, columns=["id", "full_name", "start", "stop", "event", "log_recent", "log_old"])


def age_dependence(cp, lag, reps=200):
    """Hazard ratio as a function of issue age: correct log-t interaction and age windows (see cox_tv.py)."""
    rs = cox_tv.risk_sets(cp)
    names = sorted(cp.full_name.unique())
    b, _ = cox_tv.interaction_fit(rs)
    est = np.array([cox_tv.interaction_fit(rs, w)[0] for w in cox_tv.bootstrap_weights(names, reps, c.SEED)])

    def q(v):
        return [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]

    ages = {"1h": 1.0, "24h": 24.0, "7d": 168.0, "30d": 720.0, "365d": 8760.0}
    inter = {"log_cum_coef": float(b[0]), "log_cum_x_logt_coef": float(b[1]), "log_cum_x_logt_HR": float(np.exp(b[1])),
             "log_cum_x_logt_coef_ci95_repo_bootstrap": q(est[:, 1]),
             "log_cum_x_logt_HR_ci95_repo_bootstrap": q(np.exp(est[:, 1])), "bootstrap_reps": reps}
    for k, h in ages.items():
        if h >= lag:
            inter[f"HR_at_{k}"] = float(np.exp(b[0] + b[1] * np.log(h)))
            inter[f"HR_at_{k}_ci95_repo_bootstrap"] = q(np.exp(est[:, 0] + est[:, 1] * np.log(h)))
    win = []
    for name, lo, hi in cox_tv.WINDOWS:
        if hi <= lag:
            continue
        w = cox_tv.window_rows(cp, lo, hi)
        rw = cox_tv.risk_sets(w)
        beta = cox_tv.constant_fit(rw)
        bs = np.exp([cox_tv.constant_fit(rw, x) for x in cox_tv.bootstrap_weights(names, reps, c.SEED)])
        win.append({"lag_h": lag, "window": name, "lo_h": lo, "hi_h": hi, "at_risk_issues": int(w.id.nunique()),
                    "closures": int(w.event.sum()), "HR": float(np.exp(beta)), "ci_low": q(bs)[0], "ci_high": q(bs)[1]})
    return inter, win


def survival(m, ev, out):
    res = {}
    # Kaplan-Meier (all issues)
    km_rows = []
    def km(name, sub):
        f = KaplanMeierFitter().fit(sub.time_hours, sub.closed_event, label=name)
        sf = f.survival_function_.reset_index()
        sf.columns = ["time_hours", "survival"]
        sf["group"] = name
        km_rows.append(sf)
        return {"group": name, "n": len(sub), "closed": int(sub.closed_event.sum()), "censored": int((1 - sub.closed_event).sum()),
                "km_median_h": float(f.median_survival_time_), "S_24h": float(f.predict(24)), "S_7d": float(f.predict(168)),
                "S_30d": float(f.predict(720)), "S_365d": float(f.predict(8760))}
    km_summary = [km("all issues", m)] + [km(f"group {g}", s) for g, s in m.groupby("group")] + \
                 [km(st, s) for st, s in m[m.group == "B"].groupby("stratum")]
    pd.DataFrame(km_summary).to_csv(out / "rq3_km_summary.csv", index=False)
    # KM by repository
    per_repo_km = [km(r, s) for r, s in m.groupby("full_name")]
    pd.DataFrame(per_repo_km).to_csv(out / "rq3_km_by_repository.csv", index=False)
    pd.concat(km_rows).to_csv(out / "rq3_km_curves.csv", index=False)
    b = m[m.group == "B"]
    lr = multivariate_logrank_test(b.time_hours, b.stratum, b.closed_event)
    lr_repo = multivariate_logrank_test(m.time_hours, m.full_name, m.closed_event)
    res["logrank_language_strata_groupB"] = {"chi2": float(lr.test_statistic), "df": int(b.stratum.nunique() - 1), "p": float(lr.p_value),
                                             "note": "issue-level test; ignores clustering in repositories (exploratory)"}
    res["logrank_repositories"] = {"chi2": float(lr_repo.test_statistic), "df": int(m.full_name.nunique() - 1), "p": float(lr_repo.p_value)}

    # time-varying Cox: hazard of closure vs cumulative lifecycle events up to t
    cp = counting_process(m, ev)
    cp.to_csv(out / "rq3_counting_process.csv.gz", index=False, compression="gzip")

    def fit(d, cols, strata=True):
        mod = PHReg(d.stop.to_numpy(), d[cols].to_numpy(), status=d.event.to_numpy(), entry=d.start.to_numpy(),
                    strata=d.full_name.to_numpy() if strata else None)
        return mod.fit()

    def cluster_boot(d, cols, strata=True, reps=300, seed=c.SEED):
        """Repository-cluster bootstrap of the coefficients (statsmodels gives no robust SE with entry times)."""
        rng = np.random.default_rng(seed)
        parts = {k: g for k, g in d.groupby("full_name")}
        names = np.array(list(parts))
        est = []
        for b in range(reps):
            pick = rng.choice(names, len(names))
            bd = pd.concat([parts[n].assign(full_name=f"{n}#{i}") for i, n in enumerate(pick)], ignore_index=True)
            try:
                est.append(fit(bd, cols, strata).params)
            except Exception:
                continue
        est = np.array(est)
        return est

    def describe_fit(f, est, cols, label):
        outd = {"model": label, "intervals": int(len(f.model.endog)), "bootstrap_reps": int(len(est))}
        ci = f.conf_int()
        for j, col in enumerate(cols):
            outd[f"{col}_coef"] = float(f.params[j]); outd[f"{col}_HR"] = float(np.exp(f.params[j]))
            outd[f"{col}_HR_ci95_model"] = [float(np.exp(ci[j][0])), float(np.exp(ci[j][1]))]
            outd[f"{col}_p_model"] = float(f.pvalues[j])
            if len(est):
                outd[f"{col}_HR_ci95_repo_bootstrap"] = [float(np.exp(np.percentile(est[:, j], 2.5))),
                                                         float(np.exp(np.percentile(est[:, j], 97.5)))]
                outd[f"{col}_boot_share_coef_gt0"] = float((est[:, j] > 0).mean())
        return outd

    models = []
    f = fit(cp, ["log_cum"]); est = cluster_boot(cp, ["log_cum"])
    res["cox_time_varying_stratified"] = describe_fit(f, est, ["log_cum"], "PHReg, strata=repository, covariate log1p(cumulative lifecycle events up to t)")
    res["cox_time_varying_stratified"].update({"issues": int(cp.id.nunique()), "closures": int(cp.event.sum())})
    models.append(res["cox_time_varying_stratified"])
    # PH check: covariate x log(time), evaluated at the event time of each risk set, and age windows
    res["ph_check_time_interaction"], windows = age_dependence(cp, 0.0)
    # lagged covariate (activity in the last 1 h / 24 h before t not counted)
    for lag in (1.0, 24.0):
        cpl = counting_process(m, ev, lag_hours=lag)
        fl = fit(cpl, ["log_cum"]); el = cluster_boot(cpl, ["log_cum"], reps=200)
        dl = describe_fit(fl, el, ["log_cum"], f"lagged {lag:g} h")
        res[f"cox_time_varying_lag_{lag:g}h"] = dl; models.append(dl)
        res[f"ph_check_lag_{lag:g}h"], wl = age_dependence(cpl, lag)
        windows += wl
    res["age_windows"] = windows
    pd.DataFrame(windows).to_csv(out / "rq3_cox_age_windows.csv", index=False)
    # recent vs. earlier activity (exploratory, added 2026-11-25 after the correction of the interaction)
    ro = []
    for lag in (0.0, 1.0, 24.0):
        for wh in (168.0, 720.0):
            dro = recent_old_process(m, ev, wh, lag)
            fr = fit(dro, ["log_recent", "log_old"]); er = cluster_boot(dro, ["log_recent", "log_old"], reps=200)
            row = {"lag_h": lag, "recent_window_h": wh, "intervals": len(dro)}
            for j, k in enumerate(("recent", "old")):
                row[f"HR_{k}"] = float(np.exp(fr.params[j]))
                row[f"HR_{k}_low"], row[f"HR_{k}_high"] = (float(np.exp(np.percentile(er[:, j], x))) for x in (2.5, 97.5))
            ro.append(row)
    res["recent_vs_old"] = ro
    pd.DataFrame(ro).to_csv(out / "rq3_cox_recent_vs_old.csv", index=False)
    # landmarks: activity accumulated by age L and the closure rate after L (issues still open at L)
    lm = []
    last = cp.groupby("id").agg(T=("stop", "max"), closed=("event", "max"))
    for L in (24.0, 168.0, 720.0, 8760.0):
        w = cp[(cp.start <= L) & (cp.stop > L)].copy()
        w["event"] = w.id.map(last.closed); w["stop"] = w.id.map(last["T"]) - L; w["start"] = 0.0
        fl = fit(w, ["log_cum"]); el = cluster_boot(w, ["log_cum"], reps=200)
        lm.append({"landmark_h": L, "n": len(w), "closures": int(w.event.sum()), "HR": float(np.exp(fl.params[0])),
                   "ci_low": float(np.exp(np.percentile(el[:, 0], 2.5))), "ci_high": float(np.exp(np.percentile(el[:, 0], 97.5)))})
    res["landmarks"] = lm
    pd.DataFrame(lm).to_csv(out / "rq3_cox_landmarks.csv", index=False)
    # cross-check with lifelines (model-based SE)
    ctv = CoxTimeVaryingFitter().fit(cp[["id", "start", "stop", "event", "log_cum", "full_name"]], id_col="id",
                                     event_col="event", start_col="start", stop_col="stop", strata=["full_name"])
    s = ctv.summary.loc["log_cum"]
    res["cox_crosscheck_lifelines"] = {"HR": float(s["exp(coef)"]), "HR_ci95": [float(s["exp(coef) lower 95%"]), float(s["exp(coef) upper 95%"])],
                                       "p": float(s["p"]), "se": "model-based"}
    # unstratified (repository differences not removed)
    f0 = fit(cp, ["log_cum"], strata=False); e0 = cluster_boot(cp, ["log_cum"], strata=False, reps=200)
    res["cox_time_varying_unstratified"] = describe_fit(f0, e0, ["log_cum"], "PHReg, no strata"); models.append(res["cox_time_varying_unstratified"])
    pd.DataFrame(models).to_csv(out / "rq3_cox_models.csv", index=False)
    # per-repository time-varying Cox
    rows = []
    for name, sub in cp.groupby("full_name"):
        if sub.event.sum() < 10:
            continue
        try:
            f = CoxTimeVaryingFitter().fit(sub[["id", "start", "stop", "event", "log_cum"]], id_col="id", event_col="event",
                                           start_col="start", stop_col="stop")
            r = f.summary.loc["log_cum"]
            rows.append({"repository": name, "issues": sub.id.nunique(), "closures": int(sub.event.sum()), "HR": r["exp(coef)"],
                         "ci95_low": r["exp(coef) lower 95%"], "ci95_high": r["exp(coef) upper 95%"], "p": r["p"]})
        except Exception as e:                           # recorded, not hidden
            rows.append({"repository": name, "error": type(e).__name__})
    pr = pd.DataFrame(rows)
    if "p" in pr:
        ok = pr.p.notna(); pr.loc[ok, "p_holm"] = c.holm(pr.loc[ok, "p"])
    pr.to_csv(out / "rq3_cox_tv_by_repository.csv", index=False)
    return res


def main():
    c.check_inputs()
    iss, ev, repos, labels = c.load()
    m = pd.read_csv(c.RESULTS / "metrics" / "issue_metrics.csv")
    for col in ("created_at", "closed_at", "censored_at"):
        m[col] = pd.to_datetime(m[col], utc=True)
    out = c.out_dir("rq3")
    cl = m[m.state == "closed"].copy()
    summary = {"closed_issues": len(cl), "all_issues": len(m)}

    # A. correlations
    corr = correlations(cl, "lifetime_hours", "closed issues (primary)")
    corr.to_csv(out / "rq3_correlations.csv", index=False)

    # C. within-repository (v1 method for the two v1 metrics) + per-repo + meta-analysis + mixed model
    v1c = v1s.correlations(pd.DataFrame({"repository": cl.full_name, "event_count": cl.event_count,
                                         "distinct_event_types": cl.distinct_event_types, "lifetime_hours": cl.lifetime_hours}))
    pd.DataFrame(v1c).to_csv(out / "rq3_within_repository_v1method.csv", index=False)
    per, meta = [], {}
    for m_ in METRICS[:4]:
        rows = []
        for name, g in cl.groupby("full_name"):
            if len(g) >= 10 and g[m_].nunique() > 1:
                s = spearmanr(g[m_], g.lifetime_hours)
                rows.append({"metric": m_, "repository": name, "group": g.group.iloc[0], "stratum": g.stratum.iloc[0],
                             "n": len(g), "rho": s.statistic, "p": s.pvalue})
        r = pd.DataFrame(rows); r["p_holm"] = c.holm(r.p); per.append(r)
        meta[m_] = meta_analysis(r)
    pd.concat(per).to_csv(out / "rq3_per_repository_spearman.csv", index=False)
    summary["meta_analysis_random_effects"] = meta
    mix = []
    for m_ in ("event_count", "distinct_event_types"):
        d = cl.assign(y=np.log(cl.lifetime_hours.clip(lower=1 / 60)), x=np.log1p(cl[m_]))
        f = smf.mixedlm("y ~ x", d, groups=d.full_name).fit(reml=True)
        mix.append({"metric": m_, "model": "log(lifetime h) ~ log1p(metric) + (1|repository)", "n": len(d),
                    "coef": f.params["x"], "ci95_low": f.conf_int().loc["x", 0], "ci95_high": f.conf_int().loc["x", 1],
                    "p": f.pvalues["x"], "repo_variance": float(f.cov_re.iloc[0, 0]), "residual_variance": float(f.scale),
                    "lifetime_factor_per_doubling_of_1plus_metric": float(2 ** f.params["x"])})
    pd.DataFrame(mix).to_csv(out / "rq3_mixed_model.csv", index=False)

    # B. pattern groups (primary + v1-rule patterns)
    for col, tag in (("pattern", "primary"), ("pattern_v1", "v1_rules")):
        desc, dunn, test, per_repo = pattern_groups(cl, col)
        desc.to_csv(out / f"rq3_pattern_groups_{tag}.csv", index=False)
        dunn.to_csv(out / f"rq3_pattern_dunn_{tag}.csv", index=False)
        per_repo.to_csv(out / f"rq3_pattern_kw_per_repository_{tag}.csv", index=False)
        summary[f"pattern_groups_{tag}"] = test

    # D. survival
    summary["survival"] = survival(m, ev, out)

    # E. sensitivity
    sens = [corr.assign(variant="primary")]
    sens.append(correlations(cl, "lifetime_v1_hours", "closed, v1 lifetime rule", boot=False).assign(variant="v1_lifetime"))
    nd = cl[cl.is_discussion == 0]
    sens.append(correlations(nd, "lifetime_hours", "closed, without discussion conversions", boot=False).assign(variant="no_discussions"))
    for g_, sub in cl.groupby("group"):
        sens.append(correlations(sub, "lifetime_hours", f"closed, group {g_}", boot=False).assign(variant=f"group_{g_}"))
    v1m = cl.assign(event_count=cl.event_count_v1, distinct_event_types=cl.distinct_event_types_v1)
    sens.append(correlations(v1m, "lifetime_v1_hours", "closed, v1 metrics + v1 lifetime", boot=False).assign(variant="v1_metrics_and_lifetime"))
    pd.concat(sens).to_csv(out / "rq3_sensitivity_correlations.csv", index=False)
    loo = []
    for name in cl.full_name.unique():
        sub = cl[cl.full_name != name]
        loo.append({"left_out": name, "rho_event_count": spearmanr(sub.event_count, sub.lifetime_hours).statistic,
                    "rho_distinct": spearmanr(sub.distinct_event_types, sub.lifetime_hours).statistic})
    pd.DataFrame(loo).to_csv(out / "rq3_leave_one_repository_out.csv", index=False)
    c.write_json(out / "rq3_summary.json", summary)
    print(corr[["metric", "spearman_rho", "rho_ci95_boot_repository", "pearson_r_raw"]].to_string())
    for k in ("cox_time_varying_stratified", "ph_check_time_interaction", "cox_time_varying_lag_1h", "cox_time_varying_lag_24h",
              "ph_check_lag_24h", "age_windows", "recent_vs_old", "landmarks", "cox_crosscheck_lifelines", "cox_time_varying_unstratified"):
        print(k, summary["survival"][k])


if __name__ == "__main__":
    main()
