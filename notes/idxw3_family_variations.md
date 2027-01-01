# W3 — Variations de familles JAMAIS explorees sur indices (F55 / F56 / F57)

Mission W3. Perimetre : **indices seulement**. Aucun run MT5, aucun pod, aucun fichier existant modifie.
Sources lues : `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5` (code, 1251 l.),
`scripts/evolve_gen_72.py` (SPACE55/56/57 + `canon`), `results/funnel_state_72.json` +
`results/funnel_state_p2.json` (617 candidats indices), `results/idx_trend_sweep.json`,
`idx_trend2_sweep.json`, `idx_mr_sweep.json`, `idx_breakthrough_sweep_72/p2.json`,
`idx_bt_refine_sweep_p2.json`, `idx_f56_sweep_72/p2.json`, `idx_*_inject*.json`,
`notes/idx_breakthrough.md`, `notes/f57_verdict.md`, `notes/f55_conditions.md`,
et — pour la mesure des gaps — les M5 locaux `C:/EAFarm/duka_m5/<SYM>/<year>.csv` (2012-2017 seulement).
Scripts de travail crees (rejouables, lecture seule) :
`scripts/idxw3_scan.py` (couverture + A/B par dimension), `scripts/idxw3_gap.py` (gaps vs ATR),
`scripts/idxw3_batches.py` (construction + validation `canon` des 3 batches).
**Unite** : on score sur `R` (le `R` de l'EA). `R2` du funnel = `sum(r - 2c)` ne sert qu'au filtre `coutx2`.

---

## 0. Resume en 6 lignes

1. Sur 617 candidats indices du funnel, **aucun F56** et **28 F57** (tous `look=3`, tous D2 short, tous
   `REJET_A`, mean A.R **−902** R) : les deux familles n'ont **jamais** ete testees proprement sur indices.
2. **En F55/F57, `InpTrend` 2..5 n'est PAS implemente** (seul `InpTrend==1` existe, ligne 1036, EMA200 **M5**).
   Un tag F55/F57 avec `R2..R5` est un **doublon silencieux de `R0`** (et `SPACE55`/`SPACE57` forcent `trend=[0]`,
   `volf=[0]` : ces genes ne sortent jamais du generateur). Les 4 portes n'existent que dans **F56** (l. 1023-1027).
3. Axes jamais explores sur indices (0 ou <10 candidats) : **`volf=1` (6)**, **`sess=16` (0)**,
   **`look2 ∈ {54..63, 66..71}` (0)**, **`trend 2..5` (0)**, **`F56` (0)**, **F57 hors look=3 (0)**,
   **39 des 47 codes `InpTrail` 1..47**, **32 `look`, 24 `look2` et 14 `rev` jamais vus**.
4. **Correction importante** : la « catastrophe D2 » du §1.3 de `idx_breakthrough.md` (mean A.R −276) est
   portee a 100 % par les 28 candidats **F57 look=3** (et 62 candidats F55 `look=3`). En F55 hors
   `look=3` : **D2 mean A.R = +55.34 (n=79, t=+1.74)** ≈ D1 (+50.08, n=396, t=+1.79). Le short n'est pas
   le probleme sur indices : **l'id `look=3` (volume bas, quasi toujours vrai) l'est** (mean A.R −303.9, n moyen 1904) ; tous `look=3` confondus : 90 candidats, mean A.R −494.
5. Le batch breakthrough (24 tags, look {10,14,20} × rev {54,56,60,62} × R {0,1}) etait **sous-alimente** :
   **7 couples (tag, symbole) seulement** atteignent n ≥ 100 dans une fenetre, mediane n par `rev` =
   9-14 (X54) / 36-52 (X56) / 55-89 (X60) / 35-53 (X62). **Une seule cellule est positive dans les deux
   fenetres avec n ≥ 100 : ESPIDXEUR `L10_l0_..._X62_R0`** (C : R=+20.94 n=106 t=1.25 ; SEL+B : R=+29.58
   n=142 t=1.50 ; R/dd 2.02 / 1.31).
6. **Anomalie ouverte** : `idx_f56_sweep` sort des R/trade de **−3 a −68 R** en fenetre C alors que tout le
   reste du monde indice (F55/F57, toutes familles) est a **−0.2 a −0.5 R/trade** dans la meme fenetre.
   Mesure des gaps (`idxw3_gap.py`) : 0.06-0.33 % des barres ont un gap > 2.5×ATR(M5), perte moyenne
   1.6-2.3 R sur ces barres → **~0.004 R/trade attendu**, ca n'explique pas −10 R/trade. Les chiffres F56
   sont donc **non interpretables en l'etat** (2 symboles seulement, top-8/24 lignes stockees) et le
   batch A les rejoue (9 des 24 tags sont identiques a l'ancien sweep, maintenant sur 12 symboles).

---

## 1. Ce que le code autorise VRAIMENT (fam 55 / 56 / 57)

`AXIS_V5_OPT_TEMPLATE.mq5` :

| gene | F55 (l.989-994) | F57 (l.995-999) | F56 (l.1001-1031) |
|---|---|---|---|
| `InpLook` (`L`) | cond `gCond` sur **H4** (ids 0..71) | cond `gCond` sur **H1** | 0..5 = **choix de la paire directionnelle** (54/55, 56/57, 60/61, 62/63, 58/59, 56∪54) |
| `InpLook2` (`l`) | cond `gCond` sur **M30** | idem M30 | **non lu** (gene mort) |
| `InpRev` (`X`) | cond `gCond` sur **M5** | idem M5 | **0/1 seulement** = swap `tl`↔`ts` (l.1028) ; pas de slot M5 cond |
| `InpThr` (`T`) | lu par les ids 0..3, 64, 65 (slot `L` et slot `X`) | idem | **non lu** (ids 54..63 ne lisent pas `thr`) |
| `InpThr2` (`t`) | lu par les ids 0..3, 64, 65 du slot `l` | idem | **non lu** |
| `InpTrend` (`R`) | **0 ou 1 seulement** (l.1036, gate global) | idem | **1..5** (l.1023-1027) |
| `InpVolF` (`V`) | gate global l.458 (vol M5 < 1.5×moy50 → pas d'entree) | idem | idem |
| `InpSess` (`S`) | gate global `SessionOk()` 0..16 | idem | idem |
| `InpDir` (`D`) | 1/2 ; **0 = both mais `lng=sht=true` → prend toujours long** → `canon()` le replie sur 1 | idem | **0 = both reel** (tl long, ts short), 1, 2 |
| `InpTrail` (`TR`) | `UpdateTrail` l.1073+ | idem | idem |
| `InpHold` (`H`) | `InpMaxBars` | idem | idem |

Consequences directes :

* `InpTrend` **2..5 ne sont pas implementables en F55/F57 sans patch** (il n'y a aucune branche
  `InpTrend==2..5` hors fam 54 (l.951) et fam 56 (l.1024-1027)). `InpTrend==1` = `c1` vs `B(hMA3,1)` =
  **EMA200 sur PERIOD_CURRENT (M5)**, pas une EMA200 H4 — c'est deja ecrit dans `idx_breakthrough.md` §1.5.
* **Equivalents H4/H1 sans code** (a utiliser a la place de `R2..R5` en F55/F57) : dans le slot `L`
  (H4 en F55, H1 en F57), l'id **12/14** = `EMA50>EMA200` + pullback EMA20/EMA50, **20** = retracement
  21-38 % avec `EMA50>EMA200`, **13/15/21** = miroirs baissiers, **10/11** = distance signee a l'EMA200
  (±1 ATR). Ce sont les seules portes de regime disponibles sans toucher au MQ5.
* Patch propose (NON applique, appendix §7) : 4 lignes apres la ligne 1036 pour donner 2..5 a F55/F57.
* `hMA1 = iMA(period=InpLook)`, `hBB = iBands(period=InpLook)`, `hMA2 = iMA(period=InpLook2)` →
  en **F56**, `InpLook ∈ 0..5` donc **les kinds de trail 4, 6, 7, 8, 24-26, 27-32 sont degeneres**
  (EMA196/bandes de periode 0..5) ; en F55/F57 c'est `InpLook` (id de condition, 0..71) qui sert de
  periode → `look=0` rend `hMA1` invalide et les kinds 4/8/24-26 ne bougent plus le SL (`cand=0`).
  `canon()` le sait a moitie (`_ema_look`).
* `SPACE55`/`SPACE57` : `trend=[0]`, `volf=[0]` → **aucun tag V1 ou R≠0 ne peut sortir du generateur** ;
  il faut les injecter a la main (ils sont canon-stables : `canon()` ne touche ni `trend` ni `volf`).

---

## 2. Couverture mesuree sur indices (617 candidats, 2 pods)

`scripts/idxw3_scan.py` sur `funnel_state_72.json` (374 indices) + `funnel_state_p2.json` (243) = **617**.
Stages : `A 93` (dont 76 sans aucun resultat), `REJET_A 164`, `REJET_B 314`, `REJET_C 44`, `VEILLE 2`.
Familles : **F55 589, F57 28, F56 0**.

| dimension | couvert (n) | JAMAIS explore sur indices |
|---|---|---|
| `F` (fam) | 55:589, 57:28 | **56: 0 candidat** (aucun sweep indice hors 2 symboles) |
| `R` (trend) | 0:597, 1:20 | **2, 3, 4, 5 : 0** (et impossibles en F55/F57 sans patch) |
| `V` (volf) | 0:611, 1:6 | **1 : 6 candidats, jamais sweepe** |
| `S` (sess) | 0..15 tous vus (S0 155, S2 61, S4 58, S10 55, S7 53…) | **16 : 0** |
| `D` (dir) | 1:462, 2:151, 0:4 | 0 en F55 = D1 (canon) ; **D1/D2 en F56 : jamais** |
| `H` (hold) | 48:117, 64:2, 96:173, 144:198, 288:127 | rien (64 quasi vierge) |
| `sl` / `tp` | sl 1.0..4.0 ; tp 3/4/5/8/10 | rien de notable |
| `L` (look) | 40 ids sur 72 | **32 ids** : 16,17,18,31,34,43,45,46,47,48,49,50,51,52,53,54,55,57,58,59,60,61,62,63,64..71 |
| `l` (look2) | 48 ids sur 72 ; **0..3 : 200** (dont l=3 : 93) | **24 ids** : 14,17,19,28,34,37,50,52,53,**54..63**,64,65,**66..71** |
| `X` (rev) | 58 ids sur 72 ; 54..63 : **21** ; 64..71 : 35 (newids, refutes) | 14 ids : 2,13,17,26,27,30,52,53,58,59,63,66,68,70 |
| `TR` (trail) | 153 codes distincts (dont 0:146, ≠0:471) sur 737 du SPACE55 | **39 des 47 codes 1..47** jamais vus (kinds 1000+: les 16 kinds sont vus) |
| `A` (atrp) | 14:516, 21:101 | — |
| `O` (off) | 0.5:617 | gene mort (jamais lu par `gCond`) |

### 2.1 Les 6 sweeps indices deja faits (ce qu'ils couvrent vraiment)

| sweep | tags | symboles | fenetres | couverture |
|---|---:|---|---|---|
| `idx_trend_sweep` | 24 | 4 (USA500, USATECH, DEU, XAU) | 2019-2026 seule | F55, `look {3,6,11,22,40,42}`, `dir {0,1,2}×trend 1` + ctl `trend 0`, H144 |
| `idx_trend2_sweep` | 24 | 4 | 2019-2026 seule | idem + `hold {48,288}` |
| `idx_mr_sweep` | 24 | 4 | 2019-2026 seule | F55 `L3 l3 S2 D1`, 18 `rev` + 6 avec `trend=1` |
| `idx_breakthrough_sweep_72/p2` | 24 | 12 | **C + 2019-2026** | F55 `look {10,14,20} × rev {54,56,60,62} × trend {0,1}`, l0 S0 D1 H96 |
| `idx_bt_refine_sweep_p2` | 24 | 2 (ESP, EUS) | **C + 2019-2026** | 2 bases × hold {48,96,144,288} × sess {0,16} × sl {2.0,2.5,3.0} |
| `idx_f56_sweep_72/p2` | 24 | **1 par pod** (USA500, USA30) | **C + 2019-2026** | F56 `look {0..5} × trend {0,2,3,4}`, D0 S0 H96 TR0 — **top-8 lignes seulement stockees** |

Aucun sweep indice n'a jamais inclus : `fam=57`, `fam=56` avec D1/D2, `volf=1`, `sess=16`, `look2 ∈ {1,2}`,
`trail` sur F56, `trend=5`.

---

## 3. Reponses aux axes demandes (chiffres)

### 3.1 `InpTrend` 2..5 — le seul implemente en F55 : **aucun**
Voir §1. En F55/F57 seuls **0** et **1** existent (1 = EMA200 M5, refute seul : « passe A/B, meurt en C »).
`idx_trend_sweep`/`idx_trend2_sweep` n'ont donc teste qu'un biais **intraday M5**, pas un regime H4.
Population indice : `trend=1` = 20 candidats (16 evalues en A, mean A.R +17.83, 4 en B, **2 B-OK**,
mean B.R +0.33) → signal faible mais **la seule cohorte a mean B.R positive** ; n=4 en B, non concluant.
Les 4 portes demandees (`EMA200 H4`, `EMA200 M30`, `EMA50>EMA200 H4`, `EMA50>EMA200 M30`) n'existent
que dans **F56** (l.1024-1027) → c'est l'argument code pour le batch A.

### 3.2 `InpLook2` (M30) et `InpThr2`
* `thr2` n'est lu que si `look2 ∈ {0,1,2,3,64,65}` : **200 candidats** seulement, dont **93 avec `look2=3`**
  (l'id 3 = volume M30 bas, quasi toujours vrai → c'est le §1.7 de `idx_breakthrough.md` : `thr2` n'a
  jamais bouge que 0-1 fill sur 2 100-2 700). Les 417 autres candidats ont `thr2` neutralise a 25 par `canon()`.
* Test reel de `thr2` = `look2 ∈ {1, 2}` (ATR-contraction M30 / pic de volume M30) : **2 candidats** avec
  `look2=1`, 20 avec `look2=2` — jamais sweepe.
* `look2 0..3` vs `≥4` (tranche A/B du funnel) : **B-OK 23 % (19/84) vs 10 % (27/276)** ; mean B.R −6.63 vs −14.60.
  Le slot M30 restrictif (`look2 ≤ 3`) est donc associe a une meilleure survie en B, mais A-OK plus bas (64 % vs 99 %).
* `look2` jamais vu : 24 ids, dont **toute la famille MR 54..63 sur M30** et **66..71**.

### 3.3 `InpVolF` (V)
Gate global M5 (l.458 : volume barre 1 < 1.5×moyenne 50 → pas d'entree). **6 candidats indices** seulement
(mean A.R +13.48, 6 evalues en A, 1 en B, 0 B-OK, mean B.R −23.36). **Jamais sweepe.** C'est un filtre de
frequence (il coupe ~50-60 % des barres), donc directement lie au probleme n/gap des indices.

### 3.4 `InpSess` 1..16
0..15 tous presents dans le pool (S0 155, S2 61, S4 58, S10 55, S7 53, S5 43, S15 36, S6 36, S12 29,
S1 27, S9 16, S11 14, S8 14, S3 10, S14 5, S13 5) ; **`sess=16` (toutes heures sauf 21 UTC) = 0 candidat**.
Tranche A/B : S0 → 24 B-OK/121 B (20 %) ; S4 5/36 (14 %) ; S3 2/7 (29 %) ; S2 3/6 (50 % mais n=6) ;
S15 2/24 ; S10 2/41 ; S7 1/21. Les sessions « FX » (S2, S7) ne dominent pas.
Preuve **directe** que S16 ne change rien sur certaines cellules : `idx_bt_refine_sweep_p2` — ESPIDXEUR
`L10_X62_R0` : `S0` et `S16` donnent **des lignes identiques** (R=25.76 n=106 en C ; R=29.58 n=142 en
2019-2026) → **0 entree a 21 h UTC** sur ce genome. Idem `H144 == H288` (le hold ne mord plus au-dela de 144).
Donc S16 n'est pas un levier en soi ; c'est un **controle anti-gap** pour les familles a fort debit (F56).

### 3.5 `InpDir` — D0/D1/D2
* F55 `D0` = D1 (`canon`), 4 candidats.
* **D2 en F55 hors `look=3` : mean A.R +55.34, mean A_t +1.74, n moyen 305 (n=79)** ≈ D1 (`+50.08`, t 1.79, n 312).
* D2 **avec** `look=3` : mean A.R **−303.9**, n moyen 1904 (62 candidats, 60 evalues en A) ; les **newids 64..71** en D2 S2
  `look=3 l3` : R de −162 a −1 398 R, n 1 697-3 932, t de −1.9 a −12.1 (refutes, cf. brief).
* F57 : **28 candidats, tous `look=3`, `l3`, D2 short, S2/S7, issus de 4 genomes FX** → mean A.R −902,
  A-OK **0/28**, n moyen **5 606**, t −9.74 (jusqu'a −25.3 CHEIDXCHF). C'est *de ces 28 lignes* que venait
  la moyenne D2 −276 du §1.3 de `idx_breakthrough.md`.
→ **Conclusion operationnelle** : le discriminant n'est pas la direction mais **l'id de condition**.
Les ids saturants (`3` volume bas ; `0` ATR-exp si thr bas ; 64..71) multiplient les fills par 10-30 et
transforment le SL a `k×ATR(M5)` en perte non bornee. Sur indices, tout batch doit **verifier n par
fenetre** (cible 100-400 par fenetre) avant d'interpreter un R.

### 3.6 `InpTrail` 1..47 et 1000 + k*100 + a*10 + q
* Couverture indice : 471/617 candidats avec trail ≠ 0 ; 153 codes distincts ; kinds 1..16 tous vus
  (dominants : 1300 (123), 2600 (79), 2300 (60), 1100 (33), 2200 (26)) ; **39 des 47 codes simples jamais vus**
  (reste : 6, 9, 12, 14, 15, 27, 29, 38).
* Tranche A/B : `TR0` → 11 B-OK/70 (16 %) ; `1000xxx` → 20/139 (14 %) ; `2000xxx` → 14/141 (10 %) ;
  codes simples → 1/10. Le trail n'est donc **pas** un levier inexplore en F55 ; il l'est en **F56**
  (jamais teste : TR0 uniquement) — avec le piege mecanique du §1 (kinds dependant de `hMA1`/`hBB`
  degeneres quand `InpLook ∈ 0..5`).

### 3.7 `InpFam 57` (slot H1) sur indices — jamais sweepe, une seule cohorte pourrie
* 28 candidats, **tous** `look=3` (sur H1, id 3 = volume bas → quasi toujours vrai), D2, S2/S7, P2.0-3.0,
  TR1302/2255/6/1113, issus de 4 genomes FX (les 4 genomes F57 injectes au funnel et testes sur FX dans
  `f57_verdict.md`). A-OK 0/28, mean A.R −902, n 2 951-11 087.
* Aucun sweep F57 indice ; aucun controle F55 apparie sur indice ; **la porte H1 n'a jamais ete
  interrogee avec un `look` restrictif** (10, 14, 20, 26 …) ni avec les ids MR 54..62 sur H1
  (`gPrepSZ` gere H1 : `gTfIdx(PERIOD_H1)=3`, `gSZbar[4]`/`gZSc[4][64]` → **le code marche**).
* Prior FX a respecter (`f57_verdict.md`) : F57 ×2.03 fills, R/trade ÷2, R/dd degrade 16/21 labels, seuls
  les `look ≥ 6` sur H1 tiennent (H4-like). → sur indice, **toujours le jumeau F55** dans le meme run.

### 3.8 `F56` — D1/D2 jamais faits, trend 5 jamais fait, anomalie de magnitude
* Funnel : **0 candidat F56**. Sweep F56 : 1 symbole par pod, 24 tags, **D0 seulement**, S0, V0, X0, TR0,
  H96, P2.50 Q8.00 → 32 lignes stockees (top-8 par fenetre × 2 fenetres × 2 symboles), **0 positive**.
* Chiffres : 2019-2026 R/trade −0.05 a −0.20 (USA500 L4_R4 : R −235.65 n 2277 t −3.08 ; USA30 L0_R2 :
  R −68.42 n 6682 t −0.52) → **edge par trade negatif** ; fenetre C : R/trade **−3 a −68** (USA500 L0_R0 :
  R −97 329 n 5 492 t −1.44 ; dd ≈ |R|) → **incompatible** avec tout le reste du dossier indice
  (−0.2 a −0.5 R/trade en C).
* Bornes mesurees (`idxw3_gap.py`, M5 2013-2017) : gaps > 2.5×ATR(M5) = 241-849 barres par symbole
  (0.06-0.33 %), perte moyenne 1.6-2.3 R sur ces barres → **~0.004 R/trade** ; barres a `range > 10×ATR`
  concentrees sur 2013-2014 (156/33 sur USA500, 0 en 2015-2017). Le gap n'explique pas −10 R/trade.
  → **chiffres F56 = artefact suspecte** (ou `n`/`R` mal apparies dans le parse du sweep, ou interaction
  `InpLook 0..5` × handles), pas une preuve que F56 est mort.
* `F56 look=2` (60/61 croisement 0) et `look=5` (56∪54) : jamais testes non plus.
* `D0` en F56 **n'est pas** identique a `D1` : `side = (lng&&allowL) ? +1 : -1`, donc D0 prend le short
  quand seul `ts` se declenche ; D1 = sous-ensemble long.

---

## 4. Classement du potentiel (avec les chiffres qui le portent)

| # | piste | pourquoi (chiffres) | contre |
|---|---|---|---|
| **1** | **F55 long MR + porte de regime H4**, `look ∈ {10,14,20}`, `rev ∈ {60,62}`, `l ∈ {0,1,2}`, `H96`, `S0`, `P2.50 Q8.00` | seule cellule positive **dans les deux fenetres** avec n ≥ 100 : ESPIDXEUR `L10_X62_R0` C +20.94 n106 t1.25 / SEL+B +29.58 n142 t1.50 (R/dd 2.02 / 1.31) ; `look=14` : 4 B-OK/30 B-eval (dont 3 USA500 `l0 X8/X12/X16`), A mean +51.45 t 1.98 ; `look2 ≤ 3` : B-OK 23 % vs 10 % | n faible (100-150/fenetre) ; X54 = quasi inexistant (n median 9-14) → **abandonner X54/X56**, garder X60/X62 ; R/dd ~1.3-2 = 6-10× sous le book FX |
| **2** | **F56 D1 vs D0 × biais HTF 2..5** | seule famille capable de basculer de regime dans un meme tag ; `InpTrend 2..5` n'existe QUE la ; jamais teste sur indice avec D1 ni trend 5 ; 0 candidat au funnel | les seuls chiffres existants sont catastrophiques **et** probablement un artefact → a re-tester avant de conclure ; 9/24 tags du batch A sont les memes genomes que l'ancien sweep (replication gratuite sur 12 symboles) |
| **3** | **F57 (slot H1) avec `look` restrictif + controle F55 apparie** | H1 jamais interroge hors id 3 saturant ; ids MR 54..62 sur H1 = jamais demandes ; le code H1 (Z-score/Stoch) fonctionne ; `look ≥ 6` H1 est la seule zone qui tient en FX | prior FX negatif (frequence ×2, R/trade ÷2, R/dd ÷) ; 28 candidats existants 0/28 en A |
| **4** | **Axes add-on sur la meilleure cellule** : `volf=1`, `sess=16`, `thr2` actif via `look2 ∈ {1,2}` | 6 candidats volf, 0 sess16, 2 candidats look2=1 → jamais mesures ; volf et S16 agissent sur la **frequence** (donc sur le risque de gap) | S16 s'est montre **sans effet** sur ESPIDXEUR (S0≡S16) ; volf coupe ~la moitie des barres et peut tuer n |
| **5** | F56 × trail, F55 codes trail jamais vus (39/47) | jamais faits en F56 | en F55 le trail est deja couvert (471/617) ; en F56 kinds 4/6/7/8/24-26/27-32 degeneres par `InpLook 0..5` |
| **6** | F57 × `look` 54..62 sur H1, F55 `look2` 54..63 (MR M30), newids 64..71 | jamais vus | K.O. attendu (memes ids saturants/sans edge en FX), deja refutes pour 64-71 |

**Le mur B ne se resout pas par ces batches** : sur 353 candidats evalues en B, 12 % passent et le mean B.R
reste negatif (−12.7). Les batches W3 ci-dessous testent des **populations** (familles/regimes) jamais
vues, pas un tunings d'exit. Critere de sortie honnete : si aucun tag n'a `R>0` **et** `t≥1.5` dans les
**deux** fenetres avec `n≥150` par fenetre, la famille indice reste un sleeve 1-2 symboles.

---

## 5. Les 3 batches (24 tags chacun, canon-validés 24/24, 0 doublon avec le funnel)

Validation : `python scripts/idxw3_batches.py` → pour chaque batch : `uniques=True`,
`canon-stables=24/24` (`tag_of(canon(parse_tag(t))) == t`), 24 signatures de genes distinctes,
0 tag deja present dans `funnel_state_72` ou `funnel_state_p2`.
Injection/sweep : `python scripts/idxw3_batches.py --json 72 A > /tmp/w3a_72.json` (idem `p2`, `B`, `C`)
→ `inject_tags_step.py <pod>` ou un sweep 2 fenetres calque sur `idx_breakthrough_sweep.py`
(`PERIODS = [("2012.03.01","2018.01.01"), ("2019.01.01","2026.09.30")]`, `tdir="idxw3a|idxw3b|idxw3c"`,
lock `funnel_<pod>.lock`, resume par symbole).
Symboles : **72** = USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, XAUUSD, GBRIDXGBP ;
**p2** = USA30IDXUSD, ESPIDXEUR, EUSIDXEUR, HKGIDXHKD, JPNIDXJPY, AUSIDXAUD.

### Batch W3-A — F56 : D0 vs D1 × biais HTF {0,2,4,5} × look {0,1,3} (24)
`3 looks × 4 trends × 2 dirs`. `look` 0 = paire 54/55 (bande 2σ KC), 1 = 56/57 (Z-HMA qui tourne),
3 = 62/63 (ALMA). `trend` 0 = aucun, 2 = **EMA200 H4**, 4 = **EMA50>EMA200 H4**, 5 = **EMA50>EMA200 M30**.
Genes morts en F56 laisses neutres (`l10`, `T25`, `t25`) — sinon doublons de comportement.
9 des 24 tags (les D0, trend 0/2/4) sont **identiques a l'ancien `idx_f56_sweep`** → replication directe
sur 12 symboles au lieu de 2, et les paires D0/D1 + trend 0 vs 2/4/5 donnent le controle apparie.

```
F56_L0_l10_T25_t25_R0_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R2_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R2_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R4_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R4_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R5_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L0_l10_T25_t25_R5_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R0_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R2_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R2_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R4_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R4_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R5_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L1_l10_T25_t25_R5_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R0_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R2_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R2_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R4_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R4_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R5_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F56_L3_l10_T25_t25_R5_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
```
(`trend=3` EMA200 M30 = 25e tag optionnel si on veut les 4 portes ; `look=2` (60/61) et `look=4` (58/59)
sont les remplacants naturels des looks perdants.)

### Batch W3-B — F57 (slot H1) vs F55 (slot H4), 12 genomes × 2 familles = 24
Genomes : `look ∈ {10,14,20,26} × rev {0,60}` (8) + `look ∈ {54,56,60,62} × rev {0}` (4).
`rev=0` = ATR-exp M5 (lit `thr=25` → ATR > 1.25×moy50, coupe les fills) ; `rev=60` = croisement 0 du
Z-HMA M5. `look` 26 = bougie blow-off H4 (le tueur de C en H4, 17 B-OK/30 en B) → **la question jamais
posee : le blow-off H1 se comporte-t-il comme le blow-off H4 ?** `look` 54/56/60/62 = les triggers MR
demandes au slot **H1** (jamais fait, code H1 verifie). Chaque genome existe en F57 **et** F55 → `delta R`
= effet pur du slot H1 (leçon `f57_verdict.md` : sans le jumeau F55, non interpretable).

```
F57_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F57_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F57_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F57_L26_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L26_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L26_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L26_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F57_L54_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L54_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L56_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L56_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L60_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L60_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F57_L62_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L62_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
```

### Batch W3-C — F55 : `volf` × `sess 16` × `thr2` reellement actif, sur les 2 meilleures cellules (24)
2 bases × `look2 {0,1,2}` × `volf {0,1}` × `sess {0,16}` = 24.
Bases : (a) `look=14, rev=0` (porte de regime H4 : EMA50>EMA200 + pullback EMA50 ; `look=14` = 4 B-OK/30 B-eval
(dont 3 USA500 `l0 X8/X12/X16`) ; A mean +51.45 t 1.98) ; (b) `look=10, rev=62` (**la** cellule positive dans les deux fenetres,
ESPIDXEUR). `look2` 0/1/2 lisent tous `thr2=25` → `thr2` **mord** (id 0 = ATR-exp M30, 1 = ATR-contraction
M30, 2 = pic de volume M30) ; `volf=1` = volume M5 > 1.5×moy50 ; `sess=16` = toutes heures sauf 21 UTC.
Le triplet `l0 V0 S0` de chaque base = controle interne.

```
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S16_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V1_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V1_S16_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l1_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l1_T25_t25_R0_V0_S16_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l1_T25_t25_R0_V1_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l1_T25_t25_R0_V1_S16_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l2_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l2_T25_t25_R0_V0_S16_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l2_T25_t25_R0_V1_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L14_l2_T25_t25_R0_V1_S16_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S16_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V1_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V1_S16_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l1_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l1_T25_t25_R0_V0_S16_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l1_T25_t25_R0_V1_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l1_T25_t25_R0_V1_S16_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l2_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l2_T25_t25_R0_V0_S16_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l2_T25_t25_R0_V1_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l2_T25_t25_R0_V1_S16_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
```

---

## 6. Protocole (a figer avant de lancer)

1. **2 fenetres dans le meme appel** (`PERIODS` = C 2012-03→2018-01 et 2019-01→2026-09), par pod, lock
   `C:/EAFarm/funnel_<pod>.lock`, resume par symbole, sortie JSON par tag **sans fusionner par label**
   (bug de `f57_sweep` : 3 labels dupliques).
2. **Survie** : garder un tag si `R>0` **et** `t≥1.5` dans **les deux** fenetres, `n≥150` par fenetre.
   Classer sur `R/dd` (dd de la ligne, pas un dd portefeuille). Jamais sur `net_R`.
3. **Controles apparies** : A → D0 vs D1, trend 0 vs 2/4/5 (memes look) ; B → F55 jumeau de chaque F57 ;
   C → triplet `l0 V0 S0` de chaque base. Un controle qui bouge = run jete (regle AGENTS.md §4).
4. **Ne pas injecter au funnel avant** d'avoir lu les 2 fenetres : le funnel ne voit que
   `A = 2019-2026` et gaspille le ledger C (`alpha` 0.0001-0.005, cf. `idx_breakthrough.md` §1.6).
5. **Pièges a ne pas refaire** :
   * ne jamais mettre `R2..R5` dans un tag F55/F57 (doublon de `R0`, fills identiques, tag different) ;
   * ne jamais mettre `V1` dans F55/F57 en esperant un effet mesure sans control (c'est un gate global) ;
   * en F56, laisser `l10 T25 t25` (genes morts) et eviter les trail kinds 4/6/7/8/24-26/27-32 ;
   * verifier `n` par fenetre avant de lire un `R` (ids saturants : 3, 0 avec thr bas, 64..71).

---

## 7. Annexes

### 7.1 Patch `InpTrend` 2..5 pour F55/F57 (NON applique)
Apres `AXIS_V5_OPT_TEMPLATE.mq5:1036` (`if(InpTrend==1&&e200>0){...}`) ajouter :
```mql5
   else if(InpTrend==2){ double e2=B(hE4_200,1);  if(e2>0){ if(c1<e2) allowL=false; if(c1>e2) allowS=false; } }
   else if(InpTrend==3){ double e3=B(hE30_200,1); if(e3>0){ if(c1<e3) allowL=false; if(c1>e3) allowS=false; } }
   else if(InpTrend==4){ double a4=B(hE4_50,1), b4=B(hE4_200,1); if(a4>0&&b4>0){ if(a4<b4) allowL=false; else allowS=false; } }
   else if(InpTrend==5){ double a3=B(hE30_50,1), b3=B(hE30_200,1); if(a3>0&&b3>0){ if(a3<b3) allowL=false; else allowS=false; } }
```
Semantique identique au bloc F56 (l.1024-1027) ; sans effet sur F56 (qui pose deja `okL/okS`), sur F54
(qui utilise `InpTrend==2` pour le vol M30) et sur `InpTrend ∈ {0,1}`. **A valider** en rejouant une paire
appariee (meme genome `R0` vs `R2`) et en verifiant que les fills **different** ; si un control du book
bouge, jeter le run. Sans ce patch, les 4 portes n'existent que dans F56 → batch W3-A.

### 7.2 Anomalies / dettes ouvertes
1. **`idx_f56_sweep_72/p2.json`** : 1 symbole par pod, top-8/24 lignes, R/trade −3 a −68 en C
   (vs −0.2 a −0.5 partout ailleurs). `gap` mesure = 0.004 R/trade attendu → **artefact suspecte**.
   Re-test = 9 tags de W3-A (replication) + paires D0/D1.
2. **5 tags injectes n'ont JAMAIS atteint le funnel** (verifie dans `funnel_state_*`) :
   `ESPIDXEUR F55_L10_l0_T25_t25_R0_..._X62_..._H96` (**la** meilleure cellule indices),
   `ESPIDXEUR ..._X56_`, `ESPIDXEUR ..._X54_`, `EUSIDXEUR F55_L20_l0_..._R0_..._X62_...`,
   `USA30IDXUSD F55_L10_l0_..._R1_..._X54_...` (ce dernier est dans `idx_bt_inject_72.json` alors que
   USA30 est un symbole **p2**). Les 76 candidats indices en stage `A` sans aucun resultat ne sont pas
   testes non plus.
3. **Fenetre C du funnel : 46 candidats indices evalues, 6 positifs, 0 passe le seuil LOND**
   (`idx_breakthrough.md` §1.6). Les 2 seuls avec t > 1 sont les 2 `VEILLE` : USA30IDXUSD
   `L10_l38_..._X25_..._P2.00_Q8.00_TR1302_H288` (R=32.67 n=185 t=1.69, D2) et AUSIDXAUD
   `L7_l10_..._X15_..._P3.00_Q10.00_TR0_H288` (R=14.78 n=54 t=1.16, D1) — les deux en `S4`/`S15`,
   `l≥10`, `H288`. Les 4 autres positifs sont des `REJET_C` a t 0.15-0.43 (n 78-161) et tous en D2 sauf
   USSC2000IDXUSD `L10_l18_..._X32_..._TR0_H48` (D1).
4. **`idx_breakthrough.md` §1.3** (D2 = mauvaise direction) et **§1.4/§1.5** (look=26 tueur en C) a
   re-lire a la lumiere du §3.5 : la moyenne D2 est un artefact `look=3`/F57-look3 ; look=26 reste le
   tueur de C (15 B-OK → Σ C.R −2 487.8, 14 sur USATECH) et concentre 17 des 46 B-OK.
5. **`idx_bt_refine`** : sur ESPIDXEUR `L10_X62_R0`, `S0 == S16` et `H144 == H288` (lignes identiques) →
   le hold et la session ne sont pas des leviers pour cette cellule ; `sl 2.0/2.5/3.0` bouge le R
   (win1 : P2.0 +29.93 n146 t1.29 ; P2.5 +29.58 n142 t1.51) sans changer la conclusion.
6. Aucun chiffre de ce document n'est un R/dd **portefeuille** : `dd` est toujours celui d'une ligne
   (run isole par symbole) ; sommer les dd est une borne haute.
