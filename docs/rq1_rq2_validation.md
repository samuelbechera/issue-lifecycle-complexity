# Validation of RQ1 and RQ2

This report examines two methodological questions without extending the dataset (7 repositories, 681 closed issues):

1. **RQ1:** Do the main findings about lifecycle patterns depend on how a pattern is defined?
2. **RQ2:** How reliable is the issue type classification, and do the RQ2 results depend on it?

All numbers come from the scripts listed in each section. They can be reproduced with the commands in the [README](../README.md). No original dataset or result file was changed.

**Status of the results.** The RQ1 sensitivity analysis is complete. The RQ2 classification variants are **experimental**. **No issue has been manually verified.** A review sample and workbook were prepared, but the project decided not to perform the manual review. The classification therefore remains automatic, and the article states this as a limitation.

---

## 1. RQ1: sensitivity of lifecycle patterns

### Method

Script: `src/analyze_rq1_sensitivity.py`. It starts from the original patterns in `data/issue_patterns.csv` and transforms them without rewriting them. All other reconstruction rules are inherited unchanged:
- events in chronological order;
- events after the final closure excluded;
- CREATE first and the final CLOSE last.

| Variant | Rule |
|---|---|
| Original | Pattern as reconstructed by `build_patterns.py` |
| Collapsed | Consecutive repeats of the same event type are merged (`COMMENT -> COMMENT` becomes `COMMENT`) |
| No auxiliary | MENTION and SUBSCRIBE events are removed |
| Both | MENTION and SUBSCRIBE are removed first, then repeats are merged. Repeats that become adjacent after the removal are therefore also merged. |
| Supplementary | As "Both", but all auxiliary event types are removed (also REFERENCE, CROSS_REFERENCE, UNSUBSCRIBE and USER_BLOCKED). This variant was not requested. It is reported separately to show how much the remaining auxiliary events matter. |

CREATE and CLOSE are never removed. In 2 issues, merging joins an earlier CLOSE with the final CLOSE. Ties in frequency are broken alphabetically, so the ranking is deterministic.

### Results

| Variant | Distinct patterns | Occurring once | Issues with a unique pattern | Changed issues | Top-2 coverage | Top-5 coverage | Top-10 coverage | Mean length |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 269 | 221 | 32.5% | 0 | 33.5% | 44.8% | 52.6% | 5.89 |
| Collapsed | 212 | 169 | 24.8% | 275 | 41.6% | 53.9% | 61.4% | 4.74 |
| No auxiliary | 234 | 185 | 27.2% | 147 | 35.2% | 48.5% | 57.9% | 5.16 |
| Both | 154 | 110 | 16.2% | 320 | 47.4% | 60.8% | 69.6% | 3.87 |
| Supplementary | 106 | 71 | 10.4% | 351 | 56.8% | 72.5% | 80.2% | 3.54 |

**Five most frequent patterns:**

| Rank | Original | Collapsed | No auxiliary | Both |
|---:|---|---|---|---|
| 1 | CREATE→COMMENT→CLOSE, 126 (18.5%) | CREATE→COMMENT→CLOSE, 181 (26.6%) | CREATE→COMMENT→CLOSE, 137 (20.1%) | CREATE→COMMENT→CLOSE, 219 (32.2%) |
| 2 | CREATE→CLOSE, 102 (15.0%) | CREATE→CLOSE, 102 (15.0%) | CREATE→CLOSE, 103 (15.1%) | CREATE→CLOSE, 104 (15.3%) |
| 3 | CREATE→COMMENT→COMMENT→CLOSE, 28 (4.1%) | CREATE→LABEL→COMMENT→CLOSE, 35 (5.1%) | CREATE→COMMENT→COMMENT→CLOSE, 39 (5.7%) | CREATE→LABEL→COMMENT→CLOSE, 40 (5.9%) |
| 4 | CREATE→LOCK→CONVERT_TO_DISCUSSION→CLOSE, 25 (3.7%) | same, 25 (3.7%) | same, 26 (3.8%) | same, 26 (3.8%) |
| 5 | CREATE→LABEL→CLOSE, 24 (3.5%) | same, 24 (3.5%) | same, 25 (3.7%) | same, 25 (3.7%) |

The full top 10 is in `data/rq1_sensitivity_top_patterns.csv` and in `data/figures/rq1_sensitivity_top_patterns.png`.

**Overlap of the top-k sets with the original** (Jaccard similarity; 1 means identical sets):

| Variant | Top 2 | Top 5 | Top 10 |
|---|---:|---:|---:|
| Collapsed | 1.00 | 0.67 | 0.43 |
| No auxiliary | 1.00 | 1.00 | 0.82 |
| Both | 1.00 | 0.67 | 0.33 |

The overlap of the top 10 falls mainly because merging repeats folds several original patterns into one. In "Both", the original ranks 1, 3, 7, 9 and 10 all become CREATE→COMMENT→CLOSE (`rq1_sensitivity_stability.csv`).

### Interpretation

**Stable in all four variants:**
- The two most frequent patterns, CREATE→COMMENT→CLOSE and CREATE→CLOSE, and their order.
- Patterns 4 and 5 (discussion conversion and CREATE→LABEL→CLOSE).
- The finding that a few simple patterns account for a large share of issues. This finding becomes stronger: top-5 coverage rises from 44.8% to 60.8%.

**Sensitive to the definition:**
- **Size of the long tail:** the share of issues with a unique pattern falls from 32.5% to 16.2% ("Both") and to 10.4% ("Supplementary"). A considerable part of the original diversity therefore comes from repeated events and auxiliary events, not from different kinds of handling.
- **Ranks 3 and below:** in the variants with merged repeats, CREATE→COMMENT→COMMENT→CLOSE disappears into rank 1 and CREATE→LABEL→COMMENT→CLOSE takes rank 3.

**Conclusion for RQ1:** the main conclusion holds. The article should state, however, that the size of the long tail depends on the pattern definition.

---

## 2. RQ2: validation of the issue type classification

### Existing rule

`src/classify_issues.py` maps 15 explicit label names to five types. Issues with no recognized label, or with labels mapped to more than one type, are Unknown. Applied to the current data, it reproduces `data/issues.csv` exactly; the validation script checks this.

### Observations in the data

- 502 of the 566 Unknown issues have no labels at all.
- **`type: docs` (1 issue)** is an explicit type label that is missing from the mapping.
- **`type: proposal` (2 issues)** does not determine one of the five types, because a proposal can be a Feature or an Enhancement.
- **56 Unknown issues have an explicit type prefix in the title** (for example `Bug:`). In 42 cases it is `Bug:` in facebook/react, and 32 of these carry the label `Status: Unconfirmed`. The prefix is chosen by the reporter, so the type is declared by the reporter, not confirmed by maintainers. The meaning of `Status: Unconfirmed` is inferred from its name and has not been verified against the documentation of facebook/react.
- **Labels are not always consistent either.** For example, psf/requests#7134 "Add clear best practices for using timeouts in the documentation" is labeled `Feature Request`. In addition, 18 label-classified Bug issues carry `Status: Unconfirmed`.
- Five `issue_type_added` events exist, but the stored events do not contain the name of the GitHub issue type, so they cannot be used.

### Proposed transparent rules

Script: `src/validate_issue_types.py`. The rules are applied in this order, and the first match wins:

| Rule | Condition | Result | Source of the type |
|---|---|---|---|
| R1 | Existing label mapping gives one type | Unambiguous | Maintainer label (original rule) |
| R2 | Existing label mapping gives several types | Ambiguous | - |
| R3 | New explicit type label `type: docs` → Documentation | Unambiguous | Maintainer label (new rule) |
| R4 | `type: proposal` | Ambiguous | - |
| R5 | Title starts with an explicit type prefix (`Bug`, `DevTools Bug`, `Compiler Bug`, `Doc(s)`, `Documentation`, `Feature`, `Feature request`, `Feature suggestion`, `FR`), written as `[prefix]` or `prefix:` | Unambiguous, but ambiguous if the issue is labeled `invalid`, `spam` or `rejected AI`. Issues labeled `Status: Unconfirmed`, `status: needs information` or `awaiting author response` are flagged. | Reporter title |
| R6 | Title starts with `Proposal`, `RFC`, `discussion`, `fix`, `Potential issue`, `Request for clarification`, or an error name such as `TypeError:` | Ambiguous | - |
| R7 | Otherwise | Unclassifiable | - |

No type is assigned from any other free text, from issue bodies or from discussions; these were not collected. A label always takes precedence over the title.

### Results of the rules

| Status | Issues |
|---|---:|
| Unambiguous: original label rule (R1) | 115 |
| Unambiguous: new label rule (R3) | 1 |
| Unambiguous: title prefix (R5) | 56, of which 32 flagged as unconfirmed |
| Ambiguous (R2, R4, R6) | 21 (1 + 2 + 18) |
| Unclassifiable (R7) | 488 |

**Consistency check (automatic, not manual).** Among the 115 label-classified issues, 21 have an explicit type prefix in the title, and all 21 agree with the label type. The check is weak: 16 of these are `[DevTools Bug]` issues from facebook/react.

Examples of unambiguous, ambiguous and unclassifiable issues, drawn with a fixed seed, are in [classification_validation_examples.md](classification_validation_examples.md).

### Manual review sample (prepared, not reviewed)

`data/classification_manual_review_sample.csv` contains 60 issues, 15 per stratum, drawn with seed 20261109:

| Stratum | Population |
|---|---:|
| S1: classified by the original label rule | 115 |
| S2: classified by the new rules (R3, R5) | 57 |
| S3: ambiguous | 21 |
| S4: unclassifiable | 488 |

The columns `manual_type`, `manual_confidence` and `manual_notes` are empty, and every row is marked `unverified`. Review instructions are in the examples report. A reviewer should work on a copy of the file, because rerunning the script regenerates it.

---

## 3. RQ2: experimental impact of the classification variants

### Method

Script: `src/analyze_rq2_classification_sensitivity.py`. It applies the procedure of `analyze_data.py` unchanged, using the same functions:
- Unknown excluded and groups of at least 5 issues;
- Kruskal-Wallis per metric with ε²;
- Holm correction across the two metrics;
- Dunn's test with Holm correction for the number of events if the Kruskal-Wallis test is significant.

The script stops with an error if V0 does not reproduce `kruskal_results.csv` and `dunn_results.csv`. It does reproduce them.

| Variant | Definition |
|---|---|
| V0 | Original classification (reference result) |
| V1 | V0 + R3 (`type: docs`) |
| V2 | V1 + R5 (all title prefixes) |
| V3 | V1 + R5 without issues flagged as unconfirmed |

### Results (experimental, except V0)

**Group sizes:**

| Variant | Bug | Documentation | Enhancement | Feature | Question | Unknown |
|---|---:|---:|---:|---:|---:|---:|
| V0 | 78 | 11 | 5 | 13 | 8 | 566 |
| V1 | 78 | 12 | 5 | 13 | 8 | 565 |
| V2 | 124 | 19 | 5 | 16 | 8 | 509 |
| V3 | 92 | 19 | 5 | 16 | 8 | 541 |

**Kruskal-Wallis tests:**

| Variant | n | Lifecycle events: H, Holm-adjusted p, ε² | Distinct event types: H, Holm-adjusted p, ε² |
|---|---:|---|---|
| V0 | 115 | 14.44, **0.012**, 0.095 | 8.23, 0.083, 0.038 |
| V1 | 116 | 14.99, **0.009**, 0.099 | 8.58, 0.073, 0.041 |
| V2 | 172 | 0.72, 1.000, 0.000 | 1.49, 1.000, 0.000 |
| V3 | 140 | 5.77, 0.434, 0.013 | 3.31, 0.507, 0.000 |

**Dunn's test (Holm):**
- V0: Bug vs Feature (p = 0.037) and Documentation vs Feature (p = 0.045).
- V1: the same two pairs (p = 0.034 and 0.031).
- V2 and V3: not performed, because the Kruskal-Wallis test is not significant. This follows the original procedure.

**Issues typed by labels and by titles** (V2; source `rq2_classification_sensitivity_by_source.csv`):

| Type | Source | n | Median events | With a LABEL event |
|---|---|---:|---:|---:|
| Bug | Label | 78 | 5.0 | 97% |
| Bug | Title | 46 | 1.0 | 72% |
| Documentation | Label | 12 | 6.0 | 92% |
| Documentation | Title | 7 | 1.0 | 0% |
| Feature | Label | 13 | 3.0 | 100% |
| Feature | Title | 3 | 2.0 | 0% |

In V3, the 14 title-typed Bug issues have a median of 1.5 events, and 7% of them have a LABEL event.

### Interpretation

- **The original result is stable with respect to the missing label mapping (V1).** Adding `type: docs` changes one issue and leaves the conclusion unchanged.
- **The original result is not robust to how a type is defined (V2, V3).** When issue types declared by reporters in titles are added, the difference between types disappears.
- **The two sources describe different populations.** Issues typed by titles have far fewer recorded events (median 1 vs 5 for Bug), and most of them were apparently not triaged with a type label.
- **What the original finding most likely means.** It applies to issues that maintainers labeled with a type. It may partly reflect labeling and triage activity rather than the type of the issue itself, which is consistent with the coupling already noted in the article (111 of the 115 classified issues contain a LABEL event). Without a manual review, the data cannot tell which interpretation is correct.
- **Repository concentration persists.** In V2, half of the Bug issues come from facebook/react, and in V0, 62% come from pydantic/pydantic.

### Threats to the validity of this analysis

- Title prefixes reflect the reporter's view and often an issue template, not a confirmed type. The 32 unconfirmed reports may not be bugs at all.
- The rules were designed after inspecting this dataset, so they are tuned to it and are not independently validated.
- The only consistency check is automatic and small (21 issues, mostly one template in one repository).
- No manual verification has been performed, so the precision of R1, R3 and R5 is unknown.
- The groups remain small (Enhancement n = 5, Question n = 8), and types remain concentrated in single repositories.
- Variants V2 and V3 mix two sources of evidence with different meanings.

---

## 4. Recommendations for the article

**RQ1.** Use the original patterns as the main result, and add the sensitivity analysis as a robustness check:
- state that the two most frequent patterns are stable across all definitions;
- state that the size of the long tail depends on the definition (32.5% → 16.2% of issues with a unique pattern).

A compact table with distinct patterns, patterns occurring once, and top-2 and top-5 coverage per variant is sufficient. The four-panel figure is better suited to the presentation than to an 8-page article.

**RQ2.** Keep V0 as the reported result. It is the only classification based on one consistent source (maintainer labels) and with a rule set fixed before this inspection.
- Do not adopt V1 to V3 as main results. V1 changes one issue. V2 and V3 rest on reporter-declared types that are not validated.
- Report V2 and V3 as a sensitivity analysis showing that the RQ2 result depends on the type definition.
- Frame the RQ2 conclusion explicitly as applying to issues labeled by maintainers.
- Because the manual review will not be performed, state in the article that the classification was not manually validated.

These recommendations have been applied to `paper/main.tex`. The RQ1 sensitivity analysis was not added to the article; it is documented here.

### Proposed changes to the article

**Methodology:**
- Add to Statistical Analysis one paragraph on the RQ1 pattern variants (merging consecutive repeats; removing MENTION and SUBSCRIBE).
- Add one paragraph on the experimental classification variants for RQ2 (rules R3 and R5, variants V1 to V3), stating that they are used only as a sensitivity analysis.

**Results:**
- RQ1: add the robustness result and a small table with the four variants.
- RQ2: add the variant results (V1 unchanged; V2 and V3 not significant, Holm-adjusted p = 1.000 and 0.434) and the contrast between label-typed and title-typed issues (median events 5 vs 1 for Bug).

**Discussion:**
- RQ1: the main finding is robust, but part of the diversity of patterns is caused by repeated and auxiliary events.
- RQ2: the difference between types is found only among maintainer-labeled issues. It may partly reflect triage, so the result should not be generalized to issue types as such.

**Threats to Validity:**
- Construct validity: the pattern definition affects the size of the long tail.
- Construct validity: label inconsistencies (example psf/requests#7134), and unconfirmed reports carrying a Bug label (18).
- Conclusion validity: the RQ2 result is sensitive to the classification rule.
- State that no manual verification of the types was performed.

**Abstract and Conclusion.** The RQ2 sentence would need a qualification, for example "among issues with maintainer-assigned type labels". These are main results and should be changed only after approval.
