# FINAL CHECKLIST

Dátum: 2026-11-13 · PDF: `paper_v2/main.pdf` (10 strán) · Stav po opravách auditu.

| # | Oblasť | Kontrola | Stav | Vysvetlenie |
|---:|---|---|---|---|
| 1 | Metodika | lifecycle, pomocné a closure udalosti opísané podľa kódu | PASS | po oprave C1–C3; 43 524 + 23 723 + 5 225 = 72 472, 0 nezaradených |
| 2 | Metodika | `closed`/`reopened`: zaradenie | PASS | `closed` = samostatná trieda; `reopened` (194) = lifecycle, počíta sa do `event_count` |
| 3 | Metodika | CREATE a CLOSE v `event_count` | PASS | nepočítajú sa (ani skoršie CLOSE); overené na 4 827/4 827 issues |
| 4 | Metodika | opakované uzavretia | PASS | ±5 s okolo `closed_at` → 1 finálny CLOSE; skoršie CLOSE zostávajú vo vzore |
| 5 | Metodika | diskusie | PASS | 65 ponechaných; koniec `closed_at`; konverzia pred `closed_at` pri 63 |
| 6 | Metodika | udalosti po `closed_at` | PASS | vylúčené |
| 7 | Metodika | zhodné časy | PASS | poradie z API; citlivosť: abecedne a 200 náhodných poradí |
| 8 | Metodika | `event_count` definícia | PASS | po oprave C6; reprodukované z tokenov |
| 9 | Metodika | `distinct_event_types` definícia | PASS | reprodukované z tokenov |
| 10 | Metodika | `pattern_length`, `comment_count`, `reopen_count`, bez labelov, bez botov | PASS | po oprave C5, C7 |
| 11 | Metodika | rovnaké definície v RQ2 a RQ3 | PASS | RQ2 a korelácie z `issue_metrics.csv`; Cox používa tú istú množinu lifecycle udalostí kumulatívne |
| 12 | Životnosť | `closed_at − created_at`, otvorené bez životnosti | PASS | 0 otvorených issues so životnosťou |
| 13 | Životnosť | cenzorovanie (`censored_at`, `closed_event = 0`) | PASS | otvorené issues nikde nie sú uzavreté |
| 14 | Životnosť | KM, Cox, časovo premenný kovariát, oneskorenie 1 h/24 h, interakcia log t, strata | PASS | pôvodné PASS bolo nesprávne pre interakciu s log t; opravené 2026-11-25 (AUDIT_CHANGELOG, časť 2026-11-25) |
| 15 | Životnosť | počet bootstrap replikácií | PASS | po oprave C10 (300 / 200) |
| 16 | RQ1 | počty, vzory, pokrytie, jedinečné, CI, repozitáre, citlivosť | PASS | 54 riadkov v `NUMERICAL_VERIFICATION.csv` |
| 17 | RQ1 | zmena prvého vzoru pri zlúčení opakovaní vysvetlená | PASS | 14,9 % oproti 12,6 % |
| 18 | RQ2 | A, B, konsenzus, F/E, počty kategórií, Unknown | PASS | 1 492 + 372 + 172 + 221 + 285 + 2 285 = 4 827 |
| 19 | RQ2 | κ, bootstrap, KW, Holm, stratifikované testy, GEE, bez labelov | PASS | všetky hodnoty overené |
| 20 | RQ2 | veľkosť efektu správne pomenovaná | PASS (článok) / WARNING (analýza) | článok teraz η²_H so vzorcom; výstupy analýzy ju stále nazývajú `epsilon_squared` |
| 21 | RQ2 | zhoda klasifikátorov nie je presnosť; žiadna manuálna validácia, P/R/F1 | PASS | výslovne uvedené v IV-E, V-B, VII-A, VII-D |
| 22 | RQ2 | Feature < Bug nie je prezentované ako zistenie | PASS | výslovne „not robust … do not interpret it as a finding“ |
| 23 | RQ3 | Spearman, CI, metaanalýza, I², repozitáre, KM, Cox, HR(t), PH | PASS | všetky hodnoty overené |
| 24 | RQ3 | asociácia ≠ kauzalita | PASS | „observational and do not support causal claims“; interpretácie označené ako interpretácie |
| 25 | Čísla | všetky číselné tvrdenia | PASS | 317/317 riadkov PASS; pokrytie čísel v texte: zvyšné tokeny sú konštanty dizajnu alebo časti overených zápisov |
| 26 | Čísla | matematická konzistentnosť | PASS | súčty v tabuľkách I a IV, percentá v tabuľke II, hodnoty vnútri CI v tabuľkách II a VII |
| 27 | Tabuľky | 7 tabuliek: zdroj, popis, čitateľnosť, nič nepreteká | PASS | generované priamo z CSV; 0 overfull boxov |
| 28 | Obrázky | 5 obrázkov: zdroj, osi, jednotky, čitateľnosť, orezanie | PASS | obr. 1 nahradený (duplikoval tabuľku II a bol stlačený); obr. 2 os pokrýva 90. percentil (max. 15) |
| 29 | Obrázky | duplicitné informácie | PASS | po oprave C21 |
| 30 | Šablóna | `\documentclass[conference]{IEEEtran}`, US Letter, 2 stĺpce, Times | PASS | 612 × 792 pt; trieda zo stiahnutej šablóny |
| 31 | Šablóna | nadpisy, popisy, číslovanie, `[n]` citácie, IEEE bibliografia | PASS | IEEEtran.bst; poradie podľa prvej citácie |
| 32 | Šablóna | pretečenia, text mimo okrajov, osamotené nadpisy, chybné odkazy | PASS | 0 overfull, 0 undefined; 9 underfull (len typografické, v úzkych stĺpcoch); vizuálne skontrolovaných 10/10 strán |
| 33 | Šablóna | prázdne miesto | WARNING | strana 10 obsahuje iba referencie [6]–[14]; nie je to chyba, iba vzhľad |
| 34 | Rozsah | hlavný text 7–10 strán | PASS | **8,34 strany** (presné meranie pozícií cez `\pdfsavepos`) |
| 35 | Citácie | 10–15 zdrojov, všetky citované, žiadne nepoužité ani duplicitné | PASS | 14 = 14 = 14; 0 duplicitných DOI |
| 36 | Citácie | bibliografické údaje a DOI | PASS | overené cez Crossref (14/14) |
| 37 | Citácie | tvrdenia o obsahu citovaných prác | PASS | po opravách C12–C19 overené z textu alebo abstraktu všetkých 10 prác z Related Work |
| 38 | Samostatnosť | žiadny odkaz na prvý článok, `1.pdf`, „previous/earlier/first“ | PASS | grep cez `paper_v2` (.tex, .bib) |
| 39 | Abstrakt | cieľ, dataset, obsah RQ, výsledky, bez preháňania | PASS | všetky čísla v abstrakte overené |
| 40 | Záver | odpoveď na RQ1–RQ3 bez nových tvrdení | PASS | po oprave C27 |
| 41 | Kompilácia | pdflatex + bibtex bez chýb | PASS | 0 chýb, 0 varovaní BibTeX |
| 42 | Integrita | pôvodné súbory, dáta, skripty, výsledky | PASS | 87 súborov SHA-256 OK; spracované dáta OK; 114 výstupov = manifest; mimo `paper_v2` sa v `extension_v2` nič nezmenilo |
| 43 | Integrita | git | PASS | iba `?? extension_v2/`; žiadny commit, staging, push ani reset |
| 44 | Obmedzenie | manuálna validácia klasifikácie | WARNING | nevykonaná (podľa zadania); presnosť typov neznáma, v článku uvedené |
| 45 | Obmedzenie | cross-reference udalosti | PASS | doplnené druhým zberom 2026-11-26 (`crossrefs_v2.csv`, 7 245); zhoda so živou kontrolou 120/120; výsledky s nimi aj bez nich |

**Súhrn:** 41 PASS, 4 WARNING (č. 20 časť analýzy, 33, 44, 45), 0 FAIL.
