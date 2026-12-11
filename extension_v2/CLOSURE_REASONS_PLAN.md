# CLOSURE REASONS PLAN: dôvody uzavretia issues (`state_reason`)

Stav: **návrh.** Pokrytie v sekcii 3 pochádza zo sondy z 2026-11-12. Sonda zahŕňa počty zo Search API a vzorku 100 issues na repozitár. Nejde o analytické výsledky.

## 1. Čo API poskytuje (overené v dokumentácii 2026-11-12)

Zdroj: docs.github.com/en/rest/issues/issues (schémy odpovedí *Get / Update an issue*).

| Fakt | Overené znenie |
|---|---|
| Pole na issue objekte | `state_reason`: „string or null, enum: `completed`, `reopened`, `not_planned`, `duplicate`, `null`“ |
| Nastavenie pri úprave | `state_reason` v *Update an issue*: „Can be one of: `completed`, `not_planned`, `duplicate`, `reopened`, `null`“ |
| Prepojenie na duplikát | `duplicate_issue_id`: „used when marking this issue as a duplicate with … state_reason: duplicate“ |
| Search API | položky výsledkov majú `state_reason` (bez enumu v dokumentácii); kvalifikátory `reason:completed` a `reason:"not planned"` sú zdokumentované. **`reason:duplicate` v dokumentácii nie je.** |
| Timeline / udalosť `closed` | Na stránke *issue event types* má `closed` iba `id, node_id, url, actor, event, commit_id, commit_url, created_at`, teda **bez `state_reason`**. Stránka Timeline však uvádza *State Change Issue Event* s poľom `state_reason`. Rozpor medzi stránkami dokumentácie overila sonda empiricky, pozri sekciu 3. |
| `commit_id` pri `closed` | „When the `commit_id` is present, it identifies the commit that closed the issue using "closes / fixes" syntax.“ |

**Čo z toho vyplýva:**
- `state_reason` na issue opisuje **posledný** prechod stavu. Pri issue, ktoré bolo uzavreté, znovu otvorené a opäť uzavreté, vidíme iba dôvod finálneho uzavretia, ibaže by ho niesli aj jednotlivé udalosti `closed` v timeline.
- Hodnota `reopened` sa týka **otvorených** issues, ktoré boli znovu otvorené. Pri uzavretom issue by sa nemala vyskytnúť. Ak sa vyskytne, zaznamená sa ako anomália, nie ako dôvod.
- `null` znamená „dôvod nebol zaznamenaný“, napríklad pri starších issues, pri uzavretí niektorými integráciami alebo pri konverzii na diskusiu. **Nie je to „completed“.**
- Hodnota `duplicate` je novšia. Pri issues uzavretých pred jej zavedením sa duplikáty označovali ako `not_planned` s udalosťou `marked_as_duplicate`, ako label `duplicate` alebo vôbec. Dátum zavedenia som v dokumentácii nenašiel a **neoverujem ho**.

## 2. Zber a normalizácia

### 2.1 Zber
- `state_reason`, `closed_at`, `state` a `closed_by` z `GET /repos/{r}/issues` (list) alebo z detailu. `closed_by` je v Issue objekte. Pri list endpointe nie je isté, či je vyplnené, preto to overí pilot.
- Z timeline: všetky udalosti `closed` a `reopened` s `created_at`, `actor.type`, `commit_id` a `state_reason`, ak ho udalosť má.
- Pomocné signály, **nie** náhrady dôvodu: udalosť `marked_as_duplicate`, `converted_to_discussion`, `connected` a `cross-referenced` z PR (uzavretie cez PR), label `duplicate`/`wontfix`/`invalid`/`stale`.
- **Pôvodných 681 issues:** `state_reason` sa dá doplniť (681 požiadaviek, s tokenom pod 15 minút). Hodnota bude však z dneška, nie z času pôvodného zberu (cca 15. 10. 2026). Ak bolo issue medzitým znovu otvorené alebo zmenené, nebude to zodpovedať pôvodnému stavu, preto sa ukladá `state_reason_collected_at`. Toto doplnenie navrhujem ako samostatný súbor `extension_v2/data/processed/v1_state_reason_backfill.csv`. **Pôvodný `issues.csv` sa nemení.**

### 2.2 Normalizácia

| `closure_reason` (analytická) | Pravidlo |
|---|---|
| `completed` | `state_reason == "completed"` |
| `not_planned` | `state_reason == "not_planned"` |
| `duplicate` | `state_reason == "duplicate"` |
| `unknown` | `state_reason` je null alebo chýba |
| `anomaly` | uzavreté issue so `state_reason == "reopened"` alebo nekonzistencia medzi stavom a dôvodom; reportuje sa, nevylúči sa potichu |
| *(otvorené)* | `state == "open"`: cenzorované, dôvod sa nepriraďuje |

Doplnkové príznaky (samostatné stĺpce, nie prepis dôvodu):
- `closed_by_commit` = finálna udalosť `closed` má `commit_id`
- `closed_by_bot` = `actor.type == "Bot"` pri finálnom `closed`
- `has_duplicate_marker` = udalosť `marked_as_duplicate` pred uzavretím
- `converted_to_discussion`
- `stale_label` = label s „stale“ pred uzavretím

**Zakázané:** odvodzovať dôvod z názvu, počtu komentárov, životnosti alebo vzoru. Doplnkové príznaky sa analyzujú *vedľa* dôvodu, nikdy *namiesto* neho. Kategória `unknown` sa neimputuje.

### 2.3 Kvalita
- Vopred stanovené pravidlo: dôvody uzavretia sa analyzujú v repozitári iba vtedy, ak tam má **≥ 80 %** uzavretých issues ne-null `state_reason`. Repozitáre pod hranicou sa iba opíšu.
- Validácia: na manuálnej vzorke (CLASSIFICATION_PLAN §5, ten istý hárok) hodnotiteľ posúdi aj to, či `state_reason` zodpovedá priebehu diskusie. Ide o zhodu, nie o „správnosť“. Napríklad `completed` sa často používa aj pri issues, ktoré sa vyriešili samy alebo boli zodpovedané.
- Známe riziko: **maintainerovia používajú tlačidlá rôzne.** Predvolená voľba pri uzavretí je „Close as completed“, takže `completed` je pravdepodobne nadhodnotený na úkor `not_planned`. Toto treba uviesť ako hrozbu konštruktovej validity.

## 3. Dostupnosť v kandidátskych repozitároch (sonda 2026-11-12)

Zdroj: `data/feasibility/repository_probe_2026-11-12.csv`. Kohorta: issues vytvorené 2024-01-01..2024-12-31, stav k 2026-11-12, bez tokenu.
Stĺpce *completed* a *not planned* sú `total_count` zo Search API (`reason:completed`, `reason:"not planned"`). *Zvyšok* = uzavreté − completed − not planned, teda duplicate + null + iné. *Vzorka* = počet ne-null `state_reason` medzi prvými ≤ 100 uzavretými issues kohorty (zoradené podľa vytvorenia).

| Repozitár | Issues v kohorte | Uzavreté (podiel) | completed | not planned (podiel z uzavretých) | Zvyšok | Ne-null vo vzorke |
|---|---:|---:|---:|---:|---:|---:|
| encode/httpx | 72 | 54 (75 %) | 45 | 9 (17 %) | 0 | 54/54 |
| pallets/flask | 76 | 76 (100 %) | 44 | 32 (42 %) | 0 | 76/76 |
| psf/requests | 131 | 125 (95 %) | 79 | 44 (35 %) | 2 | 100/100 |
| pydantic/pydantic | 1279 | 1088 (85 %) | 924 | 155 (14 %) | 9 | 100/100 |
| pytest-dev/pluggy | 9 | 9 (100 %) | 6 | 3 (33 %) | 0 | 9/9 |
| pytest-dev/pytest | 415 | 341 (82 %) | 216 | 124 (36 %) | 1 | 100/100 |
| pandas-dev/pandas | 1392 | 1213 (87 %) | 1172 | 39 (3 %) | 2 | 100/100 |
| numpy/numpy | 953 | 770 (81 %) | 602 | 166 (22 %) | 2 | 100/100 |
| python/mypy | 947 | 559 (59 %) | 376 | 175 (31 %) | 8 | 100/100 |
| psf/black | 194 | 179 (92 %) | 104 | 74 (41 %) | 1 | 100/100 |
| microsoft/TypeScript | 2539 | 1997 (79 %) | 1127 | 866 (43 %) | 4 | 100/100 |
| vuejs/core | 896 | 797 (89 %) | 595 | 197 (25 %) | 5 | 100/100 |
| angular/angular | 2059 | 1944 (94 %) | 807 | 1105 (57 %) | 32 | 100/100 |
| vitejs/vite | 1054 | 960 (91 %) | 640 | 308 (32 %) | 12 | 100/100 |
| prettier/prettier | 375 | 253 (67 %) | 150 | 102 (40 %) | 1 | 100/100 |
| spring-projects/spring-boot | 4010 | 3953 (99 %) | 2885 | 1065 (27 %) | 3 | 100/100 |
| elastic/elasticsearch | 3645 | 3081 (85 %) | 2846 | 229 (7 %) | 6 | 100/100 |
| google/guava | 72 | 56 (78 %) | 49 | 7 (12 %) | 0 | 56/56 |
| fmtlib/fmt | 273 | 273 (100 %) | 272 | 1 (0 %) | 0 | 100/100 |
| catchorg/Catch2 | 96 | 56 (58 %) | 55 | 1 (2 %) | 0 | 56/56 |
| nlohmann/json | 96 | 96 (100 %) | 84 | 12 (12 %) | 0 | 96/96 |
| google/googletest | 96 | 53 (55 %) | 30 | 22 (42 %) | 1 | 53/53 |
| ocornut/imgui | 757 | 593 (78 %) | 589 | 4 (1 %) | 0 | 100/100 |
| golang/go | 5287 | 4356 (82 %) | 2408 | 1904 (44 %) | 44 | 100/100 |
| gin-gonic/gin | 135 | 59 (44 %) | 56 | 3 (5 %) | 0 | 59/59 |
| prometheus/prometheus | 522 | 422 (81 %) | 391 | 29 (7 %) | 2 | 100/100 |
| spf13/cobra | 66 | 36 (55 %) | 35 | 1 (3 %) | 0 | 36/36 |
| caddyserver/caddy | 393 | 354 (90 %) | 185 | 168 (47 %) | 1 | 100/100 |
| tokio-rs/tokio | 271 | 223 (82 %) | 164 | 58 (26 %) | 1 | 100/100 |
| rust-lang/rust | 5014 | 3497 (70 %) | 2851 | 581 (17 %) | 65 | 100/100 |
| serde-rs/serde | 129 | 57 (44 %) | 52 | 5 (9 %) | 0 | 57/57 |
| clap-rs/clap | 174 | 106 (61 %) | 56 | 50 (47 %) | 0 | 100/100 |
| BurntSushi/ripgrep | 115 | 103 (90 %) | 46 | 57 (55 %) | 0 | 100/100 |

`facebook/react` (dnes `react/react`) a `junit-team/junit5` (dnes `junit-team/junit-framework`) Search API pod starým názvom nepozná. Doplnková sonda je v REPOSITORY_SELECTION.md §4.

**Zistenia:**
1. **Pokrytie je prakticky úplné.** Vo všetkých 33 repozitároch má 100 % vzorkovaných uzavretých issues ne-null `state_reason`. Zvyšok (duplicate + null) tvorí 202 z 27 739 uzavretých issues (0,7 %). Prah 80 % (A-CR1) spĺňajú všetky repozitáre. Platí to pre kohortu 2024, pri starších issues to overené nie je.
2. **Udalosť `closed` v timeline pole `state_reason` obsahuje** (empiricky v 32 z 33 testovaných timeline; jedno testované issue na repozitár; v ripgrep testované issue udalosť `closed` nemalo). Je to v rozpore so stránkou *issue event types*, ale v súlade so schémou *State Change Issue Event* na stránke Timeline. Vďaka tomu sa dá **získať dôvod každého uzavretia, nielen finálneho**. Treba ešte overiť pri issues s viacerými uzavretiami.
   **Korekcia po pilote (2026-11-12, `docs/PILOT_RESULTS.md` F1/F2):** kľúč je prítomný, ale hodnota je vyplnená **iba pri `not_planned` a `duplicate`**; pri completed je null (fmt 212/212). Dôvod jednotlivých uzavretí sa teda z timeline dá odvodiť iba nepriamo. Autoritatívny zostáva `state_reason` na úrovni issue (100 % uzavretých). Ďalšie udalosti `closed` na už uzavretom issue sú často **zmeny dôvodu uzavretia** a nie nové uzavretia, pričom `closed_at` sa nemení.
3. **`duplicate` sa reálne vyskytuje** (requests, mypy, angular, elasticsearch, googletest, golang, tokio), no zriedka (≤ 2 %). Podporuje to A-CR3, teda zlúčiť ho pri testoch s `not_planned`.
4. **Kritické pre konštruktovú validitu:** podiel `not_planned` sa medzi repozitármi líši od **0 % (fmt: 272/273 completed) a 1 % (imgui)** po **57 % (angular)**. Je nepravdepodobné, že by fmt nezamietlo prakticky nič. Skôr to odráža **zvyk maintainerov používať predvolené „Close as completed“**. `state_reason` teda meria kombináciu skutočného výsledku a pracovného postupu repozitára. Dôsledky: (a) analýza dôvodov uzavretia musí byť **stratifikovaná alebo zhlukovaná podľa repozitára**; (b) poolovaný podiel `not_planned` nemá zmysel interpretovať ako populačný ukazovateľ; (c) repozitáre s < 5 % `not_planned` (fmt, imgui, Catch2, cobra, pandas) sa v RQ5 iba opíšu a v citlivostnej analýze vylúčia. Toto pravidlo je **návrh na schválenie pred zberom** (A-CR4).
5. Podiel uzavretých issues v kohorte je 44–100 %. Pri ~ 2 rokoch sledovania je teda **0–56 % issues stále otvorených**. Ide o ďalší dôkaz, že bez cenzorovania by vzorka bola výrazne skreslená (PROJECT_AUDIT L1).

## 4. Analýza podľa dôvodu uzavretia

| Analýza | Metóda | Poznámka |
|---|---|---|
| Rozdelenie dôvodov per repozitár | tabuľka a stacked bar | opisné |
| Vzory podľa dôvodu | top-k vzorov v rámci `completed` / `not_planned` / `duplicate` | najmä odpoveď na otázku, čím je CREATE→CLOSE |
| Komplexita podľa dôvodu | NB GEE / regresia `event_count ~ reason + log(lifetime)`, klaster = repozitár | expozícia ako kovariát |
| Životnosť podľa dôvodu | **competing risks:** cause-specific Cox (completed, not_planned, duplicate), stratifikovaný podľa repozitára; kumulatívna incidencia (Aalen–Johansen) | otvorené issues sú cenzorované |
| Skorá aktivita a dôvod | cause-specific hazards na risk sete L = 24/48 h | prepája RQ4 a RQ5 |
| Citlivosť | bez `closed_by_bot`; bez `converted_to_discussion`; iba repozitáre s pokrytím ≥ 80 % | |

## 5. Rozhodnutia pre autora
- **A-CR1:** prah pokrytia 80 % (návrh) je potrebné schváliť pred zberom.
- **A-CR2:** doplniť `state_reason` pre pôvodných 681 issues (backfill, v samostatnom súbore)?
- **A-CR3:** zlúčiť `duplicate` s `not_planned` pri testoch, ak bude `duplicate` zriedkavý (< 5 % v repozitári)? Sonda ukazuje ≤ 2 %, odporúčam áno.
- **A-CR4:** repozitáre s < 5 % `not_planned` iba opísať a citlivostne vylúčiť (sekcia 3, zistenie 4)?
