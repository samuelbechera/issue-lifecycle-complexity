# V1 vs. V2: comparison of the original and the extended study

Skript: `analysis/scripts/a07_v1_v2.py`. Tabuľka: `results/v1_v2/v1_v2_comparison.csv`.
Hodnoty v1 sú načítané z pôvodných súborov v `data/` (iba čítanie), nič sa neprepočítavalo ani nemenilo.

## 1. Metodologické rozdiely (nutné pre interpretáciu)

| | v1 | v2 |
|---|---|---|
| repozitáre | 7 (6 Python, 1 JavaScript), bez kritérií | 31: 24 nových podľa vopred stanovených kritérií (6 jazykov × 4) + 7 pôvodných |
| výber issues | ≤ 500 **najnovších** položiek na repozitár, **iba uzavreté** v čase zberu | náhodne ≤ 200 na repozitár z **kohorty issues vytvorených v roku 2024**, **všetky stavy** |
| obdobie vytvorenia | 2019–2026, 97–2 555 dní podľa repozitára | rok 2024 pre všetky repozitáre |
| otvorené issues | žiadne (vylúčené dizajnom) | 855, cenzorované |
| životnosť | posledná udalosť `closed` | `closed_at − created_at` (v1 ako kontrolný variant) |
| spracovanie udalostí | normalizácia v1 | normalizácia v1 + oprava N3 + explicitné nové typy, zlúčenie dvojitých uzavretí ±5 s |
| typy issues | 15 labelov | natívny typ > pravidlá pre labely > prefix v názve (automatické) |
| zhlukovanie | stratifikované citlivostné testy | stratifikácia, bootstrap repozitárov, metaanalýza, GEE, zmiešaný model, stratifikovaný Cox |

Pravidlo v1 je v kóde v2 overené: reprodukuje 681/681 vzorov a metrík v1. Rozdiely vo výsledkoch preto **nevznikajú implementáciou**, ale **dátami a dizajnom vzorky**.

## 2. Číselné porovnanie

| Oblasť | Ukazovateľ | v1 | v2 | Zmena |
|---|---|---:|---:|---|
| dáta | repozitáre / issues / udalosti | 7 / 681 / 4 257 | 31 / 5 682 / 79 717 (72 472 + 7 245 krížových odkazov) | |
| RQ1 | najčastejší vzor | CREATE→COMMENT→CLOSE | CREATE→COMMENT→CLOSE | **stabilné** |
| RQ1 | podiel CREATE→COMMENT→CLOSE | 18,5 % | 7,9 % | ↓ |
| RQ1 | podiel CREATE→CLOSE | 15,0 % | 1,7 % | ↓↓ |
| RQ1 | podiel CREATE→LABEL→CLOSE | 3,5 % | 0,9 % | ↓ |
| RQ1 | podiel CREATE→COMMENT→COMMENT→CLOSE | 4,1 % | 2,1 % | ↓ |
| RQ1 | pokrytie top-2 / top-5 | 33,5 % / 44,8 % | 12,1 % / 19,4 % | ↓↓ |
| RQ1 | rôzne vzory / jedinečné issues | 269 / 32,5 % | 2 907 / 55,5 % | ↑ |
| RQ1 | vzory s REOPEN / konverziou | 1,6 % / 6,9 % | 2,8 % / 1,3 % | |
| RQ2 | issues s typom (uzavreté) | 115 / 681 (16,9 %) | 2 706 / 4 827 (56 %) | ↑↑ |
| RQ2 | KW event_count: H, Holm p, ε² | 14,44; 0,012; 0,095 | 171,8; < 10⁻³⁰; 0,068 (labely) | významné, malý efekt |
| RQ2 | KW distinct: H, Holm p, ε² | 8,23; 0,083; 0,038 | 232,7; < 10⁻⁴⁵; 0,092 | v2 významné |
| RQ2 | efekt v rámci repozitárov (parciálne η²) | nepočítané | 0,010 (event_count) | veľmi malý |
| RQ3 | Spearman ρ event_count | 0,495 | 0,531 | **stabilné** |
| RQ3 | Spearman ρ distinct | 0,311 | 0,384 | podobné |
| RQ3 | súhrnné ρ v rámci repozitárov (event_count / distinct) | 0,424 / 0,278 | 0,492 / 0,357 | **stabilné** |
| RQ3 | ρ event_count pri metrikách a životnosti podľa v1 | 0,495 | 0,527 | stabilné |
| RQ3 | vzorové skupiny: KW ε² / parciálne η² | 0,247 / 0,157 | 0,174 / 0,159 | η² **stabilné** |
| RQ3 | medián životnosti uzavretých | 12,2 h | 51,5 h | ↑ (iný dizajn) |
| RQ3 | KM medián (všetky issues) | nedá sa určiť | 127,4 h | nové |
| RQ3 | časovo premenný Cox, HR | — | 2,07; nad 1 v každom okne veku issue | nové |

## 3. Čo zostalo stabilné

1. **CREATE→COMMENT→CLOSE je najčastejší vzor** (v hlavnej reprezentácii v1 aj v2).
2. **Malý počet krátkych vzorov a dlhý chvost** jedinečných sekvencií. Veľkosť chvosta závisí od reprezentácie (v1 aj v2).
3. **Kladná súvislosť počtu udalostí so životnosťou uzavretých issues:** ρ 0,50 → 0,53, v rámci repozitárov 0,42 → 0,49.
4. **Rozdiel životnosti medzi častými krátkymi vzormi a ostatnými** zostáva po zohľadnení repozitára: parciálne η² 0,157 → 0,159.
5. **Typy issues nepredstavujú robustný ani veľký zdroj rozdielov v komplexite** (v1: nerobustné; v2: malé a viazané na repozitár a labely).

## 4. Čo sa zmenilo

1. **Zastúpenie jednoduchých vzorov je oveľa nižšie:** CREATE→CLOSE 15,0 % → 1,7 %, top-2 33,5 % → 12,1 %. Najpravdepodobnejšie vysvetlenie (interpretácia):
   - v1 vyberala najnovšie uzavreté issues, ktoré sú nadpriemerne rýchle a jednoduché (medián životnosti 12,2 h oproti 51,5 h vo v2),
   - v2 má repozitáre so systematickým triedením cez labely, v ktorých je takmer každé issue jedinečné.
   - **Kontrola na rovnakých repozitároch:** v 7 pôvodných repozitároch (skupina A, 774 uzavretých issues) je pri dizajne v2 podiel CREATE→CLOSE iba **2,7 %** (v1: 15,0 %) a CREATE→COMMENT→CLOSE 11,5 % (v1: 18,5 %); medián životnosti je 41,2 h (v1: 12,2 h). Najväčší rozdiel je v psf/requests: CREATE→CLOSE 40,9 % vo v1 (najnovšie issues 2025–2026) oproti 0,8 % vo v2 (kohorta 2024).
   - Pokles teda nie je spôsobený iba výmenou repozitárov, ale hlavne **dizajnom vzorky a obdobím** (iné roky, iná zmes issues). Oddeliť tieto dva vplyvy sa z dát nedá (interpretácia).
2. **RQ2:** pri 24-násobne väčšej klasifikovanej vzorke sú rozdiely medzi typmi štatisticky významné aj pri `distinct_event_types`. Efekty však zostávajú malé a v rámci repozitárov takmer zanikajú (parciálne η² ≈ 0,01). Hlavný rozdiel je Question (menej udalostí), nie Bug vs. Feature ako vo v1.
3. **RQ3: interpretácia súvislosti.** Analýza prežitia, ktorá bola možná až vďaka otvoreným issues, ukazuje, že pri porovnaní issues rovnakého veku súvisí väčšia doterajšia aktivita s **rýchlejším** uzavretím v prvých týždňoch. Kladná korelácia z v1 je teda z veľkej časti efektom expozície. **Toto zistenie mení interpretáciu RQ3 z v1, nie jeho číselný výsledok.**
4. **Heterogenita:** pri 31 repozitároch je vidno, že sila súvislosti v RQ3 sa medzi projektmi veľmi líši (I² = 0,90), čo pri 7 repozitároch nebolo možné kvantifikovať.

## 5. Čo nemožno porovnávať priamo

- Dáta v1 obsahujú krížové odkazy (33 zo 4 257 udalostí). V v2 sú od 2026-11-26 tiež (druhý zber); čísla v2 v tejto správe ich zahŕňajú. Bez nich (prvý zber v2) bolo CREATE→CLOSE 2,1 %, CREATE→COMMENT→CLOSE 8,4 % a jedinečných 50,0 % issues; závery porovnania sa nemenia.
- Mediány životnosti a podiely vzorov v1 a v2 pochádzajú z odlišne vybraných populácií (najnovšie uzavreté vs. kohorta všetkých stavov). Rozdiel nie je zmenou v čase.
- Klasifikácia typov sa zmenila: 15 labelov oproti hierarchii pravidiel. Porovnanie ε² je iba orientačné.
- Skupina A vo v2 obsahuje rovnaké repozitáre ako v1, ale iné issues (kohorta 2024).
