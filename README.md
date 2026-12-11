# Issue Lifecycle Complexity in Open-Source GitHub Projects

A Mining Software Repositories study by Samuel Bechera (FEI TUKE). It asks how GitHub issues move from creation to
closure, whether this depends on the type of issue, and how it relates to the time an issue stays open.

> **Final version (submitted December 2026)** is in [`extension_v2/`](extension_v2/):
> the article [`extension_v2/paper_v2/main.pdf`](extension_v2/paper_v2/main.pdf) and the presentation
> [`Zlozitost_zivotneho_cyklu_GitHub_issues.pptx`](extension_v2/presentation_v2/canva/Zlozitost_zivotneho_cyklu_GitHub_issues.pptx).
> The submitted state is marked with the git tag `final-2026-12`. The folders `paper/` and `docs/` belong to the
> first study and are kept only for traceability; `src/` and `data/` also belong to it, but the current analysis
> reuses some of their functions.
>
> Public copy (same content, without the earlier git history):
> <https://github.com/samuelbechera/issue-lifecycle-complexity>

**Data:** 5 682 issues created in 2024 and 79 717 timeline events from 31 open-source repositories in six languages.

| | |
|---|---|
| **Article (PDF)** | [extension_v2/paper_v2/main.pdf](extension_v2/paper_v2/main.pdf) |
| **Article (LaTeX)** | [extension_v2/paper_v2/main.tex](extension_v2/paper_v2/main.tex), [references.bib](extension_v2/paper_v2/references.bib) |
| **Data** | [extension_v2/data/](extension_v2/data/), [data dictionary](extension_v2/docs/DATA_DICTIONARY.md) |
| **Collection scripts** | [extension_v2/src/](extension_v2/src/), [usage](extension_v2/docs/COLLECTOR_USAGE.md) |
| **Analysis scripts** | [extension_v2/analysis/scripts/](extension_v2/analysis/scripts/), [reproducibility guide](extension_v2/analysis/REPRODUCIBILITY.md) |
| **Results and figures** | [extension_v2/results/](extension_v2/results/), [extension_v2/figures/](extension_v2/figures/) |
| **Tests** | [extension_v2/tests/](extension_v2/tests/) |
| **Presentation** | [extension_v2/presentation_v2/canva/Zlozitost_zivotneho_cyklu_GitHub_issues.pptx](extension_v2/presentation_v2/canva/Zlozitost_zivotneho_cyklu_GitHub_issues.pptx) (Slovak) |

## Research questions

- **RQ1:** What are the most common lifecycle patterns of GitHub issues?
- **RQ2:** How does issue lifecycle complexity differ across different issue types?
- **RQ3:** Is issue lifecycle complexity associated with issue lifetime?

## Reproduce the analysis

No GitHub token and no network access are needed. Tested with Python 3.13 on Windows; run from the project root.

```powershell
py -3.13 -m venv extension_v2\.venv-analysis
extension_v2\.venv-analysis\Scripts\python.exe -m pip install -r extension_v2\analysis\requirements-analysis.txt
extension_v2\.venv-analysis\Scripts\python.exe -X utf8 extension_v2\analysis\scripts\run_all.py
extension_v2\.venv-analysis\Scripts\python.exe -X utf8 extension_v2\paper_v2\scripts\make_assets.py
extension_v2\.venv-analysis\Scripts\python.exe -X utf8 extension_v2\paper_v2\audit\verify_numbers.py
```

| Step | What it does | Time |
|---|---|---|
| `run_all.py` | verifies the input checksums, runs the complete analysis, writes `results/` and `figures/` | about 40 min (bootstraps) |
| `make_assets.py` | builds the tables and figures of the article from `results/` | < 1 min |
| `verify_numbers.py` | compares every number in the article with the stored results | < 1 min |

Tests:

```powershell
extension_v2\.venv-analysis\Scripts\python.exe extension_v2\tests\test_cox_tv.py
```

The collector tests (`extension_v2\tests\test_collector_mock.py`) use a local mock of the GitHub API and need the
packages of `requirements.txt`. Collecting new data needs a GitHub token and gives different data, because GitHub
changes; see [COLLECTOR_USAGE.md](extension_v2/docs/COLLECTOR_USAGE.md).

Compile the article (MiKTeX or TeX Live), in `extension_v2/paper_v2/`:

```powershell
pdflatex main; bibtex main; pdflatex main; pdflatex main
```

## Project structure

```text
.
├── README.md                 this file
├── extension_v2/             THE CURRENT STUDY
│   ├── paper_v2/             article (PDF, LaTeX, tables, figures, audit of all numbers)
│   ├── src/                  data collection and processing
│   ├── data/                 raw and processed data
│   ├── analysis/             analysis scripts and reports (Slovak)
│   ├── results/, figures/    all results and figures
│   ├── tests/                tests
│   ├── config/, docs/        configuration, selection criteria, data dictionary, logs
│   └── presentation_v2/      presentation (PPTX) and the scripts that draw its charts
├── src/, data/               first study (681 issues); some functions are reused by extension_v2
├── paper/                    first study, superseded
└── docs/                     documentation of the first study
```

The first study (681 issues, 7 repositories) is kept for traceability; see
[docs/README_first_study.md](docs/README_first_study.md). Its article is **not** the current version.

## Data protection

No issue bodies, comment texts or user logins are stored. Accounts are keyed hashes. Issue titles are stored because
the title-prefix rules of RQ2 need them; e-mail addresses in titles are masked.
