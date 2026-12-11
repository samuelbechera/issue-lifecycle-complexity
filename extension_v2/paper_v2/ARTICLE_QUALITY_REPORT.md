# ARTICLE QUALITY REPORT: paper_v2

> **Poznámka 2026-11-25:** tento dokument opisuje stav pred opravou RQ3. Platné výsledky a zoznam zmien: `paper_v2/audit/AUDIT_CHANGELOG.md`, časť „Oprava 2026-11-25“.

> **Note (2026-11-13, final audit):** This report describes the first version of the article. It is superseded by `audit/FINAL_AUDIT_REPORT.md` in these points: the article now has 10 pages with 8.34 pages of main text (measured exactly); the effect size is reported as η²_H instead of ε²; Fig. 1 was replaced by a coverage curve; several methodological definitions and statements about related work were corrected (`audit/AUDIT_CHANGELOG.md`).

Date: 2026-11-13 · Article: `main.tex` / `main.pdf` · Checked by: Claude (for the author Samuel Bechera)

## Summary

| # | Check | Result |
|---:|---|---|
| 1 | Downloaded template identified unambiguously | ✅ |
| 2 | Template formatting kept | ✅ (adaptations listed in README §1) |
| 3 | Independent of the first article and of `1.pdf` | ✅ |
| 4 | Exactly three RQs, verbatim wording | ✅ |
| 5 | Required structure | ✅ |
| 6 | Main text 7–10 pages in the PDF | ✅ ≈ 8.0 pages |
| 7 | 10–15 real, verified references, no invented DOIs | ✅ 14 |
| 8 | Every bib entry cited and every citation in the bib | ✅ 14 = 14 |
| 9 | Every number checked against the result CSVs | ✅ (discrepancies in §D) |
| 10 | RQ1: change of the top pattern explained | ✅ |
| 11 | RQ2: consensus primary, limits stated, no false validation claims | ✅ |
| 12 | RQ3: PH violation, time-varying effect, exposure, censoring, repositories, no causality | ✅ |
| 13 | Supplementary analyses are not research questions | ✅ |
| 14 | Threats to validity: construct, internal, external, conclusion | ✅ |
| 15 | PDF compiles cleanly and was inspected visually | ✅ |
| 16 | Project integrity and security rules | ✅ |

## A. Template (checks 1–2)

- **Found:** `Downloads/conference-latex-template.zip` (2026-11-02 14:21) = `ESS/IEEE-conference-template-062824/` (6 files, identical SHA-256). This is the official IEEE conference template, version 06/28/2024.
- **Other candidates:**
  - `conference-template-a4.docx` / `-letter.docx` are Word, not LaTeX.
  - `paper/` contains the first article and was **not** used.
  - No other `.cls`, `.sty`, `.bst` or template `.tex` exists outside virtual environments.
  - The identification is therefore unambiguous.
- **Note for the author:** the downloaded template is the same IEEE family as the first article. `IEEEtran.cls` was copied from the download, not from `paper/`. Both files are byte-identical, because both are the official IEEE file.
- **Kept:** US letter (612 × 792 pt, the same as the template's own PDF), two columns, IEEEtran conference margins and fonts, Roman-numeral section heads, small-caps table titles above tables, captions below figures, "Fig. n", numbered `[n]` citations with `cite`, IEEE reference format.
- **Adapted:** listed in README §1. Margins, fonts, columns and head styles were not changed. No package outside the template was added.

## B. Content requirements (checks 3–5, 10–14)

**3. Independence.**
- `main.tex` contains no reference to the first article, `paper/`, `1.pdf`, "v1/v2", "extension" or "previous study" (checked by grep).
- The text was written from scratch and is based on the analysis reports in `extension_v2/analysis/` and the CSVs.
- The seven additional repositories are described neutrally: "included by the author's decision", not selected by the eligibility criteria.
- The alternative end rule is described as a sensitivity variant ("end at the last closure event"), without its origin.

**4. RQs.** The three questions are worded verbatim in the Introduction and Section III and are used as subsection titles in Results. There is no RQ4 or RQ5.

**5. Structure.** Title, Abstract, Index Terms (= keywords in the template), I Introduction, II Related Work, III Research Questions, IV Research Methodology, V Results (A RQ1, B RQ2, C RQ3), VI Discussion, VII Threats to Validity (A construct, B internal, C external, D conclusion), VIII Conclusion, Data Availability, References.

**10. RQ1.** Section V-A, "Sensitivity to the representation", and Table III:
- CREATE→COMMENT→CLOSE is first in every variant without collapsing, and in all 200 random tie orders.
- With repeated events collapsed, CREATE→LABEL→COMMENT→CLOSE is first (14.9 %) and CREATE→COMMENT→CLOSE second (12.6 %).
- The reason is that collapsing merges different multiplicities into one class.
- The two representations answer two different questions.
- The answer to RQ1 states this dependence explicitly.

**11. RQ2.**
- Primary classification: consensus A = B with Feature/Enhancement merged. Classifier A original, B and the fine types are sensitivity variants (Table V).
- No claim of manual validation; the text says "We did not label issues manually". No precision, recall or F1.
- κ is presented as robustness to the rules, explicitly "not accuracy", and as an upper bound.
- 47.3 % of closed issues are Unknown. Types are missing non-randomly (coverage 3–97 % per repository).
- Native types: only 143 issues, from 8 repositories; a reference set, not ground truth.
- The merging of F/E is justified by the weakest agreement (Feature 0.72).
- Labels as both the source of the type and a counted event: a separate paragraph, plus results without label events everywhere.
- Feature < Bug is reported as **not robust** and explicitly not interpreted as a finding. The only robust finding is Question < Bug.

**12. RQ3.**
- The PH violation is quantified (interaction −0.44; HR 0.64, CI 0.61–0.67).
- The time-varying HR is given as Eq. (1), in Table VII and in Fig. 5.
- Exposure is explained in the RQ3 answer, the Discussion and the Conclusion.
- Censoring: Kaplan–Meier on all 5 682 issues; the closed-only median underestimates time to closure 2.5×.
- Repositories: stratified Cox, cluster bootstrap, per-repository HR, meta-analysis with I² and a prediction interval.
- No causality: "All results are observational and do not support causal claims."
- Closing-activity artefact: 1 h and 24 h lags.

**13. Supplementary analyses.** 24/48 h, closure reasons and languages are only in the Discussion paragraph "Supplementary observations". Section III states that they are context, not RQs.

**14. Threats to validity.** Four subsections, including the issues above. The conclusion-validity subsection honestly states that the lagged Cox models and the second classifier were added after earlier results had been inspected.

## C. Length and bibliography (checks 6–8)

**6. Length**, measured on the rendered pages of `main.pdf` (PNG images at 80–110 dpi; position of the headings relative to the text area of 2 columns per page; an estimate to ±0.1 page):

| Part | Extent |
|---|---|
| Total PDF | **9 pages** (US letter) |
| Title, author, abstract, index terms | top ≈ 40 % of page 1 |
| **Main text** (I Introduction → end of VIII Conclusion, incl. its figures and tables) | page 1 ≈ 0.6 (left column below the index terms + right column) + pages 2–8 (7.0) + page 9 ≈ 0.37 (left column up to the end of the Conclusion) = **≈ 8.0 pages** |
| Data Availability | ≈ 0.05 page (not counted) |
| **References** | ≈ 0.26 page (bottom of the left column and upper 40 % of the right column of page 9) |
| Appendix | none |

Content: 5 figures and 7 tables (one of them across both columns).

**7. References: 14** (requirement 10–15).
- Each DOI was resolved via the Crossref API on 2026-11-13; title, authors, venue, year and pages match `references.bib`. No DOI or entry was invented. DOIs are kept in the `.bib`; `IEEEtran.bst` does not print them, which matches the template's reference examples.
- Two corrections from Crossref:
  - Cox (1972), pages 187–202 per Crossref (often cited as 187–220 including the discussion).
  - Wessel et al. (2018), subtitle per Crossref: "Characterizing and understanding bots in OSS projects".
- Panjer (2007, MSR) was also verified but not used, to keep the list compact.

**8. Consistency** (a check script in the session's temporary folder, over `main.aux`, `references.bib`, `main.bbl`):
- cited 14, in the bib 14, in the bbl 14; nothing missing on either side,
- numbering follows the order of first citation (IEEE),
- BibTeX: 0 warnings.

## D. Numeric verification (check 9) and discrepancies found

All numbers in the article were compared with the CSV/JSON files in `extension_v2/results/`, not only with the reports. Selected checks: totals (5 682 / 4 827 / 855 / 72 472 / 49 268), RQ1 top 8 including CIs, χ² 2 531, V = 0.32, sensitivity table, κ table, native reference group, consensus counts (Bug 1 492, F/E 372, Doc 172, Question 221, Other 285, Unknown 2 285), ε² and partial η² for all classifications, GEE RR, Spearman, meta-analysis, mixed model, KM, all Cox models, HR(t), per-repository Cox (30/30, 1.57–5.32), landmark, closure reasons, languages (p = 0.62 / 0.77). The figures and tables are generated directly from the CSVs (`make_assets.py`), so manual transcription errors are ruled out there.

**Discrepancies (documented, results not changed):**

| # | Where | Discrepancy | Resolution in the article |
|---:|---|---|---|
| D1 | `RQ2_AUTOMATED_VALIDATION.md` §7, `FINAL_ANALYSIS_REPORT.md` §14 | "Question about 13–19 % fewer events than Bug". Per `rq2_gee_by_classification.csv` the RR across variants and both metrics is 0.81–0.88, i.e. **12–19 %**; for event_count alone 0.81–0.86 | the article gives 0.81–0.86 (event_count), 0.84–0.88 (no labels) and "about 12–19 %" |
| D2 | `rq3_per_repository_spearman.csv` vs. `rq3_within_repository_v1method.csv` | slightly different Holm p per repository (e.g., keycloak 0.033 vs. 0.041), because the second file corrects over 31 repositories including pluggy (n = 9) | the number of significant repositories is the same (27/30), as stated |
| D3 | `RQ1_RESULTS.md` table 1 | the "Repozitáre" column is filled in for some rows only | the number of repositories per pattern was computed descriptively from `issue_metrics.csv` (Table II, Rep. column) |
| D4 | `RQ2_RESULTS.md` | descriptive statistics are given for classifier A, not for the consensus | Table IV was computed for the consensus (descriptive only); the tests are taken from `rq2_sensitivity_by_classification.csv` |
| D5 | RQ2, primary classification | F/E vs. Bug has RR 0.83 (0.71–0.97), i.e. the CI excludes 1, but not under classifier B | reported as a non-robust result, explicitly not a finding (as required) |
| D6 | Data audit | 120 closed issues have no lifecycle event, but CREATE→CLOSE has only 101 | not a contradiction: 19 issues have only auxiliary events (pattern ≠ CREATE→CLOSE); the article does not state the 120 |
| D7 | Figures in `extension_v2/figures/` | they contain titles and footnotes with internal names ("extension_v2", "v2 rules") | the figures for the article were redrawn without titles or internal names, at column width, in a serif font (same data) |

## E. PDF and visual check (check 15)

- `pdflatex` ×3 + `bibtex`: **0 errors, 0 overfull boxes, 0 undefined references**; a few underfull boxes from narrow columns are typographically harmless.
- All 9 pages were rendered to PNG and inspected:
  - title block, abstract and index terms are as in the template,
  - tables are within the column (the earlier overflow of 4 tables was fixed),
  - the lower part of Table VII was fixed (a stretched last column),
  - Fig. 1 font size was fixed (scaled down too much),
  - no float overlaps text; Table V spans both columns at the top of page 7,
  - references are in IEEE format.
- Abstract and title: no symbols or math, as the template requires ("Spearman 0.53", "Cohen kappa of 0.87" in words).

## F. Integrity and security (check 16)

| Check | Result |
|---|---|
| `git status --short` | only `?? extension_v2/`; no commit, staging, push or reset |
| 87 original files (SHA-256 inventory) | unchanged (`paper/`, `data/`, `src/`, `presentation/`, …) |
| processed data `CHECKSUMS.sha256` | OK |
| 114 statistical outputs vs. `analysis_manifest.json` | identical: completed results not changed |
| raw data `extension_v2/data/` | read only (`events_v2.csv` for the event count in Table I) |
| `1.pdf` | not used, not overwritten (it is not in the project) |
| personal data | the article contains no logins, e-mails or issue texts; only public repository names |
| publication | nothing was submitted or published; no presentation was created |
| files deleted | none of the existing files; only my own temporary text files were removed |

## G. Open issues for the author

1. **Affiliation and contact:** the author block uses "Faculty of Electrical Engineering and Informatics, Technical University of Košice". An e-mail or ORCID was not filled in (the template has a placeholder; I did not want to insert a private e-mail). Please add it if wanted.
2. **Manual validation of RQ2** has still not been done. The article states this openly. A manual check of the 300-issue sheet would allow precision/recall to be added.
3. **Data Availability:** the text "available upon reasonable request" corresponds to the current state (data not published). Adjust it if the target venue requires a public archive.
4. **Target venue:** the template does not prescribe a page limit (it says "observe the conference page limits"). The article has 9 pages in total. If the venue has a limit (e.g., 8 pages including references), the Discussion and the supplementary paragraph can be shortened.
5. **Title:** the IEEE template recommends no sub-title for IEEE Xplore. The title uses a colon as a single title, not as a separate subtitle; shorten it if needed.
