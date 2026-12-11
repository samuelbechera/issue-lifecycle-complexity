# FINAL AUDIT REPORT: *Short, Diverse, and Shaped by the Repository* (paper_v2)

> **Poznámka 2026-11-25:** tento audit nezachytil chybu v interakcii s log t (RQ3). Platný stav je v `AUDIT_CHANGELOG.md`, časť „Oprava 2026-11-25“.

Dátum: 2026-11-13 · Auditované: `paper_v2/main.tex`, `main.pdf`, `tables/`, `figures/`, `references.bib`, `scripts/make_assets.py`.
Porovnané s: `extension_v2/analysis/scripts/*.py`, `src/build_patterns.py` (import), `extension_v2/src/*.py`, `extension_v2/results/**`, `extension_v2/data/processed/full/*.csv`.

## Výsledok: **READY WITH WARNINGS**

- Po opravách článok metodicky zodpovedá skriptom.
- Všetkých 317 automaticky overených číselných a konzistenčných tvrdení je správnych.
- PDF sa kompiluje bez chýb a hlavný text má 8,34 strany.
- Zostávajú štyri zdokumentované obmedzenia (sekcia 8). Žiadne z nich nie je chybou článku, ale čitateľ alebo autor o nich musí vedieť.

## 1. Postup

1. **Metodika:** riadok po riadku porovnanie sekcie IV so zdrojovým kódom (`METHODOLOGY_VERIFICATION.md`). Definície metrík boli reprodukované z uložených tokenov pre všetkých 4 827 uzavretých issues.
2. **Čísla:** skript `audit/verify_numbers.py`.
   - Ku každému číselnému tvrdeniu v texte a v tabuľkách priradí hodnotu z výsledkového súboru alebo opisný prepočet z `issue_metrics.csv`.
   - Kontroluje zaokrúhlenie, prítomnosť presného zápisu v zdroji článku a matematickú konzistentnosť.
   - Výstup: `NUMERICAL_VERIFICATION.csv`.
   - Kontrola pokrytia (`numeric_coverage.txt`) hľadá čísla v texte, ktoré žiadny riadok nekontroluje.
3. **Grafy a tabuľky:** pôvod (skript a CSV), konzistentnosť, vykreslenie a vizuálna kontrola všetkých strán.
4. **Rozsah:** presné meranie.
   - V kópii článku (scratch priečinok) boli vložené neviditeľné značky `\pdfsavepos` na začiatok Introduction a koniec Conclusion; dĺžka sa počíta v bodoch.
   - Strany 2–10 kópie sú textovo zhodné s `main.pdf` (9/9).
5. **Citácie:**
   - bibliografické údaje cez Crossref (14/14),
   - konzistencia aux/bib/bbl,
   - **obsahové tvrdenia o citovaných prácach** overené z ich textu alebo abstraktu: Crossref, Semantic Scholar, OpenAlex, verejné PDF.
6. **Integrita:** SHA-256 inventár originálov, kontrolné súčty dát, manifest analýzy, `git status`.

## 2. Metodické nezrovnalosti (všetky opravené v texte článku)

| ID | Nezrovnalosť | Správne podľa kódu |
|---|---|---|
| M1 | „5 225 closures **or reopenings**“ | 5 225 sú iba `closed`; 194 reopenings je v 43 524 lifecycle udalostiach |
| M2 | neúplný zoznam lifecycle udalostí | úplný zoznam (`common.LIFECYCLE`) |
| M3 | pomocné udalosti vrátane „references from other issues“ | v dátach je **0** udalostí `cross-referenced` (ani v surových JSONL); pomocné sú commit referencie, mentions, (un)subscriptions, odstránenie z projektu, konverzia z draftu, user blocking |
| M4 | `event_count` „excluding CREATE and CLOSE“ | REOPEN sa počíta; CREATE, finálne CLOSE, **skoršie CLOSE** a pomocné udalosti nie |
| M5 | vzor „of all lifecycle and auxiliary events“ | vzor obsahuje aj skoršie CLOSE tokeny |
| M6 | spracovanie diskusií a udalostí pred vytvorením neopísané | 65 diskusií ponechaných (konverzia pred `closed_at` pri 63); 2 udalosti pred vytvorením vynechané |
| M7 | „ε²“ | uložená hodnota = (H − k + 1)/(n − k) = **η²_H** |
| M8 | Cox CI „300 resamples“ | 300 iba primárny model; 200 pri PH kontrole, oneskoreniach a nestratifikovanom modeli |
| M9 | Holm „within each classification“ | cez 4 metriky v rámci klasifikácie |
| M10 | neuvedené jednotky času a moment cenzorovania | t v hodinách od vytvorenia; cenzorovanie v čase zberu timeline |
| M11 | zmiešaný model bez opisu orezania | životnosti < 1 min nastavené na 1 min |

Overené ako **správne** (bez zmeny):
- koniec v `closed_at` a zlúčenie ±5 s,
- vylúčenie udalostí po `closed_at`,
- poradie zhodných časov,
- životnosť iba pre uzavreté issues,
- cenzorovanie otvorených issues,
- KM,
- stratifikovaný Cox s kovariátom bez budúcej informácie,
- oneskorenia 1 h a 24 h, interakcia s log t,
- bootstrap repozitárov pri RQ1 a RQ3 korelácii (2 000),
- κ bootstrap (1 000),
- stratifikované permutačné testy,
- GEE (Poisson, exchangeable, robustné chyby, log1p(T)),
- metaanalýza DerSimonian–Laird.

## 3. Číselné nezrovnalosti

**V článku nebola nájdená žiadna nesprávna hodnota.** Všetkých 317 riadkov v `NUMERICAL_VERIFICATION.csv` je PASS.

| Oblasť | Riadky |
|---|---:|
| dataset a metodika | 48 |
| RQ1 | 54 |
| RQ2 | 90 |
| RQ3 | 78 |
| doplnkové analýzy | 16 |
| konzistentnosť tabuliek a grafov | 25 |
| prostredie a literatúra | 6 |

Medzi overenými údajmi:
- 5 682 / 4 827 / 855 / 72 472 / 31 / 2 657 / 2 542 / 2 285,
- všetky p-hodnoty, effect sizes, CI, ρ, HR a HR(t),
- súčty kategórií (4 827) a strát tabuľky I (5 682 / 4 827 / 855 / 72 472),
- percentá z počtov,
- hodnoty vnútri svojich CI.

**Kontrola pokrytia:** z 343 číselných tokenov v tele článku nezostal nepokrytý žiadny, ktorý by bol výsledkom. Zvyšok tvoria:
- časti už overených zápisov (p ≤ 0,0001, p ≥ 0,05),
- parameter grafu (90. percentil),
- čísla z literatúry (7 000, 20 000), overené samostatne.

Nezrovnalosti mimo článku (WARNING, nič sa nemenilo):
- **N1:** výstupy a reporty analýzy označujú η²_H ako `epsilon_squared` / ε² (napr. `rq2_sensitivity_by_classification.csv`, `RQ2_RESULTS.md`).
- **N2:** `RQ2_AUTOMATED_VALIDATION.md` §7 a `FINAL_ANALYSIS_REPORT.md` §14 uvádzajú „13–19 %“, správne je 12–19 %. Článok má správnu hodnotu; nezrovnalosť bola zistená už v predchádzajúcej kontrole.

## 4. Grafy a tabuľky

| Prvok | Zdroj | Výsledok |
|---|---|---|
| Tab. I | `issue_metrics.csv`, `events_v2.csv`, `rq3_km_summary.csv` | OK; súčty strát sedia |
| Tab. II | `rq1_top20_patterns.csv` | OK; podiel = n/4 827, podiel vnútri CI |
| Tab. III | `rq1_sensitivity_summary.csv` | OK |
| Tab. IV | `classifications_A_B.csv` (`consensus_merged`) + `issue_metrics.csv` | OK; 4 827 spolu |
| Tab. V | `rq2_sensitivity_by_classification.csv`, `rq2_gee_by_classification.csv` | OK; **hlavička opravená ε² → η²_H** |
| Tab. VI | `rq3_correlations.csv`, `rq3_summary.json` | OK |
| Tab. VII | `rq3_summary.json` | OK; HR vnútri CI |
| Obr. 1 | pôvodne `rq1_top20_patterns.csv` | **OPRAVENÉ:** stĺpcový graf duplikoval tabuľku II a po zmenšení bol stlačený. Nahradený grafom pokrytia top-k vzorov (2 reprezentácie, `issue_metrics.csv`), ktorý pridáva novú informáciu (dlhý chvost, citlivosť). Presunutý za prvú citáciu. |
| Obr. 2 | `issue_metrics.csv` + konsenzus | OK; os 0–22 pokrýva všetky boxy aj 90. percentily (max. 15) |
| Obr. 3 | `issue_metrics.csv` | OK; iba počty udalostí s n ≥ 20, 20+ zlúčené (ako v popise) |
| Obr. 4 | `rq3_per_repository_spearman.csv`, `rq3_summary.json` | OK; 30 repozitárov, pluggy vynechané (ako v popise) |
| Obr. 5 | `rq3_km_curves.csv`, `rq3_summary.json` | OK; KM prechádza 0,5 pri 127,4 h; HR(t) zo vzorca (1) |

Všetky osi sú popísané s jednotkami. Text je v PDF čitateľný (8 pt, Times), nič nie je odrezané ani nepreteká (0 overfull boxov).

## 5. Šablóna IEEE

Šablóna je zachovaná:
- `\documentclass[conference]{IEEEtran}` (trieda zo stiahnutej šablóny), US Letter (612 × 792 pt), dva stĺpce, Times,
- nadpisy s rímskymi číslicami, popisy tabuliek nad tabuľkou a obrázkov pod obrázkom, číslovanie Table I–VII a Fig. 1–5, citácie `[n]`, IEEEtran.bst.

Stav PDF:
- 0 chýb, 0 nedefinovaných odkazov, 0 overfull boxov.
- 9 underfull boxov: typografické, v dvojstĺpcovej sadzbe, bez viditeľného problému.
- Bez osamotených nadpisov.
- Strana 10 obsahuje iba referencie [6]–[14] (WARNING, kozmetické).

## 6. Citácie a bibliografia

- 14 zdrojov: všetky citované, každá citácia má položku, 0 nepoužitých a 0 duplicitných, poradie podľa prvej citácie.
- DOI a údaje: overené cez Crossref (14/14).
- **Tvrdenia o citovaných prácach** (nové v tomto audite):

| Zdroj | Pôvodné tvrdenie | Overenie | Výsledok |
|---|---|---|---|
| [1] Bissyandé | „adopted by only part … linked to popularity and activity“ | plný text (open-access PDF): „About 30% of the projects have issue trackers containing some issues“, „large correlation between the number of issues and the number of watchers and forks“ | spresnené |
| [2] Kikas | „improve lifetime prediction“ | abstrakt (OpenAlex): „dynamic and contextual features complement the predictive power of static ones“ | spresnené |
| [3] Giger | „fixed quickly or slowly from report attributes“ | abstrakt (OpenAlex) | potvrdené |
| [4] Zimmermann | „work practices behind them“ | abstrakt (Microsoft Research): charakteristika a dôvody znovuotvorenia z prieskumu | spresnené |
| [5] Poncin | „showed … assembled into process models“ | abstrakt (plný text TU/e): kombinovanie a párovanie udalostí z VCS, bug trackerov a mailov pre process mining | spresnené |
| [6] Cabot | „minority … bug, enhancement, question most frequent“ | abstrakt (Semantic Scholar): „label mechanism is scarcely used“; najčastejšie labely v abstrakte nie sú | **druhá časť odstránená** (NEOVERENÁ) |
| [7] Kalliamvakou | „personal or inactive … only part of the actual work“ | plný text: „Peril III: Most projects are inactive“, „Peril V: … personal“, aktivita mimo GitHubu | potvrdené |
| [8] Herzig | „about one third of the reports filed as bugs were not bugs“ | plný text: „more than 7,000 issue reports … 33.8% of all bug reports do not refer to corrective code maintenance“ | potvrdené, spresnené na 33,8 % |
| [9] Kallis | „predict bug, enhancement, or question“ | abstrakt: labeling z titulku a popisu; konkrétne triedy v abstrakte nie sú | spresnené |
| [12] Wessel | „Bots increasingly act in issue trackers“ | abstrakt: boti pri **pull requestoch**, 26 % z 351 projektov | **opravené** (2 miesta) |
| [10] [11] [13] [14] | citované iba ako metódy (KM, Cox, κ, GEE) | údaje cez Crossref | OK |

## 7. Rozsah

| Časť | Rozsah |
|---|---|
| PDF spolu | **10 strán** |
| hlavný text: Introduction → koniec Conclusion (vrátane obrázkov a tabuliek v ňom) | **8,34 strany** |
| strana 1 | 1,04 stĺpca: ľavý stĺpec od Introduction + pravý stĺpec pod titulom |
| strany 2–8 | 7 celých strán |
| strana 9 | 1,65 stĺpca, koniec Conclusion v pravom stĺpci pri y = 312,5 pt |
| výška textu | 672 pt |
| referencie | 0,31 strany (strany 9–10) |
| Data Availability | nezapočítané (nemerané; asi 6 riadkov) |

Požiadavka 7–10 strán je **splnená**. Skracovanie ani rozširovanie nie je potrebné.

## 8. Zostávajúce obmedzenia (WARNING)

1. **Manuálna validácia klasifikácie nebola vykonaná.** Presnosť typov je neznáma. Článok to otvorene uvádza a nepoužíva zhodu klasifikátorov ako dôkaz presnosti.
2. **Cross-reference udalosti v dátach chýbajú** (0 aj v surových timeline). Príčina NEOVERENÁ: môže ísť o správanie API pri zbere alebo o filtrovanie. Netýka sa `event_count` ani výsledkov RQ2/RQ3, iba vzorov a `pattern_length`. Článok to uvádza v metodike aj v threats. Odporúčanie: pri ďalšom zbere skontrolovať, či timeline API vracia `cross-referenced`.
3. **Názov veľkosti efektu v analytických výstupoch** (`epsilon_squared`) nezodpovedá vzorcu (η²_H). Článok je správny; reporty v `extension_v2/analysis/` sa podľa pravidiel auditu nemenili.
4. **Strana 10** obsahuje iba časť referencií (kozmetické).

## 9. Zoznam opráv

27 zmien v `main.tex` (C1–C27), 2 zmeny v `make_assets.py`, aktualizácia README a poznámka v `ARTICLE_QUALITY_REPORT.md`. Podrobne v `AUDIT_CHANGELOG.md`.

**Zhrnutie nájdených a opravených problémov:**

| Kategória | Nájdené | Opravené |
|---|---:|---:|
| metodické nepresnosti (M1–M11) | 11 | 11 |
| nepresné tvrdenia o literatúre | 8 | 8 |
| príliš silné alebo nepresné formulácie v texte | 5 | 5 |
| obrázky (duplicita, čitateľnosť, umiestnenie) | 2 | 2 |
| **spolu v článku** | **26** | **26** |
| problémy mimo článku (N1, N2, cross-reference, strana 10) | 4 | 0 (zdokumentované) |

## 10. Integrita

| Kontrola | Výsledok |
|---|---|
| 87 pôvodných súborov (`data/`, `src/`, `paper/`, `presentation/`, …) | SHA-256 nezmenené |
| spracované dáta `extension_v2/data/processed/full` | `CHECKSUMS.sha256` OK |
| 114 analytických výstupov | zhodné s `analysis_manifest.json` |
| súbory v `extension_v2` mimo `paper_v2` zmenené počas tvorby článku a auditu | 0 |
| `git status` | iba `?? extension_v2/`; žiadny commit, staging, push ani reset |
| nové sťahovanie z GitHubu | žiadne. Sieť sa použila iba na metadáta citácií: Crossref, Semantic Scholar, OpenAlex, verejné PDF. |
| zmazané súbory | žiadne |

**Aktualizácia 2026-11-26:** príčina chýbajúcich cross-reference udalostí je overená: fine-grained token ich API nevracia (test 0/34), klasický token áno (34/34). Druhý zber doplnil 7 245 krížových odkazov vytvorených pred prvým zberom (`crossrefs_v2.csv`); s kontrolou bez tokenu sa zhoduje vo všetkých 120 issues. Zmeny čísel: `AUDIT_CHANGELOG.md`, časť „Oprava 2026-11-26“.
