# First study (version 1, 681 issues) - superseded by extension_v2/

> Relative links and paths in this file refer to the project root. The current study is described in the root README.md.

A Mining Software Repositories study of how complex the lifecycles of GitHub issues are, how this complexity differs across issue types, and how it relates to issue lifetime.

The study analyzes **681 closed issues** and **4,257 recorded timeline events** from **seven open-source repositories**. Lifecycle complexity is measured by the number of lifecycle events and the number of distinct event types per issue. The article is in [paper/main.tex](../paper/main.tex).

## Research questions

- **RQ1:** What are the most common lifecycle patterns of GitHub issues?
- **RQ2:** How does issue lifecycle complexity differ across different issue types?
- **RQ3:** Is issue lifecycle complexity associated with issue lifetime?

## Project structure

```text
.
├── README.md
├── requirements.txt          Direct Python dependencies
├── research-plan.md          Research plan
├── téma+otázky.docx          Topic and research questions
├── build_patterns_backup.py  Old version of build_patterns.py, do not run
├── data/                     Datasets, results and figures
│   └── figures/              Figures for RQ1, RQ2 and RQ3
├── paper/                    IEEE article (main.tex) and LaTeX files
└── src/                      Python scripts
```

## Requirements

- Python 3.13. The results were produced with Python 3.13.7. Other versions are untested.
- A LaTeX distribution with `pdflatex` to build the article. The build was tested with MiKTeX. `paper/IEEEtran.cls` is included.
- `GITHUB_TOKEN` is needed only by `collect_events.py` and `check_duplicate_events.py`. It is **not** needed to reproduce the analyses.

## Installation

All commands run from the project root.

PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Bash:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The commands below use the PowerShell path. In Bash, use `.venv/bin/python` instead.

## Before running anything

Most scripts **overwrite their output files without asking**. Work on a copy of the project if you want to compare results, or check `git status` and `git diff -- data` afterwards.

| Risk | Script | What it does |
|---|---|---|
| **Do not run** | `src/collect_data.py` | Downloads new data from GitHub and **replaces `data/issues.csv`**. The sample changes over time and classification is lost, so the published dataset would no longer match `events.csv` or the article. Does not use a token. |
| **Do not run** | `src/collect_events.py` | Requires a token, calls GitHub and rewrites `data/events.csv`. Timelines already stored are kept, and only issues without a stored timeline are downloaded. |
| **Do not run** | `build_patterns_backup.py` | Old version with paths that resolve one level above the project. |
| Deterministic overwrite | `src/classify_issues.py` | Rewrites `data/issues.csv` in place and replaces its `issue_type` column. |
| Deterministic overwrite | `src/build_patterns.py` | Replaces `data/issue_patterns.csv`. |
| Deterministic overwrite | `src/analyze_data.py` | Replaces `analysis_summary.csv`, `kruskal_results.csv` and `dunn_results.csv`. |
| Deterministic overwrite | `src/visualize_data.py` | Replaces the three figures in `data/figures/`. |
| Deterministic overwrite | `src/analyze_rq3_patterns.py` | Replaces the three `rq3_pattern_lifetime_*.csv` files. |
| Deterministic overwrite | `src/dataset_statistics.py` | Replaces the three `dataset_statistics*.csv` files. |
| Deterministic overwrite | `src/analyze_rq3_sensitivity.py` | Replaces the six `rq3_sensitivity_*.csv` files. Permutations use a fixed seed. |
| Deterministic overwrite | `src/analyze_rq1_sensitivity.py` | Replaces the four `rq1_sensitivity_*.csv` files and `figures/rq1_sensitivity_top_patterns.png`. |
| Deterministic overwrite | `src/validate_issue_types.py` | Replaces the four `classification_*.csv` files and `docs/classification_validation_examples.md`. Sampling uses a fixed seed. **A filled-in copy of the manual review sample must not be stored under the generated file name.** |
| Deterministic overwrite | `src/analyze_rq2_classification_sensitivity.py` | Replaces the five `rq2_classification_sensitivity_*.csv` files. |
| **Protected** | `src/build_manual_review_workbook.py` | Creates `data/classification_manual_review.xlsx`. **Refuses to overwrite an existing workbook**, because it may contain a manual review. `--force` replaces it. |
| Read-only | `src/validate_data.py` and `src/check_*.py` except below | Only print results. |
| Read-only, network | `src/check_duplicate_events.py` | Requires a token and calls GitHub. Writes no files. |

"Deterministic" means that repeated runs on the stored inputs produced byte-identical files in the test environment. `issues_backup.csv` and `issue_patterns_backup.csv` are static copies that no script updates.

## Reproducing the analyses and figures

The stored `data/issues.csv` and `data/events.csv` are the inputs. Run the scripts in this order:

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
.\.venv\Scripts\python.exe src\classify_issues.py
.\.venv\Scripts\python.exe src\build_patterns.py
.\.venv\Scripts\python.exe src\validate_data.py
.\.venv\Scripts\python.exe src\analyze_data.py
.\.venv\Scripts\python.exe src\visualize_data.py
.\.venv\Scripts\python.exe src\analyze_rq3_patterns.py
.\.venv\Scripts\python.exe src\dataset_statistics.py
.\.venv\Scripts\python.exe src\analyze_rq3_sensitivity.py
```

Optional read-only checks, in any order and without a token:

```powershell
.\.venv\Scripts\python.exe src\check_dataset.py
.\.venv\Scripts\python.exe src\check_labels.py
.\.venv\Scripts\python.exe src\check_lifetimes.py
.\.venv\Scripts\python.exe src\check_event_types.py
.\.venv\Scripts\python.exe src\check_reopened.py
.\.venv\Scripts\python.exe src\check_closure_dates.py
.\.venv\Scripts\python.exe src\check_issue_5929.py
```

`dataset_statistics.py` ends by printing how many values match those recorded in the script for the article. These values are entered by hand, so they need updating if the article changes.

To build the article, run `pdflatex` twice so that references resolve. This rewrites `main.pdf`, `main.aux` and `main.log`:

```powershell
cd paper
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
cd ..
```

The original data collection used `collect_data.py` and `collect_events.py`. Their exact original sequence was not recorded. `collect_data.py` must precede `collect_events.py`, because the latter reads `issues.csv`.

### Validation analyses for RQ1 and RQ2

These scripts test the robustness of the results. They change none of the files above, and their RQ2 results are **experimental**. The methods and results are described in [docs/rq1_rq2_validation.md](rq1_rq2_validation.md).

```powershell
.\.venv\Scripts\python.exe src\analyze_rq1_sensitivity.py
.\.venv\Scripts\python.exe src\validate_issue_types.py
.\.venv\Scripts\python.exe src\analyze_rq2_classification_sensitivity.py
```

`analyze_rq2_classification_sensitivity.py` reads the output of `validate_issue_types.py`, so it must run after it. It also stops with an error if its original variant does not reproduce `kruskal_results.csv` and `dunn_results.csv`.

| File | Contents |
|---|---|
| `rq1_sensitivity_issue_patterns.csv` | Per issue: the original pattern and its variants |
| `rq1_sensitivity_summary.csv` | Per variant: distinct patterns, patterns occurring once, top-k coverage and overlap with the original top-k |
| `rq1_sensitivity_top_patterns.csv` | Ten most frequent patterns of each variant |
| `rq1_sensitivity_stability.csv` | Where the ten most frequent original patterns end up in each variant |
| `figures/rq1_sensitivity_top_patterns.png` | Most frequent patterns in the original and three modified versions |
| `classification_validation_issues.csv` | Per issue: rule, status, reason and types under variants V0 to V3 |
| `classification_validation_summary.csv` | Counts per status and per variant |
| `classification_title_rule_agreement.csv` | Title rule compared with labels on label-classified issues |
| `classification_manual_review_sample.csv` | Stratified random sample for manual review; **not reviewed** |
| `rq2_classification_sensitivity_*.csv` | RQ2 tests repeated for each classification variant |

### Manual review of issue types

The workbook `data/classification_manual_review.xlsx` presents the 60 sampled issues for review by a person. It is built from the files above and contains no manual decisions. **The manual review was not performed**, so the issue type classification used in the article is automatic only. The reviewer's procedure is described in [docs/manual_classification_guide.md](manual_classification_guide.md).

```powershell
.\.venv\Scripts\python.exe src\build_manual_review_workbook.py
```

## Data files

### Inputs

| File | Contents | Created by |
|---|---|---|
| `events.csv` | One row per retrieved timeline event: `repository`, `issue_number`, `event_type`, `created_at`, `actor`, `label` | `collect_events.py` |
| `issues.csv` | One row per closed issue: `repository`, `issue_number`, `title`, `issue_type`, `created_at`, `closed_at`, `comments`, `labels` | `collect_data.py`, with `issue_type` set by `classify_issues.py` |
| `issues_backup.csv` | Static copy of `issues.csv` | Not created by a script in this project |

### Derived data

| File | Contents | Created by |
|---|---|---|
| `issue_patterns.csv` | Per issue: `issue_type`, `lifetime_hours`, `event_count`, `distinct_event_types`, `reopen_count` and the lifecycle `pattern` | `build_patterns.py` |
| `issue_patterns_backup.csv` | Static copy of `issue_patterns.csv` | Not created by a script in this project |

### Results

| File | Contents | Created by |
|---|---|---|
| `analysis_summary.csv` | RQ2: descriptive statistics per issue type | `analyze_data.py` |
| `kruskal_results.csv` | RQ2: Kruskal-Wallis tests with Holm correction and effect size | `analyze_data.py` |
| `dunn_results.csv` | RQ2: pairwise Dunn's tests with Holm correction | `analyze_data.py` |
| `figures/rq1_lifecycle_patterns.png` | RQ1: ten most frequent patterns | `visualize_data.py` |
| `figures/rq2_complexity_by_type.png` | RQ2: mean number of events per issue type | `visualize_data.py` |
| `figures/rq3_complexity_vs_lifetime.png` | RQ3: median lifetime by number of events | `visualize_data.py` |
| `rq3_pattern_lifetime_groups.csv` | RQ3: size, medians and largest repository of the six pattern groups | `analyze_rq3_patterns.py` |
| `rq3_pattern_lifetime_kruskal.csv` | RQ3: Kruskal-Wallis test across the pattern groups | `analyze_rq3_patterns.py` |
| `rq3_pattern_lifetime_dunn.csv` | RQ3: pairwise Dunn's tests across the pattern groups | `analyze_rq3_patterns.py` |
| `dataset_statistics.csv` | Every dataset-level statistic with its definition and the value recorded for the article, including correlations with p-values | `dataset_statistics.py` |
| `dataset_statistics_by_repository.csv` | Summary per repository | `dataset_statistics.py` |
| `dataset_statistics_bot_actors.csv` | Accounts matched as bots, by name | `dataset_statistics.py` |
| `rq3_sensitivity_overall.csv` | Original, stratified and leave-one-repository-out tests | `analyze_rq3_sensitivity.py` |
| `rq3_sensitivity_cells.csv` | Issues and median lifetime per repository and pattern group | `analyze_rq3_sensitivity.py` |
| `rq3_sensitivity_per_repository.csv` | Kruskal-Wallis test within each repository | `analyze_rq3_sensitivity.py` |
| `rq3_sensitivity_pairwise.csv` | Pairwise stratified comparisons | `analyze_rq3_sensitivity.py` |
| `rq3_sensitivity_group_scores.csv` | Mean overall and within-repository percentile per group | `analyze_rq3_sensitivity.py` |
| `rq3_sensitivity_correlations.csv` | Spearman correlations overall and within repositories | `analyze_rq3_sensitivity.py` |

## Known limitations of reproducibility

- **Data collection cannot be reproduced exactly.** GitHub data change over time, the collection date and raw API responses were not stored, and the most recent closure in the data is dated 2026-10-15. The stored CSV files are the reference dataset.
- **Repository selection is undocumented.** `collect_data.py` lists ten repositories, but the data contain seven. There are no issues from `django/django`, `tiangolo/fastapi` and `scikit-learn/scikit-learn`, and the reason was not recorded. The selection criteria were not documented either.
- **Verified scope.** Reproduction was tested on Windows 11 with Python 3.13.7. Other operating systems and Python versions are untested, and output files could differ there at the byte level, for example in line endings or figures.
- **The collection scripts have not been rerun** as part of the reproducibility check, so their current behavior against the GitHub API is unverified.
- **Personal identifiers.** `events.csv` stores GitHub account names. Consider this before redistributing the data.
- **Licensing.** The project has no license file, so reuse terms are undefined.
