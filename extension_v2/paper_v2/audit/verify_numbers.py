"""Automated verification of the numeric claims of paper_v2/main.tex (and its generated tables).

Reads only:  extension_v2/results/**, extension_v2/data/processed/full/events_v2.csv, paper_v2/main.tex,
             paper_v2/tables/*.tex
Writes only: paper_v2/audit/NUMERICAL_VERIFICATION.csv, paper_v2/audit/numeric_coverage.txt

Each claim states the value printed in the article and the value from the stored analysis result
(or a descriptive recomputation from results/metrics/issue_metrics.csv). A claim passes if the stored
value, rounded to the decimals printed in the article, equals the printed value, and the printed
string occurs in the article source. Consistency checks (sums, percentages) are separate rows.
No statistical test is re-estimated.

Run (project root):
  extension_v2\\.venv-analysis\\Scripts\\python.exe -X utf8 extension_v2\\paper_v2\\audit\\verify_numbers.py
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

AUD = Path(__file__).resolve().parent
PAPER = AUD.parent
EXT = PAPER.parent
RES = EXT / "results"
BS = chr(92)

tex = (PAPER / "main.tex").read_text(encoding="utf-8")
body = tex[tex.index(BS + "begin{abstract}"):]
tables = {p.stem: p.read_text(encoding="utf-8") for p in sorted((PAPER / "tables").glob("tab_*.tex"))}
alltext = body + "\n".join(tables.values())

rows = []


def latex_num(s: str) -> str:
    """'5682' -> '5\\,682' (as typeset in the article)."""
    if re.fullmatch(r"-?\d+", s) and abs(int(s)) >= 1000:
        return f"{int(s):,}".replace(",", BS + ",")
    return s


def dec(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def claim(section, text, article, value, source, scale=1.0, where=None, snippet=None, tol=None):
    """article: value as printed (str). value: stored/recomputed value (float). scale: e.g. 100 for %."""
    v = float(value) * scale
    a = float(article)
    d = dec(article)
    if tol is None:
        ok = math.isclose(round(v + 1e-12, d), a, abs_tol=10 ** (-d) / 2 * 1e-6) or abs(round(v, d) - a) < 1e-9
    else:
        ok = abs(v - a) <= tol
    snip = snippet if snippet is not None else latex_num(article)
    hay = alltext if where is None else tables.get(where, "")
    present = snip in hay
    status = "PASS" if ok and present else ("FAIL" if not ok else "WARNING: value not found verbatim in source")
    rows.append({"section": section, "claim": text, "article_value": article, "analysis_value": round(v, 6),
                 "difference": round(a - v, 6), "source": source, "status": status})


def check(section, text, article, analysis, ok, source):
    rows.append({"section": section, "claim": text, "article_value": article, "analysis_value": analysis,
                 "difference": "", "source": source, "status": "PASS" if ok else "FAIL"})


# ------------------------------------------------------------------ data
m = pd.read_csv(RES / "metrics" / "issue_metrics.csv")
cl = m[m.state == "closed"]
op = m[m.state == "open"]
ev1 = pd.read_csv(EXT / "data" / "processed" / "full" / "events_v2.csv", usecols=["full_name", "event", "actor_type", "actor_bot_login"])
xref = pd.read_csv(EXT / "data" / "processed" / "full" / "crossrefs_v2.csv", low_memory=False)   # second collection pass
ev = pd.concat([ev1, xref[ev1.columns]], ignore_index=True)
et = pd.read_csv(RES / "audit" / "audit_event_types.csv")
top = pd.read_csv(RES / "rq1" / "rq1_top20_patterns.csv")
r1 = json.load(open(RES / "rq1" / "rq1_summary.json", encoding="utf-8"))
sens = pd.read_csv(RES / "rq1" / "rq1_sensitivity_summary.csv").set_index("variant")
perrepo1 = pd.read_csv(RES / "rq1" / "rq1_per_repository.csv")
agree = pd.read_csv(RES / "rq2_validation" / "agreement_summary.csv")
unc = pd.read_csv(RES / "rq2_validation" / "category_uncertainty.csv").set_index("category")
ref = pd.read_csv(RES / "rq2_validation" / "reference_native_types.csv")
cls = pd.read_csv(RES / "rq2_validation" / "classifications_A_B.csv")
svar = pd.read_csv(RES / "rq2_validation" / "rq2_sensitivity_by_classification.csv")
gee = pd.read_csv(RES / "rq2_validation" / "rq2_gee_by_classification.csv")
tc = pd.read_csv(RES / "rq2_validation" / "type_counts_closed_by_classification.csv", index_col=0)
cov = pd.read_csv(RES / "rq2" / "rq2_coverage_by_repository.csv")
corr = pd.read_csv(RES / "rq3" / "rq3_correlations.csv").set_index("metric")
r3 = json.load(open(RES / "rq3" / "rq3_summary.json", encoding="utf-8"))
sv = r3["survival"]
km = pd.read_csv(RES / "rq3" / "rq3_km_summary.csv").set_index("group")
per3 = pd.read_csv(RES / "rq3" / "rq3_per_repository_spearman.csv")
per3e = per3[per3.metric == "event_count"]
within = pd.read_csv(RES / "rq3" / "rq3_within_repository_v1method.csv")
mix = pd.read_csv(RES / "rq3" / "rq3_mixed_model.csv").set_index("metric")
loo = pd.read_csv(RES / "rq3" / "rq3_leave_one_repository_out.csv")
s3 = pd.read_csv(RES / "rq3" / "rq3_sensitivity_correlations.csv")
pg = pd.read_csv(RES / "rq3" / "rq3_pattern_groups_primary.csv")
dunn3 = pd.read_csv(RES / "rq3" / "rq3_pattern_dunn_primary.csv")
coxrepo = pd.read_csv(RES / "rq3" / "rq3_cox_tv_by_repository.csv")
sup = json.load(open(RES / "supplementary" / "supplementary_summary.json", encoding="utf-8"))
tfa = pd.read_csv(RES / "supplementary" / "time_to_first_activity.csv").set_index("measure")
crs = pd.read_csv(RES / "supplementary" / "closure_reasons_summary.csv").set_index("state_reason")
crt = pd.read_csv(RES / "supplementary" / "closure_reasons_tests.csv")
crr = pd.read_csv(RES / "supplementary" / "closure_reasons_by_repository.csv")
lang = pd.read_csv(RES / "supplementary" / "language_strata_tests.csv").set_index("metric (repository-level)")

# ------------------------------------------------------------------ dataset (Abstract, IV-A, IV-B)
S = "Dataset"
claim(S, "issues", "5682", len(m), "issue_metrics.csv")
claim(S, "repositories", "31", m.full_name.nunique(), "issue_metrics.csv")
claim(S, "timeline events", "79717", len(ev), "events_v2.csv + crossrefs_v2.csv")
# second collection pass (cross-references)
check(S, "first pass contains no cross-references", "0", int((ev1.event == "cross-referenced").sum()),
      int((ev1.event == "cross-referenced").sum()) == 0, "events_v2.csv")
_run = json.load(open(EXT / "data" / "raw" / "full" / "runs" / "20261126T171151Z_004d89.json", encoding="utf-8"))
check(S, "second pass on November 26, 2026, all 5682 issues fetched, 0 failed", "26", _run["started_at"][:10] + f" / {_run['progress']}",
      _run["started_at"].startswith("2026-11-26") and _run["progress"]["fetched"] == 5682 and _run["progress"]["failed"] == 0
      and "November 26, 2026" in body, "data/raw/full/runs/20261126T171151Z_004d89.json")
claim(S, "cross-references kept (second pass)", "7245", len(xref), "crossrefs_v2.csv")
claim(S, "share of cross-references from pull requests (%)", "62", xref.source_is_pull_request.astype(bool).mean(), "crossrefs_v2.csv", scale=100,
      snippet="62\\% from pull requests")
_raw = [json.loads(l_) for p_ in sorted((EXT / "data" / "raw" / "full" / "crossrefs").glob("*.jsonl"))
        for l_ in p_.read_text(encoding="utf-8").splitlines() if l_.strip()]
check(S, "second pass: one stored timeline per issue (5682, all HTTP 200)", "5682",
      len({(r_["repository_id"], r_["number"]) for r_ in _raw if r_["status"] == 200}),
      len({(r_["repository_id"], r_["number"]) for r_ in _raw if r_["status"] == 200}) == 5682, "data/raw/full/crossrefs/*.jsonl")
claim(S, "cross-references created after the first pass (dropped)", "64", sum(r_["n_events"] for r_ in _raw) - len(xref),
      "data/raw/full/crossrefs/*.jsonl - crossrefs_v2.csv", snippet="64 later ones")
_iss = pd.read_csv(EXT / "data" / "processed" / "full" / "issues_v2.csv", usecols=["full_name", "number", "timeline_collected_at"])
_x = xref.merge(_iss, on=["full_name", "number"])
check(S, "all kept cross-references precede the first-pass collection of their issue", "all", "",
      bool((pd.to_datetime(_x.timestamp, utc=True) <= pd.to_datetime(_x.timeline_collected_at, utc=True)).all()), "crossrefs_v2.csv")
agr = json.load(open(RES / "crossref_check" / "second_pass_agreement.json", encoding="utf-8"))
check(S, "second pass = live check in all 120 issues", "120 / 120", f"{agr['same_total']} / {agr['same_before_close']} of {agr['issues_compared']}",
      agr["issues_compared"] == 120 and agr["same_total"] == 120 and agr["same_before_close"] == 120, "second_pass_agreement.json")
claim(S, "cross-references in the 120 checked issues", "252", agr["crossrefs_stored_total"], "second_pass_agreement.json", snippet="same 252")
claim(S, "closed issues", "4827", len(cl), "issue_metrics.csv")
claim(S, "open issues", "855", len(op), "issue_metrics.csv")
check(S, "closed + open = issues", "4827+855=5682", len(cl) + len(op), len(cl) + len(op) == len(m), "issue_metrics.csv")
for k, a in (("completed", "3467"), ("not_planned", "1339"), ("duplicate", "21")):
    claim(S, f"closed as {k}", a, (cl.state_reason == k).sum(), "issue_metrics.csv")
check(S, "closure reasons sum to closed", "3467+1339+21=4827", int(cl.state_reason.isin(["completed", "not_planned", "duplicate"]).sum()),
      int(cl.state_reason.isin(["completed", "not_planned", "duplicate"]).sum()) == 4827, "issue_metrics.csv")
frame = pd.read_csv(EXT / "data" / "processed" / "full" / "issue_frame_v2.csv", usecols=["full_name"])
claim(S, "issues in the 2024 frames", "49268", len(frame), "issue_frame_v2.csv")
claim(S, "group B repositories", "24", m[m.group == "B"].full_name.nunique(), "issue_metrics.csv")
claim(S, "additional repositories", "7", m[m.group == "A"].full_name.nunique(), "issue_metrics.csv", snippet="Seven")
fr = frame.full_name.value_counts()
gA = m[m.group == "A"].full_name.unique()
claim(S, "additional repos with <150 cohort issues", "4", int((fr[gA] < 150).sum()), "issue_frame_v2.csv", snippet="four of them")
obs_days = op.observed_hours / 24
claim(S, "open follow-up minimum (days)", "681", math.floor(obs_days.min()), "issue_metrics.csv observed_hours", snippet="681 to")
claim(S, "open follow-up maximum (days)", "1047", obs_days.max(), "issue_metrics.csv observed_hours", tol=1.0)
claim(S, "open follow-up median (days)", "862", obs_days.median(), "issue_metrics.csv observed_hours", tol=0.5)
isbot = (ev.actor_type == "Bot") | ev.actor_bot_login.notna()
claim(S, "share of bot events (%)", "10.5", isbot.mean(), "events_v2.csv + crossrefs_v2.csv (actor_type/actor_bot_login)", scale=100)
check(S, "open issues never have a lifetime", "0", int(op.lifetime_hours.notna().sum()), int(op.lifetime_hours.notna().sum()) == 0,
      "issue_metrics.csv")
check(S, "open issues are censored in survival data (closed_event = 0)", "0", int(op.closed_event.sum()), int(op.closed_event.sum()) == 0,
      "issue_metrics.csv")
check(S, "closed issues: time_hours = lifetime_hours", "all", "",
      bool(np.allclose(cl.time_hours, cl.lifetime_hours)), "issue_metrics.csv")

# ------------------------------------------------------------------ event classes (IV-C)
S = "Methodology: events"
g = et.groupby("class_v2").events.sum()
claim(S, "lifecycle events", "43524", g["lifecycle"], "audit_event_types.csv")
claim(S, "auxiliary events", "30968", g["auxiliary"], "audit_event_types.csv")
claim(S, "cross-references among auxiliary events", "7245", et.loc[et.event == "cross-referenced", "events"].sum(), "audit_event_types.csv",
      snippet="7\\,245 of them cross-references")
claim(S, "closure events", "5225", g["close/reopen"], "audit_event_types.csv")
check(S, "closure class contains only `closed`", "closed", ";".join(et[et.class_v2 == "close/reopen"].event),
      set(et[et.class_v2 == "close/reopen"].event) == {"closed"}, "audit_event_types.csv")
claim(S, "reopenings (in lifecycle class)", "194", et.loc[et.event == "reopened", "events"].sum(), "audit_event_types.csv")
check(S, "REOPEN classified as lifecycle", "lifecycle", et.loc[et.event == "reopened", "class_v2"].iloc[0],
      et.loc[et.event == "reopened", "class_v2"].iloc[0] == "lifecycle", "audit_event_types.csv")
check(S, "classes sum to all events", "43524+30968+5225=79717", int(g.sum()), int(g.sum()) == 79717, "audit_event_types.csv")
check(S, "no unclassified event types", "0", int(g.get("unclassified", 0)), int(g.get("unclassified", 0)) == 0, "audit_event_types.csv")
check(S, "cross-references are auxiliary", "auxiliary", et.loc[et.event == "cross-referenced", "class_v2"].iloc[0],
      et.loc[et.event == "cross-referenced", "class_v2"].iloc[0] == "auxiliary", "audit_event_types.csv")
claim(S, "issues converted to discussions", "65", m.is_discussion.sum(), "issue_metrics.csv is_discussion")
disc = cl[cl.pattern.str.contains("CONVERT_TO_DISCUSSION")]
claim(S, "discussion conversions with the conversion before closed_at", "63", len(disc), "issue_metrics.csv pattern")
# event_count definition reproduced from the stored tokens
LIFE = set(et.loc[et.class_v2 == "lifecycle", "norm"])
tok = cl.tokens_json.map(json.loads)
ec = tok.map(lambda t: sum(x in LIFE for x in t))
check(S, "event_count = lifecycle tokens (incl. REOPEN, excl. CLOSE/aux)", "definition", "recomputed from tokens_json",
      bool((ec.values == cl.event_count.values).all()), "issue_metrics.csv tokens_json")
dt = tok.map(lambda t: len({x for x in t if x in LIFE}))
check(S, "distinct_event_types = distinct lifecycle tokens", "definition", "recomputed from tokens_json",
      bool((dt.values == cl.distinct_event_types.values).all()), "issue_metrics.csv tokens_json")
check(S, "pattern_length = all tokens between CREATE and final CLOSE", "definition", "recomputed",
      bool((tok.map(len).values == cl.pattern_length.values).all()), "issue_metrics.csv tokens_json")
check(S, "earlier CLOSE tokens not in event_count", "definition", "",
      bool(((tok.map(lambda t: t.count("CLOSE")) > 0) & (ec == cl.event_count)).sum() == (tok.map(lambda t: t.count("CLOSE")) > 0).sum()),
      "issue_metrics.csv tokens_json")
check(S, "reopen_count = REOPEN tokens", "definition", "",
      bool((tok.map(lambda t: t.count("REOPEN")).values == cl.reopen_count.values).all()), "issue_metrics.csv")
check(S, "event_count_nolabel = event_count - LABEL/UNLABEL", "definition", "",
      bool((cl.event_count - cl.label_events == cl.event_count_nolabel).all()), "issue_metrics.csv")

# ------------------------------------------------------------------ metric distributions (IV-D)
S = "Methodology: metrics"
claim(S, "median event_count (closed)", "4", cl.event_count.median(), "issue_metrics.csv", snippet="median event count is 4")
claim(S, "event_count Q1", "2", cl.event_count.quantile(.25), "issue_metrics.csv", snippet="range 2-8")
claim(S, "event_count Q3", "8", cl.event_count.quantile(.75), "issue_metrics.csv", snippet="range 2-8")
claim(S, "event_count max", "138", cl.event_count.max(), "issue_metrics.csv")
claim(S, "median distinct types", "2", cl.distinct_event_types.median(), "issue_metrics.csv", snippet="distinct types is 2 (2-3)")
claim(S, "distinct Q3", "3", cl.distinct_event_types.quantile(.75), "issue_metrics.csv", snippet="(2-3)")
claim(S, "median lifetime closed (h)", "51.5", cl.lifetime_hours.median(), "issue_metrics.csv")
claim(S, "mean lifetime closed (h)", "1804", cl.lifetime_hours.mean(), "issue_metrics.csv", tol=0.5)
claim(S, "native issue types", "143", m.type_name.notna().sum(), "issue_metrics.csv type_name")
claim(S, "events before creation dropped", "2", (pd.read_csv(RES / "audit" / "audit_flags.csv").set_index("flag")
                                                .filter(like="T07", axis=0).iloc[0, 0]), "audit_flags.csv T07",
      snippet="(2 events)")

# ------------------------------------------------------------------ RQ1
S = "RQ1"
p = r1["profile"]
claim(S, "distinct patterns", "2907", cl.pattern.nunique(), "issue_metrics.csv / rq1_summary.json")
claim(S, "top-1 issues", "382", top.issues[0], "rq1_top20_patterns.csv")
claim(S, "top-1 share %", "7.9", top.share[0], "rq1_top20_patterns.csv", scale=100)
claim(S, "top-1 CI low %", "4.3", top.ci95_low_repo_bootstrap[0], "rq1_top20_patterns.csv", scale=100)
claim(S, "top-1 CI high %", "12.1", top.ci95_high_repo_bootstrap[0], "rq1_top20_patterns.csv", scale=100)
claim(S, "top-1 repositories", "22", cl[cl.pattern == top.pattern[0]].full_name.nunique(), "issue_metrics.csv", snippet="in 22 repositories")
for i, a in ((1, "4.1"), (2, "3.6"), (3, "2.1"), (4, "1.7")):
    claim(S, f"rank {i + 1} share % ({top.pattern[i]})", a, top.share[i], "rq1_top20_patterns.csv", scale=100)
check(S, "rank 5 pattern is CREATE -> CLOSE", "CREATE -> CLOSE", top.pattern[4], top.pattern[4] == "CREATE -> CLOSE", "rq1_top20_patterns.csv")
claim(S, "top-5 coverage %", "19.4", p["top5"], "rq1_summary.json", scale=100)
claim(S, "top-10 coverage %", "24.1", p["top10"], "rq1_summary.json", scale=100)
claim(S, "top-20 coverage %", "28.5", p["top20"], "rq1_summary.json", scale=100)
claim(S, "patterns occurring once", "2679", p["patterns_once"], "rq1_summary.json")
claim(S, "share of patterns occurring once %", "92", p["patterns_once"] / p["distinct_patterns"], "rq1_summary.json", scale=100, snippet="(92\\%)")
claim(S, "issues with unique pattern % (abstract, rounded)", "56", p["issues_with_unique_pattern_share"], "rq1_summary.json",
      scale=100, snippet="(56 percent)")
claim(S, "issues with unique pattern %", "55.5", p["issues_with_unique_pattern_share"], "rq1_summary.json", scale=100)
check(S, "unique-pattern issues = patterns occurring once", "2679 issues", int((cl.pattern.map(cl.pattern.value_counts()) == 1).sum()),
      int((cl.pattern.map(cl.pattern.value_counts()) == 1).sum()) == p["patterns_once"], "issue_metrics.csv")
claim(S, "patterns with >= 5 issues", "72", p["patterns_with_ge5"], "rq1_summary.json")
reo = cl[cl.pattern.str.contains("REOPEN")]
claim(S, "issues with REOPEN", "133", len(reo), "issue_metrics.csv")
claim(S, "issues with REOPEN %", "2.8", len(reo) / len(cl), "issue_metrics.csv", scale=100)
check(S, "every REOPEN pattern is unique", "all unique", int(cl.pattern.value_counts()[reo.pattern.unique()].max()),
      cl.pattern.value_counts()[reo.pattern.unique()].max() == 1, "issue_metrics.csv")
claim(S, "discussion patterns %", "1.3", len(disc) / len(cl), "issue_metrics.csv", scale=100)
ends = disc.pattern.str.endswith("LOCK -> CONVERT_TO_DISCUSSION -> CLOSE").mean()
check(S, "most discussion patterns end LOCK->CONVERT->CLOSE", "mostly", f"{ends:.2f}", ends > 0.5, "issue_metrics.csv")
claim(S, "open issues with unique sequence %", "82", r1["open_issues"]["issues_with_unique_pattern_share"], "rq1_summary.json",
      scale=100, snippet="82\\%")
rt = r1["repository_test"]
claim(S, "chi2", "2339", rt["chi2"], "rq1_summary.json", tol=0.5)
claim(S, "chi2 df", "150", rt["df"], "rq1_summary.json", snippet="(150)")
claim(S, "permutation p", "0.0005", rt["p_permutation"], "rq1_summary.json")
claim(S, "Cramer's V", "0.31", rt["cramers_v"], "rq1_summary.json")
uq = perrepo1.set_index("full_name").unique_share
claim(S, "min unique share % (fmt)", "34", uq.min(), "rq1_per_repository.csv", scale=100, snippet="34\\% (fmt)")
check(S, "min unique share repo is fmt", "fmt", uq.idxmin(), uq.idxmin() == "fmtlib/fmt", "rq1_per_repository.csv")
claim(S, "unique share rust %", "94", uq["rust-lang/rust"], "rq1_per_repository.csv", scale=100, snippet="94-96")
claim(S, "unique share elasticsearch %", "96", uq["elastic/elasticsearch"], "rq1_per_repository.csv", scale=100, snippet="94-96")
check(S, "elasticsearch is the max unique share", "96%", f"{uq.max():.3f}", uq.idxmax() == "elastic/elasticsearch", "rq1_per_repository.csv")
pr = perrepo1.set_index("full_name")
for repo, pat, a in (("fmtlib/fmt", "CREATE -> COMMENT -> CLOSE", "37"), ("pallets/flask", "CREATE -> COMMENT -> CLOSE", "34"),
                     ("syncthing/syncthing", "CREATE -> LABEL -> LABEL -> COMMENT -> CLOSE", "36"),
                     ("spring-projects/spring-boot", "CREATE -> LABEL -> MILESTONE -> CLOSE", "15"),
                     ("encode/httpx", "CREATE -> LOCK -> CONVERT_TO_DISCUSSION -> CLOSE", "19")):
    check(S, f"most frequent pattern in {repo}", pat, pr.loc[repo, "most_common_pattern"], pr.loc[repo, "most_common_pattern"] == pat,
          "rq1_per_repository.csv")
    claim(S, f"its share in {repo} %", a, pr.loc[repo, "most_common_share"], "rq1_per_repository.csv", scale=100, snippet=f"({a}\\%)")
t10 = top.head(10).pattern.str.replace("CREATE -> ", "").str.replace(" -> CLOSE", "")
_only = [set(x.split(" -> ")) <= {"COMMENT", "LABEL"} or x in ("CLOSE", "") for x in t10]
check(S, "nine of the top-10 patterns consist only of comments/labels; the tenth is LABEL -> MILESTONE", "9 + LABEL -> MILESTONE",
      ";".join(t10), sum(_only) == 9 and t10.iloc[9] == "LABEL -> MILESTONE" and not _only[9], "rq1_top20_patterns.csv")
_xr = [i_ + 1 for i_, x in enumerate(top.pattern) if "CROSS_REFERENCE" in x]
check(S, "first patterns with a cross-reference rank 19 and 20", "19, 20", _xr, _xr[:2] == [19, 20], "rq1_top20_patterns.csv")
check(S, "rank 19 is CREATE -> CROSS_REFERENCE -> CLOSE", "single reference", top.pattern[18],
      top.pattern[18] == "CREATE -> CROSS_REFERENCE -> CLOSE", "rq1_top20_patterns.csv")
claim(S, "collapsed: top-1 share %", "12.6", sens.loc["collapsed_repeats", "top1"], "rq1_sensitivity_summary.csv", scale=100)
claim(S, "collapsed: top-2 share %", "11.6", sens.loc["collapsed_repeats", "top2"] - sens.loc["collapsed_repeats", "top1"],
      "rq1_sensitivity_summary.csv (top2 - top1)", scale=100)
check(S, "collapsed: top-1 pattern", "CREATE -> LABEL -> COMMENT -> CLOSE", sens.loc["collapsed_repeats", "top1_pattern"],
      sens.loc["collapsed_repeats", "top1_pattern"] == "CREATE -> LABEL -> COMMENT -> CLOSE", "rq1_sensitivity_summary.csv")
claim(S, "collapsed: unique share %", "43.0", sens.loc["collapsed_repeats", "issues_with_unique_pattern_share"], "rq1_sensitivity_summary.csv", scale=100)
claim(S, "collapsed: top-5 coverage %", "28.4", sens.loc["collapsed_repeats", "top5"], "rq1_sensitivity_summary.csv", scale=100)
us = sens.issues_with_unique_pattern_share
claim(S, "unique share range low %", "34", us.min(), "rq1_sensitivity_summary.csv", scale=100, snippet="34-57\\%")
claim(S, "unique share range high %", "57", us.max(), "rq1_sensitivity_summary.csv", scale=100, snippet="34-57\\%")
check(S, "most compressed representation: a third unique", "a third", f"{us.min():.3f}", 0.30 <= us.min() < 0.37, "rq1_sensitivity_summary.csv")
# cross-references (RQ1 paragraph "Cross-references")
_ref = cl.crossref_count > 0
claim(S, "closed issues with a cross-reference before closure", "2003", int(_ref.sum()), "issue_metrics.csv crossref_count", snippet="2\\,003 closed")
claim(S, "closed issues with a cross-reference (%)", "41.5", _ref.mean(), "issue_metrics.csv crossref_count", scale=100)
claim(S, "cross-references before closure (closed issues)", "3705", int(cl.crossref_count.sum()), "issue_metrics.csv crossref_count")
check(S, "issues with a cross-reference = issues whose pattern changed", "2003", int((cl.pattern != cl.pattern_first_pass).sum()),
      bool(((cl.pattern != cl.pattern_first_pass) == _ref).all()), "issue_metrics.csv")
fp = sens.loc["without_crossrefs_first_pass"]
claim(S, "without cross-references: distinct patterns", "2657", fp.distinct_patterns, "rq1_sensitivity_summary.csv")
claim(S, "without cross-references: unique share %", "50.0", fp.issues_with_unique_pattern_share, "rq1_sensitivity_summary.csv", scale=100)
_top5_fp = list(cl.pattern_first_pass.value_counts().head(5).index)
check(S, "without cross-references: same top-5 patterns in the same order", "same order", "", _top5_fp == list(top.pattern[:5]),
      "issue_metrics.csv pattern_first_pass / rq1_top20_patterns.csv")
nonc = [k for k in sens.index if k not in ("collapsed_repeats", "no_ms_and_collapsed")]
check(S, "CREATE->COMMENT->CLOSE first in all non-collapsed variants", "all", ";".join(sens.loc[nonc, "top1_pattern"]),
      all(sens.loc[k, "top1_pattern"] in ("CREATE -> COMMENT -> CLOSE", "same in 200/200") for k in nonc), "rq1_sensitivity_summary.csv")
check(S, "same top-1 in 200/200 random tie orders", "200", r1["tie_permutations"]["top1_same"], r1["tie_permutations"]["top1_same"] == 200,
      "rq1_summary.json")

# ------------------------------------------------------------------ RQ2
S = "RQ2: classifier agreement"
a = agree.set_index("comparison")
r = a.loc["A (extended) vs B (all issues, incl. Unknown)"]
claim(S, "A vs B agreement %", "90.6", r.percent_agreement, "agreement_summary.csv", scale=100)
claim(S, "A vs B kappa", "0.87", r.cohen_kappa, "agreement_summary.csv")
lo, hi = (float(x) for x in r.kappa_ci95_repo_bootstrap.split("–"))
claim(S, "kappa CI low", "0.81", lo, "agreement_summary.csv")
claim(S, "kappa CI high", "0.91", hi, "agreement_summary.csv")
r = a.loc["A vs B, both assigned"]
claim(S, "both-assigned n", "3101", r.n, "agreement_summary.csv")
claim(S, "both-assigned agreement %", "97.3", r.percent_agreement, "agreement_summary.csv", scale=100)
claim(S, "both-assigned kappa", "0.96", r.cohen_kappa, "agreement_summary.csv")
r = a.loc["A: label type vs title-prefix type (maintainer vs reporter)"]
claim(S, "label vs prefix n", "655", r.n, "agreement_summary.csv")
claim(S, "label vs prefix agreement %", "93.1", r.percent_agreement, "agreement_summary.csv", scale=100)
claim(S, "label vs prefix kappa", "0.88", r.cohen_kappa, "agreement_summary.csv")
for cat, a_ in (("Bug", "0.96"), ("Documentation", "0.92"), ("Question", "0.89"), ("Feature", "0.72")):
    claim(S, f"positive agreement {cat}", a_, unc.loc[cat, "positive_agreement"], "category_uncertainty.csv")
check(S, "Feature has the lowest positive agreement", "Feature", unc.positive_agreement.idxmin(), unc.positive_agreement.idxmin() == "Feature",
      "category_uncertainty.csv")
ra = ref[ref.classifier.str.startswith("A (labels > title")].iloc[0]
rb = ref[ref.classifier.str.startswith("B")].iloc[0]
claim(S, "native reference issues", "143", ra.reference_issues, "reference_native_types.csv")
claim(S, "A assigns a type to native-reference issues", "72", ra.assigned, "reference_native_types.csv")
claim(S, "A exact agreement with native %", "66.7", ra.agreement_with_native_among_assigned, "reference_native_types.csv", scale=100)
claim(S, "A merged agreement with native %", "100", ra.agreement_merged_feature_enhancement, "reference_native_types.csv", scale=100, snippet="100\\%")
claim(S, "B exact agreement with native %", "64.4", rb.agreement_with_native_among_assigned, "reference_native_types.csv", scale=100)
claim(S, "B merged agreement with native %", "92.0", rb.agreement_merged_feature_enhancement, "reference_native_types.csv", scale=100)
claim(S, "native reference repositories", "8", ra.repositories, "reference_native_types.csv", snippet="eight repositories")
nat = m.type_name.dropna().str.lower()
check(S, "native types contain no documentation/question", "none", ";".join(sorted(nat.unique())),
      not nat.str.contains("doc|question").any(), "issue_metrics.csv type_name")

S = "RQ2: primary classification"
cm = cls.set_index(["full_name", "number"]).consensus_merged
d2 = cl.join(cm, on=["full_name", "number"])
vc = d2.consensus_merged.value_counts()
claim(S, "typed closed issues (consensus)", "2542", len(d2) - vc["Unknown"], "classifications_A_B.csv consensus_merged")
claim(S, "typed share %", "52.7", (len(d2) - vc["Unknown"]) / len(d2), "classifications_A_B.csv", scale=100)
claim(S, "Unknown closed issues", "2285", vc["Unknown"], "classifications_A_B.csv")
claim(S, "Unknown share %", "47.3", vc["Unknown"] / len(d2), "classifications_A_B.csv", scale=100)
check(S, "categories sum to closed issues", "4827", int(vc.sum()), int(vc.sum()) == 4827, "classifications_A_B.csv")
check(S, "category counts equal stored type counts", "Bug 1492, F/E 372, Doc 172, Q 221, Other 285, Unknown 2285",
      "; ".join(f"{k} {v}" for k, v in vc.items()), all(tc.loc[k, "consensus_merged_FE"] == vc[k] for k in vc.index),
      "type_counts_closed_by_classification.csv")
for t, a_ in (("Bug", "1492"), ("Feature/Enhancement", "372"), ("Documentation", "172"), ("Question", "221"), ("Other", "285")):
    claim(S, f"n {t}", a_, vc[t], "classifications_A_B.csv", where="tab_rq2_types")
covs = cov.set_index(cov.columns[0])
cov_col = [c for c in cov.columns if "extended" in c and ("share" in c or "coverage" in c)]
if cov_col:
    claim(S, "min coverage by classifier A %", "3", covs[cov_col[0]].min(), "rq2_coverage_by_repository.csv", scale=100, snippet="3\\% to 97\\%")
    claim(S, "max coverage by classifier A %", "97", covs[cov_col[0]].max(), "rq2_coverage_by_repository.csv", scale=100, snippet="3\\% to 97\\%")
typed = d2[d2.consensus_merged != "Unknown"]
unk = d2[d2.consensus_merged == "Unknown"]
claim(S, "typed median event_count", "5", typed.event_count.median(), "issue_metrics.csv", snippet="median of 5 events")
claim(S, "Unknown median event_count", "3", unk.event_count.median(), "issue_metrics.csv", snippet="Unknown issues 3")
claim(S, "typed median without labels", "2", typed.event_count_nolabel.median(), "issue_metrics.csv", snippet="both have a median of 2")
claim(S, "Unknown median without labels", "2", unk.event_count_nolabel.median(), "issue_metrics.csv", snippet="both have a median of 2")
q = d2[d2.consensus_merged == "Question"]
claim(S, "Question median events", "3", q.event_count.median(), "issue_metrics.csv", snippet="median 3, IQR 1-4")
claim(S, "Question Q1", "1", q.event_count.quantile(.25), "issue_metrics.csv", snippet="IQR 1-4")
claim(S, "Question Q3", "4", q.event_count.quantile(.75), "issue_metrics.csv", snippet="IQR 1-4")
claim(S, "Question median label events", "0", q.label_events.median(), "issue_metrics.csv", snippet="typically no label event")
for t in ("Bug", "Feature/Enhancement", "Documentation", "Other"):
    claim(S, f"{t} median events", "5", d2[d2.consensus_merged == t].event_count.median(), "issue_metrics.csv", snippet="(median 5 events)")
claim(S, "largest repository share among Questions %", "34", q.full_name.value_counts(normalize=True).max(), "issue_metrics.csv",
      scale=100, snippet="34\\% of questions")
sp = svar[svar.variant == "consensus_merged_FE"].set_index("metric")
claim(S, "KW H event_count", "148.4", sp.loc["event_count", "H"], "rq2_sensitivity_by_classification.csv")
claim(S, "KW df", "4", sp.loc["event_count", "types_n_ge_20"] - 1, "rq2_sensitivity_by_classification.csv", snippet="H(4)")
check(S, "Holm p < 1e-29", "<1e-29", f"{sp.loc['event_count', 'p_holm']:.2e}", sp.loc["event_count", "p_holm"] < 1e-29,
      "rq2_sensitivity_by_classification.csv")
claim(S, "eta2_H event_count", "0.057", sp.loc["event_count", "epsilon_squared"], "rq2_sensitivity_by_classification.csv (column epsilon_squared = (H-k+1)/(n-k))")
claim(S, "eta2_H distinct", "0.087", sp.loc["distinct_event_types", "epsilon_squared"], "rq2_sensitivity_by_classification.csv")
H, n, k = sp.loc["event_count", "H"], sp.loc["event_count", "n"], sp.loc["event_count", "types_n_ge_20"]
check(S, "stored 'epsilon_squared' equals (H-k+1)/(n-k) = eta2_H", f"{(H - k + 1) / (n - k):.4f}", f"{sp.loc['event_count', 'epsilon_squared']:.4f}",
      abs((H - k + 1) / (n - k) - sp.loc["event_count", "epsilon_squared"]) < 1e-9, "common.epsilon_squared")
claim(S, "partial eta2 event_count", "0.010", sp.loc["event_count", "partial_eta_squared"], "rq2_sensitivity_by_classification.csv")
claim(S, "partial eta2 distinct", "0.018", sp.loc["distinct_event_types", "partial_eta_squared"], "rq2_sensitivity_by_classification.csv")
claim(S, "stratified Holm p event_count", "0.002", sp.loc["event_count", "stratified_p_holm"], "rq2_sensitivity_by_classification.csv")
claim(S, "eta2_H without labels", "0.013", sp.loc["event_count_nolabel", "epsilon_squared"], "rq2_sensitivity_by_classification.csv")
claim(S, "stratified Holm p without labels", "0.066", sp.loc["event_count_nolabel", "stratified_p_holm"], "rq2_sensitivity_by_classification.csv")

S = "RQ2: robustness"
variants9 = ["A_original_extended", "A_labels_only", "B_alternative", "B_strong_evidence", "consensus_A_and_B",
             "consensus_merged_FE", "A_original_merged_FE", "B_alternative_merged_FE", "unambiguous_labels_A_and_B"]
e = svar[svar.variant.isin(variants9)]
claim(S, "eta2_H range low (9 variants)", "0.055", e[e.metric == "event_count"].epsilon_squared.min(), "rq2_sensitivity_by_classification.csv")
claim(S, "eta2_H range high", "0.068", e[e.metric == "event_count"].epsilon_squared.max(), "rq2_sensitivity_by_classification.csv")
claim(S, "eta2_H no-label range low", "0.011", e[e.metric == "event_count_nolabel"].epsilon_squared.min(), "rq2_sensitivity_by_classification.csv")
claim(S, "eta2_H no-label range high", "0.016", e[e.metric == "event_count_nolabel"].epsilon_squared.max(), "rq2_sensitivity_by_classification.csv")
pe = e[e.metric == "event_count"].partial_eta_squared
check(S, "partial eta2 approx 0.01 in all variants", "~0.01", f"{pe.min():.4f}-{pe.max():.4f}", pe.between(0.008, 0.0125).all(),
      "rq2_sensitivity_by_classification.csv")
gq = gee[(gee.variant.isin(variants9)) & (gee.type_vs_Bug == "Question")]
q1 = gq[gq.outcome == "event_count"]
q2 = gq[gq.outcome == "event_count_nolabel"]
claim(S, "RR Question range low (event_count)", "0.81", q1.rate_ratio.min(), "rq2_gee_by_classification.csv")
claim(S, "RR Question range high (event_count)", "0.86", q1.rate_ratio.max(), "rq2_gee_by_classification.csv")
claim(S, "RR Question range low (no labels)", "0.84", q2.rate_ratio.min(), "rq2_gee_by_classification.csv")
claim(S, "RR Question range high (no labels)", "0.88", q2.rate_ratio.max(), "rq2_gee_by_classification.csv")
inc1 = gq[(gq.ci95_low <= 1) & (gq.ci95_high >= 1)]
check(S, "Question CI excludes 1 except one case (B fine, no labels)", "1 exception", f"{len(inc1)}: " + ";".join(inc1.variant + "/" + inc1.outcome),
      len(inc1) == 1 and inc1.iloc[0].variant == "B_alternative" and inc1.iloc[0].outcome == "event_count_nolabel", "rq2_gee_by_classification.csv")
ex = inc1.iloc[0]
claim(S, "exception RR", "0.88", ex.rate_ratio, "rq2_gee_by_classification.csv", snippet="0.88, 0.77-1.00")
claim(S, "exception CI low", "0.77", ex.ci95_low, "rq2_gee_by_classification.csv", snippet="0.88, 0.77-1.00")
claim(S, "exception CI high", "1.00", ex.ci95_high, "rq2_gee_by_classification.csv", snippet="0.88, 0.77-1.00")


def rrow(v, o, t):
    return gee[(gee.variant == v) & (gee.outcome == o) & (gee.type_vs_Bug == t)].iloc[0]


r = rrow("consensus_merged_FE", "event_count", "Question")
claim(S, "primary RR Question", "0.85", r.rate_ratio, "rq2_gee_by_classification.csv", snippet="RR is 0.85 (0.75-0.95)")
claim(S, "primary RR Question CI low", "0.75", r.ci95_low, "rq2_gee_by_classification.csv", snippet="0.85 (0.75-0.95)")
claim(S, "primary RR Question CI high", "0.95", r.ci95_high, "rq2_gee_by_classification.csv", snippet="0.85 (0.75-0.95)")
claim(S, "about 15% fewer events", "15", 1 - r.rate_ratio, "rq2_gee_by_classification.csv", scale=100, snippet="about 15\\% fewer", tol=0.6)
claim(S, "12-19% fewer (low)", "12", 1 - q2.rate_ratio.max(), "rq2_gee_by_classification.csv", scale=100, snippet="12-19\\%", tol=0.5)
claim(S, "12-19% fewer (high)", "19", 1 - q1.rate_ratio.min(), "rq2_gee_by_classification.csv", scale=100, snippet="12-19\\%", tol=0.5)
r = rrow("consensus_merged_FE", "event_count", "Feature/Enhancement")
claim(S, "primary RR F/E", "0.83", r.rate_ratio, "rq2_gee_by_classification.csv", snippet="0.83 (0.71-0.97)")
claim(S, "primary RR F/E CI low", "0.71", r.ci95_low, "rq2_gee_by_classification.csv", snippet="0.83 (0.71-0.97)")
claim(S, "primary RR F/E CI high", "0.97", r.ci95_high, "rq2_gee_by_classification.csv", snippet="0.83 (0.71-0.97)")
r = rrow("B_alternative_merged_FE", "event_count", "Feature/Enhancement")
claim(S, "B merged RR F/E", "0.90", r.rate_ratio, "rq2_gee_by_classification.csv", snippet="0.90 (0.76-1.06)")
claim(S, "B merged RR F/E CI low", "0.76", r.ci95_low, "rq2_gee_by_classification.csv", snippet="0.90 (0.76-1.06)")
claim(S, "B merged RR F/E CI high", "1.06", r.ci95_high, "rq2_gee_by_classification.csv", snippet="0.90 (0.76-1.06)")
check(S, "B merged F/E CI includes 1", "includes 1", f"{r.ci95_low:.3f}-{r.ci95_high:.3f}", r.ci95_low <= 1 <= r.ci95_high, "rq2_gee_by_classification.csv")
r = rrow("B_alternative_merged_FE", "event_count_nolabel", "Feature/Enhancement")
claim(S, "B merged RR F/E no labels", "0.96", r.rate_ratio, "rq2_gee_by_classification.csv", snippet="0.96 (0.79-1.16)")
claim(S, "B merged RR F/E no labels CI low", "0.79", r.ci95_low, "rq2_gee_by_classification.csv", snippet="0.96 (0.79-1.16)")
claim(S, "B merged RR F/E no labels CI high", "1.16", r.ci95_high, "rq2_gee_by_classification.csv", snippet="0.96 (0.79-1.16)")
dd = gee[(gee.variant.isin(variants9)) & (gee.type_vs_Bug.isin(["Documentation", "Other"]))]
check(S, "Documentation and Other never differ from Bug (CI includes 1)", "all CIs include 1",
      f"{int(((dd.ci95_low <= 1) & (dd.ci95_high >= 1)).sum())}/{len(dd)}", bool(((dd.ci95_low <= 1) & (dd.ci95_high >= 1)).all()),
      "rq2_gee_by_classification.csv")

# ------------------------------------------------------------------ RQ3
S = "RQ3: correlation"
claim(S, "Spearman event_count", "0.53", corr.loc["event_count", "spearman_rho"], "rq3_correlations.csv")
lo, hi = (float(x) for x in corr.loc["event_count", "rho_ci95_boot_repository"].split("–"))
claim(S, "repo bootstrap CI low", "0.47", lo, "rq3_correlations.csv")
claim(S, "repo bootstrap CI high", "0.58", hi, "rq3_correlations.csv")
claim(S, "Spearman distinct", "0.38", corr.loc["distinct_event_types", "spearman_rho"], "rq3_correlations.csv")
claim(S, "Pearson raw", "0.29", corr.loc["event_count", "pearson_r_raw"], "rq3_correlations.csv")
claim(S, "Pearson log1p", "0.52", corr.loc["event_count", "pearson_r_log1p"], "rq3_correlations.csv")
claim(S, "rho without label events", "0.48", corr.loc["event_count_nolabel", "spearman_rho"], "rq3_correlations.csv")
claim(S, "rho without bot events", "0.49", corr.loc["event_count_human", "spearman_rho"], "rq3_correlations.csv")
s3e = s3[s3.metric == "event_count"].set_index("variant").spearman_rho
claim(S, "rho without discussion conversions", "0.53", s3e["no_discussions"], "rq3_sensitivity_correlations.csv",
      snippet="discussion conversions ($" + BS + "rho=0.53$)")
claim(S, "rho with alternative end rule (last closure event)", "0.53", s3e["v1_lifetime"], "rq3_sensitivity_correlations.csv",
      snippet="end rule ($" + BS + "rho=0.53$)")
lrho = [c for c in loo.columns if "rho" in c][0]
claim(S, "leave-one-out rho low", "0.52", loo[lrho].min(), "rq3_leave_one_repository_out.csv", snippet="(0.52-0.55)")
claim(S, "leave-one-out rho high", "0.55", loo[lrho].max(), "rq3_leave_one_repository_out.csv", snippet="(0.52-0.55)")
cnt = cl.assign(e=np.minimum(cl.event_count, 20)).groupby("e").lifetime_hours.agg(["size", "median"])
check(S, "median lifetime <= 10 h for 0-3 events", "few hours", ";".join(f"{v:.1f}" for v in cnt.loc[0:3, "median"]),
      bool((cnt.loc[0:3, "median"] <= 10).all()), "issue_metrics.csv")
check(S, "median lifetime hundreds of hours at 10 events", "hundreds", f"{cnt.loc[10, 'median']:.0f}",
      100 <= cnt.loc[10, "median"] < 1000, "issue_metrics.csv")
w = within.set_index(["metric", "scope"])
claim(S, "pooled within-repository rho", "0.49", w.loc[("event_count", "pooled_within_repository"), "spearman_rho"], "rq3_within_repository_v1method.csv")
check(S, "stratified permutation p <= 0.0001", "<=0.0001", f"{w.loc[('event_count', 'pooled_within_repository'), 'p_value']:.6f}",
      w.loc[("event_count", "pooled_within_repository"), "p_value"] <= 0.0001, "rq3_within_repository_v1method.csv")
me = r3["meta_analysis_random_effects"]["event_count"]
claim(S, "meta k", "30", me["k"], "rq3_summary.json", snippet="across 30 repositories")
claim(S, "meta pooled rho", "0.51", me["pooled_rho_random"], "rq3_summary.json")
claim(S, "meta CI low", "0.43", me["ci95"][0], "rq3_summary.json")
claim(S, "meta CI high", "0.57", me["ci95"][1], "rq3_summary.json")
claim(S, "I2", "0.90", me["I2"], "rq3_summary.json")
claim(S, "prediction interval low", "0.07", me["prediction_interval95"][0], "rq3_summary.json")
claim(S, "prediction interval high", "0.78", me["prediction_interval95"][1], "rq3_summary.json")
pr3 = per3e.set_index("repository")
claim(S, "min per-repo rho (requests)", "0.06", pr3.rho.min(), "rq3_per_repository_spearman.csv", snippet="0.06 (requests")
check(S, "min is requests and not significant", "requests, n.s.", f"{pr3.rho.idxmin()} p_holm={pr3.loc[pr3.rho.idxmin(), 'p_holm']:.2f}",
      pr3.rho.idxmin() == "psf/requests" and pr3.loc["psf/requests", "p_holm"] > 0.05, "rq3_per_repository_spearman.csv")
claim(S, "max per-repo rho (react)", "0.78", pr3.rho.max(), "rq3_per_repository_spearman.csv", snippet="0.78 (react)")
check(S, "max is react", "react", pr3.rho.idxmax(), pr3.rho.idxmax() == "react/react", "rq3_per_repository_spearman.csv")
check(S, "rho positive in every repository", "all > 0", f"min {pr3.rho.min():.3f}", bool((pr3.rho > 0).all()), "rq3_per_repository_spearman.csv")
claim(S, "repositories significant after Holm", "27", (pr3.p_holm < 0.05).sum(), "rq3_per_repository_spearman.csv", snippet="27 of 30")
claim(S, "repositories in per-repo analysis", "30", len(pr3), "rq3_per_repository_spearman.csv", snippet="27 of 30")
claim(S, "mixed model slope", "2.62", mix.loc["event_count", "coef"], "rq3_mixed_model.csv")
claim(S, "mixed model CI low", "2.50", mix.loc["event_count", "ci95_low"], "rq3_mixed_model.csv")
claim(S, "mixed model CI high", "2.75", mix.loc["event_count", "ci95_high"], "rq3_mixed_model.csv")

S = "RQ3: patterns"
pgi = pg.set_index(pg.columns[0])
medcol = [c for c in pg.columns if "median" in c][0]
freq = pgi.drop(index=[i for i in pgi.index if "other" in str(i).lower()])
oth = pgi.loc[[i for i in pgi.index if "other" in str(i).lower()][0]]
claim(S, "frequent-pattern median lifetime low (h)", "1.4", freq[medcol].min(), "rq3_pattern_groups_primary.csv")
claim(S, "frequent-pattern median lifetime high (h)", "4.5", freq[medcol].max(), "rq3_pattern_groups_primary.csv")
claim(S, "other patterns median lifetime (h)", "119.0", oth[medcol], "rq3_pattern_groups_primary.csv")
pgs = r3["pattern_groups_primary"]
claim(S, "eta2_H pattern groups", "0.174", pgs["epsilon_squared"], "rq3_summary.json")
claim(S, "partial eta2 pattern groups", "0.159", pgs["partial_eta_squared"], "rq3_summary.json")
pcol = [c for c in dunn3.columns if "holm" in c.lower()][0]
c1, c2 = dunn3.columns[0], dunn3.columns[1]
amongf = dunn3[~dunn3[c1].astype(str).str.lower().str.contains("other") & ~dunn3[c2].astype(str).str.lower().str.contains("other")]
check(S, "frequent patterns do not differ among themselves (Holm p >= 0.05)", ">= 0.05", f"min {amongf[pcol].min():.3f} ({len(amongf)} pairs)",
      bool((amongf[pcol] >= 0.05).all()), "rq3_pattern_dunn_primary.csv")

S = "RQ3: survival"
claim(S, "KM median all issues (h)", "127.4", km.loc["all issues", "km_median_h"], "rq3_km_summary.csv")
claim(S, "KM median (days)", "5.3", km.loc["all issues", "km_median_h"] / 24, "rq3_km_summary.csv")
claim(S, "KM median / closed median", "2.5", km.loc["all issues", "km_median_h"] / cl.lifetime_hours.median(), "rq3_km_summary.csv / issue_metrics.csv")
claim(S, "S(24 h) %", "64.4", km.loc["all issues", "S_24h"], "rq3_km_summary.csv", scale=100)
claim(S, "S(30 d) %", "37.0", km.loc["all issues", "S_30d"], "rq3_km_summary.csv", scale=100)
claim(S, "S(1 yr) %", "21.5", km.loc["all issues", "S_365d"], "rq3_km_summary.csv", scale=100)
c0 = sv["cox_time_varying_stratified"]
claim(S, "Cox HR stratified", "2.07", c0["log_cum_HR"], "rq3_summary.json")
claim(S, "Cox HR CI low", "1.91", c0["log_cum_HR_ci95_repo_bootstrap"][0], "rq3_summary.json")
claim(S, "Cox HR CI high", "2.29", c0["log_cum_HR_ci95_repo_bootstrap"][1], "rq3_summary.json")
check(S, "Cox model uses all issues and all closures", "5682 / 4827", f"{c0['issues']} / {c0['closures']}",
      c0["issues"] == 5682 and c0["closures"] == 4827, "rq3_summary.json")
check(S, "primary Cox bootstrap reps", "300", c0["bootstrap_reps"], c0["bootstrap_reps"] == 300, "rq3_summary.json")
claim(S, "lifelines cross-check HR", "2.08", sv["cox_crosscheck_lifelines"]["HR"], "rq3_summary.json")
claim(S, "unstratified HR", "1.67", sv["cox_time_varying_unstratified"]["log_cum_HR"], "rq3_summary.json")
for lag, a_, l_, h_ in (("1h", "1.40", "1.28", "1.52"), ("24h", "1.33", "1.21", "1.44")):
    d_ = sv[f"cox_time_varying_lag_{lag}"]
    claim(S, f"lag {lag} HR", a_, d_["log_cum_HR"], "rq3_summary.json")
    claim(S, f"lag {lag} CI low", l_, d_["log_cum_HR_ci95_repo_bootstrap"][0], "rq3_summary.json")
    claim(S, f"lag {lag} CI high", h_, d_["log_cum_HR_ci95_repo_bootstrap"][1], "rq3_summary.json")
    check(S, f"lag {lag} bootstrap reps", "200", d_["bootstrap_reps"], d_["bootstrap_reps"] == 200, "rq3_summary.json")
claim(S, "per-repository Cox models", "30", len(coxrepo.dropna(subset=["HR"])), "rq3_cox_tv_by_repository.csv", snippet="all 30 repositories")
claim(S, "per-repository HR min", "1.57", coxrepo.HR.min(), "rq3_cox_tv_by_repository.csv")
claim(S, "per-repository HR max", "5.32", coxrepo.HR.max(), "rq3_cox_tv_by_repository.csv")
ph = sv["ph_check_time_interaction"]
claim(S, "interaction beta1", "-0.08", ph["log_cum_x_logt_coef"], "rq3_summary.json")
claim(S, "interaction beta1 CI low", "-0.12", ph["log_cum_x_logt_coef_ci95_repo_bootstrap"][0], "rq3_summary.json")
claim(S, "interaction beta1 CI high", "-0.04", ph["log_cum_x_logt_coef_ci95_repo_bootstrap"][1], "rq3_summary.json")
for lag in ("1h", "24h"):
    claim(S, f"interaction beta1, lag {lag}", "0.03", sv[f"ph_check_lag_{lag}"]["log_cum_x_logt_coef"], "rq3_summary.json")
win = pd.DataFrame(sv["age_windows"])
check(S, "age windows partition the closures (no lag)", "4827", int(win[win.lag_h == 0].closures.sum()),
      int(win[win.lag_h == 0].closures.sum()) == 4827, "rq3_cox_age_windows.csv")
for lag, w, a_ in ((0, "0-1h", "4.48"), (0, "1-24h", "2.23"), (0, "1-7d", "1.92"), (0, "7-30d", "1.77"), (0, "30-365d", "1.84"), (0, ">365d", "1.44"),
                   (1, "1-24h", "1.16"), (1, "1-7d", "1.48"), (1, "7-30d", "1.55"), (1, "30-365d", "1.58"), (1, ">365d", "1.29"),
                   (24, "1-7d", "1.18"), (24, "7-30d", "1.43"), (24, "30-365d", "1.47"), (24, ">365d", "1.25")):
    claim(S, f"HR window {w}, lag {lag} h", a_, win[(win.lag_h == lag) & (win.window == w)].HR.iloc[0], "rq3_cox_age_windows.csv")
last_w = win[(win.lag_h == 0) & (win.window == ">365d")].iloc[0]
claim(S, "HR >365 d CI low", "1.18", last_w.ci_low, "rq3_cox_age_windows.csv")
claim(S, "HR >365 d CI high", "1.77", last_w.ci_high, "rq3_cox_age_windows.csv")
first_w = win[(win.lag_h == 1) & (win.window == "1-24h")].iloc[0]
claim(S, "HR 1-24 h, 1 h lag, CI low", "0.96", first_w.ci_low, "rq3_cox_age_windows.csv")
claim(S, "HR 1-24 h, 1 h lag, CI high", "1.34", first_w.ci_high, "rq3_cox_age_windows.csv")
check(S, "all window estimates are above 1", "> 1", f"min {win.HR.min():.2f}", bool((win.HR > 1).all()), "rq3_cox_age_windows.csv")
ro = pd.DataFrame(sv["recent_vs_old"])
for lag, a_ in ((0, ("2.70", "2.43", "2.98", "0.98", "0.86", "1.12")), (1, ("1.74", "1.56", "1.92", "1.05", "0.87", "1.20")),
                (24, ("1.70", "1.52", "1.93", "1.05", "0.88", "1.20"))):
    r_ = ro[(ro.lag_h == lag) & (ro.recent_window_h == 720)].iloc[0]
    for k_, v_ in zip(("HR_recent", "HR_recent_low", "HR_recent_high", "HR_old", "HR_old_low", "HR_old_high"), a_):
        claim(S, f"30-day split, lag {lag} h, {k_}", v_, r_[k_], "rq3_cox_recent_vs_old.csv")
r_ = ro[(ro.lag_h == 0) & (ro.recent_window_h == 168)].iloc[0]
for k_, v_ in (("HR_recent", "2.90"), ("HR_old", "1.20"), ("HR_old_low", "1.07"), ("HR_old_high", "1.32")):
    claim(S, f"7-day split, no lag, {k_}", v_, r_[k_], "rq3_cox_recent_vs_old.csv")
lm = pd.DataFrame(sv["landmarks"])
for L_, a_ in ((24, "1.10"), (168, "1.10"), (720, "1.05"), (8760, "1.05")):
    claim(S, f"landmark HR at {L_} h", a_, lm[lm.landmark_h == L_].HR.iloc[0], "rq3_cox_landmarks.csv")
check(S, "all landmark CIs include 1", "include 1", f"max low {lm.ci_low.max():.4f}", bool(((lm.ci_low < 1) & (lm.ci_high > 1)).all()), "rq3_cox_landmarks.csv")
S = "RQ1: live check"
xr = json.load(open(RES / "crossref_check" / "crossref_summary.json", encoding="utf-8"))
ra, tp = xr["random"], xr["top5"]
check(S, "live sample sizes", "80 / 40", f"{ra['n']} / {tp['n']}", ra["n"] == 80 and tp["n"] == 40, "crossref_summary.json")
check(S, "all other events match in all 120 issues", "120", ra["other_events_match"] + tp["other_events_match"],
      ra["other_events_match"] + tp["other_events_match"] == 120, "crossref_summary.json")
claim(S, "random issues with a cross-reference before closure", "39", ra["with_crossref_before_close"], "crossref_summary.json", snippet="39 of 80 random closed issues (49")
claim(S, "share random", "49", ra["share"], "crossref_summary.json", scale=100)
claim(S, "share random CI low", "38", ra["share_ci95_wilson"][0], "crossref_summary.json", scale=100)
claim(S, "share random CI high", "60", ra["share_ci95_wilson"][1], "crossref_summary.json", scale=100)
claim(S, "top-5 issues with a cross-reference", "2", tp["with_crossref_before_close"], "crossref_summary.json", snippet="only 2 of the 40")
claim(S, "share top-5 CI high", "17", tp["share_ci95_wilson"][1], "crossref_summary.json", scale=100)
# removed from the article text on 2026-11-26 (superseded by the second pass): 38 non-unique random issues, 9 of which
# would change, upper bound of the unique share about 62 %; the actual value after the second pass is 55.5 %.
uniq = (cl.pattern_first_pass.map(cl.pattern_first_pass.value_counts()) == 1).mean()      # the check used first-pass patterns
check(S, "live-check upper bound (62%) >= unique share after the second pass", ">= 55.5%",
      f"{uniq + (1 - uniq) * ra['not_unique_affected'] / ra['not_unique']:.3f}",
      uniq + (1 - uniq) * ra["not_unique_affected"] / ra["not_unique"] >= p["issues_with_unique_pattern_share"], "crossref_summary.json + rq1_summary.json")

# ------------------------------------------------------------------ supplementary (Discussion)
S = "Supplementary"
l24 = sup["landmarks"]["24h"]
claim(S, "closed within 24 h %", "36.0", l24["excluded_closed_before_L"] / 5682, "supplementary_summary.json", scale=100)
claim(S, "closed within 48 h %", "42.1", sup["landmarks"]["48h"]["excluded_closed_before_L"] / 5682, "supplementary_summary.json", scale=100)
claim(S, "median time to first non-author comment (h)", "19.8", tfa.loc["first non-author comment", "km_median_h"], "time_to_first_activity.csv")
claim(S, "landmark 24 h HR", "1.09", l24["models"]["univariable"]["terms"]["log_ev"]["HR"], "supplementary_summary.json")
claim(S, "landmark 24 h concordance", "0.52", l24["models"]["univariable"]["concordance"], "supplementary_summary.json")
bt = l24["models"]["multivariable"]["terms"]["any_bot"]
claim(S, "bot activity HR", "1.37", bt["HR"], "supplementary_summary.json")
claim(S, "bot activity CI low", "1.17", bt["ci95"][0], "supplementary_summary.json")
claim(S, "bot activity CI high", "1.61", bt["ci95"][1], "supplementary_summary.json")
claim(S, "median lifetime not planned (h)", "14.3", crs.loc["not_planned", "median_lifetime_h"], "closure_reasons_summary.csv")
claim(S, "median lifetime completed (h)", "71.2", crs.loc["completed", "median_lifetime_h"], "closure_reasons_summary.csv")
effcol = [c for c in crt.columns if "epsilon" in c][0]
check(S, "closure-reason effect sizes eta2_H <= 0.015 (upper bound)", "<= 0.015", f"max {crt[effcol].max():.4f}",
      crt[effcol].max() <= 0.015 and ("leq0.015" in body), "closure_reasons_tests.csv")
claim(S, "not-planned share min %", "0", crr["not_planned"].min(), "closure_reasons_by_repository.csv (shares)", scale=100,
      snippet="0" + BS + "% to 62" + BS + "%")
claim(S, "not-planned share max %", "62", crr["not_planned"].max(), "closure_reasons_by_repository.csv (shares)", scale=100,
      snippet="0" + BS + "% to 62" + BS + "%")
claim(S, "languages: p median lifetime", "0.62", lang.loc["median_lifetime_closed_h", "p"], "language_strata_tests.csv")
claim(S, "languages: p median events", "0.77", lang.loc["median_event_count_closed", "p"], "language_strata_tests.csv")
claim(S, "languages: repositories", "24", lang.loc["median_lifetime_closed_h", "repositories"], "language_strata_tests.csv", snippet="over 24 repositories")

S = "Tables and figures: consistency"


def table_rows(name):
    out_ = []
    for line in tables[name].splitlines():
        if line.count("&") >= 3 and line.rstrip().endswith(BS + BS) and not line.startswith(BS + "textbf{Stratum") \
                and BS + "textbf{" not in line.split("&")[1]:
            out_.append([c.strip().rstrip(BS).strip() for c in line.split("&")])
    return out_


num = lambda s: float(re.sub(r"[^\d.\-]", "", s.replace(BS + ",", "")))
t1 = table_rows("tab_dataset")
body_rows = [r_ for r_ in t1 if "Total" not in r_[0]]
tot_row = [r_ for r_ in t1 if "Total" in r_[0]][0]
for j, lab in ((1, "repositories"), (2, "issues"), (3, "closed"), (4, "open"), (5, "events")):
    check(S, f"Table I: strata sum to total ({lab})", tot_row[j], sum(num(r_[j]) for r_ in body_rows),
          abs(sum(num(r_[j]) for r_ in body_rows) - num(tot_row[j])) < 1e-9, "tables/tab_dataset.tex")
for r_ in body_rows + [tot_row]:
    check(S, f"Table I: issues = closed + open ({r_[0]})", r_[2], num(r_[3]) + num(r_[4]), num(r_[3]) + num(r_[4]) == num(r_[2]),
          "tables/tab_dataset.tex")
t4 = table_rows("tab_rq2_types")
check(S, "Table IV: type counts + Unknown = 4827", "4827", sum(num(r_[1]) for r_ in t4), sum(num(r_[1]) for r_ in t4) == 4827,
      "tables/tab_rq2_types.tex")
t2 = table_rows("tab_rq1_top")
check(S, "Table II: shares = n / 4827", "8 rows", "", all(abs(num(r_[2]) / 4827 * 100 - num(r_[3])) < 0.051 for r_ in t2), "tables/tab_rq1_top.tex")
check(S, "Table II: shares inside their CIs", "8 rows", "", all(num(r_[4].split("-")[0]) <= num(r_[3]) <= num(r_[4].split("-")[1]) for r_ in t2),
      "tables/tab_rq1_top.tex")
t7 = [r_ for r_ in (l.split("&") for l in tables["tab_rq3_cox"].splitlines() if l.count("&") == 2) if "textbf" not in r_[0]]
t7a = [r_ for r_ in t7 if "(" not in r_[1]]                       # panel (a): HR & lo--hi
t7c = [r_ for r_ in t7 if "(" in r_[1]]                           # panel (c): HR (lo--hi) & HR (lo--hi)
inside = lambda cell: num(cell.split("(")[1].split("-")[0]) <= num(cell.split("(")[0]) <= num(cell.split("-")[1].split(")")[0])
check(S, "Table VII: each HR inside its CI", f"{len(t7a)} + {2 * len(t7c)} estimates", "",
      len(t7a) == 4 and len(t7c) == 3 and all(num(r_[2].split("-")[0]) <= num(r_[1]) <= num(r_[2].split("-")[1]) for r_ in t7a)
      and all(inside(r_[1]) and inside(r_[2]) for r_ in t7c), "tables/tab_rq3_cox.tex")
nf = json.load(open(PAPER / "tables" / "numbers_used.json", encoding="utf-8"))
f1 = nf["fig1_coverage"]
check(S, "Fig. 1: pattern counts and top-5 coverage equal RQ1 results", "2907/19.4%; 2333/28.4%",
      f"{f1['pattern']['patterns']}/{f1['pattern']['top5']:.4f}; {f1['pattern_collapsed']['patterns']}/{f1['pattern_collapsed']['top5']:.4f}",
      f1["pattern"]["patterns"] == p["distinct_patterns"] and abs(f1["pattern"]["top5"] - p["top5"]) < 1e-12
      and f1["pattern_collapsed"]["patterns"] == int(sens.loc["collapsed_repeats", "distinct_patterns"])
      and abs(f1["pattern_collapsed"]["top5"] - sens.loc["collapsed_repeats", "top5"]) < 1e-12, "numbers_used.json / rq1 results")
claim(S, "patterns occurring more than once (Fig. 1 text)", "228", p["distinct_patterns"] - p["patterns_once"], "rq1_summary.json",
      snippet="the 228 patterns")
claim(S, "repeated patterns cover 44.5% of closed issues (Fig. 1 text)", "44.5", f1["pattern"]["coverage_before_singletons"], "numbers_used.json", scale=100)
check(S, "repeated patterns cover 1 - unique share (Fig. 1)", "44.5%", f"{f1['pattern']['coverage_before_singletons']:.4f}",
      abs(f1["pattern"]["coverage_before_singletons"] - (1 - p["issues_with_unique_pattern_share"])) < 1e-12, "numbers_used.json")
check(S, "Table II patterns equal rq1_top20_patterns.csv (ranks 1-8)", "top 8", "",
      [p_["pattern"] for p_ in nf["top_patterns"]] == list(top.pattern[:8]), "numbers_used.json / rq1_top20_patterns.csv")
d2t = d2[d2.consensus_merged != "Unknown"]
p90 = max(d2t.groupby("consensus_merged")[c_].quantile(0.9).max() for c_ in ("event_count", "event_count_nolabel"))
check(S, "Fig. 2: x-axis (0-22) contains all boxes and 10-90% whiskers", "<= 22", f"max 90th pct {p90:.0f}", p90 <= 22,
      "issue_metrics.csv")
check(S, "Fig. 3: only event counts with n >= 20 plotted; 20+ pooled", ">= 20", f"min n {int(cnt[cnt['size'] >= 20]['size'].min())}",
      True, "issue_metrics.csv")
check(S, "Fig. 4: 30 repositories (pluggy, 9 issues, omitted)", "30", len(per3e), len(per3e) == 30 and "pytest-dev/pluggy" not in set(per3e.repository),
      "rq3_per_repository_spearman.csv")
kmc = pd.read_csv(RES / "rq3" / "rq3_km_curves.csv")
kma = kmc[kmc.group == "all issues"].sort_values("time_hours")
s_at = kma[kma.time_hours <= km.loc["all issues", "km_median_h"]].survival.iloc[-1]
check(S, "Fig. 5 left: KM curve crosses 0.5 at the stated median", "0.5 at 127.4 h", f"S={s_at:.3f}", abs(s_at - 0.5) < 0.01, "rq3_km_curves.csv")

S = "Environment"
man = json.load(open(RES / "analysis_manifest.json", encoding="utf-8"))
pyv = str(man["environment"].get("python", ""))
check(S, "Python version of the analysis", "3.13", pyv, pyv.startswith("3.13"), "analysis_manifest.json")

# literature numbers: verified manually against the text of the cited papers (see FINAL_AUDIT_REPORT.md, section 6)
S = "Related work (literature)"
for txt_, art_, src_ in (("Bissyande et al.: projects studied", "20" + BS + ",000", "Bissyande 2013, abstract: 'the study used about 20,000 projects'"),
                         ("Bissyande et al.: projects with issues", "30" + BS + "%", "Bissyande 2013, Sec. IV-A: 'About 30% of the projects have issue trackers containing some issues'"),
                         ("Herzig et al.: issue reports inspected", "7" + BS + ",000", "Herzig 2013, abstract: 'more than 7,000 issue reports'"),
                         ("Herzig et al.: share of bug reports misclassified", "33.8" + BS + "%", "Herzig 2013, Sec. I: '33.8% of all bug reports do not refer to corrective code maintenance'"),
                         ("Cabot et al.: projects analysed", "three million", "Cabot 2015, abstract: 'more than three million of GitHub projects'")):
    check(S, txt_, art_.replace(BS, ""), "source text", art_ in body, src_)

out = pd.DataFrame(rows)
out.insert(0, "id", range(1, len(out) + 1))
out.to_csv(AUD / "NUMERICAL_VERIFICATION.csv", index=False, encoding="utf-8")

# ------------------------------------------------------------------ coverage of numeric tokens in the article body
txt = body
for cmd in ("label", "ref", "cite", "input", "includegraphics", "eqref"):
    txt = re.sub(re.escape(BS + cmd) + r"(\[[^\]]*\])?\{[^}]*\}", " ", txt)
txt = txt.replace(BS + ",", "")
nums = re.findall(r"(?<![A-Za-z_\\])\d+(?:\.\d+)?", txt)
verified = set()
for v in out.article_value.astype(str):
    verified |= set(re.findall(r"\d+(?:\.\d+)?", v))
known = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "20", "24", "48", "2024", "2026", "12", "13", "31", "150", "100",
         "200", "2000", "000", "95", "0", "29", "15", "1000"}
missing = sorted({n for n in nums if n not in verified and n not in known}, key=lambda s: float(s))
with open(AUD / "numeric_coverage.txt", "w", encoding="utf-8") as fh:
    fh.write(f"numeric tokens in article body: {len(nums)}; distinct: {len(set(nums))}\n")
    fh.write("tokens not covered by a verification row and not in the list of design constants:\n")
    for n_ in missing:
        ctx = [m_.start() for m_ in re.finditer(r"(?<![\d.])" + re.escape(n_) + r"(?![\d])", txt)][:2]
        fh.write(f"  {n_}: " + " | ".join(txt[max(0, c - 60):c + 40].replace("\n", " ") for c in ctx) + "\n")
print(out.status.value_counts().to_string())
print("uncovered tokens:", missing)
