# Manual classification of issue types: methodology and procedure

This guide explains how to validate the issue type classification with a manual review of the existing sample. It accompanies the workbook `data/classification_manual_review.xlsx`.

**Status:** the review has not been performed, and by project decision it will not be performed. The classification used in the article remains automatic, and the article reports that it was not manually validated. The workbook contains rule-based information only, and every row is marked `unverified`. It and this guide are kept so that the review can be carried out in the future.

## 1. Purpose

The RQ2 results depend on how issue types are assigned ([rq1_rq2_validation.md](rq1_rq2_validation.md), Section 3). The manual review should answer three questions:

1. How often does the **maintainer label** (the original classification) match the content of the issue?
2. How often does a **type prefix in the title** written by the reporter match the content of the issue?
3. What are the ambiguous and unclassifiable issues in reality: one of the five types, or none of them?

The answers decide whether the experimental, title-based classification variants can be defended, or whether the article should keep the original classification only.

## 2. Sample

The sample is the existing stratified random sample: 60 issues, at most 15 per stratum, seed 20261109. It was created by `src/validate_issue_types.py` and is stored in `data/classification_manual_review_sample.csv`. The workbook uses it unchanged; it only presents the rows in a random order with the same seed, so that the strata do not appear as blocks.

| Stratum | Population | In sample | Composition of the sampled issues |
|---|---:|---:|---|
| S1: original label rule | 115 | 15 | 15 types from maintainer labels; 3 Bug issues are also labeled as unconfirmed |
| S2: new rules | 57 | 15 | 1 by the new label rule (`type: docs`); 14 by title prefixes, of which 9 are unconfirmed bug reports |
| S3: ambiguous | 21 | 15 | 13 ambiguous title prefixes (including 2 `Proposal:` titles); 1 `type: proposal` label; 1 conflicting labels |
| S4: unclassifiable | 488 | 15 | no type evidence in labels or title |

Because the strata are sampled at different rates (15 of 115, 57, 21 and 488 issues), results must be reported **per stratum**. Overall estimates would require weighting by stratum size.

## 3. Types

The definitions below are criteria for the reviewer. They are proposed here; they are not taken from the analyzed projects, whose label conventions differ. The same definitions are in the workbook sheet `Type rules`, together with the label names and title prefixes that the automatic rules map to each type.

| Type | Definition | Borderline cases |
|---|---|---|
| **Bug** | Behavior that differs from the intended or documented behavior: a defect, crash, wrong result or regression. | A crash caused by wrong usage is a Question. A report that maintainers dismissed as not a bug is not a Bug. An unconfirmed report is a Bug only if the issue itself shows a defect. |
| **Feature** | A request for a new capability that does not exist yet. | Feature adds something new, such as a new option or API. Enhancement improves something that already exists. |
| **Enhancement** | An improvement of existing functionality (performance, usability, API ergonomics) without a new capability. | `type: proposal` and `Proposal:` titles belong here or under Feature. Decide from the content; use Low confidence and a note if both fit. |
| **Documentation** | Documentation that is missing, wrong or unclear. | A code defect that is merely described in the docs is a Bug. |
| **Question** | A request for help, usage advice or clarification, without reporting a defect or requesting a change. | If the discussion concludes that it is a bug, classify it as Bug. |
| **Unknown** | None of the five types applies (release tasks, CI, refactoring, spam, general discussion), or the information is insufficient. | Always choose `unknown_reason`: *None of the five types* or *Insufficient information*. |

## 4. Maintainer label versus title prefix

These two sources of a type have different meanings.

- **Maintainer label** (for example `Type: Bug`): assigned by the project's maintainers, or their automation, after the issue was reported. It is the source of the original classification used in the article (rule R1).
- **Title prefix** (for example `Bug:`): written by the reporter, often because an issue template suggests it. It records what the reporter believes, not what the maintainers confirmed. A report titled `Bug:` may turn out to be a usage question, a duplicate, or not reproducible.

In this dataset the difference matters. Most of the title-based Bug issues come from facebook/react and carry the label `Status: Unconfirmed`. The title-typed issues also have far fewer recorded events than the label-typed ones (median 1 vs 5 for Bug).

## 5. Ambiguous cases are not decided in advance

The workbook proposes no type (`Not decided`) for:
- issues with conflicting labels;
- the label `type: proposal`;
- ambiguous title prefixes such as `Proposal:`, `RFC:` or error names;
- **unconfirmed bug reports**, that is, title prefix `Bug:` together with `Status: Unconfirmed`, `status: needs information` or `awaiting author response`.

For these issues, the column `title_prefix_suggestion` shows what the title alone would suggest. It is information, not a proposal.

The 3 sampled issues whose maintainer label says Bug but which are also labeled as unconfirmed keep their original type in `original_type`, because the original classification is not changed. Their row is flagged for attention.

## 6. Review procedure

1. Read the workbook sheets `Instructions` and `Type rules`.
2. **Review blind.** In the sheet `Review`, the grey column group with the automatic classification is collapsed. Keep it collapsed until the row is decided, so that the proposed type does not anchor the decision.
3. Open each issue with the link in column `link`. Read the issue text, the discussion and the labels. Do not decide from the title alone.
4. Fill in the yellow cells:

   | Column | Content |
   |---|---|
   | `manual_issue_type` | Bug, Feature, Enhancement, Documentation, Question or Unknown |
   | `unknown_reason` | Only for Unknown: *None of the five types* or *Insufficient information* |
   | `confidence` | High (clearly one type), Medium (best fit, another plausible), Low (a guess) |
   | `review_notes` | The evidence in one or two sentences; required when confidence is not High |
   | `reviewer`, `review_date` | Initials and the date of the review |
   | `verification_status` | Change to `verified` only when the row is complete |

5. After deciding, the grey group may be expanded for comparison. **Do not change a decision to match the automatic type.**
6. Save the reviewed workbook under a new name, for example `classification_manual_review_SB.xlsx`. The generated file must not be relied on to keep a review if the build script is rerun with `--force`.

**Two reviewers.** If two reviewers are available, each should review a separate copy without seeing the other's answers. Their agreement (for example Cohen's kappa) then shows how reliable the type definitions themselves are. Disagreements should be resolved by discussion and recorded in `review_notes`.

## 7. Evaluating the review

The sheet `Summary` counts, for verified rows only:
- the manual types;
- for each source (original label rule, new label rule, reporter title), how many proposed types the manual type confirms.

Its formulas update as the sheet is filled in. They have not been evaluated outside Excel, because no spreadsheet engine was available when the workbook was built.

When reporting the results:
- **Report per stratum, with counts.** With 15 issues per stratum the estimates are imprecise. Even 15 agreements out of 15 give a two-sided 95% Clopper-Pearson interval with a lower limit of about 0.78.
- **Separate maintainer labels and title prefixes.** The key question is whether title-typed issues, especially unconfirmed ones, are really of the declared type.
- **Do not change the original classification** on the basis of 60 reviewed issues. The review evaluates the rules. Adopting new rules would be a separate, documented decision, after which the RQ2 analysis would have to be rerun on the whole dataset.
- **Report the reviewer.** If only one person, the author, reviewed the sample, state this, because a single reviewer cannot establish the reliability of the definitions.

## 8. Reproducibility

```powershell
.\.venv\Scripts\python.exe src\validate_issue_types.py
.\.venv\Scripts\python.exe src\build_manual_review_workbook.py
```

- `validate_issue_types.py` recreates the sample deterministically (seed 20261109).
- `build_manual_review_workbook.py` reads the sample and refuses to overwrite an existing workbook; `--force` replaces it.
- The workbook needs `openpyxl` (listed in `requirements.txt`).
- The content of the workbook is deterministic. The file bytes can differ between builds, because the xlsx container stores file timestamps.

## 9. Limitations

- **Small sample:** 15 issues per stratum is enough to detect large problems with a rule, not to estimate its precision exactly.
- **Single reviewer:** one reviewer, particularly the author of the rules, may be biased toward the rules; blind review reduces but does not remove this.
- **Changing pages:** issue pages may have changed since data collection. Labels, titles or the discussion may differ from the stored data, so differences should be noted in `review_notes`.
- **Converted issues:** the 47 issues converted into discussions may open as discussions. The review should use what is visible there.
- **Proposed definitions:** the definitions are proposed for this study. Another reviewer could reasonably draw the line between Feature and Enhancement differently.
