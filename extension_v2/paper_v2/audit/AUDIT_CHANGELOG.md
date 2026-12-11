# AUDIT CHANGELOG

Dátum: 2026-11-13. Všetky zmeny sú iba v `extension_v2/paper_v2/`. Dáta, skripty v `src/` a `extension_v2/analysis/`, výsledky v `extension_v2/results/`, pôvodný článok ani prezentácia sa nemenili. Žiadny súbor sa nevymazal.

## 1. `main.tex`

| # | Miesto | Pôvodný stav | Nový stav | Dôvod |
|---:|---|---|---|---|
| C1 | IV-C, triedy udalostí | „43 524 are lifecycle events, 23 723 auxiliary, and 5 225 closures or reopenings“ | „43 524 … (including 194 reopenings), 23 723 auxiliary events, and 5 225 closure events; no event remained unclassified“ | 5 225 sú iba udalosti `closed`; REOPEN je lifecycle (`a01_data_audit.py`) |
| C2 | IV-C, zoznam lifecycle udalostí | neúplný (chýbali unassign, milestone removal, unlock, connections, issue-field, unmarking) | úplný zoznam podľa `common.LIFECYCLE` | presnosť definície |
| C3 | IV-C, pomocné udalosti | „references from commits and other issues, mentions, and subscriptions“ | „commit references, mentions, subscriptions and unsubscriptions, removals from a project board, conversions from a draft, and user blocking“ + veta o chýbajúcich cross-reference udalostiach | v dátach je 0 udalostí `cross-referenced` |
| C4 | IV-C, rekonštrukcia | bez udalostí pred vytvorením a bez spracovania diskusií | doplnené: 2 vynechané udalosti; 65 diskusií (konverzia pred `closed_at` pri 63) | úplnosť podľa `common.reconstruct` |
| C5 | IV-C, definícia vzoru | „of all lifecycle and auxiliary events“ | „of all retained events (lifecycle, auxiliary, and earlier closures)“ | vzor obsahuje aj skoršie CLOSE tokeny |
| C6 | IV-D, `event_count` | „lifecycle events … (excluding CREATE and CLOSE)“ | „Reopenings are counted; CREATE, the final CLOSE, earlier closures, and auxiliary events are not“ | presná implementácia (`a02_build_metrics.py`) |
| C7 | IV-D, citlivostné metriky | „without label events and without bot events“ | „without label and unlabel events, and without events of bot accounts (actor type Bot or a known bot account)“ + veta o použití rovnakých metrík v RQ2/RQ3 | presná implementácia |
| C8 | IV-F RQ2 a výsledky | „ε²“ (7×), tabuľka V (3×) | „η²_H = (H − k + 1)/(n − k)“ | uložená hodnota sa počíta týmto vzorcom (`common.epsilon_squared`); hodnoty bez zmeny |
| C9 | IV-F RQ2, Holm | „Holm correction within each classification“ | „Holm correction over the four complexity metrics tested within each classification“ | presnosť |
| C10 | IV-F RQ3, bootstrap | „repository-cluster bootstrap (300 resamples)“ | „300 resamples for the primary model, 200 for the other Cox models“ + čas v hodinách + cenzorovanie v čase zberu timeline | `a05_rq3.py` r. 196–256 |
| C11 | IV-F RQ3, zmiešaný model | bez orezania | „(lifetimes below one minute set to one minute)“ | `a05_rq3.py` r. 310 |
| C12 | II, Bissyandé et al. | „adopted by only part of them … linked to project popularity and activity“ | „about 20 000 GitHub projects … only about 30 % of the projects had any issues … correlates strongly with project popularity (watchers and forks)“ | presné podľa textu článku [1] (Sec. IV-A, RQ5) |
| C13 | II, Cabot et al. | „used in only a minority … with bug, enhancement, and question among the most frequent concepts“ | „more than three million GitHub projects … label mechanism is scarcely used, projects use labels in different ways, using labels favours the resolution of issues“ | druhú časť pôvodného tvrdenia sa nepodarilo overiť; nová verzia vychádza z abstraktu [6] |
| C14 | II, Herzig et al. | „about one third of the reports filed as bugs were not bugs“ | „33.8 % of the bug reports did not refer to corrective maintenance“ | presné znenie podľa [8] |
| C15 | II, Ticket Tagger | „predict bug, enhancement, or question from the issue text“ | „predict the type label of a GitHub issue from its title and description“ | podľa abstraktu [9] |
| C16 | II, Kikas et al. | „improve lifetime prediction“ | „complement static features in predicting issue lifetime“ | podľa abstraktu [2] |
| C17 | II, Zimmermann et al. | „reopened bugs and the work practices behind them“ | „when and why bug reports are reopened, including the reasons reported by developers“ | „work practices“ abstrakt nepodporuje |
| C18 | II, Poncin et al. | „showed that recorded events can be assembled into process models“ | „proposed applying process mining … by combining and matching the events … into event logs“ | podľa abstraktu [5] |
| C19 | II a VI, Wessel et al. | „Bots increasingly act in issue trackers“; „in line with the growing role of bots“ | „Bots are used in a substantial share of popular open-source projects to automate repetitive tasks“; „consistent with bots automating maintenance tasks“ | [12] skúma botov pri pull requestoch (26 % z 351 projektov), nie v issue trackeroch |
| C20 | V-A | „All frequent patterns … consist of comments and labels“ | „The ten most frequent patterns … consist only of comments and labels (or no event)“ | presný rozsah tvrdenia |
| C21 | V-A, obr. 1 | stĺpcový graf top-10 vzorov (duplikoval tabuľku II, stlačený) | graf pokrytia top-k vzorov pre dve reprezentácie + veta o 242 opakujúcich sa vzoroch; obrázok presunutý za prvú citáciu | duplicita, čitateľnosť, umiestnenie podľa šablóny |
| C22 | V-B | „almost no documentation or question issues“ | „no documentation or question issues“ | natívne typy neobsahujú ani jeden z týchto typov |
| C23 | VI | „the repository was the strongest source of variation: it determines …“ | „the repository was a major source of variation: … all differed strongly between repositories“ | „strongest“ nebolo testované |
| C24 | VI | „our type effects would have looked several times larger than they are“ | kvantifikované: η²_H = 0,057 v súhrne oproti parciálnemu η² = 0,010 v rámci repozitárov | overiteľné tvrdenie |
| C25 | VI | „The strong early effect in RQ3 is therefore driven by issues closed on their first day“ | „This suggests that the strong early effect in RQ3 comes mainly from issues … which the landmark analysis excludes“ | interpretácia, nie dôkaz |
| C26 | VII-A | — | veta o chýbajúcich cross-reference udalostiach | nová hrozba konštrukčnej validity |
| C27 | VIII | „The repository, not the issue type, is the main determinant of how issues are handled.“ | „Patterns, type coverage, and the strength of the complexity–lifetime association differed strongly between repositories, whereas the issue type had only a small effect on complexity.“ | príliš silné tvrdenie |

## 2. `scripts/make_assets.py`

| Zmena | Dôvod |
|---|---|
| obr. 1: namiesto `fig_rq1_top_patterns` sa vytvára `fig_rq1_coverage` (kumulatívne pokrytie, `pattern` a `pattern_collapsed` z `issue_metrics.csv`) | C21 |
| tabuľka V: hlavičky a poznámka „ε²“ → „η²_H“ | C8 |
| `numbers_used.json` obsahuje aj `fig1_coverage` | audit trail |

## 3. Vygenerované súbory (znova vytvorené skriptom)

- `figures/fig_rq1_coverage.pdf/.png` (nové).
- `figures/fig_rq1_top_patterns.pdf/.png` sa už nepoužívajú; podľa pravidla „neodstraňuj súbory“ zostali v priečinku.
- `tables/tab_rq2_robust.tex` (η²_H); ostatné tabuľky sú obsahovo bez zmeny (znova vygenerované).
- `main.pdf`, `main.aux/.bbl/.blg/.log` (nová kompilácia): 10 strán.

## 4. Nové súbory

- `audit/verify_numbers.py`: automatická kontrola čísel.
- `audit/NUMERICAL_VERIFICATION.csv`, `audit/numeric_coverage.txt`.
- `audit/METHODOLOGY_VERIFICATION.md`, `audit/FINAL_CHECKLIST.md`, `audit/FINAL_AUDIT_REPORT.md`, `audit/AUDIT_CHANGELOG.md`.

## 5. Dokumentácia `paper_v2`

- `README.md`: aktualizovaný popis obr. 1, η²_H a rozsahu.
- `ARTICLE_QUALITY_REPORT.md`: doplnená poznámka, že audit ho v častiach o rozsahu, ε² a obr. 1 nahrádza.

## Oprava 2026-11-25 (po odovzdaní prvej verzie do gitu)

| # | Miesto | Pôvodne | Teraz | Dôvod |
|---|---|---|---|---|
| D1 | `a05_rq3.py`, interakcia s log t | `log_cum × log(stop)`; HR 18,2 (1 h) → 4,5 → 1,9 → 1,01 → 0,34 (1 rok) | log t v čase udalosti; HR 2,95 → 2,28 → 1,95 → 1,74 → 1,42; modely po oknách veku 4,48 → 1,44 | pôvodná konštrukcia používala budúci čas issues v riziku; potvrdené simuláciou |
| D2 | záver RQ3 (abstrakt, V-C, VI, VIII, obr. 5, tab. VII) | „vzťah sa po mesiaci obracia“ | „viac aktivity súvisí s rýchlejším uzavretím v každom veku“ | dôsledok D1 |
| D3 | RQ3 | — | rozklad na nedávnu a staršiu aktivitu, landmark modely (exploratívne, priznané v VII-D) | vysvetľuje, odkiaľ súvislosť pochádza |
| D4 | RQ1 a VII-A, cross-reference | „API ich nevrátilo“ | zmerané živou kontrolou náhodnej vzorky (`a10_crossref_check.py`) | API ich bez tokenu vracia |
| D5 | Data Availability | „na vyžiadanie, dáta sa nezverejňujú“ | odkaz na repozitár; uvedené, že dáta obsahujú názvy issues | požiadavka zadania; oprava nepresnosti |
| D6 | Related Work | 14 zdrojov do roku 2019 | + 4 zdroje 2023–2026, z toho 3 z MSR (Crossref + abstrakt) | zadanie odkazuje na MSR 2024–2026 |
| D7 | kontrola integrity | 87 súborov vrátane README a prezentácie, závislá od konca riadkov (v čerstvom klone zlyhala) | 60 súborov `src/` a `data/`, nezávislá od konca riadkov | reprodukovateľnosť z klonu |

Konštantné Coxove modely (HR 2,07 / 1,67 / 1,40 / 1,33), RQ1, RQ2 a korelácie sa nezmenili.

## Oprava 2026-11-26: krížové odkazy (druhý zber)

| # | Miesto | Pôvodne | Teraz | Dôvod |
|---|---|---|---|---|
| E1 | dáta | 72 472 udalostí bez `cross-referenced` | + `crossrefs_v2.csv`: 7 245 krížových odkazov vytvorených pred prvým zberom (64 neskorších vyradených); spolu 79 717 | fine-grained token ich API nevracia (test 0/34), klasický token áno (34/34); `src/collect_crossrefs_v2.py`, `src/build_crossrefs_v2.py` |
| E2 | analýza | `common.load` čítal iba `events_v2.csv` | pridáva `crossrefs_v2.csv` (`collection_pass` = 2); `a02` ukladá `pattern_first_pass` a `crossref_count`; `a03` má variant bez krížových odkazov; nový `a11_crossref_agreement.py` | krížové odkazy sú pomocné udalosti: menia vzory a dĺžku vzoru, nie metriky zložitosti ani Coxove modely |
| E3 | validácia | — | druhý zber = kontrola bez tokenu vo všetkých 120 issues (252 odkazov) | nezávislé overenie zberu |
| E4 | IV-B, IV-C | „we could not determine why they were missing“ | príčina (token), druhý zber, počty tried udalostí, boti 10,8 → 10,5 % | E1 |
| E5 | RQ1 (abstrakt, V-A, tab. II, III, obr. 1, VI, VIII) | COMMENT 8,4 %, top-5 21,2 %, 2 657 vzorov, 50,0 % jedinečných, V = 0,32 | 7,9 %, 19,4 %, 2 907, 55,5 % (abstrakt „more than half“), V = 0,31; nový riadok tab. III bez krížových odkazov | E1; top-5 vzorov rovnaké v rovnakom poradí |
| E6 | RQ1, odsek o krížových odkazoch | odhad zo živej kontroly (≤ 62 % jedinečných) | skutočný vplyv (2 003 issues, 41,5 %) + živá kontrola ako potvrdenie | E1 |
| E7 | V-C, časté vzory | 1,7–6,1 h vs. 120,7 h, η²_H 0,167, parciálne η² 0,153 | 1,4–4,5 h vs. 119,0 h, 0,174, 0,159 | skupiny vzorov sa zmenili |
| E8 | VI, doplnkové | aktivita bota HR 1,39 (1,18–1,63) | 1,37 (1,17–1,61) | krížové odkazy od botov |
| E9 | VII-A | nevysvetlená chýbajúca udalosť | druhý zber o 2 týždne neskôr; stratené odkazy zo zmazaných zdrojov | nová hrozba namiesto starej |

Nezmenené: počet a typy lifecycle udalostí, RQ2, korelácie počtu udalostí, všetky Coxove modely. `verify_numbers.py`: 386 PASS. Článok má 10 strán.
