"""RQ1: What are the most common lifecycle patterns of GitHub issues?

Primary population: closed issues (n = 4 827), patterns CREATE -> ... -> CLOSE
reconstructed with the v2 rules. Open issues (n = 855) are reported separately.
Outputs: results/rq1/*.csv, rq1_summary.json
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

import common as c

NAMED = {"CREATE -> CLOSE": "CREATE→CLOSE", "CREATE -> COMMENT -> CLOSE": "CREATE→COMMENT→CLOSE",
         "CREATE -> LABEL -> CLOSE": "CREATE→LABEL→CLOSE",
         "CREATE -> COMMENT -> COMMENT -> CLOSE": "CREATE→COMMENT→COMMENT→CLOSE"}
VARIANTS = {"primary_v2": "pattern", "v1_rules": "pattern_v1", "no_mention_subscribe": "pattern_no_ms",
            "no_auxiliary": "pattern_no_aux", "collapsed_repeats": "pattern_collapsed",
            "no_ms_and_collapsed": "pattern_both", "discussion_as_one_token": "pattern_discussion",
            "ties_alphabetical": "pattern_tie_alpha", "without_crossrefs_first_pass": "pattern_first_pass"}


def frequency(series: pd.Series) -> pd.DataFrame:
    vc = series.value_counts()
    vc = vc.sort_index(kind="stable").sort_values(ascending=False, kind="stable")   # ties alphabetical
    df = vc.rename("issues").rename_axis("pattern").reset_index()
    df["share"] = df.issues / len(series)
    df["cumulative_share"] = df.share.cumsum()
    df["rank"] = np.arange(1, len(df) + 1)
    return df


def profile(series: pd.Series) -> dict:
    f = frequency(series)
    n = len(series)
    once = f[f.issues == 1]
    return {"issues": n, "distinct_patterns": len(f), "patterns_once": len(once),
            "issues_with_unique_pattern_share": len(once) / n,
            "top1": f.issues.iloc[:1].sum() / n, "top2": f.issues.iloc[:2].sum() / n,
            "top5": f.issues.iloc[:5].sum() / n, "top10": f.issues.iloc[:10].sum() / n,
            "top20": f.issues.iloc[:20].sum() / n,
            "patterns_with_ge5": int((f.issues >= 5).sum()),
            "mean_tokens": float(series.str.count("->").mean() + 1)}


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def cluster_boot_share(df, pattern, n=c.N_BOOT, seed=c.SEED):
    """Share of a pattern with a bootstrap over repositories (dependence within repositories)."""
    rng = np.random.default_rng(seed)
    per = df.groupby("full_name").pattern.agg(lambda s: ((s == pattern).sum(), len(s)))
    k = np.array([x[0] for x in per]); m = np.array([x[1] for x in per])
    stats = []
    for _ in range(n):
        idx = rng.integers(0, len(k), len(k))
        stats.append(k[idx].sum() / m[idx].sum())
    return float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))


def main():
    c.check_inputs()
    m = pd.read_csv(c.RESULTS / "metrics" / "issue_metrics.csv")
    out = c.out_dir("rq1")
    cl = m[m.state == "closed"].copy()
    op = m[m.state == "open"].copy()

    # 1-3 frequencies
    freq = frequency(cl.pattern)
    freq.to_csv(out / "rq1_pattern_frequencies.csv", index=False)
    top = freq.head(20).copy()
    top["ci95_low_repo_bootstrap"], top["ci95_high_repo_bootstrap"] = zip(*[cluster_boot_share(cl, p) for p in top.pattern])
    top.to_csv(out / "rq1_top20_patterns.csv", index=False)
    prof = profile(cl.pattern)

    # 4-5 long tail
    tail = freq.groupby("issues").size().rename("patterns").reset_index().rename(columns={"issues": "pattern_frequency"})
    tail["issues_covered"] = tail.pattern_frequency * tail.patterns
    tail.to_csv(out / "rq1_long_tail.csv", index=False)

    # named patterns, reopen, discussion
    named = []
    for p, label in NAMED.items():
        k = int((cl.pattern == p).sum())
        lo, hi = cluster_boot_share(cl, p)
        named.append({"pattern": label, "issues": k, "share": k / len(cl), "rank": int(freq.index[freq.pattern == p][0] + 1) if k else None,
                      "ci95_low_repo_bootstrap": lo, "ci95_high_repo_bootstrap": hi,
                      "repositories_with_pattern": int(cl[cl.pattern == p].full_name.nunique())})
    reopen = cl[cl.pattern.str.contains("REOPEN")]
    disc = cl[cl.pattern.str.contains("CONVERT_TO_DISCUSSION")]
    named.append({"pattern": "any pattern with REOPEN", "issues": len(reopen), "share": len(reopen) / len(cl),
                  "repositories_with_pattern": int(reopen.full_name.nunique())})
    named.append({"pattern": "any pattern with CONVERT_TO_DISCUSSION", "issues": len(disc), "share": len(disc) / len(cl),
                  "repositories_with_pattern": int(disc.full_name.nunique())})
    pd.DataFrame(named).to_csv(out / "rq1_named_patterns.csv", index=False)
    frequency(reopen.pattern).head(10).to_csv(out / "rq1_reopen_patterns_top10.csv", index=False)
    frequency(disc.pattern).head(10).to_csv(out / "rq1_discussion_patterns_top10.csv", index=False)

    # 6 per repository
    top10 = list(freq.pattern.head(10))
    rows, heat = [], []
    for name, g in cl.groupby("full_name"):
        f = frequency(g.pattern)
        p = profile(g.pattern)
        rows.append({"full_name": name, "group": g.group.iloc[0], "stratum": g.stratum.iloc[0], "closed_issues": len(g),
                     "distinct_patterns": p["distinct_patterns"], "unique_share": p["issues_with_unique_pattern_share"],
                     "top5_coverage": p["top5"], "most_common_pattern": f.pattern.iloc[0], "most_common_share": f.share.iloc[0],
                     **{f"share_{lab}": float((g.pattern == pat).mean()) for pat, lab in NAMED.items()}})
        heat.append({"full_name": name, **{pat: float((g.pattern == pat).mean()) for pat in top10}})
    per_repo = pd.DataFrame(rows)
    per_repo.to_csv(out / "rq1_per_repository.csv", index=False)
    pd.DataFrame(heat).to_csv(out / "rq1_heatmap_repo_x_top10.csv", index=False)

    # repository differences: repo x (top5 + Other), chi-square with permutation p and Cramer's V
    top5 = list(freq.pattern.head(5))
    grp = cl.pattern.where(cl.pattern.isin(top5), "Other")
    tab = pd.crosstab(cl.full_name, grp)
    chi2, p_asym, dof, _ = chi2_contingency(tab)
    nobs = tab.values.sum()
    cramers_v = float(np.sqrt(chi2 / (nobs * (min(tab.shape) - 1))))
    rng = np.random.default_rng(c.SEED)
    repo_arr, grp_arr = cl.full_name.to_numpy(), grp.to_numpy()
    exceed = 0
    n_perm = 2000
    for _ in range(n_perm):
        t = pd.crosstab(repo_arr, rng.permutation(grp_arr))
        exceed += chi2_contingency(t)[0] >= chi2 - 1e-9
    repo_test = {"chi2": float(chi2), "df": int(dof), "p_asymptotic": float(p_asym),
                 "p_permutation": (exceed + 1) / (n_perm + 1), "permutations": n_perm, "cramers_v": cramers_v,
                 "table": "repository x (top-5 patterns + Other), closed issues"}
    tab.to_csv(out / "rq1_repo_x_top5_counts.csv")

    # 7 language strata (supplementary, group B only: 4 repositories per stratum)
    lang = []
    for s, g in cl[cl.group == "B"].groupby("stratum"):
        f = frequency(g.pattern); p = profile(g.pattern)
        lang.append({"stratum": s, "repositories": g.full_name.nunique(), "closed_issues": len(g),
                     "distinct_patterns": p["distinct_patterns"], "unique_share": p["issues_with_unique_pattern_share"],
                     "top5_coverage": p["top5"], "top1": f.pattern.iloc[0], "top1_share": f.share.iloc[0],
                     "top2": f.pattern.iloc[1], "top2_share": f.share.iloc[1],
                     "share_CREATE_CLOSE": float((g.pattern == "CREATE -> CLOSE").mean()),
                     "share_CREATE_COMMENT_CLOSE": float((g.pattern == "CREATE -> COMMENT -> CLOSE").mean())})
    pd.DataFrame(lang).to_csv(out / "rq1_language_strata.csv", index=False)

    # sensitivity variants
    base_top5, base_top10 = list(freq.pattern.head(5)), list(freq.pattern.head(10))
    sens, sens_top = [], []
    for name, col in VARIANTS.items():
        f = frequency(cl[col]); p = profile(cl[col])
        sens.append({"variant": name, **p, "jaccard_top5_vs_primary": jaccard(f.pattern.head(5), base_top5),
                     "jaccard_top10_vs_primary": jaccard(f.pattern.head(10), base_top10),
                     "top1_pattern": f.pattern.iloc[0], "top2_pattern": f.pattern.iloc[1],
                     "changed_issues_vs_primary": int((cl[col] != cl.pattern).sum())})
        for r in f.head(10).itertuples():
            sens_top.append({"variant": name, "rank": r.rank, "pattern": r.pattern, "issues": r.issues, "share": r.share})
    # random order within tied timestamps (200 repetitions)
    rng = np.random.default_rng(c.SEED)
    toks = [json.loads(x) for x in cl.tokens_json]
    ties = [json.loads(x) for x in cl.tie_ids_json]
    rep_stats = []
    for _ in range(200):
        pats = []
        for t, ids in zip(toks, ties):
            if not t:
                pats.append("CREATE -> CLOSE"); continue
            order = sorted(range(len(t)), key=lambda i: (ids[i], rng.random()))
            pats.append(c.pattern_string([t[i] for i in order], "CLOSE"))
        s = pd.Series(pats)
        f = frequency(s); p = profile(s)
        rep_stats.append({**p, "top1_same": f.pattern.iloc[0] == base_top5[0], "top2_same": list(f.pattern.head(2)) == base_top5[:2],
                          "jaccard_top5": jaccard(f.pattern.head(5), base_top5), "jaccard_top10": jaccard(f.pattern.head(10), base_top10)})
    rs = pd.DataFrame(rep_stats)
    rs.to_csv(out / "rq1_tie_permutations.csv", index=False)
    sens.append({"variant": "ties_random_200x (median)", **rs.median(numeric_only=True).to_dict(),
                 "jaccard_top5_vs_primary": float(rs.jaccard_top5.median()), "jaccard_top10_vs_primary": float(rs.jaccard_top10.median()),
                 "top1_pattern": f"same in {int(rs.top1_same.sum())}/200", "top2_pattern": f"same order in {int(rs.top2_same.sum())}/200"})
    pd.DataFrame(sens).to_csv(out / "rq1_sensitivity_summary.csv", index=False)
    pd.DataFrame(sens_top).to_csv(out / "rq1_sensitivity_top10.csv", index=False)

    # open issues (separately; sequences end with OPEN)
    frequency(op.pattern).head(10).to_csv(out / "rq1_open_patterns_top10.csv", index=False)

    summary = {"population": "closed issues", "profile": prof, "repository_test": repo_test,
               "open_issues": profile(op.pattern) | {"note": "sequences end with OPEN (censored), not comparable to closed patterns"},
               "tie_permutations": {"top1_same": int(rs.top1_same.sum()), "top2_same_order": int(rs.top2_same.sum()),
                                    "distinct_patterns_range": [int(rs.distinct_patterns.min()), int(rs.distinct_patterns.max())],
                                    "top5_coverage_range": [float(rs.top5.min()), float(rs.top5.max())]}}
    c.write_json(out / "rq1_summary.json", summary)
    print(json.dumps({"distinct": prof["distinct_patterns"], "top2": round(prof["top2"], 4), "top5": round(prof["top5"], 4),
                      "top1": freq.pattern.iloc[0], "cramers_v": round(cramers_v, 3)}))


if __name__ == "__main__":
    main()
