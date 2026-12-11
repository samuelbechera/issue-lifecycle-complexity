# PILOT RESULTS: zberač v2 (fmtlib/fmt, rust-lang/rust)

| | |
|---|---|
| Dátum pilotu | 2026-11-12, 20:21:26–20:35:43 UTC (dve fázy) + porovnanie vyhľadávania a detailu 20:38–20:41 UTC |
| Stav | **ÚSPEŠNE DOKONČENÝ.** 0 chýb (`error`), 3 typy upozornení (`warning`), všetky vysvetlené (sekcia 5) |
| Dáta | `data/raw/pilot/` (3,9 MB), `data/processed/pilot/` (1,4 MB), `results/validation/pilot/` |
| Behy | `20261112T202126Z_37496c` (issues), `20261112T203035Z_9f3440` (timelines), `compare_20261112T203836Z_26e86c` (porovnanie) |
| Plný zber | **nespustený, čaká na schválenie autora** (sekcia 9) |

Všetky čísla pochádzajú z výstupov skriptov (`validate_dataset_v2.py`, `compare_search_vs_detail_v2.py`, request log). Nič nie je odhadnuté ani opravené.

## 0. Rozhodnutia autora (2026-11-12, pred pilotom)

| # | Rozhodnutie | Zapracované |
|---|---|---|
| 1 | R-ORG platí iba pre novú vzorku (24). `psf/black` zostáva. | `config/repositories_v2.csv`, `selection_criteria_v2.md` §5 |
| 2 | Telo issues sa neukladá; prípadná textová klasifikácia iba s dočasným spracovaním | `DATA_DICTIONARY.md` §7 |
| 3 | Detail issue sa počas pilotu ponecháva, po pilote sa vyhodnotí | sekcia 6 |
| 4 | Zoznam botov pre rust-lang/rust sa doplní po pilote | sekcia 7, `rust-rfcbot` doplnený |

## 1. Získané issues

| | fmtlib/fmt | rust-lang/rust |
|---|---:|---:|
| Rámec (issues vytvorené v roku 2024) | 273 | 5 014 |
| Search `total_count` / vrátené / rámec | 273 / 273 / 273 | 5 014 / 5 014 / 5 014 |
| Vyradené z rámca (duplicity, PR, mimo okna) | 0 / 0 / 0 | 0 / 0 / 0 |
| Search slices (rozdelené kvôli limitu 1 000) | 12 (0) | 12 (0) |
| `incomplete_results` | nie | nie |
| Vzorka / získaný detail | 200 / 200 | 200 / 200 |
| HTTP 404/410, presunuté issues | 0 / 0 | 0 / 0 |
| **Uzavreté / otvorené** | **200 / 0** | **140 / 60** |
| `state_reason` uzavretých | completed 200 | completed 104, not_planned 33, duplicate 3 |
| `state_reason` otvorených | — | null 58, reopened 2 |
| Natívny issue type | 0 (kľúč `type` je vo všetkých 200) | 7 (Bug 4, Tracking Issue 3) |
| Issues s labelmi | 127 (64 %) | 193 (97 %) |
| Issues s milestone | 0 | 12 |
| Medián životnosti uzavretých (pravidlo v1 / `closed_at`) | 18,7 h / 18,7 h | 200,0 h / 176,4 h |
| Najkratší čas sledovania (vytvorenie → zber) | 682 dní | 681 dní |

Zhoda s očakávaniami zo sondy z fázy 1: rámce presne (273 a 5 014), podiel otvorených v rust 30 % (60/200).

## 2. API polia

Vyplnenosť medzi získanými issues (fmt / rust):

| Pole | Výsledok |
|---|---|
| `state`, `created_at`, `updated_at`, `comments`, `author_association`, `user` (→ hash), `labels`, `reactions`, `sub_issues_summary`, `locked` | 100 % / 100 % |
| `closed_at` | 100 % uzavretých; **0 % otvorených (nikdy sa nedopĺňa)** |
| `state_reason` | 100 % uzavretých; pri otvorených null alebo `reopened` |
| `closed_by` | 100 % uzavretých (340/340) |
| `type` | kľúč prítomný vo všetkých 400; vyplnený 0 / 7 |
| `milestone` | 0 % / 6 % |
| `active_lock_reason` | 0 % / 0 % |
| telo issue | **neukladá sa**, iba `body_present` (99 % / 98 %) a dĺžka |
| neočakávané kľúče | `parent_issue_url` pri 4 rust issues (sub-issues). Zaznamenané v `api_keys`, nie je vo whitelist. |

## 3. Timeline events

| | fmtlib/fmt | rust-lang/rust |
|---|---:|---:|
| Timeline získané | 200 / 200 | 200 / 200 |
| Záznamy spolu | 1 338 | 4 226 |
| Max. na jedno issue | 34 | 272 |
| Viacstranové timeline (stránkovanie) | 0 | 1 (272 záznamov = 3 strany) |
| Záznamy bez timestampu / bez aktéra / bez `id` | 0 / 0 / 0 | 0 / 0 / 0 |
| Komentáre s `author_association` | 668/668 | 945/945 (MEMBER 465, CONTRIBUTOR 345, NONE 132, COLLABORATOR 3) |
| Udalosti botov (typ Bot alebo uložený bot login) | 3 (0,2 %) | 796 (18,8 %) |
| Udalosti po `closed_at` uzavretého issue | 429 | 343 |
| Issues so zhodnými timestampmi (udalostí) | spolu 355 issues (1 967 udalostí) | |

Typy udalostí: fmt commented 668, closed 212, labeled 139, referenced 94, subscribed 94, mentioned 76, renamed 33, reopened 12, unlabeled 7, comment_deleted 3. Rust labeled 1 075, commented 945, subscribed 654, referenced 547, unlabeled 287, mentioned 274, closed 154, unsubscribed 123, renamed 60, assigned 34, project_v2_item_status_changed 24, added_to_project_v2 16, milestoned 12, marked_as_duplicate 5, unassigned 5, reopened 4 a po 1–2 výskytoch connected, converted_from_draft, locked, unlocked, sub_issue_added, transferred.

### Identifikácia stavu po 24 h a 48 h

| | fmtlib/fmt | rust-lang/rust |
|---|---:|---:|
| Otvorené po 24 h / uzavreté | 82 / 118 | 157 / 43 |
| Otvorené po 48 h / uzavreté | 53 / 147 | 147 / 53 |
| Neurčené | 0 | 0 |
| Použité záložné pravidlo `closed_at` | 0 | 0 |

**Stav po 24 h a 48 h sa dá určiť spoľahlivo pri všetkých 400 issues.** Všetky uzavreté issues majú v timeline udalosť `closed`, ktorá sa zhoduje s `closed_at` do 5 s (340/340). Všetky issues sú sledované ≥ 681 dní. Stav sa určuje prehraním udalostí `closed`/`reopened`, takže sa správne započíta aj uzavretie a neskoršie znovuotvorenie.

## 4. Duplicity a chýbajúce hodnoty

- Duplicitné issues v rámci aj vo vzorke: **0** (S05, I01). Duplicitné `id` udalostí: **0** (T04). Identické riadky udalostí: **0** (T05). V pôvodnom v1 boli 19 identických riadkov.
- Chýbajúce povinné hodnoty (`issue_id`, `created_at`, `state`, `updated_at`): **0** (I05).
- Otvorené issues s `closed_at`: **0** (I08). Uzavreté bez `closed_at`: **0** (I07). Uzavreté bez `state_reason`: **0** (I09).
- Issues mimo obdobia 2024: **0** (I06). PR vo vzorke: **0** (I04).
- `comments` sa vždy zhoduje s počtom `commented` (T13 = 0). V pôvodnom v1 boli 3 nezhody (N5).
- Súkromie: žiadne stĺpce s loginmi ľudí, e-mailmi ani telami (P01), žiadny token (P02), žiadne kľúče `login`/`email`/`body` v surových dátach (P03). **Problém so vzorom mena botov je v sekcii 7.**

## 5. Anomálie a zistenia

| ID | Check | Počet | Vysvetlenie | Dôsledok |
|---|---|---:|---|---|
| **F1** | T09, T11 | 7 + 2 (rust) | **Zmena dôvodu uzavretia na už uzavretom issue vytvorí ďalšiu udalosť `closed`, ale `closed_at` sa nezmení.** Príklady: #120081 completed → not_planned po 4,7 dňa; #119678 tri udalosti `closed` (druhá o 9,6 a tretia o 9,9 dňa po prvej). Ďalšie 2 prípady sú dvojité `closed` od `bors` s odstupom ≤ 1 s (uzavretie z PR a z commitu `closes #…`, s `commit_id`). | **Pravidlo životnosti z v1 („posledná udalosť `closed`“) nadhodnocuje životnosť.** V pilote pri 7 issues o > 5 s; pri 6 z nich o 0,02–238 h (medián 24 h); medián životnosti uzavretých rust issues sa mení zo 176,4 h na 200,0 h. Pravdepodobne to vysvetľuje aj nezrovnalosti v1 N2 (flask#5929: +5,6 h) a N4 (2 udalosti `closed` bez `reopened`). Pri v1 sa to však overiť nedá, pretože `state_reason` nebol zbieraný. Do spracovaných dát som doplnil `lifetime_closed_at_hours` a `n_closed_events_after_closed_at`. **Pravidlo v1 som nezmenil.** Voľba primárneho pravidla je rozhodnutie autora (sekcia 9). |
| **F2** | T15 | 328 z 366 | **`state_reason` pri udalosti `closed` v timeline je vyplnené iba pre `not_planned` a `duplicate`.** Pri uzavretí ako completed je vždy null: fmt 212/212 null pri 200 issues s `completed`; rust 116 null, 34 not_planned, 4 duplicate. | Oprava zistenia 2 v CLOSURE_REASONS_PLAN §3. Null v timeline **nie je „neznámy“ dôvod**, prakticky znamená completed. To je však empirický vzor, nie zdokumentované pravidlo. **Autoritatívny je `state_reason` na úrovni issue**, ktorý má vyplnených 100 % uzavretých issues. |
| F3 | T07 | 1 (rust #126071) | `added_to_project_v2` 11 s pred `created_at`. Issue vzniklo konverziou konceptu z GitHub Projects (`converted_from_draft` v čase vytvorenia). | Legitímne. Pri analýze okien 24/48 h treba počítať iba udalosti ≥ `created_at`. |
| F4 | I11 | 2 (rust) | Otvorené issues so `state_reason = reopened` | Očakávané (dokumentácia API) |
| F5 | T08 | 772 | Udalosti po uzavretí (najmä referenced, subscribed, mentioned, locked) | Ponechané v dátach, vyraďuje ich pravidlo analýzy (ako v1) |
| F6 | T14 | 355 issues | Zhodné timestampy (1 967 udalostí) | Poradie z API zachované v `seq`. Na počty v oknách 24/48 h nemá vplyv. |
| F7 | rate limit | 1 | Search 403 (sekundárny limit) **bez** `retry-after`, hoci `x-ratelimit-remaining = 7` a pacing bol 2,2 s | Zberač počkal 60 s a pokračoval. Odporúčam zvýšiť interval search na 3,0 s (technická úprava, nie zmena kritérií). |

Sieťové chyby: 0. HTTP chyby 4xx/5xx okrem jednej 403: 0. Opakovania: 0.

## 6. Vyhodnotenie detailného sťahovania issues (rozhodnutie 3)

Vopred stanovené ukazovatele (verzia tohto dokumentu pred pilotom):

| Ukazovateľ | Výsledok | Prínos detailu? |
|---|---|---|
| vyplnenosť `closed_by` | 340/340 uzavretých | **áno, ale** `closed_by` sa v 340/340 prípadoch zhoduje s aktérom poslednej udalosti `closed` v timeline, takže je **odvoditeľný bez detailu** |
| zmena stavu medzi vyhľadávaním a detailom (S07) | 0 | nie |
| zmazané alebo presunuté issues (I02, I03) | 0 | nie |
| zhoda polí položky z vyhľadávania a detailu (`compare_search_vs_detail_v2.py`, 400 issues, 27 polí) | **všetkých 26 porovnaných polí okrem `closed_by` je zhodných v 400/400** (vrátane `state_reason`, `type`, labels, `author_association`, `comments`, `closed_at`); `closed_by` vo vyhľadávaní chýba | nie |
| čas | 400 z 876 požiadaviek pilotu; ≈ 5 min z 13,9 min (≈ 36 %) | — |

**Odporúčanie: pri plnom zbere detail vynechať** a ako záznam issue uložiť minimalizovanú položku z vyhľadávania. `closed_by` odvodiť z timeline. Ušetrí to ≈ 5 700 požiadaviek, teda ≈ 70 minút. Vyžaduje to úpravu `collect_issues_v2.py` (uložiť položku z vyhľadávania do rámca a vynechať fázu detailu) a nové testy. Riziko: snímka issue bude z času vyhľadávania, čo je niekoľko minút pred timeline. Pri 2-ročnej kohorte je to zanedbateľné (S07 = 0). Ak chceš maximálnu istotu, alternatívou je ponechať detail. Zber potom trvá ≈ 3 h namiesto ≈ 2 h. **Rozhodnutie A-P1.**

## 7. Boti (rozhodnutie 4) a problém so súkromím

Uložené loginy botov (počet udalostí):

| Repozitár | Typ Bot (API) | Zo zoznamu `known_bot_logins` | **Iba podľa vzoru `bot$`** |
|---|---|---|---|
| rust-lang/rust | github-actions[bot] 48, github-project-automation[bot] 15, rust-bors[bot] 8, pull[bot] 3, mergify[bot] 1 | rustbot 441, bors 155, rust-timer 75, rfcbot 40 | rust-rfcbot 10 |
| fmtlib/fmt | — | — | 3 neisté loginy (4 polia: 3 udalosti + 1 autor issue). **Odstránené 2026-11-12, A-P2.** |

- `rust-rfcbot` som **doplnil do `known_bot_logins`** podľa rozhodnutia 4.
- Uzavretia v rust: `bors` 58 (User) a `rust-bors[bot]` 2 (Bot), teda 43 % uzavretí robí merge bot.
- Žiadna udalosť neobsahovala `performed_via_github_app`.
- Účty s najväčším počtom udalostí bez príznaku bota (iba hash) majú profil triage človeka (labeled/unlabeled/commented). Žiadny ďalší zjavný bot sa neidentifikoval. Bez loginov to však nemožno overiť úplne.

**Problém so súkromím (P-1):** vzor `bot$` uložil 3 loginy, pri ktorých nie je isté, že patria botom. Ide o riziko uvedené v DATA_DICTIONARY §7, ktoré sa naplnilo. Loginy sú zámerne neuvedené ani v tomto dokumente. **Vyriešené 2026-11-12 (A-P2, sekcia 10).** Pôvodný návrh:
1. vzor `bot$` odstrániť z `bot_login_patterns` (ponechať `[bot]$`, typ Bot a ručne overený zoznam `known_bot_logins`),
2. v pilotných surových dátach pri týchto 3 loginoch nahradiť `bot_login` hodnotou null zdokumentovaným skriptom (hash a typ zostávajú) a prestavať spracované dáta.

## 8. Časová náročnosť

| Fáza | Požiadavky | Trvanie | Poznámka |
|---|---:|---:|---|
| 1: metadáta, rámec, vzorka, detaily | 474 (search 70, repozitár + jazyky 4, detail 400) | 8 min 44 s | 1× sekundárna 403 (60 s) + 1 preventívne čakanie (11 s) |
| 2: timeline | 402 (400 + 2 ďalšie strany) | 5 min 9 s | 0 chýb |
| **Pilot spolu** | **876** | **13 min 53 s** | min. zostávajúci core limit 4 194/5 000 |
| porovnanie vyhľadávania a detailu (jednorazovo) | 69 | 2 min 48 s | nie je súčasťou bežného zberu |

Medián latencie: detail 0,37 s, timeline 0,54 s, search 1,7 s. Pacing 0,75 s je pre core dominantný.

**Odhad plného zberu (31 repozitárov, ≈ 5 680 issues)** na základe nameraných časov:

| Variant | Požiadavky | Odhad |
|---|---:|---:|
| s detailom (ako pilot) | ≈ 720 search + ≈ 11 500 core | **≈ 3 h** |
| bez detailu (odporúčané) | ≈ 720 search + ≈ 5 800 core | **≈ 2 h** |

Obe varianty sú pod primárnym limitom 5 000 core/h. Pri intervale search 3,0 s (F7) pribudne ≈ 10 min.

## 9. Pripravenosť na plný zber a rozhodnutia pre autora

| Kritérium | Stav |
|---|---|
| žiadny check `error` | ✅ |
| P01–P03 = 0 | ✅ (ale P-1, sekcia 7) |
| úplnosť vyhľadávania (S02) = 0 | ✅ |
| stav po 24/48 h určený pre všetky issues | ✅ (0 neurčených, 0 záložných) |
| trvanie ≤ 2× odhad | ✅ (13,9 min vs. odhad 15–20 min) |
| zoznam botov rust skontrolovaný | ✅ (`rust-rfcbot` doplnený) |
| schválenie plného zberu | ⏳ |

**Zberač je technicky pripravený na plný zber.** Pred spustením potrebujem tieto rozhodnutia:

| ID | Rozhodnutie | Odporúčanie |
|---|---|---|
| **A-P1** | Detail issue pri plnom zbere: ponechať, alebo nahradiť položkou z vyhľadávania (+ `closed_by` z timeline)? | vynechať (≈ −1 h, žiadna strata informácie v pilote); vyžaduje úpravu a otestovanie zberača |
| **A-P2** | Odstrániť vzor `bot$` a v pilotných dátach vynulovať 3 neisté loginy? | áno |
| **A-P3** | Primárne pravidlo životnosti: `closed_at` (nové), alebo posledná udalosť `closed` (v1)? Druhé pravidlo zostane ako citlivostný variant. | `closed_at` primárne, v1 ako citlivostný variant a pre porovnateľnosť so skupinou A v1 |
| **A-P4** | Interval search zvýšiť z 2,2 s na 3,0 s? | áno |
| **A-P5** | Schváliť plný zber 31 repozitárov | po A-P1 až A-P4 |

Pilotné dáta (`data/raw/pilot/`) zostávajú oddelené. Plný zber sa ukladá do `data/raw/full/` a pilot neprepíše.

## 10. Rozhodnutia A-P1 až A-P4 a ich zapracovanie (2026-11-12, fáza 3)

| ID | Rozhodnutie | Zapracovanie | Overenie |
|---|---|---|---|
| A-P1 | Detail issues sa vynecháva; záznam issue = minimalizovaná položka z vyhľadávania; `closed_by` z timeline, inak null | `collect_issues_v2.py` (nové `write_issue_records`), `build_processed_v2.py` (`closed_by_source`) | testy: 0 detailných požiadaviek, `closed_by` z poslednej udalosti `closed`, null pri chýbajúcej udalosti. Pilot: `closed_by` z timeline = API v 340/340 (I21 = 0). |
| A-P2 | Vzor `bot$` odstránený; 3 neisté loginy odstránené z pilotných dát (hash a typ ponechané) | `config/collection_config.json`, `src/redact_logins_v2.py` | suchý beh: množina na odstránenie = presne 3 schválené loginy; po aplikovaní 4 polia v 3 záznamoch; log bez loginov (`results/redaction/pilot/redaction_log.json`, SHA-256 pred/po); P04 = 0 |
| A-P3 | Hlavná životnosť `closed_at − created_at`; pravidlo v1 ako kontrolný variant | `lifetime_hours` (hlavná), `lifetime_v1_hours`, `lifetime_v1_source` | testy; pilot: I19 = 7 issues s rozdielom > 5 s |
| A-P4 | Pauza medzi search dopytmi 3,0 s | `min_interval_seconds.search = 3.0` | test pacingu s falošnými hodinami |

**Pilotné dáta po zmene:** pilotné issue záznamy zostávajú z detailu (`issue_source = detail`), pretože pilot sa znova nezbieral. Spracovanie ich číta rovnako, `closed_by` sa aj pri nich odvodzuje z timeline a hodnota z API slúži iba na kontrolu (I22). Validácia pilotu po zmenách: 0 chýb, 3 typy upozornení (T07, T09, T11, vysvetlené v sekcii 5). R01 = 400 je informatívne, lebo ide o detailné požiadavky pilotu pred A-P1.

## 11. Nadväznosť na plný zber (2026-11-13)

Plný zber prebehol podľa A-P1 až A-P4 (`FULL_COLLECTION_RESULTS.md`). Vzorky fmtlib/fmt a rust-lang/rust v plnom zbere sú **identické** so vzorkami z pilotu. Pilotný dataset (`data/raw/pilot/`) zostáva oddelený a nemení sa. Výnimkou je prestavba `processed/pilot` po oprave zápisu `CHECKSUMS.sha256` (LF) a po pridaní stĺpca `title_emails_masked`; v pilote sa nenašiel žiadny e-mail.
