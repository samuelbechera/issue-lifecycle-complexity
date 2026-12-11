# COLLECTION LOG: extension_v2

Chronologický záznam všetkých krokov, ktoré sťahovali dáta z GitHub API alebo menili uložené dáta. Časy sú v UTC.
Podrobnosti každej požiadavky sú v `data/raw/<dataset>/request_log/<run_id>.jsonl`, manifesty behov v `data/raw/<dataset>/runs/<run_id>.json`.

## 2026-11-12

| Čas (UTC) | Krok | Dataset / výstup | Požiadavky | Výsledok |
|---|---|---|---:|---|
| pred 18:15 (presný čas sa nezachoval) | sonda realizovateľnosti, 1. beh (bez tokenu) | — | neznámy (log sa nezachoval) | **spadol** na výpadku DNS pri 14/36; nič sa neuložilo, log sa nezachoval. Skript potom dostal retry pri chybách siete a priebežný zápis. |
| 18:15:34–18:35:58 | sonda, 2. beh (bez tokenu) | `data/feasibility/repository_probe_2026-11-12.csv` | 192 | OK; 4× 403 (minútový search limit, s čakaním), 8× 422 (premenované repozitáre) |
| 18:37:19–18:46:22 | doplnková sonda (premenované repozitáre + kandidáti z rámca) | `data/feasibility/*_supplement.*` | 87 | OK |
| fáza 2, pred pilotom (presný čas sa nezaznamenal) | overenie syntaxe vyhľadávania s časom (curl, bez tokenu) | nič sa neukladá | 2 | `total_count` rovnaké pri oboch formátoch |
| 20:21:26–20:30:10 | **pilot, fáza 1** (detail issues) | `raw/pilot`, beh `20261112T202126Z_37496c` | 474 | OK; 1× sekundárna 403 na search (60 s), 1× preventívne čakanie |
| 20:30:34–20:35:43 | **pilot, fáza 2** (timeline) | beh `20261112T203035Z_9f3440` | 402 | OK, 0 chýb |
| 20:38:36–20:41:24 | porovnanie vyhľadávania a detailu (A-P1) | `results/validation/pilot/search_vs_detail_*` | 69 | OK; ukladajú sa iba súhrnné výsledky |
| 21:50:51 | **odstránenie 3 neistých loginov** z pilotných surových dát (A-P2) | `raw/pilot/issues/fmtlib__fmt.jsonl`, `raw/pilot/timelines/fmtlib__fmt.jsonl` | 0 | 4 polia v 3 záznamoch; hash a typ ponechané; SHA-256 pred a po v `results/redaction/pilot/redaction_log.json`; ostatné súbory bez zmeny |
| 21:50–21:51 | prestavba `processed/pilot` + validácia pilotu | | 0 | 0 chýb |
| 21:52:01–22:27:33 | **plný zber, fáza 1** (31 repozitárov; rámec, vzorka, záznamy z vyhľadávania) | `raw/full`, beh `20261112T215201Z_dc0023` | 770 | **OK, 31/31**; 0 zlyhaní, 0 opakovaní, 0 čakaní na rate limit; 0 detailných požiadaviek |
| 22:28:02–22:34:12 | **plný zber, fáza 2** (timeline), 1. časť, beh `20261112T222801Z_ad1821` | `raw/full` | 492 | **zámerne prerušené** na žiadosť autora (vypnutie PC). Uložených 492 kompletných timeline, žiadny useknutý záznam, proces overene ukončený. Pokračuje sa ďalší deň tým istým príkazom; uložené timeline sa preskočia. |

## 2026-11-13

| Čas (UTC) | Krok | Dataset / výstup | Požiadavky | Výsledok |
|---|---|---|---:|---|
| 08:16:22–09:21:50 | **plný zber, fáza 2, pokračovanie**, beh `20261113T081621Z_b3f13e` | `raw/full` | 5 217 | **OK**; 492 uložených timeline preskočených; spolu 5 682/5 682 timeline (HTTP 200), 72 472 udalostí; 0 zlyhaní, 0 opakovaní, 0 čakaní; min. zostávajúci core limit 219/5 000 |
| 09:22 | prestavba `processed/full`, validácia, súhrn | | 0 | 0 chýb, 8 typov upozornení |
| 09:2x | záverečná kontrola: **`CHECKSUMS.sha256` mal konce riadkov CRLF** (`sha256sum -c` zlyhal) | `processed/*/CHECKSUMS.sha256` | 0 | chyba zápisu v `build_processed_v2.py` opravená (LF); súčty vygenerované znova, `sha256sum -c` OK pre full aj pilot |
| 09:2x | záverečná kontrola: **e-mailová adresa v názve 1 issue** (golang/go #69003) | | 0 | pridané maskovanie e-mailov (`mask_emails`) do zberača, redakčného skriptu a check P05 |
| 09:27:27 | **maskovanie e-mailu** v surových dátach (`raw/full/issues/golang__go.jsonl`, 1 názov → `<email>`) | `results/redaction/full/redaction_log_20261113T092727.json` | 0 | 1 e-mail zamaskovaný, 0 loginov; adresa nie je v žiadnom logu. Pilot: 0 e-mailov (suchý beh; jeho `redaction_dry_run.json` z 12. 11. bol pritom prepísaný, aplikovaný log `redaction_log.json` zostal). |
| 09:2x | prestavba `processed/full` a `processed/pilot`, validácia, súhrn | | 0 | full: 0 chýb (P01–P05 = 0); pilot: 0 chýb |

## Zmeny dát, ktoré nie sú zberom

| Dátum | Zmena | Dôvod | Záznam |
|---|---|---|---|
| 2026-11-12 | odstránenie 3 neistých loginov botov (pilot) | rozhodnutie A-P2 | `results/redaction/pilot/redaction_log.json` |
| 2026-11-13 | maskovanie 1 e-mailovej adresy v názve issue (full) | e-maily sa nemajú ukladať (zadanie fázy 2) | `results/redaction/full/redaction_log_20261113T092727.json` |

V plnom datasete sa loginy neredigovali. Vzor `bot$` bol pred zberom odstránený, takže sa také loginy vôbec neuložili (P04 = 0). Redigoval sa iba 1 e-mail v názve issue (pozri vyššie).

## Konfigurácia plného zberu

`config/collection_config.json` (`config_version` 2), stav k začiatku plného zberu: kohorta 2024-01-01T00:00:00Z–2024-12-31T23:59:59Z, max. 200 issues na repozitár, seed 20261112, pacing core 0,75 s a search 3,0 s, `bot_login_patterns = ["\\[bot\\]$"]`, 19 položiek v `known_bot_logins`. Repozitáre: `config/repositories_v2.csv` (31, všetky `approved`).
