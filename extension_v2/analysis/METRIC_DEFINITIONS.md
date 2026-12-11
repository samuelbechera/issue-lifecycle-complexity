# METRIC DEFINITIONS: issue lifecycle complexity (dataset v2)

Implementácia: `analysis/scripts/common.py` (`reconstruct`, `v2_normalize`) a `analysis/scripts/a02_build_metrics.py`. Výstup: `results/metrics/issue_metrics.csv` (1 riadok na issue, 5 682).

## 1. Normalizácia udalostí

- **Základ je pôvodná funkcia v1** `normalize_event_type` zo `src/build_patterns.py`, importovaná bez zmeny, a pôvodné množiny `LIFECYCLE_EVENTS` a `AUXILIARY_EVENTS`.
- **Úpravy v2:**
  - **Oprava nezrovnalosti N3** z auditu: `added_to_project_v2` → ADDED_TO_PROJECT a `project_v2_item_status_changed` → PROJECT_STATUS_CHANGED. Vo v1 boli tieto názvy mimo oboch množín, pretože sa im nepriradil správny názov.
  - `removed_from_project_v2` → OTHER, rovnako ako vo v1 `removed_from_project`.
  - **Typy udalostí, ktoré sa vo v1 nevyskytli**, sú zaradené explicitne:
    - lifecycle: ISSUE_TYPE_CHANGED, ISSUE_TYPE_REMOVED, UNMARKED_AS_DUPLICATE, PARENT_ISSUE_ADDED/REMOVED, SUB_ISSUE_ADDED/REMOVED, ISSUE_FIELD_ADDED (triage a štruktúrne úkony maintainerov),
    - pomocná: CONVERTED_FROM_DRAFT (artefakt vzniku issue z konceptu v Projects).
  - Zaradenie všetkých typov udalostí: `results/audit/audit_event_types.csv`.

## 2. Rekonštrukcia životného cyklu (hlavné pravidlá v2)

| Pravidlo | Uzavreté issues (4 827) | Otvorené issues (855) |
|---|---|---|
| začiatok | `created_at`; udalosti pred vytvorením (2, konverzia konceptu z Projects) sa vynechajú | rovnako |
| koniec | **`closed_at`** (hlavná životnosť, rozhodnutie A-P3) | čas zberu (`censored_at`) |
| finálne uzavretie | všetky udalosti `closed` v okne ±5 s okolo `closed_at` sa zlúčia do jedného koncového tokenu CLOSE (rieši dvojité uzavretie od botov, napríklad PR + commit) | — |
| udalosti po `closed_at` | **nezapočítavajú sa** (12 137 udalostí, napríklad zamknutie botom, referencie, zmeny dôvodu uzavretia) | — |
| skoršie uzavretia | ponechané ako token CLOSE vo vzore (uzavretie → znovuotvorenie) | ponechané |
| zhodné časy | stabilné poradie podľa (čas, poradie v API `seq`), rovnako ako vo v1 | rovnako |
| vzor | `CREATE -> … -> CLOSE` | `CREATE -> … -> OPEN` (analyzuje sa samostatne) |

**Kontrolné pravidlo v1** (`rule="v1"`): koniec = posledná udalosť `closed`, inak `closed_at`, a normalizácia v1. Jeho implementácia v kóde v2 bola overená na pôvodných dátach v1: **681/681 vzorov a 681/681 hodnôt `event_count` a `distinct_event_types` je identických** s publikovaným `data/issue_patterns.csv` (`a00_validate_v1_rule.py`, `results/metrics/v1_rule_reproduction.json`).

## 3. Metriky komplexity

Všetky metriky sa počítajú iba z udalostí v okne [`created_at`, koniec] podľa sekcie 2.

| Metrika | Definícia | Úloha |
|---|---|---|
| **`event_count`** | počet lifecycle udalostí (komentáre, labely, priradenia, míľniky, premenovania, zamknutia, znovuotvorenia, konverzie, …); bez CREATE, bez CLOSE a bez pomocných udalostí | **hlavná metrika** (rovnaká definícia ako vo v1) |
| **`distinct_event_types`** | počet rôznych typov lifecycle udalostí | **hlavná metrika** (ako vo v1) |
| `pattern_length` | počet všetkých tokenov medzi CREATE a CLOSE, vrátane pomocných udalostí (referencie, zmienky, odbery) | doplnková; závisí od reprezentácie |
| `pattern_diversity` | Shannonova entropia (v bitoch) rozdelenia typov lifecycle udalostí | doplnková |
| `reopen_count` | počet REOPEN pred koncom | doplnková (zriedkavá: 2,8 % uzavretých issues) |
| `comment_count` | počet udalostí `commented` pred koncom (podľa timeline, nie poľa `comments`, ktoré sa pri 14 issues líši, T13) | doplnková |
| `event_count_nolabel` | `event_count` bez LABEL/UNLABEL | citlivostná (label typu je sám počítanou udalosťou, čo je problém pre RQ2) |
| `event_count_human` | `event_count` iba z udalostí aktérov, ktorí nie sú boti (`actor_type` ≠ Bot a nie je uložený login bota) | citlivostná |
| `event_count_v1`, `distinct_event_types_v1` | metriky podľa pravidla v1 | kontrola porovnateľnosti |

**Prečo sú hlavné práve `event_count` a `distinct_event_types`:** sú to pôvodné metriky v1, takže porovnanie v1 a v2 je priame. Sú jednoznačne definované a nezávisia od pomocných udalostí, na ktoré je citlivé `pattern_length` (RQ1, sekcia citlivosti). `reopen_count` má príliš malý rozptyl na samostatnú hlavnú analýzu.

## 4. Pomocné premenné

| Premenná | Definícia |
|---|---|
| `lifetime_hours` | **iba uzavreté:** `closed_at − created_at`; pri otvorených je prázdna |
| `lifetime_v1_hours` | kontrolný variant: posledná udalosť `closed` (inak `closed_at`) − `created_at` |
| `time_hours`, `closed_event` | pre analýzu prežitia: uzavreté = životnosť a 1; otvorené = `observed_hours` (do zberu) a 0 (cenzorované) |
| `is_discussion` | issue prevedené na GitHub Discussion (65) |
| `post_close_events` | počet udalostí po konci (nezapočítané) |
| `final_close_entries` | počet udalostí `closed` zlúčených do finálneho uzavretia |
| `state_at_24h`, `state_at_48h` | stav v okamihu landmarku podľa prehrania udalostí `closed`/`reopened` |
| `group`, `stratum`, `full_name` | skupina A/B, jazykové stratum, repozitár (zhluk) |

## 5. Anomálie z validácie a ich spracovanie (nič sa neodstraňuje)

| Anomália | Počet | Spracovanie v metrikách |
|---|---:|---|
| konverzie na Discussions (bez udalosti `closed`) | 65 | koniec = `closed_at`; vo vzore LOCK → CONVERT_TO_DISCUSSION → CLOSE; citlivostne ako jeden token alebo vylúčené |
| neštandardný počet `closed` (T11) | 267 | dvojité uzavretia do ±5 s sú zlúčené; zmeny dôvodu po `closed_at` sa nezapočítavajú |
| hlavná životnosť ≠ v1 (I19) | 53 | hlavná = `closed_at`; v1 ako kontrolný variant |
| `closed_by` neodvoditeľné (I20) | 70 | nepoužíva sa v metrikách |
| `comments` ≠ timeline (T13) | 14 | používa sa počet z timeline |
| udalosti pred vytvorením (T07) | 2 | vynechané |
| zhodné časy (T14) | 4 794 issues | stabilné poradie; citlivostná analýza poradia (RQ1) |
