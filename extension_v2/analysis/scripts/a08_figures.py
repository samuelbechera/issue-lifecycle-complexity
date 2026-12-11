"""All figures (PNG 300 dpi + PDF) from the result tables. Light theme, one style.
Every figure: title, axis labels, legend where >= 2 series, source, filter and n.
Output: figures/{rq1,rq2,rq3,supplementary}/
"""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c

R = c.RESULTS
SRC = "Source: extension_v2 dataset (31 GitHub repositories, issues created in 2024, collected 2026-11-12/13)."


def short(p: str, width=58) -> str:
    s = p.replace("CREATE -> ", "").replace(" -> CLOSE", "").replace(" -> ", "→")
    s = "(no events)" if s in ("CLOSE", "CREATE") else s
    return s if len(s) <= width else s[: width - 1] + "…"


def rq1():
    d = c.fig_dir("rq1")
    top = pd.read_csv(R / "rq1" / "rq1_top20_patterns.csv").head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    ax.barh(range(len(top)), top.share * 100, color=c.PALETTE["blue"], height=0.62)
    err = np.vstack([(top.share - top.ci95_low_repo_bootstrap) * 100, (top.ci95_high_repo_bootstrap - top.share) * 100])
    ax.errorbar(top.share * 100, range(len(top)), xerr=err, fmt="none", ecolor=c.INK2, elinewidth=1, capsize=2)
    ax.set_yticks(range(len(top)), [f"{short(p)}  (n = {n})" for p, n in zip(top.pattern, top.issues)], fontsize=7.5)
    ax.set_xlabel("Share of closed issues (%) with 95 % repository-bootstrap CI")
    ax.set_title("RQ1: 15 most frequent lifecycle patterns (CREATE → … → CLOSE)")
    ax.grid(axis="y", visible=False)
    c.footnote(fig, SRC + " Closed issues, n = 4 827; v2 reconstruction rules. "
               "Pattern text omits the leading CREATE and trailing CLOSE.")
    c.save(fig, d / "rq1_top_patterns.png"); plt.close(fig)

    f = pd.read_csv(R / "rq1" / "rq1_pattern_frequencies.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    axes[0].loglog(f["rank"], f.issues, color=c.PALETTE["blue"], marker="o", ms=2.5, lw=1.2)
    axes[0].set_xlabel("Pattern rank (log)"); axes[0].set_ylabel("Issues with the pattern (log)")
    axes[0].set_title("Rank–frequency of patterns")
    axes[1].plot(f["rank"], f.cumulative_share * 100, color=c.PALETTE["blue"])
    axes[1].set_xscale("log"); axes[1].set_xlabel("Number of most frequent patterns (log)"); axes[1].set_ylabel("Cumulative share of issues (%)")
    axes[1].set_title("Coverage by the most frequent patterns")
    once = int((f.issues == 1).sum())
    axes[1].axhline((1 - once / f.issues.sum()) * 100, color=c.INK2, lw=1, ls="--")
    axes[1].text(1.2, (1 - once / f.issues.sum()) * 100 + 2, f"{once} patterns occur once ({once / f.issues.sum():.0%} of issues)", fontsize=7, color=c.INK2)
    fig.suptitle("RQ1: long tail of lifecycle patterns", x=0.01, ha="left", fontweight="bold")
    c.footnote(fig, SRC + f" Closed issues, n = {int(f.issues.sum())}, {len(f)} distinct patterns.")
    fig.tight_layout(rect=(0, 0, 1, 0.95)); c.save(fig, d / "rq1_long_tail.png"); plt.close(fig)

    s = pd.read_csv(R / "rq1" / "rq1_sensitivity_summary.csv")
    s = s[~s.variant.str.startswith("ties_random")]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    y = range(len(s))
    axes[0].barh(y, s.distinct_patterns, color=c.PALETTE["blue"], height=0.6); axes[0].set_xlabel("Distinct patterns")
    axes[1].barh(y, s.top5 * 100, color=c.PALETTE["blue"], height=0.6); axes[1].set_xlabel("Top-5 coverage (%)")
    axes[0].set_yticks(list(y), s.variant.str.replace("_", " "), fontsize=7.5)
    for a in axes:
        a.grid(axis="y", visible=False)
    axes[0].invert_yaxis()
    fig.suptitle("RQ1 sensitivity: pattern diversity under alternative reconstruction rules", x=0.01, ha="left", fontweight="bold")
    c.footnote(fig, SRC + " Closed issues, n = 4 827. CREATE→COMMENT→CLOSE is the most frequent pattern in every variant without "
               "merging of repeats; when consecutive repeats are merged, CREATE→LABEL→COMMENT→CLOSE becomes the most frequent.")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); c.save(fig, d / "rq1_sensitivity.png"); plt.close(fig)

    h = pd.read_csv(R / "rq1" / "rq1_heatmap_repo_x_top10.csv").set_index("full_name")
    rp = pd.read_csv(R / "rq1" / "rq1_per_repository.csv").set_index("full_name")
    h = h.loc[rp.sort_values(["group", "stratum"], ascending=[False, True]).index]
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("seq", [c.SURFACE] + c.SEQUENTIAL)
    fig, ax = plt.subplots(figsize=(8.2, 8.5))
    im = ax.imshow(h.values * 100, cmap=cmap, aspect="auto", vmin=0)
    ax.set_xticks(range(h.shape[1]), [short(p, 28) for p in h.columns], rotation=55, ha="right", fontsize=7)
    ax.set_yticks(range(h.shape[0]), [f"{n} ({c.STRATUM_ABBR[rp.loc[n, 'stratum']]}, {rp.loc[n, 'group']})" for n in h.index], fontsize=7)
    ax.grid(False)
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            v = h.values[i, j] * 100
            if v >= 5:
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=6, color="white" if v > 15 else c.INK)
    cb = fig.colorbar(im, ax=ax, shrink=0.6); cb.set_label("Share of the repository's closed issues (%)")
    ax.set_title("Repository × 10 most frequent patterns (share within repository)")
    c.footnote(fig, SRC + " Closed issues per repository (9–200). Cells ≥ 5 % labelled. Group A = original 7 repositories.")
    c.save(fig, d / "rq1_heatmap_repository_patterns.png"); plt.close(fig)


def rq2():
    d = c.fig_dir("rq2")
    t = pd.read_csv(R / "rq2" / "issue_types_v2.csv")
    m = pd.read_csv(R / "metrics" / "issue_metrics.csv")
    x = m[m.state == "closed"].merge(t[["repository_id", "number", "extended_type"]], on=["repository_id", "number"])
    order = ["Bug", "Feature", "Enhancement", "Documentation", "Question", "Other", "Unknown"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.8))
    for ax, metric, lab in ((axes[0], "event_count", "Lifecycle events before closure"),
                            (axes[1], "distinct_event_types", "Distinct lifecycle event types")):
        data = [x.loc[x.extended_type == k, metric] for k in order]
        bp = ax.boxplot(data, showfliers=False, patch_artist=True, widths=0.55, medianprops={"color": c.INK, "lw": 1.5})
        for i, b in enumerate(bp["boxes"]):
            b.set_facecolor(c.PALETTE["blue"] if order[i] != "Unknown" else "#d9d8d3"); b.set_alpha(0.85); b.set_edgecolor(c.INK2)
        ax.set_xticks(range(1, len(order) + 1), [f"{k} (n={len(v)})" for k, v in zip(order, data)], fontsize=7,
                      rotation=30, ha="right")
        ax.set_ylabel(lab)
        ax.set_ylim(bottom=0)
    fig.suptitle("RQ2: lifecycle complexity by issue type (automatic classification, preliminary)", x=0.01, ha="left", fontweight="bold")
    c.footnote(fig, SRC + " Closed issues, n = 4 827. Extended classification (native > label rules > title prefix); not manually validated. "
               "Boxes: IQR and median; whiskers 1.5 IQR; outliers hidden. Unknown (grey) excluded from tests.")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); c.save(fig, d / "rq2_complexity_by_type.png"); plt.close(fig)

    cov = pd.read_csv(R / "rq2" / "rq2_coverage_by_repository.csv")
    per = t.groupby(["full_name", "extended_source"]).size().unstack(fill_value=0)
    per = per.div(per.sum(axis=1), axis=0)[["native", "label", "title"]] * 100
    per = per.loc[cov.sort_values("extended_share").full_name]
    fig, ax = plt.subplots(figsize=(7, 7))
    left = np.zeros(len(per))
    for col, colr, lab in (("native", c.CATEGORICAL[0], "native issue type"), ("label", c.CATEGORICAL[1], "label rules"),
                           ("title", c.CATEGORICAL[2], "title prefix")):
        ax.barh(range(len(per)), per[col], left=left, color=colr, label=lab, height=0.7, edgecolor=c.SURFACE, linewidth=1)
        left += per[col].to_numpy()
    ax.set_yticks(range(len(per)), per.index, fontsize=7); ax.set_xlabel("Issues with an assigned type (%)")
    ax.set_xlim(0, 100); ax.legend(loc="lower right", title="source of the type"); ax.grid(axis="y", visible=False)
    ax.set_title("RQ2: type coverage per repository by source (all issues)")
    c.footnote(fig, SRC + " All 5 682 issues; remainder to 100 % = Unknown (no signal or ambiguous).")
    c.save(fig, d / "rq2_type_coverage.png"); plt.close(fig)


def rq3():
    d = c.fig_dir("rq3")
    m = pd.read_csv(R / "metrics" / "issue_metrics.csv"); cl = m[m.state == "closed"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.8))
    rng = np.random.default_rng(c.SEED)
    axes[0].scatter(cl.event_count + rng.uniform(-0.3, 0.3, len(cl)), cl.lifetime_hours.clip(lower=1 / 60), s=4, alpha=0.25,
                    color=c.PALETTE["blue"], linewidths=0)
    axes[0].set_yscale("log"); axes[0].set_xscale("symlog", linthresh=10)
    axes[0].set_xlabel("Lifecycle events before closure (jittered)"); axes[0].set_ylabel("Lifetime (hours, log)")
    axes[0].set_title("Issues")
    g = cl.groupby("event_count").lifetime_hours.agg(["median", "size"]).reset_index(); g = g[g["size"] >= 20]
    q = cl.groupby("event_count").lifetime_hours.quantile([.25, .75]).unstack().loc[g.event_count]
    axes[1].fill_between(g.event_count, q[0.25], q[0.75], color=c.SEQUENTIAL[1], alpha=0.7, label="interquartile range", linewidth=0)
    axes[1].plot(g.event_count, g["median"], color=c.PALETTE["blue"], marker="o", ms=4, label="median")
    axes[1].set_yscale("log"); axes[1].set_xlabel("Lifecycle events before closure"); axes[1].set_ylabel("Lifetime (hours, log)")
    axes[1].set_title("Median lifetime per event count (n ≥ 20)"); axes[1].legend()
    corr = pd.read_csv(R / "rq3" / "rq3_correlations.csv").set_index("metric").loc["event_count"]
    fig.suptitle(f"RQ3: lifecycle events and lifetime of closed issues (Spearman ρ = {corr.spearman_rho:.2f})", x=0.01, ha="left", fontweight="bold")
    c.footnote(fig, SRC + f" Closed issues, n = {len(cl)}; lifetime = closed_at − created_at; open issues not shown (censored).")
    fig.tight_layout(rect=(0, 0, 1, 0.93)); c.save(fig, d / "rq3_events_vs_lifetime.png"); plt.close(fig)

    pg = pd.read_csv(R / "rq3" / "rq3_pattern_groups_primary.csv")
    top = list(pg.pattern_group)
    grp = cl.pattern.where(cl.pattern.isin(top), "Other")
    fig, ax = plt.subplots(figsize=(8, 4))
    data = [cl.loc[grp == k, "lifetime_hours"].clip(lower=1 / 60) for k in top]
    bp = ax.boxplot(data, showfliers=False, patch_artist=True, widths=0.55, medianprops={"color": c.INK, "lw": 1.5}, orientation="horizontal")
    for b in bp["boxes"]:
        b.set_facecolor(c.PALETTE["blue"]); b.set_alpha(0.85); b.set_edgecolor(c.INK2)
    ax.set_yticks(range(1, len(top) + 1), [f"{short(k, 40) if k != 'Other' else 'Other patterns'}  (n={n})" for k, n in zip(top, pg.n)], fontsize=7.5)
    ax.set_xscale("log"); ax.set_xlabel("Lifetime (hours, log)"); ax.grid(axis="y", visible=False)
    s = json.loads((R / "rq3" / "rq3_summary.json").read_text())["pattern_groups_primary"]
    ax.set_title(f"RQ3: lifetime by most frequent pattern (KW ε² = {s['epsilon_squared']:.3f}; within-repository partial η² = {s['partial_eta_squared']:.3f})")
    c.footnote(fig, SRC + " Closed issues, n = 4 827; five most frequent patterns + all others. Whiskers 1.5 IQR, outliers hidden.")
    c.save(fig, d / "rq3_lifetime_by_pattern.png"); plt.close(fig)

    km = pd.read_csv(R / "rq3" / "rq3_km_curves.csv")
    fig, ax = plt.subplots(figsize=(7, 4))
    for name, col in (("all issues", c.INK2), ("group A", c.CATEGORICAL[1]), ("group B", c.CATEGORICAL[0])):
        k = km[km.group == name]
        ax.step(k.time_hours.clip(lower=1 / 60), k.survival, where="post", color=col, label=name if name != "all issues" else "all issues (n = 5 682)",
                lw=2 if name != "all issues" else 1.2, ls="-" if name != "all issues" else "--")
    ax.set_xscale("log"); ax.set_xlabel("Hours since creation (log)"); ax.set_ylabel("Share of issues still open")
    for h, lab in ((24, "1 d"), (168, "1 wk"), (720, "30 d"), (8760, "1 yr")):
        ax.axvline(h, color=c.GRID, lw=1, zorder=0); ax.text(h, 1.01, lab, fontsize=6.5, color=c.INK2, ha="center")
    ax.legend(); ax.set_ylim(0, 1.04)
    ax.set_title("RQ3: Kaplan–Meier estimate of time to closure (open issues censored)")
    c.footnote(fig, SRC + " All issues, n = 5 682 (855 open, censored at collection). Group A = 7 original repositories (888 issues), B = 24 new (4 794).")
    c.save(fig, d / "rq3_km_groups.png"); plt.close(fig)

    strata = ["C++", "Go", "Java", "JavaScript/TypeScript", "Python", "Rust"]
    fig, axes = plt.subplots(2, 3, figsize=(9.5, 5.4), sharex=True, sharey=True)
    allk = km[km.group == "all issues"]
    kms = pd.read_csv(R / "rq3" / "rq3_km_summary.csv").set_index("group")
    for ax, st in zip(axes.flat, strata):
        ax.step(allk.time_hours.clip(lower=1 / 60), allk.survival, where="post", color="#bdbcb6", lw=1.2, label="all issues")
        k = km[km.group == st]
        ax.step(k.time_hours.clip(lower=1 / 60), k.survival, where="post", color=c.PALETTE["blue"], lw=2, label=st)
        ax.set_xscale("log"); ax.set_title(f"{st} (n = {int(kms.loc[st, 'n'])})", fontsize=8.5)
    for ax in axes[-1]:
        ax.set_xlabel("Hours since creation (log)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Share still open")
    axes[0, 0].legend(fontsize=7, labels=["all issues", "stratum"])
    fig.suptitle("Kaplan–Meier by language stratum, group B (supplementary; 4 repositories per stratum)", x=0.01, ha="left", fontweight="bold")
    c.footnote(fig, SRC + " Group B, 800 issues per stratum (Python 794); open issues censored. Differences reflect 4 projects, not whole ecosystems.")
    fig.tight_layout(rect=(0, 0, 1, 0.94)); c.save(fig, d / "rq3_km_language_strata.png"); plt.close(fig)

    per = pd.read_csv(R / "rq3" / "rq3_per_repository_spearman.csv"); per = per[per.metric == "event_count"].sort_values("rho")
    meta = json.loads((R / "rq3" / "rq3_summary.json").read_text())["meta_analysis_random_effects"]["event_count"]
    lo, hi = zip(*[c.fisher_ci(r, n) for r, n in zip(per.rho, per.n)])
    fig, ax = plt.subplots(figsize=(6.8, 7.6))
    y = np.arange(len(per))
    ax.errorbar(per.rho, y, xerr=[per.rho - np.array(lo), np.array(hi) - per.rho], fmt="o", color=c.PALETTE["blue"], ms=4,
                ecolor=c.INK2, elinewidth=1, capsize=0)
    ax.axvline(meta["pooled_rho_random"], color=c.PALETTE["orange"], lw=1.5, label=f"random-effects pooled ρ = {meta['pooled_rho_random']:.2f}")
    ax.axvspan(*meta["prediction_interval95"], color=c.PALETTE["orange"], alpha=0.08, label="95 % prediction interval")
    ax.axvline(0, color=c.INK2, lw=0.8)
    ax.set_yticks(y, [f"{r} (n={n})" for r, n in zip(per.repository, per.n)], fontsize=7)
    ax.set_xlabel("Spearman ρ (event_count vs lifetime) with 95 % CI"); ax.legend(loc="lower right", fontsize=7)
    ax.grid(axis="y", visible=False)
    ax.set_title("RQ3: association per repository")
    c.footnote(fig, SRC + f" Closed issues of repositories with ≥ 10 closed issues ({meta['k']} repositories). I² = {meta['I2']:.2f}.")
    c.save(fig, d / "rq3_forest_per_repository.png"); plt.close(fig)

    s = json.loads((R / "rq3" / "rq3_summary.json").read_text())["survival"]
    win = pd.DataFrame(s["age_windows"]); order = list(dict.fromkeys(win.window))
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for lag, lab, col, mk, dx in ((0.0, "no lag", c.PALETTE["blue"], "o", -0.18), (1.0, "events counted after a 1 h lag", c.PALETTE["orange"], "s", 0.0),
                                  (24.0, "events counted after a 24 h lag", c.INK2, "^", 0.18)):
        g = win[win.lag_h == lag]; x = np.array([order.index(w) for w in g.window]) + dx
        ax.errorbar(x, g.HR, yerr=[g.HR - g.ci_low, g.ci_high - g.HR], fmt=mk, color=col, ecolor=col, label=lab)
    ax.axhline(1, color=c.INK2, lw=0.8); ax.set_yscale("log"); ax.set_yticks([1, 2, 4, 8], ["1", "2", "4", "8"]); ax.minorticks_off()
    ax.set_xticks(range(len(order)), order)
    ax.set_xlabel("Issue age"); ax.set_ylabel("Hazard ratio of closure per\n+1 in log1p(cumulative events)")
    ax.legend(); ax.set_title("RQ3: time-varying Cox model per window of issue age")
    c.footnote(fig, SRC + " All issues, n = 5 682, open censored; strata = repository; 95 % repository-bootstrap CI. HR > 1: more activity → faster closure.")
    c.save(fig, d / "rq3_cox_hr_over_time.png"); plt.close(fig)


def supplementary():
    d = c.fig_dir("supplementary")
    r = pd.read_csv(R / "supplementary" / "closure_reasons_by_repository.csv").set_index("full_name").fillna(0)
    r = r.sort_values("not_planned")
    fig, ax = plt.subplots(figsize=(7, 7))
    left = np.zeros(len(r))
    for col, colr in zip(["completed", "not_planned", "duplicate"], c.CATEGORICAL):
        if col in r:
            ax.barh(range(len(r)), r[col] * 100, left=left, color=colr, label=col, height=0.7, edgecolor=c.SURFACE, linewidth=1)
            left += r[col].to_numpy() * 100
    ax.set_yticks(range(len(r)), r.index, fontsize=7); ax.set_xlim(0, 100); ax.set_xlabel("Share of closed issues (%)")
    ax.legend(loc="lower right", title="state_reason"); ax.grid(axis="y", visible=False)
    ax.set_title("Supplementary: closure reasons per repository")
    c.footnote(fig, SRC + " Closed issues, n = 4 827. Differences may reflect maintainers' use of the close buttons, not only issue outcomes.")
    c.save(fig, d / "supp_closure_reasons.png"); plt.close(fig)

    for L in (24, 48):
        k = pd.read_csv(R / "supplementary" / f"landmark_{L}h_km_curves.csv")
        med = pd.read_csv(R / "supplementary" / f"landmark_{L}h_km_by_activity.csv").set_index("events_in_window")
        fig, ax = plt.subplots(figsize=(7, 3.8))
        cats = [x for x in ["0", "1–2", "3–5", "≥6"] if x in set(k.category)]
        cols = [c.SEQUENTIAL[i] for i in (1, 3, 4, 6)][: len(cats)]
        for cat, col in zip(cats, cols):
            kk = k[k.category == cat]
            ax.step(kk.residual_h.clip(lower=1 / 60), kk.survival, where="post", color=col, lw=2,
                    label=f"{cat} events in first {L} h (n = {int(med.loc[cat, 'n'])})")
        ax.set_xscale("log"); ax.set_xlabel(f"Hours after the {L} h landmark (log)"); ax.set_ylabel("Share still open")
        ax.legend(fontsize=7); ax.set_ylim(0, 1.02)
        ax.set_title(f"Supplementary (RQ3): issues open at {L} h, by activity in the first {L} h")
        risk = int(med.n.sum())
        c.footnote(fig, SRC + f" Landmark risk set: issues still open at {L} h (n = {risk}); activity measured only in [0, {L} h]; open issues censored.")
        c.save(fig, d / f"supp_landmark_{L}h_km.png"); plt.close(fig)

    cif = pd.read_csv(R / "supplementary" / "closure_cumulative_incidence.csv")
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for name, col in (("completed", c.CATEGORICAL[0]), ("not_planned", c.CATEGORICAL[1])):
        x = cif[cif.cause == name]
        ax.step(x.time_hours.clip(lower=1 / 60), x.cif, where="post", color=col, label=name)
    ax.set_xscale("log"); ax.set_xlabel("Hours since creation (log)"); ax.set_ylabel("Cumulative incidence of closure")
    ax.legend(title="closure reason"); ax.set_title("Supplementary: cumulative incidence by closure reason (competing risks)")
    c.footnote(fig, SRC + " All issues, n = 5 682; Aalen–Johansen; open issues censored; duplicate (21) not shown.")
    c.save(fig, d / "supp_cumulative_incidence_reasons.png"); plt.close(fig)

    f = pd.read_csv(R / "supplementary" / "early_activity_features.csv")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    bins = np.arange(0, 16) - 0.5
    for st, col in (("closed", c.CATEGORICAL[1]), ("open", c.CATEGORICAL[0])):
        x = f.loc[f.state_at_24h == st, "ev_24h"].clip(upper=15)
        ax.hist(x, bins=np.append(bins, 15.5), density=True, histtype="step", lw=2, color=col,
                label=f"{'closed' if st == 'closed' else 'still open'} at 24 h (n = {len(x)})")
    ax.set_xlabel("Lifecycle events in the first 24 h (15 = 15 or more)"); ax.set_ylabel("Share of issues")
    ax.legend(); ax.set_title("Supplementary: activity in the first 24 hours by state at 24 h")
    c.footnote(fig, SRC + " All issues, n = 5 682; for issues closed before 24 h the window ends at closure.")
    c.save(fig, d / "supp_early_activity_24h.png"); plt.close(fig)


def main():
    c.style()
    rq1(); rq2(); rq3(); supplementary()
    print("figures written to", c.FIGURES)


if __name__ == "__main__":
    main()
