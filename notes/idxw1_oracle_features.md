# W1 — ORACLE FEATURES sur les INDICES (n=1)

Périmètre : **indices seulement**, M5 `C:/EAFarm/duka_m5`, 5 symboles, **2013-2017**
(= la fenêtre **C** du funnel). Aucun run, aucun pod, aucun fichier existant modifié.
Tous les chiffres ci-dessous sortent de deux scripts neufs :

- `scripts/idxw1_oracle_features.py` → `results/idxw1_oracle_features.json`
  (77 features × 8 quantiles × 4 horizons × LONG / BOTH, poolé + par symbole)
- `scripts/idxw1_gcond_scan.py` → `results/idxw1_gcond_scan.json`
  (**prédicats gCond 0..71 existants** évalués tels quels sur M5 / M30 / H1 / H4)

---

## 0. Méthode (à lire avant les chiffres)

**Données.** `time,open,high,low,close,volume`, 5 symboles :

| symbole | barres 2013-2017 | dont barres plates (h==l) supprimées |
|---|---:|---:|
| USA500IDXUSD | 309 866 | 20.6 % (63 715) |
| USATECHIDXUSD | 310 950 | ~20 % |
| DEUIDXEUR | 308 165 | ~20 % |
| FRAIDXEUR | 309 293 | ~20 % |
| XAUUSD | 353 704 (2012-2017) | 0.08 % (280) |

Les barres plates (`high==low==close`, marché fermé, ATR=0) sont **exclues** : c'est ce qui
rend l'ATR exploitable (sans ce filtre, `ATR=0` sur 16 297 barres de USA500 et la division
par ATR explose). Les barres retenues : USA500 246 151, USATECH 245 752, DEU 246 113,
FRA 246 153, XAU 353 424 → **1 337 592 barres**.

**Unité.** `R = (close[t+h] − close[t]) / ATR14_M5[t]`, long. Short = `−R`.
Horizons `h ∈ {12, 48, 96, 288}` barres M5 = 1 h / 4 h / 8 h / 24 h.

**Causalité.** Chaque feature à la barre `t` n'utilise que les données ≤ `t` (donc le close
de `t` = « shift 1 » du template MQL5, l'entrée se fait à ce close). Les features H1/H4 sont
recalculées sur des barres agrégées puis remappées sur M5 en n'utilisant que la **dernière
barre HTF clôturée** (décalage d'un bucket, causal).

**Seuils = quantiles par symbole** (q05, q10, q20, q25, q75, q80, q90, q95 de la feature sur
l'échantillon du symbole, poolés ensuite). C'est un écran, pas une règle : la valeur du
seuil en unité physique est donnée dans la colonne « seuil » pour fixer le `thr`/constante
du gCond. Les quantiles sont calculés sur l'échantillon complet 2013-2017 → léger
look-ahead de seuil (assumé : de toute façon l'EA utilise des seuils fixes).

**Deux statistiques, parce que 2013-2017 est haussier.**
- `E[R]` : espérance brute (long).
- `exces` : `E[R]` **moins la baseline inconditionnelle de la même année** (drift).
  Baseline (long, poolée) :

| h | n | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---:|---:|---:|---:|---:|---:|
| 12 | 1 337 192 | +0.061 | +0.084 | −0.010 | +0.021 | +0.077 |
| 48 | 1 337 012 | +0.214 | +0.250 | −0.050 | +0.084 | +0.312 |
| 96 | 1 336 772 | +0.367 | +0.420 | −0.144 | +0.137 | +0.655 |
| 288 | 1 335 812 | +1.047 | +0.394 | −0.369 | +0.627 | +1.906 |

  **Toute relation « LONG » sur 2013-2017 est gratuite** (drift +0.7 à +1.9 R à 24 h).
  Le seul chiffre qui compte est l'**excès** et sa stabilité par année (colonne `%annees>0`
  = part des années où l'excès est > 0, seuil n ≥ 50/année).
- `t_adj = t_naif / sqrt(h)` : correction **overlap** (fenêtres forward glissantes ;
  sans elle, tous les t sont gonflés d'un facteur ~sqrt(h) = 3.5 / 6.9 / 9.8 / 17).
  `t_ex_adj` = idem sur l'excès. **C'est `|t_adj|` qui classe.**

**Limite de lecture.** 24 relations retenues sur 3 672 testées → multiplicité ; avec
`|t_adj| ≈ 2.5–3.5`, un t ajusté à la Bonferroni (≈ 3.9) n'en laisse passer aucune.
Ce document est un **filtre de génération d'hypothèses**, pas un verdict.

---

## 1. Les 25 meilleures relations feature → forward R

Une ligne par feature (la meilleure des 8 quantiles × 4 horizons × 2 règles).
`q` = seuil en unité physique (valeur du quantile correspondant) ; les 5 dernières
colonnes = excès par année 2013..2017.

| # | feature | règle | seuil | h | n | E[R] | excès | t_adj | t_ex_adj | %années>0 | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `hod` (heure décimale) | LONG low | 2.25 | 12 | 132 378 | +0.2139 | +0.1529 | +6.36 | +4.55 | 100 % | +0.102 | +0.182 | +0.156 | +0.130 | +0.190 |
| 2 | `bbw_rel` (largeur BB20/prix) | LONG low | 0.00143 | 12 | 334 262 | +0.1695 | +0.1092 | +5.75 | +3.70 | 100 % | +0.115 | +0.184 | +0.085 | +0.035 | +0.040 |
| 3 | `hour_cos` | LONG high | 0.866 | 12 | 250 656 | +0.1527 | +0.0931 | +5.68 | +3.47 | 100 % | +0.062 | +0.105 | +0.079 | +0.158 | +0.103 |
| 4 | `hour` | LONG low | 4 | 12 | 219 461 | +0.1809 | +0.1240 | +5.53 | +3.79 | 60 % | +0.086 | +0.228 | +0.128 | −0.074 | −0.036 |
| 5 | `h4_e50_200` (EMA50−EMA200 H4, en ATR) | LONG low | −3.259 | 12 | 267 345 | +0.1272 | +0.0866 | +5.27 | +3.59 | 100 % | +0.086 | +0.127 | +0.056 | +0.054 | +0.156 |
| 6 | `h4_dE200` | LONG low | −4.809 | 12 | 267 282 | +0.1154 | +0.0754 | +4.81 | +3.14 | 100 % | +0.107 | +0.095 | +0.009 | +0.081 | +0.162 |
| 7 | `dhh100` (distance au plus haut 100) | LONG high | 9.219 | 12 | 267 297 | +0.1372 | +0.0876 | +4.73 | +3.02 | 80 % | +0.149 | +0.138 | +0.086 | +0.071 | −0.061 |
| 8 | `d_ema50` | LONG low | −1.414 | 12 | 334 273 | +0.0889 | +0.0413 | +4.67 | +2.17 | 100 % | +0.040 | +0.047 | +0.051 | +0.057 | +0.005 |
| 9 | `h1_dE200` | LONG low | −3.938 | 12 | 334 245 | +0.1149 | +0.0708 | +4.65 | +2.86 | 100 % | +0.099 | +0.084 | +0.047 | +0.073 | +0.046 |
| 10 | `h1_e50_200` | LONG low | −3.358 | 12 | 267 389 | +0.1375 | +0.0942 | +4.59 | +3.15 | 100 % | +0.115 | +0.112 | +0.069 | +0.086 | +0.090 |
| 11 | `dhh200` | LONG high | 13.01 | 12 | 334 018 | +0.1210 | +0.0711 | +4.58 | +2.69 | 60 % | +0.140 | +0.145 | +0.046 | −0.001 | −0.057 |
| 12 | `d_ema200` | LONG low | −3.345 | 12 | 334 269 | +0.0958 | +0.0484 | +4.52 | +2.28 | 80 % | +0.090 | +0.059 | +0.041 | +0.063 | −0.026 |
| 13 | `d_ema20` | LONG low | −0.8084 | 12 | 334 275 | +0.0859 | +0.0379 | +4.45 | +1.97 | 100 % | +0.020 | +0.053 | +0.056 | +0.041 | +0.012 |
| 14 | `dll200` | LONG high | 13.22 | 12 | 334 054 | +0.1293 | +0.0777 | +4.41 | +2.65 | 80 % | −0.009 | +0.197 | +0.052 | +0.035 | +0.046 |
| 15 | `e20_50` (M5) | LONG low | −1.414 | 12 | 133 711 | +0.1260 | +0.0778 | +4.41 | +2.72 | 80 % | +0.099 | +0.138 | +0.123 | +0.028 | −0.036 |
| 16 | `h4_did` (+DI−DI H4) | LONG low | −12.43 | 12 | 334 161 | +0.1067 | +0.0593 | +4.36 | +2.42 | 100 % | +0.096 | +0.071 | +0.063 | +0.020 | +0.039 |
| 17 | `dll10` | LONG low | 0.7676 | 12 | 334 273 | +0.1090 | +0.0610 | +4.35 | +2.44 | 100 % | +0.040 | +0.129 | +0.051 | +0.032 | +0.031 |
| 18 | `atr_ratio50` | LONG low | 0.7964 | 12 | 334 216 | +0.1174 | +0.0664 | +4.21 | +2.38 | 100 % | +0.068 | +0.098 | +0.035 | +0.065 | +0.049 |
| 19 | `cp` (close dans la bougie) | LONG low | 0.2129 | 12 | 334 292 | +0.0935 | +0.0443 | +4.17 | +1.98 | 100 % | +0.057 | +0.076 | +0.049 | +0.013 | +0.007 |
| 20 | `e50_200` (M5) | LONG low | −2.895 | 12 | 267 406 | +0.1038 | +0.0563 | +4.17 | +2.26 | 80 % | +0.125 | +0.077 | +0.050 | +0.051 | −0.051 |
| 21 | `h4_dE50` | LONG low | −1.82 | 12 | 334 150 | +0.1020 | +0.0573 | +4.16 | +2.34 | 100 % | +0.064 | +0.081 | +0.037 | +0.050 | +0.051 |
| 22 | `rsi14` (M5) | LONG low | 42.6 | 12 | 334 270 | +0.0789 | +0.0314 | +4.13 | +1.65 | 100 % | +0.009 | +0.050 | +0.046 | +0.036 | +0.007 |
| 23 | `ret96_atr` | LONG low | −4.481 | 12 | 334 148 | +0.0832 | +0.0358 | +4.12 | +1.77 | 80 % | +0.117 | +0.016 | +0.017 | +0.061 | −0.031 |
| 24 | `h4_atrr` (ATR14/ATR50 H4) | LONG high | 1.075 | 48 | 332 371 | +0.3345 | +0.1700 | +4.08 | +2.07 | 80 % | +0.351 | −0.075 | +0.195 | +0.270 | +0.272 |
| 25 | `lw` (mèche basse / range) | LONG low | 0.06803 | 12 | 334 170 | +0.1031 | +0.0507 | +4.01 | +1.97 | 80 % | +0.044 | +0.102 | +0.051 | +0.019 | −0.003 |

**Les 25 lignes disent UNE seule chose** : à l'échelle **h=12 (1 h)** et en LONG sur les
4 indices, **l'achat de repli est le seul signal** — `c` sous les EMA (M5/H1/H4), RSI bas,
clôture dans le bas de la bougie (cp≈0), mèche basse, sous le plus haut 100/200 barres,
faible largeur de BB, faible position dans le range. Les 4 symboles indices portent la
relation (voir `per_sym` dans le JSON) : ex. `bbw_rel` low → DEU +0.320 (t 3.8),
FRA +0.190 (t 4.2), USA500 +0.062, USATECH +0.075, **XAU −0.037 (t 0.3) = nul sur l'or**.
Autrement dit : **le « buy the dip » d'indice est un effet 1 h, pas un effet 24 h**, et il
ne survit pas sur XAUUSD. Les lignes 12–25 sont des variantes corrélées de la même chose
(`d_ema50 ≈ h4_e50_200 ≈ e50_200 ≈ h4_dE200`) — un seul mécanisme.

**À h=48/96/288, la nappe de mean-reversion disparaît** et il reste une seule famille
robuste, `h4_atrr` **haut** (ligne 24) : expansion d'ATR H4 → LONG, +0.17 R (h=48),
+0.26 R (h=96), 80–100 % des années positives. Idem `atr_ratio50` haut (non montré).
Le reste du top h=96 est la même queue de mean-reversion (`h4_e50_200` low, `h4_dE200` low,
`e200_slope` low) avec des excès +0.4 à +0.7 R mais un t_adj ≤ 2.6 et **2013 qui porte
tout** (h4_e50_200 : 2013 +0.85, 2015 +1.74, 2016 +0.77, 2017 +3.78 — croissant = drift).

**Ce qui est NÉGATIF pour le LONG (donc candidat SHORT, cf. §3)** :
- `atr_ratio50` **haut** sur M5 (id 0) → voir §3, c'est le trigger dominant du funnel.
- `h4_e50_200` **haut** (régime H4 haussier), `d_ema20/50/200` haut, `pos20/50` haut,
  `dhh*` bas (= collé au plus haut), `dll*` bas, `cp` haut, `ret*` haut.
- `hour` 6–20 et `hour_cos` bas (voir §4) : la séance US/Europe en heures UTC est
  **négative en excès** alors que 0–5 UTC est positive.

---

## 2. Table de correspondance feature → gCond id (existant ou à coder)

| feature calculée ici | gCond id existant (0..71) | tf dans le template | verdict de l'oracle |
|---|---|---|---|
| `atr_ratio50` haut | **0** (thr) | H4 ✅ / M30 ❌ / H1 ❌ / M5 ❌ | **H4 positif (h=48/96), M5 & M30 négatifs** |
| `atr_ratio50` bas | **1** (thr) | H4 ❌ / M30 ✅ / M5 ✅ | **M5 +0.060 (t 3.11), M30 +0.099 (t 2.53)** |
| `volr20` haut / bas | **2** / **3** (thr) | M30/M5 | id 2 négatif (−0.13 à h48) ; id 3 ≈ 0 (+0.02, t 1.54) |
| `rsi14` | **4/38** (&lt;35/&lt;30), **5/39** (&gt;65/&gt;70) | M5/M30/H1/H4 | ≈ 0 (id 38 M5 −0.03, id 39 M5 −0.05) — RSI seul ne porte rien |
| `adx14` | **6** (&gt;25) / **7** (&lt;20) | M30/H4 | ≈ 0 (id 7 M5 +0.023 t 1.17, pos 100 %) |
| `pos20` | **8** (&lt;0.25) / **9** (&gt;0.75) | M5/M30 | inclus dans la nappe MR (noyé par `pos20` haut = négatif) |
| `d_ema200` | **10** (&lt;EMA200−1ATR) / **11** (&gt;+1ATR) | H4 ✅, H1 ✅, M30 ✅ | **id 10 H4 +0.194 (t 1.81, h48) ; id 11 H4 −0.148 (t −2.44)** |
| pullback EMA20/EMA50 | **12..15** | H4 | **id 15 (bear pullback) H4 +0.441 (t 1.73, h48)** ; id 12 négatif |
| stop-hunt / 3-bar gap / bougie / breakout / mèches | **16..33, 50..53** | M5/M30 | tous ≈ 0 ; id 27 (bougie baissière H4) **−0.555 (t −2.26)** ; id 34 (engulfing H4) −0.508 h96 |
| `pos20` filtré `EMA50>EMA200` | **20** / **21** | H4 | **id 20 NÉGATIF : −0.224 (h48), −0.443 (h96), pos 20 %/0 %** |
| `bbpos` (croisement bande 2σ) | **54** / **55** | M5/M30 | ≈ 0 (id 54 M5 +0.014 h12 ; id 55 M5 −0.025) |
| z-score HMA/ALMA | **56..63** | M5 | **non scannés ici** (implémentation HMA/ALMA non faite) — cf. `idx_mr_sweep` (positifs pleine fenêtre sur USA500/USATECH) |
| `rng_atr` (`h−l` vs ATR) | **64** haut / **65** bas | M30 ✅, H4 ❌ | **id 65_t50 M30 +0.113 (t 3.05, pos 100 %) ; id 64 M30 NÉGATIF −0.051 à −0.135** |
| `pos50` | **66** (&lt;0.10) / **67** (&gt;0.90) | M5/M30/H4 | id 66 H4 +0.105 (t 1.82 h12) / +0.497 (h48, pos 100 %) ; id 67 ≈ 0 |
| `day_pos` | **68** (&lt;0.15) / **69** (&gt;0.85) | M5 ✅, M30 ✅ | **id 69 M5 +0.161 (h48) / +0.266 (h96, pos 100 %) ; id 68 M5 −0.125 (h48) / −0.320 (h96)** |
| `pos72` (box 6h) | **70** (&lt;0.20) / **71** (&gt;0.80) | H4 ✅, M30 | **id 70 H4 +0.086 (t 2.32 h12) / +0.357 (t 1.96 h48) / +0.499 (h96), pos 100 %** |
| (`pos20` bas =) `dhh100/200` haut | — (proxy le plus proche : **66**) | — | `dhh100` high q80 = +0.088 (t 3.02, h12) |
| `bbw_rel` bas | **à coder** (nouvel id) | M5 | +0.109 (t 3.70, h12), 4/4 indices, 0 sur XAU |
| `h4_e50_200` bas (régime H4 baissier) | **à coder** (proxy : id 15 = pullback baissier) | H4 | +0.087 (t 3.59, h12) ; jusqu'à +0.73 à h96 ; id 15 déjà existant capte une partie |
| `h4_atrr` haut (= id 0 sur H4) | **0** (thr) — déjà là | H4 | voir ligne 1 du tableau |
| `h4_did` bas (+DI−DI H4) | **à coder** (proxy : id 6/7 ADX) | H4 | +0.059 (t 2.42, h12) |
| `hod` / `hour` (sessions) | **InpSess 0..16 — déjà là** | — | voir §4 |

### Nouveaux gCond à coder (3 seulement, le reste est déjà couvert)

1. **id 72/73 — largeur BB (id 72) / large (id 73)** :
   `sd20 = std20(close)`, `bbw = 4*sd20/close` ; `id72: bbw < 0.00143` (q25) ;
   `id73: bbw > 0.0028`. (`bbpos` existe déjà via 54/55 mais **pas** la largeur.)
   Priorité **haute** : c'est la 2ᵉ relation du tableau 1, présente sur les 4 indices.
2. **id 74/75 — pente de régime H4 (EMA50−EMA200 normalée par ATR H4)** :
   `id74: (ema50−ema200)/atr < −3.26` (q20, régime baissier) ;
   `id75: > +3.0`. Priorité **moyenne** : déjà approximé par id 15 (bear pullback).
3. **id 76 — `dhh100` (distance au plus haut 100 barres, en ATR) > 9.2** (« loin du plus
   haut »). Priorité **faible** : id 66 (`pos50 < 0.10`) est le même mécanisme.

Non implémentés dans le scan (`idxw1_gcond_scan.py`) : **42/43** (fractales),
**46/47/48/49** (box 6h), **56..63** (Z-HMA/ALMA), **36/37** (range le plus étroit).
Le 70/71 a été évalué par un proxy (`pos72` glissant) et non par le bloc 21600 s exact.
Seuls ids **16..35, 40/41, 44/45, 50/55, 64..71** sont réellement scannés (ceux du §3).

---

## 3. Les 25 meilleurs prédicats gCond **existants** (long, n ≥ 1 000)

Classement par `|t_ex_adj|` (excès / baseline, corrigé overlap). `t_ex_adj` signé :
**négatif = à inverser (SHORT)**. Colonnes par année = **excès**.

| # | tf | id | h | n | E[R] | excès | t_ex_adj | %années>0 | 2013 | 2014 | 2015 | 2016 | 2017 | par symbole (excès, t) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | M5 | `id0_t10` | 12 | 437 326 | −0.0103 | −0.0594 | −3.94 | 0 % | −0.114 | −0.103 | −0.011 | −0.030 | −0.018 | USA500 −0.015; USATECH −0.027; DEU −0.040; FRA −0.089 (t−2.4); XAU −0.093 (t−3.6) |
| 2 | M30 | `id0_t10` | 12 | 392 257 | +0.0020 | −0.0478 | −3.52 | 20 % | −0.049 | −0.141 | −0.022 | +0.049 | −0.013 | USA500 +0.002; DEU −0.104 (t−3.2); FRA −0.057; XAU −0.051 |
| 3 | M5 | `id0_t20` | 12 | 322 807 | −0.0107 | −0.0602 | −3.47 | 0 % | −0.138 | −0.099 | −0.010 | −0.030 | −0.001 | 5/5 négatif (FRA −0.100 t−2.3; XAU −0.067 t−2.2) |
| 4 | M30 | `id64_t10` | 12 | 411 343 | +0.0005 | −0.0482 | −3.36 | 0 % | −0.061 | −0.112 | −0.019 | −0.011 | −0.007 | 5/5 négatif (FRA −0.074 t−2.2; XAU −0.061) |
| 5 | M30 | `id64_t20` | 12 | 338 095 | −0.0023 | −0.0515 | −3.27 | 20 % | −0.084 | −0.108 | −0.017 | +0.001 | −0.015 | 5/5 négatif |
| 6 | M5 | `id0_t30` | 12 | 237 199 | −0.0137 | −0.0639 | −3.18 | 20 % | −0.151 | −0.114 | −0.002 | −0.040 | +0.020 | 5/5 négatif |
| 7 | **M5** | **`id1_t10`** | 12 | 565 708 | +0.1089 | **+0.0597** | **+3.11** | **100 %** | +0.102 | +0.089 | +0.009 | +0.042 | +0.047 | USA500 +0.048; USATECH +0.049; DEU +0.135 (t2.2); FRA +0.093 (t2.2); XAU +0.001 |
| 8 | **M30** | **`id65_t50`** | 12 | 244 243 | +0.1666 | **+0.1134** | **+3.05** | **100 %** | +0.101 | +0.223 | +0.039 | +0.071 | +0.015 | USA500 +0.047; USATECH +0.045; DEU +0.320 (t2.6); FRA +0.223 (t2.9); XAU −0.022 |
| 9 | M30 | `id64_t30` | 12 | 278 967 | −0.0019 | −0.0516 | −3.03 | 20 % | −0.085 | −0.112 | −0.021 | +0.002 | −0.002 | 5/5 négatif |
| 10 | H1 | `id45` | 12 | 74 667 | −0.0433 | −0.0909 | −2.78 | 20 % | +0.028 | −0.128 | −0.167 | −0.105 | −0.056 | 5/5 négatif (XAU −0.154) |
| 11 | **H4** | **`id0_t20`** | 96 | 161 395 | +0.9916 | **+0.7134** | **+2.70** | **100 %** | +1.013 | +0.673 | +0.654 | +0.191 | +1.247 | USA500 +1.176 (t2.3); USATECH +1.337 (t2.4); DEU +1.133 (t1.6); FRA +0.629 (t0.9); **XAU −0.935 (t−1.9)** |
| 12 | M5 | `id1_t20` | 12 | 363 358 | +0.1217 | +0.0710 | +2.68 | 100 % | +0.076 | +0.109 | +0.026 | +0.064 | +0.058 | USA500 +0.074; USATECH +0.049; DEU +0.158 (t1.8); FRA +0.090; XAU +0.015 |
| 13 | H1 | `id64_t10` | 12 | 417 905 | +0.0136 | −0.0352 | −2.67 | 20 % | −0.003 | −0.120 | +0.024 | −0.015 | −0.032 | DEU −0.050; XAU −0.062 (t−2.3) |
| 14 | H4 | `id11` | 12 | 760 325 | +0.0166 | −0.0358 | −2.66 | 0 % | −0.019 | −0.056 | −0.039 | −0.058 | −0.009 | 5/5 négatif (FRA −0.072 t−2.3; XAU −0.056) |
| 15 | M30 | `id65_t30` | 12 | 494 629 | +0.1074 | +0.0574 | +2.58 | 100 % | +0.073 | +0.131 | +0.028 | +0.011 | +0.002 | DEU +0.178 (t2.5); FRA +0.113 (t2.2) |
| 16 | H1 | `id65_t50` | 12 | 267 457 | +0.1471 | +0.0942 | +2.54 | 80 % | +0.029 | +0.241 | +0.030 | +0.055 | −0.023 | DEU +0.335 (t2.7); FRA +0.130 |
| 17 | M30 | `id1_t20` | 12 | 248 053 | +0.1523 | +0.0987 | +2.53 | 80 % | +0.004 | +0.260 | +0.002 | −0.018 | +0.057 | USA500 +0.092; DEU +0.428 (t3.1); FRA +0.186 (t2.1); **XAU −0.124 (t−2.5)** |
| 18 | M30 | `id65_t20` | 12 | 619 605 | +0.0961 | +0.0468 | +2.49 | 100 % | +0.075 | +0.104 | +0.014 | +0.011 | +0.006 | DEU +0.143 (t2.4); FRA +0.081; XAU −0.029 |
| 19 | M5 | `id0_t50` | 12 | 128 385 | −0.0159 | −0.0682 | −2.46 | 40 % | −0.158 | −0.139 | +0.043 | −0.029 | +0.007 | 5/5 négatif |
| 20 | H1 | `id64_t20` | 12 | 349 939 | +0.0145 | −0.0348 | −2.45 | 40 % | +0.007 | −0.109 | +0.023 | −0.042 | −0.025 | 5/5 négatif |
| 21 | M30 | `id64_t50` | 12 | 190 989 | +0.0012 | −0.0492 | −2.45 | 40 % | −0.083 | −0.104 | −0.042 | +0.012 | +0.019 | 5/5 négatif |
| 22 | **H4** | **`id0_t30`** | 96 | 78 512 | +1.1271 | **+0.8602** | **+2.42** | 80 % | −0.105 | +1.939 | +0.459 | +0.121 | +0.925 | USA500 +0.795; USATECH +1.499 (t2.1); DEU +1.481; FRA +1.401; **XAU −1.134** |
| 23 | H1 | `id10` | 12 | 443 431 | +0.0929 | +0.0483 | +2.39 | 100 % | +0.062 | +0.053 | +0.048 | +0.050 | +0.020 | USA500 +0.107 (t2.3); USATECH +0.116 (t2.7); DEU +0.151 (t2.0); FRA +0.071; XAU −0.068 (t−2.7) |
| 24 | **H4** | **`id0_t10`** | 48 | 327 713 | +0.3664 | +0.2026 | +2.35 | 100 % | +0.329 | +0.072 | +0.198 | +0.203 | +0.307 | USA500 +0.330 (t1.8); USATECH +0.241; DEU +0.606 (t2.5); FRA +0.202; XAU −0.286 (t−1.9) |
| 25 | H1 | `id2_t10` | 12 | 327 061 | +0.0074 | −0.0360 | −2.35 | 20 % | −0.077 | −0.127 | +0.016 | −0.012 | −0.003 | XAU −0.073 (t−3.0) |

**Les 6 résultats actionnables de ce tableau** (tous sur ids **existants**, zéro code) :

| id | tf | thr | h | excès | t_ex_adj | %années | symboles |
|---|---|---|---:|---:|---:|---:|---|
| **0** | **H4** | 20 (ou 30) | 96 | **+0.713** (+0.860) | **+2.70** | 100 % (80 %) | USA500, USATECH, DEU, FRA — **pas XAU** |
| **0** | **H4** | 10 | 48 | +0.203 | +2.35 | 100 % | USA500, USATECH, DEU, FRA |
| **1** / **65** | **M5** / **M30** | 10 / 50 | 12 | +0.060 / +0.113 | +3.11 / +3.05 | 100 % | 4 indices (XAU ≈ 0) |
| **65** | **M30** | 50 | 48 | +0.351 | +1.86 | 100 % | 4 indices |
| **10** | **H4** / **H1** | — | 48 / 12 | +0.194 / +0.048 | +1.81 / +2.39 | 100 % | 4 indices (XAU négatif) |
| **70** | **H4** | — | 12/48/96 | +0.086 / +0.357 / +0.499 | +2.32 / +1.96 / +1.44 | 100 % | USA500 +0.843, USATECH +0.753, DEU +1.014, FRA +0.901 (XAU −0.365) |
| **69** | **M5** | — | 48 / 96 | +0.161 / +0.266 | +1.32 / +1.07 | 80/100 % | USATECH +0.284, DEU +0.716, XAU +0.064 (FRA −0.243) |

### 3.1 Le point le plus important : `rev = 0` (M5 id 0) est NÉGATIF

`idx_breakthrough.md` §1.5 note que **~99 % du pool indices est sur `rev=0`**
(= id 0 sur M5 = expansion d'ATR M5). C'est, dans ce scan, la relation **la plus
négativement significative de tout le lot** :

| id | tf | h | n | excès | t_ex_adj | %années>0 |
|---|---|---:|---:|---:|---:|---:|
| 0 (thr 10) | M5 | 12 | 437 326 | **−0.059** | **−3.94** | **0 %** |
| 0 (thr 10) | M5 | 48 | 437 291 | −0.148 | −2.51 | 20 % |
| 0 (thr 10) | M5 | 96 | 437 154 | −0.284 | −2.18 | 0 % |
| 0 (thr 20) | M5 | 12 | 322 807 | −0.060 | −3.47 | 0 % |
| 0 (thr 30) | M5 | 12 | 237 199 | −0.064 | −3.18 | 20 % |

5 symboles sur 5 négatifs, 5 années sur 5 négatives, ~437 000 occurrences. **Le trigger
par défaut du funnel indice pointe dans le mauvais sens pour les longs.** Deux lectures
possibles, toutes deux testables sans code : `rev=1` (contraction d'ATR M5, +0.060/+0.071
avec t 3.11/2.68, 100 % des années) ou `rev=0` **avec `D2` (short)** (+0.059 à h12,
+0.148 à h48, +0.284 à h96, en miroir). Attention : ce n'est PAS un argument pour `D2`
en général — le `D2` catastrophique du funnel (`look=26`, bougie H4 haussière + short)
n'est pas testé ici et reste un autre mécanisme.

Et symétriquement, **M30 id 64 (range M30 > (1+thr/100)·ATR, « barre large ») est négatif**
(−0.048 à −0.052, t −3.0..−3.4, 5/5 symboles, 0–20 % des années), alors que **id 65
(barre étroite) est positif** (+0.047..+0.113, t 2.5..3.05, 100 %). Le couple 64/65 est
l'axe le plus propre du lot : **barre M30 étroite → LONG ; barre M30 large → SHORT**.

---

## 4. Heure / session / jour de la semaine (LONG, excès vs baseline)

Sessions = fenêtres exactes de `SessionOk()` (`S1 = h 7-16`, `S2 = 13-21`, `S3 = 0-8`,
`S14 = h≥16 || h<2`, `S16 = h≠21`…). **Hypothèse de départ** : l'horodatage des CSV est
l'heure « serveur » du testeur. Vérifié sur le trou de week-end XAUUSD (dernière barre
vendredi 21:55, reprise dimanche 22:00 = heures or UTC) → les CSV sont en **UTC**, donc
si le compte MT5 est en GMT+2/+3 les fenêtres `SessionOk` sont décalées de 2–3 h.
**À contrôler sur un run avant d'exploiter `S`.**

| h | S0 | S14 (h≥16\|h<2) | S3 (0-8) | S1 (7-16) | S10 (6-14) | S15 (6-21) | S2 (13-21) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 12 | E[R] +0.048 | +0.075 (t_ex +1.54) | **+0.109 (t_ex +2.18)** | **−0.001 (t_ex −3.25)** | **−0.003 (t_ex −2.79)** | +0.022 (t_ex −2.03) | +0.042 (t_ex −0.27) |
| 48 | +0.165 | **+0.280 (t_ex +1.57)** | +0.228 | +0.065 | +0.016 (t_ex −1.80) | +0.098 | +0.171 |
| 96 | +0.290 | **+0.462 (t_ex +1.18)** | +0.213 | +0.194 | +0.139 (t_ex −0.88) | +0.241 | +0.350 |

Détail par heure (excès, h=12) : **h00 +0.124, h01 +0.108, h04 +0.259, h05 +0.501**
(ces deux dernières = ~35 000 barres seulement, dominées par XAUUSD), **h17 +0.081**,
et négatif sur h03 −0.100, h07 −0.109, h08 −0.085, h12 −0.077, h15 −0.060, h21 −0.100.
→ **S14 (fin US + nuit asiatique) est la seule session positive de façon stable**, S1 et
S10 (les fenêtres « Londres ») sont **négatives**. C'est cohérent avec le §1.4 de
`idx_breakthrough.md` (S2 = pire session indice ; ne pas hériter S2 du cadre FX).
DOW : rien d'exploitable (d0=dimanche −0.167 mais n=8 681 ; d5=vendredi +0.034 (t 1.24) ;
d4=jeudi −0.039 (t −1.59)).

---

## 5. Les 24 tags F55 à tester (12 bases + 12 variantes à 1 gène)

**Format** : `F55_L{look}_l{look2}_T{thr}_t{thr2}_R0_V0_S{sess}_D{dir}_A14_O0.50_X{rev}_P2.50_Q8.00_TR0_H{hold}`.
`look` = H4, `look2` = M30, `rev` = M5 (mapping du template, §`f55_conditions.md`).
**Validation** : les 24 passent `parse_tag()` **et** `canon_tag(tag) == tag` (canon stable,
24/24) **et** tous les gènes appartiennent à `SPACE55` d'`evolve_gen_72.py`
(vérifié par script, 24/24, 24 tags uniques).

Exits **figés** : `P2.50_Q8.00_TR0` (déjà réfutés à tuner), `A14`, `V0`, `R0`, `O0.50`.
`thr`/`thr2` = 25 quand l'id ne les lit pas (valeur canonique imposée par `canon()`).

### Groupe 1 — H4 `id 0` (expansion ATR H4, la meilleure relation h=48/96) × trigger M5 `id 1`

| # | tag | rôle | symboles |
|---|---|---|---|
| 1 | `F55_L0_l65_T30_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | **base** : H4 ATR-exp t30 + M30 barre étroite + M5 ATR-contraction, long, 24 h | USA500, USATECH, DEU, FRA |
| 2 | `F55_L0_l65_T30_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | variante de #1 : **H96→H48** (teste l'horizon ; H4 id0 marque aussi à h48 +0.297) | idem |
| 3 | `F55_L0_l1_T30_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | **base** : idem mais M30 `id1` t20 (ATR M30 contracté) au lieu de `l65` | idem |
| 4 | `F55_L0_l1_T30_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | variante de #3 : **H96→H48** | idem |

### Groupe 2 — H4 `id 10` / `id 70` / `id 15` (portes H4 de repli), trigger M5 `id 1`

| # | tag | rôle | symboles |
|---|---|---|---|
| 5 | `F55_L10_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | **base** : H4 `close<EMA200−1ATR` (id10, +0.194 h48) + M30 barre étroite + M5 contraction | USA500, USATECH, DEU, FRA |
| 6 | `F55_L10_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48` | variante de #5 : **X1→X0** (trigger ATR-exp M5, attendu négatif → mesure l'écart) | idem |
| 7 | `F55_L70_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | **base** : H4 `box6h pos<0.20` (id70, +0.357 h48, 100 % des années) | idem |
| 8 | `F55_L70_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | variante de #7 : **l65_t50 → l1_t20** (trigger M30) | idem |
| 9 | `F55_L15_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | **base** : H4 `id15` bear pullback EMA50 (+0.441 h48, t 1.73 ; USATECH +1.95) | USA500, USATECH, DEU |
| 10 | `F55_L15_l65_T25_t50_R0_V0_S0_D2_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | variante de #9 : **D1→D2** (contre-épreuve de direction) | idem |

### Groupe 3 — le sens du trigger (le point de §3.1) et la position intraday

| # | tag | rôle | symboles |
|---|---|---|---|
| 11 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48` | **base** : M5 `id69` (clôture dans le haut du range du jour, +0.266 h96 / +0.161 h48) | USA500, USATECH, DEU, XAU |
| 12 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X68_P2.50_Q8.00_TR0_H48` | variante de #11 : **X69→X68** (bas du range du jour = −0.320 h96, le mauvais côté) | idem |
| 23 | `F55_L15_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | **base** : H4 `id15` + M30 `id1` (les deux portes « contraction ») | USA500, USATECH, DEU |
| 24 | `F55_L15_l1_T25_t20_R0_V0_S0_D2_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | variante de #23 : **D1→D2** | idem |
| 13 | `F55_L0_l64_T25_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | **base** : M30 `id64` (barre large, **négatif** en long : −0.135 h48) → contrôle négatif | 5 symboles |
| 14 | `F55_L0_l64_T25_t20_R0_V0_S0_D2_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | variante de #13 : **D1→D2** (attend +0.135, t 2.16, miroir exact) | 5 symboles |

### Groupe 4 — `X0` (le trigger par défaut du funnel) en SHORT et en S14

| # | tag | rôle | symboles |
|---|---|---|---|
| 15 | `F55_L0_l65_T30_t50_R0_V0_S0_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | **base SHORT** : rev=0 (ATR-exp M5) + D2 = miroir du −0.284 h96 (5/5 symboles) | XAU (t 2.7), FRA, DEU, USATECH, USA500 |
| 16 | `F55_L0_l65_T30_t50_R0_V0_S0_D2_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | variante de #15 : **X0→X1** (contraction M5 en short = attendu négatif) | idem |
| 17 | `F55_L0_l65_T30_t50_R0_V0_S14_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | **base session** : copie de #1 avec **S0→S14** (seule session positive : +1.57 t_ex h48) | USA500, USATECH, DEU, FRA |
| 18 | `F55_L0_l65_T30_t50_R0_V0_S14_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | variante de #17 : **X1→X0** | idem |

### Groupe 5 — horizons longs (H288) et seuils

| # | tag | rôle | symboles |
|---|---|---|---|
| 19 | `F55_L10_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H288` | **base** : H4 id10 + M5 id1 sur 24 h | USA500, USATECH, DEU, FRA |
| 20 | `F55_L15_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H288` | variante de #19 : **L10→L15** (bear pullback H4 à h288 : +0.59) | idem |
| 21 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | **base** : seuil H4 `thr=20` (le plus fort à h96, t_ex 2.70) | USA500, USATECH, DEU, FRA |
| 22 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H288` | variante de #21 : **H96→H288** | idem |

### Paires (contrôle) et règle de décision

- **Paires à 1 gène** : (#1,#2) hold ; (#3,#4) hold ; (#5,#6) rev ; (#7,#8) look2 ;
  (#9,#10) dir ; (#11,#12) rev ; (#13,#14) dir ; (#15,#16) rev ; (#17,#18) rev ;
  (#19,#20) look ; (#21,#22) hold ; (#23,#24) dir.
- **À figer avant le run** : garder un tag si, **sur les DEUX fenêtres**
  (C = 2012.03–2018.01 **et** SEL+B = 2019.01–2026.09), `R > 0` avec `t ≥ 1.5` dans les
  deux et `n ≥ 150` par fenêtre ; classer sur `R/dd` ; score sur `R` (jamais `net_R`).
  Le contrôle interne est la paire : pour chaque paire, `R(dir opposé)` doit être < 0 —
  sinon le gène testé n'est pas celui qu'on croit.
- **XAUUSD** : exclu de tous les tags LONG indices (excès systématiquement négatif sur
  id 0/10/15/70 : −0.94, −0.26, −0.09, −0.37). Réservé aux tags SHORT `X0` (#15/#16).

---

## 6. Ce que ce travail ne dit pas

1. **Ce n'est pas un backtest.** E[R] forward ≠ R réalisé par l'EA : pas de SL/TP/trail,
   pas de spread, pas de `hold` (on mesure `close[t+h] − close[t]`, pas la sortie du
   template). Un excès de +0.10 R à h=12 ne survit pas forcément à `P2.50`/`Q8.00`/`H48`.
2. **Fenêtre C seulement (2013-2017)**, qui est justement le « mur C ». La stabilité
   inter-annuelle est le seul garde-fou disponible ici ; rien ne garantit la tenue en
   2019-2026 (le « mur B » est un retournement de signe, cf. `idx_breakthrough.md` §1.4).
3. **Multiplicité** : 3 672 relations feature × 988 prédicats id, poolés sur 1.34 M barres.
   Un `|t_adj|` de 2–3 n'est pas significatif après Bonferroni (≈ 3.9–4.2). Les seuls
   chiffres qui tiennent cette barre sont **id 0 M5 (négatif, |t| 3.2–3.9)**, **id 1 M5
   (t 3.11)**, **id 65 M30 t50 (t 3.05)** et **id 64 M30 (négatif, |t| 3.0–3.4)**.
4. **Quantiles de seuil** calculés sur l'échantillon complet (léger look-ahead de seuil) ;
   les valeurs physiques sont fournies pour coder les seuils fixes.
5. **Non scannés** : ids 42/43, 46/47, 36/37, 56..63 ; 70/71 évalués par un proxy
   `pos72` glissant (pas le bloc 21600 s exact) ; XAUUSD n'a pas été traité comme un
   indice (comportement à part : négatif sur presque toutes les portes de repli indice).
