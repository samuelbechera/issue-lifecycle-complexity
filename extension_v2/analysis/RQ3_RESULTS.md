# RQ3: Is issue lifecycle complexity associated with issue lifetime?

Skript: `analysis/scripts/a05_rq3.py`. Výsledky: `results/rq3/`. Grafy: `figures/rq3/`.

- **Hlavná životnosť:** `closed_at − created_at`, iba pri uzavretých issues (4 827).
- **Otvorené issues** (855) majú životnosť neznámu. Vstupujú iba do analýzy prežitia ako **pravostranne cenzorované** v čase zberu (`censored_at`, sledovanie 681–1 047 dní). Nikde sa nepovažujú za uzavreté.

## 1. Korelácie (uzavreté issues, n = 4 827)

| Metrika | Spearman ρ | 95 % CI (Fisher) | 95 % CI (bootstrap repozitárov) | Pearson r (surové) | Pearson r (log1p) |
|---|---:|---|---|---:|---:|
| **event_count** | **0,531** | 0,511–0,551 | 0,470–0,584 | 0,288 | 0,519 |
| **distinct_event_types** | **0,384** | 0,360–0,408 | 0,304–0,454 | 0,238 | 0,376 |
| pattern_length | 0,561 | 0,541–0,580 | 0,508–0,607 | 0,238 | 0,540 |
| comment_count | 0,447 | 0,424–0,469 | 0,380–0,515 | 0,194 | 0,428 |
| event_count_human (bez botov) | 0,488 | 0,467–0,510 | 0,438–0,537 | 0,291 | 0,472 |
| event_count_nolabel | 0,479 | 0,457–0,501 | 0,414–0,539 | 0,258 | 0,463 |
| pattern_diversity | 0,306 | 0,280–0,331 | 0,213–0,386 | 0,198 | 0,317 |
| reopen_count | 0,096 | 0,068–0,124 | 0,066–0,126 | 0,054 | 0,097 |

- Všetky Holm-korigované p < 10⁻¹⁵.
- Pearsonova korelácia na surových hodnotách je výrazne nižšia, pretože životnosť je extrémne šikmá (priemer je 35× medián). Po log-transformácii sa blíži Spearmanovej.
- Graf: `figures/rq3/rq3_events_vs_lifetime.png`. Medián životnosti rastie s počtom udalostí; Q1–Q3 je v grafe uvedené pre každý počet udalostí s n ≥ 20.

## 2. Zohľadnenie repozitárov

| Analýza | event_count | distinct_event_types |
|---|---:|---:|
| ρ bez zohľadnenia repozitára | 0,531 | 0,384 |
| súhrnné ρ v rámci repozitárov (metóda v1, stratifikovaná permutácia 10 000×, p ≤ 0,0001) | **0,492** | 0,357 |
| metaanalýza ρ po repozitároch (náhodné efekty, k = 30) | 0,506 (0,435–0,571) | 0,355 (0,278–0,429) |
| 95 % predikčný interval pre nový repozitár | **0,07–0,78** | −0,08–0,68 |
| heterogenita I² | **0,90** | 0,89 |
| repozitáre s ρ významným po Holmovej korekcii | 27 / 30 | — |
| leave-one-repository-out ρ | 0,520–0,546 | — |

- **Lineárny zmiešaný model** log(životnosť) ~ log1p(metrika) + (1 | repozitár): koeficient pre event_count je 2,62 (95 % CI 2,50–2,75). Zdvojnásobenie (1 + počtu udalostí) zodpovedá približne 6,2-násobnej životnosti. Pre distinct_event_types je koeficient 3,82 (3,55–4,09). Zmiešaný model sa týka iba uzavretých issues, takže je podmienený uzavretím (citlivostná analýza).
- **Súvislosť je kladná takmer v každom repozitári, ale jej sila sa veľmi líši:**
  - ρ = 0,79 v react, hugo, protobuf a angular (0,74–0,79),
  - ρ = 0,06 v psf/requests (nevýznamné), 0,15 v spring-boot a 0,17 v netty.
  - Graf: `figures/rq3/rq3_forest_per_repository.png`.

## 3. Životnosť podľa najčastejších vzorov (uzavreté issues)

| Skupina | n | Medián životnosti (h) | Q1–Q3 (h) | Najväčší podiel jedného repozitára |
|---|---:|---:|---|---:|
| CREATE→COMMENT→CLOSE | 382 | 1,86 | 0,46–10,0 | 19 % |
| CREATE→LABEL→LABEL→COMMENT→CLOSE | 200 | 1,45 | 0,16–10,1 | 32 % |
| CREATE→LABEL→COMMENT→CLOSE | 174 | 2,69 | 0,48–25,3 | 20 % |
| CREATE→COMMENT→COMMENT→CLOSE | 100 | 4,46 | 0,79–21,1 | 15 % |
| CREATE→CLOSE | 80 | 1,87 | 0,32–10,3 | 16 % |
| ostatné vzory | 3 891 | **119,0** | 11,7–1 598 | 5 % |

(Vzory vrátane krížových odkazov z druhého zberu, 2026-11-26; predtým 1,7–6,1 h oproti 120,7 h, ε² = 0,167, parciálne η² = 0,153.)

- **Kruskal–Wallis:** H(5) = 846,0, p < 10⁻¹⁸⁰, **ε² = 0,174**.
- **Dunn (Holm):** všetkých 5 častých vzorov má kratšiu životnosť ako „ostatné“ (|z| 8,6–20,5, p < 0,001). Medzi sebou sa časté vzory nelíšia (Holm p ≥ 0,05).
- **Stratifikovane podľa repozitára** (metóda v1): Q(5) = 760,4, permutačné p ≤ 0,0001, **parciálne η² = 0,159**. KW v rámci repozitárov je významný v 25 z 28 repozitárov, kde ho bolo možné vypočítať.
- S pravidlami v1 pre vzory: ε² = 0,157, parciálne η² = 0,141.
- Graf: `figures/rq3/rq3_lifetime_by_pattern.png`.

## 4. Analýza prežitia (všetky issues, n = 5 682; 855 cenzorovaných)

**Kaplan–Meier** (`rq3_km_summary.csv`, `figures/rq3/rq3_km_groups.png`):

| Skupina | n | Medián KM (h) | Otvorené po 24 h | Po 7 dňoch | Po 30 dňoch | Po 1 roku |
|---|---:|---:|---:|---:|---:|---:|
| všetky issues | 5 682 | **127,4** (5,3 dňa) | 64,4 % | 47,8 % | 37,0 % | 21,5 % |
| skupina A (7 pôvodných repozitárov) | 888 | 89,7 | 60,9 % | 45,2 % | 35,2 % | 18,5 % |
| skupina B (24 nových) | 4 794 | 137,9 | 65,0 % | 48,2 % | 37,3 % | 22,1 % |

Medián životnosti iba uzavretých issues (51,5 h) **podceňuje** skutočnú dĺžku životného cyklu, pretože vynecháva cenzorované issues. KM medián je 2,5-krát dlhší.

**Log-rank:** repozitáre χ²(30) = 884,5, p < 10⁻¹⁶⁰; jazykové strata skupiny B χ²(5) = 109,6, p < 10⁻²¹. Druhý test pracuje na úrovni issues a ignoruje zhlukovanie; na úrovni repozitárov rozdiel medzi jazykmi nie je významný (SUPPLEMENTARY_ANALYSES.md).

**Coxov model s časovo premennou komplexitou.** Kovariát je log1p(počet lifecycle udalostí **do času t**), takže model nepoužíva informáciu z budúcnosti. Stratifikácia je podľa repozitára; neistota je z bootstrapu repozitárov (statsmodels PHReg pri vstupných časoch robustné chyby nedáva). Kontrola lifelines dáva HR 2,075, teda zhodu.

| Model | HR na +1 log1p(kumulatívne udalosti) | 95 % CI (bootstrap repozitárov) |
|---|---:|---|
| stratifikovaný, bez oneskorenia | **2,07** | 1,91–2,29 |
| oneskorenie 1 h (udalosti sa počítajú až hodinu po vzniku) | 1,40 | 1,28–1,52 |
| oneskorenie 24 h | 1,33 | 1,21–1,44 |
| nestratifikovaný | 1,67 | 1,43–1,96 |
| po repozitároch (30) | HR 1,57–5,32, všetky > 1 a Holm-významné | — |

HR > 1 znamená, že **issue s väčšou doterajšou aktivitou sa v danom okamihu uzatvára rýchlejšie**, nie pomalšie. Časť efektu tvorí aktivita tesne pred uzavretím (pokles z 2,07 na 1,40 pri oneskorení 1 h), ale efekt zostáva aj pri oneskorení 24 h.

**Závislosť od veku issue (opravené 2026-11-25).** Pôvodná verzia počítala interakciu ako `x · log(stop)`, teda s koncom vlastného intervalu každého issue. Issues v rizikovej množine tak vstupovali s časom z budúcnosti a vznikol zdanlivý pokles HR až na 0,34 po roku. Správne sa log t vyhodnocuje v čase práve nastávajúceho uzavretia pre všetky issues v riziku (`analysis/scripts/cox_tv.py`, simulačný test `tests/test_cox_tv.py`). Po oprave: β₁ = −0,08 (95 % CI −0,12 až −0,04) bez oneskorenia, +0,03 s oneskorením 1 h aj 24 h. HR v oknách veku issue:

| Vek issue | 0–1 h | 1–24 h | 1–7 dní | 7–30 dní | 30 dní – 1 rok | > 1 rok |
|---|---:|---:|---:|---:|---:|---:|
| HR (bez oneskorenia) | 4,48 | 2,23 | 1,92 | 1,77 | 1,84 | 1,44 |
| HR (oneskorenie 1 h) | — | 1,16 | 1,48 | 1,55 | 1,58 | 1,29 |
| HR (oneskorenie 24 h) | — | — | 1,18 | 1,43 | 1,47 | 1,25 |

**HR je nad 1 v každom okne; vzťah sa neobracia.** Intervaly: `results/rq3/rq3_cox_age_windows.csv`, graf `figures/rq3/rq3_cox_hr_over_time.png`.

**Nedávna a staršia aktivita (exploratívne).** Ak sú udalosti posledných 30 dní a staršie udalosti dva samostatné kovariáty, nedávne majú HR 2,70 (2,43–2,98) a staršie 0,98 (0,86–1,12). S oneskorením 24 h 1,70 (1,52–1,93) a 1,05 (0,88–1,20). Landmark modely: aktivita nahromadená do veku 24 h / 7 dní / 30 dní / 1 rok má HR 1,10 / 1,10 / 1,05 / 1,05 a všetky CI obsahujú 1. S uzavretím teda súvisí to, že sa na issue práve niečo deje, nie koľko sa na ňom dialo predtým. (`rq3_cox_recent_vs_old.csv`, `rq3_cox_landmarks.csv`)

## 5. Citlivostná analýza (Spearman ρ, event_count)

| Varianta | n | ρ event_count | ρ distinct |
|---|---:|---:|---:|
| hlavná | 4 827 | 0,531 | 0,384 |
| životnosť podľa pravidla v1 | 4 827 | 0,530 | 0,382 |
| metriky aj životnosť podľa v1 | 4 827 | 0,527 | 0,371 |
| bez konverzií na diskusie | 4 762 | 0,530 | 0,389 |
| iba skupina A | 774 | 0,597 | 0,381 |
| iba skupina B | 4 053 | 0,519 | 0,386 |
| bez udalostí botov | 4 827 | 0,488 | — |
| bez labelových udalostí | 4 827 | 0,479 | — |
| bez jedného repozitára (31 behov) | 4 627–4 818 | 0,520–0,546 | — |

Dvojité uzavretia neovplyvňujú `event_count`, pretože CLOSE sa nezapočítava. Vo vzoroch sa zlučujú a variant v1 bez zlučovania dáva rovnaký záver (sekcia 3).

## 6. Odpoveď na RQ3

**Áno, komplexita životného cyklu súvisí so životnosťou, ale povaha tejto súvislosti je iná, než naznačuje samotná korelácia.**

1. Uzavreté issues s viacerými udalosťami majú dlhšiu životnosť: ρ = 0,53 pre počet udalostí a 0,38 pre rôznorodosť. Súvislosť je stabilná pri všetkých citlivostných variantoch a v rámci repozitárov (0,49), ale **veľmi heterogénna medzi repozitármi** (I² = 0,90, ρ od 0,06 po 0,79).
2. Issues s najčastejšími krátkymi vzormi sa uzatvárajú za hodiny (medián 1,4–4,5 h), ostatné za dni (119,0 h). Efekt je stredne veľký a zostáva aj v rámci repozitárov (ε² = 0,17; parciálne η² = 0,16).
3. **Pri porovnaní issues rovnakého veku** (Cox s časovo premennou aktivitou, vrátane otvorených issues) súvisí väčšia doterajšia aktivita s **rýchlejším** uzavretím v každom veku issue. Túto súvislosť nesie nedávna aktivita; udalosti staršie ako 30 dní s rýchlosťou uzatvárania nesúvisia.

Kladná korelácia celkového počtu udalostí so životnosťou teda vo veľkej miere odráža **čas na nazbieranie udalostí** (expozíciu), nie to, že by komplexnejšie issues boli vo všeobecnosti pomalšie. **Všetky výsledky sú observačné a neumožňujú kauzálne závery.**
