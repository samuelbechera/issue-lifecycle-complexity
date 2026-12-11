# Repository selection criteria, version 2 (approved)

| | |
|---|---|
| Recorded | 2026-11-12, **before** the pilot collection |
| Approved by | author (Samuel Bechera), phase 2 instructions |
| Supersedes | nothing. [selection_criteria_v1.md](selection_criteria_v1.md) stays unchanged and valid. v2 = v1 + one selection rule. |
| Machine-readable form | [../config/repositories_v2.csv](../config/repositories_v2.csv), [../config/collection_config.json](../config/collection_config.json) |

**These criteria must not be changed based on pilot or collection results.** A later change requires a version 3 with a written reason, and the reason must not refer to outcome values.

## 1. Eligibility criteria K1–K8 (unchanged from v1)

| ID | Criterion | Threshold |
|---|---|---|
| K1 | public, not archived, not a fork | — |
| K2 | uses GitHub Issues | `has_issues = true` and K4 satisfied |
| K3 | unambiguous language | GitHub `language` equals the target stratum (Python, JavaScript/TypeScript, Java, C++, Go, Rust) |
| K4 | enough issues in the cohort | ≥ 150 issues (not PRs, any state) created 2024-01-01..2024-12-31 |
| K5 | enough closed issues | ≥ 100 of them closed at the time of the eligibility probe |
| K6 | timeline available | HTTP 200 for the timeline of a sampled issue |
| K7 | recent activity | `pushed_at` ≥ 2026-05-12 |
| K8 | software project | not a list, book, tutorial or mirror (manual) |

Eligibility was evaluated on 2026-11-12 by `src/probe_repositories.py`. The results are in `data/feasibility/repository_eligibility_2026-11-12.csv`.

## 2. New in v2: selection rule R-ORG

> **R-ORG: at most one repository per GitHub organization or owner in the new sample (group B).**

Rationale: repositories of one organization share maintainers, workflows, bots and label conventions, so their issues are not independent units at the repository level.

Selection procedure for group B (option B from REPOSITORY_SELECTION.md §5.1, approved):
1. eligible candidates named in the extension assignment,
2. filled with eligible frame candidates in descending star order,
3. a candidate is skipped if its owner is already represented in group B (R-ORG).

Result: 24 repositories, 4 per language stratum. The list is in `config/repositories_v2.csv`.

## 3. Collection protocol (approved)

| Item | Value |
|---|---|
| Cohort | issues **created** 2024-01-01T00:00:00Z to 2024-12-31T23:59:59Z (UTC) |
| States | open **and** closed. Open issues are right-censored at collection time. A closing date is never imputed. |
| Sample size | at most **200** issues per repository, simple random sample without replacement from the full cohort frame. All issues are taken if the frame has ≤ 200. |
| Random seed | `20261112` (in `config/collection_config.json`). The per-repository generator is `random.Random("20261112:<repository_id>")`, so the sample does not depend on the order in which repositories are processed. |
| Frame | all issues (not PRs) of the cohort returned by the Search API, in monthly slices (split further if a slice exceeds 1 000 results). The frame is stored, so the sample can be audited. |
| Unavailable issues | issues that return 404/410 or were transferred after the frame was built are **kept in the sample and flagged**, not replaced. Replacing them would break the random design. |

## 4. Group A (original repositories)

The seven original repositories are a **fixed comparison group**. They were not selected under K1–K8 or R-ORG and are included by the author's decision. Under the v2 protocol they are re-collected with the same cohort and the same random sample rule. Their original v1 data in `data/` stay unchanged.

Known consequences, documented and not corrected:
- K4 is not met by psf/requests (131 issues in 2024), pallets/flask (76), encode/httpx (72) or pytest-dev/pluggy (9). For them the whole frame is taken, so *n* < 200.
- `facebook/react` is now `react/react` (same repository id 10270250). The v2 collection uses the current name and records the original one.

## 5. Conflicts with R-ORG (resolved by the author on 2026-11-12)

> **Decision: R-ORG applies only to the new sample of 24 repositories (group B). The seven original repositories are kept unchanged as a historical sample (group A).**

| Conflict | Repositories | Resolution |
|---|---|---|
| **C1** | `psf/black` (group B) and `psf/requests` (group A) have the same owner `psf` | **resolved:** black stays in group B (`status = approved`). R-ORG is not violated, because group B contains no other `psf` repository. The shared owner across groups is reported as a threat to validity. |
| **C2** | `pytest-dev/pytest` and `pytest-dev/pluggy` are both in group A | **resolved:** group A is not subject to R-ORG. The shared owner is reported as a threat to validity. |

All 31 repositories in `config/repositories_v2.csv` now have `status = approved`. This is a clarification of the scope of R-ORG made before the pilot collection, not a change based on results.
