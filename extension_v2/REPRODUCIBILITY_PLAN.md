# REPRODUCIBILITY PLAN: reprodukovateľnosť a verejné dáta

Stav: **návrh. Nič sa nezverejnilo.** Pôvodný projekt je v súkromnom GitLabe TUKE a článok uvádza „available upon reasonable request“.

## 1. Čo pôvodný projekt robí dobre (prebrať)
- Presné verzie závislostí (`requirements.txt`), README s poradím skriptov a tabuľkou rizika prepísania.
- Deterministické skripty, fixné seedy a overenie, že reprodukcia vytvorí bajtovo identické súbory.
- `dataset_statistics.py` porovnáva každé číslo s hodnotou v článku.

## 2. Čo chýba (doplniť v v2)
| Chýba | Riešenie v v2 |
|---|---|
| čas zberu | každý riadok surových dát má `collected_at` (UTC). Manifest zberu obsahuje začiatok a koniec behu. |
| surové odpovede API | `data/raw/` ako JSON Lines (gzip) po repozitároch, nemenné po zbere |
| kontrolné súčty | `data/CHECKSUMS.sha256` pre všetky súbory v `data/raw` a `data/processed` |
| kritériá výberu | `docs/selection_criteria_v1.md` (zmrazené 2026-11-12 pred sondou) |
| log požiadaviek | `data/raw/request_log.jsonl`: endpoint, parametre, status, `x-ratelimit-remaining`, čas. **Bez hlavičky Authorization.** |
| licencia | rozhodnutie autora (sekcia 6) |
| dátový slovník | `DATA_DICTIONARY.md` |

## 3. Navrhovaná štruktúra

```text
extension_v2/
├── README.md                    účel, rýchly štart, poradie spúšťania (EN, pre verejnosť)
├── REPRODUCIBILITY.md           presný postup, verzie, čas zberu, známe limity
├── DATA_DICTIONARY.md           každý stĺpec každého CSV: typ, jednotka, zdroj (API pole), odvodenie
├── requirements.txt             presné verzie (pandas 3.1.0, scipy 1.18.1, … + lifelines, statsmodels)
├── CITATION.cff                 (voliteľne)
├── LICENSE / LICENSE-DATA       kód: napr. MIT; dáta: napr. CC BY 4.0 (rozhodnutie autora)
├── data/
│   ├── raw/                     surové JSONL.gz, request_log.jsonl, collection_manifest.json
│   ├── processed/               issues_v2.csv, events_v2.csv, issue_patterns_v2.csv, issue_types_v2.csv
│   ├── feasibility/             výsledky sondy (už existuje)
│   └── CHECKSUMS.sha256
├── src/
│   ├── config.py                kohorta, seed, zoznam repozitárov, cesty (iba pod extension_v2/)
│   ├── collect_issues_v2.py     kohortový zber (state=all), stránkovanie, surový JSON
│   ├── collect_timelines_v2.py  timeline so stránkovaním
│   ├── pseudonymize.py          hashovanie ID účtov
│   ├── build_dataset_v2.py      normalizácia (import z ../src/build_patterns.py + rozšírenia)
│   ├── classify_v2.py
│   ├── early_activity.py
│   ├── analyze_*.py
│   └── verify_outputs.py        kontrola súčtov a hodnôt v článku
├── results/                     výsledkové CSV
├── figures/
└── docs/                        plány, SAP, zmrazené kritériá, mapovanie labelov, odchýlky
```

**Ochrana pôvodných dát:** `config.py` povolí zápis iba do `extension_v2/`. Každý skript na konci overí `sha256sum -c docs/original_file_inventory_2026-11-12.sha256` a pri zmene akéhokoľvek pôvodného súboru skončí chybou.

## 4. Postup spustenia (cieľový stav)

```powershell
py -3.13 -m venv .venv-v2
.\.venv-v2\Scripts\python.exe -m pip install -r extension_v2\requirements.txt
$env:GITHUB_TOKEN = "<token>"          # iba v relácii terminálu, nikdy v súbore
.\.venv-v2\Scripts\python.exe extension_v2\src\collect_issues_v2.py     # cca 1 h
.\.venv-v2\Scripts\python.exe extension_v2\src\collect_timelines_v2.py  # cca 1,5–2 h
Remove-Item Env:GITHUB_TOKEN
.\.venv-v2\Scripts\python.exe extension_v2\src\build_dataset_v2.py
...                                                                     # analýzy, bez tokenu
.\.venv-v2\Scripts\python.exe extension_v2\src\verify_outputs.py
```

Analýzy sa dajú reprodukovať **bez tokenu a bez siete** zo zverejnených súborov `data/processed`. Zber sa presne zopakovať nedá (živé API), dá sa však zopakovať protokol.

## 5. GitHub API: limity a podmienky (overené v dokumentácii 2026-11-12)

| Fakt | Hodnota | Zdroj |
|---|---|---|
| Primárny limit bez tokenu | 60 req/h | docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api |
| Primárny limit s PAT | 5 000 req/h | tamže |
| Sekundárne limity | max. 100 súbežných požiadaviek; 900 bodov/min pre REST (GET = 1 bod) | tamže |
| Pri 403/429 | čakať podľa `retry-after`; ak `x-ratelimit-remaining = 0`, čakať do `x-ratelimit-reset`; inak aspoň 1 min, potom exponenciálny backoff. „Continuing to make requests while you are rate limited may result in the banning of your integration.“ | tamže |
| Search API | 30 req/min s tokenom, 10 req/min bez tokenu; **max. 1 000 výsledkov na dopyt** | docs.github.com/en/rest/search/search |
| Timeline | `per_page` max. 100, stránkovanie cez `Link` | docs.github.com/en/rest/issues/timeline |
| `since` v `/issues` | filtruje podľa **poslednej aktualizácie**, nie vytvorenia | docs.github.com/en/rest/issues/issues |

**Plán zberu:** sekvenčne, bez paralelizmu, ≥ 0,75 s medzi požiadavkami, priebežné ukladanie s možnosťou pokračovať po prerušení. Odhad počtu požiadaviek je v EXTENSION_ROADMAP.md (cca 7 000–9 000 pri 30 repozitároch × 200 issues), teda cca 2–3 h s tokenom.

**Acceptable Use Policies, sekcia 7** (citácia z docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies):
- „Researchers may use public, non-personal information from the Service for research purposes, only if any publications resulting from that research are open access.“
- „Scraping does not refer to the collection of information through our API.“
- „Your use of information from the Service must comply with the GitHub Privacy Statement.“

**Dôsledok, ktorý musí autor zvážiť (A-R1):** podľa AUP je výskumné použitie viazané na **open access publikáciu**. Ak článok vyjde v uzavretom zborníku, treba zverejniť preprint (napr. arXiv) alebo zvoliť open-access venue. Netvrdím, že ide o právnu interpretáciu. Je to text podmienok, ktorý treba vziať do úvahy, prípadne konzultovať so školiteľom.

## 6. Osobné údaje a citlivé informácie

| Údaj | Riziko | Opatrenie |
|---|---|---|
| GitHub loginy (`actor`, autor issue) | osobný údaj (GDPR: identifikovateľná osoba) | **pseudonymizácia:** `actor_id_hash = HMAC-SHA256(secret_salt, user.id)`. Salt sa uloží mimo repozitára a nezverejní sa. Zverejní sa iba hash a `actor_type` (User/Bot/Organization). Loginy botov (`*[bot]`) možno ponechať v čitateľnej podobe, pretože nejde o osoby. |
| Telo issue a komentárov | mená, e-maily, logy, tokeny, interné URL v stack traces | **Telo sa nezverejňuje.** Na klasifikáciu sa spracuje lokálne a zverejnia sa iba odvodené príznaky (typ, prítomnosť šablóny). Komentáre sa nesťahujú, stačia udalosti. |
| Názvy issues | výnimočne citlivé | zverejniť iba ID issue + URL; názov sa dá dohľadať cez API |
| Tajomstvá v textoch | tokeny, kľúče v logoch | pred akýmkoľvek zverejnením textu spustiť skener (napr. `detect-secrets` alebo `gitleaks`) |
| **GitHub token** | kompromitácia účtu | iba premenná prostredia v relácii terminálu. Nikdy v CSV, skriptoch, logoch, notebookoch ani v `.env` v repozitári. `.gitignore` obsahuje `.env*`. Request log ukladá iba neautorizačné hlavičky. Pred zverejnením spustiť `gitleaks detect`. |
| Pôvodný `events.csv` | obsahuje loginy | pred prípadným zverejnením pôvodných dát ich pseudonymizovať rovnakým postupom |

Fine-grained PAT stačí **bez akýchkoľvek oprávnení** (iba čítanie verejných repozitárov), s expiráciou 30 dní.

## 7. Kontrola pred zverejnením (checklist, zatiaľ nevykonávať)

- [ ] Rozhodnutie o licencii kódu a dát (A-R2)
- [ ] Súlad s AUP sekcia 7 (open access, A-R1)
- [ ] Pseudonymizácia: v `data/processed` nie je ani jeden login človeka (automatický test)
- [ ] `gitleaks detect` bez nálezov
- [ ] Žiadne telá issues ani komentárov v zverejňovaných súboroch
- [ ] `CHECKSUMS.sha256` sedí
- [ ] Čistá reprodukcia v novom prostredí: `verify_outputs.py` prejde
- [ ] Súhlas školiteľa alebo fakulty s miestom zverejnenia (GitHub, Zenodo s DOI)
- [ ] Odporúčanie: archivovať na Zenodo (DOI) a v článku citovať DOI

## 8. Rozhodnutia pre autora
- **A-R1:** spôsob open access (preprint alebo venue).
- **A-R2:** licencia (návrh: MIT pre kód, CC BY 4.0 pre pseudonymizované dáta).
- **A-R3:** miesto zverejnenia (GitHub + Zenodo, alebo iba fakultný GitLab).
- **A-R4:** zverejniť aj pôvodný dataset v1 (po pseudonymizácii)?

## 9. Stav implementácie (aktualizované 2026-11-12, fáza 3)

| Plán (sekcie 2–6) | Stav | Kde |
|---|---|---|
| čas zberu pri každom zázname | ✅ `collected_at` pri repozitári, issue (čas stránky vyhľadávania) a timeline; manifest behu so začiatkom a koncom | `data/raw/<dataset>/runs/*.json` |
| surové odpovede API | ✅ **minimalizované** surové JSONL (whitelist polí, pseudonymizácia), nemenné po zbere. Úplné odpovede sa zámerne neukladajú (súkromie). | `data/raw/<dataset>/` |
| log požiadaviek bez tokenu | ✅ URL, parametre, status, hlavičky rate limitu, čas, pokus; token sa nikdy nezapisuje (redakcia + test) | `data/raw/<dataset>/request_log/*.jsonl` |
| kontrolné súčty | ✅ `data/processed/<dataset>/CHECKSUMS.sha256`; SHA-256 rámca a čísel rámca pri vzorke; SHA-256 súborov pred a po redakcii | |
| kritériá výberu | ✅ v1 (pred sondou) a v2 (R-ORG, schválené pred pilotom) | `docs/selection_criteria_v*.md` |
| reprodukovateľný výber | ✅ `random.Random("20261112:<repository_id>")`, uložený rámec | `data/raw/<dataset>/samples/` |
| pseudonymizácia | ✅ HMAC-SHA256 ID účtu, kľúč mimo projektu (`~/.ilc2/pseudonym_key.txt`); v manifeste iba odtlačok kľúča | `src/v2_common.py` |
| ochrana pôvodného projektu | ✅ zápis iba do `extension_v2/`; SHA-256 kontrola 87 súborov na začiatku a na konci každého skriptu | |
| dátový slovník | ✅ | `docs/DATA_DICTIONARY.md` |
| postup spustenia | ✅ | `docs/COLLECTOR_USAGE.md` |
| testy | ✅ offline testy proti mock API (5 testov) | `tests/test_collector_mock.py` |
| `requirements.txt` pre v2 | ⏳ v2 používa iba balíky pôvodného `.venv` (requests 2.34.2, pandas 3.1.0, Python 3.13.7). Samostatný súbor vznikne, keď pribudnú analytické knižnice (lifelines, statsmodels). | |
| licencia, zverejnenie, open access | ⏳ rozhodnutia A-R1 až A-R4 sú otvorené; nič sa nezverejnilo | |

**Obmedzenia reprodukovateľnosti zberu (doplnené po pilote):**
- Search index a živé dáta sa menia, takže opakovaný zber dá iný stav issues (napríklad uzavretia po prvom zbere). Rámec (čísla issues z roku 2024) by mal byť stabilný, okrem zmazaných a presunutých issues.
- Snímka issue pochádza z času stránky vyhľadávania. Timeline sa sťahuje neskôr (minúty až hodiny), takže pri aktívnych issues môžu nastať drobné nezhody. Kontrolujú ich checky T12 a I14.
- Kľúč pseudonymizácie je nutný na prepojenie hashov medzi behmi. Pri jeho strate nové behy dostanú iné hashe.
