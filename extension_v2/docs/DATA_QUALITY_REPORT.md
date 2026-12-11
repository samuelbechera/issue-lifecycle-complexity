# DATA QUALITY REPORT: dataset `full` (extension_v2)

Zdroj: `results/validation/full/checks.csv`, `anomalies.csv`, `summary.md` (`validate_dataset_v2.py`, 2026-11-13 09:22 UTC) a doplnkové overenia opísané nižšie. **Nič sa neopravovalo.** Každá anomália je ponechaná v dátach a označená.

## 1. Celkový výsledok

| Závažnosť | Počet checkov |
|---|---:|
| `error` | **0** |
| `warning` | 8 (T07, T09, T10, T11, T13, C02, L24F, L48F) |
| `info` | 11 |
| `ok` | 161 (vrátane 4 checkov S01–S04 pre každý z 31 repozitárov) |

## 2. Úplnosť a duplicity

| Check | Výsledok |
|---|---|
| S01 vzorka = min(200, rámec), pre každý repozitár | ✅ 31/31 |
| S02 Search `total_count` − vrátené položky | ✅ 0 vo všetkých repozitároch |
| S03 `incomplete_results` | ✅ nikde |
| S04 položky vyradené z rámca (duplicity, PR, mimo obdobia) | ✅ 0 |
| S05 / I01 duplicitné issues v rámci / vo vzorke | ✅ 0 / 0 |
| S06 vybrané issue chýba v rámci | ✅ 0 |
| I04 PR vo vzorke | ✅ 0 |
| I06 issue mimo roku 2024 | ✅ 0 |
| T01 / T02 chýbajúca alebo nedostupná timeline | ✅ 0 / 0 (5 682/5 682 HTTP 200) |
| T04 duplicitné `id` udalostí v rámci issue | ✅ 0 |
| T05 identické riadky udalostí | ✅ 0 |
| duplicitné záznamy timeline v surových dátach | ✅ 0 (overené pri kontrole surových dát) |
| T06 udalosti bez timestampu | ✅ 0 |
| R01 detailné požiadavky (A-P1) | ✅ 0 zo 6 479 |

## 3. Chýbajúce hodnoty a časová konzistencia

| Check | Výsledok |
|---|---|
| I05 chýbajúce `issue_id`, `created_at`, `state`, `updated_at` | ✅ 0 |
| I07 uzavreté bez `closed_at` | ✅ 0 |
| I08 otvorené s `closed_at` | ✅ 0 |
| I09 uzavreté bez `state_reason` | ✅ 0 |
| I10 uzavreté so `state_reason = reopened` | ✅ 0 |
| I12 / I13 `closed_at` alebo `updated_at` pred `created_at` | ✅ 0 / 0 |
| I14 `updated_at` po čase zberu | ✅ 0 |
| I15 uzavreté bez hlavnej životnosti | ✅ 0 |
| I16 / I17 životnosť (hlavná / v1) pri otvorenom issue | ✅ 0 / 0 |
| I18 záporná životnosť | ✅ 0 |
| T12 otvorené issue, ktorého timeline končí uzavretím | ✅ 0 |
| L24 / L48 neurčený stav po 24 h / 48 h | ✅ 0 / 0 |
| `author_association` pri komentároch | 100 % vyplnené |

## 4. Upozornenia (`warning`) a ich vysvetlenie

| Check | Počet | Vysvetlenie (overené v dátach) | Dôsledok pre analýzu |
|---|---:|---|---|
| **T10** uzavreté bez udalosti `closed` | 65 | issues **prevedené na diskusiu**: 63 z 65 má `converted_to_discussion`, 64 z 65 má `locked`. `state_reason` je completed (65/65). Najviac httpx 18, vite 16, flask 10, vue 7. | `closed_at` existuje, takže hlavná životnosť je definovaná. Zvážiť samostatnú kategóriu „converted to discussion“ alebo citlivostné vylúčenie (rovnaký jav ako 47 issues v v1). |
| **L24F / L48F** stav podľa `closed_at` | 65 / 65 | tie isté issues ako T10 (záložné pravidlo) | legitímne; pravidlo je v dátach označené |
| **T11** počet `closed` − `reopened` ≠ 1 | 267 | 211 **dvojité uzavretie do 5 s** (PR merge + commit `closes #…`; 209 zo 422 týchto udalostí má `commit_id`); 45 **zmena dôvodu uzavretia** po `closed_at`; 11 viacnásobné uzavretie bez zmeny stavu pred `closed_at`. Najviac keycloak 40, uv 30, elasticsearch 29, hugo 26, mypy 21. | žiadny vplyv na hlavnú životnosť (`closed_at`). Pri počítaní udalostí `closed` ako metriky komplexity treba duplicity zlúčiť (návrh na schválenie). |
| **T09** posledné `closed` > 5 s po `closed_at` | 50 | zmena dôvodu uzavretia (zistenie F1 z pilotu) | kontrolný variant v1 sa líši od hlavnej životnosti pri 53 issues (I19). Hlavný variant (`closed_at`) nie je dotknutý. |
| **T13** `comments` ≠ počet `commented` | 14 | rozdiel +1 (9×), +2 (1×), −1 (4×); pravdepodobne skryté, zmazané alebo neskôr pridané komentáre medzi snímkou z vyhľadávania a timeline | zanedbateľné; pri počtoch komentárov používať timeline |
| **T07** udalosť pred vytvorením issue | 2 | `added_to_project_v2` pred `created_at` (pytest#12465: 2,2 h; rust#126071: 11 s). Issue vzniklo konverziou konceptu z GitHub Projects. | v oknách 24/48 h počítať iba udalosti ≥ `created_at` |
| **C02** udalosť `issue_type_*`, ale bez typu | 1 | prettier#16146: typ Bug pridaný a neskôr odstránený (`issue_type_removed`) | legitímne |

## 5. Informatívne nálezy (`info`)

| Check | Počet | Poznámka |
|---|---:|---|
| I11 otvorené so `state_reason = reopened` | 46 | podľa dokumentácie API |
| I19 kontrolný variant v1 ≠ hlavná životnosť | 53 | pozri T09 a T11 |
| I20 uzavreté bez odvodeného `closed_by` | 70 | 65 diskusií (bez udalosti `closed`) + 5 udalostí `closed` bez aktéra (pravdepodobne zmazaný účet). **Ponechané ako null.** |
| I22 `closed_by` z API na porovnanie | 0 | v plnom zbere sa detail nesťahuje (A-P1); porovnanie urobil pilot (340/340 zhoda) |
| T03 viacstranové timeline | 20 | stránkovanie funguje (max. 395 udalostí) |
| T08 udalosti po `closed_at` | 12 137 | ponechané v dátach; vyraďujú sa pravidlom analýzy |
| T14 issues so zhodnými timestampmi | 4 794 (30 079 udalostí) | poradie z API v `seq`; na počty v oknách nemá vplyv |
| T15 udalosti `closed` bez `state_reason` | 3 789 | timeline uvádza `state_reason` iba pri not_planned a duplicate (zistenie F2). Autoritatívny je dôvod na úrovni issue (100 % vyplnený). |
| C01 natívny issue type | 143 (2,5 %) | najviac prettier 54, syncthing 33, keycloak 27 |
| R02 odpovede iné ako HTTP 200 | 0 | |

## 6. Súkromie a bezpečnosť

| Check / overenie | Výsledok |
|---|---|
| P01 stĺpce s loginmi, e-mailmi alebo telami | ✅ 0 |
| P02 súbory so vzorom GitHub tokenu | ✅ 0 |
| P03 kľúče `login` / `email` / `body` v surových dátach | ✅ 0 |
| P05 reťazce podobné e-mailu v spracovaných a surových dátach | ✅ 0, **po zamaskovaní 1 e-mailu** v názve golang/go #69003 (nájdené záverečnou kontrolou 2026-11-13; zberač ich odvtedy maskuje sám) |
| P04 uložené loginy botov, ktoré nepovoľujú aktuálne pravidlá | ✅ 0 (36 rôznych povolených loginov botov v udalostiach a medzi autormi a uzatváračmi, napríklad `github-actions[bot]`, `elasticsearchmachine`, `keycloak-github-bot[bot]`, `gopherbot`, `rustbot`) |
| hodnota tokenu v ktoromkoľvek súbore projektu (okrem `.venv`/`.git`) a v `~/.ilc2` | ✅ nenájdená (overenie porovnaním s hodnotou z prostredia, bez jej vypísania) |
| telá issues a komentárov | neukladajú sa (iba `body_present` a dĺžka) |

## 7. Integrita CSV súborov (`data/processed/full/`)

| Súbor | Riadky | Primárny kľúč unikátny |
|---|---:|---|
| repositories_v2.csv | 31 | `repository_id` ✅ |
| issue_frame_v2.csv | 49 268 | (`repository_id`, `number`) ✅ |
| issues_v2.csv | 5 682 | (`repository_id`, `number`) ✅ |
| issue_labels_v2.csv | 10 156 | — (long formát) |
| events_v2.csv | 72 472 | (`repository_id`, `number`, `seq`) ✅ |
| collection_runs_v2.csv | 3 | `run_id` ✅ |

`CHECKSUMS.sha256` v priečinku zodpovedá súborom (overené `sha256sum -c`). Pôvodne mal súbor konce riadkov CRLF, takže `sha256sum -c` zlyhal; zápis bol opravený na LF a súčty vygenerované znova (COLLECTION_LOG 2026-11-13). Všetky súbory sa dajú načítať pomocou pandas a počty sedia s `summary.json`.

## 8. Záverečné overenie (2026-11-13)

Výsledky záverečných kontrol sú zapísané v sekcii 7 súboru FULL_COLLECTION_RESULTS.md.
