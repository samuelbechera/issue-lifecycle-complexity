# CLASSIFICATION PLAN: typy issues v rozšírenej štúdii

Stav: **návrh, čaká na schválenie autorom.** Žiadna klasifikácia v2 sa zatiaľ nevykonala a nevymyslel som žiadne manuálne označenia.

## 1. Východisko

- Baseline (V0): 15 explicitných labelov mapovaných na 5 typov. Výsledok: 115 klasifikovaných (16,9 %) a 566 Unknown (83,1 %), z toho 502 bez akéhokoľvek labelu. **V0 zostáva zachovaný ako baseline** a v2 ho reprodukuje bit po bite (`extension_v2` importuje `classify_issues.classify_issue`).
- Citlivostné varianty V1–V3 (`docs/rq1_rq2_validation.md`) ukázali, že rozdiel medzi typmi pri RQ2 nie je robustný a že label typu je sám počítanou udalosťou (111/115).
- Manuálna validácia nebola vykonaná.

## 2. Zdroje typu, ktoré GitHub API poskytuje (overené v dokumentácii, 2026-11-12)

| Zdroj | Pole / endpoint | Kto ho určuje | Kedy je známy | Overené |
|---|---|---|---|---|
| **S1 Natívny issue type** | `issue.type` (objekt `{id, name, description, color, is_enabled, …}`); filter `GET /repos/{r}/issues?type=<name>` alebo `type=*`/`none`; timeline udalosti *Issue Type Added / Changed / Removed* s poľami `issue_type`, `prev_issue_type` | maintainer, organizácia | od udalosti `issue_type_added` | dokumentácia REST Issues a Timeline. Presné reťazce `event` pre zmeny typu som overil iba v dátach (`issue_type_added`, 5×), nie v dokumentácii. |
| **S2 Labely** | `issue.labels[].name` (aktuálne) + timeline `labeled`/`unlabeled` (história) | maintainer, bot, šablóna | od udalosti `labeled` | áno |
| **S3 Prefix v názve** | `title` | reportér (často zo šablóny) | pri vytvorení (title sa však dá premenovať, udalosť `renamed`) | áno |
| **S4 Text** | `title`, `body` | reportér | pri vytvorení (body sa dá editovať a história úprav cez REST nie je) | áno, `body` je v issue objekte |
| **S5 Šablóna** | nepriamo: nadpisy šablóny v `body`, label pridaný v čase vytvorenia | projekt | pri vytvorení | heuristika, nie API pole |

### Výsledok sondy (2026-11-12, prvých ≤ 100 uzavretých issues kohorty 2024 na repozitár, `data/feasibility/repository_probe_2026-11-12.csv`)

| Zdroj | Zistenie |
|---|---|
| **S1 natívny `type`** | **takmer nepoužívaný.** Vyplnený iba v prettier/prettier (26/100: Bug 19, Suggestion 7), junit-team/junit-framework (24/100: Feature 10, Bug 9, Task 5), syncthing (6/100) a po 1 issue vo vite, guava, keycloak a RxJava, inde 0 (51 preskúmaných repozitárov). Pri repozitároch vlastnených používateľom, nie organizáciou (nlohmann/json, ocornut/imgui, spf13/cobra, BurntSushi/ripgrep), kľúč `type` v odpovedi **úplne chýba**. Zodpovedá to tomu, že issue types sú funkciou organizácií. Vzorka zachytáva iba začiatok roka 2024, neskôr môže byť pokrytie vyššie. |
| **S2 labely** | veľmi rôznorodé: 1–5 % (cobra, serde, httpx, flask, gin) až 93–100 % (pandas, elasticsearch, mypy, black, vite, spring-boot, tokio, rust, json). Repozitáre s labelmi pri < 10 % issues sú prakticky neklasifikovateľné podľa S2. |
| **S3 prefix v názve** | silný pri konvenciách projektu: numpy 69 %, pandas 62 % (`BUG:`, `ENH:`, `DOC:`), googletest 39 %, golang/go 12 % (formát `pkg: …`, ktorý typ *nevyjadruje*, takže treba repozitárové pravidlo). Inde ≤ 8 %. |
| **S4 telo** | prítomné pri 44–100 % (spring-boot 44 %), inde ≥ 95 %. |

**Rozhodnutie podľa sondy:** S1 **nemôže byť primárnym zdrojom**. Zostáva v hierarchii na prvom mieste (H1), pretože ide o najsilnejší signál maintainera, ale reálne pokrytie bude dávať **S2 (labely) + S3 (prefixy) + S5/S4 (text)**. Podiel Unknown sa preto bude **výrazne líšiť medzi repozitármi**. RQ2 musí reportovať pokrytie per repozitár a analýzu obmedziť na repozitáre s pokrytím ≥ 50 % (návrh, A-C5), alebo modelovať repozitár.

## 3. Navrhovaná hierarchia (rozhodovacie pravidlo)

Pravidlá sa aplikujú v poradí a **prvé platné pravidlo rozhoduje**. Každé issue dostane okrem typu aj **zdroj** (`type_source`) a **stav** (`type_status`).

| Krok | Pravidlo | `type_source` | `type_status` |
|---|---|---|---|
| H1 | Natívny `type` existuje a je mapovateľný (Bug, Feature, Task…) | `native_type` | `assigned` |
| H2 | Explicitný typový label podľa **mapovacej tabuľky per repozitár**, schválenej pred analýzou | `maintainer_label` | `assigned` |
| H3 | Viac konfliktných typových labelov | — | `ambiguous_conflict` |
| H4 | Explicitný prefix v názve (`Bug:`, `[Feature]`…), bez labelu `invalid`/`spam` | `reporter_title` | `assigned_reporter` (oddelený stav, pretože ide o deklaráciu reportéra) |
| H5 | Textový klasifikátor (pravidlá alebo model) nad `title + body` **v čase vytvorenia**, s pravdepodobnosťou nad prahom | `text_model` | `assigned_model` |
| H6 | Signál existuje, ale je nejednoznačný (`proposal`, `RFC`, `discussion`, model pod prahom) | — | `ambiguous` |
| H7 | Žiadny signál | — | `missing` |

Rozdiel medzi **H6 (nejednoznačný)** a **H7 (chýbajúci)** je kľúčový. Pôvodný Unknown spájal oba prípady a nedalo sa rozlíšiť, či typ *nevieme* alebo či issue *nemá* jeden typ.

### Cieľové kategórie

| Kategória | Definícia (preberá `docs/manual_classification_guide.md`) |
|---|---|
| Bug | správanie odlišné od zamýšľaného alebo dokumentovaného |
| Feature | nová schopnosť |
| Enhancement | zlepšenie existujúcej schopnosti |
| Documentation | chýbajúca, chybná alebo nejasná dokumentácia |
| Question | žiadosť o pomoc alebo vysvetlenie |
| Other | jednoznačne iný typ: task, release, CI, refactor, chore, tracking, spam |
| Unknown | `ambiguous` alebo `missing` (stav sa ukladá samostatne) |

**Problém Feature vs. Enhancement:** mnoho projektov ich nerozlišuje a natívne typy GitHubu majú štandardne iba *Bug / Feature / Task*. Navrhujem pre štatistické testy **zlúčiť Feature + Enhancement do „Feature/Enhancement“** a jemné delenie reportovať iba deskriptívne. Rozhodnutie A-C1 je na autorovi.

### Mapovacie tabuľky per repozitár

- Pre každý z 20–30 repozitárov sa vypíše zoznam všetkých labelov s počtom issues (`GET /repos/{r}/labels` a výskyt v dátach).
- Mapovanie labelov na typy vytvorí človek **pred** výpočtom akejkoľvek metriky komplexity alebo životnosti a uloží ho ako `docs/label_mapping_v1.csv` so stĺpcami repository, label, mapped_type a rationale.
- Neskoršie zmeny sa ukladajú ako nová verzia s odôvodnením.

## 4. Automatická klasifikácia textu (H5): možnosti

| Možnosť | Výhody | Nevýhody | Odporúčanie |
|---|---|---|---|
| a) Rozšírené regulárne pravidlá nad title/body (napríklad nadpisy šablóny „### Bug report“, „Steps to reproduce“, „Expected behavior“) | transparentné, reprodukovateľné, bez trénovania | nízky recall pri voľnom texte, pravidlá sú laditeľné na dátach (overfitting) | **áno**, ako prvý krok |
| b) Supervised model (TF-IDF + logistická regresia) trénovaný na issues s H1/H2 typom | lacný, vysvetliteľný, štandard (porov. Ticket Tagger, Kallis et al. 2019) | trénovacie labely sú zašumené (Herzig et al. 2013: 33,8 % chybne klasifikovaných bug reportov) a distribúcia sa líši od Unknown issues (selection bias: labelujú sa iné issues) | áno, ako citlivostný variant |
| c) Zero-shot LLM | vysoké pokrytie | nákladné, menej reprodukovateľné (verzie modelov), riziko zdieľania dát s externou službou, ťažko sa obhajuje v krátkom článku | **nie** ako primárna metóda. Iba ak autor výslovne schváli, s pevnou verziou modelu a uloženým promptom. |

Model sa trénuje iba na `title + body` **z času vytvorenia**. Labely, komentáre, udalosti ani nič, čo vzniklo po vytvorení, sa nepoužijú (pravidlo proti úniku informácie, pozri sekciu 6).

**Obmedzenie, ktoré nemožno odstrániť:** `body` vracia API v *aktuálnej* podobe. Ak ho niekto upravil, nevieme, ako vyzeralo pri vytvorení. REST API históriu úprav neposkytuje. GraphQL `userContentEdits` historické verzie má, ale zatiaľ som to neoveroval. Toto treba uviesť ako hrozbu validity.

## 5. Validácia

### 5.1 Validačný dataset
- **Oddelený od trénovacích dát a od ladenia pravidiel.** Pred akýmkoľvek ladením sa náhodne (seed v kóde) vyčlení validačná množina, napríklad 15 % issues stratifikovaných podľa repozitára. Pravidlá a model sa na nej neladia.
- **Stratifikovaná manuálna vzorka:** strata = (zdroj typu: H1, H2, H4, H5, H6, H7) × jazyk ekosystému. Navrhujem 300 issues (~ 50 na zdroj), teda 6 strát po 50, rovnomerne naprieč jazykmi. Pri 50 položkách na stratum je 95 % interval pre podiel 0,8 približne ±0,11, čo je pre článok dostatočné. Menej ako 30 na stratum neodporúčam.
- **Dvaja nezávislí hodnotitelia** aspoň na podvzorke 100 issues. Zhoda sa reportuje ako Cohenovo κ. S jediným hodnotiteľom treba v článku uviesť, že ide o jednohodnotiteľskú referenciu.
- Hodnotiteľ **nevidí** automatický typ ani zdroj (zaslepenie). V hárku je iba URL, title, body z času zberu a labely, a to až v druhom kroku. Navrhujem dvojfázový postup: najprv z textu, potom s labelmi.

### 5.2 Metriky
- Pre každý zdroj H1–H5 zvlášť: precision, recall a F1 per typ, makro-F1 a **confusion matrix**.
- Pokrytie (coverage): podiel issues, ktoré daný krok klasifikoval.
- Odhady za celú populáciu sa vážia veľkosťou strát (strata sa vyberajú s rôznou pravdepodobnosťou).
- **Metriky sa reportujú iba po vyplnení manuálnej referencie.** Bez nej sa nesmú uvádzať žiadne čísla presnosti.

### 5.3 Pracovný hárok pre hodnotiteľa
- Vytvorí ho nový skript `extension_v2/src/build_classification_review_v2.py` podľa vzoru `build_manual_review_workbook.py`: odmietne prepísať existujúci hárok, stĺpce `manual_type`, `manual_confidence`, `manual_unknown_reason`, `manual_notes` a `reviewer_id` sú prázdne a každý riadok má `verification_status = unverified`.
- Inštrukcie: rozšírená verzia `docs/manual_classification_guide.md` o kategóriu Other a rozlíšenie ambiguous/missing.
- **Hárok vznikne až po novom zbere dát.** Zatiaľ nie je čo hodnotiť.

## 6. Pravidlá proti úniku informácie z budúcnosti

Typ issue sa používa v dvoch rôznych úlohách:

| Úloha | Povolené zdroje typu |
|---|---|
| RQ2 (opis komplexity podľa typu, retrospektívne) | všetky (H1–H5); typ je opisná kategória |
| RQ4 (súvis *skorej* aktivity s neskoršou životnosťou) | **iba informácie známe v čase landmarku** (24 h/48 h): natívny typ alebo label pridaný pred landmarkom (podľa timeline), prefix v názve pri vytvorení, text z vytvorenia. Labely z času zberu sú **zakázané**. |

Pre RQ4 sa preto počíta samostatná premenná `type_at_landmark_24h` (a `_48h`), rekonštruovaná z udalostí `labeled`, `unlabeled` a `issue_type_added` až po landmark.

Navyše: label typu je **počítaná udalosť** komplexity. V RQ2 sa preto reportujú metriky **s labelovými udalosťami aj bez nich** (citlivostný variant), aby sa oddelil efekt „issue bolo triedené“ od efektu „issue je daného typu“.

## 7. Výstupy (po schválení a po zbere)

| Súbor | Obsah |
|---|---|
| `data/processed/issue_types_v2.csv` | repository, issue_number, type_v0 (baseline), type_h, type_source, type_status, type_at_landmark_24h, type_at_landmark_48h, model_probability |
| `docs/label_mapping_v1.csv` | schválené mapovanie labelov per repozitár |
| `results/classification_coverage.csv` | pokrytie podľa zdroja a repozitára |
| `results/classification_validation_metrics.csv` | P/R/F1 a confusion matrix, **iba po manuálnej referencii** |
| `data/manual_review_v2.xlsx` | pracovný hárok (bez rozhodnutí) |

## 8. Rozhodnutia pre autora

- **A-C1:** zlúčiť Feature + Enhancement pre testy? (odporúčam áno)
- **A-C2:** vykoná sa manuálna validácia (cca 300 issues, odhad 10–15 h práce na hodnotiteľa)? **Bez nej odporúčam, aby RQ2 v rozšírení zostala iba opisná a o rozdieloch medzi typmi netvrdila nič inferenčne.**
- **A-C3:** bude druhý hodnotiteľ?
- **A-C4:** povoliť model (b)? LLM (c) neodporúčam.
- **A-C5:** analyzovať RQ2 inferenčne iba v repozitároch s pokrytím typov ≥ 50 %?
