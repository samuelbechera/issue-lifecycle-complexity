# DATA AUDIT: dataset v2 before the statistical analysis

Dátum: 2026-11-13. Skript: `analysis/scripts/a01_data_audit.py`. Výstupy: `results/audit/`.

## 1. Kontroly pred analýzou

| Kontrola | Výsledok |
|---|---|
| `git status` | iba `?? extension_v2/`, HEAD `f3e49bf`; žiadny commit, staging, push ani reset |
| záloha | `ess-article-samuel-bechera_BACKUP_2026-11-12` (11 372 súborov) existuje |
| 87 pôvodných súborov (SHA-256) | nezmenené; kontroluje sa na začiatku a na konci každého kroku analýzy |
| `CHECKSUMS.sha256` spracovaných dát | OK (full aj pilot) |
| surové a spracované dáta | `data/raw/full/` (repositories, frames, samples, issues, timelines, runs, request_log), `data/processed/full/` (6 CSV) |
| analytické prostredie | samostatné `extension_v2/.venv-analysis` (pôvodné `.venv` sa nezmenilo) |
| implementácia pravidla v1 | reprodukuje 681/681 vzorov a metrík v1 (`results/metrics/v1_rule_reproduction.json`) |

## 2. Overenie východiskových údajov zo zadania (priamo z CSV)

| Údaj | Zadanie | Overené |
|---|---:|---:|
| repozitáre | 31 | 31 |
| issues | 5 682 | 5 682 |
| timeline udalosti | 72 472 (+ 7 245 krížových odkazov z druhého zberu) | 79 717 |
| uzavreté / otvorené | 4 827 / 855 | 4 827 / 855 |
| issues s labelmi | 4 598 | 4 598 |
| issues s natívnym typom | 143 | 143 |
| completed / not_planned / duplicate | 3 467 / 1 339 / 21 | 3 467 / 1 339 / 21 |
| otvorené s `closed_at` alebo so životnosťou | 0 | 0 / 0 |
| timeline získané | 5 682 | 5 682 |
| zamaskované e-maily v názvoch | 1 | 1 |

`state_reason` otvorených issues: null 809, reopened 46. Udalosti bez časovej značky: 0. Podiel udalostí botov: 10,8 %.

## 3. Rozdelenia

**Životnosť uzavretých issues** (`closed_at − created_at`, hodiny): medián 51,5; Q1 3,6; Q3 817; 10. percentil 0,42; 90. percentil 5 983; priemer 1 804; maximum 24 457. Rozdelenie je extrémne šikmé (priemer je 35-násobok mediánu), preto sa používajú poradové a neparametrické metódy a logaritmické škály.

**Otvorené issues** sú sledované 681–1 047 dní (medián 862). Ide o pravostranne cenzorované pozorovania.

**Komplexita uzavretých issues** (definície v METRIC_DEFINITIONS.md):

| Metrika | Priemer | Medián | Q1–Q3 | Max |
|---|---:|---:|---|---:|
| event_count | 6,11 | 4 | 2–8 | 138 |
| distinct_event_types | 2,42 | 2 | 2–3 | 9 |
| pattern_length | 8,91 | 5 | 3–11 | 265 |
| reopen_count | 0,03 | 0 | 0–0 | 3 |
| comment_count | 3,02 | 2 | 1–4 | 134 |

120 uzavretých issues nemá pred uzavretím žiadnu lifecycle udalosť. Otvorené issues majú medián 6 udalostí (do zberu).

**Typy udalostí** (všetkých 79 717): lifecycle 43 524, pomocné 30 968 (z toho 7 245 krížových odkazov z druhého zberu 2026-11-26, `crossrefs_v2.csv`), closed/reopened 5 225. Typy, ktoré sa vo v1 nevyskytli, sú zaradené explicitne: project v2 (486, oprava N3 z v1), parent/sub-issue, issue field, zmeny issue type. Úplný zoznam je v `results/audit/audit_event_types.csv`.

**Natívne issue types** (143): Bug 65 (+ 1 „bug“), Feature 31 (+ 3 „feature“), enhancement 18 (+ 2), Suggestion 12, task/Task 8, Tracking Issue 3. Rozloženie je veľmi nerovnomerné: prettier 54, syncthing 33, keycloak 27. Natívny typ preto nemôže byť samostatným zdrojom klasifikácie (RQ2).

**Lifecycle patterns:** 2 657 rôznych vzorov medzi 4 827 uzavretými issues (RQ1).

## 4. Zachované anomálie (nič sa neodstránilo)

| Anomália | Počet | Ako s ňou analýza zaobchádza |
|---|---:|---|
| prevedené na GitHub Discussions (T10) | 65 | ponechané; koniec = `closed_at`; citlivostne zlúčené do jedného tokenu (RQ1) alebo vylúčené (RQ3) |
| neštandardný počet `closed` (T11) | 267 | dvojité uzavretia v okne ±5 s sú zlúčené do finálneho CLOSE (217 issues má viac ako 1 takú udalosť); zmeny dôvodu po `closed_at` sa nepočítajú |
| hlavná životnosť ≠ variant v1 (I19) | 53 | hlavná = `closed_at`; variant v1 je v citlivostnej analýze RQ3 |
| `closed_by` neodvoditeľné (I20) | 70 | v analýze sa nepoužíva |
| `comments` ≠ timeline (T13) | 14 | komentáre sa počítajú z timeline |
| udalosti pred vytvorením (T07) | 2 | z rekonštrukcie vynechané |
| zhodné časové značky (T14) | 4 794 issues | stabilné poradie ako vo v1 + citlivostná analýza poradia |
| udalosti po `closed_at` (T08) | 12 137 | do komplexity sa nezapočítavajú. V metrikách je 11 180 „post-close“ udalostí; rozdiel tvoria udalosti `closed` do +5 s, ktoré sú súčasťou finálneho uzavretia. |
| last closed > 5 s po `closed_at` (T09) | 50 | zmeny dôvodu uzavretia (pilot F1) |

## 5. Závislosť pozorovaní

Issues sú zhlukované v 31 repozitároch (9–200 issues). Repozitár silne ovplyvňuje vzory (Cramérovo V = 0,32), typy (pokrytie 3–97 %), dôvody uzavretia aj životnosť. Preto každá inferenčná analýza obsahuje aj variant so zohľadnením repozitára:
- stratifikáciu (permutačný test v1, stratifikovaný Cox),
- zhlukový bootstrap podľa repozitárov,
- GEE alebo zmiešaný model,
- metaanalýzu korelácií po repozitároch.
