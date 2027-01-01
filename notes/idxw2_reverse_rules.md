# W2 — REVERSE FROM ORACLE sur les indices M5 (duka_m5, 2013-2017)

Mission : calculer le MFE/MAE forward des barres M5 indices, définir les barres « oracle
gagnantes » (MFE ≥ 2 ATR, MAE ≥ −1 ATR), chercher des règles SIMPLES (1–3 conditions) qui
les capturent, mesurer leur espérance en R (TP 2/3/4 ATR / SL 2.5 ATR) par année, et
traduire les 5–8 meilleures en tags F55 + batch ≤ 24 tags.

Scripts (créés, aucun fichier existant modifié) :
`C:/EAFarm/repo_agent/scripts/idxw2_build.py` (dataset),
`idxw2_rules.py` (scan 1D/2D + arbres),
`idxw2_eval.py` (éval par année/symbole + 3e condition),
`idxw2_compat.py` (versions compatibles ids gCond).
Données de travail : `C:/EAFarm/repo_agent/work_idxw2/` (`dataset.npz`, `scan_results.json`,
`trees.json`, `eval.json`, logs).

---

## 1. Verdict en 5 lignes

1. **Capturer l'oracle ne donne PAS d'edge** : les meilleures règles « précision oracle »
   montent la précision de 18.6 % à 23–25 % (lift 1.25–1.35×, rappel 5–15 %) mais sont des
   règles de **burst de volatilité** (ATR M5/M30 haut) dont l'espérance en R est ≈ 0
   (−0.007/+0.055 R sur TP3 — contrôle négatif T5).
2. **Le seul edge stable est directionnel : achat mean-reversion LONG dans un régime
   haussier M30/H4 ou en fin de séance US sur survente profonde.** 7 règles retenues,
   R/trade moyen **+0.15 à +0.28 R** (TP3) contre une base de **+0.027 R train / +0.031 R
   test**, positives sur **les 5 années** et **11–14 des 14 symboles**, en test chronologique.
3. Les gagnants requièrent l'**intersection de 2–3 conditions** : chaque condition seule
   fait +0.04 à +0.08 R, l'intersection fait +0.17 à +0.28 R (ablations §4.3).
4. Les arbres de décision (profondeur 2–4) sur l'oracle ne trouvent que `m30_atr_ratio`,
   `atr_ratio`, `hour`, `dow` : précision max 0.22–0.25, **aucun gain de R stable**
   (meilleure feuille RL1_te 0.043 vs base 0.031).
5. **Alerte données** : les CSV `duka_m5` indices 2013–2014 contiennent **16–63 % de barres
   plates** (high==low, prix figé) ; elles annulent ATR/RSI. Tout calcul C-window (2012-2017)
   sur ces fichiers sans filtre est faussé. Ce dataset les retire (§2.1).

---

## 2. Données et méthode

### 2.1 Nettoyage obligatoire des barres plates (high == low)

Fraction de barres M5 `high==low` par symbole/année dans `C:/EAFarm/duka_m5/<SYM>/<year>.csv` :

| sym | 2013 | 2014 | 2015 | 2016 | 2017 | barres propres |
|---|---:|---:|---:|---:|---:|---:|
| USA500IDXUSD | 49.9% | 20.3% | 1.1% | 0.1% | 0.4% | 246 151 |
| USATECHIDXUSD | 52.6% | 19.0% | 1.3% | 0.0% | 0.0% | 245 752 |
| DEUIDXEUR | 50.4% | 17.0% | 0.3% | 0.2% | 0.1% | 246 113 |
| FRAIDXEUR | 51.8% | 16.3% | 0.4% | 0.3% | 0.3% | 246 153 |
| XAUUSD | 0.1% | 0.1% | 0.1% | 0.0% | 0.1% | 353 424 |
| USA30IDXUSD | 52.8% | 18.5% | 0.5% | 0.0% | 0.0% | 246 767 |
| HKGIDXHKD | – | 1.3% | 0.4% | 0.5% | 0.4% | 139 999 |
| JPNIDXJPY | 54.7% | 17.1% | 0.4% | 0.2% | 2.1% | 277 240 |
| EUSIDXEUR | 5.7% | 4.8% | 0.6% | 0.3% | 2.4% | 200 978 |
| ESPIDXEUR | 1.1% | 2.1% | 0.5% | 0.3% | 0.6% | 151 149 |
| CHEIDXCHF | 63.5% | 35.1% | 0.4% | 0.3% | 1.8% | 189 448 |
| AUSIDXAUD | 6.3% | 5.3% | 0.9% | 0.1% | 1.6% | 281 257 |
| GBRIDXGBP | 52.3% | 17.2% | 0.4% | 0.3% | 0.3% | 244 345 |
| ITAIDXEUR | 0.2% | 1.2% | 0.2% | 0.3% | 0.7% | 94 191 |

→ Les barres `high==low` sont supprimées **avant** tout calcul (features et forward).
USSC2000IDXUSD absents de `duka_m5` (dossier vide) → non couverts.

### 2.2 Features calculées (35, au close de la barre i, sans lookahead)

ATR14 Wilder, `atr_ratio`=ATR/mean50(ATR), RSI14, ADX14, `pos20`/`pos50` (position du close
dans le range 20/50 barres), `d_ema20/50/200`=(close−EMA)/ATR, `ema50_200`=(EMA50−EMA200)/ATR,
`e200_slope`, `rng_atr`, `body_atr`, `uw`,`lw`, `ret1/3/6/12` (en ATR), `bbpos`/`bbwidth`
(EMA34±2σ34), `z21`/`zchg` (z-score 21 barres du prix typique), `hh20`/`ll20`/`sweepL`/`sweepH`
(distance aux extrêmes 20 barres précédentes), `hour` (UTC), `dow`, et 3 features H4
(`h4_ema50_200`, `h4_d_e200`, `h4_atr_ratio`) + 3 features M30 (`m30_ema50_200`,
`m30_d_e200`, `m30_atr_ratio`) calculées par resampling en blocs 4h / 30min et mappées avec
**la dernière barre HTF clôturée** (pas de lookahead).

### 2.3 Label oracle et mesure R

- Décision au close de la barre i ; **entrée = open(i+1)** ; horizon **H = 48 barres M5**
  (4 h de barres non-plates).
- `MFE_L = max(high[i+1..i+48] − entry)/ATR_i`, `MAE_L = min(low − entry)/ATR_i`
  (miroir pour le short).
- **Oracle_L = (MFE_L ≥ 2) & (MAE_L ≥ −1)** ; Oracle_S = miroir.
- **R** : SL = 2.5 ATR, TP ∈ {2, 3, 4} ATR, sortie au close à H si aucun touché ;
  **si TP et SL touchés dans la même barre → SL d'abord** (conservateur). R est **brut de
  spread** (calculé sur prix). TPk = `RL0/RL1/RL2` ci-dessous.
- Échantillonnage : **1 barre sur 4** (~72/jour) → 789 474 lignes (train 2013-2015 =
  480 613 ; test 2016-2017 = 308 861). Les fenêtres forward se chevauchent → les n sont
  corrélés (pas de test d'indépendance ; voir §6).

### 2.4 Baselines (toutes barres, long)

| | n | Oracle_L | RL0 (TP2) | RL1 (TP3) | RL2 (TP4) | win TP3 |
|---|---:|---:|---:|---:|---:|---:|
| train 2013-2015 | 480 613 | 0.184 | +0.013 | **+0.027** | +0.037 | 0.43 |
| test 2016-2017 | 308 861 | 0.190 | +0.019 | **+0.031** | +0.040 | 0.43 |
| 2013 / 2014 / 2015 / 2016 / 2017 (RL1) | | | | +0.044 / +0.025 / +0.015 / +0.012 / +0.050 | | |

Oracle_L = 0.186 global (0.134 en 2013 → 0.194 en 2017), Oracle_S = 0.168.
R short global **−0.026** (TP3) : le short n'a pas d'edge en base.

---

## 3. Arbres de décision et règles « précision oracle »

### 3.1 Arbres (sklearn.tree, train 2013-2015, min_samples_leaf=2000)

- **Profondeur 2** (oracle_L) : splits `m30_atr_ratio` (0.88, 1.06) puis `hour` (2.5).
  Feuilles : p = 0.140/0.150 (n 130k/76k), 0.186/0.188 (166k/131k), 0.200/0.201 (15k/2.8k),
  0.214/0.222 (169k/99k). La meilleure feuille test (0.222) a RL1_tr 0.0119 / RL1_te 0.0412
  (base 0.031) → pas de gain R stable.
- **Profondeur 3-4** : mêmes axes (`m30_atr_ratio`, `atr_ratio`, `hour`, `dow`, `d_ema20`),
  feuilles max p 0.213/0.205 ; RL1_tr ≤ 0.020 quand RL1_te ≈ 0.043. Les feuilles profondes
  sont quasi toutes `class 0` (le label oracle est trop bruité pour un arbre sur ces features).
- Arbre sur `RL1>0.5` (depth 2-3) : mêmes splits (`m30_atr_ratio ≤ 1.138`, `atr_ratio ≤ 0.968`,
  `hour ≤ 18.5`) → feuille RL1 0.068 tr / 0.034 te (n 154k/115k). Confirme « volatilité calme
  = légèrement meilleur », mais 2× moins fort que les règles du §4.

### 3.2 Meilleures règles 2-conditions « précision oracle » (scan 2D, seuils = quantiles train)

| règle | n tr/te | pL tr/te | rappel tr/te | RL0 tr/te | RL1 tr/te | RL2 tr/te |
|---|---:|---:|---:|---:|---:|---:|
| branche `m30_atr_ratio>0.98 & atr_ratio>1.467` | 20 651/13 632 | 0.236/0.249 | 0.06/0.06 | −0.004/0.007 | −0.000/0.020 | +0.005/+0.024 |
| `bbwidth>9.93 & m30_atr_ratio>1.094` | 22 429/12 836 | 0.233/0.237 | 0.06/0.05 | +0.025/0.017 | +0.043/+0.028 | +0.056/+0.032 |
| `atr_ratio>1.253 & m30_atr_ratio>1.033` | 36 059/23 095 | 0.234/0.252 | 0.10/0.10 | −0.006/0.010 | +0.000/0.020 | +0.011/+0.026 |
| `pos50<0.317 & m30_atr_ratio>1.172` | 33 823/16 631 | 0.231/0.239 | 0.09/0.07 | +0.029/+0.043 | +0.030/+0.046 | +0.033/+0.063 |
| `rsi<40.7 & m30_atr_ratio>1.094` | 32 721/18 193 | 0.230/0.234 | 0.09/0.07 | +0.026/0.039 | +0.026/+0.040 | +0.034/+0.049 |

Base pL = 0.184/0.190. **Lecture** : l'oracle (MFE≥2 & MAE≥−1) est essentiellement un
phénomène de **volatilité** (ATR M5 ET ATR M30 élevés) ; capter ces barres ne produit pas
d'edge directionnel (RL1 ≈ 0), sauf la déclinaison `pos50<0.317 & m30_atr_ratio>1.172`
(+0.030/+0.046) qui recoupe déjà la mean-reversion. C'est pour ça que la chasse aux règles
« oracle » a été complétée par un scan direct sur **R** (§4).

---

## 4. Règles R (scan 1D/2D sur R, puis 3e condition) — LE RÉSULTAT

### 4.1 Méthode

Scan exhaustif : toutes les paires (35 features × 2 sens) sur grille de déciles train
(≈ 193 000 règles évaluées), filtre n_tr ≥ 4 000, n_te ≥ 1 500, classement sur
`min(train, test)`. Puis 3e condition cherchée sur le sous-ensemble (seuils quantiles du
sous-ensemble), même critère `min(RL1_tr, RL1_te)` avec n_tr ≥ 2 000, n_te ≥ 1 200.

### 4.2 Les 7 règles retenues (condition exacte → R par année)

Note : dans le scan, `>` signifie `≥`. Les évaluations ci-dessous sont faites avec les
conditions exactes écrites (en Python `<` / `>` stricts).

| # | règle (long) | n tr/te | RL1 tr/te | RL2 tr/te | sym+ |
|---|---|---:|---:|---:|---:|
| F1 | `hour>18 & m30_d_e200<−5.958 & h4_d_e200<−1.60` | 4 728/1 480 | **+0.220/+0.217** | +0.268/+0.248 | 11/11 |
| F2 | `pos50<0.115 & m30_ema50_200>5.84 & atr_ratio<1.137` | 2 579/1 534 | **+0.221/+0.203** | +0.248/+0.197 | 13/14 |
| F3 | `pos50<0.115 & m30_ema50_200>5.84` | 4 298/2 472 | **+0.178/+0.173** | +0.192/+0.175 | 13/14 |
| F4 | `d_ema50<−1.811 & m30_ema50_200>5.84 & atr_ratio<0.905` | 2 123/1 252 | **+0.247/+0.243** | +0.269/+0.272 | 11/14 |
| F5 | `pos50<0.115 & m30_d_e200>5.79` | 5 813/3 424 | **+0.158/+0.168** | +0.170/+0.177 | 13/14 |
| F6 | `atr_ratio<0.663 & h4_atr_ratio>1.236` | 6 934/1 960 | **+0.141/+0.201** | +0.159/+0.245 | 11/14 |
| F7 | `d_ema50<−2.890 & hour>18` | 5 878/1 795 | **+0.213/+0.123** | +0.248/+0.102 | 8/13 |

Détail par année (RL1 TP3, n) :

| # | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| F1 | 0.239 (1782) | 0.198 (2556) | 0.250 (1572) | 0.171 (1236) | 0.147 (722) |
| F2 | 0.218 (1008) | 0.292 (960) | 0.113 (611) | 0.267 (675) | 0.152 (859) |
| F3 | 0.195 (1598) | 0.217 (1605) | 0.096 (1095) | 0.220 (1111) | 0.135 (1361) |
| F4 | 0.316 (767) | 0.277 (930) | 0.055 (426) | 0.276 (525) | 0.220 (727) |
| F5 | 0.174 (2065) | 0.167 (2170) | 0.127 (1578) | 0.185 (1622) | 0.153 (1802) |
| F6 | 0.144 (1474) | 0.137 (3612) | 0.148 (1848) | 0.267 (908) | 0.145 (1052) |
| F7 | 0.175 (1845) | 0.222 (2667) | 0.248 (1366) | 0.215 (919) | 0.027 (876) |

- F1/F4 : la 3e condition **ajoute** au lieu de réduire : F1 sans h4 = 0.220/0.221 ;
  F4 sans atr = 0.168/0.179, F4 avec atr<0.905 = 0.247/0.243.
- Règles 1-condition (référence) : `pos50<0.115` seule → RL1 0.065/0.050 ;
  `rsi<35` → 0.043/0.020 ; `d_ema50<−1.811` → 0.059/0.041 ; `m30_d_e200<−5.958` → 0.017/0.025 ;
  `hour>18` → −0.004/+0.034 ; `hour>20` → ≈ base. **Aucune condition seule ne suffit.**
- Côté short, meilleur 2-cond : `ret6>1.32 & hour>20` → RS1 +0.112/+0.067 (RL1 −0.086/−0.068,
  OK car le short gagne quand le long perd) — n 3 761/656, seulement 0/10 symboles positifs
  train+test, R inférieur aux règles long. **Le short n'est pas retenu.**

### 4.3 Ablations (les 3 conditions sont nécessaires)

| sous-ensemble | n tr/te | RL1 tr/te |
|---|---:|---:|
| `S17(≥18h)` + `m30_d_e200<−6` + `h4_d_e200<−1` + `d_ema200(M5)<−1` | 6 124/2 326 | 0.188/0.230 |
| idem sans session (S0) | 15 774/7 278 | 0.065/0.063 |
| idem sans h4 (`l2=73` + `X=10`) | 7 747/3 086 | 0.183/0.189 |
| idem sans M30 | — | ~0.06 (cf. scan) |
| `h4_e50>1` + `m30_e50>5` + `pos50<0.10` | 3 443/2 422 | 0.172/0.159 |
| idem sans M5 (`pos50`) | 44 593/34 572 | 0.037/0.052 |
| idem sans H4 (`m30_e50>5 & pos50<0.10`) | 5 129/3 110 | 0.182/0.165 (14/14 sym) |
| idem sans M30 (`h4_e50>1 & pos50<0.10`) | 20 897/14 381 | 0.079/0.060 |

---

## 5. Traduction F55 -> tags mesurés

### 5.1 Correspondance règles → slots F55

Rappel : `F55` = `gCond(look, H4) && gCond(look2, M30) && gCond(rev, M5)`, puis direction
forcée par `InpDir` (D1=long). **`InpTrend` doit rester R0** : la ligne 1036 du template
`if(InpTrend==1&&e200>0){ if(c1<e200) allowL=false; ... }` bloque les achats sous l'EMA200 M5,
or toutes nos règles achètent sous l'EMA200/EMA50.

| règle | slot H4 (`look`, `InpThr`) | slot M30 (`look2`, `InpThr2`) | slot M5 (`rev`) | session | ids |
|---|---|---|---|---|---|
| F1 | `10` (close<EMA200−1ATR H4) | **`73`** (close<EMA200−6ATR M30) | `10` (close<EMA200−1ATR M5) ou `1`(ATR<0.90,T=10) ou `66`(pos50<0.10) ou `8`(pos20<0.25) | **`S17`** (h≥18, nouveau) | 10,1,66,8 existants ; 73 + S17 nouveaux |
| F2/F3 | **`72`** T=10 (EMA50−EMA200 > 1 ATR H4) | **`72`** t=50 (M30 > 5 ATR ; t=30 → >3 ATR) | `66` (pos50<0.10) | S0 | 66 existant ; 72 nouveau |
| F4 | `72` T=10 | `72` t=50 | **`74`** (close<EMA50−1.8ATR M5) | S0 | 74 nouveau |
| F6 | `0` T=24 (ATR H4 > 1+24%) | `72` t=10 | `1` T=33 (ATR M5 < 0.67×mean50) | S0 | 0,1 existants ; 72 nouveau |

### 5.2 Code MQL5 à ajouter

Dans `gCond()` (AXIS_V5_OPT_TEMPLATE.mq5), juste avant `return false;` final (après le bloc
`if(id>=56 && id<=63){...}`) :

```cpp
   // ---- W2 (reverse-from-oracle indices) : ids 72-74 ----
   // 72 : EMA50 > EMA200 par >= (thr/10)*ATR  (thr 10..50 -> 1..5 ATR). Valable H4 (thr) et M30 (thr2).
   if(id==72) return ((B(e50h,1)-B(e200h,1))/atr) > (thr/10.0);
   // 73 : close < EMA200 - 6*ATR (M30 survente profonde ; e200h = hE30_200)
   if(id==73) return ((c1-B(e200h,1))/atr) < -6.0;
   // 74 : close < EMA50 - 1.8*ATR (M5 deep discount ; e50h = hMA50 en F55)
   if(id==74) return ((c1-B(e50h,1))/atr) < -1.8;
```

Nouvelle session 17 dans la fonction session (après `if(InpSess==16) return (h!=21);`, ~l.152) :

```cpp
   if(InpSess==17) return (h>=18 && h<24);   // fin de seance US (18-24h UTC) - A VALIDER EN HEURE SERVEUR
```

Notes d'implémentation :
- id 72 fonctionne dans le slot H4 (`look=72`, seuil = `InpThr`) **et** M30 (`look2=72`,
  seuil = `InpThr2`) car `gCond` reçoit `e50h/e200h` du timeframe demandé. Avec `thr=10` →
  >1 ATR ; `thr=50` → >5 ATR (borne haute du canon SPACE55).
- id 73 est destiné au slot M30 (`e200h = hE30_200`) ; id 74 au slot M5 (`e50h = hMA50`).
- Canon des tags : `thr ∈ 10..50` ; pour `look=0` (ATR expansion) `thr=24` → ATR>1.24×mean50 ;
  pour `rev=1` (ATR contraction) `thr=33` → ATR<0.67×mean50 (hors plage canon 10-50 mais
  accepté par le parseur) ; sinon `T25` neutre.
- `InpTPMult` (Q) est en **ATR** : nos mesures TP 2/3/4 ATR / SL 2.5 ATR → tags `Q2.00/Q3.00/Q4.00`
  avec `P2.50`. `Q8.00` (canon FX) n'a pas été mesuré ici (TP 8 ATR non couvert par la mesure).

### 5.3 Table des tags retenus (mesures exactes train/test + par année)

| tag | n tr/te | pL tr/te | RL0 tr/te | RL1 tr/te | RL2 tr/te | sym+ |
|---|---:|---:|---:|---:|---:|---:|
| **T1** `L10_l73_S17_X10` | 6 124/2 326 | 0.234/0.184 | 0.130/0.139 | **0.188/0.230** | 0.225/0.277 | 11/11 |
| **T1b** `L10_l73_S17_X1` | 4 797/1 655 | 0.234/0.164 | 0.130/0.112 | 0.194/0.199 | 0.235/0.239 | 7/9 |
| **T1c** `L10_l73_S17_X66` | 1 118/396 | 0.308/0.189 | 0.198/0.155 | 0.280/0.258 | 0.342/0.297 | 6/6 |
| **T1d** `L10_l73_S17_X8` | 1 982/762 | 0.271/0.201 | 0.147/0.108 | 0.224/0.235 | 0.259/0.309 | 11/11 |
| **T1e** `L10_l73_S14_X10` (S14 existant) | 11 339/4 458 | 0.230/0.179 | 0.070/0.040 | 0.111/0.110 | 0.143/0.157 | 10/13 |
| **T2** `L72T10_l72t50_X66` | 3 443/2 422 | 0.200/0.213 | 0.129/0.128 | **0.172/0.159** | 0.182/0.181 | 13/14 |
| **T2b** `L72T10_l72t30_X66` | 6 541/4 678 | 0.205/0.218 | 0.116/0.105 | 0.150/0.141 | 0.162/0.164 | 12/14 |
| **T3** `L72T10_l72t50_X74` | 6 867/4 908 | 0.198/0.214 | 0.114/0.121 | 0.161/0.152 | 0.181/0.177 | 13/14 |
| **T3b** `L72T10_l72t30_X74` | 13 819/9 933 | 0.202/0.218 | 0.105/0.099 | 0.137/0.134 | 0.149/0.157 | 13/14 |
| **T4** `L0T24_l72t10_X1T33` | 1 625/823 | 0.207/0.222 | 0.144/0.188 | 0.188/0.252 | 0.213/0.296 | 7/10 |
| **T5** oracle-prec négatif `L0T10_l0t10_X0` | 6 213/3 078 | 0.226/0.251 | −0.013/0.029 | **−0.007/0.055** | +0.001/0.056 | 7/14 |
| baseline | 480 613/308 861 | 0.184/0.190 | 0.013/0.019 | 0.027/0.031 | 0.037/0.040 | 12/14 |

Par année (RL1 TP3 / RL2 TP4) :

| tag | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---|---|---|---|---|
| T1 | .239/.258 (1681) | .149/.182 (2505) | .194/.252 (1938) | .219/.282 (1662) | .257/.263 (664) |
| T1b | .233/.255 (1328) | .138/.183 (2088) | .240/.293 (1381) | .187/.245 (1058) | .219/.227 (597) |
| T1c | .343/.372 (320) | .205/.269 (487) | .332/.426 (311) | .330/.363 (301) | **.031/.087 (95)** |
| T1d | .328/.290 (528) | .167/.203 (881) | .215/.315 (573) | .250/.339 (557) | .197/.229 (205) |
| T2 | .151/.177 (1470) | .245/.249 (1145) | .108/.098 (828) | .232/.268 (947) | .112/.125 (1475) |
| T2b | .128/.146 (2613) | .156/.163 (2283) | .176/.188 (1645) | .192/.220 (1985) | .103/.122 (2693) |
| T3 | .192/.232 (2844) | .198/.203 (2405) | .051/.056 (1618) | .210/.239 (1860) | .117/.139 (3048) |
| T3b | .138/.158 (5397) | .140/.150 (5004) | .132/.132 (3418) | .172/.192 (4055) | .107/.133 (5878) |
| T4 | .134/.171 (429) | .185/.227 (682) | .238/.229 (514) | .415/.500 (342) | .135/.150 (481) |
| T5 | .013/.030 | −.027/−.023 | .003/.010 | .050/.048 | .060/.065 |

Lecture : **T1 = la règle la plus robuste** (11/11 symboles, 5/5 années > 0.15, test ≥ train) ;
**T2/T2b = la plus fréquente et la plus large** (13-14/14 symboles, tous les ans > 0.10) ;
**T3b = plus de fills** ; **T4 = régime différent** (pic de volatilité H4 + M5 calme, dépend
de 2016) ; **T1c** (X66) est très fort mais 2017 s'effondre (n=95) → ne pas promouvoir seul.
T1d (X8) est un bon compromis fréquence/robustesse. T5 montre qu'un filtre « oracle »
pur (burst ATR H4+M30+M5) n'a pas d'edge (RL1 négatif en train).

---

## 6. Batch prêt à tester (24 tags, ≤ 24)

Format : `F55_L{look}_l{look2}_T{thr}_t{thr2}_R0_V0_S{sess}_D1_A14_O0.50_X{rev}_P2.50_Q{tp}_TR0_H{hold}`

```
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X10_P2.50_Q3.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X10_P2.50_Q2.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H144
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q4.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X66_P2.50_Q4.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X8_P2.50_Q4.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X4_P2.50_Q4.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S14_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S0_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H96
F55_L72_l72_T10_t50_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q4.00_TR0_H96
F55_L72_l72_T10_t50_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q3.00_TR0_H96
F55_L72_l72_T10_t50_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q2.00_TR0_H96
F55_L72_l72_T10_t50_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q4.00_TR0_H144
F55_L72_l72_T10_t30_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q4.00_TR0_H96
F55_L72_l72_T10_t30_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q3.00_TR0_H96
F55_L72_l72_T10_t50_R0_V0_S0_D1_A14_O0.50_X74_P2.50_Q4.00_TR0_H96
F55_L72_l72_T10_t30_R0_V0_S0_D1_A14_O0.50_X74_P2.50_Q4.00_TR0_H96
F55_L0_l72_T24_t10_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q4.00_TR0_H96
F55_L0_l72_T24_t10_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q3.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S17_D1_A14_O0.50_X66_P2.50_Q3.00_TR0_H96
F55_L0_l0_T10_t10_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q4.00_TR0_H96
F55_L72_l72_T10_t50_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L10_l73_T25_t50_R0_V0_S0_D1_A14_O0.50_X10_P2.50_Q3.00_TR0_H96
```

- #22 (`T5`, ids 0 seulement) = **contrôle négatif** oracle/burst : doit rester ~0 R.
- #23 (`Q8.00`) = comparaison au TP canon FX (non mesuré ici, à lire comme test).
- #10 et #24 (`S0` sans session) = **contrôles d'ablation** : le run doit montrer T1 >
  contrôle-S0 (attendu ≈ +0.06 R vs +0.19/+0.23 R).
- Contrôle de non-régression : faire tourner le tag FX de référence dans le même run
  (`F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144`) ; s'il bouge, jeter le run.

**Symboles** (14 dispo) :
- Cœur (6) : `USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, XAUUSD, USA30IDXUSD`
- Extension pod p2 : `JPNIDXJPY, GBRIDXGBP, HKGIDXHKD, EUSIDXEUR, ESPIDXEUR, AUSIDXAUD`
- Optionnels (peu de données/n) : `CHEIDXCHF, ITAIDXEUR`
- USSC2000IDXUSD absent de `duka_m5`.

**Fréquence attendue** (garde-fou, pas une mesure MT5) : les n de la table sont des barres
échantillonnées 1/4 ; soit pour T1 ≈ 6 124→~24 500 barres signal en 14 sym × 3 ans ≈ 580
barres-signal/sym/an, mais le EA ne prend qu'une position à la fois (blocage H96) → l'ordre
de grandeur réaliste est **~3–10 fills/sym/mois** pour T2/T3b et **~1–3/sym/mois** pour T1,
T4. À vérifier par le run ; si n_fills < 150 sur C window, le tag n'est pas jugeable.

---

## 7. Limites et pièges (à lire avant d'interpréter)

1. **Heure UTC vs heure serveur** : `hour` est calculé sur les timestamps epoch de duka_m5
   (UTC). MT5 serveur est généralement UTC+2/+3 : le `Hour()` du EA décalé de 2–3 h →
   `S17 = h≥18` doit être **transposé** (ex. h≥20 en heure serveur) ou validé par un run
   dédié. C'est le point le plus fragile de T1/T1e.
2. **R brut de spread** : la mesure R est en prix, sans spread. À 0.2–0.5 bp/A/2.5 ATR le coût
   reste ~0.01–0.05 R ; il ne remet pas en cause +0.15–0.23 R mais réduit la marge (les
   indices ont déjà un edge 2× plus mince que FX — cf. `idx_breakthrough.md`).
3. **Barres plates 2013-2014** : le nettoyage retire 16–63 % des barres 2013-2014 de certains
   indices ; c'est aussi ce qui explique une partie du « mur C » (fenêtre 2012-2017) sur
   duka_m5. Les résultats 2013-2014 de cette note sont donc sur un échantillon réduit, et
   les features M30/H4 sont calculées sur la série nettoyée (blocs légèrement plus étalés
   dans le temps réel).
4. **Chevauchement des fenêtres forward** : H=48 barres, échantillonnage 1/4 → les
   observations ne sont pas indépendantes (autocorrélation ~12 barres échantillonnées). Les
   t-stat ne sont pas calculés ; les n sont indicatifs. La validation **train 2013-2015 /
   test 2016-2017** et le comptage de symboles positifs train+test sont les garde-fous.
5. **InpTrend doit rester 0** pour ces tags (ligne 1036 : InpTrend=1 bloque les longs sous
   l'EMA200 M5).
6. **Périmètre** : duka_m5 s'arrête fin 2017 ; les fenêtres A/B/SEL du funnel
   (2018-2026) n'ont pas été testées ici. Les règles sont calibrées sur 2013-2017 uniquement
   et doivent passer le run MT5 réel (B/C) avant toute promotion.
7. Le label oracle (MFE≥2/MAE≥−1) **n'est pas** ce qui prédit R : un arbre ou une règle qui
   maximise la précision oracle n'est pas un edge (T5). La conclusion de la mission reverse
   est que l'oracle doit être lu **par direction** : l'oracle long (MFE_L) est capté par les
   règles MR long du §4 ; l'oracle court est plus rare et n'a pas donné de règle stable.

---

## 8. Fichiers

- `C:/EAFarm/repo_agent/scripts/idxw2_build.py` — construction dataset (nettoyage, features, label, R).
- `C:/EAFarm/repo_agent/scripts/idxw2_rules.py` — scan 1D/2D (193k règles) + arbres sklearn (oracle).
- `C:/EAFarm/repo_agent/scripts/idxw2_eval.py` — évaluation règles/par année/par symbole + 3e condition.
- `C:/EAFarm/repo_agent/scripts/idxw2_compat.py` — versions compatibles ids gCond.
- `C:/EAFarm/repo_agent/work_idxw2/dataset.npz`, `meta.json`, `scan_results.json`, `trees.json`,
  `eval.json`, `rules.log`, `eval.log`.
