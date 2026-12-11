# METHODOLOGY VERIFICATION: článok vs. analytické skripty

Dátum: 2026-11-13. Predmet: `paper_v2/main.tex`, sekcia IV *Research Methodology* a metodické tvrdenia v sekcii V.
Postup: každá definícia v článku bola porovnaná so zdrojovým kódom, ktorý výsledok vytvoril. Definície metrík boli navyše **automaticky reprodukované** z uložených tokenov (`tokens_json` v `results/metrics/issue_metrics.csv`) skriptom `audit/verify_numbers.py` (sekcia „Methodology: events“).

Stav:
- **SÚLAD:** článok opisuje implementáciu presne.
- **OPRAVENÉ:** text článku bol nepresný a bol upravený podľa kódu. Kód ani výsledky sa nemenili.
- **WARNING:** nezrovnalosť mimo článku, ktorú nemožno opraviť bez zásahu do analýzy.

## 1. Udalosti a ich triedy

| Položka | Skutočná implementácia | Umiestnenie | Pôvodný text článku | Stav |
|---|---|---|---|---|
| normalizácia | `v2_normalize` = pôvodná `normalize_event_type` + premenovanie project-v2 udalostí | `analysis/scripts/common.py` (r. 52–69), `src/build_patterns.py` (r. 53–100, iba import) | „mapped to a normalised type“ | SÚLAD |
| lifecycle udalosti | množina `LIFECYCLE` = COMMENT, COMMENT_DELETE, LABEL, UNLABEL, ASSIGN, UNASSIGN, REOPEN, MILESTONE, MILESTONE_REMOVE, RENAME, LOCK, UNLOCK, CONVERT_TO_DISCUSSION, MARK_DUPLICATE, ISSUE_TYPE_ADDED, PROJECT_STATUS_CHANGED, CONNECTED, ADDED_TO_PROJECT, PIN, UNPIN, TRANSFER + ISSUE_TYPE_CHANGED/REMOVED, UNMARKED_AS_DUPLICATE, PARENT/SUB_ISSUE_*, ISSUE_FIELD_ADDED | `common.py` (LIFECYCLE) | neúplný zoznam (chýbali unassign, milestone removal, unlock, connections, issue-field, unmarking) | **OPRAVENÉ** (úplný zoznam) |
| pomocné udalosti | množina `AUX` = REFERENCE, CROSS_REFERENCE, MENTION, SUBSCRIBE, UNSUBSCRIBE, USER_BLOCKED, OTHER (removed_from_project_v2), CONVERTED_FROM_DRAFT | `common.py` (AUX) | „references from commits **and other issues**, mentions, and subscriptions“ | **OPRAVENÉ.** V dátach je 0 udalostí `cross-referenced` (ani v surových JSONL), takže referencie z iných issues v dátach nie sú. Doplnené do metodiky aj do threats. Príčina chýbania: **NEOVERENÉ**. |
| uzavretia | udalosti `closed` (5 225) tvoria samostatnú triedu; `reopened` (194) patrí do lifecycle | `analysis/scripts/a01_data_audit.py` r. 63–65; `results/audit/audit_event_types.csv` | „5 225 **closures or reopenings**“ | **OPRAVENÉ:** 5 225 sú iba `closed`. Reopenings (194) sú v čísle 43 524. |
| nezaradené typy | 0 | `audit_event_types.csv` | neuvedené | doplnené („no event remained unclassified“) |
| súčet | 43 524 + 23 723 + 5 225 = 72 472 | `audit_event_types.csv` | — | SÚLAD (automaticky overené) |

## 2. Rekonštrukcia životného cyklu (`common.reconstruct`, `rule="v2"`)

| Pravidlo | Implementácia | Text článku | Stav |
|---|---|---|---|
| začiatok | udalosti s `ts >= created_at`; 2 skoršie udalosti sa vynechajú | doplnené („Events before the creation time (2 events) are dropped“) | **OPRAVENÉ** (doplnené) |
| koniec uzavretého issue | `closed_at` (`keep = ts <= closed_at`) | „ends at its closed_at timestamp“ | SÚLAD |
| finálne uzavretie | všetky `closed` v okne ±5 s okolo `closed_at` = jeden koncový CLOSE | „merged into one final CLOSE“ | SÚLAD |
| udalosti po `closed_at` | nezapočítané (`post_close_events`) | „all other events after closed_at … are not counted“ | SÚLAD |
| skoršie uzavretia | zostávajú ako token CLOSE v sekvencii | „remain in the sequence as CLOSE tokens“ | SÚLAD (spresnené) |
| zhodné časy | stabilné zoradenie podľa (`ts`, `seq` z API) | „keep the order returned by the API“ | SÚLAD |
| diskusie | 65 issues ponechaných, koniec = `closed_at`; LOCK a CONVERT_TO_DISCUSSION sú lifecycle; pri 63 je konverzia pred `closed_at` | pôvodne neuvedené | **OPRAVENÉ** (doplnené vrátane 63/65) |
| vzor | `CREATE -> všetky ponechané tokeny -> CLOSE` (lifecycle + pomocné + skoršie CLOSE) | „sequence … of all lifecycle and auxiliary events“ | **OPRAVENÉ** („all retained events (lifecycle, auxiliary, and earlier closures)“) |
| otvorené issues | všetky udalosti do zberu, koniec OPEN, analyzované osobitne | SÚLAD | SÚLAD |

## 3. Metriky komplexity (`analysis/scripts/a02_build_metrics.py`, r. 45–58)

| Metrika | Implementácia | Definícia v článku (po audite) | Automatická reprodukcia | Stav |
|---|---|---|---|---|
| `event_count` | `len([t for t in toks if t in LIFECYCLE])`: lifecycle tokeny v okne; **REOPEN sa počíta**, CREATE, finálne CLOSE, skoršie CLOSE a pomocné udalosti nie | „number of lifecycle events … Reopenings are counted; CREATE, the final CLOSE, earlier closures, and auxiliary events are not“ | 4 827/4 827 zhodných | **OPRAVENÉ** (pôvodne „excluding CREATE and CLOSE“, bez reopen a skorších uzavretí) |
| `distinct_event_types` | `len(set(life))`, počet rôznych lifecycle typov | „number of distinct event types among these lifecycle events“ | 4 827/4 827 | SÚLAD (spresnené) |
| `pattern_length` | `len(toks)`: všetky tokeny medzi CREATE a finálnym CLOSE | „all tokens … including auxiliary events and earlier closures“ | 4 827/4 827 | **OPRAVENÉ** (doplnené skoršie uzavretia) |
| `comment_count` | počet COMMENT medzi lifecycle tokenmi (z timeline, nie z poľa `comments`) | „comment count“ | — | SÚLAD |
| `reopen_count` | počet REOPEN | „reopen count“ | 4 827/4 827 | SÚLAD |
| `event_count_nolabel` | lifecycle tokeny okrem LABEL a UNLABEL | „without label and unlabel events“ | `event_count − label_events` (4 827/4 827) | **OPRAVENÉ** (doplnené unlabel) |
| `event_count_human` | lifecycle udalosti, ktorých aktér nie je bot (`actor_type == Bot` alebo uložený login bota) | „without events of bot accounts (actor type Bot or a known bot account)“ | — | **OPRAVENÉ** (doplnená definícia bota) |

**Rovnaké definície naprieč analýzami:**
- RQ2 (`a04`, `a09`) a korelácie RQ3 (`a05`) čítajú tieto stĺpce z `issue_metrics.csv`.
- Coxove modely (`a05_rq3.counting_process`) počítajú tú istú množinu `LIFECYCLE` kumulatívne z udalostí s `0 ≤ t < T`.
- Jediný rozdiel: udalosť s časom presne `closed_at` je v `event_count`, ale v Coxovom modeli ovplyvniť uzavretie v tom istom okamihu nemôže. Je to správne pri časovo premennom kovariáte.
- Text článku to opisuje („count the same lifecycle events cumulatively up to each point in time“). **SÚLAD.**

## 4. Životnosť a cenzorovanie

| Položka | Implementácia | Umiestnenie | Stav |
|---|---|---|---|
| primárna životnosť | `lifetime_hours = closed_at − created_at`, iba ak je issue uzavreté | `src/build_processed_v2.py` r. 214–217 | SÚLAD |
| otvorené issues | `lifetime_hours` prázdne (855/855); `observed_hours = collected_at − created_at`; `censored_at = collected_at` timeline | `build_processed_v2.py` r. 224–226 | SÚLAD (automaticky: 0 otvorených so životnosťou) |
| dáta pre prežitie | `time_hours` = životnosť (uzavreté) alebo `observed_hours` (otvorené); `closed_event` = 1/0 | `a02_build_metrics.py` | SÚLAD (automaticky: otvorené majú `closed_event = 0`) |
| Kaplan–Meier | lifelines KM na všetkých 5 682 issues | `a05_rq3.survival` | SÚLAD |
| Cox, kovariát | `log1p(počet lifecycle udalostí pred intervalom)`; udalosť v čase t sa započíta až od intervalu začínajúceho v t (bez informácie z budúcnosti); udalosti v t = 0 od začiatku | `a05_rq3.counting_process` r. 121–157 | SÚLAD |
| stratifikácia | `PHReg(strata=full_name)` | `a05_rq3.fit` r. 191–193 | SÚLAD |
| CI | bootstrap repozitárov: **300** replikácií pre primárny model, **200** pre PH kontrolu, oneskorenia a nestratifikovaný model | `a05_rq3` r. 225–256; `rq3_cox_models.csv` | **OPRAVENÉ** (článok pôvodne uvádzal 300 pre všetky) |
| oneskorenie | `lt.t + lag` (1 h, 24 h): udalosť sa počíta až o `lag` hodín neskôr | `counting_process(lag_hours)` | SÚLAD |
| interakcia | **CHYBA, OPRAVENÉ 2026-11-25.** Pôvodne `log_cum × log(stop)` (koniec vlastného intervalu = informácia z budúcnosti). Správne x(t)·log t v čase udalosti pre celú rizikovú množinu | `cox_tv.py`, `a05_rq3.py` (`age_dependence`) | pôvodný audit označil „SÚLAD“, lebo porovnával iba vzorec a uložené číslo, nie konštrukciu kovariátu | overené simuláciou (`tests/test_cox_tv.py`) a nezávislými modelmi po oknách veku |
| kontrola lifelines | `CoxTimeVaryingFitter(strata=full_name)`, HR 2,075 | `a05_rq3` r. 249–251 | SÚLAD |
| Cox po repozitároch | lifelines CTV v každom repozitári s ≥ 10 uzavretiami (30) | `a05_rq3` r. 259–270 | SÚLAD |
| zmiešaný model | `log(max(T, 1 min)) ~ log1p(metrika) + (1 | repo)`, iba uzavreté | `a05_rq3` r. 310 | **OPRAVENÉ** (doplnené orezanie na 1 minútu) |

## 5. RQ1

| Položka | Implementácia | Stav |
|---|---|---|
| CI podielov | bootstrap repozitárov, 2 000 replikácií (`a03_rq1.cluster_boot_share`) | SÚLAD |
| test repozitárov | χ² repozitár × (top-5 + ostatné), permutačné p (2 000), Cramérovo V | SÚLAD (V = √(χ²/(n·5)) = 0,324) |
| citlivosť | pravidlo konca podľa posledného `closed`, bez mention/subscribe, bez pomocných, zlúčené opakovania, obe, diskusia ako 1 token, abecedné a náhodné poradie zhodných časov (200×) | SÚLAD |

## 6. RQ2

| Položka | Implementácia | Stav |
|---|---|---|
| klasifikátor A | natívny > pravidlá labelov > prefix názvu (`a04_rq2.py`) | SÚLAD |
| klasifikátor B | tokeny, skóre label 3 / prefix 2 / slová 1, priradenie pri skóre ≥ 2 a odstupe ≥ 1, negácia, bez natívnych typov (`a09`) | SÚLAD |
| konsenzus F/E | `consensus_merged`: typ iba pri zhode A = B, inak Unknown | SÚLAD (počty 1 492/372/172/221/285/2 285 overené) |
| κ | Cohen κ, bootstrap repozitárov s 1 000 replikáciami (`cluster_boot_kappa`) | SÚLAD (počet replikácií článok neuvádza) |
| **veľkosť efektu KW** | `common.epsilon_squared(H, n, k) = (H − k + 1)/(n − k)` | **OPRAVENÉ v článku / WARNING v analýze.** Vzorec je η²_H (Tomczak & Tomczak), nie ε² = H/(n − 1). Článok teraz uvádza η²_H so vzorcom. Hodnoty sa nezmenili. Stĺpce `epsilon_squared` a reporty v `extension_v2/analysis/` toto označenie stále nesú; podľa pravidiel auditu sa nemenili. Rozdiel je malý (napr. 0,057 oproti 0,058). |
| Holm | v `rq2_sensitivity_by_classification.csv` cez 4 metriky v rámci klasifikácie | **OPRAVENÉ** (spresnené „over the four complexity metrics“) |
| stratifikovaný test | CMH mean-score so stratifikovanou permutáciou (2 000) + parciálne η² poradí v rámci repozitárov (`src/analyze_rq3_sensitivity.py`, import) | SÚLAD |
| GEE | `smf.gee(metric ~ C(type) + log1p(lifetime))`, Poisson, Exchangeable, zhluk = repozitár, robustné chyby (`a09` r. 191–194) | SÚLAD |
| validácia | žiadne manuálne označenia, žiadne precision/recall/F1 | SÚLAD |

## 7. RQ3 korelácie

| Položka | Implementácia | Stav |
|---|---|---|
| Spearman + CI | Fisher; bootstrap issues aj repozitárov (2 000) | SÚLAD |
| v rámci repozitárov | stratifikovaná permutácia (10 000), metóda zo `src/analyze_rq3_sensitivity.py` | SÚLAD |
| metaanalýza | náhodné efekty DerSimonian–Laird, k = 30 (pluggy s 9 issues vynechané), predikčný interval, I² | SÚLAD |
| vzorové skupiny | top-5 + ostatné, KW + Dunn (Holm) + stratifikovaný test | SÚLAD |

## Záver

Po opravách článok **presne opisuje** skutočný analytický postup. Analytický postup sa nemenil.

Zostávajúce metodické upozornenia (WARNING, mimo `paper_v2/`):
1. Analytické výstupy a reporty označujú η²_H ako „epsilon_squared / ε²“.
2. Dáta neobsahujú cross-reference udalosti; príčina NEOVERENÁ. Do analýz komplexity (`event_count`) to nezasahuje, len do vzorov a `pattern_length`.

**Aktualizácia 2026-11-26:** príčina chýbajúcich cross-reference udalostí je overená: fine-grained token ich API nevracia (test 0/34), klasický token áno (34/34). Druhý zber doplnil 7 245 krížových odkazov vytvorených pred prvým zberom (`crossrefs_v2.csv`); s kontrolou bez tokenu sa zhoduje vo všetkých 120 issues. Zmeny čísel: `AUDIT_CHANGELOG.md`, časť „Oprava 2026-11-26“.
