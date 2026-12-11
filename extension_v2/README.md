# extension_v2: rozšírenie štúdie Issue Lifecycle Complexity

Priečinok aktuálnej štúdie (verzia 2.0). Skripty a dáta prvej štúdie v `../src/` a `../data/` sa nemenia, lebo analýza
z nich preberá niektoré funkcie. Ich integritu (`docs/v1_dependencies.sha256`) kontroluje každý analytický krok.

Stav k 2026-12-10: **zber (vrátane druhého zberu krížových odkazov), analýza, článok aj prezentácia sú hotové.** Aktuálny článok: [paper_v2/main.pdf](paper_v2/main.pdf). Ako všetko spustiť: [README v koreni projektu](../README.md). Plány nižšie sú ponechané ako záznam postupu.

| Dokument | Obsah |
|---|---|
| [PROJECT_AUDIT.md](PROJECT_AUDIT.md) | audit pôvodného projektu, overené hodnoty, nezrovnalosti N1–N6 |
| [REPOSITORY_SELECTION.md](REPOSITORY_SELECTION.md) | kritériá, výsledky sondy kandidátov, odporúčaná vzorka |
| [CLASSIFICATION_PLAN.md](CLASSIFICATION_PLAN.md) | hierarchická klasifikácia typov a validácia |
| [CLOSURE_REASONS_PLAN.md](CLOSURE_REASONS_PLAN.md) | `state_reason`: dostupnosť, normalizácia, analýza |
| [EARLY_ACTIVITY_ANALYSIS_PLAN.md](EARLY_ACTIVITY_ANALYSIS_PLAN.md) | prvých 24/48 h, landmark dizajn |
| [REPOSITORY_COMPARISON_PLAN.md](REPOSITORY_COMPARISON_PLAN.md) | profily repozitárov a ich porovnanie |
| [RESEARCH_QUESTIONS.md](RESEARCH_QUESTIONS.md) | RQ1–RQ3 a návrh nových RQ |
| [REPRODUCIBILITY_PLAN.md](REPRODUCIBILITY_PLAN.md) | štruktúra, API limity, osobné údaje, zverejnenie |
| [STATISTICAL_ANALYSIS_PLAN.md](STATISTICAL_ANALYSIS_PLAN.md) | štatistické metódy |
| [EXTENSION_ROADMAP.md](EXTENSION_ROADMAP.md) | súhrn, poradie, odhady, rozhodnutia autora |

### Fáza 2: zberač a pilot (2026-11-12)

| Súbor | Obsah |
|---|---|
| [docs/selection_criteria_v2.md](docs/selection_criteria_v2.md) | schválené kritériá v2 (pravidlo R-ORG), protokol zberu, konflikty C1/C2 vyriešené |
| [config/repositories_v2.csv](config/repositories_v2.csv), [config/collection_config.json](config/collection_config.json) | 31 repozitárov, kohorta, seed, pacing |
| `src/v2_common.py` | HTTP klient (token, rate limity, retry), ochrana zápisu, pseudonymizácia, minimalizácia |
| `src/collect_issues_v2.py` | metadáta repozitára, rámec kohorty, náhodný výber, issues |
| `src/collect_events_v2.py` | timeline events so stránkovaním |
| `src/build_processed_v2.py` | surové dáta → CSV tabuľky |
| `src/validate_dataset_v2.py` | kontrola kvality (nič neopravuje) |
| `src/compare_search_vs_detail_v2.py` | jednorazové vyhodnotenie prínosu detailu issue (pilot) |
| `src/redact_logins_v2.py` | odstránenie nepovolených loginov botov a maskovanie e-mailov v uložených dátach |
| `src/summarize_collection_v2.py` | opisný súhrn datasetu (po repozitároch, súčty) |
| `tests/test_collector_mock.py` | offline testy proti lokálnemu mock API |
| [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) | dátový slovník a pravidlá pre osobné údaje |
| [docs/COLLECTOR_USAGE.md](docs/COLLECTOR_USAGE.md) | nastavenie tokenu, spustenie, pokračovanie po prerušení |
| [docs/PILOT_RESULTS.md](docs/PILOT_RESULTS.md) | výsledky pilotu (fmtlib/fmt, rust-lang/rust), dokončený 2026-11-12 |

### Fáza 3: plný zber (2026-11-12 až 13)

| Súbor | Obsah |
|---|---|
| [docs/FULL_COLLECTION_RESULTS.md](docs/FULL_COLLECTION_RESULTS.md) | výsledky plného zberu: 31 repozitárov, 5 682 issues, 72 472 udalostí (bez krížových odkazov, pozri nižšie) |
| [docs/DATA_QUALITY_REPORT.md](docs/DATA_QUALITY_REPORT.md) | kvalita dát: 0 chýb, 8 typov vysvetlených upozornení |
| [docs/COLLECTION_LOG.md](docs/COLLECTION_LOG.md) | chronologický log zberu a všetkých zmien dát |

Ďalšie súbory:
- `docs/selection_criteria_v1.md` obsahuje kritériá výberu zmrazené pred sondou.
- `docs/original_file_inventory_2026-11-12.sha256` je inventár pôvodných súborov.
- `src/probe_repositories.py` je sonda realizovateľnosti (malý počet požiadaviek, iba agregované čísla).
- `data/feasibility/` obsahuje výstupy sondy.

Záloha celého projektu pred začatím prác: `C:\Users\samob\Desktop\ESS\ess-article-samuel-bechera_BACKUP_2026-11-12` (overená cez SHA-256).

### Fáza 3b: druhý zber – krížové odkazy (2026-11-26)

Prvý zber neobsahoval udalosti `cross-referenced`: fine-grained token ich API nevracia. Druhý zber s klasickým tokenom stiahol časové osi všetkých 5 682 issues znova a ponechal iba krížové odkazy. Do analýzy idú iba odkazy vytvorené pred prvým zberom (7 245; 64 neskorších vyradených). Spolu je v dátach 79 717 udalostí.

| Súbor | Obsah |
|---|---|
| `src/collect_crossrefs_v2.py` | druhý zber (`--test` overí token na 5 issues, `--approved-full-collection` zbiera) |
| `src/build_crossrefs_v2.py` | `data/raw/full/crossrefs/*.jsonl` → `data/processed/full/crossrefs_v2.csv` (+ `CHECKSUMS.sha256`) |
| `data/raw/full/runs/20261126T171151Z_004d89.json` | manifest behu: 5 682 issues, 5 719 požiadaviek, 0 chýb |
| [docs/COLLECTOR_USAGE.md](docs/COLLECTOR_USAGE.md) | príkazy a postup s tokenom |

### Fáza 4: štatistická analýza RQ1–RQ3 (2026-11-13, krížové odkazy doplnené 2026-11-26)

| Súbor | Obsah |
|---|---|
| [analysis/FINAL_ANALYSIS_REPORT.md](analysis/FINAL_ANALYSIS_REPORT.md) | **súhrn**: odpovede na RQ1–RQ3, efekty, limity |
| [analysis/DATA_AUDIT.md](analysis/DATA_AUDIT.md), [analysis/METRIC_DEFINITIONS.md](analysis/METRIC_DEFINITIONS.md) | audit dát a definície metrík |
| [analysis/RQ1_RESULTS.md](analysis/RQ1_RESULTS.md), [RQ2](analysis/RQ2_RESULTS.md), [RQ3](analysis/RQ3_RESULTS.md) | výsledky výskumných otázok |
| [analysis/RQ2_AUTOMATED_VALIDATION.md](analysis/RQ2_AUTOMATED_VALIDATION.md) | automatizovaná validácia klasifikácie typov (2 klasifikátory, κ, referencia natívnych typov) |
| [analysis/SUPPLEMENTARY_ANALYSES.md](analysis/SUPPLEMENTARY_ANALYSES.md) | doplnkové analýzy (nie sú výskumnými otázkami) |
| [analysis/V1_V2_COMPARISON.md](analysis/V1_V2_COMPARISON.md) | porovnanie s pôvodnou štúdiou |
| [analysis/REPRODUCIBILITY.md](analysis/REPRODUCIBILITY.md) | spustenie jedným príkazom, prostredie, seed, kontrolné súčty |
| `analysis/scripts/` | `a00`–`a09`, `a11`, `run_all.py`, `common.py`, `cox_tv.py` (časovo závislé efekty v Coxovom modeli), `a10_crossref_check.py` (kontrola proti živému API, mimo `run_all.py`), `a11_crossref_agreement.py` (zhoda druhého zberu s kontrolou) |
| `results/{audit,metrics,rq1,rq2,rq3,supplementary,v1_v2}/`, `results/analysis_manifest.json` | výsledkové tabuľky a manifest |
| `results/rq2/validation/classification_validation_template.xlsx` | hárok na manuálnu validáciu typov (300 issues, nevyplnený) |
| `figures/{rq1,rq2,rq3,supplementary}/` | grafy (PNG 300 dpi + PDF) |
| `.venv-analysis/` | samostatné analytické prostredie (mimo gitu, `.gitignore`) |

### Fáza 5: článok a prezentácia

| Súbor | Obsah |
|---|---|
| [paper_v2/main.pdf](paper_v2/main.pdf), [paper_v2/main.tex](paper_v2/main.tex) | článok (IEEE, angličtina) |
| [paper_v2/audit/](paper_v2/audit/) | overenie všetkých čísel článku, metodické overenie, zoznam zmien vrátane opravy RQ3 z 2026-11-25 |
| [presentation_v2/canva/](presentation_v2/canva/) | prezentácia (PPTX) a grafy na jej snímkach |
| `presentation_v2/build/` | `prepare_data.py` (čísla z výsledkov → `deck_data.json`), `canva_charts.py` (grafy prezentácie) |
| [tests/test_cox_tv.py](tests/test_cox_tv.py) | simulačný test modelu z RQ3 |
