# FULL COLLECTION RESULTS: extension_v2 (31 repozitárov)

| | |
|---|---|
| Zber | 2026-11-12 21:52 UTC – 2026-11-13 09:22 UTC; aktívny čas **1 h 47 min**. Zber bol zámerne prerušený cez noc, pozri COLLECTION_LOG.md. |
| Stav | **ÚSPEŠNE DOKONČENÝ: 31/31 repozitárov, 5 682/5 682 issues, 5 682/5 682 timeline** |
| Validácia | **0 chýb** (`error`), 8 typov upozornení, všetky vysvetlené v DATA_QUALITY_REPORT.md |
| Dáta | `data/raw/full/` (47 MB), `data/processed/full/` (17 MB, `CHECKSUMS.sha256`), `results/validation/full/`, `results/summary/full/` |
| Behy | `20261112T215201Z_dc0023` (issues), `20261112T222801Z_ad1821` (timeline, prerušený), `20261113T081621Z_b3f13e` (timeline, dokončenie) |
| Konfigurácia | kohorta 2024-01-01T00:00:00Z – 2024-12-31T23:59:59Z, otvorené aj uzavreté, max. 200 na repozitár, seed 20261112, R-ORG pre skupinu B, záznamy issues zo Search API (A-P1), pauza search 3,0 s (A-P4) |

Všetky čísla sú z `results/summary/full/` a `results/validation/full/` (skripty `summarize_collection_v2.py`, `validate_dataset_v2.py`). Ide o **opisné počty, nie o štatistickú analýzu**. Tá podľa pokynu autora zatiaľ nezačala.

## 1. Súhrn

| Ukazovateľ | Hodnota |
|---|---:|
| Repozitáre spracované / zlyhané | **31 / 0** |
| Issues v rámcoch (všetky issues z roku 2024) | 49 268 |
| **Vybrané a získané issues** | **5 682** (skupina B: 4 794; skupina A: 888) |
| **Uzavreté / otvorené** | **4 827 / 855** (otvorené sú cenzorované, bez životnosti) |
| `state_reason` uzavretých | completed 3 467 · not_planned 1 339 · duplicate 21 · null 0 |
| `state_reason` otvorených | null 809 · reopened 46 |
| **Timeline events** | **72 472** (medián 8 na issue, priemer 12,8, max. 395) |
| Viacstranové timeline | 20 |
| Issues s natívnym typom / s labelmi | 143 / 4 598 |
| Udalosti botov | 10,8 % (35 rôznych loginov botov) |
| `closed_by` odvodené z timeline | 4 757 / 4 827 uzavretých (70 null, nevymyslené) |
| Otvorené po 24 h / 48 h | 3 639 / 3 288 (neurčené: 0) |
| Medián životnosti uzavretých (hlavná / v1) | 51,5 h / 52,5 h; 42 % uzavretých do 24 h |
| Čas sledovania otvorených issues | min. 681,5 dňa, medián 861,5 dňa |
| **Požiadavky** | **6 479** (search 708, core 5 771); všetky HTTP 200 |

Skupina B podľa jazyka (issues / otvorené): C++ 800 / 110 · Go 800 / 78 · Java 800 / 96 · JavaScript/TypeScript 800 / 112 · Python 794 / 153 · Rust 800 / 192.

## 2. Výsledky po repozitároch

Stĺpce: *Rámec* = issues z roku 2024; *Typ* = natívny issue type; *Max* = najviac udalostí na jedno issue; *Medián živ.* = medián `closed_at − created_at` uzavretých issues; *v1* = kontrolný variant (posledná udalosť `closed`).

| Repozitár | Sk. | Stratum | Rámec | Issues | Uzavr. | Otv. | compl. | not pl. | dupl. | Typ | Labely | Udalosti | Max | Otv. 24 h | Otv. 48 h | Medián živ. (h) | v1 (h) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fmtlib/fmt | B | C++ | 273 | 200 | 200 | 0 | 200 | 0 | 0 | 0 | 127 | 1 338 | 34 | 82 | 53 | 18,7 | 18,7 |
| godotengine/godot | B | C++ | 6 842 | 200 | 136 | 64 | 115 | 19 | 2 | 0 | 200 | 2 473 | 70 | 158 | 152 | 163,2 | 163,2 |
| ocornut/imgui | B | C++ | 757 | 200 | 160 | 40 | 159 | 1 | 0 | 0 | 159 | 1 663 | 55 | 107 | 87 | 16,8 | 16,8 |
| protocolbuffers/protobuf | B | C++ | 496 | 200 | 194 | 6 | 106 | 88 | 0 | 0 | 170 | 2 841 | 139 | 170 | 159 | 1 572,4 | 1 572,4 |
| caddyserver/caddy | B | Go | 393 | 200 | 183 | 17 | 96 | 87 | 0 | 2 | 128 | 2 390 | 132 | 90 | 75 | 11,6 | 11,6 |
| gohugoio/hugo | B | Go | 647 | 200 | 194 | 6 | 170 | 24 | 0 | 0 | 200 | 3 829 | 132 | 95 | 80 | 19,2 | 19,2 |
| golang/go | B | Go | 5 287 | 200 | 172 | 28 | 99 | 71 | 2 | 0 | 199 | 3 604 | 141 | 140 | 130 | 133,9 | 133,9 |
| syncthing/syncthing | B | Go | 275 | 200 | 173 | 27 | 65 | 107 | 1 | 33 | 200 | 2 233 | 88 | 95 | 87 | 10,6 | 10,6 |
| elastic/elasticsearch | B | Java | 3 645 | 200 | 166 | 34 | 155 | 11 | 0 | 7 | 200 | 6 386 | 146 | 169 | 158 | 213,0 | 213,0 |
| keycloak/keycloak | B | Java | 4 480 | 200 | 179 | 21 | 113 | 62 | 4 | 27 | 195 | 4 199 | 270 | 165 | 149 | 338,0 | 338,0 |
| netty/netty | B | Java | 258 | 200 | 163 | 37 | 163 | 0 | 0 | 0 | 8 | 2 419 | 235 | 158 | 143 | 105,2 | 105,2 |
| spring-projects/spring-boot | B | Java | 4 010 | 200 | 196 | 4 | 146 | 50 | 0 | 0 | 192 | 1 733 | 79 | 53 | 43 | 0,9 | 1,0 |
| angular/angular | B | JavaScript/TypeScript | 2 059 | 200 | 189 | 11 | 82 | 105 | 2 | 3 | 128 | 3 025 | 109 | 115 | 103 | 42,8 | 42,8 |
| prettier/prettier | B | JavaScript/TypeScript | 375 | 200 | 137 | 63 | 81 | 56 | 0 | 54 | 161 | 1 839 | 215 | 155 | 144 | 102,0 | 102,0 |
| vitejs/vite | B | JavaScript/TypeScript | 1 054 | 200 | 183 | 17 | 128 | 54 | 1 | 10 | 200 | 1 785 | 44 | 133 | 125 | 89,5 | 89,5 |
| vuejs/core | B | JavaScript/TypeScript | 896 | 200 | 179 | 21 | 126 | 52 | 1 | 0 | 83 | 1 619 | 30 | 105 | 91 | 17,6 | 17,6 |
| numpy/numpy | B | Python | 953 | 200 | 163 | 37 | 133 | 30 | 0 | 0 | 169 | 2 158 | 96 | 148 | 128 | 76,0 | 78,0 |
| pandas-dev/pandas | B | Python | 1 392 | 200 | 179 | 21 | 174 | 5 | 0 | 0 | 195 | 2 902 | 52 | 152 | 143 | 611,7 | 611,7 |
| psf/black | B | Python | 194 | 194 | 179 | 15 | 104 | 74 | 1 | 0 | 183 | 1 455 | 89 | 96 | 87 | 14,9 | 14,9 |
| python/mypy | B | Python | 947 | 200 | 120 | 80 | 86 | 34 | 0 | 0 | 199 | 1 459 | 106 | 161 | 152 | 259,6 | 259,6 |
| astral-sh/uv | B | Rust | 4 339 | 200 | 167 | 33 | 145 | 21 | 1 | 0 | 164 | 2 854 | 395 | 114 | 98 | 21,2 | 21,7 |
| rust-lang/rust | B | Rust | 5 014 | 200 | 140 | 60 | 104 | 33 | 3 | 7 | 193 | 4 226 | 272 | 157 | 147 | 176,4 | 200,0 |
| tauri-apps/tauri | B | Rust | 1 663 | 200 | 143 | 57 | 92 | 51 | 0 | 0 | 190 | 2 016 | 142 | 137 | 127 | 44,9 | 44,9 |
| tokio-rs/tokio | B | Rust | 271 | 200 | 158 | 42 | 116 | 41 | 1 | 0 | 199 | 2 352 | 79 | 145 | 136 | 136,1 | 139,4 |
| react/react | A | JavaScript/TypeScript | 766 | 200 | 174 | 26 | 88 | 86 | 0 | 0 | 184 | 2 549 | 162 | 150 | 142 | 1 783,8 | 1 783,8 |
| encode/httpx | A | Python | 72 | 72 | 54 | 18 | 45 | 9 | 0 | 0 | 15 | 709 | 224 | 43 | 40 | 18,7 | 18,7 |
| pallets/flask | A | Python | 76 | 76 | 76 | 0 | 44 | 32 | 0 | 0 | 4 | 421 | 24 | 20 | 17 | 2,9 | 3,0 |
| psf/requests | A | Python | 131 | 131 | 125 | 6 | 79 | 44 | 2 | 0 | 44 | 1 037 | 66 | 45 | 37 | 2,7 | 2,7 |
| pydantic/pydantic | A | Python | 1 279 | 200 | 164 | 36 | 139 | 25 | 0 | 0 | 192 | 2 598 | 110 | 142 | 121 | 50,4 | 50,4 |
| pytest-dev/pluggy | A | Python | 9 | 9 | 9 | 0 | 6 | 3 | 0 | 0 | 1 | 103 | 31 | 7 | 7 | 284,8 | 284,8 |
| pytest-dev/pytest | A | Python | 415 | 200 | 172 | 28 | 108 | 64 | 0 | 0 | 116 | 2 257 | 85 | 132 | 127 | 125,2 | 125,2 |
| **Spolu (31)** | | | 49 268 | **5 682** | **4 827** | **855** | **3 467** | **1 339** | **21** | **143** | **4 598** | **72 472** | 395 | **3 639** | **3 288** | | |

Rámce sa vo všetkých 31 repozitároch **presne zhodujú** s počtami zo sondy z fázy 1 (`data/feasibility/repository_eligibility_2026-11-12.csv`). Pri psf/black, encode/httpx, pallets/flask, psf/requests a pytest-dev/pluggy je rámec ≤ 200, preto sa vzali všetky issues.

## 3. Časová náročnosť a požiadavky

| Fáza | Beh | Čas (UTC) | Trvanie | Požiadavky | Poznámka |
|---|---|---|---:|---:|---|
| 1: metadáta, rámce, vzorky, záznamy issues | `…dc0023` | 12. 11. 21:52:01 – 22:27:33 | 35 min 32 s | 770 (search 708, core 62) | 0 detailných požiadaviek, 0 opakovaní, 0 čakaní |
| 2a: timeline | `…ad1821` | 12. 11. 22:28:02 – 22:34:12 | 6 min 10 s | 492 | **zámerne prerušené** (vypnutie PC); 492 timeline uložených |
| 2b: timeline, pokračovanie | `…b3f13e` | 13. 11. 08:16:22 – 09:21:50 | 65 min 28 s | 5 217 | 492 uložených timeline sa preskočilo |
| **Spolu** | | | **1 h 47 min** | **6 479** | |

- Všetkých 6 479 odpovedí malo HTTP 200. Sieťové chyby, opakovania aj čakanie na rate limit: 0.
- Pauza search 3,0 s (A-P4): žiadny sekundárny limit (v pilote pri 2,2 s nastal 1×).
- **Rezerva primárneho limitu bola malá:** v behu 2b klesol `x-ratelimit-remaining` pre core na **219 z 5 000**. Pri tempe 0,75 s je to približne 4 800 požiadaviek za hodinu. K čakaniu nedošlo; zberač by inak počkal na reset (pri ≤ 5 zostávajúcich). Pri budúcich zberoch odporúčam 0,8 s.
- Manifest prerušeného behu `…ad1821` nemá `finished_at` a jeho štatistika (`requests = 400`) je z posledného priebežného zápisu. Skutočný počet požiadaviek tohto behu (492) je z request logu.
- Odhad pred zberom bol ≈ 2 h (≈ 720 search + ≈ 5 800 core). Skutočnosť: 1 h 47 min, 708 search + 5 771 core.

## 4. Reprodukovateľnosť výberu

- Vzorky fmtlib/fmt a rust-lang/rust z plného zberu sú **identické** so vzorkami z pilotu, hoci boli vyžrebované v inom behu a z nových rámcov. Výber (`random.Random("20261112:<repository_id>")`) je teda reprodukovateľný.
- Každý rámec je uložený (`data/raw/full/frames/`) so SHA-256 súboru aj zoznamu čísel. Vzorky sú v `data/raw/full/samples/`.

## 5. Otvorené issues (cenzorovanie)

- 855 otvorených issues: `closed_at` je prázdne (855/855), `lifetime_hours` aj `lifetime_v1_hours` sú prázdne (855/855), `censored_at` je vyplnené (855/855, čas zberu timeline). Žiadna životnosť ani dátum uzavretia sa nevymýšľa.
- Otvorené issues nie sú nikde považované za uzavreté. Stav po 24/48 h sa určuje z timeline, takže otvorené issue môže byť po 24 h aj „closed“, ak bolo vtedy dočasne uzavreté a neskôr znovu otvorené.
- 46 otvorených issues má `state_reason = reopened` (očakávané podľa API).

## 6. Čo sa ešte neurobilo

- Žiadna štatistická analýza (RQ1–RQ5) ani nový článok. Čakajú na pokyn autora.
- Žiadne zverejnenie dát.
- Pôvodné dáta v1 (`data/`) sa nemenili a s v2 neboli zlúčené.

## 7. Záverečná kontrola (2026-11-13 09:30 UTC)

| Kontrola | Výsledok |
|---|---|
| testy (`tests/test_collector_mock.py`) | ✅ 5/5 OK |
| SHA-256 pôvodných 87 súborov | ✅ nezmenené |
| Git | ✅ iba `?? extension_v2/`; HEAD `f3e49bf`; žiadny commit, staging, push ani reset |
| záloha projektu | ✅ `ess-article-samuel-bechera_BACKUP_2026-11-12` (11 372 súborov) |
| `CHECKSUMS.sha256` (full, pilot) | ✅ `sha256sum -c` OK (po oprave koncov riadkov, pozri nižšie) |
| počty | ✅ 31 repozitárov, 5 682 issues (4 827 uzavretých, 855 otvorených), 72 472 udalostí, rámec 49 268, labely 10 156 |
| integrita CSV | ✅ primárne kľúče unikátne; každé issue má timeline; každá udalosť patrí k vybranému issue |
| otvorené issues | ✅ `closed_at` aj životnosť prázdne pri 855/855 |
| validácia | ✅ full: 0 `error`, 8 `warning`, 11 `info`, 161 `ok`; pilot: 0 `error` |
| token v súboroch (projekt bez `.venv`/`.git`, `~/.ilc2`) | ✅ nenájdený |
| loginy ľudí, e-maily, telá v dátach | ✅ 0 (P01–P05); 0 reťazcov podobných e-mailu v `extension_v2/data` |
| `GITHUB_TOKEN` v premenných prostredia | ✅ odstránený z používateľského (User) scope; Machine scope nebol nastavený |

**Dve zistenia záverečnej kontroly (opravené a zdokumentované):**
1. `CHECKSUMS.sha256` mal na Windows konce riadkov CRLF, takže `sha256sum -c` zlyhal. Zápis v `build_processed_v2.py` je opravený na LF a súčty sú vygenerované znova. Na obsah dát to nemalo vplyv.
2. **Názov jedného issue (golang/go #69003) obsahoval e-mailovú adresu.** Zamaskoval som ju v surových dátach (`<email>`, 1 výskyt, log `results/redaction/full/redaction_log_20261113T092727.json` bez adresy). Zberač odteraz maskuje e-maily v názvoch sám (`mask_emails`) a validácia má nový check P05. Spracované tabuľky som vytvoril znova; počty sa nezmenili.
