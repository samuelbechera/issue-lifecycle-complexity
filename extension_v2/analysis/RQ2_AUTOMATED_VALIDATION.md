# RQ2: AUTOMATED VALIDATION OF THE ISSUE-TYPE CLASSIFICATION (bez manuálneho označovania)

**RQ2 (bezo zmeny):** How does issue lifecycle complexity differ across different issue types?

Skript: `analysis/scripts/a09_rq2_automated_validation.py` (je súčasťou `run_all.py`). Výsledky: `results/rq2_validation/`. Grafy: `figures/rq2_validation/`.

> **Dôležité.** Zhoda dvoch automatických klasifikátorov **nie je** manuálna validácia ani presnosť. Nevytvorili sa žiadne ľudské anotácie a voči ground truth sa neuvádza precision, recall ani F1, pretože nezávislé správne označenia neexistujú. Natívne GitHub issue types slúžia ako **autoritatívna, ale riedka referenčná skupina** typov priradených maintainermi. Nie sú nezávislou validáciou a pokrývajú iba 143 issues z 8 repozitárov.

## 1. Dve klasifikácie

| | Klasifikátor A (pôvodný, `a04_rq2.py`) | Klasifikátor B (nový, nezávisle implementovaný) |
|---|---|---|
| vstupy | natívny typ, labely, prefix názvu | labely a názov issue; **natívny typ nepoužíva** |
| reprezentácia labelov | celé názvy, explicitný zoznam regexov (napr. `kind/bug`, `C-bug`) | **tokeny** (rozdelené na slová, camelCase, bez emoji) a vlastné lexikóny typov |
| názov issue | iba prefix (`Bug:`, `[feat]`, `ENH:`) | prefix **a kľúčové slová v celom názve** (crash, error, add support, how, ?, …), slabší dôkaz |
| rozhodovanie | prvý platný zdroj v hierarchii (natívny > label > názov) | **súčet dôkazov:** label 3, prefix 2, slová 1 (max. 2 na typ); typ sa priradí iba pri skóre ≥ 2 **a** odstupe ≥ 1 |
| negácia | iba explicitné pravidlo `question/not a bug` | všeobecne: tokeny za `not/no/invalid/wontfix` sa ignorujú |
| proposal / RFC / idea | nejednoznačné (Unknown) | Feature (zámerne odlišné rozhodnutie) |
| Unknown | missing alebo ambiguous | missing (žiadny dôkaz) alebo ambiguous (nízke skóre alebo remíza) |

B sa opiera o rovnaké surové informácie (labely, názov), ale iný postup. Ich zhoda preto meria **robustnosť voči pravidlám klasifikácie**, nie správnosť. Chyby spoločné obom (napríklad nesprávne nastavený label maintainerom) sa touto analýzou odhaliť nedajú.

B priradil typ 3 402 issues (60 %). Z nich je 3 099 podložených labelom, 222 prefixom a iba 81 výhradne kľúčovými slovami. 913 issues zostalo nejednoznačných a 1 367 bez dôkazu, teda **neisté issues sa nepriraďujú nasilu**.

## 2. Zhoda klasifikátorov

| Porovnanie | n | Zhoda | Cohenovo κ | 95 % CI κ (bootstrap repozitárov) |
|---|---:|---:|---:|---|
| A (rozšírená) vs. B, všetky issues vrátane Unknown | 5 682 | 90,6 % | **0,868** | 0,813–0,910 |
| A vs. B, iba issues s typom v oboch | 3 101 | 97,3 % | 0,958 | 0,922–0,985 |
| A bez natívneho kroku vs. B | 5 682 | 92,0 % | 0,887 | 0,834–0,924 |
| A vs. B iba so silným dôkazom (label alebo prefix) | 5 682 | 91,9 % | 0,886 | 0,829–0,929 |
| A: typ z labelu vs. typ z prefixu názvu (maintainer vs. reportér) | 655 | 93,1 % | 0,883 | 0,730–0,933 |

**Predpoklady κ:** rovnaké kategórie v oboch klasifikátoroch, nezávislé hodnotenia toho istého issue. Druhý predpoklad je splnený iba čiastočne, pretože A aj B čítajú tie isté labely. κ je preto **horná hranica** zhody, ktorú by dali skutočne nezávislé metódy. Interval spoľahlivosti z bootstrapu repozitárov zohľadňuje závislosť issues v rámci repozitárov.

Posledný riadok je najbližšie k nezávislej kontrole. Label priraďuje maintainer, prefix píše reportér, a pri 655 issues, ktoré majú oba signály, sa zhodujú v 93 % (κ = 0,88). Ani to však nie je manuálna validácia.

**Confusion matrix A × B:** `results/rq2_validation/confusion_A_vs_B.csv`, graf `figures/rq2_validation/rq2_confusion_A_vs_B.png`.

## 3. Natívne typy ako referenčná skupina (nie ground truth)

| Klasifikátor (bez natívnych typov) | Referenčné issues | S typom | Pokrytie | Presná zhoda s natívnym typom | Zhoda po zlúčení Feature+Enhancement |
|---|---:|---:|---:|---:|---:|
| A (labely > názov) | 143 | 72 | 50 % | 66,7 % | **100 %** |
| A iba labely | 143 | 66 | 46 % | 66,7 % | **100 %** |
| B | 143 | 87 | 61 % | 64,4 % | 92 % |

- Celý presný nesúlad A vzniká **v jednom repozitári**: syncthing má 22 issues s natívnym typom *Feature* a zároveň labelom *enhancement*. Je to nekonzistencia samotného projektu medzi dvoma oficiálnymi označeniami, nie chyba klasifikátora.
- Referenčná skupina je malá, pochádza z 8 repozitárov (najväčší má 38 %) a pokrýva hlavne Bug, Feature a Enhancement. **Neumožňuje odhadnúť presnosť pre Documentation, Question ani Other.**
- Matice: `confusion_native_vs_A_nonnative.csv`, `confusion_native_vs_B.csv`.

## 4. Kategórie s najväčšou neistotou

| Kategória | n (A) | B súhlasí | B: Unknown | B: iný typ | Pozitívna zhoda A–B | Najväčší podiel jedného repozitára |
|---|---:|---:|---:|---:|---:|---:|
| **Feature** | 256 | 80,9 % | 9,8 % | 9,4 % | **0,72** | 27 % |
| Other | 334 | 97,3 % | 1,5 % | 1,2 % | 0,84 | 33 % |
| Enhancement | 343 | 87,2 % | 8,2 % | 4,7 % | 0,86 | 16 % |
| Question | 243 | 93,0 % | 4,1 % | 2,9 % | 0,89 | 33 % |
| Documentation | 200 | 97,0 % | 2,5 % | 0,5 % | 0,92 | 17 % |
| Bug | 1 873 | 94,3 % | 4,0 % | 1,7 % | **0,96** | 9 % |

Graf: `figures/rq2_validation/rq2_agreement_per_category.png`.

**Najneistejšia je hranica Feature / Enhancement / „proposal“.** 101 issues, ktoré A nechal ako Unknown, B označil ako Feature (hugo 32, golang 24, pytest 15; najmä labely `proposal`). 22 A-Feature sú v B Enhancement. Kategória Other je v B širšia: B tam zaraďuje 76 A-Unknown a 24 A-Bug z keycloak, kde issues majú súčasne labely typu bug aj task.

**Najspoľahlivejšie** sú Bug, Documentation a Question.

## 5. Citlivosť výsledkov RQ2 na klasifikáciu

Populácia sú uzavreté issues; testujú sa typy s n ≥ 20, Unknown je vylúčené. ε² je z Kruskal–Wallis, parciálne η² zo stratifikovaného testu v rámci repozitárov (metóda v1). Holm platí cez 4 metriky v rámci variantu. Plné výsledky: `rq2_sensitivity_by_classification.csv`, `rq2_gee_by_classification.csv`, počty typov `type_counts_closed_by_classification.csv`.

| Klasifikácia | n | ε² event_count | ε² distinct | ε² event_count bez labelov | Parciálne η² (event_count) | Stratifikované p bez labelov (Holm) |
|---|---:|---:|---:|---:|---:|---:|
| A pôvodná (rozšírená) | 2 706 | 0,062 | 0,085 | 0,013 | 0,010 | 0,043 |
| A iba labely | 2 473 | 0,068 | 0,092 | 0,014 | 0,010 | 0,044 |
| **B alternatívna** | 2 835 | 0,058 | 0,090 | 0,011 | 0,012 | 0,021 |
| B iba silný dôkaz | 2 759 | 0,055 | 0,084 | 0,012 | 0,009 | 0,043 |
| **konsenzus A = B** | 2 538 | 0,060 | 0,090 | 0,014 | 0,010 | 0,114 |
| jednoznačné labely (A aj B) | 2 334 | 0,067 | 0,096 | 0,016 | 0,009 | 0,087 |
| A, Feature+Enhancement zlúčené | 2 706 | 0,060 | 0,082 | 0,013 | 0,010 | 0,027 |
| B, Feature+Enhancement zlúčené | 2 835 | 0,057 | 0,089 | 0,011 | 0,012 | 0,010 |
| **konsenzus, Feature+Enhancement zlúčené (odporúčané)** | 2 542 | 0,057 | 0,087 | 0,013 | 0,010 | 0,066 |
| iba natívne typy | 44 | — | — | — | — | — |

Pri natívnych typoch má n ≥ 20 iba Bug (44 uzavretých), takže test nie je možný. Opisne: medián event_count je Bug 6, Enhancement 8 (n = 10), Feature 7 (n = 7), Other 13,5 (n = 6).

**Pomer počtu udalostí oproti Bug** (GEE Poisson, zhluk = repozitár, kontrola log(1 + životnosť)):

| Klasifikácia | Question vs. Bug | Bez labelov | Feature vs. Bug | Bez labelov |
|---|---|---|---|---|
| A pôvodná | 0,83 (0,73–0,94) | 0,84 (0,74–0,94) | 0,79 (0,62–1,00) | 0,78 (0,62–0,98) |
| A iba labely | 0,84 (0,74–0,96) | 0,85 (0,73–0,99) | 0,79 (0,62–1,02) | 0,78 (0,60–1,01) |
| B alternatívna | 0,81 (0,72–0,92) | 0,88 (0,77–1,00) | 0,92 (0,77–1,10) | 1,03 (0,80–1,32) |
| B silný dôkaz | 0,83 (0,74–0,94) | 0,87 (0,78–0,97) | 0,94 (0,78–1,12) | 1,06 (0,81–1,38) |
| konsenzus | 0,85 (0,75–0,95) | 0,87 (0,79–0,97) | 0,81 (0,66–0,99) | 0,79 (0,62–1,01) |
| jednoznačné labely | 0,86 (0,78–0,96) | 0,86 (0,76–0,99) | 0,82 (0,68–1,01) | 0,79 (0,61–1,04) |

**Zlúčená úroveň (Feature/Enhancement vs. Bug):**

| Klasifikácia | Question vs. Bug | Bez labelov | Feature/Enhancement vs. Bug | Bez labelov |
|---|---|---|---|---|
| A zlúčené | 0,83 (0,73–0,94) | 0,84 (0,74–0,94) | 0,79 (0,61–1,03) | 0,79 (0,68–0,92) |
| B zlúčené | 0,81 (0,72–0,92) | 0,87 (0,76–1,00), p = 0,044 | 0,90 (0,76–1,06) | 0,96 (0,79–1,16) |
| konsenzus zlúčené | 0,85 (0,76–0,95) | 0,87 (0,79–0,97) | 0,83 (0,71–0,97) | 0,81 (0,72–0,92) |

Grafy: `figures/rq2_validation/rq2_effect_sizes_by_classification.png`, `rq2_question_vs_bug_by_classification.png`.

**Čo je robustné voči klasifikácii:**
1. Veľkosť efektu typu je stabilná: ε² = 0,055–0,068 pre event_count a 0,082–0,096 pre distinct (9 variantov).
2. V rámci repozitárov je efekt typu stále **veľmi malý** (parciálne η² 0,009–0,012 pre event_count, 0,015–0,019 pre distinct).
3. **Bez labelových udalostí** ε² vo všetkých variantoch klesne na 0,011–0,016. Stratifikovaný test je hraničný alebo nevýznamný (Holm p 0,010–0,114).
4. **Question < Bug** vo všetkých 9 testovateľných klasifikáciách (pomer 0,81–0,86). 95 % CI vylučuje 1 všade okrem jediného prípadu, B s jemnými kategóriami bez labelových udalostí (0,88; 0,77–1,00; p = 0,052). Na zlúčenej úrovni CI vylučuje 1 aj v B (0,87; 0,76–1,00; p = 0,044).
5. Poradie mediánov: Question má najmenej udalostí vo všetkých variantoch (medián 3, bez labelov 1–2).

**Čo robustné nie je:**
- **Feature (alebo Feature/Enhancement) < Bug:** v A a v konsenze je hraničné až významné (napríklad konsenzus zlúčené 0,83; 0,71–0,97). V B však zaniká na jemnej (0,92–1,06) aj zlúčenej úrovni (0,90–0,96, nevýznamné). Výsledok teda **závisí od pravidiel klasifikácie** a nie je robustný.
- Výsledok závisí od toho, ako sa zaraďujú „proposals“ a hranica Feature/Enhancement. Táto kategória je zároveň najneistejšia (sekcia 4).

## 6. Odporúčanie pre článok

**Primárna klasifikácia: konsenzus A = B na úrovni s kategóriami Bug, Feature/Enhancement (zlúčené), Documentation, Question, Other a Unknown.** Rozšírenú klasifikáciu A uviesť ako citlivostný variant.

Dôvody:
- Konsenzus obsahuje iba issues, na ktorých sa zhodnú dva odlišne skonštruované postupy, takže neisté prípady zostávajú v Unknown. Je to 2 538 uzavretých issues (53 %).
- Zlúčenie Feature+Enhancement odstraňuje najneistejšiu hranicu (pozitívna zhoda 0,72). S natívnymi typmi sa zlúčená úroveň zhoduje v 100 % (A) a 92 % (B).
- Celkové efekty (ε², parciálne η²) sú vo všetkých variantoch prakticky rovnaké, takže voľba klasifikácie celkový záver nemení, iba ho robí obhájiteľnejším.
- **Upozornenie:** v konsenze vychádza aj Feature/Enhancement < Bug, ale v klasifikácii B tento rozdiel nie je. V článku ho preto **netreba prezentovať ako zistenie**, iba ako výsledok citlivý na klasifikáciu. Ako robustné uvádzať iba Question < Bug a malý celkový efekt.

**Primárna metrika:** event_count a distinct_event_types (kvôli porovnateľnosti s v1). **Povinná citlivostná metrika:** varianty bez labelových udalostí, pretože labely sú zároveň zdrojom typu aj počítanou udalosťou.

## 7. Aké závery o RQ2 sa dajú obhájiť bez manuálnej validácie

**Obhájiteľné (s uvedením obmedzení):**
1. Pri automatickej klasifikácii založenej na explicitných labeloch a prefixoch sú rozdiely v komplexite medzi typmi **malé**. V rámci repozitárov vysvetľuje typ približne 1–2 % variability v poradiach a po odstránení labelových udalostí efekt takmer zaniká.
2. Issues typu **Question** majú konzistentne menej lifecycle udalostí ako Bug (približne o 13–19 %). Tento výsledok je stabilný naprieč šiestimi klasifikáciami a dvoma definíciami metriky.
3. Výsledky sa nemenia pri prechode medzi dvoma nezávisle implementovanými klasifikátormi (κ = 0,87). **Závery teda nie sú artefaktom konkrétnych pravidiel.**

**Neobhájiteľné bez manuálnej validácie:**
- presnosť klasifikácie (precision, recall, F1) a podiel chybne zaradených issues,
- tvrdenia o issues **bez** explicitného typového signálu (43–47 % uzavretých issues je Unknown a chýbajú nenáhodne podľa repozitára),
- jemné rozlíšenie Feature vs. Enhancement a robustný rozdiel Feature vs. Bug,
- tvrdenie, že labely zodpovedajú skutočnému obsahu issue. Herzig et al. (2013) uvádzajú 33,8 % chybne klasifikovaných bug reportov a túto mieru nevieme overiť.

**Navrhovaná formulácia do článku:** *„Issue types were derived automatically from explicit maintainer labels and reporter title prefixes. Two independently implemented classifiers agreed on 90.6 % of issues (Cohen's κ = 0.87, 95 % repository-bootstrap CI 0.81–0.91), and the label-based types agreed with the sparse maintainer-assigned GitHub issue types in all cases once Feature and Enhancement are merged. Because no manual ground truth is available, classification accuracy is unknown, and the RQ2 results apply to issues with an explicit type signal.“*
