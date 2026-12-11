# REPOSITORY SELECTION: výber repozitárov pre rozšírenú štúdiu

Stav: **návrh na schválenie (A-3).** Dáta sa ešte nezbierali. Čísla pochádzajú zo sondy realizovateľnosti z 2026-11-12 (Search API bez tokenu, 279 požiadaviek, iba agregované hodnoty).

## 1. Princíp

1. **Kritériá boli stanovené pred sondou** a sú zmrazené v [docs/selection_criteria_v1.md](docs/selection_criteria_v1.md). Neboli upravované podľa výsledkov.
2. **Kritériá nepodmieňujú výsledok.** Miera uzavretia, životnosť, podiel `not_planned`, používanie labelov ani aktivita botov **nie sú** kritériami. Reportujú sa iba opisne.
3. **Pôvodných 7 repozitárov tvorí samostatnú skupinu A** s pôvodnými dátami, ktoré sa nemenia. Nová vzorka B sa vyberá nezávisle.
4. Repozitár sa identifikuje **číselným `repository.id`**, nie iba názvom (pozri N6: `facebook/react` → `react/react`, `junit-team/junit5` → `junit-team/junit-framework`).

## 2. Kritériá (v1, zmrazené 2026-11-12)

| ID | Kritérium | Prah |
|---|---|---|
| K1 | verejný, nearchivovaný, nie fork | — |
| K2 | používa GitHub Issues | `has_issues = true` a splnené K4 |
| K3 | jednoznačný jazyk | GitHub `language` = cieľové stratum |
| K4 | dostatok issues v kohorte | **≥ 150 issues** (nie PR, akýkoľvek stav) vytvorených **2024-01-01 až 2024-12-31** |
| K5 | dostatok uzavretých | **≥ 100** z nich uzavretých v čase sondy |
| K6 | dostupná timeline | HTTP 200 na timeline vzorového issue |
| K7 | aktivita | `pushed_at` ≥ 2026-05-12 |
| K8 | softvérový projekt | nie zoznam, kniha, tutoriál ani mirror (manuálne) |

**Zdôvodnenie prahov:**
- **Kohorta 2024** dáva pri snapshote v novembri 2026 sledovanie 22–34 mesiacov. Od roku 2022 je dostupný `state_reason` (sonda: 100 % pokrytie). Je dosť stará na to, aby väčšina issues bola uzavretá (44–100 %), a dosť nová na súčasné pracovné postupy.
- **≥ 150 issues** umožní náhodný výber 150–200 issues na repozitár. To stačí na odhady per repozitár (Spearman, KM medián) a pri 35–50 % risk set na landmark 24 h aj na landmark analýzu (≥ 50 issues).
- **≥ 100 uzavretých** zaručuje dostatok udalostí uzavretia pre per-repozitár modely prežitia.

## 3. Rámec výberu (sampling frame)

Pre každý jazyk Search API: `language:"X" stars:>=10000 archived:false fork:false`, zoradené podľa hviezdičiek. Prvých 100 je uložených v `data/feasibility/language_frame_2026-11-12.csv`.

| Jazyk | Repozitárov v rámci (≥ 10 000 ★) |
|---|---:|
| Python | 1 009 |
| TypeScript | 839 |
| JavaScript | 638 |
| Go | 429 |
| Rust | 277 |
| C++ | 275 |
| Java | 236 |

Rámec obsahuje okrem softvéru aj zoznamy (`avelino/awesome-go`), tutoriály (`TheAlgorithms/Java`, `doocs/advanced-java`) a nové AI aplikácie, ktoré by v kohorte 2024 neexistovali (K4 by ich vyradilo). Preto je nutné K8.

## 4. Výsledky sondy

Sonda overila **51 repozitárov**: 7 pôvodných, 29 kandidátov zo zadania a vlastných a 15 kandidátov z rámca na doplnenie slabších strát. Výsledok K1–K7 bol vyhodnotený programovo (`data/feasibility/repository_eligibility_2026-11-12.csv`). K8 spĺňajú všetky preskúmané repozitáre.

Stĺpce: ★ = hviezdičky; *Issues 2024* = issues vytvorené v kohorte; *Otvorené* = podiel issues kohorty stále otvorených; *not planned* = podiel z uzavretých; *Labely* = issues s aspoň jedným labelom medzi prvými ≤ 100 uzavretými issues kohorty.

#### Python

| Repozitár | Skupina | API jazyk | ★ | Issues 2024 | Uzavreté | Otvorené | not planned | Labely (vzorka) | Výsledok K1–K7 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| pandas-dev/pandas | kandidát | Python | 50 498 | 1 392 | 1 213 | 13 % | 3 % | 100/100 | eligible |
| pydantic/pydantic | A (pôvodná) | Python | 29 481 | 1 279 | 1 088 | 15 % | 14 % | 94/100 | eligible |
| numpy/numpy | kandidát | Python | 33 348 | 953 | 770 | 19 % | 22 % | 88/100 | eligible |
| python/mypy | kandidát | Python | 20 721 | 947 | 559 | 41 % | 31 % | 99/100 | eligible |
| pytest-dev/pytest | A (pôvodná) | Python | 14 697 | 415 | 341 | 18 % | 36 % | 52/100 | eligible |
| psf/black | kandidát | Python | 42 165 | 194 | 179 | 8 % | 41 % | 97/100 | eligible |
| psf/requests | A (pôvodná) | Python | 54 686 | 131 | 125 | 5 % | 35 % | 36/100 | K4 |
| pallets/flask | A (pôvodná) | Python | 75 104 | 76 | 76 | 0 % | 42 % | 4/76 | K4,K5 |
| encode/httpx | A (pôvodná) | Python | 15 797 | 72 | 54 | 25 % | 17 % | 4/54 | K4,K5 |
| pytest-dev/pluggy | A (pôvodná) | Python | 1 716 | 9 | 9 | 0 % | 33 % | 1/9 | K4,K5 |

#### JavaScript/TypeScript

| Repozitár | Skupina | API jazyk | ★ | Issues 2024 | Uzavreté | Otvorené | not planned | Labely (vzorka) | Výsledok K1–K7 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| microsoft/TypeScript | kandidát | Go | 111 787 | 2 539 | 1 997 | 21 % | 43 % | 81/100 | K3(Go) |
| angular/angular | kandidát | TypeScript | 101 483 | 2 059 | 1 944 | 6 % | 57 % | 55/100 | eligible |
| vitejs/vite | kandidát | TypeScript | 83 889 | 1 054 | 960 | 9 % | 32 % | 98/100 | eligible |
| vuejs/core | kandidát | TypeScript | 55 011 | 896 | 797 | 11 % | 25 % | 38/100 | eligible |
| react/react | A (pôvodná) | JavaScript | 252 542 | 766 | 669 | 13 % | 52 % | 88/100 | eligible |
| prettier/prettier | kandidát | JavaScript | 52 405 | 375 | 253 | 33 % | 40 % | 96/100 | eligible |

#### Java

| Repozitár | Skupina | API jazyk | ★ | Issues 2024 | Uzavreté | Otvorené | not planned | Labely (vzorka) | Výsledok K1–K7 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| keycloak/keycloak | rámec | Java | 37 836 | 4 480 | 4 055 | 9 % | 29 % | 97/100 | eligible |
| spring-projects/spring-boot | kandidát | Java | 81 904 | 4 010 | 3 953 | 1 % | 27 % | 98/100 | eligible |
| elastic/elasticsearch | kandidát | Java | 78 670 | 3 645 | 3 081 | 15 % | 7 % | 100/100 | eligible |
| spring-projects/spring-framework | rámec | Java | 60 316 | 1 691 | 1 664 | 2 % | 39 % | 100/100 | eligible |
| netty/netty | rámec | Java | 35 067 | 258 | 217 | 16 % | 0 % | 4/100 | eligible |
| junit-team/junit-framework | kandidát | Java | 7 061 | 157 | 149 | 5 % | 40 % | 100/100 | eligible |
| google/guava | kandidát | Java | 51 923 | 72 | 56 | 22 % | 12 % | 53/56 | K4,K5 |
| ReactiveX/RxJava | rámec | Java | 48 152 | 19 | 19 | 0 % | 26 % | 13/19 | K4,K5 |
| apache/kafka | kandidát | Java | 34 212 | 0 | 0 | – | – | – | K2,K4,K5,K6 |

#### C++

| Repozitár | Skupina | API jazyk | ★ | Issues 2024 | Uzavreté | Otvorené | not planned | Labely (vzorka) | Výsledok K1–K7 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| godotengine/godot | rámec | C++ | 120 028 | 6 842 | 4 554 | 33 % | 16 % | 100/100 | eligible |
| duckdb/duckdb | rámec | C++ | 43 035 | 1 453 | 1 413 | 3 % | 21 % | 100/100 | eligible |
| ocornut/imgui | kandidát | C++ | 77 082 | 757 | 593 | 22 % | 1 % | 74/100 | eligible |
| protocolbuffers/protobuf | rámec | C++ | 72 170 | 496 | 480 | 3 % | 46 % | 65/100 | eligible |
| grpc/grpc | rámec | C++ | 45 445 | 450 | 354 | 21 % | 3 % | 98/100 | eligible |
| fmtlib/fmt | kandidát | C++ | 25 941 | 273 | 273 | 0 % | 0 % | 55/100 | eligible |
| google/googletest | kandidát | C++ | 39 733 | 96 | 53 | 45 % | 42 % | 7/53 | K4,K5 |
| catchorg/Catch2 | kandidát | C++ | 21 575 | 96 | 56 | 42 % | 2 % | 27/56 | K4,K5 |
| nlohmann/json | kandidát | C++ | 50 890 | 96 | 96 | 0 % | 12 % | 93/96 | K4,K5 |

#### Go

| Repozitár | Skupina | API jazyk | ★ | Issues 2024 | Uzavreté | Otvorené | not planned | Labely (vzorka) | Výsledok K1–K7 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| golang/go | kandidát | Go | 139 870 | 5 287 | 4 356 | 18 % | 44 % | 96/100 | eligible |
| gohugoio/hugo | rámec | Go | 90 454 | 647 | 630 | 3 % | 11 % | 100/100 | eligible |
| prometheus/prometheus | kandidát | Go | 67 581 | 522 | 422 | 19 % | 7 % | 28/100 | eligible |
| caddyserver/caddy | kandidát | Go | 79 020 | 393 | 354 | 10 % | 47 % | 71/100 | eligible |
| etcd-io/etcd | rámec | Go | 52 602 | 339 | 327 | 4 % | 24 % | 99/100 | eligible |
| syncthing/syncthing | rámec | Go | 90 411 | 275 | 243 | 12 % | 65 % | 100/100 | eligible |
| gin-gonic/gin | kandidát | Go | 89 543 | 135 | 59 | 56 % | 5 % | 5/59 | K4,K5 |
| spf13/cobra | kandidát | Go | 44 790 | 66 | 36 | 45 % | 3 % | 1/36 | K4,K5 |

#### Rust

| Repozitár | Skupina | API jazyk | ★ | Issues 2024 | Uzavreté | Otvorené | not planned | Labely (vzorka) | Výsledok K1–K7 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| rust-lang/rust | kandidát | Rust | 121 827 | 5 014 | 3 497 | 30 % | 17 % | 96/100 | eligible |
| astral-sh/uv | rámec | Rust | 91 944 | 4 339 | 3 668 | 15 % | 12 % | 98/100 | eligible |
| tauri-apps/tauri | rámec | Rust | 112 836 | 1 663 | 1 226 | 26 % | 35 % | 96/100 | eligible |
| alacritty/alacritty | rámec | Rust | 66 183 | 659 | 623 | 5 % | 1 % | 29/100 | eligible |
| tokio-rs/tokio | kandidát | Rust | 33 675 | 271 | 223 | 18 % | 26 % | 99/100 | eligible |
| clap-rs/clap | kandidát | Rust | 16 886 | 174 | 106 | 39 % | 47 % | 92/100 | eligible |
| serde-rs/serde | kandidát | Rust | 10 981 | 129 | 57 | 56 % | 9 % | 2/57 | K4,K5 |
| sharkdp/bat | rámec | Rust | 61 239 | 129 | 74 | 43 % | 5 % | 67/74 | K4,K5 |
| BurntSushi/ripgrep | kandidát | Rust | 69 917 | 115 | 103 | 10 % | 55 % | 60/100 | K4 |


### 4.1 Vyradené repozitáre a dôvody

| Repozitár | Dôvod |
|---|---|
| microsoft/TypeScript | **K3:** GitHub dnes uvádza jazyk **Go** (pravdepodobne kvôli prepisu kompilátora). Do JS/TS ani do Go nepatrí jednoznačne. Ukazuje to, že pole `language` sa v čase mení. |
| apache/kafka | **K2:** issues vypnuté (Apache používa Jira) |
| google/guava, ReactiveX/RxJava | K4/K5: 72 a 19 issues v kohorte |
| nlohmann/json, catchorg/Catch2, google/googletest | K4/K5: po 96 issues v kohorte |
| gin-gonic/gin, spf13/cobra | K4/K5: 135 a 66 issues |
| serde-rs/serde, sharkdp/bat, BurntSushi/ripgrep | K4: 129, 129, 115 issues |
| psf/requests, pallets/flask, encode/httpx, pytest-dev/pluggy | (skupina A) K4: 131, 76, 72, 9 issues v roku 2024. **Pre skupinu A to neznamená vyradenie**, pretože jej pôvodné dáta zostávajú. Pri prípadnom novom zbere pod novým protokolom (A-6) by sa však dali zaradiť iba pydantic, pytest a react. |

### 4.2 Ďalšie zistenia sondy, ktoré ovplyvňujú plány
- `state_reason` je vyplnený pri **100 %** vzorkovaných uzavretých issues vo všetkých repozitároch (CLOSURE_REASONS_PLAN §3).
- Natívny issue `type` je takmer nepoužívaný: prettier 26/100, junit-framework 24/100, syncthing 6/100; vite, guava, keycloak a RxJava po 1 issue; inde 0 (CLASSIFICATION_PLAN §2).
- Používanie labelov sa líši od 4 % (netty, httpx, flask) po 100 %.
- **Podiel otvorených issues kohorty je 0–56 %.** Bez cenzorovania by výber iba uzavretých issues výrazne skreslil vzorku.
- Podiel `not_planned` je 0–65 %, čo je silná repozitárová konvencia (CLOSURE_REASONS_PLAN §3, zistenie 4).
- Timeline je dostupná (HTTP 200) vo všetkých 50 testovaných repozitároch. Nijaké testované issue nepresiahlo jednu stranu (100 záznamov), čo však vzhľadom na 1 issue na repozitár nie je dôkaz, že stránkovanie nebude potrebné.

## 5. Finálne odporúčanie

### 5.1 Pravidlo výberu medzi spôsobilými repozitármi

Viac repozitárov spĺňa K1–K8, než potrebujeme (Java, C++, Go a Rust majú po 6 spôsobilých). Na výber 4 na jazyk navrhujem jednu z dvoch možností:

| Možnosť | Postup | Výhody | Nevýhody |
|---|---|---|---|
| **A: náhodný výber z rámca (odporúčané pre článok)** | v každom jazyku preveriť K1–K8 na *celom* top-100 rámci (s tokenom cca 1 200 search dopytov, ≈ 40 min, plus manuálne K8 ≈ 1–2 h) a potom **náhodne vybrať 4** spôsobilé repozitáre (seed v `config.py`), najviac 1 na organizáciu | plne reprodukovateľné, bez subjektívneho výberu, obhájiteľné v recenzii | treba token; do vzorky sa môžu dostať menej známe projekty |
| **B: deterministické pravidlo nad preskúmanými kandidátmi (pripravené teraz)** | (1) spôsobilí kandidáti zo zadania, (2) doplnenie spôsobilými kandidátmi z rámca **zostupne podľa hviezdičiek**, (3) najviac 1 repozitár na organizáciu | hotové, overené sondou | **pool kandidátov bol zostavený ručne**, takže ide o účelový (purposive) výber. V článku to musí byť povedané. Pri Pythone a JS/TS neboli kandidáti z rámca preverení v poradí hviezdičiek. |

### 5.2 Výsledok pravidla B (návrh vzorky B, 24 repozitárov)

| Jazyk | Vybrané | Prečo práve tieto (podľa pravidla B) | Náhradníci (spôsobilí, nevybraní) |
|---|---|---|---|
| Python | pandas-dev/pandas, numpy/numpy, python/mypy, psf/black | jediní 4 spôsobilí noví kandidáti | — (pydantic, pytest sú v skupine A) |
| JavaScript / TypeScript | angular/angular, vitejs/vite, vuejs/core, prettier/prettier | angular a vue zo zadania; vite a prettier sú jediní ďalší spôsobilí kandidáti (TypeScript vyradené K3) | — (react/react je v skupine A) |
| Java | spring-projects/spring-boot, elastic/elasticsearch, keycloak/keycloak, netty/netty | spring-boot a elasticsearch zo zadania; z rámca podľa ★: spring-framework (60 k) **vylúčené pravidlom 1 na organizáciu**, potom keycloak (37,8 k) a netty (35,1 k) | spring-framework, junit-framework |
| C++ | fmtlib/fmt, godotengine/godot, ocornut/imgui, protocolbuffers/protobuf | fmt zo zadania (Catch2 vyradené); z rámca podľa ★: godot (120 k), imgui (77 k), protobuf (72 k) | grpc/grpc, duckdb/duckdb |
| Go | golang/go, gohugoio/hugo, syncthing/syncthing, caddyserver/caddy | golang/go zo zadania (gin vyradené); z rámca podľa ★: hugo (90,45 k), syncthing (90,41 k), caddy (79 k) | prometheus/prometheus, etcd-io/etcd |
| Rust | tokio-rs/tokio, rust-lang/rust, tauri-apps/tauri, astral-sh/uv | tokio a rust zo zadania; z rámca podľa ★: tauri (113 k), uv (92 k) | alacritty/alacritty, clap-rs/clap |

**Skupina A (pôvodná, dáta bez zmeny):** encode/httpx, facebook/react (dnes react/react), pallets/flask, psf/requests, pydantic/pydantic, pytest-dev/pluggy, pytest-dev/pytest.

**Spolu 24 + 7 = 31 repozitárov.** Cieľ 20–30 nových je pri 24 splnený a zastúpenie jazykov je vyrovnané (4 na jazyk v B; Python má navyše 6 v A).

**Očakávaná veľkosť vzorky B:** min(200, issues v kohorte) na repozitár = 23 × 200 + 194 (black) = **4 794 issues** zo všetkých stavov. Spolu so skupinou A je to 5 475 issues.

### 5.3 Upozornenia k navrhnutej vzorke
- **Veľké, silne automatizované projekty** (golang/go, rust-lang/rust, angular, elasticsearch, keycloak, godot) majú triage boty a tímy. Citlivostná analýza bez nich je v REPOSITORY_COMPARISON_PLAN (A-RC2).
- **netty** má labely pri 4 % issues a takmer nulový `not_planned` (0,5 %). V RQ2 bude prakticky neklasifikovateľné podľa labelov a v RQ5 sa iba opíše (A-CR4). Podobne fmt a imgui pri dôvodoch uzavretia.
- **protobuf** je viacjazyčný projekt s jadrom v C++. Jazyk C++ je podľa GitHub `language` správny, interpretáciu „C++ ekosystému“ to však oslabuje.
- **tauri** (Rust + JS frontend) a **uv** (nástroj pre Python ekosystém napísaný v Ruste) sú podobné prípady. Jazyk implementácie ≠ komunita používateľov, preto treba v článku jasne povedať, že stratum znamená *jazyk implementácie*.
- Pravidlo „najviac 1 na organizáciu“ je **nové**. Nebolo v zmrazených kritériách v1. Navrhujem ho pridať ako **kritériá v2** s týmto odôvodnením: projekty jednej organizácie zdieľajú pracovné postupy a botov, čo porušuje nezávislosť. Zmenu treba urobiť **pred** zberom. Aplikovať sa dá iba na pravidlo výberu, nie na spôsobilosť.

### 5.4 Odporúčanie
1. Ak bude token k dispozícii, **použiť možnosť A** (náhodný výber z celého preskúmaného rámca). Vzorka z možnosti B poslúži ako kontrola, že postup funguje.
2. Ak nie, **použiť vzorku B** z tabuľky 5.2 a v článku ju označiť za účelový výber s explicitnými kritériami spôsobilosti.
3. V oboch prípadoch zbierať kohortu 2024 zo **všetkých stavov**, max. 200 náhodne vybraných issues na repozitár.

## 6. Reprodukcia sondy

```powershell
.\.venv\Scripts\python.exe -I extension_v2\src\probe_repositories.py
.\.venv\Scripts\python.exe -I extension_v2\src\probe_repositories.py facebook/react=react/react junit-team/junit5=junit-team/junit-framework protocolbuffers/protobuf=C++ grpc/grpc=C++ duckdb/duckdb=C++ godotengine/godot=C++ gohugoio/hugo=Go syncthing/syncthing=Go etcd-io/etcd=Go tauri-apps/tauri=Rust astral-sh/uv=Rust sharkdp/bat=Rust alacritty/alacritty=Rust spring-projects/spring-framework=Java netty/netty=Java keycloak/keycloak=Java ReactiveX/RxJava=Java
```

Výsledky sa pri opakovaní budú mierne líšiť (živé API). Uložené súbory v `data/feasibility/` sú referenčné. Prvý beh sondy spadol pri 14/36 na výpadku DNS a nič neuložil. Skript bol potom upravený (opakovanie pri chybách siete, priebežný zápis) a celý beh sa zopakoval. Log neúspešného behu sa neuložil.
