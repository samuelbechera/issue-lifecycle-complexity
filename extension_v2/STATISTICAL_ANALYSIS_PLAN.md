# STATISTICAL ANALYSIS PLAN (SAP), extension_v2

Stav: **návrh na schválenie pred zberom dát.** Na neexistujúcich dátach sa nič netestovalo.
Plán sa po schválení zmrazí (`docs/SAP_v1_frozen.md` + SHA-256). Každá neskoršia odchýlka sa zapíše do `docs/SAP_deviations.md`.

## 1. Všeobecné princípy

1. **Konfirmačné vs. exploračné.** Konfirmačné sú iba analýzy uvedené v sekcii 4 ako *primárne*. Všetko ostatné sa v článku označí ako exploračné.
2. **Jednotka analýzy je issue, ale issues sú zhlukované v repozitároch.** Každá inferenčná analýza musí závislosť v rámci repozitára zohľadniť: stratifikáciou, náhodným efektom alebo klastrovo robustnými chybami. Pri 20–30 repozitároch je to prvýkrát reálne (pri 7 nebolo).
3. **Efekty pred p-hodnotami.** Pri každom teste sa uvádza veľkosť efektu s 95 % CI.
4. **Mnohonásobné porovnania:** Holm v rámci každej rodiny testov. Rodina = jedna RQ × jedna metrika. Naprieč RQ sa nekoriguje, rovnako ako v pôvodnej štúdii, a v článku sa to uvedie.
5. **α = 0,05**, obojstranne.
6. **Cenzorovanie:** ak sa zahrnú otvorené issues (odporúčané, pozri sekciu 3), životnosť sa **nikdy** neanalyzuje ako necenzorovaná premenná na celej vzorke. Analýza iba uzavretých issues je možná, ale výslovne podmienená a označená ako citlivostná.
7. **Reprodukovateľnosť:** fixné seedy, verzie knižníc v `requirements.txt` a každé číslo v článku má zdrojový riadok vo výsledkovom CSV.

## 2. Premenné

| Premenná | Typ | Zdroj |
|---|---|---|
| `lifetime_h` | spojitá, šikmá, cenzorovaná | `T − t0`, alebo `C − t0` pri otvorených |
| `event_status` | 1 = uzavreté, 0 = cenzorované | `state` |
| `closure_reason` | kategória: completed / not_planned / duplicate / unknown(null) | `state_reason` |
| `event_count`, `distinct_event_types` | počty | pôvodná definícia (v1-kompatibilná) |
| `ev_L`, `com_L`, `types_L`, `ttfc`, `ttfl` (L = 24, 48) | počty a cenzorované časy | EARLY_ACTIVITY_ANALYSIS_PLAN |
| `issue_type` | kategória (H1–H7) | CLASSIFICATION_PLAN |
| `repository` | klaster | — |
| `language` | kategória na úrovni repozitára (6 úrovní) | GitHub `language` |
| `group` | original (A) / new (B) | — |
| kovariáty repozitára | log(stars), log(počet issues v kohorte), podiel issues s labelom, podiel botových udalostí | sonda a zber |
| `created_month` | čas vytvorenia v kohorte | kontrola sezónnosti |

## 3. Dizajn vzorky z hľadiska štatistiky

- **Kohorta:** issues vytvorené v pevnom okne (návrh: 2024-01-01 až 2024-12-31), sledované až po snapshot (cca 23–35 mesiacov).
- **Výber:** náhodný výber (seed) do max. *n* = 200 issues na repozitár zo *všetkých* issues kohorty, **bez ohľadu na stav**. Repozitáre s menším počtom issues v kohorte sa zoberú celé.
- **Prečo:** odstraňuje to výber podmienený výsledkom (PROJECT_AUDIT L1) a vyrovnáva okná medzi repozitármi (L2). Strop *n* zároveň bráni tomu, aby veľké projekty (golang/go, rust-lang/rust) prevážili celú vzorku.
- **Váhy:** pri poolovaných deskriptívnych odhadoch „za issue v populácii repozitárov“ sa reportujú *nevážené* hodnoty (každý repozitár prispieva max. 200 issues) a citlivostne aj vážené inverznou pravdepodobnosťou výberu.

## 4. Metódy podľa výskumnej otázky

### RQ1: najčastejšie vzory (opisná)
- Frekvencie vzorov, pokrytie top-k a podiel unikátnych vzorov. Rovnaké transformácie ako pôvodne (merge repeats, bez MENTION/SUBSCRIBE).
- **Nové:** frekvencie per repozitár a stabilita top-k medzi repozitármi (Jaccard top-5 a top-10, bootstrap cez repozitáre pre CI pokrytia).
- **Nové:** citlivosť na poradie rovnakých timestampov (náhodná permutácia v rámci zhody, 1 000 opakovaní; reportuje sa rozpätie top-k).
- Pri otvorených issues sa vzor končí `… → (OPEN)` a do frekvencie uzavretých vzorov sa nepočíta. Reportuje sa zvlášť.

### RQ2: komplexita podľa typu
| Metóda | Otázka | Predpoklady | Obmedzenia |
|---|---|---|---|
| **Kruskal–Wallis + ε²** (pôvodná, kvôli porovnateľnosti) | líšia sa rozdelenia počtu udalostí medzi typmi? | nezávislé pozorovania, ordinálna premenná | **porušená nezávislosť** (repozitáre), citlivý na rozdiely v tvare rozdelenia, nie iba v polohe |
| **Dunn + Holm** | ktoré dvojice sa líšia | ako KW | rovnaké |
| **Primárne: negatívne binomická zmiešaná regresia** `event_count ~ type + log(exposure) + (1 \| repository)` | líši sa očakávaný počet udalostí medzi typmi po zohľadnení repozitára a **času expozície**? | podmienená NB distribúcia, náhodné interceptty normálne | potrebuje ≥ 15–20 repozitárov; offset/kovariát expozície = log(životnosť) |
| **Citlivostne:** ten istý model bez labelových udalostí v `event_count` | je rozdiel iba artefaktom triedenia (label = udalosť)? | — | — |

Ak sa nevykoná manuálna validácia klasifikácie, RQ2 sa reportuje iba **deskriptívne a podmienene na zdroji typu** (CLASSIFICATION_PLAN A-C2).

### RQ3: komplexita a životnosť
| Metóda | Otázka | Predpoklady | Obmedzenia |
|---|---|---|---|
| **Spearman ρ** (celkovo a per repozitár, pooled within-repo ρ ako pôvodne) | monotónna súvislosť | iba uzavreté issues; nezávislosť | **ignoruje cenzorovanie** a expozíciu. Iba pre porovnanie s v1. |
| **Meta-analýza ρ per repozitár** (Fisher z, náhodné efekty, DerSimonian–Laird alebo REML) | priemerná súvislosť a **heterogenita** medzi repozitármi (τ², I²) | ≥ 10 repozitárov s n ≥ 30 | odhad τ² je pri malom počte repozitárov nestabilný |
| **Coxov model so shared frailty (repozitár)** alebo **stratifikovaný podľa repozitára**: `Surv(lifetime, closed) ~ event_count_tv` | súvisí aktivita s hazardom uzavretia? | proporcionálne hazardy (overiť Schoenfeldovými reziduami); neinformatívne cenzorovanie | **`event_count` počítaný za celý život je budúca informácia** (immortal time bias). Platná je iba verzia s **časovo premenným kovariátom** (counting-process formát, kumulatívny počet udalostí do času t). |
| **CMH mean-score so stratifikovanou permutáciou** (pôvodná citlivostná metóda) | rozdiel životnosti medzi skupinami vzorov v rámci repozitárov | výmenné pozorovania v rámci repozitára | nezohľadňuje cenzorovanie. Iba uzavreté issues, porovnanie s v1. |

**Dôležité:** samotná RQ3 je kruhová (dlhší život vedie k viac udalostiam). Odporúčam preto v rozšírení interpretovať RQ3 hlavne cez **časovo premenný Cox** a cez **RQ4 (landmark)**. Spearman zostane iba ako replikácia pôvodného výsledku.

### RQ4: skorá aktivita a zvyšná životnosť (landmark)
| Metóda | Otázka | Predpoklady | Obmedzenia |
|---|---|---|---|
| **Primárne: Coxov model stratifikovaný podľa repozitára** na risk sete v L: `Surv(T − L, closed) ~ ev_L + com_L + I(t0_events>0) + type_at_L` | súvisí aktivita v [0, L] s hazardom neskoršieho uzavretia? | PH, neinformatívne cenzorovanie (snapshot je administratívny, to je v poriadku) | iba issues otvorené v L; observačné |
| Alternatíva: **shared gamma frailty** (repozitár) | to isté, s odhadom variancie medzi repozitármi | gamma frailty | pri < 20 klastroch nestabilné |
| **AFT model** (log-normal alebo Weibull) | o koľko % sa mení stredná zvyšná životnosť | parametrická distribúcia | voľba distribúcie (AIC, QQ reziduí) |
| **Kaplan–Meier podľa kvartilov `ev_L`** a **log-rank stratifikovaný podľa repozitára** | opisné krivky | — | iba deskriptívne |
| **Spearman `ev_L` vs. `T − L`** | iba porovnanie s RQ3 | iba uzavreté | ignoruje cenzorovanie |
| **Citlivostne:** L = 1 h a 7 d; iba ľudskí aktéri; bez `t0_events` | robustnosť | — | — |

Kovariáty sú v primárnom modeli fixne dané **vopred** (zoznam vyššie). Výber premenných podľa p-hodnôt je zakázaný.

### RQ5 (ak bude schválená): rozdiely medzi jazykovými ekosystémami
- **Jazyk je premenná na úrovni repozitára.** Efektívna veľkosť vzorky je počet repozitárov (4–5 na jazyk), nie počet issues.
- Metóda: zmiešaný model s náhodným efektom repozitára a fixným efektom jazyka, `log(lifetime)` alebo Cox s frailty; test jazyka ako blok (likelihood-ratio). Alternatívne agregácia na repozitár (medián per repozitár) a Kruskal–Wallis cez repozitáre (n = 20–30), čo je transparentné, ale s nízkou silou.
- **Obmedzenie, ktoré treba povedať nahlas:** pri 4 repozitároch na jazyk sa efekt jazyka nedá oddeliť od efektu konkrétnych projektov (veľkosť, governance, boti). Výsledok je **exploračný**. Odporúčam RQ5 formulovať ako opisné porovnanie, nie ako test hypotézy.

### RQ6 (ak bude schválená): dôvody uzavretia a komplexita
- Deskriptívne: rozdelenie `closure_reason` per repozitár, komplexita podľa dôvodu.
- Inferenčne: NB zmiešaná regresia `event_count ~ closure_reason + log(lifetime) + (1|repo)`.
- Competing risks: cause-specific Cox (completed vs. not_planned vs. duplicate) s kovariátmi skorej aktivity. Prepája sa s RQ4.
- Issues s `state_reason = null` tvoria samostatnú kategóriu „unknown“ a **neimputujú sa**. Citlivostne sa analýza robí bez nich.

## 5. Preskúmané a zamietnuté alebo obmedzené metódy

| Metóda | Prečo nie (alebo iba obmedzene) |
|---|---|
| OLS na surovej životnosti | extrémne šikmá premenná (medián 12 h, priemer 886 h), heteroskedasticita, cenzorovanie |
| OLS na log(životnosť) iba uzavretých | prípustné iba ako citlivostná analýza, s upozornením na výber podmienený výsledkom |
| Kruskal–Wallis cez issues pri porovnaní jazykov | pseudoreplikácia: jazyk je vlastnosť repozitára |
| Cox s `event_count` za celý život ako fixným kovariátom | immortal time bias, pretože kovariát obsahuje budúcnosť |
| Predikčné ML modely (random forest a pod.) | článok nemá predikčný cieľ; výsledky by sa ťažko interpretovali a hrozí overfitting |
| Fine–Gray ako primárna metóda pre dôvody uzavretia | interpretácia subdistribučného hazardu je náročná; ako doplnok k cause-specific hazardom áno |

## 6. Diagnostika a robustnosť

- Cox: Schoenfeldove reziduá (test PH), pri porušení časovo premenný efekt alebo stratifikácia.
- NB: overdisperzia, porovnanie s Poissonovým modelom, rozptyl náhodného efektu.
- Leave-one-repository-out pre všetky primárne odhady (rovnaký princíp ako v pôvodnej štúdii).
- Leave-one-language-out pre RQ5.
- Iba ľudskí aktéri vs. všetci aktéri.
- Iba issues so známym `state_reason`.
- Pôvodná skupina A vs. nová skupina B (rozdiel v protokole zberu).

## 7. Sila testov (orientačne)

- RQ4, Cox, risk set cca 1 500–2 500 issues a cca 70–90 % uzavretých počas sledovania: postačuje na HR ≈ 1,1 na jednotku `ev_L` pri bežnej variabilite. Presnú simuláciu sily treba urobiť na pilotných dátach z nového zberu, nie na pôvodných.
- RQ5 (jazyk, n = 24 repozitárov): sila na stredne veľké rozdiely medzi jazykmi je **nízka**. Neprekvapí, ak test nevyjde. Preto odporúčam opisný charakter.

## 8. Softvér

Python 3.13: `pandas`, `scipy`, `statsmodels` a `lifelines`.

- **statsmodels nemá negatívne binomický zmiešaný model (NB GLMM).** V Pythone sú dostupné tieto náhrady: (a) **GEE s rodinou NegativeBinomial a výmennou koreláciou v rámci repozitára**, ktorý odhaduje populačne priemerný efekt s robustnými chybami, a (b) NB GLM s fixnými efektmi repozitára a klastrovo robustnými chybami. Skutočný NB GLMM s náhodným interceptom vyžaduje R (`glmmTMB` alebo `lme4::glmer.nb`).
- `lifelines`: Cox (stratifikácia `strata=`, klastrovo robustné chyby `cluster_col="repository"`), časovo premenné kovariáty (`CoxTimeVaryingFitter`), AFT a Kaplan–Meier. **Shared frailty `lifelines` nepodporuje.** Treba R `coxme`, inak sa použije stratifikovaný Cox, ktorý je ako primárna voľba plne postačujúci.
- **Rozhodnutie A-S1:** iba Python (GEE + stratifikovaný Cox), alebo Python + R (GLMM + frailty)? Odporúčam iba Python, s R ako voliteľnou citlivostnou kontrolou.

Nové knižnice treba doplniť do `extension_v2/requirements.txt` s presnými verziami. Všetky formulácie modelov „(1 | repository)“ v tomto dokumente treba pri voľbe „iba Python“ čítať ako GEE s výmennou koreláciou alebo stratifikáciu.
