"""RQ2 - automated validation of the issue-type classification (NO manual labels).

RQ2 (unchanged): How does issue lifecycle complexity differ across different issue types?

Classifier A = existing rule hierarchy (a04_rq2.py): native type > explicit label
               regex list > title prefix. Results read from results/rq2/issue_types_v2.csv.
Classifier B = independently implemented evidence-scoring classifier:
               * tokenises label names and the title (not whole-label regexes),
               * type lexicons written for B (not the A rule list),
               * sums evidence (label 3, title prefix 2, title words 1 each, max 2 per type),
               * assigns the top type only if score >= 2 and margin >= 1, else Unknown,
               * does NOT use native GitHub issue types (kept as a reference group).
Reference  = native GitHub issue types assigned by maintainers (143 issues). They are an
             authoritative-but-sparse reference, NOT an independent manual validation.

Agreement between two automatic classifiers is NOT accuracy; no precision/recall/F1
against ground truth is reported.

Outputs: results/rq2_validation/*, figures/rq2_validation/*
"""
from __future__ import annotations

import json
import re
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import kruskal

import common as c

sys.path.insert(0, str(c.V1_SRC))
import analyze_rq3_sensitivity as v1s            # noqa: E402  (v1 stratified test, unchanged)

TYPES = ["Bug", "Feature", "Enhancement", "Documentation", "Question", "Other"]
CATS = TYPES + ["Unknown"]
TYPES_ALL = ["Bug", "Feature", "Enhancement", "Feature/Enhancement", "Documentation", "Question", "Other"]

# ------------------------------------------------------------------ classifier B
LABEL_LEX = {
    "Bug": {"bug", "bugs", "buggy", "defect", "regression", "regressions", "crash", "crashes", "ice", "cve", "vulnerability"},
    "Feature": {"feature", "features", "featurerequest", "proposal", "rfc", "idea", "suggestion", "wishlist"},
    "Enhancement": {"enhancement", "enhancements", "improvement", "improvements", "performance", "perf", "optimization",
                    "optimisation", "ux", "polish"},
    "Documentation": {"doc", "docs", "documentation", "docstring", "docstrings", "readme", "typo"},
    "Question": {"question", "questions", "usage", "support", "howto", "faq"},
    "Other": {"task", "tasks", "chore", "tracking", "infra", "infrastructure", "ci", "refactor", "refactoring", "cleanup",
              "dependency", "dependencies", "release", "test", "tests", "discussion", "meta", "maintenance", "techdebt"},
}
NEGATORS = {"not", "no", "non", "without", "invalid", "wontfix"}
PREFIX_LEX = {
    "Bug": {"bug", "bugfix", "regression", "crash", "ice", "panic", "defect"},
    "Feature": {"feature", "feat", "fr", "request", "proposal", "rfc", "idea"},
    "Enhancement": {"enh", "enhancement", "improvement", "perf", "performance"},
    "Documentation": {"doc", "docs", "documentation", "typo"},
    "Question": {"question", "qst", "help", "support"},
    "Other": {"task", "chore", "ci", "build", "bld", "maint", "tst", "test", "refactor", "release", "tracking"},
}
WORD_LEX = {
    "Bug": {"crash", "crashes", "crashing", "panic", "panics", "segfault", "error", "errors", "exception", "fails", "fail",
            "failing", "failure", "broken", "regression", "incorrect", "wrong", "leak", "hangs", "freezes", "bug"},
    "Feature": {"add", "support", "allow", "feature", "request", "option", "proposal", "implement", "introduce", "ability"},
    "Enhancement": {"improve", "improvement", "faster", "performance", "slow", "optimize", "optimise", "better", "enhance"},
    "Documentation": {"docs", "documentation", "typo", "readme", "docstring", "doc", "example", "examples", "tutorial"},
    "Question": {"how", "why", "question", "help", "possible", "?"},
    "Other": {"deprecate", "deprecation", "release", "flaky", "refactor", "cleanup", "bump", "tracking"},
}
PREFIX_RE = re.compile(r"^\s*(?:\[([^\]]{1,40})\]|\(([^)]{1,30})\)|([A-Za-z][\w ]{0,20}?)\s*:)")


def tokens(text: str) -> list[str]:
    s = re.sub(r":[a-z0-9_+\-]+:", " ", str(text))
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s).lower()
    toks = re.findall(r"[a-z0-9]+|\?", s)
    return toks


def label_evidence(label: str) -> set[str]:
    out, neg = set(), False
    for t in tokens(label):
        if t in NEGATORS:
            neg = True
            continue
        if neg:
            continue                                  # "question/not a bug": tokens after a negator ignored
        for typ, lex in LABEL_LEX.items():
            if t in lex:
                out.add(typ)
    return out


def classify_b(labels: list[str], title: str) -> dict:
    score = dict.fromkeys(TYPES, 0.0)
    src = dict.fromkeys(TYPES, "")
    for lab in labels:
        for typ in label_evidence(lab):
            score[typ] += 3
            src[typ] += "L"
    m = PREFIX_RE.match(str(title))
    if m:
        ptoks = tokens(m.group(1) or m.group(2) or m.group(3) or "")
        if not any("/" in (m.group(1) or m.group(2) or m.group(3) or "") for _ in [0]):
            for typ, lex in PREFIX_LEX.items():
                if any(t in lex for t in ptoks):
                    score[typ] += 2
                    src[typ] += "P"
    wtoks = tokens(title)
    for typ, lex in WORD_LEX.items():
        k = min(2, len({t for t in wtoks if t in lex}))
        if k:
            score[typ] += k
            src[typ] += "W" * k
    ranked = sorted(score.items(), key=lambda kv: -kv[1])
    (t1, s1), (t2, s2) = ranked[0], ranked[1]
    if s1 == 0:
        return {"type": "Unknown", "status": "missing", "score": 0, "margin": 0, "evidence": ""}
    if s1 < 2 or s1 - s2 < 1:
        return {"type": "Unknown", "status": "ambiguous", "score": s1, "margin": s1 - s2, "evidence": src[t1]}
    ev = src[t1]
    strength = "label" if "L" in ev else ("prefix" if "P" in ev else "words_only")
    return {"type": t1, "status": "assigned", "score": s1, "margin": s1 - s2, "evidence": ev, "strength": strength}


# ------------------------------------------------------------------ agreement statistics
def kappa(a, b, cats):
    a, b = np.asarray(a), np.asarray(b)
    n = len(a)
    if n == 0:
        return np.nan
    po = (a == b).mean()
    pe = sum((a == k).mean() * (b == k).mean() for k in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else np.nan


def cluster_boot_kappa(df, col_a, col_b, cats, reps=1000):
    rng = np.random.default_rng(c.SEED)
    groups = {k: g for k, g in df.groupby("full_name")}
    names = np.array(list(groups))
    vals = []
    for _ in range(reps):
        d = pd.concat([groups[n] for n in rng.choice(names, len(names))])
        vals.append(kappa(d[col_a], d[col_b], cats))
    return float(np.nanpercentile(vals, 2.5)), float(np.nanpercentile(vals, 97.5))


def agreement_block(df, col_a, col_b, name, cats=CATS):
    po = float((df[col_a] == df[col_b]).mean())
    k = kappa(df[col_a], df[col_b], cats)
    lo, hi = cluster_boot_kappa(df, col_a, col_b, cats) if len(df) > 50 else (np.nan, np.nan)
    return {"comparison": name, "n": len(df), "percent_agreement": po, "cohen_kappa": k,
            "kappa_ci95_repo_bootstrap": f"{lo:.3f}–{hi:.3f}" if np.isfinite(lo) else ""}


def per_category(df, col_a, col_b, name):
    rows = []
    for t in CATS:
        na, nb = int((df[col_a] == t).sum()), int((df[col_b] == t).sum())
        both = int(((df[col_a] == t) & (df[col_b] == t)).sum())
        pa = 2 * both / (na + nb) if na + nb else np.nan
        ka = kappa((df[col_a] == t).astype(int), (df[col_b] == t).astype(int), [0, 1])
        rows.append({"comparison": name, "category": t, "n_A": na, "n_B": nb, "both": both,
                     "positive_agreement": pa, "one_vs_rest_kappa": ka})
    return rows


# ------------------------------------------------------------------ RQ2 statistics per variant
def rq2_stats(cl, type_col, variant, metrics):
    rows, gee = [], []
    x = cl.copy()
    x[type_col] = x[type_col].fillna("Unknown")
    cnt = x[type_col].value_counts()
    elig = [t for t in TYPES_ALL if cnt.get(t, 0) >= c.MIN_GROUP]
    sub = x[x[type_col].isin(elig)]
    for m in metrics:
        row = {"variant": variant, "metric": m, "types_n_ge_20": len(elig), "types": "; ".join(elig), "n": len(sub),
               **{f"median_{t}": float(sub.loc[sub[type_col] == t, m].median()) if t in elig else np.nan for t in TYPES_ALL}}
        if len(elig) >= 2:
            H, p = kruskal(*[sub.loc[sub[type_col] == t, m] for t in elig])
            fr = pd.DataFrame({"repository": sub.full_name.to_numpy(), "group": sub[type_col].to_numpy(),
                               "lifetime_hours": sub[m].to_numpy()})
            st = v1s.stratified_test(fr, elig, permutations=2000, seed=c.SEED)
            row.update({"H": H, "p": p, "epsilon_squared": c.epsilon_squared(H, len(sub), len(elig)),
                        "stratified_perm_p": st["permutation_p"], "partial_eta_squared": v1s.partial_eta_squared(fr, elig)})
        rows.append(row)
        if len(elig) >= 2 and "Bug" in elig and m in ("event_count", "event_count_nolabel"):
            d = sub.copy()
            d["type_"] = pd.Categorical(d[type_col], categories=["Bug"] + [t for t in elig if t != "Bug"])
            d["log_life"] = np.log1p(d.lifetime_hours)
            try:
                r = smf.gee(f"{m} ~ C(type_) + log_life", groups="full_name", data=d, family=sm.families.Poisson(),
                            cov_struct=sm.cov_struct.Exchangeable()).fit()
                ci = r.conf_int()
                for term in r.params.index:
                    if term.startswith("C(type_)"):
                        gee.append({"variant": variant, "outcome": m, "type_vs_Bug": term.split("T.")[1].rstrip("]"),
                                    "rate_ratio": float(np.exp(r.params[term])), "ci95_low": float(np.exp(ci.loc[term, 0])),
                                    "ci95_high": float(np.exp(ci.loc[term, 1])), "p": float(r.pvalues[term]), "n": len(d),
                                    "clusters": int(d.full_name.nunique())})
            except Exception as e:
                gee.append({"variant": variant, "outcome": m, "error": type(e).__name__})
    df = pd.DataFrame(rows)
    if "p" in df:
        ok = df.p.notna()
        df.loc[ok, "p_holm"] = c.holm(df.loc[ok, "p"])
        df.loc[ok, "stratified_p_holm"] = c.holm(df.loc[ok, "stratified_perm_p"])
    return df, gee


def main():
    c.check_inputs()
    iss, ev, repos, labels = c.load()
    A = pd.read_csv(c.RESULTS / "rq2" / "issue_types_v2.csv")
    m = pd.read_csv(c.RESULTS / "metrics" / "issue_metrics.csv")
    out = c.out_dir("rq2_validation")

    # classifier B
    lab = labels.groupby(["repository_id", "number"]).label.agg(list)
    rows = []
    for r in iss.itertuples(index=False):
        b = classify_b(lab.get((r.repository_id, r.number), []), r.title)
        rows.append({"repository_id": r.repository_id, "number": r.number, "B_type": b["type"], "B_status": b["status"],
                     "B_score": b["score"], "B_margin": b["margin"], "B_evidence": b["evidence"], "B_strength": b.get("strength")})
    B = pd.DataFrame(rows)
    # B restricted to label evidence (for the "unambiguous labels" variant)
    blab = []
    for r in iss.itertuples(index=False):
        ev_types = set()
        conflict = False
        for l in lab.get((r.repository_id, r.number), []):
            e = label_evidence(l)
            ev_types |= e
        blab.append(next(iter(ev_types)) if len(ev_types) == 1 else ("AMBIG" if ev_types else None))
    B["B_label_only"] = blab

    d = A.merge(B, on=["repository_id", "number"])
    d["A_ext"] = d.extended_type.fillna("Unknown")
    d["A_nonnative"] = d.label_type.where(d.label_type.notna(), d.title_type).fillna("Unknown")
    d["B"] = d.B_type
    d["B_strong"] = d.B_type.where(d.B_strength.isin(["label", "prefix"]), "Unknown")
    d["consensus"] = d.A_ext.where(d.A_ext == d.B, "Unknown")
    fe = {"Feature": "Feature/Enhancement", "Enhancement": "Feature/Enhancement"}
    d["consensus_merged"] = d.A_ext.replace(fe).where(d.A_ext.replace(fe) == d.B.replace(fe), "Unknown")
    d["A_ext_merged"] = d.A_ext.replace(fe)
    d["B_merged"] = d.B.replace(fe)
    d["native_ref"] = d.native_type
    d["unambiguous_labels"] = d.label_type.where(d.label_type.notna() & (d.label_type == d.B_label_only), "Unknown")
    d.drop(columns=["labels_joined"]).to_csv(out / "classifications_A_B.csv", index=False)

    # 1-3 agreement A vs B (all issues)
    agr = [agreement_block(d, "A_ext", "B", "A (extended) vs B (all issues, incl. Unknown)"),
           agreement_block(d[(d.A_ext != "Unknown") & (d.B != "Unknown")], "A_ext", "B", "A vs B, both assigned"),
           agreement_block(d, "A_nonnative", "B", "A without native step vs B"),
           agreement_block(d, "A_ext", "B_strong", "A (extended) vs B (label/prefix evidence only)")]
    bothlab = d[d.label_type.notna() & d.title_type.notna()]
    agr.append(agreement_block(bothlab, "label_type", "title_type", "A: label type vs title-prefix type (maintainer vs reporter)",
                               cats=TYPES))
    agr_df = pd.DataFrame(agr)
    cm = pd.crosstab(d.A_ext, d.B).reindex(index=CATS, columns=CATS, fill_value=0)
    cm.to_csv(out / "confusion_A_vs_B.csv")
    pc = pd.DataFrame(per_category(d, "A_ext", "B", "A vs B"))
    pc.to_csv(out / "per_category_agreement_A_vs_B.csv", index=False)

    # 8 native types as reference group (NOT ground truth)
    ref = d[d.native_ref.notna()].copy()
    ref_rows = []
    for col, name in (("A_nonnative", "A (labels > title, native step removed)"), ("B", "B (alternative)"),
                      ("label_type", "A labels only")):
        x = ref.copy(); x[col] = x[col].fillna("Unknown")
        assigned = x[x[col] != "Unknown"]
        ref_rows.append({"classifier": name, "reference_issues": len(x), "assigned": len(assigned),
                         "coverage": len(assigned) / len(x),
                         "agreement_with_native_among_assigned": float((assigned[col] == assigned.native_ref).mean()) if len(assigned) else np.nan,
                         "agreement_merged_feature_enhancement": float((assigned[col].replace({"Enhancement": "Feature"}) ==
                                                                        assigned.native_ref.replace({"Enhancement": "Feature"})).mean()) if len(assigned) else np.nan,
                         "repositories": int(x.full_name.nunique()),
                         "largest_repo_share": float(x.full_name.value_counts(normalize=True).iloc[0])})
        pd.crosstab(x.native_ref, x[col]).to_csv(out / f"confusion_native_vs_{col}.csv")
    ref_df = pd.DataFrame(ref_rows)
    ref_df.to_csv(out / "reference_native_types.csv", index=False)

    # 5 uncertainty per category
    unc = []
    for t in TYPES:
        a_t = d[d.A_ext == t]
        unc.append({"category": t, "A_n": len(a_t), "B_agrees_share": float((a_t.B == t).mean()) if len(a_t) else np.nan,
                    "B_unknown_share": float((a_t.B == "Unknown").mean()) if len(a_t) else np.nan,
                    "B_other_type_share": float(((a_t.B != t) & (a_t.B != "Unknown")).mean()) if len(a_t) else np.nan,
                    "A_from_title_only_share": float((a_t.extended_source == "title").mean()) if len(a_t) else np.nan,
                    "largest_repo_share": float(a_t.full_name.value_counts(normalize=True).iloc[0]) if len(a_t) else np.nan,
                    "positive_agreement": float(pc.loc[pc.category == t, "positive_agreement"].iloc[0])})
    unc = pd.DataFrame(unc).sort_values("positive_agreement")
    unc.to_csv(out / "category_uncertainty.csv", index=False)

    # 6-7 RQ2 sensitivity across classifications (closed issues)
    toks = m.tokens_json.map(json.loads)
    m["distinct_event_types_nolabel"] = [len({t for t in tk if t in c.LIFECYCLE and t not in ("LABEL", "UNLABEL")}) for tk in toks]
    mm = m.merge(d[["repository_id", "number", "A_ext", "B", "B_strong", "consensus", "consensus_merged", "A_ext_merged", "B_merged", "native_ref", "unambiguous_labels",
                    "label_type", "extended_type_merged"]], on=["repository_id", "number"])
    cl = mm[mm.state == "closed"].copy()
    variants = {"A_original_extended": "A_ext", "A_labels_only": "label_type", "B_alternative": "B",
                "B_strong_evidence": "B_strong", "consensus_A_and_B": "consensus",
                "consensus_merged_FE": "consensus_merged", "A_original_merged_FE": "A_ext_merged", "B_alternative_merged_FE": "B_merged",
                "native_types_only": "native_ref",
                "unambiguous_labels_A_and_B": "unambiguous_labels"}
    metrics = ["event_count", "distinct_event_types", "event_count_nolabel", "distinct_event_types_nolabel"]
    allstats, allgee = [], []
    for v, col in variants.items():
        st, g = rq2_stats(cl, col, v, metrics)
        allstats.append(st); allgee += g
    stats = pd.concat(allstats, ignore_index=True)
    stats.to_csv(out / "rq2_sensitivity_by_classification.csv", index=False)
    gee = pd.DataFrame(allgee)
    gee.to_csv(out / "rq2_gee_by_classification.csv", index=False)
    counts = pd.DataFrame({v: cl[col].fillna("Unknown").value_counts() for v, col in variants.items()}).reindex(TYPES_ALL + ["Unknown"]).fillna(0).astype(int)
    counts.to_csv(out / "type_counts_closed_by_classification.csv")

    summary = {"agreement": agr_df.to_dict("records"), "native_reference": ref_df.to_dict("records"),
               "B_status_all": d.B_status.value_counts().to_dict(), "B_strength_all": d.B_strength.value_counts(dropna=False).to_dict(),
               "note": "A and B are automatic; agreement is not accuracy. Native types are a sparse maintainer-assigned reference, not ground truth."}
    c.write_json(out / "rq2_validation_summary.json", summary)
    agr_df.to_csv(out / "agreement_summary.csv", index=False)
    figures(d, cm, pc, ref_df, stats, gee)
    print(agr_df.round(3).to_string()); print(ref_df.round(3).to_string()); print(unc.round(3).to_string())
    print(stats[["variant", "metric", "types_n_ge_20", "n", "epsilon_squared", "p_holm", "stratified_p_holm", "partial_eta_squared"]].round(4).to_string())


def figures(d, cm, pc, ref_df, stats, gee):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    c.style()
    fd = c.fig_dir("rq2_validation")
    SRC = "Source: extension_v2 dataset (31 repositories, issues created in 2024)."
    # confusion matrix A vs B
    cmap = LinearSegmentedColormap.from_list("seq", [c.SURFACE] + c.SEQUENTIAL)
    rown = cm.div(cm.sum(axis=1).replace(0, 1), axis=0)
    fig, ax = plt.subplots(figsize=(6.6, 5.4))
    im = ax.imshow(rown.values * 100, cmap=cmap, vmin=0, vmax=100)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            v = cm.values[i, j]
            if v:
                ax.text(j, i, f"{v}", ha="center", va="center", fontsize=7, color="white" if rown.values[i, j] > 0.55 else c.INK)
    ax.set_xticks(range(len(cm.columns)), cm.columns, rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(cm.index)), [f"{k} (n={int(cm.loc[k].sum())})" for k in cm.index], fontsize=8)
    ax.set_xlabel("Classifier B (independent token/evidence scoring)"); ax.set_ylabel("Classifier A (original rule hierarchy)")
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.75); cb.set_label("Share of the A row (%)")
    k = cm.values.trace() / cm.values.sum()
    ax.set_title("RQ2 validation: agreement of two automatic classifiers")
    c.footnote(fig, SRC + f" All 5 682 issues; cells show counts, shading = row share. Raw agreement {k:.1%}. "
               "Agreement between automatic classifiers is not accuracy (no manual ground truth).")
    c.save(fig, fd / "rq2_confusion_A_vs_B.png"); plt.close(fig)

    # per-category positive agreement
    p = pc.set_index("category").loc[CATS]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.barh(range(len(p)), p.positive_agreement, color=c.PALETTE["blue"], height=0.6)
    ax.set_yticks(range(len(p)), [f"{t} (A {a}, B {b})" for t, a, b in zip(p.index, p.n_A, p.n_B)], fontsize=8)
    ax.invert_yaxis(); ax.set_xlim(0, 1); ax.set_xlabel("Positive agreement A–B (2·both / (n_A + n_B))")
    ax.grid(axis="y", visible=False); ax.set_title("RQ2 validation: agreement per category")
    c.footnote(fig, SRC + " All issues. Low values = categories whose assignment depends on the rules (most uncertain).")
    c.save(fig, fd / "rq2_agreement_per_category.png"); plt.close(fig)

    # effect sizes across classifications
    s = stats[stats.epsilon_squared.notna()]
    order = list(dict.fromkeys(s.variant))
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.8), sharey=True)
    for ax, (val, lab) in zip(axes, (("epsilon_squared", "ε² (Kruskal–Wallis, ignoring repository)"),
                                     ("partial_eta_squared", "partial η² (within repositories)"))):
        for mi, (metric, colr, mk) in enumerate((("event_count", c.CATEGORICAL[0], "o"), ("event_count_nolabel", c.CATEGORICAL[1], "s"),
                                                 ("distinct_event_types", c.CATEGORICAL[2], "D"))):
            x = s[s.metric == metric].set_index("variant").reindex(order)
            ax.scatter(x[val], np.arange(len(order)) + (mi - 1) * 0.18, color=colr, marker=mk, s=28,
                       label=metric.replace("_", " "), zorder=3)
        ax.set_xlabel(lab); ax.set_xlim(left=0)
    axes[0].set_yticks(range(len(order)), [o.replace("_", " ") for o in order], fontsize=8); axes[0].invert_yaxis()
    from matplotlib.ticker import MaxNLocator, FormatStrFormatter
    for a in axes:
        a.xaxis.set_major_locator(MaxNLocator(5)); a.xaxis.set_major_formatter(FormatStrFormatter("%.3g"))
    h, lb = axes[1].get_legend_handles_labels()
    fig.legend(h, lb, loc="lower center", ncol=3, fontsize=7.5, bbox_to_anchor=(0.55, -0.02))
    for a in axes:
        a.grid(axis="y", visible=False)
    fig.suptitle("RQ2: effect of issue type on complexity under alternative classifications", x=0.01, ha="left", fontweight="bold")
    c.footnote(fig, SRC + " Closed issues; types with n ≥ 20 (Unknown excluded). Native types: fewer than 2 eligible groups (not shown).")
    fig.tight_layout(rect=(0, 0.06, 1, 0.93)); c.save(fig, fd / "rq2_effect_sizes_by_classification.png"); plt.close(fig)

    # Question vs Bug rate ratio across classifications
    g = gee[(gee.get("type_vs_Bug") == "Question")] if "type_vs_Bug" in gee else gee.iloc[0:0]
    if len(g):
        fig, ax = plt.subplots(figsize=(7, 3.6))
        rowsY = list(dict.fromkeys(g.variant))
        for oi, (outc, colr, mk) in enumerate((("event_count", c.CATEGORICAL[0], "o"), ("event_count_nolabel", c.CATEGORICAL[1], "s"))):
            x = g[g.outcome == outc].set_index("variant").reindex(rowsY)
            y = np.arange(len(rowsY)) + (oi - 0.5) * 0.25
            ax.errorbar(x.rate_ratio, y, xerr=[x.rate_ratio - x.ci95_low, x.ci95_high - x.rate_ratio], fmt=mk, color=colr,
                        ecolor=colr, capsize=0, label=outc.replace("_", " "))
        ax.axvline(1, color=c.INK2, lw=0.8)
        ax.set_yticks(range(len(rowsY)), [r.replace("_", " ") for r in rowsY], fontsize=8); ax.invert_yaxis()
        ax.set_xlabel("Rate ratio Question vs Bug (GEE Poisson, cluster = repository, 95 % CI)")
        ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1)); ax.grid(axis="y", visible=False)
        ax.set_title("RQ2: rate ratio Question vs Bug under alternative classifications")
        c.footnote(fig, SRC + " Closed issues; adjusted for log(1 + lifetime); robust SE clustered by repository.")
        c.save(fig, fd / "rq2_question_vs_bug_by_classification.png"); plt.close(fig)


if __name__ == "__main__":
    main()
