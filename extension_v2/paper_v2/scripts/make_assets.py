"""Build the figures and LaTeX tables of the article from the finished analysis results.

Reads only (never writes):  extension_v2/results/**, extension_v2/data/processed/full/events_v2.csv, crossrefs_v2.csv
Writes only:                extension_v2/paper_v2/figures/*.pdf, extension_v2/paper_v2/tables/*.tex,
                            extension_v2/paper_v2/tables/numbers_used.json

No statistical test is re-estimated here. The script re-plots and re-tabulates stored results;
the only computations are descriptive (medians, counts, shares) and Fisher-z intervals for the
per-repository Spearman coefficients that are already stored.

Run (project root):
  extension_v2\\.venv-analysis\\Scripts\\python.exe -X utf8 extension_v2\\paper_v2\\scripts\\make_assets.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PAPER = Path(__file__).resolve().parent.parent
EXT = PAPER.parent
RES = EXT / "results"
FIG = PAPER / "figures"
TAB = PAPER / "tables"
FIG.mkdir(exist_ok=True)
TAB.mkdir(exist_ok=True)

# Palette validated for colour-vision deficiency in the analysis phase (common.PALETTE, first three all-pairs safe)
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
COL_W = 3.45   # IEEE two-column width in inches

mpl.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.5, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "lines.linewidth": 1.4, "pdf.fonttype": 42,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
})

NUM: dict = {}   # every number that the text quotes from these assets


def save(fig, name):
    fig.tight_layout(pad=0.2)          # keep all labels inside the column width, so the font is not scaled down
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"CreationDate": None})
    fig.savefig(FIG / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def short(p: str) -> str:
    """CREATE -> A -> B -> CLOSE  ->  'A→B' (no events: '∅')."""
    toks = [t.strip() for t in p.split("->")][1:-1]
    return "→".join(toks) if toks else "(no event)"


def tex_pattern(p: str) -> str:
    """Middle part of a pattern (without the leading CREATE and trailing CLOSE) in small caps."""
    toks = [t.strip() for t in p.split("->")][1:-1]
    if not toks:
        return r"(no event)"
    return r"$\rightarrow$".join(r"\textsc{%s}" % t.lower().replace("_", r"\_") for t in toks)


def f(x, d=2):
    return f"{x:.{d}f}"


def pct(x, d=1):
    return f"{100 * x:.{d}f}"


def thousands(n):
    return f"{int(n):,}".replace(",", "\\,")


def write_table(name, body):
    (TAB / f"{name}.tex").write_text(body, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------------- data
m = pd.read_csv(RES / "metrics" / "issue_metrics.csv")
closed = m[m.state == "closed"].copy()
assert len(m) == 5682 and len(closed) == 4827
cls = pd.read_csv(RES / "rq2_validation" / "classifications_A_B.csv")
NUM["issues"], NUM["closed"], NUM["open"] = len(m), len(closed), int((m.state == "open").sum())

# ============================================================== Table I: dataset by stratum
# all timeline events: first collection pass + cross-references of the second pass
ev = pd.concat([pd.read_csv(EXT / "data" / "processed" / "full" / f, usecols=["full_name"])
                for f in ("events_v2.csv", "crossrefs_v2.csv")], ignore_index=True)
ev_by_repo = ev.groupby("full_name").size()
km = pd.read_csv(RES / "rq3" / "rq3_km_summary.csv").set_index("group")
rows = []
order = ["C++", "Go", "Java", "JavaScript/TypeScript", "Python", "Rust"]
for s in order:
    g = m[(m.group == "B") & (m.stratum == s)]
    rows.append((s, g.full_name.nunique(), len(g), (g.state == "closed").sum(), (g.state == "open").sum(),
                 int(ev_by_repo[g.full_name.unique()].sum()), g[g.state == "closed"].lifetime_hours.median(),
                 km.loc[s, "km_median_h"]))
gA = m[m.group == "A"]
rows.append((r"Additional$^{\mathrm{a}}$", gA.full_name.nunique(), len(gA), (gA.state == "closed").sum(),
             (gA.state == "open").sum(), int(ev_by_repo[gA.full_name.unique()].sum()),
             gA[gA.state == "closed"].lifetime_hours.median(), km.loc["group A", "km_median_h"]))
tot = ("Total", m.full_name.nunique(), len(m), len(closed), NUM["open"], int(ev_by_repo.sum()),
       closed.lifetime_hours.median(), km.loc["all issues", "km_median_h"])
NUM["events_total"] = tot[5]
NUM["median_lifetime_closed_h"] = round(tot[6], 1)
NUM["km_median_all_h"] = round(tot[7], 1)
lines = []
for r in rows + [tot]:
    name = r"\textbf{Total}" if r[0] == "Total" else r[0].replace("JavaScript/TypeScript", "JS/TS")
    lines.append(f"{name} & {r[1]} & {thousands(r[2])} & {thousands(r[3])} & {thousands(r[4])} & "
                 f"{thousands(r[5])} & {r[6]:.1f} & {r[7]:.1f} \\\\")
    if r[0].startswith("Additional"):
        lines.append(r"\hline")
write_table("tab_dataset", "\n".join([
    r"\begin{table}[!t]",
    r"\caption{Dataset: issues created in 2024, sampled per repository}",
    r"\label{tab:dataset}",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{3pt}",
    r"\begin{tabular}{|l|r|r|r|r|r|r|r|}",
    r"\hline",
    r"\textbf{Stratum} & \textbf{Rep.} & \textbf{Issues} & \textbf{Closed} & \textbf{Open} & \textbf{Events} & "
    r"\textbf{Med.\,C} & \textbf{Med.\,KM} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\multicolumn{8}{p{0.92\columnwidth}}{\scriptsize $^{\mathrm{a}}$Six Python repositories and React, "
    r"included by the author's decision, not by the eligibility criteria. JS/TS: JavaScript/TypeScript. "
    r"Events: all timeline events. Med.\,C: median lifetime "
    r"(hours) of closed issues only. Med.\,KM: Kaplan-Meier median time to closure (hours) with open issues "
    r"right-censored.}",
    r"\end{tabular}",
    r"\end{table}", ""]))

# ============================================================== Table II + Fig. 1: RQ1 patterns
top = pd.read_csv(RES / "rq1" / "rq1_top20_patterns.csv")
pr = pd.read_csv(RES / "rq1" / "rq1_per_repository.csv") if (RES / "rq1" / "rq1_per_repository.csv").exists() else None
# number of repositories in which each pattern occurs (descriptive)
nrepo = closed.groupby("pattern").full_name.nunique()
lines = []
for _, r in top.head(8).iterrows():
    lines.append(f"{int(r['rank'])} & {tex_pattern(r.pattern)} & {int(r.issues)} & {pct(r.share)} & "
                 f"{pct(r.ci95_low_repo_bootstrap)}-{pct(r.ci95_high_repo_bootstrap)} & {nrepo[r.pattern]} \\\\")
NUM["top_patterns"] = [{"pattern": r.pattern, "n": int(r.issues), "share": round(r.share, 4),
                        "ci": [round(r.ci95_low_repo_bootstrap, 4), round(r.ci95_high_repo_bootstrap, 4)],
                        "repos": int(nrepo[r.pattern])} for _, r in top.head(8).iterrows()]
write_table("tab_rq1_top", "\n".join([
    r"\begin{table}[!t]",
    r"\caption{The eight most frequent lifecycle patterns of closed issues ($n=4\,827$)}",
    r"\label{tab:rq1top}",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{2.5pt}",
    r"\begin{tabular}{|r|l|r|r|c|r|}",
    r"\hline",
    r"\textbf{\#} & \textbf{Pattern (\textsc{create}$\rightarrow\dots\rightarrow$\textsc{close})} & \textbf{$n$} & "
    r"\textbf{\%} & \textbf{95\% CI} & \textbf{Rep.} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\multicolumn{6}{p{0.92\columnwidth}}{\scriptsize Patterns are shown without the leading \textsc{create} and "
    r"the trailing \textsc{close}. CI: repository-cluster bootstrap (2\,000 resamples). "
    r"Rep.: number of the 31 repositories in which the pattern occurs.}",
    r"\end{tabular}",
    r"\end{table}", ""]))

# Fig. 1: coverage of closed issues by the k most frequent patterns (long tail), two representations.
# (Replaces an earlier bar chart of the top patterns, which duplicated Table II.)
fig, ax = plt.subplots(figsize=(COL_W, 2.0))
NUM["fig1_coverage"] = {}
for col, lab, colr, ls in (("pattern", "Primary representation", BLUE, "-"),
                           ("pattern_collapsed", "Repeated events collapsed", ORANGE, "--")):
    vc_ = closed[col].value_counts().to_numpy()
    cum = np.cumsum(vc_) / len(closed)
    k = np.arange(1, len(vc_) + 1)
    ax.step(k, 100 * cum, where="post", color=colr, ls=ls, label=f"{lab} ({len(vc_):,} patterns)".replace(",", " "))
    first_once = int(np.argmax(vc_ == 1)) + 1
    NUM["fig1_coverage"][col] = {"patterns": int(len(vc_)), "top5": float(cum[4]), "top20": float(cum[19]),
                                 "rank_first_singleton": first_once, "coverage_before_singletons": float(cum[first_once - 2])}
    ax.plot([first_once], [100 * cum[first_once - 2]], marker="o", ms=3, color=colr)
ax.set_xscale("log")
ax.set_xlim(1, 3000)
ax.set_ylim(0, 100)
ax.set_xlabel("Number of most frequent patterns, $k$ (log scale)")
ax.set_ylabel("Closed issues covered (%)")
ax.legend(loc="upper left", frameon=False)
save(fig, "fig_rq1_coverage")

# ============================================================== Table III: RQ1 representation sensitivity
sens = pd.read_csv(RES / "rq1" / "rq1_sensitivity_summary.csv").set_index("variant")
labels = [("primary_v2", "Primary"),
          ("v1_rules", "End at last \\textit{closed} event"),
          ("no_mention_subscribe", "No mention/subscribe"),
          ("no_auxiliary", "No auxiliary events"),
          ("collapsed_repeats", "Repeats collapsed"),
          ("no_ms_and_collapsed", "No ment./subscr., collapsed"),
          ("ties_random_200x (median)", "Random tie order (200 runs)"),
          ("without_crossrefs_first_pass", "No cross-references")]
lines = []
for k, lab in labels:
    r = sens.loc[k]
    t1 = r.top1_pattern
    t1tex = "\\textsc{comment}" if t1 in ("CREATE -> COMMENT -> CLOSE", "same in 200/200") \
        else "\\textsc{label}$\\rightarrow$\\textsc{comment}"
    lines.append(f"{lab} & {thousands(r.distinct_patterns)} & {pct(r.issues_with_unique_pattern_share)} & "
                 f"{pct(r.top5)} & {t1tex} \\\\")
NUM["rq1_sensitivity"] = {k: {"distinct": int(sens.loc[k].distinct_patterns),
                              "unique": round(sens.loc[k].issues_with_unique_pattern_share, 4),
                              "top1_share": round(sens.loc[k].top1, 4),
                              "top5": round(sens.loc[k].top5, 4), "top1": sens.loc[k].top1_pattern} for k, _ in labels}
write_table("tab_rq1_sens", "\n".join([
    r"\begin{table}[!t]",
    r"\caption{Sensitivity of the pattern distribution to the event representation}",
    r"\label{tab:rq1sens}",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{1.4pt}",
    r"\begin{tabular}{|l|r|r|r|l|}",
    r"\hline",
    r"\textbf{Representation} & \textbf{Patt.} & \textbf{Uniq.\,\%} & \textbf{Top-5\,\%} & \textbf{Top pattern} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\multicolumn{5}{p{0.92\columnwidth}}{\scriptsize Patt.: distinct patterns. Uniq.: closed issues whose "
    r"pattern occurs only once. Top pattern: most frequent pattern without the leading \textsc{create} and the "
    r"trailing \textsc{close}. Collapsing replaces runs of the same "
    r"event (e.g., \textsc{label}$\rightarrow$\textsc{label}) by one token.}",
    r"\end{tabular}",
    r"\end{table}", ""]))

# ============================================================== RQ2: primary classification (consensus, F/E merged)
cc = cls[["full_name", "number", "consensus_merged", "A_ext_merged", "B_merged"]]
d2 = closed.merge(cc, on=["full_name", "number"], how="left", validate="one_to_one")
assert d2.consensus_merged.notna().all()
types = ["Bug", "Feature/Enhancement", "Documentation", "Question", "Other", "Unknown"]
lines = []
NUM["rq2_primary"] = {}
for t in types:
    g = d2[d2.consensus_merged == t]
    share_max = g.full_name.value_counts(normalize=True).max()
    q = g.event_count.quantile([.25, .5, .75])
    NUM["rq2_primary"][t] = {"n": len(g), "repos": int(g.full_name.nunique()), "max_repo_share": round(share_max, 3),
                             "ev_median": float(q[.5]), "ev_q1": float(q[.25]), "ev_q3": float(q[.75]),
                             "distinct_median": float(g.distinct_event_types.median()),
                             "nolabel_median": float(g.event_count_nolabel.median()),
                             "label_events_median": float(g.label_events.median())}
    tname = t.replace("Feature/Enhancement", "Feature/Enh.")
    if t == "Unknown":
        lines.append(r"\hline")
        tname = r"\textit{Unknown}"
    lines.append(f"{tname} & {thousands(len(g))} & {g.full_name.nunique()} & {pct(share_max, 0)} & "
                 f"{q[.5]:.0f} ({q[.25]:.0f}-{q[.75]:.0f}) & {g.distinct_event_types.median():.0f} & "
                 f"{g.event_count_nolabel.median():.0f} \\\\")
typed = d2[d2.consensus_merged != "Unknown"]
NUM["rq2_typed_n"] = len(typed)
NUM["rq2_typed_share"] = round(len(typed) / len(d2), 4)
unk = d2[d2.consensus_merged == "Unknown"]
NUM["rq2_typed_vs_unknown"] = {"typed_ev_median": float(typed.event_count.median()),
                               "unknown_ev_median": float(unk.event_count.median()),
                               "typed_nolabel_median": float(typed.event_count_nolabel.median()),
                               "unknown_nolabel_median": float(unk.event_count_nolabel.median())}
write_table("tab_rq2_types", "\n".join([
    r"\begin{table}[!t]",
    r"\caption{Complexity of closed issues by issue type (primary consensus classification)}",
    r"\label{tab:rq2types}",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{2.5pt}",
    r"\begin{tabular}{|l|r|r|r|c|r|r|}",
    r"\hline",
    r"\textbf{Type} & \textbf{$n$} & \textbf{Rep.} & \textbf{Max\,\%} & \textbf{Events, med. (IQR)} & "
    r"\textbf{Dist.} & \textbf{No-lab.} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\multicolumn{7}{p{0.92\columnwidth}}{\scriptsize Max\,\%: share of the type contributed by its largest "
    r"repository. Events: \textit{event\_count}; Dist.: median \textit{distinct\_event\_types}; No-lab.: median "
    r"\textit{event\_count} without label events. Unknown is not tested.}",
    r"\end{tabular}",
    r"\end{table}", ""]))

# ============================================================== Table V: RQ2 robustness across classifications
sv = pd.read_csv(RES / "rq2_validation" / "rq2_sensitivity_by_classification.csv")
gee = pd.read_csv(RES / "rq2_validation" / "rq2_gee_by_classification.csv")
variants = [("consensus_merged_FE", "Consensus A$=$B, F/E merged$^{\\ast}$", "Feature/Enhancement"),
            ("A_original_merged_FE", "Classifier A, F/E merged", "Feature/Enhancement"),
            ("B_alternative_merged_FE", "Classifier B, F/E merged", "Feature/Enhancement"),
            ("A_original_extended", "Classifier A, fine types", "Feature"),
            ("B_alternative", "Classifier B, fine types", "Feature"),
            ("consensus_A_and_B", "Consensus A$=$B, fine types", "Feature")]


def rr(v, outcome, t):
    r = gee[(gee.variant == v) & (gee.outcome == outcome) & (gee.type_vs_Bug == t)].iloc[0]
    return r.rate_ratio, r.ci95_low, r.ci95_high, r.p


def rrtex(x):
    star = "" if (x[1] <= 1 <= x[2]) else "$^{\\dagger}$"
    return f"{x[0]:.2f} ({x[1]:.2f}-{x[2]:.2f}){star}"


lines = []
NUM["rq2_variants"] = {}
for v, lab, ft in variants:
    s = sv[sv.variant == v].set_index("metric")
    e1, e2 = s.loc["event_count"], s.loc["event_count_nolabel"]
    q1, q2 = rr(v, "event_count", "Question"), rr(v, "event_count_nolabel", "Question")
    f1, f2 = rr(v, "event_count", ft), rr(v, "event_count_nolabel", ft)
    NUM["rq2_variants"][v] = {"n": int(e1.n), "eps2_ev": round(e1.epsilon_squared, 4),
                              "eps2_distinct": round(s.loc["distinct_event_types"].epsilon_squared, 4),
                              "eps2_nolabel": round(e2.epsilon_squared, 4),
                              "peta2_ev": round(e1.partial_eta_squared, 4),
                              "peta2_distinct": round(s.loc["distinct_event_types"].partial_eta_squared, 4),
                              "strat_p_holm_ev": round(e1.stratified_p_holm, 4),
                              "strat_p_holm_nolabel": round(e2.stratified_p_holm, 4),
                              "kw_p_holm_ev": float(e1.p_holm), "H_ev": round(e1.H, 1),
                              "rr_question": [round(x, 3) for x in q1], "rr_question_nolabel": [round(x, 3) for x in q2],
                              "rr_feature": [round(x, 3) for x in f1], "rr_feature_nolabel": [round(x, 3) for x in f2]}
    lines.append(f"{lab} & {thousands(e1.n)} & {e1.epsilon_squared:.3f} & {e2.epsilon_squared:.3f} & "
                 f"{e1.partial_eta_squared:.3f} & {rrtex(q1)} & {rrtex(f1)} & {rrtex(f2)} \\\\")
write_table("tab_rq2_robust", "\n".join([
    r"\begin{table*}[!t]",
    r"\caption{Effect of issue type on lifecycle complexity under alternative classifications (closed issues, types with $n\geq20$)}",
    r"\label{tab:rq2robust}",
    r"\centering",
    r"\footnotesize",
    r"\begin{tabular}{|l|r|r|r|r|c|c|c|}",
    r"\hline",
    r"\textbf{Classification} & \textbf{$n$} & \textbf{$\eta^2_H$} & \textbf{$\eta^2_H$ no-lab.} & "
    r"\textbf{Part.\ $\eta^2$} & \textbf{RR Question/Bug} & \textbf{RR Feature/Bug} & "
    r"\textbf{RR Feature/Bug, no-lab.} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\multicolumn{8}{p{0.9\textwidth}}{\scriptsize $^{\ast}$Primary classification. $\eta^2_H$: Kruskal-Wallis "
    r"effect size ignoring repositories; Part.\ $\eta^2$: share of rank variance explained by type within "
    r"repositories (stratified test), both for \textit{event\_count}; no-lab.: \textit{event\_count} without label "
    r"events. RR: rate ratio of \textit{event\_count} from a "
    r"Poisson GEE clustered by repository and adjusted for $\log(1+\mathrm{lifetime})$, with 95\% robust CI; "
    r"$^{\dagger}$CI excludes 1. Feature: Feature/Enhancement in the merged rows, Feature alone in the fine-type rows.}",
    r"\end{tabular}",
    r"\end{table*}", ""]))

# Fig. 2: event_count and event_count without label events by primary type
fig, axes = plt.subplots(1, 2, figsize=(COL_W, 1.9), sharey=True)
tt = types[:-1]
for ax, col, title in [(axes[0], "event_count", "All lifecycle events"),
                       (axes[1], "event_count_nolabel", "Without label events")]:
    data = [d2.loc[d2.consensus_merged == t, col].values for t in tt]
    bp = ax.boxplot(data, orientation="horizontal", whis=(10, 90), showfliers=False, widths=0.55, patch_artist=True,
                    medianprops=dict(color=INK, linewidth=1.1), boxprops=dict(facecolor="#cde2fb", edgecolor=BLUE,
                                                                                linewidth=0.7),
                    whiskerprops=dict(color=BLUE, linewidth=0.7), capprops=dict(color=BLUE, linewidth=0.7))
    ax.set_title(title, pad=3)
    ax.set_xlabel("Events before closure")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(-0.5, 22)
axes[0].set_yticks(np.arange(1, len(tt) + 1), [t.replace("Feature/Enhancement", "Feature/Enh.") +
                                               f" ({(d2.consensus_merged == t).sum()})" for t in tt])
axes[0].invert_yaxis()
fig.tight_layout(w_pad=0.6)
save(fig, "fig_rq2_types")

# ============================================================== RQ3
corr = pd.read_csv(RES / "rq3" / "rq3_correlations.csv").set_index("metric")
summ = json.load(open(RES / "rq3" / "rq3_summary.json", encoding="utf-8"))
mix = pd.read_csv(RES / "rq3" / "rq3_mixed_model.csv").set_index("metric")
within = pd.read_csv(RES / "rq3" / "rq3_within_repository_v1method.csv")
NUM["rq3_within_raw"] = within.to_dict(orient="records")
lines = []
NUM["rq3_corr"] = {}
for k, lab in [("event_count", "Event count"), ("distinct_event_types", "Distinct event types"),
               ("event_count_nolabel", "Event count, no label events"), ("event_count_human", "Event count, no bot events"),
               ("comment_count", "Comment count")]:
    r = corr.loc[k]
    meta = summ["meta_analysis_random_effects"].get(k)
    w = within[within.metric == k] if "metric" in within.columns else pd.DataFrame()
    NUM["rq3_corr"][k] = {"rho": round(r.spearman_rho, 3), "fisher": r.rho_ci95_fisher,
                          "repo_boot": r.rho_ci95_boot_repository, "pearson_raw": round(r.pearson_r_raw, 3),
                          "pearson_log": round(r.pearson_r_log1p, 3)}
    metatex = (f"{meta['pooled_rho_random']:.2f} ({meta['ci95'][0]:.2f}-{meta['ci95'][1]:.2f})"
               if meta else "n/a")
    blo, bhi = (float(x) for x in r.rho_ci95_boot_repository.split("–"))
    lines.append(f"{lab} & {r.spearman_rho:.2f} & {blo:.2f}-{bhi:.2f} & {metatex} \\\\")
write_table("tab_rq3_corr", "\n".join([
    r"\begin{table}[!t]",
    r"\caption{Spearman correlation of complexity with lifetime (closed issues, $n=4\,827$)}",
    r"\label{tab:rq3corr}",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{3pt}",
    r"\begin{tabular}{|l|r|c|c|}",
    r"\hline",
    r"\textbf{Metric} & \textbf{$\rho$} & \textbf{Repo.\ boot.\ CI} & \textbf{Random-eff.\ $\rho$ (CI)} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\multicolumn{4}{p{0.92\columnwidth}}{\scriptsize Repo.\ boot.\ CI: 95\% repository-cluster bootstrap. "
    r"Random-eff.: random-effects pooling of the 30 per-repository coefficients (one repository with nine issues "
    r"has too few closed issues and is omitted). All Holm-adjusted $p<10^{-15}$.}",
    r"\end{tabular}",
    r"\end{table}", ""]))
NUM["rq3_meta_event_count"] = summ["meta_analysis_random_effects"]["event_count"]
NUM["rq3_mixed"] = {k: {"coef": round(mix.loc[k].coef, 3), "lo": round(mix.loc[k].ci95_low, 3),
                        "hi": round(mix.loc[k].ci95_high, 3),
                        "factor": round(mix.loc[k].lifetime_factor_per_doubling_of_1plus_metric, 2)} for k in mix.index}
NUM["rq3_pattern_groups"] = summ["pattern_groups_primary"]

# Table VII: Cox models
cox = pd.read_csv(RES / "rq3" / "rq3_cox_models.csv")
sv_ = summ["survival"]


def parse(ci):
    a = json.loads(ci) if isinstance(ci, str) else ci
    return a


rows = [("Stratified by repository (primary)", sv_["cox_time_varying_stratified"]),
        ("Not stratified", sv_["cox_time_varying_unstratified"]),
        ("Events counted with 1\\,h lag", sv_["cox_time_varying_lag_1h"]),
        ("Events counted with 24\\,h lag", sv_["cox_time_varying_lag_24h"])]
lines = []
NUM["rq3_cox"] = {}
for lab, d in rows:
    ci = d["log_cum_HR_ci95_repo_bootstrap"]
    NUM["rq3_cox"][lab] = [round(d["log_cum_HR"], 3), round(ci[0], 3), round(ci[1], 3)]
    lines.append(f"{lab} & {d['log_cum_HR']:.2f} & {ci[0]:.2f}-{ci[1]:.2f} \\\\")
ph, ph24 = sv_["ph_check_time_interaction"], sv_["ph_check_lag_24h"]
win = pd.DataFrame(sv_["age_windows"])
ro = pd.DataFrame(sv_["recent_vs_old"])
NUM["rq3_ph"] = {"no_lag": ph, "lag1": sv_["ph_check_lag_1h"], "lag24": ph24, "lifelines": sv_.get("cox_crosscheck_lifelines"),
                 "age_windows": sv_["age_windows"], "recent_vs_old": sv_["recent_vs_old"], "landmarks": sv_["landmarks"]}
win_order = ["0-1h", "1-24h", "1-7d", "7-30d", "30-365d", ">365d"]
win_rows = []
for lag, lab in ((0.0, "No lag"), (1.0, "1\\,h lag"), (24.0, "24\\,h lag")):
    g = win[win.lag_h == lag].set_index("window").HR
    win_rows.append(lab + " & " + " & ".join(f"{g[w]:.2f}" if w in g.index else "n/a" for w in win_order) + " \\\\")
ro_rows = []
for lag, lab in ((0.0, "No lag"), (1.0, "1\\,h lag"), (24.0, "24\\,h lag")):
    r = ro[(ro.lag_h == lag) & (ro.recent_window_h == 720)].iloc[0]
    ro_rows.append(f"{lab} & {r.HR_recent:.2f} ({r.HR_recent_low:.2f}-{r.HR_recent_high:.2f}) & "
                   f"{r.HR_old:.2f} ({r.HR_old_low:.2f}-{r.HR_old_high:.2f}) \\\\")
write_table("tab_rq3_cox", "\n".join([
    r"\begin{table}[!t]",
    r"\caption{Cox models with time-varying activity, stratified by repository unless stated (all issues, $n=5\,682$, 4\,827 closures)}",
    r"\label{tab:rq3cox}",
    r"\centering",
    r"\footnotesize",
    r"\setlength{\tabcolsep}{2.6pt}",
    r"\begin{tabular}{|l|r|c|}",
    r"\hline",
    r"\textbf{(a) All events up to $t$} & \textbf{HR} & \textbf{95\% CI} \\",
    r"\hline",
    *lines,
    r"\hline",
    r"\end{tabular}",
    r"",
    r"\vspace{3pt}",
    r"\begin{tabular}{|l|r|r|r|r|r|r|}",
    r"\hline",
    r"\textbf{(b) HR by age} & \textbf{0-1\,h} & \textbf{1-24\,h} & \textbf{1-7\,d} & \textbf{7-30\,d} & \textbf{30\,d-1\,yr} & \textbf{$>$1\,yr} \\",
    r"\hline",
    *win_rows,
    r"\hline",
    r"\end{tabular}",
    r"",
    r"\vspace{3pt}",
    r"\begin{tabular}{|l|c|c|}",
    r"\hline",
    r"\textbf{(c) Two covariates} & \textbf{HR last 30\,d} & \textbf{HR earlier} \\",
    r"\hline",
    *ro_rows,
    r"\hline",
    r"\end{tabular}",
    r"",
    r"\vspace{2pt}",
    r"\parbox{0.95\columnwidth}{\scriptsize HR per one-unit increase of $\log(1+\text{events})$; "
    r"HR\,$>1$ means faster closure. (a) one constant coefficient; (b) separate models per window of issue age "
    r"(CIs in Fig.~\ref{fig:rq3surv}); (c) events of the last 30 days and earlier events as separate covariates. "
    r"CIs: repository-cluster bootstrap.}",
    r"\end{table}", ""]))

# Fig. 3: lifetime by event count (closed issues), median and IQR
g = closed.assign(ec=np.minimum(closed.event_count, 20))
st = g.groupby("ec").lifetime_hours.agg(n="size", med="median", q1=lambda s: s.quantile(.25),
                                        q3=lambda s: s.quantile(.75)).reset_index()
st = st[st.n >= 20]
fig, ax = plt.subplots(figsize=(COL_W, 1.95))
ax.fill_between(st.ec, st.q1, st.q3, color="#cde2fb", lw=0, label="Interquartile range", zorder=1)
ax.plot(st.ec, st.med, color=BLUE, marker="o", ms=2.6, label="Median", zorder=2)
ax.set_yscale("log")
ax.set_yticks([1, 10, 100, 1000, 10000], ["1 h", "10 h", "100 h", "1 000 h", "10 000 h"])
ax.set_xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", "20+"])
ax.set_xlabel("Lifecycle events before closure")
ax.set_ylabel("Lifetime")
ax.legend(loc="lower right", frameon=False)
save(fig, "fig_rq3_lifetime_by_events")

# Fig. 4: per-repository Spearman forest
per = pd.read_csv(RES / "rq3" / "rq3_per_repository_spearman.csv")
per = per[per.metric == "event_count"].sort_values("rho").reset_index(drop=True)
z = np.arctanh(per.rho)
se = 1 / np.sqrt(per.n - 3)
per["lo"], per["hi"] = np.tanh(z - 1.96 * se), np.tanh(z + 1.96 * se)
meta = summ["meta_analysis_random_effects"]["event_count"]
fig, ax = plt.subplots(figsize=(COL_W, 3.5))
yy = np.arange(len(per))
ax.axvspan(*meta["prediction_interval95"], color="#eeeeec", zorder=0, label="95% prediction interval")
ax.axvline(meta["pooled_rho_random"], color=ORANGE, lw=1.0, label=f"Pooled $\\rho$ = {meta['pooled_rho_random']:.2f}")
ax.errorbar(per.rho, yy, xerr=[per.rho - per.lo, per.hi - per.rho], fmt="o", ms=2.5, color=BLUE,
            ecolor=BLUE, elinewidth=0.7, capsize=0)
ax.set_yticks(yy, [n if n.endswith('/core') else n.split('/')[1] for n in per.repository], fontsize=6)
ax.axvline(0, color=INK2, lw=0.6)
ax.set_xlabel("Spearman $\\rho$ (event count vs. lifetime), 95% Fisher CI")
ax.set_xlim(-0.25, 1)
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right", frameon=True, framealpha=0.95, edgecolor="none")
NUM["rq3_per_repo_range"] = [round(per.rho.min(), 3), round(per.rho.max(), 3)]
save(fig, "fig_rq3_forest")

# Fig. 5: KM curve + hazard ratio per window of issue age
kmc = pd.read_csv(RES / "rq3" / "rq3_km_curves.csv")
kmc = kmc[kmc.group == "all issues"].sort_values("time_hours")
fig, axes = plt.subplots(1, 2, figsize=(COL_W, 1.85))
ax = axes[0]
tpos = kmc[kmc.time_hours > 0]
ax.step(tpos.time_hours, tpos.survival, where="post", color=BLUE)
ax.set_xscale("log")
ax.set_xlim(0.05, 3e4)
ax.set_ylim(0, 1)
ax.set_xticks([0.1, 1, 24, 720, 8760], ["6 min", "1 h", "1 d", "30 d", "1 yr"])
ax.set_xlabel("Issue age")
ax.set_ylabel("Share still open")
ax.axhline(0.5, color=INK2, lw=0.5, ls=":")
ax.set_title("Kaplan-Meier (all issues)", pad=3)
ax = axes[1]
for lag, lab, col, mk, dx in ((0.0, "No lag", BLUE, "o", -0.2), (1.0, "1 h lag", ORANGE, "s", 0.0), (24.0, "24 h lag", AQUA, "^", 0.2)):
    g = win[win.lag_h == lag]
    x = np.array([win_order.index(w) for w in g.window]) + dx
    ax.errorbar(x, g.HR, yerr=[g.HR - g.ci_low, g.ci_high - g.HR], fmt=mk, ms=2.8, color=col, ecolor=col, elinewidth=0.8, label=lab)
ax.axhline(1, color=INK2, lw=0.6)
ax.set_yscale("log")
ax.set_ylim(0.8, 12)
ax.set_xticks(range(6), ["<1 h", "1 d", "7 d", "30 d", "1 yr", ">1 yr"], fontsize=6)
ax.set_yticks([1, 2, 4, 8], ["1", "2", "4", "8"])
ax.minorticks_off()
ax.set_xlabel("Issue age up to")
ax.set_ylabel("Hazard ratio of closure")
ax.set_title("Hazard ratio by issue age", pad=3)
ax.legend(loc="upper right", frameon=False, handletextpad=0.2, borderpad=0.1)
fig.tight_layout(w_pad=0.8)
save(fig, "fig_rq3_survival")

(TAB / "numbers_used.json").write_text(json.dumps(NUM, indent=1, default=float, ensure_ascii=False),
                                       encoding="utf-8")
print("figures:", sorted(p.name for p in FIG.glob("*.pdf")))
print("tables:", sorted(p.name for p in TAB.glob("*.tex")))
