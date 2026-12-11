# EXTENSION ROADMAP: Issue Lifecycle Complexity 2.0

Dátum: 2026-11-12. Súhrnný dokument fázy auditu a plánovania. Podrobnosti sú v jednotlivých plánoch, na ktoré odkazujú sekcie.

## 1. Čo máme z pôvodného výskumu

- **Overený, reprodukovateľný dataset:** 681 uzavretých issues, 4 257 udalostí, 7 repozitárov. Všetky publikované hodnoty som zopakoval z CSV (PROJECT_AUDIT §3).
- **Funkčný pipeline:** normalizácia udalostí, rekonštrukcia vzorov, metriky komplexity, KW/Dunn/Holm, stratifikované permutačné testy a citlivostné analýzy RQ1/RQ2/RQ3. Funkcie sa dajú importovať.
- **Hotové validačné podklady:** pravidlá R1–R7, stratifikovaná vzorka a pracovný hárok pre manuálnu klasifikáciu (nevyplnený).
- **Článok** (9 strán, 19 zdrojov) a **prezentácia** (10 snímok, SK/EN). Nemenia sa.
- **Záloha** celého projektu overená cez SHA-256 a inventár 87 pôvodných súborov.

## 2. Čo chceme zlepšiť

| Problém v1 | Cieľ v2 | Plán |
|---|---|---|
| vzorka podmienená uzavretím, rôzne okná (L1, L2) | kohorta 2024 so všetkými stavmi, cenzorovanie | STATISTICAL_ANALYSIS_PLAN §3 |
| 6/7 Python, 7 repozitárov | 24 nových repozitárov v 6 jazykoch + 7 pôvodných | REPOSITORY_SELECTION |
| 83,1 % Unknown, chýba validácia | hierarchia H1–H7, oddelené ambiguous/missing, manuálna validácia | CLASSIFICATION_PLAN |
| chýba dôvod uzavretia | `state_reason` + doplnkové príznaky | CLOSURE_REASONS_PLAN |
| smer RQ3 nejasný (expozícia) | landmark analýza 24/48 h | EARLY_ACTIVITY_ANALYSIS_PLAN |
| repozitár ako confounder | profily repozitárov, meta-analýza, stratifikácia | REPOSITORY_COMPARISON_PLAN |
| zber nereprodukovateľný, dáta neverejné | surový JSON, čas zberu, SHA-256, pseudonymizácia, licencia | REPRODUCIBILITY_PLAN |

## 3. Aké nové dáta potrebujeme

Pre každé vybrané issue (kohorta: vytvorené 2024-01-01 až 2024-12-31, všetky stavy, max. 200 na repozitár, náhodný výber so seedom):

- **Issue:** number, created_at, closed_at, state, **state_reason**, **type** (natívny), labels (aktuálne), title, **body** (iba lokálne, nezverejňuje sa), comments, **author_association**, **user.id → hash**, **user.type**, locked, active_lock_reason, milestone, assignees (počet), `collected_at`.
- **Timeline (stránkovaná):** event, created_at, **actor.id → hash**, **actor.type**, label.name, **commit_id** (pri closed), **state_reason** (ak je v udalosti), **author_association** (pri komentároch, ak je), issue_type (pri issue_type_*).
- **Repozitár:** metadáta z času zberu, zoznam labelov.
- **Backfill v1 (voliteľné):** `state_reason` + `type` + `user.type` pre pôvodných 681 issues, v samostatnom súbore.

**Odhad objemu:** skupina B je 24 repozitárov × ≤ 200 issues = **4 794 issues** (vzorka B zo sondy). K tomu prípadný backfill 681 pôvodných issues (iba issue objekt, 681 požiadaviek) a prípadný nový zber 3 spôsobilých repozitárov skupiny A (≈ 600 issues, A-6).
Požiadavky: zoznam kohorty cez Search API po mesiacoch (veľké repozitáre majú až 5 000 issues za rok, teda ≈ 450/mesiac, čo je pod limitom 1 000 na dopyt; spolu ≈ 300–600 dopytov pri 30 req/min, teda 10–20 min) a timeline ≈ 5 000–6 500 požiadaviek (≈ 1,5–2 h pri 1 req/s). Spolu **≈ 2–3 hodiny čistého zberu s tokenom.** Bez tokenu je zber prakticky nerealizovateľný (60 req/h core).

## 4. Aké skripty treba vytvoriť (všetky v `extension_v2/src/`)

| Skript | Účel | Znovu použije |
|---|---|---|
| `config.py` | kohorta, seed, repozitáre, cesty, kontrola, že sa zapisuje iba do `extension_v2/` | — |
| `guard_originals.py` | overenie SHA-256 pôvodných súborov (volá sa na konci každého skriptu) | inventár |
| `collect_issues_v2.py` | výber kohorty (Search API po mesiacoch), náhodný výber, uloženie surového JSON | rate-limit logika z `collect_events.py` |
| `collect_timelines_v2.py` | timeline so stránkovaním, priebežné ukladanie, pokračovanie po prerušení | `collect_events.py` |
| `pseudonymize.py` | HMAC hash ID účtov, oddelenie botov | — |
| `build_dataset_v2.py` | processed CSV, normalizácia (oprava N3 iba v novom module), vzory, metriky, v1-kompatibilný režim | `build_patterns.normalize_event_type`, množiny udalostí |
| `verify_v1_compatibility.py` | test: nový pipeline na pôvodných `data/*.csv` musí dať identický `issue_patterns.csv` (iba čítanie) | — |
| `classify_v2.py` + `build_classification_review_v2.py` | hierarchia H1–H7, hárok | `classify_issues`, `validate_issue_types`, `build_manual_review_workbook` |
| `early_activity.py` | metriky okien 24/48 h, risk sety, cenzorované časy | — |
| `analyze_rq1_v2.py` … `analyze_rq5_v2.py` | analýzy podľa SAP | `analyze_data`, `analyze_rq1_sensitivity`, `analyze_rq3_sensitivity` |
| `repository_profiles.py` | profily a forest ploty | — |
| `verify_outputs.py` | kontrolné súčty a hodnoty pre článok | princíp `dataset_statistics.py` |

Už vytvorené: `probe_repositories.py` (sonda realizovateľnosti, výstupy v `data/feasibility/`).

## 5. Aké nové analýzy vykonáme

1. Replikácia RQ1–RQ3 na novej vzorke a porovnanie so skupinou A.
2. RQ1: vzory per repozitár, stabilita top-k a citlivosť na poradie zhodných timestampov.
3. RQ2: hierarchická klasifikácia, validačné metriky (po manuálnej referencii), GEE/NB model s expozíciou a varianta bez labelových udalostí.
4. RQ3: časovo premenný Cox model a meta-analýza per-repozitár ρ.
5. **RQ4:** landmark Cox model (24/48 h) a KM krivky, iba ľudskí aktéri vs. všetci.
6. **RQ5:** dôvody uzavretia, competing risks a vzory podľa dôvodu.
7. Heterogenita: forest ploty, meta-regresia (jazyk, veľkosť, label usage).

## 6. Riziká

| Riziko | Pravdepodobnosť | Dopad | Zmiernenie |
|---|---|---|---|
| prepísanie pôvodných súborov | stredná | vysoký | `guard_originals.py`, zápis iba do `extension_v2/`, záloha |
| rate limit alebo ban | nízka (pri dodržaní) | vysoký | sekvenčne, ≥ 0,75 s, rešpektovať hlavičky, token |
| výpadok siete počas zberu | **už sa stal počas sondy** (DNS) | stredný | priebežné ukladanie a pokračovanie po prerušení (sonda už opravená) |
| boti skresľujú skorú aktivitu | vysoká | stredný | `actor.type`, verzia iba s ľuďmi |
| nízke pokrytie `state_reason` | **nízka** (sonda: 100 % vo všetkých repozitároch) | stredný | prah 80 %, kategória unknown |
| `state_reason` odráža konvenciu repozitára (fmt 0 %, angular 57 % `not_planned`) | **istá** | stredný | stratifikácia podľa repozitára, repozitáre s < 5 % `not_planned` iba opísať (A-CR4) |
| premenovanie repozitárov (react, junit už nastalo) | stredná | nízky | identifikácia podľa `repository.id` |
| manuálna validácia sa nevykoná | stredná | vysoký pre RQ2 | RQ2 iba opisne |
| jazykový efekt nadinterpretovaný | vysoká | stredný | jazyk iba ako prierezová, exploračná dimenzia |
| rozsah prerastie kapacitu článku | vysoká | vysoký | 5 RQ, nie 6; jasné poradie priorít |
| zmena GitHub API alebo dokumentácie počas projektu | nízka | stredný | verzia API `2022-11-28` v hlavičke, surový JSON |
| AUP: open access podmienka | istá (text) | stredný | preprint, rozhodnutie A-R1 |

## 7. Odhad náročnosti

Odhad pre jedného autora, ktorý pozná pôvodný kód.

| Krok | Náročnosť | Odhad |
|---|---|---|
| Schválenie rozhodnutí, finalizácia kritérií a SAP | nízka | 0,5–1 deň |
| Zberač v2 + pilot na 2 repozitároch | stredná | 2–3 dni |
| Plný zber (beh) + kontrola kvality | nízka (čakanie) | 0,5 dňa práce, 3 h behu |
| Build datasetu, v1-kompatibilita, pseudonymizácia | stredná | 2 dni |
| Mapovanie labelov per repozitár (31 repozitárov) | stredná, manuálna | 1–1,5 dňa |
| Klasifikácia v2 + hárok | stredná | 1–2 dni |
| **Manuálna validácia (300 issues)** | vysoká, manuálna | 10–15 h na hodnotiteľa |
| Early activity + landmark modely | vysoká | 3–4 dni |
| Dôvody uzavretia + competing risks | stredná | 2 dni |
| Profily a porovnanie repozitárov | stredná | 2 dni |
| Replikácia RQ1–RQ3 | nízka až stredná | 1–2 dni |
| Dokumentácia reprodukovateľnosti, dátový slovník, kontrola zverejnenia | stredná | 1–2 dni |
| **Spolu (bez písania článku)** | | **≈ 4–5 týždňov** pri čiastočnom úväzku |

## 8. Odporúčané poradie implementácie

1. **Rozhodnutia autora** (sekcia 9). Najdôležitejšie sú A-1 (kohorta), A-2 (vzorka) a A-5 (token).
2. Zmraziť SAP a mapovanie labelov **pred** pohľadom na metriky.
3. `config.py` + `guard_originals.py` + `verify_v1_compatibility.py`. Najskôr zabezpečiť, že nový pipeline reprodukuje v1.
4. Zberač v2 → **pilot na 2 repozitároch** (napr. jeden malý, napr. fmtlib/fmt, a jeden automatizovaný, napr. rust-lang/rust). Overiť polia (`state_reason` v timeline, `author_association` v komentároch, `closed_by` v liste) a odhad času.
5. Plný zber → kontrola kvality → zmrazenie `data/raw` + SHA-256.
6. Build datasetu → klasifikácia → hárok pre manuálnu validáciu (paralelne s krokmi 7–8).
7. RQ4 (najväčší prínos) → RQ5 → replikácia RQ1–RQ3 → porovnanie repozitárov.
8. Reprodukovateľnosť a kontrola pred zverejnením.
9. Až potom písanie nového článku (mimo tejto fázy).

## 9. Rozhodnutia, ktoré musí schváliť autor

| ID | Rozhodnutie | Odporúčanie |
|---|---|---|
| **A-1** | Kohortové okno vytvorenia issues | 2024-01-01 až 2024-12-31 (sledovanie ≥ 22 mesiacov, `state_reason` už plne zavedený) |
| **A-2** | Max. issues na repozitár a výber | 200, náhodný výber zo všetkých stavov, seed v `config.py` |
| **A-3** | Zoznam repozitárov a pravidlo výberu | možnosť A (náhodný výber z celého rámca, s tokenom); záložne vzorka B (24 repozitárov, REPOSITORY_SELECTION §5.2) |
| **A-3b** | Kritériá v2: pravidlo „najviac 1 repozitár na organizáciu“ | áno, zapísať pred zberom |
| **A-4** | Zahrnúť otvorené issues (cenzorovanie) | **áno** |
| **A-5** | Vytvoriť fine-grained PAT (bez oprávnení, expirácia 30 dní) | áno, nutné |
| A-6 | Pôvodné repozitáre aj v novom protokole (prekryv) | **iba pydantic, pytest a react/react.** Sonda ukázala, že httpx, flask, requests a pluggy majú v roku 2024 iba 9–131 issues (K4). Pre všetkých 681 pôvodných issues navrhujem iba backfill `state_reason`. A-RC3 |
| A-7 | Finálna sada RQ | RQ1–RQ3 + RQ4 (skorá aktivita) + RQ5 (dôvody uzavretia); RESEARCH_QUESTIONS |
| A-8 | Manuálna validácia klasifikácie (≈ 300 issues) a druhý hodnotiteľ | áno, inak RQ2 iba opisne; A-C2, A-C3 |
| A-9 | Zlúčenie Feature + Enhancement | áno; A-C1 |
| A-10 | Textový model (TF-IDF + LR) / LLM | model áno ako citlivostný variant, LLM nie; A-C4 |
| A-11 | Prah pokrytia `state_reason`; zaobchádzanie s repozitármi s < 5 % `not_planned` | 80 % (A-CR1); iba opísať (A-CR4) |
| A-11b | RQ2 inferenčne iba v repozitároch s pokrytím typov ≥ 50 % | áno; A-C5 |
| A-12 | Backfill `state_reason` pre pôvodných 681 issues | áno, v samostatnom súbore; A-CR2 |
| A-13 | Iba Python alebo aj R (GLMM, frailty) | iba Python; A-S1 |
| A-14 | Jazyk: 6 úrovní, alebo zjednodušenie | 6 úrovní opisne, v modeloch najviac 2–3 moderátory; A-RC1 |
| A-15 | Licencia, open access, miesto zverejnenia | MIT + CC BY 4.0, preprint, Zenodo; A-R1 až A-R4 |

## 10. Odporúčanie

**Je rozšírenie realistické?** Áno. Najťažšie časti (pipeline, štatistika, validačné podklady) už existujú a dajú sa importovať. Zber je s tokenom otázkou niekoľkých hodín. Úzkym hrdlom nie je technika, ale **manuálna práca** (mapovanie labelov a validácia klasifikácie) a **disciplína v dizajne** (kohorta, cenzorovanie, žiadna budúca informácia v prediktoroch).

**Je cieľ 20–30 repozitárov primeraný?** Áno, **24 nových + 7 pôvodných = 31** je primerané. Prvýkrát to umožní modely so zohľadnením repozitára (pri 7 klastroch to nešlo) a meta-analýzu heterogenity. Pre samostatnú inferenciu o *jazykoch* to však **nestačí** (4 repozitáre na jazyk). Preto odporúčam jazyk iba ako prierezovú, exploračnú dimenziu. Viac repozitárov (30+ nových) by zvýšilo manuálnu prácu na mapovaní labelov úmerne, ale analytickú silu pre jazyky iba mierne.

**Najväčší vedecký potenciál:** **RQ4 (skorá aktivita, landmark)**, pretože priamo rieši hlavnú interpretačnú slabinu pôvodnej RQ3. Hneď za ňou nasleduje **RQ5 (dôvody uzavretia)**, ktorá rozlíši doteraz nerozlíšiteľné krátke vzory (CREATE→CLOSE: vyriešené, zamietnuté, alebo duplikát?).

**Čo z pôvodného výskumu zachovať:** znenie RQ1–RQ3; definície metrík komplexity a reprezentácie vzorov (kvôli porovnateľnosti, s v1-kompatibilným režimom); label-based klasifikáciu V0 ako baseline; citlivostné analýzy (transformácie vzorov, stratifikované permutačné testy, leave-one-repo-out); princíp „každé číslo má zdroj“; pôvodný dataset ako skupinu A; všetky pôvodné súbory nezmenené.

**Čo vyriešiť ako prvé:**
1. **Dizajn vzorky:** kohorta + všetky stavy + cenzorovanie (A-1, A-2, A-4). Bez toho zdedia RQ3 aj RQ4 skreslenie pôvodnej vzorky.
2. **Pravidlo proti úniku budúcej informácie** pre RQ4 (labely a typ iba do landmarku).
3. **Boti** (`actor.type`) v metrikách skorej aktivity.
4. **Zmrazenie kritérií, SAP a mapovania labelov pred analýzou.**
5. **Rozhodnutie o manuálnej validácii,** ktoré určuje, či RQ2 môže byť inferenčná.
