# RQ1: What are the most common lifecycle patterns of GitHub issues?

Skript: `analysis/scripts/a03_rq1.py`. Výsledky: `results/rq1/`. Grafy: `figures/rq1/`.
Populácia: **uzavreté issues (n = 4 827)**, vzory `CREATE → … → CLOSE` podľa pravidiel v2 (METRIC_DEFINITIONS.md). Otvorené issues (855) sú v sekcii 6 osobitne, pretože ich vzor ešte nie je ukončený.

**Aktualizácia 2026-11-26:** vzory obsahujú aj krížové odkazy (`CROSS_REFERENCE`) z druhého zberu (`src/collect_crossrefs_v2.py`, `src/build_crossrefs_v2.py`). Prvý zber ich neobsahoval, lebo fine-grained token ich API nevracia. Výsledky bez nich sú v sekcii 7 (variant „bez krížových odkazov“) a v sekcii 7a.

## 1. Najčastejšie vzory

| # | Vzor | Issues | Podiel | 95 % CI (bootstrap repozitárov) | Repozitáre |
|---:|---|---:|---:|---|---:|
| 1 | CREATE→COMMENT→CLOSE | 382 | 7,9 % | 4,3–12,1 % | 22 |
| 2 | CREATE→LABEL→LABEL→COMMENT→CLOSE | 200 | 4,1 % | 1,5–7,6 % | 16 |
| 3 | CREATE→LABEL→COMMENT→CLOSE | 174 | 3,6 % | 1,7–5,6 % | 15 |
| 4 | CREATE→COMMENT→COMMENT→CLOSE | 100 | 2,1 % | 1,0–3,1 % | 17 |
| 5 | CREATE→CLOSE | 80 | 1,7 % | 1,0–2,4 % | 20 |
| 6 | CREATE→LABEL→COMMENT→COMMENT→CLOSE | 67 | 1,4 % | 0,5–2,4 % | 15 |
| 7 | CREATE→LABEL→LABEL→COMMENT→COMMENT→CLOSE | 50 | 1,0 % | 0,4–2,0 % | 13 |
| 8 | CREATE→LABEL→CLOSE | 42 | 0,9 % | 0,3–1,5 % | 10 |

Prvé vzory s krížovým odkazom sú na 19. a 20. mieste: CREATE→CROSS_REFERENCE→CLOSE (18) a CREATE→CROSS_REFERENCE→COMMENT→CLOSE (17).

Úplný zoznam: `rq1_top20_patterns.csv`, `rq1_pattern_frequencies.csv`. Graf: `figures/rq1/rq1_top_patterns.png`.

**Pokrytie:**

| Najčastejšie vzory | Podiel uzavretých issues |
|---|---:|
| top-1 | 7,9 % |
| top-2 | 12,1 % |
| top-5 | 19,4 % |
| top-10 | 24,1 % |
| top-20 | 28,5 % |

Intervaly spoľahlivosti z bootstrapu repozitárov sú široké. Zastúpenie vzorov silne závisí od toho, ktoré repozitáre sú vo vzorke (sekcia 4).

## 2. Osobitne sledované vzory

| Vzor | Issues | Podiel | Poradie |
|---|---:|---:|---:|
| CREATE→CLOSE (žiadna udalosť pred uzavretím) | 80 | 1,7 % | 5 |
| CREATE→COMMENT→CLOSE | 382 | 7,9 % | 1 |
| CREATE→LABEL→CLOSE | 42 | 0,9 % | 8 |
| CREATE→COMMENT→COMMENT→CLOSE | 100 | 2,1 % | 4 |
| akýkoľvek vzor s REOPEN | 133 | 2,8 % | v 29 repozitároch |
| akýkoľvek vzor s CONVERT_TO_DISCUSSION | 63 | 1,3 % | v 10 repozitároch |

- **Vzory so znovuotvorením** sú takmer všetky jedinečné. Žiadny vzor s REOPEN sa nevyskytuje viac ako raz (`rq1_reopen_patterns_top10.csv`).
- **Konverzie na Discussions** majú stabilnú podobu: CREATE→LOCK→CONVERT_TO_DISCUSSION→CLOSE (20), prípadne s predchádzajúcim LABEL (11) alebo COMMENT (8).
- Ďalšie 2 z 65 konverzií nemajú v timeline udalosť `convert` pred `closed_at`.

## 3. Dlhý chvost

| Ukazovateľ | Hodnota |
|---|---:|
| rôzne vzory | **2 907** (bez krížových odkazov 2 657) |
| vzory, ktoré sa vyskytujú iba raz | 2 679 (92 % vzorov) |
| issues s jedinečným vzorom | **55,5 %** (bez krížových odkazov 50,0 %) |
| vzory s ≥ 5 issues | 72 |
| priemerná dĺžka vzoru (tokeny) | 11,7 |

Rozdelenie frekvencií má typický tvar dlhého chvosta (`figures/rq1/rq1_long_tail.png`): niekoľko častých vzorov a tisíce jedinečných.

## 4. Rozdiely medzi repozitármi

- **Test:** repozitár × (top-5 vzorov + ostatné), χ² = 2 339, df = 150, permutačné p = 0,0005 (2 000 permutácií), **Cramérovo V = 0,31**. Repozitáre sa v zastúpení najčastejších vzorov líšia stredne silno.
- **Podiel jedinečných vzorov** sa pohybuje od 34 % (fmt, spring-boot) po 94 % (rust-lang/rust) a 96 % (elasticsearch).
- **Najčastejší vzor v repozitári** sa líši: CREATE→COMMENT→CLOSE vo fmt (37 %), flask (34 %) a prettier (26 %); CREATE→LABEL→LABEL→COMMENT→CLOSE v syncthing (36 %); CREATE→LABEL→MILESTONE→CLOSE v spring-boot (15 %); CREATE→LOCK→CONVERT_TO_DISCUSSION→CLOSE v httpx (19 %).
- Heatmapa repozitár × 10 najčastejších vzorov: `figures/rq1/rq1_heatmap_repository_patterns.png`.

**Interpretácia:** vzor odráža najmä pracovný postup repozitára (automatické a manuálne labely, míľniky, boti) a až potom typ práce na issue. Repozitáre s rozsiahlym triedením cez labely (elasticsearch, keycloak, rust, pandas) majú takmer každé issue jedinečné.

## 5. Jazykové strata (doplnková analýza; skupina B, 4 repozitáre na stratum)

| Stratum | Uzavreté | Rôzne vzory | Jedinečné | Top-5 | Najčastejší vzor (podiel) |
|---|---:|---:|---:|---:|---|
| C++ | 690 | 431 | 56,2 % | 25,9 % | CREATE→COMMENT→CLOSE (14,5 %) |
| Go | 722 | 491 | 63,9 % | 25,1 % | CREATE→LABEL→LABEL→COMMENT→CLOSE (12,2 %) |
| Java | 704 | 519 | 69,7 % | 16,3 % | CREATE→LABEL→MILESTONE→CLOSE (4,1 %) |
| JavaScript/TypeScript | 688 | 412 | 53,8 % | 28,1 % | CREATE→COMMENT→CLOSE (15,4 %) |
| Python | 641 | 441 | 62,1 % | 21,1 % | CREATE→LABEL→COMMENT→CLOSE (10,3 %) |
| Rust | 608 | 470 | 69,6 % | 12,5 % | CREATE→LABEL→LABEL→COMMENT→CLOSE (5,9 %) |

Rozdiely medzi stratami sú menšie než rozdiely medzi repozitármi v rámci strata (sekcia 4). Napríklad Go: caddy 20 % CREATE→COMMENT→CLOSE, syncthing 36 % CREATE→LABEL→LABEL→COMMENT→CLOSE. **Pri 4 projektoch na jazyk sa z týchto údajov nedá usudzovať o jazykových ekosystémoch.**

## 6. Otvorené issues (osobitne)

855 otvorených issues má 740 rôznych neukončených sekvencií (82 % jedinečných, priemerne 19,4 tokenu). Najčastejšie sú CREATE→(OPEN) (16) a CREATE→LABEL→LABEL→(OPEN) (13). S uzavretými vzormi ich nemožno priamo porovnávať, pretože ich životný cyklus ešte neskončil.

## 7. Citlivostná analýza

| Variant | Rôzne vzory | Jedinečné | Top-2 | Top-5 | Najčastejší vzor | Jaccard top-5 / top-10 s hlavným |
|---|---:|---:|---:|---:|---|---:|
| hlavný (v2) | 2 907 | 55,5 % | 12,1 % | 19,4 % | CREATE→COMMENT→CLOSE | 1,00 / 1,00 |
| pravidlá v1 (koniec = posledné `closed`) | 2 936 | 56,1 % | 12,0 % | 19,4 % | CREATE→COMMENT→CLOSE | 0,67 / 0,82 |
| bez MENTION/SUBSCRIBE | 2 674 | 50,2 % | 12,5 % | 20,6 % | CREATE→COMMENT→CLOSE | 1,00 / 0,82 |
| bez všetkých pomocných udalostí | 1 929 | 34,0 % | 14,7 % | 25,2 % | CREATE→COMMENT→CLOSE | 1,00 / 0,82 |
| zlúčené opakovania | 2 333 | 43,0 % | 24,2 % | 28,4 % | **CREATE→LABEL→COMMENT→CLOSE** | 0,43 / 0,33 |
| bez M/S + zlúčené opakovania | 1 928 | 34,2 % | 27,7 % | 32,6 % | **CREATE→LABEL→COMMENT→CLOSE** | 0,43 / 0,33 |
| konverzia na diskusiu ako 1 token | 2 906 | 55,5 % | 12,1 % | 19,4 % | CREATE→COMMENT→CLOSE | 1,00 / 1,00 |
| zhodné časy abecedne | 2 913 | 55,6 % | 12,1 % | 19,4 % | CREATE→COMMENT→CLOSE | 1,00 / 1,00 |
| bez krížových odkazov (prvý zber) | 2 657 | 50,0 % | 12,8 % | 21,2 % | CREATE→COMMENT→CLOSE | 1,00 / 0,82 |
| zhodné časy náhodne (200×) | 2 953–2 976 | ≈ 56,7 % | 12,1 % | 19,4 % | CREATE→COMMENT→CLOSE vo všetkých 200 | 1,00 / 0,82 (medián) |

Graf: `figures/rq1/rq1_sensitivity.png`.

**Stabilné:**
- CREATE→COMMENT→CLOSE a CREATE→LABEL(→LABEL)→COMMENT→CLOSE patria vo všetkých variantoch medzi tri najčastejšie vzory.
- Poradie najčastejších vzorov nezávisí od poradia udalostí so zhodným časom (200/200 permutácií), od pravidla konca (v1 alebo v2) ani od spracovania diskusií.

**Závislé od reprezentácie:**
- Či je na prvom mieste CREATE→COMMENT→CLOSE alebo CREATE→LABEL→COMMENT→CLOSE, závisí od toho, či sa zlučujú opakované udalosti.
- Veľkosť dlhého chvosta závisí od reprezentácie: podiel jedinečných vzorov je 34–57 % a pokrytie top-5 je 19–33 %.

## 7a. Krížové odkazy

- Druhý zber (26. 11. 2026, klasický token): časové osi všetkých 5 682 issues, ponechaných 7 245 krížových odkazov vytvorených pred pôvodným zberom (64 neskorších vyradených), 62 % z pull requestov.
- 2 003 uzavretých issues (41,5 %) má pred uzavretím aspoň jeden krížový odkaz (spolu 3 705); presne týmto issues sa zmenil vzor.
- Bez krížových odkazov je top-5 rovnakých vzorov v rovnakom poradí; krížové odkazy predlžujú chvost (jedinečné 50,0 % → 55,5 %).
- Kontrola bez tokenu (`a10_crossref_check.py`, 120 issues) to predpovedala: 49 % (95 % CI 38–60 %) náhodných uzavretých issues s krížovým odkazom, horná hranica podielu jedinečných vzorov ≈ 62 %. Druhý zber sa s ňou zhoduje vo všetkých 120 issues (252 odkazov; `a11_crossref_agreement.py`).
- Metriky zložitosti (počet udalostí, typy) ani modely prežívania sa nemenia, lebo krížové odkazy sú pomocné udalosti.

## 8. Odpoveď na RQ1

Najčastejšie vzory sú **krátke sekvencie s komentármi a labelmi**: CREATE→COMMENT→CLOSE (7,9 %), CREATE→LABEL→LABEL→COMMENT→CLOSE (4,1 %) a CREATE→LABEL→COMMENT→CLOSE (3,6 %). Ich celkové zastúpenie je však malé:
- 5 najčastejších vzorov pokrýva iba 19 % uzavretých issues,
- viac ako polovica issues (55,5 %) má jedinečný vzor,
- CREATE→CLOSE bez akejkoľvek aktivity tvorí iba 1,7 %.

Zastúpenie vzorov sa výrazne líši medzi repozitármi (V = 0,31). Prvé miesto a veľkosť chvosta závisia od toho, ako sa reprezentujú opakované a pomocné udalosti.

**Rozdiel oproti v1** (V1_V2_COMPARISON.md): vo v1 pokrývali CREATE→COMMENT→CLOSE a CREATE→CLOSE spolu 33,5 % issues, v2 len 10,5 %. Rozdiel pretrváva aj v tých istých 7 repozitároch: v skupine A je pri dizajne v2 podiel CREATE→CLOSE 3,6 % oproti 15,0 % vo v1. Najpravdepodobnejšie vysvetlenie je preto dizajn vzorky a obdobie. v1 obsahovala najnovšie uzavreté issues, ktoré sú nadpriemerne krátke a jednoduché; v2 obsahuje náhodnú kohortu z roku 2024 vrátane dlhšie žijúcich issues (interpretácia).
