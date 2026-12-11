# REPRODUCIBILITY: statistical analysis of dataset v2

## 1. One command

From the project root (Windows PowerShell):

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
extension_v2\.venv-analysis\Scripts\python.exe -X utf8 extension_v2\analysis\scripts\run_all.py
```

The command runs steps `a00`–`a09` and `a11` in order (about one hour; most of the time is the repository bootstrap of the Cox models), checks the inputs and the files of the first study it depends on, and writes `extension_v2/results/analysis_manifest.json`. No network access and no GitHub token are needed.

## 2. Environment

The analysis uses a **separate** virtual environment, `extension_v2/.venv-analysis/`. The original `.venv` of v1 was not changed. The environment is excluded from git by `extension_v2/.gitignore`.

| Component | Version |
|---|---|
| Python | 3.13.7 (Windows 11) |
| pandas | 3.1.0 (same as v1) |
| numpy | 2.5.4 (same as v1) |
| scipy | 1.18.1 (same as v1) |
| matplotlib | 3.11.2 (same as v1) |
| openpyxl | 3.1.5 (same as v1) |
| statsmodels | 0.15.0 (new: mixed model, GEE, PHReg) |
| lifelines | 0.30.0 (new: Kaplan–Meier, Cox, Aalen–Johansen) |

Full list: `extension_v2/analysis/requirements-analysis.txt` (pip freeze). Recreate:

```powershell
py -3.13 -m venv extension_v2\.venv-analysis
extension_v2\.venv-analysis\Scripts\python.exe -m pip install -r extension_v2\analysis\requirements-analysis.txt
```

## 3. Inputs (read-only)

| Input | Check |
|---|---|
| `extension_v2/data/processed/full/*.csv` | `CHECKSUMS.sha256` is verified by `common.check_inputs()` at the start of every step |
| v1 files that are reused (`src/`, `data/`) | SHA-256 list `extension_v2/docs/v1_dependencies.sha256` (60 files), checked by every step. The comparison does not depend on line endings, so it also works in a fresh git clone |
| v1 code reused by import, unchanged | `src/build_patterns.py` (normalisation, event sets), `src/analyze_data.py` (Dunn test), `src/analyze_rq3_sensitivity.py` (stratified test, partial η², within-repository correlation), all with `sys.dont_write_bytecode = True` |
| v1 results for the comparison | `data/issue_patterns.csv`, `data/kruskal_results.csv`, `data/rq3_*.csv`, `data/events.csv` (read only) |

## 4. Steps and outputs

| Step | Script | Output |
|---|---|---|
| 0 | `a00_validate_v1_rule.py` | `results/metrics/v1_rule_reproduction.json` (v1 rule reproduces 681/681 v1 patterns) |
| 1 | `a01_data_audit.py` | `results/audit/` |
| 2 | `a02_build_metrics.py` | `results/metrics/issue_metrics.csv` |
| 3 | `a03_rq1.py` | `results/rq1/` |
| 4 | `a04_rq2.py` | `results/rq2/` incl. `validation/classification_validation_template.{csv,xlsx}` |
| 5 | `a05_rq3.py` (uses `cox_tv.py`, tested by `tests/test_cox_tv.py`) | `results/rq3/` |
| 6 | `a06_supplementary.py` | `results/supplementary/` |
| 7 | `a07_v1_v2.py` | `results/v1_v2/v1_v2_comparison.csv` |
| 8 | `a08_figures.py` | `figures/{rq1,rq2,rq3,supplementary}/*.png` (300 dpi) + `.pdf` |
| 9 | `a09_rq2_automated_validation.py` | `results/rq2_validation/` (classifier B, agreement, confusion matrices, RQ2 sensitivity), `figures/rq2_validation/` |
| — | `a10_crossref_check.py` | `results/crossref_check/crossref_sample.csv`, `crossref_summary.json`: live check of the cross-references missing from the first collection pass, against the public API without a token (needs the network, not part of `run_all.py`; uses the first-pass patterns) |
| 11 | `a11_crossref_agreement.py` | `results/crossref_check/second_pass_agreement.json`: the second collection pass (`crossrefs_v2.csv`) compared with the live check (offline) |
| — | `run_all.py` | `results/analysis_manifest.json`: environment, seed, input SHA-256, SHA-256 of every output (PDF excluded, because they embed a creation date) |

## 5. Randomness

All random procedures use the seed **20261112** (`common.SEED`):

| Procedure | Repetitions |
|---|---|
| repository-cluster and issue bootstrap of Spearman ρ and pattern shares | 2 000 |
| stratified permutation tests (v1 method) | 10 000 (RQ3), 2 000 (RQ2, supplementary) |
| permutation χ² test of repository × pattern | 2 000 |
| random order within tied timestamps (RQ1) | 200 |
| repository-cluster bootstrap of the Cox models | 300 (primary), 200 (other, including age windows, recent/earlier split, landmarks) |
| validation sample for manual review | 300 issues |

## 6. Filters used (summary)

- RQ1, RQ2 and correlations in RQ3: **closed issues only** (4 827). Open issues are reported separately or enter only the survival analyses as censored.
- Survival analyses: all 5 682 issues; open issues are right-censored at collection time (`censored_at`).
- Group tests: groups with n ≥ 20 (RQ2), the 5 most frequent patterns + Other (RQ3), as in v1.
- Event windows and cut-offs: `METRIC_DEFINITIONS.md`.

## 7. Manual validation of RQ2 (not performed)

`results/rq2/validation/classification_validation_template.xlsx` contains 300 issues, without any manual labels. A reviewer saves the filled copy as `classification_validation_reviewed.xlsx` in the same folder. Scripts never overwrite that file. `a04_rq2.py` then computes precision, recall, F1 and confusion matrices automatically. No manual labels were created or assumed.
