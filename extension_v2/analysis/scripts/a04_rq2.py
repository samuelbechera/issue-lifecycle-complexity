"""RQ2: How does issue lifecycle complexity differ across different issue types?

Three classification sources are kept separate:
  native   - GitHub issue type (issue.type)               (H1)
  label    - explicit rule list over current labels         (H2)
  extended - native > label > title prefix (hierarchy)      (H1 > H2 > H4)
All classifications are AUTOMATIC and PRELIMINARY (no manual ground truth).
Two levels: fine (Bug, Feature, Enhancement, Documentation, Question, Other)
and merged (Feature + Enhancement -> Feature/Enhancement).

Outputs: results/rq2/*.csv, rq2_summary.json, validation/ (review workbook)
"""
from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import kruskal

import common as c

sys.path.insert(0, str(c.V1_SRC))
import analyze_data as v1a                       # noqa: E402  (v1 Dunn test, imported unchanged)
import analyze_rq3_sensitivity as v1s            # noqa: E402  (v1 stratified test, imported unchanged)

TYPES = ["Bug", "Feature", "Enhancement", "Documentation", "Question", "Other"]
METRICS = ["event_count", "distinct_event_types", "pattern_length", "comment_count", "event_count_nolabel"]
PRIMARY_METRICS = ["event_count", "distinct_event_types"]

NATIVE = {"bug": "Bug", "feature": "Feature", "enhancement": "Enhancement", "suggestion": "Enhancement",
          "task": "Other", "tracking issue": "Other"}

# explicit label rules: (regex over the cleaned label, type). "AMBIG" = ambiguous Feature/Enhancement.
LABEL_RULES = [
    (r"(type: ?|t: |kind/|c-|>)?bug( v[12])?|p3-minor-bug|bug: upstream|s-bug-has-test", "Bug"),
    (r"(type: )?regression|regression-(from-stable-to-\w+|untriaged)", "Bug"),
    (r"(c: |i-)?crash|i-ice|kind/cve", "Bug"),
    (r"(type: |c-)?feature[ -]?request|featurerequest|feature|kind/feature|feature: under consideration", "Feature"),
    (r"(type: |t: |kind/|c-|>)?enhancement|improvement|enhancement: pending triage", "Enhancement"),
    (r"(type: ?|t: |>)?(documentation|docs?)|t-docs|area: docs|area/docs|a-docs", "Documentation"),
    (r"(type: ?)?question|usage question|question/not a bug", "Question"),
    (r"(type|kind): task|\d* ?- ?task|c-tracking-issue|relnotes-tracking-issue|type: dependency-upgrade|"
     r">test-failure|>test|type: (infrastructure|refactoring|selftests)|type:infra|refactor|c-cleanup|>tech-debt|"
     r"(type: |c-)?discussion", "Other"),
    (r"(type: )?proposal|feature proposal", "AMBIG"),
]
LABEL_RULES = [(re.compile(p), t) for p, t in LABEL_RULES]

TITLE_TOKEN = re.compile(r"^\s*(?:\[([^\]]{1,40})\]|([A-Za-z][\w ./-]{0,24}?)\s*:)")
TITLE_RULES = [(r"\b(bug|bugfix|regression|crash|ice)\b", "Bug"), (r"\b(feature|feat|feature request)\b", "Feature"),
               (r"\b(enhancement|enh)\b", "Enhancement"), (r"\b(doc|docs|documentation)\b", "Documentation"),
               (r"\b(question|qst)\b", "Question"),
               (r"\b(task|chore|bld|build|maint|tst|test|ci|refactor)\b", "Other"),
               (r"\b(proposal|rfc|perf|api)\b", "AMBIG")]
TITLE_RULES = [(re.compile(p), t) for p, t in TITLE_RULES]


def clean_label(label: str) -> str:
    s = re.sub(r":[a-z0-9_+\-]+:", " ", str(label).lower())
    s = re.sub(r"^\s*\d+\s*-\s*", "", s)
    return re.sub(r"\s+", " ", s).strip()


def label_type(label: str):
    s = clean_label(label)
    for rx, t in LABEL_RULES:
        if rx.fullmatch(s):
            return t
    return None


def title_type(title: str):
    m = TITLE_TOKEN.match(str(title))
    if not m:
        return None
    token = (m.group(1) or m.group(2) or "").lower()
    if "/" in token:                                  # golang-style package prefixes are not types
        return None
    for rx, t in TITLE_RULES:
        if rx.search(token):
            return t
    return None


def resolve(types: set):
    """One type, 'AMBIG' for conflicts/ambiguous signals, None for no signal."""
    types = {t for t in types if isinstance(t, str)}        # NaN (non-type labels) must not count as a signal
    if not types:
        return None
    if len(types) == 1:
        return next(iter(types))
    if types == {"Feature", "AMBIG"}:
        return "Feature"
    return "AMBIG"


def merged(t):
    return "Feature/Enhancement" if t in ("Feature", "Enhancement") else t


def classify(iss: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    lab = labels.copy()
    lab["rule_type"] = lab.label.map(label_type)
    per = lab.groupby(["repository_id", "number"]).rule_type.agg(lambda s: resolve(set(s)))
    d = iss[["repository_id", "full_name", "number", "title", "type_name", "html_url", "labels_count"]].copy()
    d["native_type"] = d.type_name.str.lower().map(NATIVE)
    d["label_type"] = [per.get((r, n)) for r, n in zip(d.repository_id, d.number)]
    d["title_type"] = d.title.map(title_type)

    def ext(row):
        for src, col in (("native", "native_type"), ("label", "label_type"), ("title", "title_type")):
            v = row[col]
            if isinstance(v, str):
                if v == "AMBIG":
                    return "Unknown", src, "ambiguous"
                return v, src, "assigned"
        return "Unknown", "none", "missing"
    d[["extended_type", "extended_source", "extended_status"]] = d.apply(lambda r: pd.Series(ext(r)), axis=1)
    for col in ("native_type", "label_type", "title_type"):
        d[col + "_status"] = d[col].map(lambda v: "assigned" if isinstance(v, str) and v != "AMBIG"
                                        else ("ambiguous" if v == "AMBIG" else "missing"))
        d[col] = d[col].where(d[col].ne("AMBIG"), None)
    for col in ("native_type", "label_type", "extended_type"):
        d[col + "_merged"] = d[col].map(lambda t: merged(t) if isinstance(t, str) else t)
    # label mapping table (for review by the author)
    mapping = lab.assign(clean=lab.label.map(clean_label)).groupby(["clean", "rule_type"], dropna=False).agg(
        issues=("number", "size"), repositories=("full_name", "nunique"),
        example_repository=("full_name", "first")).reset_index().sort_values("issues", ascending=False)
    return d, mapping


def kw_block(df, type_col, metrics, source, level):
    rows, dunn_rows = [], []
    counts = df[type_col].value_counts()
    eligible = [t for t in counts.index if isinstance(t, str) and t != "Unknown" and counts[t] >= c.MIN_GROUP]
    sub = df[df[type_col].isin(eligible)]
    for m_ in metrics:
        if len(eligible) < 2:
            rows.append({"source": source, "level": level, "metric": m_, "groups": len(eligible), "note": "fewer than 2 groups with n >= 20"})
            continue
        samples = [sub.loc[sub[type_col] == t, m_].to_numpy() for t in eligible]
        H, p = kruskal(*samples)
        n = sum(len(s) for s in samples)
        # v1 functions expect the columns repository / group / lifetime_hours (here: the metric)
        v1_frame = pd.DataFrame({"repository": sub.full_name.to_numpy(), "group": sub[type_col].to_numpy(),
                                 "lifetime_hours": sub[m_].to_numpy()})
        strat = v1s.stratified_test(v1_frame, eligible, permutations=2000, seed=c.SEED)
        peta = v1s.partial_eta_squared(v1_frame, eligible)
        rows.append({"source": source, "level": level, "metric": m_, "groups": len(eligible), "types": "; ".join(eligible),
                     "n": n, "H": H, "df": len(eligible) - 1, "p": p, "epsilon_squared": c.epsilon_squared(H, n, len(eligible)),
                     "stratified_Q": strat["statistic"], "stratified_perm_p": strat["permutation_p"], "partial_eta_squared": peta})
    res = pd.DataFrame(rows)
    if "p" in res:
        ok = res.p.notna()
        res.loc[ok, "p_holm"] = c.holm(res.loc[ok, "p"])
        res.loc[ok, "stratified_p_holm"] = c.holm(res.loc[ok, "stratified_perm_p"])
        for _, r in res[ok].iterrows():
            if r.p_holm < c.ALPHA:
                groups = {t: list(sub.loc[sub[type_col] == t, r.metric]) for t in eligible}
                for d_ in v1a.calculate_dunn(groups):
                    dunn_rows.append({"source": source, "level": level, "metric": r.metric, **d_})
    return res, pd.DataFrame(dunn_rows)


def describe(df, type_col, source, level):
    rows = []
    for t, g in df.groupby(type_col, dropna=False):
        row = {"source": source, "level": level, "type": t if isinstance(t, str) else "Unknown", "n": len(g),
               "repositories": g.full_name.nunique(), "largest_repo_share": g.full_name.value_counts(normalize=True).iloc[0]}
        for m_ in METRICS:
            row[f"{m_}_mean"] = g[m_].mean(); row[f"{m_}_median"] = g[m_].median()
            row[f"{m_}_q1"] = g[m_].quantile(.25); row[f"{m_}_q3"] = g[m_].quantile(.75)
        rows.append(row)
    return rows


def gee_model(df, type_col, outcome):
    """Poisson GEE, exchangeable within repository, robust SE; log1p(lifetime) as exposure covariate."""
    counts = df[type_col].value_counts()
    keep = [t for t in counts.index if isinstance(t, str) and t != "Unknown" and counts[t] >= c.MIN_GROUP]
    d = df[df[type_col].isin(keep)].copy()
    d["type_"] = pd.Categorical(d[type_col], categories=["Bug"] + [t for t in keep if t != "Bug"])
    d["log_life"] = np.log1p(d.lifetime_hours)
    mod = smf.gee(f"{outcome} ~ C(type_) + log_life", groups="full_name", data=d,
                  family=sm.families.Poisson(), cov_struct=sm.cov_struct.Exchangeable())
    r = mod.fit()
    ci = r.conf_int()
    out = []
    for name in r.params.index:
        out.append({"outcome": outcome, "classification": type_col, "term": name, "rate_ratio": float(np.exp(r.params[name])),
                    "ci95_low": float(np.exp(ci.loc[name, 0])), "ci95_high": float(np.exp(ci.loc[name, 1])),
                    "p": float(r.pvalues[name]), "n": int(len(d)), "clusters": int(d.full_name.nunique())})
    return out


def validation_sample(cl: pd.DataFrame, out):
    """Stratified sample (~300) for manual review. No manual labels are created."""
    rng = np.random.default_rng(c.SEED)
    strata = []
    def take(mask, k, name):
        pool = cl[mask & ~cl.index.isin([i for s in strata for i in s[1]])]
        idx = list(rng.choice(pool.index, size=min(k, len(pool)), replace=False)) if len(pool) else []
        strata.append((name, idx, int(mask.sum())))
    take(cl.extended_source.eq("native"), 40, "S1 native type")
    for t, k in (("Bug", 40), ("Feature", 20), ("Enhancement", 20), ("Documentation", 20), ("Question", 20), ("Other", 20)):
        take(cl.extended_source.eq("label") & cl.extended_type.eq(t), k, f"S2 label: {t}")
    take(cl.extended_source.eq("title"), 40, "S3 title prefix")
    take(cl.extended_status.eq("ambiguous"), 30, "S4 ambiguous")
    take(cl.extended_status.eq("missing"), 50, "S5 no signal")
    rows = []
    for name, idx, pop in strata:
        for j, i in enumerate(idx, 1):
            r = cl.loc[i]
            rows.append({"sample_id": f"{name.split()[0]}-{len(rows)+1:03d}", "stratum": name, "stratum_population": pop,
                         "url": r.html_url, "title": r.title, "labels": r.labels_joined, "native_type": r.type_name,
                         "auto_type": r.extended_type, "auto_source": r.extended_source, "auto_status": r.extended_status,
                         "label_rule_type": r.label_type, "title_rule_type": r.title_type,
                         "manual_type": "", "manual_confidence": "", "manual_unknown_reason": "", "manual_notes": "",
                         "reviewer_id": "", "verification_status": "unverified"})
    sample = pd.DataFrame(rows).sample(frac=1, random_state=c.SEED).reset_index(drop=True)
    vdir = c.out_dir("rq2", "validation")
    sample.to_csv(vdir / "classification_validation_template.csv", index=False)
    with pd.ExcelWriter(vdir / "classification_validation_template.xlsx", engine="openpyxl") as xw:
        sample.to_excel(xw, sheet_name="Review", index=False)
        pd.DataFrame({"field": ["manual_type", "manual_confidence", "manual_unknown_reason", "reviewer_id", "procedure"],
                      "allowed values / instruction": [
                          "Bug | Feature | Enhancement | Documentation | Question | Other | Unknown",
                          "High | Medium | Low",
                          "only for Unknown: 'none of the types' | 'insufficient information'",
                          "pseudonymous reviewer code (e.g. R1, R2)",
                          "Open the URL; judge the issue content (report + discussion); do not copy auto_type. "
                          "Definitions: extension_v2/CLASSIFICATION_PLAN.md and docs/manual_classification_guide.md. "
                          "Save a filled copy as classification_validation_reviewed.xlsx (never overwritten by scripts)."]}
                     ).to_excel(xw, sheet_name="Instructions", index=False)
        pd.DataFrame([(n, p, len(i)) for n, i, p in strata], columns=["stratum", "population", "sampled"]
                     ).to_excel(xw, sheet_name="Strata", index=False)
    return pd.DataFrame([(n, p, len(i)) for n, i, p in strata], columns=["stratum", "population", "sampled"])


def evaluate_manual(cl, out):
    """Metrics only if a reviewed file with manual labels exists. Nothing is invented."""
    f = c.RESULTS / "rq2" / "validation" / "classification_validation_reviewed.xlsx"
    if not f.exists():
        return {"status": "not available - manual review not performed yet"}
    rv = pd.read_excel(f, sheet_name="Review")
    rv = rv[rv.manual_type.notna() & rv.manual_type.astype(str).str.len().gt(0)]
    if rv.empty:
        return {"status": "reviewed file present but no manual labels"}
    res = {}
    for src_name, sub in rv.groupby("auto_source"):
        cm = pd.crosstab(sub.manual_type, sub.auto_type)
        cm.to_csv(out / f"confusion_matrix_{src_name}.csv")
        prf = []
        for t in TYPES:
            tp = ((sub.auto_type == t) & (sub.manual_type == t)).sum()
            fp = ((sub.auto_type == t) & (sub.manual_type != t)).sum()
            fn = ((sub.auto_type != t) & (sub.manual_type == t)).sum()
            p_ = tp / (tp + fp) if tp + fp else np.nan; r_ = tp / (tp + fn) if tp + fn else np.nan
            prf.append({"type": t, "precision": p_, "recall": r_, "f1": 2 * p_ * r_ / (p_ + r_) if p_ and r_ else np.nan, "support": int((sub.manual_type == t).sum())})
        pd.DataFrame(prf).to_csv(out / f"precision_recall_{src_name}.csv", index=False)
        res[src_name] = len(sub)
    return {"status": "evaluated", "reviewed_by_source": res}


def main():
    c.check_inputs()
    iss, ev, repos, labels = c.load()
    m = pd.read_csv(c.RESULTS / "metrics" / "issue_metrics.csv")
    out = c.out_dir("rq2")
    cls, mapping = classify(iss, labels)
    lj = labels.groupby(["repository_id", "number"]).label.agg(lambda s: " | ".join(s))
    cls["labels_joined"] = [lj.get((r, n), "") for r, n in zip(cls.repository_id, cls.number)]
    cls.drop(columns=["title"]).to_csv(out / "issue_types_v2.csv", index=False)      # titles not duplicated
    mapping.to_csv(out / "label_mapping_rules_applied.csv", index=False)
    d = m.merge(cls.drop(columns=["full_name", "type_name", "labels_count"]), on=["repository_id", "number"])
    cl = d[d.state == "closed"].copy()

    # coverage
    cov = []
    for name, g in d.groupby("full_name"):
        cov.append({"full_name": name, "group": g.group.iloc[0], "stratum": g.stratum.iloc[0], "issues": len(g),
                    "native": int(g.native_type.notna().sum()), "label": int(g.label_type.notna().sum()),
                    "title": int(g.title_type.notna().sum()), "extended": int((g.extended_type != "Unknown").sum()),
                    "extended_share": float((g.extended_type != "Unknown").mean())})
    cov = pd.DataFrame(cov)
    cov.to_csv(out / "rq2_coverage_by_repository.csv", index=False)
    dist = []
    for src, status_col in (("native_type", "native_type_status"), ("label_type", "label_type_status"),
                            ("extended_type", "extended_status")):
        for pop_name, pop in (("all", d), ("closed", cl)):
            vc = pop.groupby([pop[src].fillna("Unknown"), pop[status_col]]).size()
            for (t, st), k in vc.items():
                dist.append({"classification": src, "population": pop_name, "type": t, "status": st,
                             "issues": int(k), "share": k / len(pop)})
    pd.DataFrame(dist).to_csv(out / "rq2_type_distribution.csv", index=False)
    pd.crosstab(d.extended_source, d.extended_type).to_csv(out / "rq2_extended_source_x_type.csv")

    # descriptives + tests (closed issues)
    desc, kws, dunns = [], [], []
    for src in ("native_type", "label_type", "extended_type"):
        for level, col in (("fine", src), ("merged", src + "_merged")):
            x = cl.copy(); x[col] = x[col].fillna("Unknown")
            desc += describe(x, col, src, level)
            k, dn = kw_block(x, col, METRICS, src, level)
            kws.append(k); dunns.append(dn)
    pd.DataFrame(desc).to_csv(out / "rq2_descriptives.csv", index=False)
    kw = pd.concat(kws, ignore_index=True); kw.to_csv(out / "rq2_kruskal.csv", index=False)
    pd.concat(dunns, ignore_index=True).to_csv(out / "rq2_dunn.csv", index=False)

    # model with repository clustering (extended classification)
    gee = []
    for col in ("extended_type", "extended_type_merged"):
        x = cl.copy(); x[col] = x[col].fillna("Unknown")
        for outcome in ("event_count", "event_count_nolabel"):
            gee += gee_model(x, col, outcome)
    pd.DataFrame(gee).to_csv(out / "rq2_gee_poisson.csv", index=False)

    # classified vs unknown (label-usage confound)
    conf = cl.assign(classified=cl.extended_type.ne("Unknown")).groupby("classified").agg(
        n=("number", "size"), event_count_median=("event_count", "median"), label_events_median=("label_events", "median"),
        event_count_nolabel_median=("event_count_nolabel", "median"), lifetime_median_h=("lifetime_hours", "median")).reset_index()
    conf.to_csv(out / "rq2_classified_vs_unknown.csv", index=False)

    cl["labels_joined"] = cl["labels_joined"].fillna("")
    strata = validation_sample(cl, out)
    strata.to_csv(out / "validation" / "validation_strata.csv", index=False)
    manual = evaluate_manual(cl, out)
    c.write_json(out / "rq2_summary.json", {
        "closed_issues": len(cl), "manual_validation": manual,
        "extended_closed_type_counts": cl.extended_type.value_counts().to_dict(),
        "extended_closed_source_counts": cl.extended_source.value_counts().to_dict(),
        "native_closed_type_counts": cl.native_type.value_counts().to_dict(),
        "label_closed_type_counts": cl.label_type.value_counts().to_dict(),
        "validation_sample_size": int(strata.sampled.sum()), "classification_status": "automatic, preliminary"})
    print(cl.extended_type.value_counts().to_dict(), "| sample", int(strata.sampled.sum()))
    print(kw[kw.metric.isin(PRIMARY_METRICS)][["source", "level", "metric", "groups", "n", "H", "p_holm", "epsilon_squared", "stratified_p_holm", "partial_eta_squared"]].to_string())


if __name__ == "__main__":
    main()
