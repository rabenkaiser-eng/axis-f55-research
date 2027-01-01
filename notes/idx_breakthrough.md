# Débloquer les indices — analyse et propositions

Périmètre : **indices seulement**. Lecture seule de `results/funnel_state_72.json`,
`results/funnel_state_p2.json`, `C:/EAFarm/funnel_72.log`, `C:/EAFarm/funnel_p2.log`,
`results/idx_*_sweep.json`, `results/thr2_sweep.json`, `results/newids_sweep_72.json`,
`results/pattern_ab.json`, `results/f57_sweep.json`, `mql5/AXIS_V5_OPT_TEMPLATE.mq5`.
**Aucun run, aucun pod touché, aucun script modifié.** Aucune valeur inventée : tout ce
qui est chiffré ci-dessous sort des JSON/logs listés.

Symboles indices retenus (15) : pod 72 = USA500IDXUSD, USATECHIDXUSD, USSC2000IDXUSD,
DEUIDXEUR, GBRIDXGBP, FRAIDXEUR, XAUUSD, USA30IDXUSD ; pod p2 = ESPIDXEUR, EUSIDXEUR,
CHEIDXCHF, JPNIDXJPY, HKGIDXHKD, USA30IDXUSD, AUSIDXAUD, ITAIDXEUR.
Fenêtres du funnel (`scripts/funnel.py`) : **SEL** = 2019-01→2021-01 + 2023-01→2025-01 +
2025-01→2026-09 ; **B** = 2018-03→2019-01 + 2021-01→2023-01 ; **C** = 2012-03→2018-01
(pour tous les indices, `history_start.json` = 2012–2014, donc `periods_of()` les envoie
bien sur 2012–2017 en C).

---

## 1. Pourquoi les indices échouent — les chiffres

### 1.1 Le tunnel : A est identique aux FX, c'est B puis C qui s'effondrent

| étape | IDX (15 sym.) | FX (18 sym.) |
|---|---:|---:|
| candidats au total | **604** (66 % du pool) | 317 |
| A évalués (`res.A`) | 570 | 317 |
| A OK | 370 — **64.9 %** | 211 — **66.6 %** |
| B évalués | 353 | 201 |
| B OK (`R>0` et `t>=0.5`) | 44 — **12.5 % des A-OK** | 163 — **77.2 %** |
| C évalués | 44 | 159 |
| C vivants (DEMO/VEILLE) | 2 — **4.5 % des B-OK** | 82 — **51.6 %** |

Par pod (états complets) :
- pod 72 : 372 candidats indices → `REJET_A 72`, `A 51` (file d'attente), `REJET_B 213`,
  `REJET_C 35`, `VEILLE 1`.
- pod p2 : 232 candidats indices → `REJET_A 128`, `REJET_B 96`, `REJET_C 7`, `VEILLE 1`.

Par symbole (stage counts, les deux pods) :

| sym | pod | total | REJET_A | A (file) | REJET_B | REJET_C | VEILLE |
|---|---|---:|---:|---:|---:|---:|---:|
| USA500IDXUSD | 72 | 82 | 14 | 11 | 48 | 9 | 0 |
| USATECHIDXUSD | 72 | 43 | 2 | 10 | 16 | 15 | 0 |
| XAUUSD | 72 | 79 | 15 | 10 | 52 | 2 | 0 |
| DEUIDXEUR | 72 | 67 | 23 | 10 | 34 | 0 | 0 |
| FRAIDXEUR | 72 | 56 | 16 | 10 | 26 | 4 | 0 |
| GBRIDXGBP | 72 | 20 | 0 | 0 | 18 | 2 | 0 |
| USSC2000IDXUSD | 72 | 20 | 2 | 0 | 16 | 2 | 0 |
| USA30IDXUSD | 72 / p2 | 5 + 9 | 9 (p2) | 0 | 3 + 0 | 1 | 1 |
| EUSIDXEUR | p2 | 80 | 41 | 0 | 38 | 1 | 0 |
| CHEIDXCHF | p2 | 49 | 45 | 0 | 4 | 0 | 0 |
| ESPIDXEUR | p2 | 34 | 14 | 0 | 19 | 1 | 0 |
| HKGIDXHKD | p2 | 25 | 3 | 0 | 19 | 3 | 0 |
| JPNIDXJPY | p2 | 25 | 16 | 0 | 9 | 0 | 0 |
| AUSIDXAUD | p2 | 5 | 0 | 0 | 3 | 1 | 1 |
| ITAIDXEUR | p2 | 5 | 0 | 0 | 4 | 1 | 0 |

**Lecture n°1 : le problème n'est pas le recrutement ni le stage A** (64.9 % vs 66.6 %,
identique). Il est intégralement en **B** (−65 points de conversion vs FX) et en **C**
(0/44, meilleur t = 1.69).

### 1.2 Coût : un vent de face réel, mais PAS le discriminant

- Sur 570 candidats indices évalués en A : 370 A-OK, **200 en `REJET_A`** (197 portent
  les marqueurs de rejet dans `res.A`/`why`, 3 sont des stages A non verdictés). Décomposition
  des causes (multi-étiquettes) : `coutx2` (R2 ≤ −0.15·R) présent dans **187/197 = 95 %** des rejets,
  `voisins+ < 70 %` dans 91, `medR` dans 83, `R ≤ 0` dans 69.
- Mais à taux comparable, les FX échouent `coutx2` **aussi souvent** : parmi les candidats
  à `R>0` en A, **119/502 = 24 %** des indices et **79/304 = 26 %** des FX échouent
  `R2 ≤ −0.15 R`.
- La différence est dans la **marge**, pas dans le verdict : médiane de `R2/R` (à R>0)
  = **+0.295** pour les indices vs **+0.693** pour les FX ; R/trade médian en A =
  **0.140 R** (indices) vs **0.285 R** (FX). L'edge brut indice est **2× plus mince** que
  l'edge FX, donc le même coût le rapproche de la limite, sans le franchir plus souvent.
- Ce qui passe `coutx2` en A côté indice : sl 1.0–2.0 → 74–84 % de A OK, sl 2.5–3.0 →
  53–54 % ; tp 10 → 72 %, tp 8 → 56 % (N=41–262). Effet réel mais faible, et **toute
  sélection sur le coût est réfutée** (AGENTS.md §6) — à ne pas rouvrir.

Conclusion coût : à mentionner comme contrainte de sizing (l'indice rend 0.14 R/trade,
il faudra ~2× plus de fills pour le même R), **pas** comme cause du mur B/C.

### 1.3 Direction : D1 est la seule bonne, mais B tue les DEUX sens pareillement

Sur les 570 candidats évalués en A :

| dir | n | mean R_A | med R_A | R_A>0 | passe A | B évalués | B OK | mean R_B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **D1 (long)** | 420 | **+48.7** | +44.9 | **415/420 (98.8 %)** | 302 | 292 | 34 (12 %) | **−13.6** |
| **D2 (short)** | 146 | **−276.0** | +23.8 | 83/146 | 68 | 61 | 10 (16 %) | −9.5 |
| D0 | 4 | +15.5 | +16.2 | 4/4 | 0 | 0 | – | – |

- Le `mean −276` de D2 est porté par une queue catastrophique : CHEIDXCHF `A.R = −2591`
  (n=9485, t=−25.3), EUSIDXEUR −1812 (n=9702), ESPIDXEUR −1597 (n=7374), FRAIDXEUR
  −1545 (n=9744)... Ces shorts ont **6 000–9 700 fills** sur 5.7 ans (~7–10/jour) parce
  que la porte H4 direction-agnostique (ex. look=26 = « bougie H4 haussière ») est vraie
  très souvent et que `InpDir=2` la traduit en short permanent. Le médian D2 est positif
  (+23.8) : c'est un problème de **gate non directionnelle × direction forcée**, pas de
  « le short est mauvais ».
- Par pod : 72 → D1 +55.1 vs D2 −119.9 ; p2 → D1 +39.6 vs D2 −512.9. (Le chiffre « −108 »
  cité dans le brief est la version pod 72 ; sur les 604 candidats c'est −276.)
- **Point décisif** : en B, D1 passe 34/292 = **12 %** et D2 10/61 = **16 %**, avec des
  moyennes B toutes deux négatives (−13.6 / −9.5). **B ne tue donc pas les longs : B tue
  tout le monde.** Le « mur » n'est pas la direction, c'est le **changement de fenêtre**.

### 1.4 Le mur B (2018 + 2021-2022) : 88 % des survivants A y meurent

- 353 candidats indices évalués en B : **44 OK**, mean R_B **−12.9**, et seulement
  **81/353 (23 %)** ont B.R > 0. En A la même population avait mean +48.7 / 98.8 % positif :
  **le signe s'inverse entre SEL et B**.
- Profil des 44 survivants B (c'est la seule information « positive » du dossier) :
  - dir : **D1 34**, D2 10.
  - look (H4) : **26 → 15**, **10 → 9**, 14 → 4, 23 → 3, 3 → 2, 9 → 2, puis 41/4/20/29/22/42 (1 chacun).
  - look2 (M30) : **0 → 12**, 3 → 4, 4 → 4, 5 → 3, 11 → 2, 39 → 2, 2 → 2, 25 → 2, 42 → 2…
  - sess : **0 (aucun filtre) → 22** ; 4 → 5 ; 2 → 3 ; les 15 autres sessions ≤ 2.
  - hold : **96 → 22**, 144 → 9, 48 → 8, 288 → 5.
  - symbole : **USATECHIDXUSD 15**, USA500IDXUSD 9, FRAIDXEUR 4, HKGIDXHKD 3, puis 2/1.
- **Session** (fait brut demandé) : taux de A OK par session → S0 86 % (121/141), S3 89 %
  (8/9), S1 48 %, S2 **10 %** (6/58), S4 76 %, S5 63 %, S6 48 %, S7 45 %, S10 75 %, S15 78 %.
  Le « cadre gagnant » FX utilise **S2 (13–21 h)** ; c'est la **pire** session pour les
  indices (les séances cash DE/UK/JP/HK sont hors 13–21). Et B OK par session : S0 22/117,
  tout le reste ≤ 5. → **ne pas hériter S2**. S0 (aucun filtre) est le seul défendable.
- **Hold** : A OK par hold → H48 67 %, H96 **77 %**, H144 **48 %**, H288 72 % ; B OK →
  H48 8/69, H96 **22/115 (19 %)**, H144 9/87 (10 %), H288 5/80. H96 domine A et B.
  (Le harnais d'exits est déjà réfuté : `net_sweep_*` et `exit_test_*` sont négatifs sur
  DEU/XAU/FRA ; ne pas rouvrir.)
- **Coût/SL/TP** : cf. §1.2, non discriminant.

### 1.5 Le mur C (2012-2017) : ce n'est pas du bruit, c'est un retournement de signe — et le seul cluster positif est la MR long

44 candidats indices évalués en C : **0 passent**, 6 positifs, 2 avec t ≥ 1, **max t = +1.69**,
médiane t = −1.83, 0 avec t ≥ 2.

Les 6 positifs (les seuls) :

| sym | D | look | C.R | n | C.t | p |
|---|---|---:|---:|---:|---:|---:|
| USA30IDXUSD | 2 | 10 | +32.7 | 185 | +1.69 | 0.0452 |
| AUSIDXAUD | 1 | 7 | +14.8 | 54 | +1.16 | 0.1238 |
| FRAIDXEUR | 2 | 23 | +6.7 | 161 | +0.43 | 0.3321 |
| HKGIDXHKD | 2 | 9 | +4.2 | 158 | +0.24 | 0.4063 |
| USA30IDXUSD | 2 | 10 | +3.1 | 78 | +0.22 | 0.4114 |
| USSC2000IDXUSD | 1 | 10 | +2.8 | 155 | +0.15 | 0.4408 |

Le reste (38) est négatif, et le cluster dominant est **catastrophique** :

- **look=26** (= bougie H4 haussière `close−open > 1.5×ATR`, gate direction-agnostique,
  `D1` long) : 28 évalués en B → **15 passent B** → 15 évalués en C → **Σ C.R = −2487.8**
  (moyenne −166 R/candidat), dont 14 sur USATECHIDXUSD : ex. `−212.6` (n=393, t=−6.25),
  `−210.0` (n=430, t=−5.87), `−207.4` (t=−6.78). En A ces mêmes tags faisaient +50 à +75 R.
  → **acheter la bougie H4 de blow-off** marche en 2019-2021 (momentum) et perd
  ~−0.5 R/trade en 2012-2017. C'est un **retournement de signe de régime**, pas du bruit
  (t jusqu'à −6.8, 250–430 fills).
- **look=10** (= `close < EMA200 − 1×ATR`, survente vs EMA200) : 92 évalués en B → 9
  passent → 9 en C → Σ C.R = −154.9, **mais 3 des 6 positifs C sont look=10** (les deux
  USA30 et USSC). Même remarque pour les autres positifs : 7 (ADX<20), 9, 23.
- **Le tueur silencieux : `rev` (le trigger M5) vaut 0 (= expansion ATR M5, sans
  direction) dans ~99 % du pool indices.** Les triggers de retournement M5 (ids 54–63 :
  bande 2σ, Z-HMA qui tourne, croisement 0, ALMA) sont quasi absents du funnel indice
  (cf. docstring `idx_mr_sweep.py` : 8 candidats seulement avec rev>=54). Or c'est
  précisément la famille qui donne les seuls positifs pleine fenêtre :
  `idx_mr_sweep` → USA500 `mr_r62` +49.4 (n=843, dd 43.9, R/dd 1.13), USATECH
  `mrT_r60` +44.8 (n=1253), `mr_r56` +29.1 (n=863), le reste négatif.
- **Et le « trend » testé n'est pas un filtre de régime** : dans F55, `InpTrend==1` utilise
  `e200 = B(hMA3,1)` et `hMA3 = iMA(..., PERIOD_CURRENT, 200)` → **EMA200 sur M5**
  (~16 h de bars), pas une EMA200 H4/M30. `idx_trend_sweep`/`idx_trend2_sweep` ont donc
  réfuté un biais **intraday M5**, pas un filtre de régime. Les seules portes de régime
  H4 disponibles sans code sont les ids **12/14/20/21** (`EMA50 > EMA200` sur H4 + pullback
  / retracement 21–38 %), et **elles n'ont jamais été combinées aux triggers MR 54–63**.
  (`trend` 2..5 = EMA200 H4 / M30 / croisement EMA50-200 H4 n'existent que dans **F56**,
  famille jamais envoyée sur un indice — cf. §2 #2.)

### 1.6 Le seuil C (LOND) : les indices n'ont jamais eu de test C équitable

`lond_alpha(i, wins) = ALPHA · i^−1.6 / 2.2858 · (wins+1)`, avec **un seul ledger pour
les 20 symboles et les 2 pods**. Conséquence : `alpha` s'écroule avec l'ordre des tests —
i=1 → **0.0219** (|t| ≥ 2.02 requis), i=5 → 0.0050 (2.58), i=20 → 0.0004 (3.35),
i=50 → 0.0001 (3.72).

- Les **44 tests C indices** ont reçu : alpha **médian 0.00056**, min 0.00010, max 0.0050.
  **20/44 avec alpha ≤ 0.0005** (il fallait |t| ≥ 3.29), **40/44 avec alpha ≤ 0.003**
  (|t| ≥ 2.75).
- Côté FX, **27 des 82 sorties C vivantes ont t < 2** et sont passées parce que leur
  alpha était 0.0024–0.0219 (premiers tests du ledger : USDJPY 0.0219/0.0072, GBPUSD
  0.0029, NZDUSD 0.0024, NZDJPY 0.0033…). Les premiers tests indices (USA30, tests 5–6)
  touchaient déjà 0.0050/0.0037 : **5 à 40× moins d'alpha que les premiers tests FX**.
- Honnêteté : même avec un ledger indices neuf (alpha 0.0219), le meilleur C indice actuel
  (t=1.69, p=0.045) **échouerait encore** (il faut |t| ≥ 2.02). Le ledger est un handicap
  majeur, pas la cause unique. Mais sous le ledger actuel, **aucun** candidat indice ne
  peut passer sans atteindre |t| ≈ 3.3–3.7 sur 2012-2017, à 1.6 t de son meilleur jamais vu.

### 1.7 Note d'audit utile : le « thr2 réfuté » n'a rien mesuré

`results/thr2_sweep.json` : ESPIDXEUR `R = −409.6, n = 2100` **identiques** pour t25/t40/
t50/t70 ; EUSIDXEUR n=2737 → 2736 (1 fill de différence), R −503.6 → −505.1 ; CHEIDXCHF
`−707.2, n=2618` identiques. La porte `look2=3` (volume M30 faible) est vraie sur presque
toutes les barres : thr2 ne bouge que 0–1 fill sur 2 100–2 700. Le « 2e levier le plus
fort » de `gene_stats.md` n'a donc **jamais été réellement testé sur un indice**.

### 1.8 Synthèse des blocages, par poids

| # | blocage | preuve | poids |
|---|---|---|---:|
| 1 | **Mur B** (2018 + 2021-22) : retournement de signe SEL→B | 353 B éval → 44 OK (12.5 %) ; mean +48.7 → −12.9 ; D1 12 %, D2 16 % | **le plus lourd** |
| 2 | **Mur C** (2012-17) : le momentum H4 long s'inverse | look=26 : 15 B-OK → ΣC −2488 R (t jusqu'à −6.8) | lourd |
| 3 | **Cadre F55 inadapté** : 3 portes direction-agnostiques + une direction **constante** | D2 × look=26 → n=9 485, A.R −2591 ; aucun mécanisme de bascule de régime | structurel |
| 4 | **Population indice parkée sur rev=0** (jamais les triggers MR 54–63) | 6/6 positifs C sur look∈{7,9,10,23} ; seuls positifs pleine fenêtre = MR long | opportunité |
| 5 | **Seuil C/LOND** dépendant de l'ordre | 20/44 tests indices à alpha ≤ 0.0005 ; FX passé à t<2 | 5–40× d'alpha |
| 6 | Coût / marge 2× plus mince | R/trade 0.140 vs 0.285 ; R2/R +0.295 vs +0.693 | réel, non discriminant (A = 65 % comme FX) |
| 7 | Session/hold du cadre FX | S2 : A OK 6/58 = 10 % ; H144 A OK 48 % vs H96 77 % | sous-optimal |

---

## 2. Trois propositions concrètes et hiérarchisées

### #1 — Family « mean-reversion LONG + porte de régime H4 » : 24 tags F55 (batch prêt, §3)

**Ce que ça change** : on garde le cadre F55 et les exits standards (déjà réfutés à
tuner), mais on remplace les trois axes fautifs par ceux que les données désignent :
- `look` (H4) ∈ **{10, 14, 20}** : 10 = survente vs EMA200 (`close < EMA200 − 1 ATR`,
  présent dans 3 des 6 positifs C et 9 des 44 B-OK) ; **14 et 20 = régime H4 haussier
  intégré** (`EMA50 > EMA200` + pullback EMA50 / retracement 21–38 %) → le « off-switch »
  de régime est *dans la porte H4*, ce qui est le seul moyen structurel de survivre à
  2018/2022 (B) **sans** perdre 2012-17 (C, bull).
- `rev` (M5) ∈ **{54, 56, 60, 62}** : bande 2σ lower re-entry, Z-HMA qui tourne depuis
  −2, croisement 0, ALMA. Ce sont les seuls triggers dont la famille est positive
  pleine fenêtre sur indices (USA500 `r62` +49.4, USATECH `mrT_r60` +44.8 / `r56` +29.1).
- `R` (InpTrend) ∈ **{0, 1}** : paires appariées (même génome, seul R change) → mesure
  propre du biais M5-EMA200 intraday, sans le confondre avec un régime H4.
- Fixes : `S0` (pas de session ; S2 est la pire), `l0` (M30 ATR expansion : 74 % de A OK
  et **12/44 des B-OK**, contre 15 % de A OK pour l3), `D1` (long), `P2.50 / Q8.00 / TR0`
  (inchangés), `t25` (thr pour look ∈ ids 0..3 seulement, neutre ici ; `thr2=25` pour l0,
  **véritablement mordant** cette fois — cf. §1.7), `H96` (meilleur A **et** B côté indice ;
  remplacer par H144 si l'on veut la comparabilité stricte avec `idx_mr_sweep`).

**Levier attendu (chiffré)** : les indices sont à **B-OK 12.5 %** et **C-t max 1.69**.
Cible : B-OK ≥ 30 % sur ce batch (les 44 B-OK se répartissent 15×look26 / 9×look10 ; on
abandonne look26 au profit de look 10/14/20 × MR) et **t_C ≥ 2.0 sur au moins un
symbole**. Attention à l'échelle : même les meilleurs positifs pleine fenêtre (USA500
`r62` +49.4/843 fills, R/dd 1.13) sont 10× sous le R/dd 12.7 du book FX → le prix
réaliste est une **sleeve 1–3 symboles**, pas un déblocage des 15 indices.

**Pourquoi ce n'est pas déjà réfuté** :
- `idx_mr_sweep.py` a testé les rev MR **dans le cadre momentum FX** : `L3_l3_T25_t50_R0_
  V0_S2_D1…`, look=3 / look2=3 / X0 / H144, en ne bougeant QUE `rev` et `trend` — et
  `trend=1` y était l'EMA200 **M5**. Il n'a jamais combiné `look ∈ {10,14,20}` (régime H4)
  avec rev ∈ {54,56,60,62}, ni testé look=14/20.
- `pattern_ab_verdict.md` / `pattern_ab.py` ont testé des patterns M5 **baissiers**
  (ids 17,19,23,25,33,35,43,55,57,59,61) sur le cadre **short D2** FX → réfutés. Les ids
  **longs** 54/56/60/62 n'ont jamais été testés sur indices.
- `idx_trend_sweep`/`idx_trend2_sweep` : `trend=1` = EMA200 **M5** sur le cadre momentum
  (`L3_l3_X0`), pas une porte H4 ; `newids 64–71` : seuls des symboles FX apparaissent dans
  `results/newids_sweep_72.json` (USDCHF, GBPJPY, USDJPY, NZDUSD) — aucune ligne indice.
- `thr2_sweep` : 0–1 fill de différence (§1.7) → le levier thr2 n'est pas testé.
- `net_sweep_*` / `exit_test_*` : exits négatifs → on n'y touche pas (P/Q/TR inchangés).

**Contrôle et règle de décision** : chaque tag existe en paire R0/R1 → le contrôle est
le jumeau R0. Reproduire d'abord, sur le même run, le tag de référence FX
`F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144` ; s'il bouge, jeter le
run. Promotion seulement si, **sur les deux fenêtres** (2019-2026 **et** 2012-2017),
R>0 avec t ≥ 1.5 dans les deux, n ≥ 150 par fenêtre, et R/dd ≥ 2 (score sur `R`, jamais
`net_R`). Ne PAS re-juger sur 2019-2026 seul (le piège `pattern_ab` : in-sample gagnant).

---

### #2 — Envoyer la famille **F56** sur les indices (zéro code, jamais testée)

**Le problème structurel** : F55 = 3 portes booléennes **direction-agnostiques** ET-ées
(`if(c4 && c30 && c5){ lng=true; sht=true; }`) puis une direction **constante** `InpDir`.
Sur un actif dont le signe change par régime (2012-17 / 2019-21 vs 2018/2022), aucune
valeur de `InpDir` ne peut passer B et C. F56 est l'inverse : `tl` prend l'id long
(54 KC %B bas, 56 Z-HMA qui tourne, 60 croisement 0, 62 ALMA, 58 survente) et `ts` le
miroir (55/57/61/63/59), avec un biais HTF `InpTrend ∈ {1..5}` = EMA200 M5 / **EMA200 H4**
/ EMA200 M30 / **EMA50>EMA200 H4** / EMA50>EMA200 M30, et `InpDir=0` autorise les deux
sens **dans le même tag**.

**Chiffre** : `funnel_state_72` = 411 F55 + 20 F57 ; `funnel_state_p2` = 434 F55 + 56 F57 →
**0 candidat F56 sur 921**, jamais passé par le funnel ni par un sweep indice. `SPACE56`
existe déjà dans `evolve_gen_72.py` (`look=0..5` = choix de la paire, `trend=0..5`,
`dirn∈{1,2}` et 0 est accepté par le parseur EA) → **aucun diff EA nécessaire**.
Batch de départ : `look ∈ {0,1,3}` (KC %B, Stoch-Z, ALMA) × `trend ∈ {2,4}` (EMA200 H4,
EMA50>EMA200 H4) × `dirn ∈ {0,1}` = 12 tags, ×2 hold {96,144} = 24, sur USA500/USATECH/
DEU/XAU (+ USA30 pod p2).

**Pourquoi pas déjà réfuté** : F56 n'a **aucune ligne** dans les états du funnel ni dans
un sweep indice ; la seule idée « directionnelle » testée sur indice est `pattern_ab`
(ids baissiers dans le cadre D2 F55) et `idx_trend` (trend=1 = EMA200 M5 dans F55). F56
est la seule famille existante qui puisse être longue en 2012-17 et 2019-21 **et** plate/
short en 2018/2022 depuis le même tag — ce que le §1.5 identifie comme la cause racine.
Levier attendu : attaque directement le B-OK 12.5 % et le retournement de signe C ;
coût : 0 ligne de code, 24 tags × 4 symboles.

---

### #3 — Ledger C **par classe d'actifs** (rendre le test C equitable) — nécessaire, pas suffisant

**Constat** : le ledger LOND est partagé par les 20 symboles et les 2 pods. Les 44 tests C
indices ont reçu alpha médian **0.00056** (|t| ≥ 3.24), 20/44 ≤ 0.0005 (|t| ≥ 3.29) et
40/44 ≤ 0.003 (|t| ≥ 2.75), parce que ~4 tests FX (pod 72) puis ~15 tests FX (p2) avaient
déjà consommé le budget. Les équivalents FX sont passés avec t < 2 quand leur alpha était
0.0024–0.0219.

**Diff exact (dans `scripts/funnel.py`, bloc C de `step()`)** :
```python
# près des constantes : la classe indice est déclarée AVANT tout run
IDX_C = {"USA500IDXUSD","USATECHIDXUSD","USSC2000IDXUSD","DEUIDXEUR","GBRIDXGBP",
         "FRAIDXEUR","XAUUSD","ESPIDXEUR","EUSIDXEUR","CHEIDXCHF","JPNIDXJPY",
         "HKGIDXHKD","USA30IDXUSD","AUSIDXAUD","ITAIDXEUR"}

# dans step(), au verdict C (les 6 lignes actuelles) :
led = st.setdefault("ledger_idx", []) if sym in IDX_C else st["ledger"]
i = len(led) + 1
a = lond_alpha(i, sum(x["ok"] for x in led))
p = 1 - NormalDist().cdf(r["t"])
ok = r["R"] > 0 and p <= a
led.append(dict(sym=sym, tag=c["tag"], p=p, alpha=a, ok=ok))
```
(et `report()` lit `st.get("ledger_idx", [])` en plus de `st["ledger"]`). **Pré-enregistrer** :
même `ALPHA=0.05`/pod, même formule LOND, ledger indices créé avant le prochain run ; ne
**jamais** re-scorer les 44 `REJET_C` existants (ils restent rejetés) ; un candidat indice
ne passe que sur un **nouveau** test C.

**Levier** : alpha au 1er test indice 0.0219 au lieu de 0.0004–0.005 (≈ **5 à 40×**),
|t| requis 2.02 au lieu de 2.75–3.29. Honnêteté : le meilleur candidat C actuel (t=1.69)
échouerait encore à 0.0219 ; #3 ne débloque rien seul, il est la condition pour que #1/#2
puissent passer C avec un t réaliste (2.0–2.2) au lieu d'un t de 3.3–3.7 (qui n'a jamais
été approché, max 1.69). **Pourquoi pas réfuté** : personne n'a mis en cause le ledger ;
c'est une dépendance à l'**ordre des tests** (LOND est order-dependent par construction),
et la famille « indices » n'a jamais eu de budget propre. Si le coordinateur refuse de
toucher au ledger, alors le critère de succès de #1 doit être **t_C ≥ 3.5**, ce qui
change complètement la prior — c'est un choix à faire AVANT le run.

---

## 3. Proposition #1 — prête à copier-coller

### 3.1 Symboles (sweep sur 2 pods)

- **pod 72** (`python scripts/idx_breakthrough_sweep.py 72`, lock `C:/EAFarm/funnel_72.lock`) :
  `USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, XAUUSD, GBRIDXGBP`
- **pod p2** (`python scripts/idx_breakthrough_sweep.py p2`, lock `C:/EAFarm/funnel_p2.lock`) :
  `USA30IDXUSD, ESPIDXEUR, EUSIDXEUR, HKGIDXHKD, JPNIDXJPY, AUSIDXAUD`
  (CHEIDXCHF exclu : 45/49 `REJET_A` ; ITAIDXEUR exclu : 5 candidats, 4 `REJET_B`.)

### 3.2 Les 24 tags F55 (canoniques — vérifiés par `canon()`: 24/24 stables, 24 uniques)

Format : `F55_L{look}_l0_T25_t25_R{trend}_V0_S0_D1_A14_O0.50_X{rev}_P2.50_Q8.00_TR0_H96`
avec `look ∈ {10,14,20}`, `rev ∈ {54,56,60,62}`, `trend (R) ∈ {0,1}`. Chaque `(look, rev)`
existe en paire R0/R1 (mesure du biais M5-EMA200).

```
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X56_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X56_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L10_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X56_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X56_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L14_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X56_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X56_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X60_P2.50_Q8.00_TR0_H96
F55_L20_l0_T25_t25_R1_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96
```

(Remarque : aucun de ces ids ne lit `InpThr` (seuls 0..3/64/65 le lisent) → `T25` est la
valeur neutre canonique ; `l0` lit `thr2=25` → c'est le seul axe seuil réellement actif.
Contrôle de non-régression : le tag de référence FX `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_
O0.50_X0_P2.50_Q8.00_TR0_H144` peut être ajouté en 25e position si le sweep tourne aussi
sur FX ; sur indices il ne sert qu'à vérifier la stabilité du harnais.)

### 3.3 `build()` + fenêtres, style `scripts/idx_trend_sweep.py`

```python
BASE = "F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96"
LOOKS, REVS, TRENDS = (10, 14, 20), (54, 56, 60, 62), (0, 1)
SYMS = {"72": ("USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD", "GBRIDXGBP"),
        "p2": ("USA30IDXUSD", "ESPIDXEUR", "EUSIDXEUR", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD")}

def build():
    g0 = canon(parse_tag(BASE))
    tags = {}
    for tr in TRENDS:
        for lk in LOOKS:
            for rv in REVS:
                g = canon(dict(g0, look=lk, rev=rv, trend=tr))
                tags[tag_of(g)] = "L%d_X%d_R%d" % (lk, rv, tr)
    return tags           # 24 tags

# fenetres : les DEUX dans le meme appel r.run(sym, lst, PERIODS, tdir="idxbt")
PERIODS = [("2012.03.01", "2018.01.01"),    # = fenetre C du funnel
           ("2019.01.01", "2026.09.30")]    # = fenetre SEL+B (comparable a idx_mr_sweep)
```

- `r.run()` renvoie un dict par période (`per[0]`, `per[1]`) : sortir les deux colonnes
  par tag → `R`, `R2`, `n`, `dd`, `t` (le `parse` de `funnel_pod.py` fournit déjà `R2`,
  donc on distingue **coût** (R>0 mais R2<0 en 2012-17) et **signe** (R<0)).
- Règle de décision (à figer avant de lancer) : garder un tag si `R>0` **et** `t≥1.5`
  dans **les deux** fenêtres, `n≥150` par fenêtre ; classer sur `R/dd` ; puis seulement
  envoyer les 1–2 meilleurs au funnel (B/C) sous le ledger #3. Si `t_C` en 2012-17 reste
  < 1 sur tout le batch, la conclusion est que la famille indice est un sleeve de 1–2
  symboles au mieux, et #2 (F56) devient la piste principale.
- Coût : 24 tags × 6 symboles × 2 fenêtres ≈ 2× un `idx_mr_sweep` (qui était 24×4×1) ;
  à découper par pod, lock `funnel_72.lock` / `funnel_p2.lock`, et `resume` par symbole
  comme dans `idx_trend_sweep.py`.
