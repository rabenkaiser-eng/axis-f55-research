# M2 — SCAN MASSIF DE SEUILS (1D -> paires 2D -> triples 3D) sur features indices

Périmètre : **5 indices** (USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, XAUUSD), M5,
2012-03 -> 2026-09-30, aucun MT5 / pod / fichier existant modifié.
Scripts neufs : `scripts/idxm2_build.py`, `idxm2_scan1d.py`, `idxm2_scan2d3d.py`,
`idxm2_refine.py`, `idxm2_trig.py`. Buffers : `work_idxm2/`. Tags : `work_idxm2/tags24.json`.

---

## 0. Données & méthode

- **Données** : `duka_m5/<SYM>/2012..2017.csv` + `m5_2018|m5_new/bar_<SYM>_M5.csv`
  (XAUUSD et ESPIDXEUR ont 2012 en plus ; fenêtres C = **2012-03..2017-12**, post-C = **2018-01..2026-09**).
  Dédup timestamp, **barres plates (`high<=low`) supprimées** (marché fermé), warm-up 300 barres M5
  et 250 barres HTF.
- **59 features causales** (toutes normalisées ATR/prix pour être comparables entre symboles) :
  - M5 : `ret1/2/4/8/16/32/96` (en ATR), `rng`, `body`, `cp`, `uw`, `lw`, `rsi14`, `bbpos`,
    `bbwidth`, `atr_ratio`, `adx14`, `did`(+DI−DI), `macd`, `macdh`, `d_ema20/50/200`,
    `e50_200`, `d_hh10/20/50/100`, `d_ll10/20/50/100`, `volr20/50`, `hour`, `dow`
  - H1 agrégé (dernière barre H1 **clôturée**) : ret1, ret4, rng, d_e20, d_e50, d_e200, e50_200,
    atrr, adx, did, bbpos, bbw, volr
  - H4 agrégé (idem) : ret1, rng, d_e20, d_e50, e50_200, atrr, adx, did, bbpos, volr
- **Cible** : `R_h = (close[t+h] − close[t]) / ATR14_M5[t]`, `h ∈ {12, 48, 96}` (= 1h / 4h / 8h),
  long = `R`, short = `−R`. Retours forward **chevauchants** -> `t_adj = t_naif / sqrt(h/step)`
  (step=4 pour le 1D, step=8 pour 2D/3D ; raffinement final sur **step=1** avec
  `t_adj = t_naif / sqrt(h)`).
- **Scan 1D** : 59 features × 8 quantiles (q05,q10,q20,q25,q75,q80,q90,q95) × 2 côtés
  (`x<=q` / `x>=q`) × 2 directions × 3 h = **5 664 évaluations** (944 masques uniques).
  Stats exactes par tri + cumuls (aucune approximation). Seuil retenu sur C : `nC>=2000`,
  `tC>=3`, `meanC>0` **et** `meanP>0`.
- **Scan 2D** : les **60 meilleures conditions 1D** (60 masques tirés des 68 éligibles) ->
  60·59/2 = **1 770 paires** × 3 h × 2 dir = **10 260 évaluations** (blas `M @ M.T` sur
  sous-échantillon step=8, n=525 193).
  **Scan 3D** : **20 meilleures paires** (triées sur `meanC` parmi les paires éligibles
  `nC>=1000, tC>=3, meanC>0, meanP>0`) × **60 conditions 1D** = **1 200 triples** × 3 h × 2 dir
  = **7 200 évaluations**.
  **Total ≈ 23 300 évaluations de conditions** sur 5 indices (4.2 M barres M5 poolées).
- **Validation** : sélection sur C (2012-2017), vérification sur post-C (2018-2026) ; un résultat
  n'est gardé que si `meanC>0` ET `meanP>0`. Rafinement final sur **M5 complet (step=1)** :
  n, R moyen, t_adj, % d'années positives (n≥50/an), **R/dd** = total R / maxDD en R d'une
  courbe d'entrées **non chevauchantes** (séquentielles, hold = h barres), poolée 5 indices
  par ordre chronologique, splittée C / post-C.

### NB de combinaisons testées
| niveau | masques | évaluations (×2 dir ×3 h) |
|---|---:|---:|
| 1D (feature×quantile×côté) | 944 | 5 664 |
| 2D (paires des 60 meilleures 1D) | 1 770 | 10 260 |
| 3D (20 meilleures paires × 60 1D) | 1 200 | 7 200 |
| **total** | **3 914** | **23 124** |

---

## 1. Ce que dit le scan 1D

- Les meilleurs **t** bruts sont des filtres de **drift haussier** (quasi-universels) :
  `h1_atrr>=0.7377` (h12 : mean +0.035, t_adj 6.85, 80 % années>0), `h4_adx<=34.55`,
  `h4_atrr>=0.79`, `h1_bbw>=0.0038`, `uw>=0.038` (b20). Edge réel mais **faible par trade**
  (+0.03 à +0.04 R) et n énorme (>3 M) : ce sont des filtres de régime, pas des signaux.
- **`h4_atrr` haut** (expansion ATR H4, id 0) reste le seul axe de volatilité positif :
  `h4_atrr>=1.10` (q75), h=48 : meanC +0.146 (tC 3.30), meanP +0.122 (tP 4.24) ;
  h=96 : mean +0.272 (t_adj 2.99), R/dd 2.39. Confirme W1 ("à h≥48 seul h4_atrr haut tient").
- **MR LONG** : `ret8<=-1.417` (h12 : meanC 0.079, tC 3.65 ; meanP 0.027, tP 1.93, 80 % années)
  et `hour<=2` UTC (h12 : meanC 0.124, tC 4.26 ; meanP 0.050, tP 3.41, **93 % années>0**)
  — le drift overnight asiatique + le rebond après baisse M5.
- **`h1_e50_200` BAS** (EMA50 < EMA200 sur H1, régime baissier HTF) en LONG est positif partout :
  q20 (-1.98) h48 : meanC 0.397 (tC 2.94), meanP 0.131 (tP 2.10), 80 % années, R/dd 7.78 ;
  le **short** de cette même condition est négatif en post-C -> l'edge est le rebond, pas la baisse.
- `uw>=0.5845` (mèche haute ≥58 %) en LONG h12 : mean 0.066, t_adj 4.01, 93 % années, R/dd 11.4
  (n 421 k — candidat filtre de qualité, pas un trigger sélectif).
- Les conditions **short** ne passent pas la validation : les meilleures short sur C
  (`h4_bbpos` bas, `h1_rng` haut, etc.) ont `meanP<0` ou tP<1 (elles ne gagnent que contre le drift).

## 2. Ce que dit le scan 2D / 3D — LE SIGNAL

Toutes les meilleures paires/triples qui survivent aux **deux fenêtres** sont la même famille :

> **LONG après une baisse HTF (régime H1/H4 baissier : EMA50−EMA200 bas, ou close loin sous
> EMA200 H1, ou close sous EMA50 H4) + fin de séance US (`hour >= 16/17` UTC), hold 4h–8h.**

| # | règle (sélection C -> vérif post-C) | h | nC | R moy C | **tC** | R moy post-C | **tP** | %an>0 | R/dd |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | h1_e50_200<=-1.98 & hour>=17 | 96 | 71 349 | +1.327 | **3.70** | +0.267 | 1.18 | 80 % | 5.75 |
| 2 | h1_e50_200<=-1.98 & hour>=17 | 48 | 71 349 | +0.818 | **3.93** | +0.201 | 1.64 | 87 % | 4.22 |
| 3 | h1_e50_200<=-1.41 & hour>=16 | 96 | 107 841 | +1.164 | **4.10** | +0.214 | 1.24 | 80 % | 5.49 |
| 4 | h1_e50_200<=-1.41 & hour>=17 | 48 | 89 491 | +0.772 | **4.16** | +0.134 | 1.27 | 80 % | 4.43 |
| 5 | h4_e50_200<=-1.46 & hour>=17 | 96 | 72 009 | +1.221 | **3.30** | **+0.363** | **1.79** | 87 % | 4.47 |
| 6 | h4_e50_200<=-1.46 & hour>=16 | 48 | 86 188 | +0.650 | **3.62** | +0.198 | 2.02 | 80 % | 5.11 |
| 7 | h1_d_e200<=-2.16 & hour>=17 | 96 | 91 931 | +1.064 | **3.39** | +0.179 | 0.95 | 87 % | 6.55 |
| 8 | h1_d_e200<=-2.16 & hour>=16 | 96 | 110 920 | +1.013 | **3.68** | +0.175 | 1.04 | 80 % | 6.32 |
| 9 | h4_d_e50<=-1.07 & hour>=17 | 96 | 93 478 | +0.906 | **3.11** | +0.150 | 0.82 | 80 % | 5.34 |
| 10 | h1_e50_200<=3.58 & hour>=17 | 96 | 275 605 | +0.618 | **3.41** | +0.218 | 2.03 | 80 % | 5.15 |
| 11 | h1_e50_200<=-1.98 & hour>=17 & h4_adx<=32.3 (3D) | 96 | 33 297 | +1.796 | **3.42** | +0.314 | 0.89 | 80 % | 4.23 |
| 12 | h1_e50_200<=-1.98 & hour>=17 & M5 ATR<0.8×moy50 | 96 | 40 928 | +1.785 | **3.29** | +0.379 | 1.00 | 80 % | — |
| 13 | h4_e50_200<=-1.46 & hour>=17 & M5 ATR<0.8×moy50 | 96 | 43 384 | +1.555 | **2.85** | **+0.491** | **1.45** | 80 % | — |
| 14 | h4_e50_200<=-1.46 & hour>=17 & close<EMA20 M5 | 96 | 34 794 | +1.286 | 2.47 | **+0.455** | **1.59** | 80 % | — |
| 15 | h1_e50_200<=-1.98 (1D) | 48 | 297 217 | +0.397 | 2.94 | +0.131 | 2.10 | 80 % | 7.78 |
| 16 | h1_e50_200<=-1.98 & h1_bbw>=68bp | 96 | 233 750 | +0.777 | 3.31 | +0.275 | 1.98 | 80 % | 5.32 |
| 17 | h4_atrr>=1.10 (1D, id 0 T10) | 96 | 335 619 | +0.546 | 3.25 | +0.142 | 1.31 | 80 % | 2.39 |
| 18 | hour<=2 UTC (1D) | 12 | 114 031 | +0.124 | 4.26 | +0.050 | 3.41 | **93 %** | 7.01 |

**Lecture** : le fait d'ajouter un trigger M5 (ligne 12-14) **réduit** le n et le tC mais
**augmente** le R moyen par trade (jusqu'à +1.79 C / +0.49 post-C) — le trigger sert surtout
à concentrer l'entrée, pas à créer l'edge. La porte HTF (EMA50−EMA200 bas) + l'heure
(≥16/17 UTC) portent la totalité du signal.

**Contrôles négatifs** (à vérifier au funnel) : même porte HTF avec `hour<=8` (Asie) ou en
`D2` short ; `h4_e50_200` HAUT (id 76) ; `h4_atrr` bas. Aucun de ces miroirs n'est positif
dans les deux fenêtres.

---

## 3. Nouveaux ids gCond proposés (89 + 100..123, SEUILS FIXES, à ajouter comme W8)

Comme pour W8 (ids 72..79), les nouveaux ids portent des **seuils physiques fixes** et
**ignorent `thr`** -> les tags gardent `T25/t25` canoniques (`canon_tag(tag)==tag` 24/24).
Template intact ; copie de travail à créer (ex. `AXIS_V5_W11_M2.mq5`) avec, dans `gCond()`,
après le bloc `id==78||79` :

| id | prédicat MQL5 (atr = gAtrS(tf,14,1), c9 = iClose(tf,9)) | rôle |
|---|---|---|
| 89 | `return true;` | porte neutre (règle à 1-2 conditions) |
| 100 | `(B(e50h,1)-B(e200h,1))/atr < -1.978` | e50_200 H1 bas (q20) |
| 101 | `(B(e50h,1)-B(e200h,1))/atr < -1.414` | e50_200 H1 bas (q25) |
| 102 | `(c1-B(e200h,1))/atr < -2.158` | close-EMA200 H1 bas |
| 103 | `(B(e50h,1)-B(e200h,1))/atr < 3.583` | e50_200 H1 borne haute |
| 104 | `(B(e50h,1)-B(e200h,1))/atr < -1.462` | e50_200 H4 bas (q20) |
| 105 | `(c1-B(e50h,1))/atr < -1.073` | close-EMA50 H4 bas |
| 110 | `hour(bar[1] UTC) >= 17` | fin de séance US |
| 111 | `hour(bar[1] UTC) >= 16` | idem (plus large) |
| 112 | `hour(bar[1] UTC) <= 2` | nuit Asie |
| 120 | `atr/mean50(atr) < 0.80` | contraction ATR M5 |
| 121 | `c1 < mean20(close)` | close sous EMA20 M5 |
| 122 | `(h1-max(o1,c1))/(h1-l1) > 0.5845` | grande mèche haute M5 |
| 123 | `(c1-c9)/atr < -1.417` | ret8 M5 bas |

⚠️ **Comme W8** : étendre `SPACE55.look/look2/rev` de `range(0,80)` à `range(0,124)` pour
que le sweep puisse échantillonner ces ids (parse/canon ne les rejettent pas ; avec des seuils
fixes, `canon()` laisse `T25/t25` inchangés donc `canon_tag()` est stable sans autre patch).

---

## 4. Les 24 tags (batch prêt au funnel, 24 uniques, D1 LONG, exits P2.50 Q8.00 TR0)

`F55` : L = H4, l = M30, X = M5 ; `F57` : L = H1 (idem) ; `F59` = expansion ATR H4 + trigger M5.
Tous les seuils sont dans les ids (T25/t25 canoniques).

| # | tag | règle traduite | nC | R C | tC | R post-C | tP | %an |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | `F57_L100_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | H1 e50_200<-1.978 & hour>=17, H96 | 71 349 | 1.327 | 3.70 | 0.267 | 1.18 | 80 % |
| 2 | `F57_L100_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H48` | idem H48 | 71 349 | 0.818 | 3.93 | 0.201 | 1.64 | 87 % |
| 3 | `F57_L101_l111_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | H1 e50_200<-1.414 & hour>=16, H96 | 107 841 | 1.164 | 4.10 | 0.214 | 1.24 | 80 % |
| 4 | `F57_L101_l111_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H48` | idem H48 | 107 841 | 0.728 | 4.52 | 0.125 | 1.34 | 80 % |
| 5 | `F57_L101_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H48` | H1 e50_200<-1.414 & hour>=17, H48 | 89 491 | 0.772 | 4.16 | 0.134 | 1.27 | 80 % |
| 6 | `F57_L100_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X120_P2.50_Q8.00_TR0_H96` | + ATR M5 <0.8xmoy50 | 40 928 | 1.785 | 3.29 | 0.379 | 1.00 | 80 % |
| 7 | `F57_L102_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | H1 close-EMA200<-2.158 & hour>=17, H96 | 91 931 | 1.064 | 3.39 | 0.179 | 0.95 | 87 % |
| 8 | `F57_L102_l111_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | idem hour>=16 | 110 920 | 1.013 | 3.68 | 0.175 | 1.04 | 80 % |
| 9 | `F57_L103_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | H1 e50_200<3.583 & hour>=17, H96 | 275 605 | 0.618 | 3.41 | 0.218 | 2.03 | 80 % |
| 10 | `F57_L100_l89_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H48` | H1 e50_200<-1.978 seul, H48 | 297 217 | 0.397 | 2.94 | 0.131 | 2.10 | 80 % |
| 11 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | H4 e50_200<-1.462 & hour>=17, H96 | 72 009 | 1.221 | 3.30 | 0.363 | 1.79 | 87 % |
| 12 | `F55_L104_l111_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H48` | H4 e50_200<-1.462 & hour>=16, H48 | 86 188 | 0.650 | 3.62 | 0.198 | 2.02 | 80 % |
| 13 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X120_P2.50_Q8.00_TR0_H96` | + ATR M5 <0.8xmoy50 | 43 384 | 1.555 | 2.85 | 0.491 | 1.45 | 80 % |
| 14 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X120_P2.50_Q8.00_TR0_H48` | idem H48 | 43 384 | 0.911 | 3.01 | 0.280 | 1.57 | 80 % |
| 15 | `F55_L105_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | H4 close-EMA50<-1.073 & hour>=17, H96 | 93 478 | 0.906 | 3.11 | 0.150 | 0.82 | 80 % |
| 16 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96` | + close bas 25 % du range 20 (id 8) | 17 040 | 1.296 | 1.78 | 0.414 | 1.05 | - |
| 17 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X121_P2.50_Q8.00_TR0_H96` | + close<EMA20 M5 | 34 794 | 1.286 | 2.47 | 0.455 | 1.59 | 80 % |
| 18 | `F55_L89_l89_T25_t25_R0_V0_S0_D1_A14_O0.50_X122_P2.50_Q8.00_TR0_H12` | mèche haute M5 >=58.5 %, H12 | 153 572 | 0.091 | 3.10 | 0.051 | 2.62 | 93 % |
| 19 | `F55_L89_l89_T25_t25_R0_V0_S0_D1_A14_O0.50_X112_P2.50_Q8.00_TR0_H12` | hour<=2 UTC, H12 | 114 031 | 0.124 | 4.26 | 0.050 | 3.41 | 93 % |
| 20 | `F59_L0_l0_T10_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | H4 ATR ratio>1.10 (id 0 T10), H96 | 335 619 | 0.546 | 3.25 | 0.142 | 1.31 | 80 % |
| 21 | `F59_L0_l0_T10_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48` | H4 ATR ratio>1.10, H48 | 83 912* | 0.264 | 3.31 | 0.077 | 1.50 | - |
| 22 | `F58_L6_l10_T25_t68_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | F58 dip MR long variante L6 (EMA200 H4) | - (famille W6) | | | | | |
| 23 | `F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | F60 switch L3 = mr_long pur (W10), H96 | - (W10) | | | | | |
| 24 | `F55_L89_l89_T25_t25_R0_V0_S0_D1_A14_O0.50_X123_P2.50_Q8.00_TR0_H12` | ret8 M5 <-1.417 (id 123), H12 | 281 940* | 0.079 | 3.65 | 0.027 | 1.93 | 80 % |

`*` nC du sous-échantillon step-4 (les autres lignes sont raffinées step=1). Notes :
- Tags 1-17 = le cœur du scan (même mécanisme HTF-dip + fin de séance, décliné H1/H4,
  hour>=16/17, hold 48/96, + trigger M5 id 8/120/121). Tags 18-21, 24 = meilleurs 1D sélectifs.
  22-23 = traduction directe de la famille MR-long déjà connue (F58/F60) pour contrôle de cohérence.
- **Contrôles internes à passer au funnel** (paires à 1 gène) : tag 1 <-> tag 11 (H1 vs H4),
  tag 1 <-> tag 2 (H96 vs H48), tag 1 <-> tag 7 (e50_200 vs d_e200), tag 11 <-> tag 13 (trigger M5),
  et le miroir `D2` (short) de chaque famille doit donner R<0.

## 5. Limites (à lire avant d'exploiter)

- **Multiplicité** : ~23 k évaluations ; un `tC≈3` est attendu par hasard sur quelques centaines
  de tests. Le fait que **les 17 meilleurs tags soient le MÊME mécanisme** (HTF-dip + hour≥16/17)
  et qu'ils soient positifs en C **et** post-C (80-87 % d'années) est la vraie protection,
  pas le t.
- **`hour>=16/17`** peut être un artefact de calendrier (clôture US, rollover 21h) : le test
  funnel doit vérifier `hour>=17` **sans** la porte HTF et inversement (contrôle croisé).
- **XAUUSD** est dans le pool : contrairement aux tags LONG de W8, les règles HTF-dip + heure
  sont **poolées 5 symboles** ; vérifier par symbole au funnel (XAU peut être neutre/négatif).
- **Forward R ≠ EA** (pas de SL/TP/trail/spread) ; R/dd est calculé sur entrées non
  chevauchantes hold=h, pas sur les exits P2.50/Q8.00 du tag.
- Le step-8 du 2D/3D peut décaler légèrement les t (les valeurs du tableau §2/§4 sont **rafinées
  sur M5 complet step=1**, donc exactes pour les seuils listés).
- Validation croisée : **seule** la fenêtre C vs post-C a été utilisée ; pas de walk-forward
  par année (juste le comptage d'années positives).

## 6. Fichiers produits

- `C:/EAFarm/repo_agent/scripts/idxm2_build.py` — features 59 cols + cibles (1 symbole à la fois)
- `C:/EAFarm/repo_agent/scripts/idxm2_scan1d.py` — scan 1D (tri + cumuls)
- `C:/EAFarm/repo_agent/scripts/idxm2_scan2d3d.py` — paires (gemm) + triples
- `C:/EAFarm/repo_agent/scripts/idxm2_refine.py` — validation M5 complet (C/post-C, années, R/dd)
- `C:/EAFarm/repo_agent/scripts/idxm2_trig.py` — test des triggers M5 (ids 8/1/78/79/…)
- `C:/EAFarm/work_idxm2/feat_<SYM>.npz` (9 symboles construits, 5 utilisés ici)
- `C:/EAFarm/work_idxm2/scan1d_step4.csv`, `pairs_step8.csv`, `triples_step8.csv`,
  `refined.csv`, `triggers.csv`, `conds60.json`, `tags24.json`
