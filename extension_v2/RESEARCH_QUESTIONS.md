# RESEARCH QUESTIONS: rozšírená štúdia

Stav: **odporúčanie, nie finálne rozhodnutie.** Finálnu sadu schvaľuje autor (A-RQ1 až A-RQ3).

## 1. Pôvodné RQ (zachovávajú sa bezo zmeny znenia)

- **RQ1:** What are the most common lifecycle patterns of GitHub issues?
- **RQ2:** How does issue lifecycle complexity differ across different issue types?
- **RQ3:** Is issue lifecycle complexity associated with issue lifetime?

V rozšírení sa každá z nich zodpovie **na novej kohortovej vzorke** a porovná sa s pôvodným výsledkom (replikácia). Zmení sa metóda, nie otázka:

| RQ | Čo sa mení v metóde | Prečo |
|---|---|---|
| RQ1 | odhady per repozitár, stabilita top-k naprieč repozitármi, citlivosť na poradie zhodných timestampov | 23,6 % vzorov závisí od poradia; repozitáre sa výrazne líšia |
| RQ2 | hierarchická klasifikácia + validácia; model so zohľadnením repozitára a expozície; varianta bez labelových udalostí | 83,1 % Unknown; label typu je počítaná udalosť |
| RQ3 | časovo premenný Cox model s cenzorovaním; meta-analýza per repozitár. Spearman zostáva ako replikácia. | vzorka podmienená uzavretím; expozičný confounding |

## 2. Hodnotenie navrhovaných nových RQ

| Kandidát | Vedecký prínos | Dostupnosť dát | Prekryv s pôvodnými RQ | Riziko | Odporúčanie |
|---|---|---|---|---|---|
| **RQ4:** How is early issue activity associated with subsequent issue lifetime? | **vysoký.** Rieši hlavnú slabinu RQ3 (smer a expozícia) landmark dizajnom. Priamo nadväzuje na Kikas et al. (2016), ale s opisným, nie predikčným cieľom. | dobrá: timestamps udalostí sú pri všetkých issues; potrebný je nový kohortový zber (pôvodný risk set 24 h je iba 298 issues, v requests 13) | čiastočný s RQ3, ale **komplementárny**: RQ3 = celý život, RQ4 = pevné okno | stredné: boti v prvých hodinách, malé risk sety v rýchlych repozitároch | **zaradiť (primárna nová RQ)** |
| **RQ5:** How do issue lifecycle patterns differ across programming language ecosystems? | stredný. Zaujímavé pre externú validitu. | dobrá pre opis; **slabá pre inferenciu**, pretože pri 4 repozitároch na jazyk je n = 4 na úrovni jazyka | veľký s RQ1 (vzory) a s porovnaním repozitárov | **vysoké:** jazyk sa nedá oddeliť od projektu, takže hrozí nadinterpretácia | **nezaraďovať ako samostatnú RQ.** Porovnanie ekosystémov reportovať ako heterogenitu v rámci RQ1, RQ3 a RQ4 (forest ploty, meta-regresia) a výslovne ho označiť ako exploračné. |
| **RQ6:** How are closure reasons associated with issue lifecycle complexity? | **vysoký.** Pôvodný článok ako hlavnú nejasnosť uvádza, že CREATE→CLOSE (15 %) môže byť vyriešené, zamietnuté aj duplikát. RQ6 to rozlíši. | **výborná:** sonda našla ne-null `state_reason` pri 100 % vzorkovaných uzavretých issues kohorty 2024 vo všetkých repozitároch (CLOSURE_REASONS_PLAN §3). Obmedzenie: podiel `not_planned` je 0–65 % podľa konvencie repozitára. | malý: nová dimenzia (výsledok uzavretia), ktorú pôvodné RQ nemajú | stredné: `not_planned` môžu nastavovať boti (stale); `null` treba interpretovať opatrne | **zaradiť.** Podmienka pokrytia ≥ 80 % je podľa sondy splnená. Analýza musí byť stratifikovaná podľa repozitára. |

## 3. Odporúčaná finálna sada

1. **RQ1–RQ3** v pôvodnom znení (replikácia a rozšírenie).
2. **RQ4:** *How is early issue activity (first 24 and 48 hours) associated with subsequent issue lifetime?*
3. **RQ5 (prečíslovaná pôvodná RQ6):** *How are closure reasons associated with issue lifecycle patterns and complexity?*
4. Porovnanie ekosystémov a repozitárov je **prierezová analýza heterogenity** naprieč RQ1, RQ3–RQ5, nie samostatná RQ.

**Prečo nie všetkých šesť:** krátky konferenčný článok (IEEE, 6–10 strán) unesie 4–5 RQ. Pri šiestich by každá dostala menej ako stranu a jazyková RQ by pri 4 repozitároch na jazyk nepriniesla obhájiteľný inferenčný záver.

## 4. Hypotézy (na zváženie, ak autor chce konfirmačný rámec)

Odporúčam formulovať ich **iba pre RQ4** a zapísať ich do SAP pred zberom:
- **H4a:** Vyšší počet ne-autorských komentárov v prvých 24 h súvisí s *vyšším* hazardom uzavretia po 24 h (rýchla odozva → rýchlejšie vyriešenie). Alternatívne smer opačný (zložité issues vyvolávajú diskusiu). Test je obojstranný, smer sa necháva otvorený.
- **H4b:** Súvislosť je heterogénna medzi repozitármi (τ² > 0).

Ostatné RQ zostávajú **exploračné a opisné**, čo zodpovedá pôvodnému článku.

## 5. Rozhodnutia pre autora

- **A-RQ1:** schváliť sadu RQ1–RQ5 (s RQ5 = dôvody uzavretia)?
- **A-RQ2:** ponechať jazyk ako prierezovú dimenziu, alebo trvať na samostatnej RQ? Ak samostatná, odporúčam 5–6 repozitárov na jazyk, teda 30–36 nových repozitárov, čo je viac než cieľ 20–30.
- **A-RQ3:** konfirmačné hypotézy pre RQ4 áno alebo nie?
