# EARLY ACTIVITY ANALYSIS PLAN: aktivita počas prvých 24 a 48 hodín

Stav: **návrh.** Na nových dátach sa nič nepočítalo. Čísla v sekcii 2 sú pilotná deskriptíva z *pôvodných* 681 issues a slúžia iba na posúdenie realizovateľnosti. Nie sú to výsledky.

## 1. Prečo je táto analýza vedecky dôležitá

Pôvodná RQ3 ukázala, že viac udalostí ide spolu s dlhšou životnosťou (ρ = 0,495). Článok však sám priznáva, že **smer súvislosti nemožno určiť**: issue, ktoré je otvorené dlhšie, má viac času na nazbieranie udalostí. Ide o *time-at-risk* (expozičný) confounding.

Analýza prvých 24/48 hodín tento problém rieši **dizajnom**. Všetky porovnávané issues majú rovnako dlhé pozorovacie okno, takže rozdiely v aktivite nemôžu vzniknúť z rozdielnej dĺžky expozície. Táto časť má preto najväčší potenciál priniesť nový, metodologicky čistejší poznatok. Zároveň ju treba spraviť najstarostlivejšie.

## 2. Pilotná realizovateľnosť na pôvodných dátach

| Ukazovateľ (pôvodných 681 issues) | Hodnota |
|---|---|
| Uzavreté pred 24 h | 383 (56,2 %) |
| Uzavreté pred 48 h | 426 (62,6 %) |
| Ešte otvorené v 24. hodine (risk set L = 24 h) | 298 |
| Ešte otvorené v 48. hodine | 255 |
| Risk set 24 h v psf/requests | **iba 13** |
| Prvý label do 36 sekúnd od vytvorenia | 110 zo 180 issues s labelom (šablóna, bot alebo auto-label) |

**Záver pilotu:** pôvodné dáta na RQ4 **nestačia**. Risk sety sú malé, v niektorých repozitároch skoro prázdne, a vzorka je podmienená uzavretím (pozri PROJECT_AUDIT L1). RQ4 sa bude analyzovať **iba na nových kohortových dátach**. Pôvodné dáta poslúžia nanajvýš ako deskriptívne porovnanie.

## 3. Definície času a okien

- `t0` = `issue.created_at` (UTC). Udalosť CREATE v timeline nie je.
- `T` = čas finálneho uzavretia (posledná udalosť `closed`, inak `closed_at`). Pri otvorených issues platí `T = ∞` a issue je **cenzorované** v čase `C` = čas zberu (snapshot), uložený pri každom issue.
- Landmark `L ∈ {24 h, 48 h}`. Citlivostne aj `L = 1 h` a `L = 7 d`.
- Okno aktivity: **[t0, t0 + L]**, obe hranice vrátane. Udalosť s timestampom presne `t0 + L` sa započíta. Pravidlo je pevné a zdokumentované.
- Pre issues uzavreté pred `L` je efektívne okno `[t0, T)`. **Udalosti v rovnakej sekunde ako finálne uzavretie** (napríklad `locked` a `converted_to_discussion` pri konverzii na diskusiu) sa označia ako `closing_action` a do skorej aktivity sa nepočítajú. Patria k aktu uzavretia.

## 4. Metriky skorej aktivity

Každá metrika sa počíta pre L = 24 h aj 48 h, vždy vo verzii **all actors** a **human actors only** (bez botov, pozri sekciu 7).

| Premenná | Definícia | Poznámka |
|---|---|---|
| `ev_L` | počet *lifecycle* udalostí (množina z `build_patterns.LIFECYCLE_EVENTS`, opravená o N3) v okne | rovnaká definícia ako pôvodná metrika, kvôli porovnateľnosti |
| `ev_all_L` | počet všetkých udalostí vrátane pomocných | citlivostný variant |
| `com_L` | počet `commented` v okne | |
| `com_nonauthor_L` | komentáre od iného účtu než autora issue | porovnáva sa hash ID účtu, login sa neukladá (REPRODUCIBILITY_PLAN) |
| `types_L` | počet rôznych normalizovaných typov udalostí v okne | nezávisí od poradia pri rovnakých timestampoch |
| `t0_events` | udalosti s timestampom ≤ t0 + 60 s | **samostatne**, pretože ide o šablónu, bota alebo auto-triage, nie o reakciu komunity |
| `ttfc` | čas do prvého komentára (h) | **cenzorovaná premenná**, pozri nižšie |
| `ttfc_nonauthor` | čas do prvého komentára od niekoho iného než autora | hlavný ukazovateľ „prvej odozvy“ |
| `ttfl` | čas do prvého labelu (h) | cenzorovaná. Varianty: všetky labely / iba po t0 + 60 s (triage label) |
| `first_responder_assoc` | `author_association` prvého ne-autorského komentára (MEMBER, OWNER, COLLABORATOR, CONTRIBUTOR, NONE…) | **overené v pilote:** timeline komentáre majú `author_association` vyplnené v 1 613/1 613 prípadoch; ďalší endpoint nie je potrebný |

### Čas do prvého komentára alebo labelu
Ak issue nedostane komentár pred uzavretím ani pred snapshotom, `ttfc` **nie je chýbajúca hodnota**. Je cenzorovaná v čase `min(T, C)`. Analyzuje sa Kaplan–Meierovým odhadom (medián času do prvej odozvy per repozitár) alebo v modeli prežitia. Uzavretie bez komentára sa dá chápať ako konkurenčná udalosť. Navrhujem reportovať kumulatívnu incidenciu „prvý komentár“ vs. „uzavretie bez komentára“ (competing risks). Nahradiť chýbajúci čas nulou alebo celou životnosťou je **zakázané**.

## 5. Ako spracovať issues uzavreté pred 24/48 h

Issues uzavreté pred landmarkom **nie sú chýbajúce dáta**. Sú to výsledky, a to najrýchlejšie uzavretia. Spracujú sa v troch oddelených analýzach:

| Analýza | Populácia | Otázka | Prečo takto |
|---|---|---|---|
| **A: deskriptívna** | všetky issues kohorty | Ako vyzerá aktivita v prvých L hodinách? | Pre issues uzavreté pred L je aktivita celým životným cyklom. Každé issue nesie príznak `window_complete = (T ≥ L)`. Rozdelenia sa reportujú zvlášť pre `T < L` a `T ≥ L`. |
| **B: landmark (hlavná RQ4)** | issues **otvorené a pozorované** v čase L (`T > L` a `C > L`) | Súvisí aktivita v [0, L] so **zvyšnou** životnosťou `T − L`? | Klasický landmark dizajn: prediktory sú merané pred L, výsledok vzniká po L. Žiadna udalosť po L sa nepoužije. |
| **C: rýchle uzavretie** | všetky issues | Aký podiel issues sa uzavrie pred L a s akým dôvodom (`state_reason`)? | Opisné. **Aktivitu v okne nepoužívame ako prediktor uzavretia pred L**, pretože je s ním kruhovo previazaná (krátke okno = málo udalostí). |

Podiel issues vylúčených z B (uzavretých pred L) sa reportuje per repozitár. Interpretácia B platí iba pre issues, ktoré „prežili“ L.

## 6. Prepojenie na výsledky

| Výsledok | Metóda (podrobne v STATISTICAL_ANALYSIS_PLAN.md) |
|---|---|
| Zvyšná životnosť `T − L` | Coxov model stratifikovaný podľa repozitára alebo so shared frailty; doplnkovo AFT (log-normal/Weibull). Otvorené issues sú cenzorované. |
| Dôvod uzavretia | cause-specific hazard pre `completed` vs. `not_planned` vs. `duplicate`, alebo Fine–Gray. Popisne: kumulatívna incidencia podľa kvartilov `ev_L` |
| Typ issue | `type_at_landmark` ako kovariát alebo modifikátor efektu. **Iba typ známy pred L** (CLASSIFICATION_PLAN, sekcia 6). |
| Repozitár | strata alebo náhodný efekt, plus samostatné odhady per repozitár (REPOSITORY_COMPARISON_PLAN) |

Spearmanova korelácia `ev_L` so životnosťou je **povolená iba deskriptívne** a iba pre uzavreté issues v risk sete, s výslovným upozornením na cenzorovanie.

## 7. Boti a automatizácia

Pre okná 24/48 h je to kritické. Botové triage akcie (`needs-triage` label, auto-komentár so šablónou, stale-bot) vznikajú v prvých sekundách až hodinách a mohli by vytvoriť umelú „skorú aktivitu“.

- Identifikácia: `actor.type == "Bot"` z API (nové pole v zbere), plus pôvodná menná heuristika ako citlivostný variant, plus manuálny zoznam projektových botov per repozitár (napríklad `triagebot`, `gopherbot`, `typescript-bot`, `angular-robot`). Zoznam sa schvaľuje pred analýzou.
- Všetky metriky sa reportujú v dvoch verziách: všetci aktéri a iba ľudia.
- Udalosti v t0 + 60 s sa počítajú zvlášť (`t0_events`).

## 8. Rovnaké timestampy

- Počty (`ev_L`, `com_L`, `types_L`) **nezávisia** od poradia pri zhode timestampov. Robustnosť je zaručená.
- Rozhodujúca je iba hranica okna: udalosť na `t0 + L` sa započíta (sekcia 3). Pri sekundovej presnosti GitHubu ide o zanedbateľný počet prípadov, ktorý sa reportuje.
- `ttfc` a `ttfl` pri zhode s inou udalosťou nie sú dotknuté.
- Zhoda s finálnym uzavretím rieši príznak `closing_action` (sekcia 3).
- Pre vzory v prvých L hodinách (ak by sa analyzovali) platí rovnaká citlivostná analýza poradia ako v pôvodnej štúdii, teda permutácia poradia v rámci zhodných timestampov.

## 9. Požadované dáta (nad rámec pôvodného zberu)

`created_at` issue, všetky udalosti timeline so `created_at` (stránkované), `actor.type`, ID aktéra (hashované), ID autora issue (hashované), `author_association` komentárov, `state_reason`, `closed_at`, `state` a **čas snapshotu** pri každom issue.

## 10. Minimálna veľkosť vzorky

Pre Coxov model platí orientačné pravidlo ≥ 10–20 udalostí (uzavretí) na parameter. Pri 20–30 repozitároch × 150–200 issues (≈ 4 000–5 000 issues) a odhadovanom risk sete 35–50 % pri L = 24 h (pilot: 44 %) to dáva **cca 1 500–2 500 issues v risk sete**, čo s veľkou rezervou stačí na 5–10 kovariátov. Per repozitár (cca 60–90 issues v risk sete) sa dajú odhadnúť iba jednoduché modely s 1–2 kovariátmi. Repozitáre s risk setom pod 30 sa v analýze per repozitár iba opíšu.

## 11. Čo táto analýza *nedokáže*

- Kauzalitu. Aj landmark dizajn je observačný: skorá aktivita môže byť markerom zložitosti issue, nie jej príčinou.
- Pôsobenie mimo GitHubu (Discord, mailing listy, interné trackery).
- Históriu editácie tela issue v REST API.
