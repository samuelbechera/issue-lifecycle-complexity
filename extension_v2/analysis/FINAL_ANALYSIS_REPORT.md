# FINAL ANALYSIS REPORT: Issue Lifecycle Complexity in Open-Source GitHub Projects (dataset v2)

Autor výskumu: Samuel Bechera · Analýza: 2026-11-13 · Stav: **na posúdenie autorom** (nový článok sa nepíše).

Výskumné otázky (bezo zmeny, iba tri):
- **RQ1:** What are the most common lifecycle patterns of GitHub issues?
- **RQ2:** How does issue lifecycle complexity differ across different issue types?
- **RQ3:** Is issue lifecycle complexity associated with issue lifetime?

Doplnkové analýzy (24/48 h, dôvody uzavretia, repozitáre a jazyky, citlivosť, cenzorovanie) **nie sú výskumnými otázkami**.

Podrobnosti: [DATA_AUDIT](DATA_AUDIT.md) · [METRIC_DEFINITIONS](METRIC_DEFINITIONS.md) · [RQ1](RQ1_RESULTS.md) · [RQ2](RQ2_RESULTS.md) · [RQ3](RQ3_RESULTS.md) · [SUPPLEMENTARY](SUPPLEMENTARY_ANALYSES.md) · [V1_V2](V1_V2_COMPARISON.md) · [REPRODUCIBILITY](REPRODUCIBILITY.md)

## 1. Dataset

- **31 repozitárov:** 24 nových vybraných podľa vopred stanovených kritérií (6 jazykov × 4) a 7 pôvodných.
- **Issues:** náhodne ≤ 200 na repozitár (seed 20261112) z kohorty issues **vytvorených v roku 2024**, všetky stavy.
- **5 682 issues:** 4 827 uzavretých a 855 otvorených. Otvorené sú cenzorované v čase zberu 12. – 13. 11. 2026, po 681–1 047 dňoch sledovania.
- **79 717 timeline udalostí** (72 472 z prvého zberu + 7 245 krížových odkazov z druhého zberu 26. 11. 2026), bez textov a bez loginov ľudí. Prvý zber s fine-grained tokenom krížové odkazy neobsahoval; druhý zber s klasickým tokenom ponechal iba odkazy vytvorené pred prvým zberom. Zhoduje sa s kontrolou bez tokenu vo všetkých 120 issues.
- Dôvody uzavretia: completed 3 467, not_planned 1 339, duplicate 21.
- Implementácia rekonštrukcie bola overená reprodukciou všetkých 681 vzorov a metrík v1.

## 2. Metriky

- **Hlavné metriky komplexity** (rovnaké ako vo v1): `event_count` (lifecycle udalosti pred koncom) a `distinct_event_types`.
- **Doplnkové metriky:** `pattern_length`, `pattern_diversity` (entropia), `reopen_count`, `comment_count`.
- **Citlivostné metriky:** bez labelových udalostí, bez botov, metriky podľa v1.
- **Koniec životného cyklu:** `closed_at`. Udalosti po ňom sa do komplexity nepočítajú; dvojité uzavretia v okne ±5 s sa zlučujú.
- **Hlavná životnosť:** `closed_at − created_at` (variant v1 ako kontrola).

## 3. Metodika

| Otázka | Hlavná metóda | Zohľadnenie repozitára | Citlivosť |
|---|---|---|---|
| RQ1 | frekvencie, pokrytie, dlhý chvost; CI bootstrapom repozitárov | χ² s permutáciou + Cramérovo V; vzory po repozitároch | 8 reprezentácií + 200 náhodných poradí zhodných časov |
| RQ2 | Kruskal–Wallis + ε², Dunn + Holm; 3 oddelené zdroje typov × 2 úrovne | stratifikovaný test v1 + parciálne η²; GEE Poisson (zhluk = repozitár) | bez labelových udalostí, úroveň klasifikácie, natívne typy, labely, rozšírená |
| RQ3 | Spearman (+ Pearson) s CI; KW vzorových skupín; **Kaplan–Meier, časovo premenný Cox** | súhrnné ρ v rámci repozitárov, metaanalýza (náhodné efekty), zmiešaný model, stratifikovaný Cox + bootstrap repozitárov | životnosť v1, bez diskusií, skupiny A/B, bez botov a labelov, leave-one-repo-out, oneskorenie 1 h a 24 h, kontrola PH |

Holmova korekcia platí v rámci rodín testov. Všetky analýzy sú observačné.

## 4. Výsledky RQ1

- Najčastejší vzor je **CREATE→COMMENT→CLOSE** (7,9 %; 95 % CI 4,3–12,1 %).
- Nasledujú CREATE→LABEL→LABEL→COMMENT→CLOSE (4,1 %), CREATE→LABEL→COMMENT→CLOSE (3,6 %), CREATE→COMMENT→COMMENT→CLOSE (2,1 %) a CREATE→CLOSE (1,7 %).
- Top-5 pokrýva **19,4 %** uzavretých issues. Vzorov je 2 907 a **55,5 % issues má jedinečný vzor** (bez krížových odkazov 2 657 a 50,0 %, rovnaká top-5 v rovnakom poradí).
- Krížový odkaz pred uzavretím má 2 003 uzavretých issues (41,5 %).
- REOPEN sa vyskytuje v 2,8 % issues (každý vzor jedinečný), konverzia na diskusiu v 1,3 %.
- Repozitáre sa v zastúpení vzorov líšia (Cramérovo V = 0,31, permutačné p = 0,0005); podiel jedinečných vzorov je 34–96 %.
- **Stabilné:** CREATE→COMMENT→CLOSE je prvý vo všetkých reprezentáciách bez zlučovania opakovaní a pri všetkých 200 náhodných poradiach zhodných časov.
- **Citlivé:** pri zlučovaní opakovaní sa na prvé miesto dostáva CREATE→LABEL→COMMENT→CLOSE. Veľkosť chvosta je 34–57 % jedinečných issues.

## 5. Výsledky RQ2 (predbežné, automatická klasifikácia)

- Typ sa podarilo určiť pri 57 % issues (v1: 16,9 %). Pokrytie sa podľa repozitára pohybuje od 3 % do 97 %.
- Natívne typy (143) umožňujú iba opisnú analýzu.
- Medzi 6 typmi sú **významné, ale malé rozdiely:** event_count ε² = 0,062, distinct ε² = 0,085, Holm p < 10⁻³⁰.
- Rozdiel tvorí hlavne **Question** s menším počtom udalostí (medián 3 oproti 5 pri Bug) a Feature (pomer počtu udalostí 0,79 oproti Bug v GEE).
- **V rámci repozitárov** vysvetľuje typ iba 1–2 % variability (parciálne η²).
- **Bez labelových udalostí** klesne ε² na 0,013 a stratifikované testy nie sú významné.
- Validácia: hárok s 300 issues je pripravený, ale ešte nebol vyplnený.
- **Automatizovaná validácia** ([RQ2_AUTOMATED_VALIDATION](RQ2_AUTOMATED_VALIDATION.md)):
  - nezávisle implementovaný klasifikátor B sa s A zhoduje v 90,6 % (κ = 0,87; bootstrap repozitárov 0,81–0,91),
  - natívne typy (referencia, nie ground truth) sa s A zhodujú v 100 % po zlúčení Feature+Enhancement,
  - v 9 klasifikáciách zostáva celkový efekt malý a **Question < Bug robustné**; **Feature < Bug robustné nie je**,
  - odporúčaná klasifikácia: konsenzus A = B so zlúčenými Feature+Enhancement.

## 6. Výsledky RQ3

- **Korelácia (uzavreté):** ρ = **0,53** (event_count; 95 % CI bootstrapom repozitárov 0,47–0,58) a 0,38 (distinct). V rámci repozitárov 0,49 a 0,36.
- **Metaanalýza:** 0,51 (0,43–0,57), I² = 0,90, predikčný interval 0,07–0,78.
- **Vzorové skupiny:** časté krátke vzory majú medián 1,4–4,5 h, ostatné 119,0 h. ε² = 0,17, parciálne η² v rámci repozitárov = 0,16.
- **Prežitie:** KM medián všetkých issues je 127 h (5,3 dňa); medián iba uzavretých (51,5 h) ho podceňuje.
- **Časovo premenný Cox** (stratifikovaný, bez budúcej informácie): HR = **2,07** (1,91–2,29) na +1 log1p(doterajšie udalosti). Pri oneskorení 24 h HR = 1,33 (1,21–1,44).
- **Vek issue (opravené 2026-11-25):** HR je nad 1 v každom okne veku (4,48 v prvej hodine; 1,77–2,23 do roka; 1,44 po roku), vzťah sa neobracia. Nesie ho nedávna aktivita: udalosti posledných 30 dní HR 2,70, staršie 0,98.

## 7. Doplnkové analýzy

- **24/48 h:**
  - 36 % issues sa uzavrie do 24 h a 42 % do 48 h.
  - Prvý komentár od niekoho iného než autora prichádza v mediáne po 19,8 h.
  - Pri issues otvorených v landmarku má skorá aktivita takmer nulovú predikčnú hodnotu (HR 1,09; C = 0,52). Skorá aktivita botov súvisí s rýchlejším uzavretím (HR 1,37–1,41).
- **Dôvody uzavretia:**
  - not_planned sa uzatvárajú rýchlejšie (medián 14,3 h oproti 71,2 h) a s mierne nižšou komplexitou, ale ε² ≤ 0,015.
  - Podiel not_planned je 0–62 % podľa repozitára, čo ukazuje na prax maintainerov.
- **Repozitáre a jazyky:**
  - Repozitáre sa líšia vo všetkom; KM medián životnosti je 1,1 h až 8 696 h.
  - Jazyky (testy na úrovni repozitárov, n = 24) sa nelíšia (p = 0,21–0,77). Issue-level log-rank je pre jazyky zavádzajúci.

## 8. Porovnanie v1 a v2

- **Stabilné:**
  - najčastejší vzor,
  - dlhý chvost,
  - ρ (0,50 → 0,53), ρ v rámci repozitárov (0,42 → 0,49),
  - efekt vzorových skupín v rámci repozitárov (η² 0,157 → 0,159),
  - absencia robustného a veľkého rozdielu medzi typmi.
- **Zmenené:**
  - podiel jednoduchých vzorov: CREATE→CLOSE 15,0 % → 2,1 %; aj v tých istých 7 repozitároch iba 3,6 %, takže ide o efekt dizajnu a obdobia,
  - pokrytie typmi (16,9 % → 57 %),
  - **interpretácia RQ3:** korelácia je do veľkej miery efektom expozície.
- Úplná tabuľka: V1_V2_COMPARISON.md.

## 9. Štatistická významnosť

Takmer všetky testy sú pri n ≈ 2 700–5 700 vysoko významné (p < 10⁻¹⁰). **Významnosť tu sama osebe nehovorí nič o praktickej dôležitosti.** Rozhodujúce sú veľkosti efektov a ich stabilita po zohľadnení repozitára.

Nevýznamné výsledky:
- rozdiely typov bez labelových udalostí po stratifikácii,
- jazyky na úrovni repozitárov,
- Spearman ρ v psf/requests,
- multivariačné landmark efekty okrem botov.

## 10. Efektové veľkosti (súhrn)

| Analýza | Efekt | Hodnotenie |
|---|---|---|
| RQ1: repozitár × vzor | Cramérovo V = 0,32 | stredný |
| RQ2: typ × event_count / distinct | ε² = 0,06 / 0,08; parciálne η² = 0,01 / 0,02 | malý; v rámci repozitárov zanedbateľný |
| RQ2: bez labelových udalostí | ε² = 0,013 | zanedbateľný |
| RQ3: event_count × životnosť | ρ = 0,53 (v rámci repozitárov 0,49) | stredný až silný |
| RQ3: vzorové skupiny | ε² = 0,17; parciálne η² = 0,15 | stredný |
| RQ3: Cox (aktivita do t) | HR = 2,07 (oneskorenie 24 h: 1,33) | podstatný, časovo premenný |
| Landmark 24 h | HR = 1,09; C-index 0,52 | zanedbateľná predikčná hodnota |
| Dôvod uzavretia × komplexita | ε² ≤ 0,015 | zanedbateľný |

## 11. Limity

- Vzorka repozitárov je účelová (rámec ≥ 10 000 hviezd a kritériá K1–K8), nie náhodná vzorka GitHubu.
- 4 repozitáre na jazyk neumožňujú záver o jazykoch.
- Klasifikácia typov je automatická a nevalidovaná. Typy chýbajú nenáhodne.
- Metriky zachytávajú zaznamenanú aktivitu na GitHube, nie úsilie ani prácu mimo GitHubu.
- `state_reason` odráža prax maintainerov.
- Jedna kohorta (2024) a jeden snapshot; labely a typy sú aktuálne v čase zberu, nie historické.
- Predpoklad PH je porušený; HR sa preto uvádza aj po oknách veku issue.

## 12. Threats to validity

- **Konštrukčná validita:**
  - Labely sú zároveň zdrojom typu aj počítanou udalosťou (RQ2).
  - Pomocné udalosti a reprezentácia opakovaní menia vzory (RQ1).
  - Krížové odkazy pochádzajú z druhého zberu o dva týždne neskôr; odkazy zo zdrojov zmazaných alebo skrytých medzi zbermi chýbajú.
  - 10,5 % udalostí pochádza od botov.
  - Záverečná aktivita pri uzavretí zvyšuje HR (riešené oneskorením).
- **Interná validita:**
  - Repozitár je silný confounder (riešené stratifikáciou, zhlukovaním, metaanalýzou).
  - Korelácia celkového počtu udalostí so životnosťou je ovplyvnená expozíciou (riešené časovo premenným Coxom a landmark analýzou).
- **Externá validita:** populárne, aktívne open-source projekty v 6 jazykoch, rok 2024; nemožno zovšeobecniť na GitHub ani na jazykové ekosystémy.
- **Validita záverov:**
  - Veľa testov (Holm v rámci rodín, nie naprieč RQ).
  - Veľká vzorka robí aj triviálne efekty významnými.
  - Bootstrap s 30–31 zhlukmi je primeraný, ale nie presný.

## 13. Interpretácia

Životné cykly GitHub issues sú **väčšinou krátke, ale veľmi rozmanité** a ich podobu určuje hlavne pracovný postup repozitára.

**Typ issue** komplexitu takmer nevysvetľuje, ak sa zohľadní repozitár a odčíta triedenie labelmi.

**Súvislosť komplexity so životnosťou** existuje, no z veľkej časti preto, že dlhšie otvorené issues majú viac času nazbierať udalosti. Pri porovnaní issues rovnakého veku platí:
- väčšia aktivita zodpovedá rýchlejšiemu uzavretiu v každom veku issue (opravené 2026-11-25; tvrdenie o obrátení vzťahu bolo chybou výpočtu),
- súvislosť nesie nedávna aktivita (posledných 30 dní), staršie udalosti s uzavretím nesúvisia.

Toto je interpretácia observačných dát, nie kauzálne tvrdenie.

## 14. Odpovede na výskumné otázky

- **RQ1:** Najčastejšie sú krátke vzory s komentárom alebo labelmi pred uzavretím: CREATE→COMMENT→CLOSE (7,9 %), CREATE→LABEL(→LABEL)→COMMENT→CLOSE a CREATE→COMMENT→COMMENT→CLOSE. Pokrývajú však iba menšinu issues: top-5 tvorí 19 % a viac ako polovica issues (55,5 %) má jedinečný vzor. Zastúpenie vzorov sa výrazne líši podľa repozitára a čiastočne závisí od reprezentácie udalostí.
- **RQ2:** Komplexita sa medzi automaticky určenými typmi líši iba málo. Jediný rozdiel stabilný naprieč 9 klasifikáciami a dvoma definíciami metriky je, že Question issues majú približne o 13–19 % menej udalostí ako Bug. Ostatné rozdiely sú malé, závislé od pravidiel klasifikácie a v rámci repozitárov a bez labelových udalostí takmer zanikajú. Neexistuje dôkaz veľkého rozdielu medzi typmi. Platí iba pre issues s explicitným typovým signálom; presnosť klasifikácie bez manuálnej validácie nie je známa.
- **RQ3:** Áno. Komplexita súvisí so životnosťou stredne silno (ρ = 0,53), konzistentne v rámci repozitárov, ale s veľkou heterogenitou medzi nimi. Pri zohľadnení času a cenzorovania súvisí väčšia doterajšia aktivita s rýchlejším uzavretím v každom veku issue (HR 2,07); súvislosť nesie nedávna aktivita, nie dlhá história. Súvislosť je observačná, nie kauzálna.

## Kvalita výsledkov pre novú verziu článku

**Áno, s tromi podmienkami:**
1. **RQ2** bez manuálnej validácie prezentovať s automatizovanou validáciou (dva nezávislé klasifikátory, κ = 0,87, natívne typy ako referencia) a so zúženými tvrdeniami (RQ2_AUTOMATED_VALIDATION §7). Ako robustné uvádzať iba malý celkový efekt a rozdiel Question < Bug.
2. **Interpretáciu RQ3** treba v článku postaviť na analýze prežitia s časovo premennou aktivitou, nie iba na Spearmanovej korelácii.
3. **Porovnanie s v1** treba opísať ako zmenu dizajnu vzorky, nie ako zmenu správania projektov v čase.
