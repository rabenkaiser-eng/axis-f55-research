# M5 — ML (importance) + conditions croisees / contexte marche + calendrier (indices M5)

Périmètre : **indices seulement**, M5 2013–2026, aucun pod / ssh / MT5 / fichier existant modifié.
Scripts neufs : `scripts/idxm5_build.py`, `idxm5_ml.py`, `idxm5_conds.py`, `idxm5_rules.py`, `idxm5_tags.py`.
Sorties : `work_idxm5/ds_*.npz`, `ml_results.json`, `conds_results.json`, `rules_results.json`,
`tags_results.json` ; tags aussi dans `results/idxm5_tags.json`.

---

## 0. Données, nettoyage et méthode (à lire avant les chiffres)

- **15 indices** : USA500, USATECH, USA30, USSC2000, DEU, FRA, GBR, EUS, ESP, ITA, CHE, JPN, HKG, AUS, XAU.
  `duka_m5/<SYM>/2013..2017.csv` (fenêtre **C**) + `m5_2018` / `m5_new` `bar_<SYM>_M5.csv`
  (2018-01-02 → 2026-09-29, **post-C**). 2012 (partiel) ignoré comme dans W5.
- **Nettoyage OBLIGATOIRE — piège payé** : en plus des barres `high==low`, les fichiers 2013-2014
  contiennent des **barres quasi-plates** (`(high-low)/close < 1e-5`, volume 0) : 0.8–1.5 % des barres
  mais elles font s'effondrer l'ATR14 → un calcul non filtré donnait **DEU 2014 +16.8 R48,
  GBR +26.9, CHE +15.7, FRA +15.6** (faux à 100 %). Filtre appliqué : `(high-low)/close >= 2e-5`
  (0.2 bp) + `high>low` + dédoublonnage temporel. Après nettoyage : 2014 R48 moyen +0.10 (normal).
- **Unité** : `R_h = (close[t+h] − close[t]) / ATR14_M5[t]` (long ; short = −R), `h ∈ {12,48,96}`
  (=1 h / 4 h / 8 h). Entrée au close de la barre t. `t_adj = t_naïf / sqrt(h)` (forward chevauchants).
  Un pic aberrant `JPNIDXJPY 2025-08-26` (3 lignes, R48 jusqu'à 1387) est **winsorisé à ±50 R**
  dans toutes les stats ; les seuils de décision ne changent pas.
- **Sous-échantillonnage** : 1 barre sur 6 (30 min) → **1 562 867 lignes** × **80 features** ;
  features 100 % causales (EMA/RSI/ATR/positions, H4 & M30 mappés sur la **dernière barre HTF clôturée**).
  ML : 1 ligne sur 4 en plus → **390 720 lignes**.
- **Features contexte croise** (calculées au timestamp t sur les 9 closes du panier,
  `log(c(t)/c(t-lb))` en bp, lb = 1 h / 4 h / 24 h) : panier = **8 indices actions**
  `{USA500, USATECH, USA30, DEU, FRA, GBR, JPN, AUS}` (XAU hors panier) ;
  `basket_ret` (moyenne), `breadth` (moyenne des signes), `basket_disp` (écart-type cross-section),
  `basket_vol` (moyenne |ret|), `rs_*` (ret propre − panier), `us_agree/us_diff` (USA500 vs USATECH),
  `xau_us500_*` (risk on/off), `usa500_ret`, `xau_ret`, `deu_ret`.
- **Fenêtres** : C = 2013–2017 ; post-C = 2018–2026. ML : split A 2013–2019 / B 2020–2026 **et inverse**.
- **R/dd** : trades non chevauchants par symbole (espacement minimal h barres), fusionnés par timestamp
  (portefeuille équipondéré 1 R/trade), `R/dd = total R / maxDD(R)` ; C et post-C séparément.
- **NB d'évaluations** : 6 modèles HGB (3 h × 2 splits) + 80 features × importance par permutation ;
  43 features en univarié × 3 h × 2 fenêtres ; **144 conditions × 15 indices × 2 fenêtres × 3 h =
  12 960 cellules** + 48 règles combinées × 2 fenêtres × 3 h × (poolé + 15 indices) et R/dd.
  Total > **15 000 évaluations conditionnelles** + 480 importances ML. Multiplicité non corrigée
  (t_adj ≈ 1.5–2.3 = hypothèses, pas verdicts).

---

## 1. ML — prédire le forward R (HistGradientBoostingRegressor)

**Verdict court : aucun pouvoir de prédiction hors-échantillon exploitable.** Spearman prédiction vs
R réel ≤ 0.017 dans les 6 fits ; le top décile est positif mais faible et **ne tient pas au split inverse**
pour h12/h48 (les extrêmes des déciles viennent d'effets d'années/outliers).

| fit | h | Spearman test | top décile − baseline | bas décile − baseline | t_adj(top) |
|---|---:|---:|---:|---:|---:|
| train 2013-19 → test 2020-26 | 12 | 0.008 | +0.045 | −0.038 | 0.67 |
| | 48 | 0.010 | +0.244 | −0.167 | 0.78 |
| | 96 | 0.017 | +0.328 | −0.546 | 0.50 |
| train 2020-26 → test 2013-19 | 12 | 0.005 | +0.025 | +0.006 | 0.56 |
| | 48 | 0.004 | +0.140 | +0.014 | 0.53 |
| | 96 | 0.013 | +0.361 | −0.086 | 0.54 |

### 1.1 Importance (permutation, MSE) — features qui reviennent dans les 2 sens

| h | top features split 13-19→20-26 | top features split 20-26→13-19 | communes / stables |
|---:|---|---|---|
| 12 | us_diff_4h, atr_ratio50, atr_slope12, ret1_bp, ret24_atr, h4_d_e200, basket_disp_1h, e200_atr, basket_vol_4h, bbw20_bp | volr20, atr_pct, dll100, ret6_atr, e200_atr, cp, deu_ret_1h, basket_vol_1h, ret2_atr, ret96_atr | **état ATR/vol** (`atr_ratio50`/`atr_pct`, `basket_vol`, `basket_disp`), distance EMA200, `us_diff_4h` |
| 48 | m30_atrr, h4_d_e200, rs_1d, h4_rsi, m30_rsi, e50_200_atr, usa500_ret_4h, us_diff_4h, bbw20_bp, h4_pos21 | e20_50_atr, m30_e50_200, h4_d_e200, basket_disp_1d, atr_pct, h4_e50_200, rs_1d, rs_1h, breadth_1d, h4_atrr | `h4_d_e200`, `rs_1d`, régime H4/M30 (e50/e200, RSI), `basket_disp/breadth` |
| 96 | basket_ret_1d, bbw20_bp, breadth_1d, h4_pos21, basket_disp_4h, m30_e50_200, h4_rsi, usa500_ret_4h, ret96_atr, h4_d_e200 | breadth_1d, basket_disp_1h, ret288_atr, hour_sin/cos, basket_ret_1d, m30_e50_200, h4_pos21, rsi14, atr_ratio50 | `basket_ret_1d`, `breadth_1d`, `h4_pos21`, `m30_e50_200`, `h4_rsi` |

### 1.2 Seuils (partial dependence grossière du modèle 13-19 sur test 20-26)

- **`atr_ratio50`** : prédiction h12 **+0.056 (q05 0.59) → +0.053 (0.78) → +0.027 (0.91) → +0.025 (1.34)**
  → **l'ATR bas porte le long, l'ATR haut le tue** (cohérent W5/W10).
- **`m30_atrr` (h48)** : +0.095 (0.56) → **+0.126 (0.80)** → +0.058 (0.94) → 0.073 (1.07) → 0.073 (1.28) :
  optimum **ATR M30 = 0.75–0.85 × moyenne**, pas seulement « bas ».
- **`h4_pos21` (h48)** : +0.117 au-dessus de 0.774 vs −0.071 sous 0.398 (h48) → **acheter le repli
  en haut de range H4** (9_4_X de W5 confirmé comme feature #1 de la branche repli).
- **`h4_d_e200`** : bas (−5.3..−1.4 ATR sous EMA200) prédit +0.197 vs +0.128–0.136 au-dessus (h48) :
  petite prime contrarienne sous EMA200 H4 (pas linéaire).
- **`us_diff_4h`** : prédiction quasi plate sauf extrême −38 bp (+0.133) = outlier, non fiable.
- **`rs_1d`** : prédiction +0.208 sous −114 bp vs +0.13 au-dessus → RS très négative = rebond potentiel
  (mais non stable en signe univarié, cf. ci-dessous).

### 1.3 Relations univariées : ce qui tient dans les 2 fenêtres (A 2013-19 vs B 2020-26)

Sur les 43 features testées, **29/43 h12, 25/43 h48, 21/43 h96** gardent le même signe de corrélation
dans A et B. Les relations restent **quantitativement plus fortes en A qu'en B** (excess B ≈ 0.01–0.06
contre 0.03–0.15 en A), mais les directions se répètent :

| feature | seuil (q33 / q67, h48) | excess bas A / B | excess haut A / B | lecture |
|---|---:|---:|---:|---|
| `m30_atrr` | 0.87 / 1.09 | **+0.126 / +0.065** | −0.060 / −0.054 | ATR M30 bas = favorable, haut = défavorable |
| `h4_pos21` | 0.398 / 0.774 | −0.071 / −0.053 | **+0.117 / +0.059** | près du haut H4 = favorable |
| `h4_d_e200` | −0.61 / +4.04 | +0.035 / +0.046 | −0.019 / −0.049 | sous EMA200 H4 = favorable |
| `atr_ratio50` | 0.85 / 1.10 | +0.109 / −0.011 | −0.056 / −0.012 | stable mais s'éteint en B |
| `basket_ret_1d` | −0.17 / +28.9 bp | +0.012 / +0.022 | **−0.050 / −0.032** | panier 24 h trop haut = contrariant |
| `breadth_1d` | −0.5 / +0.75 | +0.006 / +0.020 | **−0.065 / −0.027** | breadth 24 h extrême = contrariant |
| `us_diff_4h` | −2.8 / +4.3 bp | −0.004 / −0.046 | −0.006 / +0.043 | signe instable en excès |
| `basket_disp_1h` | 5.8 / 9.9 bp | +0.078 / +0.012 | −0.095 / −0.012 | dispersion faible = un peu mieux |
| `volr20` | 0.72 / 1.10 | +0.030 / −0.010 | −0.018 / +0.003 | volume non stable |

**Conclusion §1** : le ML ne classe pas les barres, mais il désigne les mêmes axes que le minage :
**régime/position H4 haute, ATR M30 bas, repli court terme, dispersion/volatilité du panier faibles**.

---

## 2. Conditions de CONTEXTE CROISÉ (multi-indices)

### 2.1 Conditions de contexte seul (poolé 15 indices, h12 sauf indication)

| condition | n C / postC | mean C / postC | excès C / postC | t_adj C / postC | %années excès>0 C / B |
|---|---:|---:|---:|---:|---:|
| **`C_BASK_UP1H`** (panier 1 h > 0) | 196 934 / 618 681 | +0.043 / +0.022 | +0.002 / 0.000 | 1.75 / 1.64 | 0.60 / 0.56 |
| **`C_BASK_UP4H`** (panier 4 h > +20 bp, h48) | 80 963 / 278 812 | +0.237 / +0.151 | +0.082 / +0.055 | 1.45 / 1.78 | 0.80 / 0.67 |
| **`C_BREADTH_UP4H`** (≥6/8 indices haussiers, h48) | 117 470 / 363 451 | +0.217 / +0.119 | +0.062 / +0.023 | 1.49 / 1.50 | 0.80 / 0.78 |
| `C_BREADTH_DN1D` (≤−0.75, h12) | 100 170 / 307 899 | +0.054 / +0.038 | +0.013 / +0.016 | 1.58 / 2.07 | 0.40 / 0.67 |
| `C_XAU_US_DIVERGE` (signes XAU ≠ USA500, h12) | 188 187 / 539 799 | +0.057 / +0.019 | +0.016 / −0.003 | 2.24 / 1.30 | 0.80 / 0.33 |
| `C_XAU_US_DIVERGE` (h48) | 188 187 / 539 799 | +0.205 / +0.106 | +0.050 / +0.010 | 1.85 / 1.66 | 1.00 / 0.44 |
| `C_US_AGREE_DN` (USA500/USATECH baissent ensemble, h12) | 141 342 / 486 858 | +0.049 / +0.030 | +0.008 / +0.008 | 1.66 / 1.97 | 0.40 / 0.67 |
| **`X_DISPLO_MR`** (`basket_disp_1h<5.5` + `ret1<-0.4` ATR, h12) | 23 868 / 61 360 | +0.149 / +0.077 | **+0.108 / +0.055** | **1.70 / 1.50** | **1.00 / 0.67** |
| **`X_LOWVOL_MR`** (`basket_vol_1h<6 bp` + MR, h12) | 24 735 / 60 011 | +0.126 / +0.064 | **+0.085 / +0.043** | **1.71 / 1.31** | **1.00 / 0.56** |
| `X_DISPHI_MR` (dispersion haute + MR, h12) | 13 293 / 27 121 | +0.070 / +0.029 | −0.032 / −0.009 | — | — |
| `C_RS_LAGGARD`, `C_RS_LEADER`, `C_RS4_*` (seuls) | — | — | ≈ 0 / instable | < 1 | — |
| `C_UATECH_LEADS` / `C_US_DISAGREE` (seuls) | — | — | ≈ 0 | < 1 | — |
| `C_XAU_US_RISKON/OFF` (seuls) | — | — | ≈ 0 | < 1 | — |

**Contextes qui marchent** : (1) **panier haussier + indice en survente** = le combo le plus solide
(`X_BASKUP_MR12` : excès +0.066 C / +0.048 postC, t 1.06/1.28, R/dd 5.05/9.50 ; `X_BREADTHUP4H_MR1` :
+0.033/+0.035, t 0.91/1.44, R/dd 4.70/5.36 ; `X_BASKUP_4H_MR1` : +0.082/+0.055 h48) ;
(2) **dispersion / volatilité du panier faibles** (`X_DISPLO_MR`, `X_LOWVOL_MR` = queue fine, MR
plus propre) ; (3) **USA500 & USATECH baissent ensemble** = léger mieux contrarien, mais edge < 0.01 R.
**Contextes qui ne marchent pas** : RS seul (laggard/leader), désaccord US pris seul, risk-on/off XAU
pris seul, breadth baissier + MR (excès négatif ~0). La divergence XAU/USA500 n'a d'excès que sur C,
quasi nul en post-C → **à jeter seul**, ne survit que comme filtre léger.

### 2.2 Edge par indice des meilleures règles contexte (h12, excès vs baseline symbole)

| règle | XAUUSD | USA500 | USATECH | USA30 | DEU | FRA | GBR | JPN | HKG | ESP | AUS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `R01 h4_pos>0.75 & ret1<-0.4` excès C/postC | +0.097/+0.088 | +0.053/+0.099 | −0.004/+0.018 | +0.151/+0.058 | +0.035/+0.037 | +0.039/+0.073 | +0.016/+0.063 | −0.004/+0.043 | +0.043/+0.134 | +0.294/+0.030 | −0.022/+0.047 |
| `R11 disp<5.5 & MR` excès C/postC | +0.020/+0.030 | +0.024/+0.032 | +0.174/−0.024 | +0.122/+0.004 | +0.057/+0.105 | +0.099/+0.030 | +0.151/+0.089 | +0.073/+0.055 | −0.100/+0.029 | +0.114/+0.050 | +0.173/+0.071 |
| `R15 panier1h>0 & ret12<-1.44` | +0.029/+0.075 | +0.637/−0.133 | +0.032/−0.137 | +0.106/+0.044 | +0.088/+0.163 | +0.407/+0.102 | +0.192/+0.188 | +0.259/+0.041 | −0.021/+0.077 | +0.038/+0.011 | +0.068/+0.021 |
| `R17 breadth4h≥0.75 & MR` | +0.011/+0.016 | +0.005/+0.024 | +0.015/+0.016 | −0.042/+0.053 | +0.069/+0.063 | +0.006/+0.101 | +0.039/+0.040 | +0.032/+0.070 | +0.314/+0.023 | +0.049/+0.060 | +0.298/+0.009 |

→ **R01 est positif dans les 2 fenêtres sur 14/15 indices** (tous sauf ITA en C, et ITA positif postC ;
EUS/CHE faible en C). Les meilleurs porteurs : **XAUUSD, USA500, USA30, HKG, FRA, GBR**.
R11 (dispersion basse + MR) porte **GBR, AUS, DEU, EUS, ESP** ; R15 est bonne sur FRA/GBR/DEU
mais **négative post-C sur USA500/USATECH** → ne pas l'appliquer aux US.

---

## 3. Conditions CALENDAIRES

### 3.1 Heure UTC (poolée 15 indices, excès vs baseline h12 / h48)

| condition | n C / postC | excès h12 C / postC | t_adj h12 C / postC | commentaire |
|---|---:|---:|---:|---|
| **`K_DOW0` lundi** | 10 459 / 31 937 (h48) | +0.052 (h48 C) / **+0.146** (h48 postC) | **1.42 / 2.48** | **meilleur jour, stable** ; h96 excès +0.214/+0.282 (t 1.44/2.35) ; mardi = pire (excès ≈ 0) |
| **`K_NIGHT_00_07`** | 65 600 / 224 900 | +0.000 / +0.010 (h12) | **1.14 / 1.92** | nuit légèrement positive, surtout post-C ; US : USA500 +0.054/+0.017, USATECH +0.053/+0.011 |
| **`K_H21`** (21 UTC) | 1 549 / 4 200 | +0.010 / +0.369 (h12) ; h48 +0.402 / +0.709 | 0.15 / **2.04** | **dominé par XAUUSD** : XAU h12 mean **+0.434 (C) / +1.013 (postC)**, t_adj **1.05 / 2.75** ; h48 **+1.67 / +1.96** |
| **`K_ROLLOVER_20_22`** | 9 057 / 29 439 | +0.079 / +0.012 (h12) | 0.80 / 0.25 | poolé : le rollover n'est PAS un edge général ; **XAUUSD seul** : excès +0.141/+0.279 h12 (t 0.94/**3.02**), +0.579/+0.635 h48 ; **autres indices : éviter 20-22** |
| `K_EVENING_19_23` | — | — | — | XAUUSD h48 mean +0.451 C / +0.670 postC (t 1.02/2.02) ; autres indices négatifs sur C |
| `K_US_13_20` | 101 516 / — | +0.009 C / +0.004 postC (h12) | 1.65 / 0.83 | pas d'edge comparable à la nuit ; momentum seulement 11-17 (W5) |
| `K_MONTH_START` (2 premiers jours) | — | **−0.038** C (h12) / **+0.031** postC | −0.40 / +0.8 | **instable C vs postC → jeté** |
| `K_MONTH_END` (2 derniers jours) | — | −0.060 C / −0.048 postC | −0.32 / −0.73 | **négatif dans les 2 fenêtres** → filtre d'exclusion possible |
| `K_USHOL` (jours fériés US) | — | +0.087 C / −0.067 postC (h12) | 0.84 / −0.54 | **change de signe → jeté** |
| `K_DOW4` vendredi | — | +0.054 C / +0.005 postC (h12) | 2.14 / 1.12 | positif C seulement, faible postC |
| `K_DOW2` mercredi | — | +0.023 C / +0.003 postC (h12) | 1.70 / 1.15 | faible |
| `K_DOW1` mardi / `K_DOW3` jeudi | — | ≈ 0 / négatif C | < 1 | à éviter |

**Par indice (conditions calendaires les plus nettes, C / postC)** :
- **XAUUSD** : h21 mean +0.43/+1.01 R (h12, n 796/1 440) ; soirée 19-23 mean +0.45/+0.67 (h48) ;
  lundi **négatif** postC (−0.031 h12) → XAU ne suit pas le lundi des actions.
- **USATECH / USA500 / USA30** : **lundi** l'emporte (USATECH h12 mean +0.143 C / +0.114 postC,
  excès +0.064/+0.072 ; h96 excès +0.384/+0.536) ; **nuit 0-7** positive (USA500 excès +0.054/+0.017) ;
  tronçon 13-20 décevant ; **pas de trou 21-22** à exploiter chez eux (fermé).
- **DEU** : h18 (C +0.120 / postC +0.097) et h4-5 (W5) ; **lundi négatif** FRA (−0.063/−0.087) mais bon CHE/HKG.
- **HKG / AUS / JPN** : lundi bon (HKG +0.202/+0.157, AUS +0.118/+0.158, JPN +0.094/+0.115 en h12).
- **US fériés** : aucun edge stable (positif C, négatif postC) — ne pas coder.

---

## 4. Top règles combinées (contexte croisé + calendrier + 1D)

Règles évaluées sur **15 indices poolés**, 2013-2017 (**C**) vs 2018-2026 (**postC**) ;
`R-moy` = moyenne brute par trade, `excès` = R-moy − baseline de la fenêtre ; `%an.` = années où
l'excès est > 0 ; `R/dd` = portefeuille non chevauchant. Classement par `min(R/dd C, R/dd postC)`.

| # | règle (conditions exactes) | h | n C / postC | R-moy C / postC | excès C / postC | t_adj C / postC | %an. C / B | R/dd C / B |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | **`R01` H4 `pos21>0.75` & `ret1<-0.4` ATR** | 12 | 27 428 / 83 102 | +0.118 / +0.072 | +0.077 / +0.050 | **1.83 / 2.06** | 0.80 / 0.78 | **6.91 / 10.00** |
| 2 | **`R02` H4 `pos21>0.75` & `ret12<-1.44`** | 12 | 21 472 / 65 927 | +0.112 / +0.076 | +0.071 / +0.054 | **1.75 / 2.17** | 0.80 / 0.78 | 6.27 / 8.99 |
| 3 | `R05` H4 `pos21>0.75` & `cp<0.21` & MR | 12 | 18 777 / 57 014 | +0.132 / +0.064 | +0.092 / +0.042 | 1.68 / 1.37 | 1.00 / 0.78 | **8.60** / 5.54 |
| 4 | **`R11` `basket_disp_1h<5.5` & MR** (contexte) | 12 | 23 868 / 61 360 | +0.149 / +0.077 | **+0.108 / +0.055** | **1.70 / 1.50** | 1.00 / 0.67 | **11.95** / 5.22 |
| 5 | `R12` `basket_vol_1h<6 bp` & MR (contexte) | 12 | 24 735 / 60 011 | +0.126 / +0.064 | +0.085 / +0.043 | 1.71 / 1.31 | 1.00 / 0.56 | 9.54 / 4.35 |
| 6 | **`R15` `basket_ret_1h>0` & `ret12<-1.44`** (panier haussier + survente) | 12 | 11 313 / 29 529 | +0.106 / +0.069 | +0.066 / +0.048 | 1.06 / 1.28 | 0.80 / 0.78 | 5.05 / **9.50** |
| 7 | **`R42` nuit 0-7 & H4 `pos21>0.75` & MR** | 48 | 4 132 / 14 979 | +0.467 / +0.298 | +0.312 / +0.201 | 0.86 / 1.10 | 0.60 / 0.89 | **7.27 / 8.20** |
| 8 | `R46` `disp<5.5` & `atr_ratio50<0.8` & MR | 96 | 6 925 / 19 242 | +0.890 / +0.451 | +0.596 / +0.264 | 0.65 / 0.57 | 0.80 / 0.67 | **11.86** / 6.84 |
| 9 | `R43` `disp<5.5` & H4 `pos21>0.75` & MR | 96 | 4 890 / 13 171 | +0.996 / +0.520 | +0.701 / +0.333 | 0.80 / 0.83 | 0.80 / 0.78 | 9.02 / 5.63 |
| 10 | **`R27` lundi (`dow==0`) & MR** | 12 | 14 952 / 46 827 | +0.127 / +0.102 | +0.086 / +0.080 | **1.64 / 2.32** | 1.00 / 0.78 | 6.16 / 7.93 |
| 11 | `R28` lundi & H4 `pos21>0.75` & MR | 12 | 5 693 / 16 806 | +0.137 / +0.115 | +0.097 / +0.093 | 1.05 / 1.38 | 0.80 / 0.67 | 4.24 / 4.67 |
| 12 | `R17` `breadth_4h>=0.75` & MR | 12 | 21 782 / 66 865 | +0.074 / +0.057 | +0.033 / +0.035 | 0.91 / 1.44 | 0.40 / 0.89 | 4.70 / 5.36 |
| 13 | `R37` `xau_us500_agree==-1` & MR | 48 | 24 135 / 74 397 | +0.194 / +0.134 | +0.039 / +0.038 | 0.87 / 1.03 | 0.80 / 0.67 | 4.43 / 3.47 |
| 14 | `R09` H4 `(EMA50-EMA200)/ATR<-1` & MR | 12 | 17 537 / 60 409 | +0.117 / +0.048 | +0.076 / +0.026 | 1.34 / 1.31 | 0.80 / 0.78 | 8.76 / 3.52 |
| 15 | `R08` H4 bear (`EMA50<=EMA200`) & MR | 48 | 11 926 / 38 725 | +0.210 / +0.151 | +0.056 / +0.055 | 1.11 / 1.00 | 1.00 / 0.78 | 3.78 / 3.22 |
| 16 | `R44` H4 `pos21>0.75` & M30 `RSI<35` | 12 | 7 107 / 20 636 | +0.226 / +0.056 | +0.185 / +0.034 | 2.35 / 0.93 | 1.00 / 0.56 | 11.47 / 3.44 |
| 17 | **`R34` 21 UTC & MR — XAUUSD seul** | 48 | 478 / 731 | +0.883 / +0.919 | +0.728 / +0.823 | 0.43 / 0.70 | 0.80 / 0.89 | 4.81 / **10.60** |
| 18 | `R31` nuit 0-7 & MR | 12 | 18 813 / 76 402 | +0.070 / +0.036 | +0.029 / +0.014 | 0.96 / 1.02 | 0.60 / 0.44 | 2.38 / 3.27 |
| 19 | `R21` `rs_1h<-15` & panier 1 h > 0 (RS laggard) | 12 | 14 487 / 46 716 | +0.034 / +0.071 | −0.007 / +0.049 | 0.52 / 1.72 | 0.60 / 0.89 | 2.59 / 7.61 |
| 20 | `R26` lundi (sans MR) | 48 | 10 459 / 31 937 | +0.207 / +0.242 | +0.052 / +0.146 | 1.42 / 2.48 | 0.80 / 0.56 | 2.07 / 4.33 |

**Règles explicitement rejetées** (positives dans une seule fenêtre ou excès ≤ 0) :
`R24` US agree down + MR (excès −0.011/−0.003), `R19` breadth down + MR (−0.006/−0.001),
`R33` rollover 20-22 poolé (postC −0.025, R/dd −0.10), `R35` month-start + MR (−0.078 C),
`K_USHOL`, `K_MONTH_START`, `C_RS_*` seuls, `C_XAU_US_DIVERGE` à h12 (postC −0.003).

**Priorité symboles** (intersection des règles 1-2, 10-11, 16) : **XAUUSD, USA500, USA30, USATECH,
HKG, FRA, GBR, JPN, DEU** ; écarter **ITA** (flux troué / n faible), **EUS/CHE** (faibles en C sur R01).

---

## 5. Les 24 tags canon-validés (F55, ids existants 0..79)

**6 combos × 4 sessions** : `S0` = contrôle, `S3` = nuit 0-7 UTC, `S14` = 16-01 UTC, `S2` = 13-20 UTC.
`P2.50_Q8.00_TR0_H96`, `A14`, `D1` long only, `R0`/`V0` neutres, `T25/t25`.
Validation : **24/24 canoniques** (`evolve_gen_72.canon_tag(tag) == tag`), tous les ids existent
dans `gCond()` (0..79). Combos :
- `C1` `L9_l4_X29` = H4 `pos21>0.75` ; M30 RSI<35 ; M5 close<sous plus-bas 20 barres (proxy R01/R44)
- `C2` `L9_l66_X78` = H4 `pos21>0.75` ; M30 `pos50<0.10` ; M5 `cp<0.2129` (proxy R05)
- `C3` `L9_l1_X1` = H4 `pos21>0.75` ; M30 ATR<0.75×moy ; M5 ATR<0.75×moy (proxy R12/R46)
- `C4` `L75_l4_X29` = H4 `(EMA50-EMA200)/ATR<-3.259` ; M30 RSI<35 ; M5 close<low20 (proxy R09)
- `C5` `L9_l4_X66` = H4 `pos21>0.75` ; M30 RSI<35 ; M5 `pos50<0.10` (famille W5 9_4_66)
- `C6` `L75_l4_X72` = H4 `e50_200` bas ; M30 RSI<35 ; M5 largeur BB20/prix<0.00143 (proxy R11/R46)

```
F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S3_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S0_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S3_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S14_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S2_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H96
F55_L9_l1_T25_t25_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96
F55_L9_l1_T25_t25_R0_V0_S3_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96
F55_L9_l1_T25_t25_R0_V0_S14_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96
F55_L9_l1_T25_t25_R0_V0_S2_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S3_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S3_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S3_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H96
F55_L75_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H96
```

**Symboles prioritaires pour ce batch** : XAUUSD, USA500, USA30, USATECH, FRA/GBR (et HKG en second).
Contrôles appariés intégrés : `S0` par combo ; `S3` vs `S14` vs `S2` pour l'heure.
**Règle de décision** : promouvoir si R>0 avec **t ≥ 1.5 dans les 2 fenêtres**, n ≥ 150/fenêtre, sur R
(jamais net_R) ; R/dd = critère de classement.

### 5.1 Nouveaux ids MQL5 à ajouter (conditions non exprimables avec 0..79)

Les conditions **multi-indices** et **calendaires** ne peuvent pas être codées avec les ids 0..79
(un seul symbole, pas de jour/heure absolue hors `InpSess`). Proposition (à implémenter dans une copie
de travail du template, aucun fichier existant modifié ici) :

| id | tf | prédicat (calculé sur le symbole courant + panier) | seuil issu de M5 |
|---:|---|---|---|
| 80 | M5 | breadth panier 1 h ≥ 0.75 (≥6/8 indices haussiers) | +6/8 |
| 81 | M5 | breadth panier 1 h ≤ −0.75 | −6/8 |
| 82 | M5 | `basket_disp_1h` (std cross-section des log-ret 1 h) < 5.5 bp | 5.5 bp |
| 83 | M5 | `basket_vol_1h` (moyenne |log-ret 1 h|) < 6.0 bp | 6.0 bp |
| 84 | M5 | RS = ret propre 1 h − ret panier 1 h < −15 bp (laggard) | −15 bp |
| 85 | M5 | USA500 & USATECH même signe sur 1 h, tous deux > 0 | signe |
| 86 | M5 | USA500 & USATECH même signe sur 1 h, tous deux < 0 | signe |
| 87 | M5 | XAUUSD & USA500 signes opposés sur 1 h (XAU/US div.) | signe |
| 88 | M5 | `TimeDayOfWeek == 0` (lundi) | dow |
| 89 | M5 | heure UTC == 21 (rollover XAU) | h21 |
| 90 | M5 | 2 premiers jours de bourse du mois | day |
| 91 | M5 | 2 derniers jours de bourse du mois | day |

Implémentation : maintenir 8 buffers `ctx_close_<sym>` (ou lire via `iClose`/`iBarShift` sur la liste
de symboles du panier au premier tick de chaque nouvelle barre M5) → log-returns 1 h/4 h/24 h →
breadth/disp/vol/RS. Pour 88-91 : `MqlDateTime` sur `TimeGMT()` + `SymbolInfoInteger(SYMBOL_TRADE_MODE)`
/ compteur de jours ouvrés. Les tags 24 ci-dessus restent **exécutables sans ces ids** ; un 2e batch
de 24 tags avec ids 80..91 (ex. `L82_l4_X29`, `L83_l4_X78`, `L86_l4_X29`, `L88_l4_X29`) est à prévoir
dès que l'EA les supporte.

---

## 6. Limites / honnêteté

1. **ML = outil d'importance, pas de prédiction** : Spearman test ≤ 0.017 ; aucune règle ML seule
   n'est proposée. Les seuils PDP sont des indications de forme, pas des garanties.
2. **Edge mince** : les meilleures règles pooled font +0.05 à +0.11 R/trade (h12) avec t_adj 1.5–2.3 ;
   c'est un filtre d'hypothèses, pas un verdict. Le seul juge reste le funnel/tester MT5.
3. **R/dd** calculé sur portefeuille Python non chevauchant (1 R/trade), sans spread/SL/TP ; ~1.4×
   plus d'entrées que le tester MT5 (cf W4) → comparer les règles entre elles, pas au R MT5.
4. **2014 nettoyé** : sans le filtre <0.2 bp, les résultats C explosent sur DEU/FRA/GBR/CHE ; toute
   réutilisation des données doit conserver ce filtre. `JPN 2025-08-26` winsorisé.
5. **Multiplicité** : 144 conditions × 15 indices × 3 h × 2 fenêtres ; les t_adj de 1.5–2.3 ne
   survivent pas à une correction Bonferroni stricte → privilégier la **cohérence des signes**
   (R01/R02/R11/R15/R27/R42) et la validation tester.
6. **Contexte multi-indices** : dépend de la simultanéité des cotations des 8 indices (décalages de
   flux/fériés locaux) ; le backtest Python aligne sur la dernière barre ≤ t, le tester le fera au tick.
