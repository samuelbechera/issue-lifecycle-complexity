# SUPPLEMENTARY ANALYSES (doplnkové analýzy, nie výskumné otázky)

Skript: `analysis/scripts/a06_supplementary.py`. Výsledky: `results/supplementary/`. Grafy: `figures/supplementary/`.

> Tieto analýzy **nie sú novými výskumnými otázkami**. Slúžia ako kontext a kontrola robustnosti pre RQ1–RQ3. Výskum má naďalej presne tri RQ.

## A. Prvých 24 a 48 hodín (súvisí s RQ3)

**Pravidlá:**
- Aktivita sa meria iba v okne [`created_at`, `created_at` + L].
- Pri issues uzavretých pred L okno končí uzavretím; udalosti finálneho uzavretia a všetko po ňom sa nepočíta.
- Pri modeloch následnej životnosti (landmark) sa používajú **iba issues, ktoré boli v čase L otvorené**. Issues uzavreté pred L nie sú chýbajúce dáta: tvoria samostatnú skupinu a z rizikovej množiny sa vylučujú.
- Zbytková životnosť = T − L; otvorené issues sú cenzorované.
- Nepoužíva sa žiadna informácia po L.

### Stav po 24 a 48 hodinách

| | Uzavreté pred L | Otvorené v L (riziková množina) |
|---|---:|---:|
| L = 24 h | 2 043 (36,0 %) | 3 639 |
| L = 48 h | 2 394 (42,1 %) | 3 288 |

Podiel issues uzavretých do 24 h sa medzi repozitármi pohybuje od 15 % do 74 % (`early_state_by_repository.csv`). Pri všetkých 5 682 issues bol stav po 24/48 h jednoznačne určený z timeline.

### Aktivita v okne

| L | Stav v L | Issues | Medián udalostí | Medián komentárov | Aspoň 1 komentár od niekoho iného než autora | Aspoň 1 label |
|---|---|---:|---:|---:|---:|---:|
| 24 h | uzavreté | 2 043 | 2 | 0 | 43 % | 62 % |
| 24 h | otvorené | 3 639 | 3 | 1 | 46 % | 75 % |
| 48 h | uzavreté | 2 394 | 2 | 1 | 47 % | 64 % |
| 48 h | otvorené | 3 288 | 3 | 1 | 51 % | 78 % |

Graf: `figures/supplementary/supp_early_activity_24h.png`.

**Čas do prvej aktivity** (Kaplan–Meier, cenzorované uzavretím alebo zberom):

| Udalosť | Medián | Do 24 h | Do 48 h |
|---|---:|---:|---:|
| prvý komentár od niekoho iného než autora | **19,8 h** | 52 % | 58 % |
| prvý label pridaný po 1. minúte (triáž) | 364 h | 33 % | 37 % |

Labely pridané v prvej minúte (šablóny, boti) sa nepočítajú ako triáž.

### Landmark Coxove modely (stratifikované podľa repozitára, robustné chyby)

| L | Model | Premenná | HR (95 % CI) | p | C-index | Test PH (min p) |
|---|---|---|---|---:|---:|---:|
| 24 h | univariačný | log1p(udalosti v [0, 24 h]) | 1,09 (1,03–1,16) | 0,005 | 0,519 | 0,026 |
| 24 h | multivariačný | log1p(udalosti) | 1,08 (0,98–1,19) | 0,11 | 0,525 | 0,003 |
| | | komentár od niekoho iného než autora | 1,01 (0,90–1,12) | 0,90 | | |
| | | label | 0,90 (0,78–1,04) | 0,16 | | |
| | | aktivita bota | **1,37 (1,17–1,61)** | < 0,001 | | |
| 48 h | univariačný | log1p(udalosti v [0, 48 h]) | 1,09 (1,02–1,17) | 0,009 | 0,519 | 0,045 |
| 48 h | multivariačný | aktivita bota | 1,41 (1,19–1,68) | < 0,001 | 0,519 | 0,065 |

(Aktivita bota zahŕňa od 2026-11-26 aj krížové odkazy od botov z druhého zberu; predtým 1,39 (1,18–1,63) a 1,43 (1,21–1,71).)

Kaplan–Meier podľa počtu udalostí v prvých 24 h je nemonotónny: medián zbytkovej životnosti je 1 227 h pri 0 udalostiach, 2 466 h pri 1–2, 1 440 h pri 3–5 a 1 352 h pri ≥ 6 (`landmark_24h_km_by_activity.csv`, `figures/supplementary/supp_landmark_24h_km.png`).

**Interpretácia:** skorá aktivita má pre neskoršiu životnosť issues, ktoré prežili 24/48 h, **veľmi malú predikčnú hodnotu** (C-index ≈ 0,52, takmer náhodný). Jediný robustný signál je skorá aktivita botov, ktorá súvisí s rýchlejším uzavretím: automatická triáž, zatváranie neaktívnych issues alebo uzavretie cez merge bota. Pri multivariačnom modeli 24 h je porušený predpoklad PH (min p = 0,003), preto treba HR chápať ako priemerný efekt v čase. Silný efekt skorej aktivity v časovo premennom modeli RQ3 sa teda týka hlavne issues, ktoré sa uzavrú **v prvý deň**, a tie landmark analýza zámerne vylučuje.

## B. Dôvody uzavretia

| Dôvod | n | Repozitáre | Medián životnosti | Medián event_count | Medián distinct | CREATE→CLOSE | Diskusie |
|---|---:|---:|---:|---:|---:|---:|---:|
| completed | 3 467 | 31 | 71,2 h | 5 | 2 | 1,6 % | 2 % |
| not_planned | 1 339 | 29 | **14,3 h** | 4 | 2 | 2 % | 0 % |
| duplicate | 21 | 12 | 11 328 h | 7 | 3 | 0 % | 0 % |

**completed vs. not_planned** (KW, Holm cez 3 metriky; stratifikovaný test v1):

| Metrika | ε² | Holm p | Stratifikované Holm p | Parciálne η² |
|---|---:|---:|---:|---:|
| event_count | 0,010 | < 0,001 | 0,0015 | 0,013 |
| distinct_event_types | 0,007 | < 0,001 | 0,0015 | 0,012 |
| životnosť | 0,015 | < 0,001 | 0,0015 | 0,012 |

- Zamietnuté (not_planned) issues sa uzatvárajú rýchlejšie a s mierne menšou komplexitou, ale **efekty sú veľmi malé** (ε² ≤ 0,015).
- Kumulatívna incidencia uzavretia (Aalen–Johansen, kompetujúce riziká, otvorené issues cenzorované): `figures/supplementary/supp_cumulative_incidence_reasons.png`.
- **Podiel not_planned sa medzi repozitármi pohybuje od 0 % (fmt, netty) a 0,6 % (imgui) po 49 % (react), 56 % (angular) a 62 % (syncthing)** (`figures/supplementary/supp_closure_reasons.png`). Rozdiely preto odrážajú najmä **zvyky maintainerov** pri použití tlačidla „Close as not planned“, nie iba skutočný výsledok issue. duplicate (21) je príliš zriedkavý na samostatné testy.

## C. Porovnanie repozitárov a jazykov

**Profily všetkých 31 repozitárov** (`repository_profiles.csv`) obsahujú: počet issues, uzavreté a otvorené, KM medián, medián životnosti uzavretých, medián udalostí, najčastejší vzor, pokrytie typmi a rozdelenie typov aj dôvodov.

Rozsah medzi repozitármi:
- KM medián životnosti od 1,1 h (spring-boot) a 2,9 h (flask) po 2 497 h (protobuf) a 8 696 h (mypy),
- jedinečné vzory 26–93 %,
- pokrytie typmi 3–97 %,
- podiel not_planned 0–62 %.

**Jazykové strata (skupina B, 4 repozitáre na stratum; testy na úrovni repozitárov, n = 24):**

| Stratum | Medián mediánov životnosti (h) | Rozsah mediánov repozitárov (h) | Medián mediánov udalostí | Medián podielu not_planned |
|---|---:|---|---:|---:|
| C++ | 90,9 | 16,8–1 572 | 4,5 | 0,1 |
| Go | 15,4 | 10,6–134 | 5,5 | 0,4 |
| Java | 159,1 | 0,9–338 | 6,0 | 0,2 |
| JavaScript/TypeScript | 66,1 | 17,6–102 | 3,0 | 0,4 |
| Python | 167,8 | 14,9–612 | 4,5 | 0,2 |
| Rust | 90,5 | 21,2–176 | 4,5 | 0,2 |

Kruskal–Wallis cez repozitáre:
- medián životnosti H(5) = 3,53, p = 0,62,
- medián udalostí H(5) = 2,55, p = 0,77,
- podiel not_planned H(5) = 7,09, p = 0,21 (Holm 0,64).

**Na úrovni repozitárov sa jazyky nelíšia.** Issue-level log-rank (p < 10⁻²¹, RQ3) je zavádzajúci, pretože 800 issues zo 4 projektov sa správa ako 4 pozorovania, nie 800. Rozdiely v rámci jazyka (napríklad Java 0,9–338 h) sú väčšie než rozdiely medzi jazykmi. **Závery o jazykových ekosystémoch sa z týchto dát vyvodiť nedajú.** Graf: `figures/rq3/rq3_km_language_strata.png`.
