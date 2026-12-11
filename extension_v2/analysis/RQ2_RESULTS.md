# RQ2: How does issue lifecycle complexity differ across different issue types?

Skript: `analysis/scripts/a04_rq2.py`. Výsledky: `results/rq2/`. Grafy: `figures/rq2/`.

> **Stav: všetky typy sú odvodené automaticky a výsledky sú PREDBEŽNÉ.** Manuálna validácia sa zatiaľ nevykonala. Validačný hárok s 300 issues je pripravený a neobsahuje žiadne vymyslené označenia (sekcia 6).

## 1. Klasifikácia: tri oddelené zdroje

| Zdroj | Pravidlo | Všetky issues s typom | Uzavreté s typom |
|---|---|---:|---:|
| **natívny GitHub issue type** | `issue.type`: bug → Bug, feature → Feature, enhancement/Suggestion → Enhancement, task/Tracking Issue → Other | 143 (2,5 %) | 67 |
| **labely** | explicitný zoznam pravidiel nad vyčistenými názvami labelov (`a04_rq2.py`, `LABEL_RULES`); nie generické predpony, pretože napríklad `T-compiler` v rust je tím a `feature: …` v hugo je oblasť | 2 973 (52 %) | 2 473 |
| **rozšírená** | natívny typ > labely > prefix v názve (`Bug:`, `[feat]`, `ENH:`, `DOC:`, `QST:`; golang `pkg:` sa neráta) | 3 249 (57 %) | **2 706 (56 %)** |

- **Rozdelenie „Unknown“:** pri rozšírenej klasifikácii nemá 2 291 issues žiadny signál (missing) a 142 má nejednoznačný signál (ambiguous), napríklad konflikt labelov alebo `proposal`/`RFC`. Obe skupiny sú uložené oddelene (`issue_types_v2.csv`).
- **Aplikované mapovanie labelov** na kontrolu autorom: `label_mapping_rules_applied.csv` (pravidlo, počet issues, repozitáre).
- **Pokrytie podľa repozitára** sa líši od 3 % (flask) a 4 % (netty) po 96–97 % (syncthing, mypy) (`rq2_coverage_by_repository.csv`, `figures/rq2/rq2_type_coverage.png`). Typy teda chýbajú **nenáhodne**: závisia od toho, či repozitár používa typové labely.

**Uzavreté issues podľa rozšírenej klasifikácie (jemná úroveň):** Bug 1 578 · Other 291 · Enhancement 264 · Question 238 · Documentation 177 · Feature 158 · Unknown 2 121.
**Natívny typ samostatne:** iba Bug (44 uzavretých) má n ≥ 20, takže pre natívne typy nie je možný žiadny test. Výsledky sú iba opisné (`rq2_descriptives.csv`).

## 2. Opisné štatistiky (uzavreté issues, rozšírená klasifikácia)

| Typ | n | Repozitáre | Najväčší podiel jedného repozitára | event_count medián (Q1–Q3) | distinct medián | bez labelov medián |
|---|---:|---:|---:|---|---:|---:|
| Bug | 1 578 | 26 | 8 % | 5 (3–9) | 2 | 2 |
| Feature | 158 | 14 | 30 % | 4 (3–7) | 2 | 2 |
| Enhancement | 264 | 17 | 20 % | 6 (3–9) | 2 | 2 |
| Documentation | 177 | 25 | 15 % | 5 (3–9) | 3 | 3 |
| Question | 238 | 13 | 34 % | **3 (1–4)** | 2 | **1** |
| Other | 291 | 16 | 37 % | 6 (2–10) | 3 | 2 |
| Unknown | 2 121 | 31 | 8 % | 3 (1–6) | 2 | 2 |

Graf: `figures/rq2/rq2_complexity_by_type.png`.

## 3. Testy

Kruskal–Wallis cez typy s n ≥ 20 (Unknown vylúčené), Holmova korekcia cez 5 metrík v rámci každého zdroja a úrovne, ε² ako veľkosť efektu. Stratifikovaný test podľa repozitára používa metódu v1: CMH mean-score so stratifikovanou permutáciou (2 000 permutácií), parciálne η² v rámci repozitárov.

**Rozšírená klasifikácia, jemná úroveň (6 typov, n = 2 706):**

| Metrika | H(5) | Holm p | ε² | Stratifikované Holm p | Parciálne η² (v rámci repozitárov) |
|---|---:|---:|---:|---:|---:|
| event_count | 171,6 | < 10⁻³⁰ | 0,062 | 0,0025 | 0,010 |
| distinct_event_types | 233,2 | < 10⁻⁴⁵ | 0,085 | 0,0025 | 0,017 |
| pattern_length | 191,0 | < 10⁻³⁵ | 0,069 | 0,0025 | 0,012 |
| comment_count | 40,3 | < 10⁻⁶ | 0,013 | 0,29 | 0,002 |
| event_count_nolabel | 40,4 | < 10⁻⁶ | 0,013 | 0,086 | 0,004 |

Klasifikácia iba podľa labelov a zlúčená úroveň Feature/Enhancement dávajú prakticky rovnaký obraz: ε² 0,066–0,092 pri hlavných metrikách a stratifikované testy pri `comment_count` a `event_count_nolabel` nevýznamné (`rq2_kruskal.csv`).

**Dunn (Holm), event_count:** rozdiel je hlavne v **Question** (menej udalostí) oproti Bug, Other, Enhancement, Documentation a Feature (Holm p < 0,001), plus Bug > Feature (p = 0,012). Pri `event_count_nolabel` zostáva iba Question < Bug, Other, Enhancement, Documentation (`rq2_dunn.csv`).

**Model so zhlukovaním podľa repozitára** (GEE Poisson, exchangeable, robustné chyby; kontrola log(1 + životnosť); referencia Bug; `rq2_gee_poisson.csv`):

| Typ vs. Bug | Pomer počtu udalostí (95 % CI) | p | Bez labelových udalostí (95 % CI) | p |
|---|---|---:|---|---:|
| Feature | 0,79 (0,62–1,00) | 0,047 | 0,78 (0,62–0,98) | 0,035 |
| Enhancement | 0,79 (0,58–1,08) | 0,14 | 0,80 (0,67–0,94) | 0,009 |
| Documentation | 0,90 (0,75–1,09) | 0,30 | 0,95 (0,76–1,18) | 0,63 |
| Question | 0,83 (0,73–0,94) | 0,004 | 0,84 (0,74–0,94) | 0,004 |
| Other | 0,92 (0,63–1,36) | 0,68 | 0,98 (0,74–1,31) | 0,91 |

## 4. Mätúce faktory

- **Labely ako udalosti.** Klasifikované issues majú medián 5 udalostí, neklasifikované 3. Po odstránení LABEL/UNLABEL majú obe skupiny medián 2 (`rq2_classified_vs_unknown.csv`). Typ určený labelom teda znamená aj to, že issue bolo triedené. ε² pri `event_count` klesne z 0,062 na 0,013 bez labelových udalostí. Rovnaký problém uvádzal už článok v1 (111/115 klasifikovaných issues malo udalosť LABEL).
- **Repozitár.** V rámci repozitárov vysvetľuje typ iba 1–2 % variability v poradiach komplexity (parciálne η²). Väčšina rozdielov medzi typmi v súhrnných dátach je spôsobená tým, ktoré repozitáre prispievajú ktorými typmi. Napríklad Other je zo 37 % z jedného repozitára a Question z 34 %.
- **Nenáhodné chýbanie typov** (sekcia 1): výsledky platia iba pre issues s explicitným typovým signálom.

## 5. Citlivostné varianty klasifikácie

| Varianta | Typy (n ≥ 20) | n | ε² event_count | ε² distinct |
|---|---:|---:|---:|---:|
| natívne typy | 1 | 44 | — | — |
| labely, jemná úroveň | 6 | 2 473 | 0,068 | 0,092 |
| labely, Feature+Enhancement | 5 | 2 473 | 0,066 | 0,090 |
| rozšírená, jemná úroveň | 6 | 2 706 | 0,062 | 0,085 |
| rozšírená, Feature+Enhancement | 5 | 2 706 | 0,060 | 0,082 |

Úroveň a zdroj klasifikácie výsledok prakticky nemenia. Mení ho však **definícia metriky** (s labelmi alebo bez nich) a **zohľadnenie repozitára**.

## 6. Validácia (pripravená, nevykonaná)

- Pracovný hárok: `results/rq2/validation/classification_validation_template.xlsx` (aj `.csv`), **300 issues**, stratifikovaný výber so seedom 20261112:

  | Stratum | Vybrané | Populácia |
  |---|---:|---:|
  | natívny typ | 40 | 67 |
  | labely: Bug | 40 | 1 420 |
  | labely: Feature, Enhancement, Documentation, Question, Other | po 20 | — |
  | prefix v názve | 40 | 191 |
  | nejednoznačné | 30 | 109 |
  | bez signálu | 50 | 2 012 |

- Stĺpce `manual_type`, `manual_confidence`, `manual_unknown_reason`, `manual_notes` a `reviewer_id` sú **prázdne** a každý riadok je `unverified`.
- Hodnotiteľ uloží vyplnenú kópiu ako `classification_validation_reviewed.xlsx`. `a04_rq2.py` potom automaticky vypočíta precision, recall, F1 a confusion matrix po zdrojoch. Pri dvoch hodnotiteľoch je potrebné doplniť κ.
- **Kým sa validácia nevykoná, presnosť klasifikácie nie je známa.**

## 7. Odpoveď na RQ2 (predbežná)

Medzi automaticky odvodenými typmi sú **štatisticky významné, ale malé rozdiely** v komplexite (ε² 0,06–0,09). Prakticky ide najmä o to, že **Question** issues majú menej udalostí (medián 3 oproti 5 pri Bug) a Feature issues mierne menej ako Bug (pomer 0,79).

Rozdiely sa zmenšujú takmer na nulu, keď sa:
- zohľadní repozitár (parciálne η² 0,01–0,02),
- vylúčia labelové udalosti (ε² 0,013; stratifikované testy nevýznamné).

Výsledok je v súlade s opatrným záverom v1 („no robust evidence“). Väčšia vzorka umožňuje rozdiely zachytiť, ale sú malé a do veľkej miery odrážajú repozitár a samotné triedenie cez labely. Výsledok zostáva predbežný až do manuálnej validácie.

## 8. Automatizovaná validácia klasifikácie (doplnené 2026-11-13)

Podrobne: [RQ2_AUTOMATED_VALIDATION.md](RQ2_AUTOMATED_VALIDATION.md). Bez manuálneho označovania a bez vymyslených anotácií.

- **Druhý, nezávisle implementovaný klasifikátor B** (tokeny a skórovanie dôkazov, bez natívnych typov) sa s pôvodným A zhoduje v 90,6 % issues: **κ = 0,87** (bootstrap repozitárov 0,81–0,91). Pri issues s typom v oboch je zhoda 97,3 %. Ide o zhodu dvoch automatických postupov na rovnakých labeloch, nie o presnosť.
- **Natívne typy ako referenčná skupina** (143 issues, nie ground truth): A sa s nimi zhoduje v 67 % presne a v 100 % po zlúčení Feature+Enhancement; B v 64 % a 92 %. Presný nesúlad tvorí 22 issues zo syncthing, kde si natívny typ a label navzájom odporujú.
- **Najneistejšie kategórie:** Feature (pozitívna zhoda 0,72) a hranica Feature/Enhancement/„proposal“. Najspoľahlivejšie sú Bug (0,96), Documentation (0,92) a Question (0,89).
- **Citlivosť RQ2 (9 klasifikácií):**
  - celkový efekt typu je stabilný a malý: ε² 0,055–0,068 pre event_count, parciálne η² ≈ 0,01,
  - bez labelových udalostí ε² 0,011–0,016,
  - **Question < Bug je robustné** (pomer 0,81–0,87 vo všetkých variantoch),
  - **Feature (Feature/Enhancement) < Bug robustné nie je**, pretože v B zaniká.
- **Odporúčaná klasifikácia pre článok:** konsenzus A = B na úrovni Bug, Feature/Enhancement, Documentation, Question, Other a Unknown (2 542 uzavretých issues s typom). Variant A rozšírená ako citlivostný. Metriky vždy aj bez labelových udalostí.
