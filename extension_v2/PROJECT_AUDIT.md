# PROJECT AUDIT: Issue Lifecycle Complexity in Open-Source GitHub Projects

Dátum auditu: 2026-11-12. Audit robil Claude Code na požiadanie autora (Samuel Bechera).
Rozsah: celý projekt v `ess-article-samuel-bechera/` okrem `.venv/`. Nijaký pôvodný súbor sa nezmenil.

Všetky čísla v tomto dokumente som overil priamo v dátach, a to skriptami len na čítanie v scratchpade, alebo v zdrojových súboroch.
Kde niečo overiť nebolo možné, výslovne to uvádzam.

---

## 0. Zhrnutie v piatich bodoch

1. **Pôvodný výskum je reprodukovateľný a výsledky sedia s dátami.** Každú východiskovú hodnotu zo zadania (681 / 4 257 / 7 / 269 / 126 / 102 / 33,5 % / 115 / 566 / ρ = 0,495) som zopakoval z CSV súborov.
2. **Najväčším metodologickým problémom pre rozšírenie je dizajn vzorky, nie jej veľkosť.** Zber stiahol *posledných ~500 vytvorených položiek, ktoré boli v čase zberu uzavreté*. Vzorka je preto podmienená výsledkom (uzavretím) a systematicky v nej chýbajú dlho žijúce issues. Okná vytvárania sa medzi repozitármi líšia z 97 na 2 555 dní. Pri RQ3 aj pri plánovanej RQ4 to treba vyriešiť **kohortovým dizajnom s cenzorovaním**.
3. **Analýza prvých 24/48 h nad pôvodnými dátami takmer nemá zmysel.** 56,2 % issues sa uzavrelo do 24 h a 62,6 % do 48 h (psf/requests: 86 % / 90 %). Pri týchto issues je „skorá aktivita“ celým životným cyklom. Pre RQ4 sú potrebné nové dáta a landmark dizajn.
4. **Zber nezachytil dôvod uzavretia (`state_reason`), telo issue ani natívny GitHub issue type.** `collect_data.py` síce `type` načíta, ale `classify_issues.py` stĺpec `issue_type` prepíše. Ak bol natívny typ vyplnený, informácia sa stratila.
5. **Našiel som 6 menších nezrovnalostí** (sekcia 7, N1–N6), vrátane toho, že `facebook/react` bolo medzičasom premenované na `react/react`. Ani jedna nemení publikované závery. Zdokumentoval som ich, ale neopravoval.

---

## 1. Stav repozitára a záloha

| Položka | Stav |
|---|---|
| Git vetva | `main`, aktuálna s `origin/main` |
| HEAD | `f3e49bf` („final“) |
| Necommitnuté zmeny pred auditom | **žiadne** (`working tree clean`) |
| Remote | `git.kpi.fei.tuke.sk/.../ess-article-samuel-bechera.git` (súkromný GitLab TUKE) |
| Sledované súbory | 87 (`git ls-files`); `.venv/` nie je verziovaný |
| Záloha | `C:\Users\samob\Desktop\ESS\ess-article-samuel-bechera_BACKUP_2026-11-12` je úplná kópia vrátane `.git/` a `.venv/` (11 372 súborov). **Integrita overená:** SHA-256 všetkých 11 372 súborov je zhodný so zdrojom. |
| Inventár pôvodných súborov | [docs/original_file_inventory_2026-11-12.sha256](docs/original_file_inventory_2026-11-12.sha256) obsahuje 87 súborov so SHA-256 a slúži na neskoršiu kontrolu, že sa pôvodné súbory nezmenili (`sha256sum -c`). |
| Git operácie počas auditu | žiadny commit, staging, push ani reset |

Kontrola po audite: `git status --short` ukazuje iba `?? extension_v2/`.

---

## 2. Štruktúra projektu

```text
.
├── README.md                 dôkladná dokumentácia reprodukcie (anglicky)
├── requirements.txt          6 priamych závislostí s presnými verziami
├── research-plan.md          pôvodný plán výskumu
├── 7.tyzden.md               týždenný progres (SK)
├── téma+otázky.docx          téma a RQ
├── build_patterns_backup.py  stará verzia; README: nespúšťať
├── data/                     38 súborov: vstupy, odvodené dáta, výsledky, figures/
├── docs/                     3 validačné dokumenty (RQ1/RQ2, manuálna klasifikácia)
├── paper/                    main.tex (1 035 riadkov), main.pdf (9 strán), IEEEtran.cls, build artefakty
├── presentation/             2× .pptx (EN, SK, po 10 snímok), speaker_notes_sk.md
└── src/                      22 Python skriptov (5 618 riadkov)
```

Prostredie: Python 3.13.7 (`.venv`), pandas 3.1.0, numpy 2.5.4, scipy 1.18.1, matplotlib 3.11.2, requests 2.34.2, openpyxl 3.1.5. Overené spustením `.venv/Scripts/python.exe` a podľa `requirements.txt`.

---

## 3. Overenie východiskových hodnôt

| Tvrdenie (zadanie / článok) | Overená hodnota | Zdroj overenia |
|---|---|---|
| 681 uzavretých issues | 681, bez duplicít kľúča | `data/issues.csv` |
| 4 257 udalostí | 4 257 | `data/events.csv` |
| 7 repozitárov | 7 | `issues.csv` |
| 269 rôznych vzorov | 269 | `issue_patterns.csv` |
| CREATE→COMMENT→CLOSE 126 (18,5 %) | 126 | `issue_patterns.csv` |
| CREATE→CLOSE 102 (15,0 %) | 102 | `issue_patterns.csv` |
| Top-2 pokrytie 33,5 % | 33,48 % | výpočet |
| 115 klasifikovaných (16,9 %), 566 Unknown (83,1 %) | 115 / 566 | `issues.csv: issue_type` |
| Spearman ρ (event_count, lifetime) = 0,495 | 0,4954, p = 1,9·10⁻⁴³ | `scipy.stats.spearmanr` |
| ρ (distinct types, lifetime) = 0,311 | 0,3110 | výpočet |
| Súhrnná ρ v rámci repozitárov 0,424 | v `data/rq3_sensitivity_correlations.csv` (neprepočítaval som, výsledok produkuje deterministický skript) | — |
| 9 strán článku | 9 (`/Type /Page` v `main.pdf`) | PDF |
| 19 zdrojov | 19 `\bibitem` | `main.tex` |
| Prezentácia 10 snímok | 10 (SK aj EN) | `.pptx` |
| Tabuľka I: započítané udalosti 1 804 | súčet riadkov = 1 804 | `main.tex` |

**Záver:** pôvodné výsledky, dáta a článok sú vzájomne konzistentné.

---

## 4. Dátové súbory

### 4.1 Vstupy

| Súbor | Riadky | Stĺpce | Poznámka |
|---|---:|---|---|
| `issues.csv` | 681 | repository, issue_number, title, issue_type, created_at, closed_at, comments, labels | `labels` = **aktuálne** labely v čase zberu, nie labely pri vytvorení |
| `events.csv` | 4 257 | repository, issue_number, event_type, created_at, actor, label | obsahuje GitHub loginy (osobné údaje) |
| `issues_backup.csv` | 681 | — | bajtovo **identický** s `issues.csv` (overené cez `cmp`) |
| `issue_patterns_backup.csv` | 681 | — | bajtovo identický s `issue_patterns.csv` |

**Nezachytené polia** (dôležité pre rozšírenie): `state_reason`, `closed_by`, `body`, `author_association`, `user.type` (Bot), natívny `type`, `reactions`, `milestone`, `assignees`, `locked`/`active_lock_reason`, surové JSON odpovede API a čas zberu.

### 4.2 Rozsah dát podľa repozitára

| Repozitár | Issues | Udalosti | Vytvorené od | Vytvorené do | Medián životnosti (h) | Uzavreté < 24 h | Uzavreté < 48 h |
|---|---:|---:|---|---|---:|---:|---:|
| encode/httpx | 123 | 587 | 2023-05-17 | 2025-09-11 | 20,8 | 54,5 % | 62,6 % |
| facebook/react | 84 | 524 | 2026-06-08 | 2026-10-13 | 66,7 | 39,3 % | 45,2 % |
| pallets/flask | 145 | 841 | 2024-06-14 | 2026-10-15 | 1,5 | 72,4 % | 76,6 % |
| psf/requests | 93 | 498 | 2025-10-16 | 2026-10-08 | 1,6 | 86,0 % | 90,3 % |
| pydantic/pydantic | 82 | 499 | 2026-07-09 | 2026-10-15 | 19,9 | 54,9 % | 64,6 % |
| pytest-dev/pluggy | 79 | 697 | 2019-10-10 | 2026-10-08 | 284,3 | 30,4 % | 35,4 % |
| pytest-dev/pytest | 75 | 611 | 2026-05-13 | 2026-10-12 | 70,2 | 38,7 % | 46,7 % |
| **Spolu** | **681** | **4 257** | 2019-10-10 | 2026-10-15 | 12,2 | **56,2 %** | **62,6 %** |

Posledné uzavretie: 2026-10-15T10:23:59Z. Presný dátum zberu nebol zaznamenaný. Bol to najskôr 15. 10. 2026.

### 4.3 Typy udalostí (surové, všetkých 4 257)

commented 1 354 · closed 648 · referenced 567 · subscribed 376 · labeled 299 · mentioned 290 · locked 228 · renamed 87 · assigned 82 · converted_to_discussion 49 · unsubscribed 42 · user_blocked 41 · comment_deleted 36 · cross-referenced 33 · marked_as_duplicate 29 · unlabeled 28 · milestoned 28 · reopened 11 · project_v2_item_status_changed 6 · issue_type_added 5 · connected 5 · added_to_project_v2 3 · pinned 3 · unpinned 3 · unlocked 1 · transferred 1 · demilestoned 1 · unassigned 1.

Žiadna udalosť nemá prázdny `created_at` ani prázdneho `actor`. Udalosť `committed`, ktorá podľa dokumentácie nemá `created_at`, sa v dátach nevyskytuje.

### 4.4 Odvodené dáta a výsledky

Opísané v README, sekcia *Data files*: 33 výsledkových CSV, 4 grafy a 1 xlsx pracovný hárok bez manuálnych rozhodnutí. Všetky vznikajú deterministickými skriptmi.

---

## 5. Pipeline: ako pôvodný výskum funguje (overené v kóde)

### 5.1 Zber issues (`src/collect_data.py`)
- Endpoint `GET /repos/{r}/issues?state=closed&per_page=100`, **bez tokenu**, `MAX_PAGES = 5`.
- Bez parametra `sort` sa podľa dokumentácie API použije `sort=created`, `direction=desc`. Vzorka sú teda **najnovšie vytvorené položky, ktoré sú už uzavreté**.
- PR sa odfiltrujú cez kľúč `pull_request`. Počet issues na repozitár tak závisí od podielu PR medzi 500 položkami (75–145 issues).
- Zoznam obsahuje 10 repozitárov, ale dáta majú iba 7. django, fastapi a scikit-learn chýbajú a dôvod nebol zaznamenaný. Článok to uvádza.
- Do `issue_type` sa ukladá natívne pole `issue.type.name`. **Toto pole potom prepíše `classify_issues.py`** (pozri N1).

### 5.2 Zber udalostí (`src/collect_events.py`)
- `GET /repos/{r}/issues/{n}/timeline?per_page=100`, **iba prvá strana**. Najdlhšia uložená timeline má 80 záznamov, takže k orezaniu pravdepodobne nedošlo. `check_duplicate_events.py` už stránkuje.
- Rate limit sa rieši správne: rešpektuje `X-RateLimit-Reset` a `Retry-After`, pri 5xx používa exponenciálny backoff a medzi požiadavkami čaká 1 s.
- Ukladajú sa iba `event`, `created_at`, `actor.login` a `label.name`. Pri `closed` sa neukladá `commit_id` (uzavretie commitom/PR) ani `state_reason`.

### 5.3 Normalizácia a rekonštrukcia (`src/build_patterns.py`)
- Mapovanie surových názvov na normalizované (labeled→LABEL a podobne). Nezmapované názvy sa prevedú na `UPPER()`.
- `LIFECYCLE_EVENTS` sa počítajú do metrík. `AUXILIARY_EVENTS` (REFERENCE, CROSS_REFERENCE, MENTION, SUBSCRIBE, UNSUBSCRIBE, USER_BLOCKED, OTHER) zostávajú iba vo vzore. CLOSE sa nepočíta, REOPEN áno.
- **Rovnaké timestampy:** stabilné triedenie podľa `created_at`, čiže pri zhode rozhoduje poradie z API. 1 228 udalostí (28,8 %) zdieľa timestamp s inou udalosťou toho istého issue. Ide o 558 skupín v 362 issues. Podľa článku pri 161 issues (23,6 %) vzor závisí od tohto poradia.
- **Finálne uzavretie** = posledná udalosť `closed`. Ak chýba (47 issues, všetky prevedené na diskusiu), použije sa `closed_at`.
- **Udalosti po finálnom uzavretí sa vyraďujú.** Takých je 973.
- **Životnosť** = finálne uzavretie − `created_at`, v hodinách.
- **Otvorené issues** sa nezbierali vôbec, takže nie je čo cenzorovať.

### 5.4 Klasifikácia (`src/classify_issues.py`, `src/validate_issue_types.py`)
- 15 explicitných názvov labelov sa mapuje na 5 typov. Pri konflikte alebo bez zhody vzniká Unknown.
- Labely sa delia podľa čiarky, takže label obsahujúci čiarku by sa rozdelil. V dátach som taký prípad nenašiel, ide však o riziko pre nové repozitáre.
- Citlivostné varianty V0–V3 (label `type: docs`, prefixy v názve) sú výslovne experimentálne.
- Manuálny validačný hárok (60 issues, 4 strata, seed 20261109) **je pripravený, ale nevyplnený**. Podľa rozhodnutia projektu sa manuálna validácia nevykonala.

### 5.5 Boty (`src/dataset_statistics.py`)
- Heuristika podľa mena: login obsahuje `[bot]` alebo končí na `bot`. Zachytila 279 udalostí (6,6 %) od 9 účtov. `github-actions[bot]` má 249 z nich, z toho 141 je `locked` (automatické zamykanie po uzavretí).
- Botov nikto nefiltruje, iba sa reportujú. Pole `user.type == "Bot"` z API sa nezbieralo.

### 5.6 Štatistika
- RQ2: Kruskal–Wallis, ε², Holm (2 testy), Dunn + Holm.
- RQ3: Pearson, Spearman, KW naprieč 6 skupinami vzorov a Dunn. Citlivostná analýza: stratifikovaný CMH mean-score test s modifikovanými ridit skórami, permutačné p (10 000 permutácií, fixný seed), leave-one-repo-out, KW a Spearman v rámci repozitárov.
- RQ1: tri transformácie reprezentácie a doplnkový variant.

---

## 6. Čo môžeme znovu použiť

| Komponent | Použiteľnosť | Ako |
|---|---|---|
| `build_patterns.normalize_event_type` a definície množín udalostí | **vysoká** | import do nového pipeline. Kvôli porovnateľnosti nemeniť správanie, iba rozšíriť mapovanie v *novom* module (pozri N3). |
| Logika rekonštrukcie vzoru (CREATE … CLOSE, rez po finálnom uzavretí) | vysoká | prebrať ako „v1-kompatibilný režim“ a doplniť verziu, ktorá zahŕňa aj otvorené issues |
| `collect_events.py` (rate limit, retry, ukladanie priebežného stavu) | stredná | nový zberač musí stránkovať, ukladať surový JSON a nemôže písať do `data/` |
| `analyze_data.py` (KW, Dunn, Holm, ε²) | vysoká | import funkcií |
| `analyze_rq3_sensitivity.py` (stratifikovaný CMH, permutácie) | vysoká | pri 20–30 repozitároch je to stále užitočný robustný doplnok k zmiešaným modelom |
| `analyze_rq1_sensitivity.py` (transformácie vzorov) | vysoká | priamo |
| `validate_issue_types.py` (pravidlá R1–R7, stratifikovaný výber) | vysoká | základ hierarchickej klasifikácie v2 |
| `build_manual_review_workbook.py` | vysoká | vzor pre nový validačný hárok |
| `dataset_statistics.py` (porovnanie s hodnotami v článku) | stredná | princíp „každé číslo v článku má svoj zdrojový riadok“ prebrať |
| `collect_data.py` | **nízka** | dizajn vzorky (najnovšie uzavreté, 5 strán) nie je vhodný pre v2 |

Pôvodné skripty majú cesty pevne viazané na `data/`. Spúšťať ich so zmenenými vstupmi preto **nie je bezpečné**, pretože by prepísali pôvodné výsledky. Nový kód má funkcie *importovať*, nie spúšťať pôvodné skripty.

---

## 7. Zistené nezrovnalosti (zdokumentované, neopravené)

| ID | Nezrovnalosť | Dôkaz | Vplyv na pôvodné výsledky |
|---|---|---|---|
| **N1** | `collect_data.py` zapisuje natívny GitHub `type` do `issue_type` a `classify_issues.py` ho celý prepíše výsledkom mapovania labelov. Natívne typy sa tak nedajú spätne zistiť. 5 udalostí `issue_type_added` v pytest naznačuje, že aspoň niektoré issues natívny typ mali. | kód oboch skriptov; `issues.csv` = `issues_backup.csv` | Žiadny na publikované čísla. Článok RQ2 opisuje ako založenú na labeloch. Informácia sa však stratila. |
| **N2** | pallets/flask#5929: `closed_at` (09:36:23Z) je o **20 126 s (5,6 h)** skôr než jediná udalosť `closed` v timeline (15:11:49Z). V issue je aj `user_blocked`. Ďalšie dve odchýlky majú 7 s (flask#5851) a 47 s (requests#7274). | `issues.csv` vs `events.csv` | Životnosť sa počíta z timeline, takže pri #5929 je o 5,6 h dlhšia, než by bola podľa `closed_at`. Existuje `check_issue_5929.py`, článok to však neuvádza. Na závery zanedbateľné. |
| **N3** | Mapovanie v `build_patterns.py` vytvára `ADDED_TO_PROJECT_V2` a `PROJECT_V2_ITEM_STATUS_CHANGED`, zatiaľ čo `LIFECYCLE_EVENTS` očakáva `ADDED_TO_PROJECT` a `PROJECT_STATUS_CHANGED`. Tieto udalosti tak nepatria do žiadnej množiny. | overené importom funkcie | **Nulový.** Všetkých 9 takých udalostí je po finálnom uzavretí. V nových repozitároch (GitHub Projects v2) by sa to však prejavilo, preto to v2 musí riešiť explicitne. |
| **N4** | 3 issues majú 2 udalosti `closed`, ale žiadne `reopened`: flask#5851, requests#7274, pluggy#544. Znovuotvorenie teda chýba v timeline (napríklad zmazaný účet alebo iný mechanizmus). | `events.csv` | Podiel znovuotvorených issues je možno 14 namiesto 11 (2,1 % namiesto 1,6 %). Chvost vzorov je mierne iný. Závery to nemení. |
| **N5** | Pri 3 issues je pole `comments` vyššie než počet udalostí `commented` (pravdepodobne skryté alebo minimalizované komentáre). | `issues.csv` vs `events.csv` | Zanedbateľný. Indikuje však, že timeline nemusí obsahovať všetky komentáre. |
| **N6** | **`facebook/react` už pod týmto názvom neexistuje.** REST `GET /repos/facebook/react` vracia 2026-11-12 HTTP 301 na `repositories/10270250` s `full_name = "react/react"`. Search API starý názov nepozná (HTTP 422 „cannot be searched“). Pôvodné dáta, článok aj prezentácia používajú `facebook/react`. | sonda, `curl` 2026-11-12 | Žiadny na výsledky. Zmena nastala po pôvodnom zbere (~15. 10. 2026). Pre v2 a pre prípadný backfill však treba identifikovať repozitáre podľa **číselného `repository.id`**, nie podľa názvu. V novom článku treba uviesť poznámku o premenovaní. |

Ďalšie pozorovania (nejde o nezrovnalosti, článok ich uvádza): 19 identických riadkov udalostí (všetky pomocné), labely z času zberu, 10 vs. 7 repozitárov a nezdokumentované kritériá výberu.

---

## 8. Metodologické obmedzenia pôvodnej štúdie (relevantné pre rozšírenie)

| # | Obmedzenie | Prečo je to dôležité pre v2 |
|---|---|---|
| L1 | **Výber podmienený výsledkom.** Do vzorky sa dostali iba issues uzavreté v čase zberu, a to najnovšie vytvorené. Maximálna pozorovaná životnosť je pri pydantic 55 dní, pri requests 79 dní a pri pytest 88 dní. | Korelácia aktivita–životnosť je skreslená, pretože dlho žijúce issues chýbajú. Pre RQ4 a analýzu prežitia je to zásadné. |
| L2 | Nerovnaké časové okná medzi repozitármi (97–2 555 dní) | Repozitár a obdobie sa navzájom miešajú. Porovnanie repozitárov je nespravodlivé. |
| L3 | Python dominuje (6/7), malý počet repozitárov | Výsledky sa nedajú zovšeobecniť. Pri 7 klastroch nemožno použiť zmiešané modely. |
| L4 | 83,1 % Unknown; label typu je sám počítanou udalosťou (111/115 klasifikovaných issues má LABEL) | Typ a metrika komplexity nie sú nezávislé. |
| L5 | Chýba `state_reason` | Vyriešené a zamietnuté issues sa nedajú rozlíšiť. Napríklad CREATE→CLOSE (15 %) môže byť čokoľvek. |
| L6 | Nezbieralo sa telo issue ani `author_association` | Obmedzuje to klasifikáciu podľa textu a analýzu prvej odozvy maintainera. |
| L7 | Labely sú z času zberu, nie z času vytvorenia | Pri predikcii z počiatočných údajov hrozí únik informácie z budúcnosti. |
| L8 | Boti sa identifikujú iba podľa mena a nefiltrujú sa. `github-actions[bot]` zamyká issues po uzavretí. | Pri metrikách prvých 24 h môže bot (napríklad auto-label alebo needs-triage) vytvoriť umelú skorú aktivitu. |
| L9 | Rovnaké timestampy pri 23,6 % issues ovplyvňujú vzor | Pri oknách 24/48 h nevadia (počty), pri vzoroch áno. |
| L10 | Surové odpovede API ani čas zberu sa neuložili | Reprodukovateľnosť zberu. |
| L11 | Dáta nie sú verejné, chýba licencia, `events.csv` obsahuje loginy | Dostupnosť dát. |

---

## 9. Chýbajúce informácie (nedá sa overiť z projektu)

- Presný dátum a čas zberu dát.
- Prečo chýbajú django, fastapi a scikit-learn (článok aj README uvádzajú, že dôvod nebol zaznamenaný).
- Či bol pri zbere vyplnený natívny GitHub `type` (pozri N1).
- `state_reason` pôvodných 681 issues. **Dá sa doplniť** novým zberom (681 požiadaviek, s tokenom pod 15 min), ale hodnota bude z dnešného dňa, nie z pôvodného zberu (pozri CLOSURE_REASONS_PLAN.md).
- Ktoré labely mali issues pri vytvorení. Dá sa čiastočne rekonštruovať z udalostí `labeled`/`unlabeled` v timeline.

---

## 10. Riziká rozšírenia

| Riziko | Pravdepodobnosť | Dopad | Zmiernenie |
|---|---|---|---|
| Náhodné prepísanie pôvodných dát (pôvodné skripty majú pevné cesty) | stredná | vysoký | Nový kód iba v `extension_v2/`, pôvodné skripty sa nespúšťajú, iba importujú. Pravidelne kontrolovať `sha256sum -c docs/original_file_inventory_2026-11-12.sha256`. |
| API rate limit a sekundárne limity | vysoká | stredný | Token, 1 req/s, rešpektovať `retry-after` a `x-ratelimit-reset`, priebežné ukladanie, odhad cca 2–3 h čistého zberu (pozri ROADMAP) |
| Search API vracia max. 1 000 výsledkov na dopyt | istá | stredný | Delenie kohortového okna po mesiacoch alebo týždňoch, alebo listovanie cez `/issues?state=all&sort=created&direction=asc` |
| Repozitáre so silnou automatizáciou (rust-lang/rust, golang/go, angular, TypeScript) | vysoká | stredný | Identifikovať botov cez `user.type`/`actor.type` a analyzovať s botmi aj bez nich |
| `state_reason` chýba pri starších issues | stredná | stredný | Kohorta 2024 (pole existuje od roku 2022). Výsledky sondy sú v REPOSITORY_SELECTION.md. |
| Zmena dátumu zberu mení dáta (live API) | istá | stredný | Uložiť surový JSON, čas zberu a SHA-256, zberať v krátkom čase |
| Prekročenie rozsahu (scope creep): 6 nových RQ na krátky článok | vysoká | vysoký | V RESEARCH_QUESTIONS.md odporúčam 2 nové RQ, nie 3 |
| Manuálna validácia klasifikácie sa opäť nevykoná | stredná | vysoký pre RQ2 | Rozhodnutie autora. Bez nej musí RQ2 zostať opisná. |

---

## 11. Návrh ďalšieho postupu

1. Autor schváli rozhodnutia v [EXTENSION_ROADMAP.md](EXTENSION_ROADMAP.md), sekcia 9 (kohortové okno, počet repozitárov, RQ, manuálna validácia, token).
2. Zmraziť kritériá výberu v2 (`docs/selection_criteria_v1.md` je už zapísaný pred sondou).
3. Napísať a otestovať nový zberač na 1–2 repozitároch (pilot cca 200 issues).
4. Zbierať, validovať a až potom analyzovať podľa STATISTICAL_ANALYSIS_PLAN.md.

Podrobnosti: [REPOSITORY_SELECTION.md](REPOSITORY_SELECTION.md), [CLASSIFICATION_PLAN.md](CLASSIFICATION_PLAN.md), [CLOSURE_REASONS_PLAN.md](CLOSURE_REASONS_PLAN.md), [EARLY_ACTIVITY_ANALYSIS_PLAN.md](EARLY_ACTIVITY_ANALYSIS_PLAN.md), [REPOSITORY_COMPARISON_PLAN.md](REPOSITORY_COMPARISON_PLAN.md), [RESEARCH_QUESTIONS.md](RESEARCH_QUESTIONS.md), [REPRODUCIBILITY_PLAN.md](REPRODUCIBILITY_PLAN.md), [STATISTICAL_ANALYSIS_PLAN.md](STATISTICAL_ANALYSIS_PLAN.md), [EXTENSION_ROADMAP.md](EXTENSION_ROADMAP.md).
