# REPOSITORY COMPARISON PLAN: samostatná analýza a porovnanie repozitárov

Stav: **návrh.** Nič sa zatiaľ nepočítalo na nových dátach.

## 1. Prečo

Pôvodná štúdia ukázala, že repozitár je silný faktor. Efekt repozitára na životnosť je ε² = 0,177, takmer rovnaký ako stratifikovaný efekt vzoru (partial η² = 0,157). Medián životnosti sa líši 190-násobne: 1,5 h vo flask a 284 h v pluggy. Dva z piatich hlavných vzorov pochádzajú na 84 % a 79 % z jediného repozitára. Výsledok „za všetky issues“ tak môže byť zmesou veľmi odlišných pracovných postupov (Simpsonov paradox). V2 preto každý repozitár najskôr opíše samostatne a až potom ich porovná.

## 2. Profil repozitára (jedna tabuľka a jeden riadok na repozitár)

Všetky metriky sa počítajú na rovnakej kohorte (issues vytvorené v kohortovom okne) a pri rovnakom snapshote.

| Blok | Metrika | Poznámka |
|---|---|---|
| Veľkosť | issues v kohorte (populácia), vybraté issues (*n*), počet udalostí (retrieved, counted) | |
| Komplexita | priemer, medián a IQR `event_count` a `distinct_event_types` | v1-kompatibilná definícia |
| Životnosť | **Kaplan–Meierov medián** životnosti s 95 % CI, podiel uzavretých do 24 h, 48 h, 30 d a 1 roka | pri otvorených issues nie je medián uzavretých správny ukazovateľ; uvádza sa iba citlivostne |
| Vzory | top-5 vzorov s podielom; počet rôznych vzorov; podiel unikátnych | |
| Typy | rozdelenie podľa H1–H7 + podiel `missing` vs. `ambiguous` | CLASSIFICATION_PLAN |
| Dôvody uzavretia | podiel completed / not_planned / duplicate / null | CLOSURE_REASONS_PLAN |
| Aktivita vs. životnosť | Spearman ρ s 95 % bootstrap CI (iba uzavreté); HR z Cox modelu pre `ev_24h` na risk sete 24 h | |
| Skorá odozva | KM medián `ttfc_nonauthor`, podiel issues s komentárom do 24 h | |
| Pracovné postupy | podiel issues s labelom; s natívnym typom; s assignee; konverzia na diskusiu; uzamknutie po uzavretí; podiel udalostí od botov; prítomnosť šablón | **iba opisné** charakteristiky, nie kritériá výberu |
| Komunita | počet unikátnych reportérov (hash), podiel reportérov s `author_association` ∈ {MEMBER, OWNER, COLLABORATOR} | |
| Kontext | jazyk, hviezdičky, vek repozitára, licencia | z metadát |

Výstupy: `results/repository_profiles.csv` a „small multiples“ grafy (jeden panel na repozitár) pre KM krivky a top vzory.

## 3. Porovnanie repozitárov

### 3.1 Opisné porovnanie
- **Forest ploty** odhadov per repozitár (ρ, HR, KM medián) zoradené podľa jazyka. Najzrozumiteľnejšie zobrazenie heterogenity.
- Heatmapa podielu top-10 globálnych vzorov v jednotlivých repozitároch.
- Jaccard podobnosť top-5 vzorov medzi pármi repozitárov a hierarchické zhlukovanie, ktoré ukáže, či sa repozitáre zhlukujú podľa jazyka alebo podľa pracovného postupu (labely, boti, diskusie).

### 3.2 Inferenčné porovnanie (zohľadňuje závislosť)
| Otázka | Metóda | Jednotka |
|---|---|---|
| Líši sa súvislosť aktivita–životnosť medzi repozitármi? | meta-analýza per-repozitár odhadov s náhodnými efektmi (τ², I², predikčný interval) | repozitár |
| Vysvetľujú rozdiely charakteristiky repozitára (jazyk, veľkosť, label usage, boti)? | meta-regresia s moderátormi na úrovni repozitára | repozitár |
| Líši sa životnosť medzi jazykmi? | stratifikovaný alebo GEE model, prípadne KW cez mediány repozitárov | repozitár |
| Pôvodná skupina A vs. nová skupina B | rovnaké metódy s indikátorom skupiny; **interpretovať opatrne**, pretože skupiny sa líšia protokolom zberu aj výberom | repozitár |

**Pravidlo:** testy, kde vysvetľujúca premenná je vlastnosťou repozitára (jazyk, veľkosť, label usage), sa **nikdy** nerobia so stupňami voľnosti na úrovni issues.

### 3.3 Moderátory a počet repozitárov
Pri meta-regresii platí orientačne ≥ 10 repozitárov na moderátor. Pri 24–30 repozitároch sú teda reálne **najviac 2–3 moderátory** naraz. Navrhujem vopred určiť: (1) jazyk ako 6 úrovní **alebo** (1') typ jazyka (dynamický vs. statický), (2) log(veľkosť kohorty), (3) podiel issues s labelom. Šesť úrovní jazyka spotrebuje 5 stupňov voľnosti. Pri 24 repozitároch je to na hranici únosnosti, preto je potrebné rozhodnutie A-RC1.

## 4. Riziká interpretácie
- **Jazyk ≠ ekosystém ≠ projekt.** Pri 4 repozitároch na jazyk je efekt jazyka nerozlíšiteľný od efektu konkrétnych projektov. Formulácie musia byť opatrné („v našej vzorke repozitárov v jazyku X…“).
- **Veľké a automatizované projekty** (rust-lang/rust, golang/go) majú výrazne iné procesy (triage tímy, boti, RFC proces). Navrhujem citlivostnú analýzu bez nich.
- **Selection by language field:** GitHub `language` je podľa objemu kódu, nie podľa komunity. Napríklad repozitár knižnice pre Python s jadrom v C/C++ alebo Ruste (napr. pydantic-core) môže mať „nesprávny“ jazyk. Zaradenie preto overiť manuálne (kritérium K3 + K8).

## 5. Rozhodnutia pre autora
- **A-RC1:** jazyk ako 6 úrovní, alebo zjednodušenie (napr. dynamické / statické)?
- **A-RC2:** citlivostne vylúčiť silne automatizované mega-projekty?
- **A-RC3:** majú byť pôvodné repozitáre aj v novej vzorke (prekryv), aby sa dal izolovať efekt protokolu zberu? Podľa sondy (REPOSITORY_SELECTION §4.1) K4 spĺňajú iba pydantic, pytest a react/react. Prekryv je teda možný iba pre tieto tri.
