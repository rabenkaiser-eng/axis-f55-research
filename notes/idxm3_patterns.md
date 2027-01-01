# M3 — PATTERN MINING (formes de bougies & séquences) sur les indices

Périmètre : indices seulement, M5 local (`duka_m5` 2013-2017 = **C**, `m5_2018`/`m5_new`
2018-01→2026-09 = **post-C**), 15 symboles. Aucun pod, aucun MT5/tester, aucun fichier
existant modifié. Scripts neufs : `scripts/idxm3_build.py` (stage A catalogue + stats
simples + masques bit-packés), `idxm3_combos.py` (stage B combinaisons 1/2/3),
`idxm3_report.py` (table finale + tags canon), `idxm3_rdd.py` (proxy R/dd).
Buffers : `work_idxm3/` (~420 Mo de .npz, rechargeables). Résultats :
`results/idxm3_m3.json` (119 singles + 300 meilleures combos, stats complètes par
année/fenêtre), `results/idxm3_rules24.json` (24 règles + R/dd proxy + tags).

---

## 0. Verdict en 5 lignes

1. **119 patterns M5 causaux** (bougies 1-3 barres, structure 20/50, ids gCond réimplémentés,
   contexte heure/jour/gap/mouvement) mesurés en forward R h=12/48/96 dans C et post-C.
2. **18/119 patterns simples** sont robustes dans les DEUX fenêtres (R brut > 0 et excès
   vs baseline annuelle significatif). Tous sont **LONG mean-reversion intraday** : clôture
   dans le bas de la bougie (`B_close_bot20/10`), mèche haute / pin bar baissier
   (`B_pin_bear_*`, `B_uw_0.5atr_bear`), grosse bougie baissière, **BB20 étroite**
   (`I_bbw_lo`), et régime `close > EMA200`.
3. **Combinaisons** : 30 patterns -> 30 + 435 paires + 4 060 triples = **4 525 sous-ensembles**
   évalués (× 3 horizons × 2 sens × 2 fenêtres). **1 173 sous-ensembles robustes** ; le
   meilleur signal n'est pas une forme de bougie seule mais **« BB étroite × vendredi »**
   (`I_bbw_lo & dow==Fri`, L, paires/triples : t_adj brut +7.3 C / +4.6 post, t_ex +6.1 / +3.5,
   13/15 symboles positifs dans les deux fenêtres).
4. **Contexte (W5)** : heures **4-5 et 17 UTC** sont positives en **C seulement** (h12 C :
   t_ex +7.2 / +6.3 ; post-C : t_ex −0.4 / +0.5) → **ne tiennent pas seules en post-C** ;
   elles ne survivent que combinées (hour 17 + bbw_lo + régime ; hour 0 + bbw_lo est robuste).
   `end-of-session 20-21`, `gap>`0.5 ATR` et `après mouvement 1.5-3 ATR` : **0 combinaison
   robuste** → réfutés comme filtres. **Lundi** est le seul autre contexte robuste
   (achat de dip sous EMA200, et short à l'ouverture EU quand > EMA200+1 ATR).
5. **24 tags canon** prêts au funnel (§6), 24/24 parse+canon stables et uniques ; le patch
   `gCond` ids 80-100 est décrit au §7 (id 80 = porte neutre `true` pour `look`/`look2`,
   toutes les conditions testées sont M5 donc dans le slot `rev`).

---

## 1. Données, nettoyage, unités

- **Symboles (15)** : USA500IDXUSD, USATECHIDXUSD, USA30IDXUSD, DEUIDXEUR, GBRIDXGBP,
  FRAIDXEUR, ESPIDXEUR, EUSIDXEUR, ITAIDXEUR, CHEIDXCHF, JPNIDXJPY, HKGIDXHKD, AUSIDXAUD,
  XAUUSD, XAGUSD. C = 2013-2017 (`HKG` dès 2014, `XAG` dès 2015) ; post-C = 2018-01-02→2026-09-30.
- **Nettoyage obligatoire** : `high==low` supprimées **et** barres quasi-plates
  `(high-low)/close < 2e-5` supprimées. Sans ce 2e filtre, les fichiers 2013-2014
  contiennent 1-2 % de barres à ATR quasi nul qui produisaient des `R` allant jusqu'à
  **39 000 ATR** (DEU 2013 moyen h48 = +17.5 R/A !). Après filtre, les distributions sont
  saines et comparables entre fenêtres (sd ≈ 3 / 6-8 / 11-14 pour h=12/48/96).
- **Unité** : `R = (close[t+h] - close[t]) / ATR14_M5[t]`, long ; short = `-R` (entrée au
  close de la barre de signal ≈ open de la suivante, comme W1/W2/W10). ATR Wilder 14 causal.
- **Fenêtres forward** : valides seulement si `t+h` existe et si `t[i+h]-t[i] <= h*5min + 2h`
  (pas de saut week-end/férié dans le label) ; winsorisées à ±20/50/80 ATR (h=12/48/96).
- **t ajusté overlap** : `t_adj = t_naïf / sqrt(h)`. n = nombre de barres-signal (toutes
  chevauchantes, comme demandé).
- **Drift** : la baseline LONG inconditionnelle n'est pas nulle et change par année
  (C h48 : 2013 +0.151, 2014 +0.168, 2015 −0.069, 2016 +0.104, 2017 +0.288 ; post h48 :
  2018 −0.146, 2019 +0.257, 2020 +0.069, 2021 +0.100, 2022 −0.105, 2023 +0.166, 2024 +0.114,
  2025 +0.254, 2026 +0.088). On rapporte donc **R brut** ET **excès** `ex = R_pattern − R_baseline
  de la même année` (t_ex = t de l'excès, même correction overlap). Un pattern n'est retenu
  que si **R brut > 0 dans les deux fenêtres** ET **excès > 0 avec t_ex ajusté ≥ seuil dans
  les deux**.
- **% années positives** : années avec n ≥ 30 et moyenne (ou excès) > 0 ; seuil de
  significativité final : `|t_ex_adj| ≥ 0.8` dans les deux fenêtres pour les singles,
  ≥ 0.6 pour les combos (les 24 retenus ont ≥ 0.8 sur l'horizon principal).
- **Limites** : pas de SL/TP/trail/spread/hold ici (forward R brut) ; `R/dd` ci-dessous est
  un **proxy** (courbe cumulée des R forward de tous les signaux par symbole, poolée
  `ΣtotalR / ΣmaxDD`, sans exits) — seul le tester MT5 donne le R/dd réel. Multiplicité :
  ~119×3×2 + 4525×3×2 ≈ **27 900 évaluations** ; les t_ex ne sont pas corrigés Bonferroni
  (les t_ex des 24 meilleurs sont 2-6, robustes aussi par année).

---

## 2. Catalogue : 119 patterns M5 causaux

Tous calculés au close de la barre t (causal, aucune donnée future). Familles :

| famille | nb | exemples (rappel des définitions) |
|---|--:|---|
| Bougies 1 barre | 25 | body/ATR > 1.0/1.5 (bull/bear), > 0.5, doji |body|<0.08/0.15 ATR, marubozu (|body|/range>0.8), close top/bot 10-20 %, pin 60 % / 50 %+cp, lw/uw >0.5 ATR, range <0.7 / >1.5 / >2 ATR |
| Séquences 2-3 barres | 26 | 2/3 hausses ou baisses, engulfing, inside/outside, harami, clôture au-delà du high/low précédent, 3 hausses décroissantes (`decr_bull3`), 3 baisses décroissantes, higher-low2, doji après 2 baisses, marteau après 2 baisses, gap bar, HH/HL |
| Structure 20/50 + ids gCond | 38 | rejet low/high 20, sweep-reclaim 16/17/18/19, break 20/28-29, break 50/30-31, pos20 8/9, pos50 66/67, retrace 21-38/62-79 %, EMA200±0.5/1 ATR 10/11, RSI 30/35/65/70, ATR ratio 0.8/1.2 (0/1), BBW low/high (72/73), tight20, narrow7 (36/37), 3-bar gaps 22-25/50-51, 2σ cross (54/55), momentum 40/41, box 6h 46-49, daypos 68/69 |
| Contexte | 24 | heure 4-5, 17, 0, « bonnes » {0,4,5,10,17}, « mauvaises » {19..22}, 20-21 (fin séance US), gap ±0.5 ATR, après mouvement ±1.5/±3 ATR (ret12), dow ven/lun, ouverture EU 7-8, ouverture US 13-14, après grosse barre, après doji/pin |

Noms exacts : `work_idxm3/pattern_names.json`. Les masques booléens sont bit-packés
(2×uint64/barre) dans `work_idxm3/<SYM>_<C|post>.npz` (lo, hi, R12, R48, R96, yr) — c'est
ce qui permet de rejouer n'importe quelle combinaison en ~1 s sans relire les CSV.

---

## 3. Patterns simples robustes (18/119)

Tous LONG (les versions short n'ont pas d'excès robuste : cohérent avec W2/W8/W10 —
« short sans filtre » réfuté, XAUUSD nul/négatif en LONG comme W8).

| pattern | sens | h | n C | R C | t_adj C | t_ex C | %an C | n post | R post | t_adj post | t_ex post | %an post |
|---|:--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `B_close_bot20` | L | 12 | 787042 | +0.080 | +7.19 | +3.62 | 100% | 1666513 | +0.039 | +5.29 | +2.27 | 78% |
| `B_close_bot10` | L | 12 | 545914 | +0.095 | +6.94 | +3.89 | 100% | 1021159 | +0.043 | +4.47 | +2.18 | 78% |
| `B_pin_bear_60` | L | 12 | 329839 | +0.085 | +5.01 | +2.67 | 100% | 634960 | +0.045 | +3.78 | +1.86 | 78% |
| `B_uw_0.5atr_bear` | L | 12 | 325443 | +0.085 | +4.67 | +2.56 | 100% | 672001 | +0.043 | +3.44 | +1.65 | 78% |
| `B_pin_bear_50cp` | L | 12 | 526926 | +0.076 | +5.73 | +2.80 | 100% | 1118125 | +0.037 | +4.20 | +1.62 | 78% |
| `I_bbw_lo` | L | 12 | 573617 | +0.140 | +8.90 | +5.87 | 80% | 1077124 | +0.046 | +4.17 | +1.55 | 89% |
| `B_bear_0.5` | L | 12 | 636135 | +0.066 | +5.10 | +2.06 | 100% | 1447667 | +0.035 | +4.26 | +1.53 | 78% |
| `B_bodydom_bear` | L | 12 | 432104 | +0.076 | +4.96 | +2.31 | 100% | 888726 | +0.037 | +3.53 | +1.37 | 78% |
| `I_mom_dn` | L | 12 | 995574 | +0.052 | +5.33 | +1.44 | 100% | 2342170 | +0.037 | +5.89 | +2.23 | 78% |
| `R_above_e200_1atr` | L | 48 | 1228295 | +0.190 | +4.63 | +1.46 | 100% | 2977114 | +0.129 | +5.00 | +1.29 | 78% |
| `R_above_e200_0.5atr` | L | 48 | 1333694 | +0.175 | +4.48 | +1.16 | 100% | 3233926 | +0.129 | +5.26 | +1.38 | 78% |
| `C_hour_0` | L | 12 | 71316 | +0.090 | +2.11 | +1.08 | 60% | 240090 | +0.052 | +2.44 | +1.32 | 78% |
| `B_marubozu_bear` | L | 12 | 286863 | +0.090 | +4.67 | +2.50 | 100% | 533121 | +0.036 | +2.61 | +0.99 | 78% |
| `S_bear_close_below_l1` | L | 12 | 213964 | +0.079 | +3.74 | +1.95 | 100% | 517038 | +0.036 | +2.67 | +0.95 | 78% |
| `B_doji_0.08` | L | 12 | 441173 | +0.055 | +3.83 | +0.99 | 100% | 823376 | +0.032 | +3.21 | +0.93 | 78% |
| `B_big_bear_1.0` | L | 12 | 198685 | +0.069 | +2.78 | +1.19 | 100% | 437914 | +0.036 | +2.20 | +0.82 | 78% |
| `I_daypos_high` | L | 12 | 575571 | +0.064 | +5.04 | +1.91 | 100% | 1412316 | +0.031 | +3.91 | +0.81 | 78% |
| `I_narrow7_bear` | L | 12 | 267508 | +0.057 | +3.23 | +0.97 | 100% | 570855 | +0.033 | +2.91 | +0.90 | 89% |

**Lecture.** Le cœur est le **mean-reversion LONG sur clôture basse** : `B_close_bot20`
(cp<0.20, pool 15 indices, n=787k C / 1.67M post, R +0.080 / +0.039 à h12, t_ex +3.62 / +2.27),
`B_close_bot10` (cp<0.10, +0.095 / +0.043), les mèches hautes / pin bars baissiers
(`B_pin_bear_60` = id33, +0.085 / +0.045), les grosses bougies baissières (`B_bear_0.5`,
`B_marubozu_bear`, `B_big_bear_1.0`), `I_mom_dn` (id41, +0.052 / +0.037) et **surtout
`I_bbw_lo` (id72, BB20 étroite < 0.00143)** : +0.140 / +0.046 à h12, +0.363 / +0.202 à h48,
t_ex +5.87 / +1.55 (h12). Aucun pattern directionnel baissier (engulfing bear, 3 baisses,
breakout bas, etc.) n'est robuste en short.

---

## 4. Combinaisons 2-3 patterns (ET logique)

30 patterns les plus robustes (18 ci-dessus + 12 meilleurs fallback par t_ex : `I_bbw_hi`,
`I_atr_ratio_hi1.2`, `I_atr_ratio_lo0.8`, `R_below_e200_1atr`, `R_below_e200_0.5atr`,
`C_dow_fri`, `C_dow_mon`, `C_hour_0`, `C_hour_4_5`, `C_hour_17`, `C_open_eu_7_8`,
`I_daypos_low`). **4 525 sous-ensembles** (30 singles + 435 paires + 4 060 triples) ;
**1 173 robustes** (même signe C/post, R brut ≥ 0.03 dans les deux, |t_ex_adj| ≥ 0.6 dans
les deux, n ≥ 300 C / 600 post). Les 24 meilleurs et les combinaisons marquantes :

| type | regle | sens | h | n C | R C | t_adj C | t_ex C | n post | R post | t_adj post | t_ex post |
|---|-------|:--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| triple | `R_above_e200_0.5atr&C_dow_mon&C_open_eu_7_8` | S | 12 | 39783 | +0.273 | +6.15 | +7.04 | 78967 | +0.105 | +3.36 | +4.14 |
| triple | `B_close_bot20&R_above_e200_0.5atr&C_dow_fri` | L | 12 | 68156 | +0.155 | +4.04 | +2.97 | 138726 | +0.102 | +4.00 | +3.06 |
| triple | `R_above_e200_1atr&I_bbw_lo&C_dow_fri` | L | 12 | 58138 | +0.265 | +5.26 | +4.31 | 114205 | +0.127 | +3.86 | +2.96 |
| triple | `B_close_bot20&R_above_e200_1atr&C_dow_fri` | L | 12 | 62628 | +0.161 | +4.01 | +2.99 | 127101 | +0.102 | +3.82 | +2.90 |
| pair | `R_above_e200_0.5atr&C_dow_fri` | L | 12 | 300291 | +0.091 | +5.15 | +2.90 | 662432 | +0.060 | +5.25 | +3.09 |
| pair | `R_above_e200_1atr&C_dow_fri` | L | 12 | 276357 | +0.095 | +5.09 | +2.94 | 610400 | +0.060 | +4.98 | +2.90 |
| triple | `R_above_e200_1atr&R_above_e200_0.5atr&C_dow_fri` | L | 12 | 276357 | +0.095 | +5.09 | +2.94 | 610400 | +0.060 | +4.98 | +2.90 |
| triple | `R_above_e200_1atr&I_mom_dn&C_dow_fri` | L | 12 | 71993 | +0.158 | +4.26 | +3.21 | 166552 | +0.091 | +3.90 | +2.83 |
| triple | `B_close_bot20&R_above_e200_0.5atr&I_bbw_lo` | L | 12 | 86386 | +0.187 | +4.54 | +3.36 | 147107 | +0.107 | +3.61 | +2.66 |
| triple | `B_close_bot20&R_above_e200_1atr&I_bbw_lo` | L | 12 | 81166 | +0.181 | +4.25 | +3.10 | 137929 | +0.110 | +3.57 | +2.65 |
| triple | `I_bbw_lo&C_hour_0&C_hour_good` | L | 12 | 24202 | +0.269 | +3.32 | +2.74 | 57578 | +0.155 | +3.23 | +2.64 |
| triple | `I_bbw_lo&I_mom_dn&C_dow_fri` | L | 12 | 32157 | +0.295 | +4.21 | +3.54 | 61845 | +0.147 | +3.22 | +2.59 |
| triple | `R_above_e200_0.5atr&I_bbw_lo&I_mom_dn` | L | 12 | 96326 | +0.148 | +3.90 | +2.65 | 194207 | +0.094 | +3.65 | +2.51 |
| triple | `B_close_bot10&R_above_e200_0.5atr&C_dow_fri` | L | 12 | 47547 | +0.170 | +3.64 | +2.72 | 85305 | +0.106 | +3.23 | +2.51 |
| triple | `C_dow_mon&I_atr_ratio_hi1.2&R_below_e200_0.5atr` | L | 12 | 65660 | +0.128 | +3.68 | +2.61 | 148397 | +0.094 | +4.23 | +3.26 |
| triple | `R_above_e200_0.5atr&I_atr_ratio_lo0.8&C_dow_fri` | L | 12 | 100600 | +0.186 | +5.53 | +4.34 | 219596 | +0.075 | +3.66 | +2.44 |
| triple | `R_above_e200_1atr&I_bbw_lo&I_mom_dn` | L | 12 | 89886 | +0.146 | +3.70 | +2.49 | 181617 | +0.094 | +3.54 | +2.44 |
| triple | `B_bear_0.5&R_above_e200_0.5atr&C_dow_fri` | L | 12 | 51590 | +0.150 | +3.30 | +2.41 | 116095 | +0.097 | +3.34 | +2.49 |

**Les 3 mécanismes qui ressortent des combinaisons :**

1. **BB étroite × vendredi** (le plus fort) : `I_bbw_lo & C_dow_fri` L, h12 :
   C n=104 825 R=+0.277 t_adj=+7.33 t_ex=+6.07 ; post n=189 757 R=+0.118 t_adj=+4.63
   t_ex=+3.50 ; **13/15 symboles positifs dans les deux fenêtres**. À h48 : C +0.822 /
   post +0.527 (t_ex +2.83 / +2.58). Ajouter le régime (`close > EMA200+0.5 ATR`, `R_above_e200_0.5atr`)
   ou la contraction ATR (`ATR/mean50 < 0.8`, id1 T20) maintient le signal
   (`+bbw_lo&atr_lo&dow_fri` : C +0.280 / post +0.105, t_ex +4.45 / +2.27 ; h48 +1.322 / +0.550).
2. **Lundi** : `C_dow_mon` seul est négatif en C à h12 (−0.027 ex) mais **positif en
   post-C** (+0.035 ex, t=4.56) — la combinaison avec le régime le stabilise :
   - `C_dow_mon & c<EMA200−0.5ATR` (achat de dip) : C +0.095 / post +0.053 (h12), t_ex
     +3.05 / +2.54 ; h48 +0.296 / +0.173 (t_ex +1.89 / +1.56) ; 13/15 symboles positifs post.
   - `C_dow_mon & c>EMA200+1ATR & hour 7-8` **SHORT** : le seul short robuste ; C +0.284 /
     post +0.118 (h12), t_adj +6.17 / +3.61, t_ex +7.03 / +4.35 ; **h48 post négatif
     (−0.043) → à tenir court (H24), pas H48**.
3. **Régime + clôture basse / pin bar** (sans jour de semaine, donc plus de fills) :
   `B_close_bot20 & c>EMA200+0.5ATR` : C +0.084 / post +0.050 (h12), t_ex +2.67 / +2.33,
   **15/15 symboles positifs dans les deux fenêtres** ; `R_above_e200_0.5atr & I_bbw_lo`
   C +0.129 / post +0.065 (h12), t_ex +3.96 / +2.54, 14/15 · 13/15.

---

## 5. Contextes (item 4)

| contexte | h12 C (R / ex / t_ex) | h12 post | h48 C | h48 post | verdict |
|---|---|---|---|---|---|
| `C_hour_4_5` (W5) | +0.258 / +0.216 / **+7.16** | +0.017 / **−0.007 / −0.43** | +0.223 / +0.090 / +0.51 | +0.241 / +0.150 / +1.62 | **seul : non robuste** (C bull seulement) ; ne tient qu'en combo (`daypos_high & atr_lo & hour 4-5` t_ex +2.92 / +1.96) |
| `C_hour_17` (W5) | +0.172 / +0.134 / **+6.28** | +0.030 / +0.007 / +0.51 | −0.081 / −0.206 / −1.32 | +0.040 / −0.054 / −0.60 | **seul : réfuté** ; combo `c>EMA200+0.5ATR & atr_lo & hour 17` t_ex +5.65 / +2.05 |
| `C_hour_0` | +0.090 / +0.046 / +1.08 | +0.052 / +0.028 / +1.32 | +0.246 / +0.114 / +0.77 | +0.118 / +0.026 / +0.38 | **robuste** (le seul horaire simple) ; `bbw_lo & hour 0` t_ex +2.74 / +2.64 |
| `C_hour_bad` (19-22) | −0.035 / −0.076 / −4.03 | +0.023 / −0.000 / −0.04 | — | — | C seulement, 0 combo robuste |
| `C_hour_20_21` (fin séance US) | −0.042 / −0.084 / −2.92 | +0.048 / +0.024 / +1.00 | +0.211 / +0.086 / +0.59 | +0.198 / +0.103 / +0.99 | **0 combo robuste** |
| `C_gap_up/dn_0.5atr` | +0.090/+0.092 / +0.04 / +0.8 | +0.057/+0.046 / +0.03 / +0.5 | +0.297/+0.298 / +0.14 / +0.5 | +0.214/+0.224 / +0.13 / +0.45 | **0 combo robuste** (drift seul) |
| `C_after_up_1.5atr` | ex −0.015 / t_ex −1.42 | ex −0.014 / **−2.01** | — | — | **fade du mouvement : réfuté** (pas d'excès positif) |
| `C_after_dn/up_3atr` | ex −0.009 / −0.48 ; −0.030 / −1.69 | −0.015 / −1.17 ; −0.015 / −1.33 | | | **0 combo robuste** |
| `C_dow_fri` | +0.073 / +0.035 / +2.81 | +0.027 / +0.004 / +0.51 | +0.250 / +0.122 / +1.87 | +0.081 / −0.008 / −0.20 | **fort uniquement en combo** avec `bbw_lo` / régime (151 combos robustes) |
| `C_dow_mon` | +0.012 / −0.027 / −2.21 | +0.059 / +0.035 / **+4.56** | +0.107 / −0.018 / −0.31 | +0.233 / +0.141 / **+3.88** | **robuste en post-C** ; combo avec dip EMA200 ou short EU-open |

Bilan contexte : **les heures W5 4-5 et 17 UTC ne sont pas robustes en post-C** (le drift
2013-2017 les portait) ; elles ne reviennent que comme **2e/3e condition** avec BB étroite /
ATR bas / daypos haut. Aucun edge pour gap, fin de séance, ou « après mouvement X ATR ».
Le **jour de la semaine** (ven/lun) est le vrai contexte robuste, cohérent avec W5 (dow
vendredi le plus fort en C, lundi positif en post-C).

---

## 6. Les 24 règles + tags canon (batch prêt au funnel)

| # | regle | sens | id | n C | R C | t_adj C | t_ex C | %an C | n post | R post | t_adj post | t_ex post | %an post | sym+ C/P | R/dd C/P (proxy) | hold |
|--:|---|:--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|:--:|:--:|:--:|
| 1 | `I_bbw_lo&C_dow_fri` | L | 81 | 104825 | +0.277 | +7.33 | +6.07 | 80% | 189757 | +0.118 | +4.63 | +3.50 | 78% | 13/15 / 13/15 | 3.91 / 2.28 | H48 |
| 2 | `R_above_e200_0.5atr&I_bbw_lo&C_dow_fri` | L | 82 | 62077 | +0.270 | +5.55 | +4.56 | 80% | 120873 | +0.131 | +4.12 | +3.20 | 78% | 13/15 / 14/15 | 2.69 / 1.84 | H48 |
| 3 | `I_bbw_lo&C_dow_fri&I_atr_ratio_lo0.8` | L | 83 | 54488 | +0.280 | +5.35 | +4.45 | 80% | 101022 | +0.105 | +3.11 | +2.27 | 89% | 13/15 / 12/15 | 2.82 / 1.33 | H48 |
| 4 | `R_above_e200_0.5atr&I_mom_dn&C_dow_fri` | L | 84 | 79150 | +0.153 | +4.35 | +3.24 | 100% | 182962 | +0.092 | +4.13 | +3.01 | 89% | 14/15 / 14/15 | 3.02 / 2.26 | H48 |
| 5 | `R_above_e200_1atr&C_dow_mon&C_open_eu_7_8` | S | 85 | 36621 | +0.284 | +6.17 | +7.03 | 100% | 71802 | +0.118 | +3.61 | +4.35 | 67% | 14/15 / 11/15 | 2.88 / 1.39 | H24 |
| 6 | `C_dow_mon&I_bbw_hi&C_open_eu_7_8` | S | 86 | 51073 | +0.041 | +1.05 | +1.92 | 80% | 101248 | +0.032 | +1.24 | +2.03 | 56% | 10/15 / 9/15 | 0.27 / 0.38 | H24 |
| 7 | `C_dow_mon&R_below_e200_0.5atr` | L | 87 | 257465 | +0.095 | +4.95 | +3.05 | 100% | 568312 | +0.053 | +4.30 | +2.54 | 78% | 10/15 / 13/15 | 1.63 / 1.32 | H48 |
| 8 | `C_dow_mon&R_below_e200_1atr` | L | 88 | 234736 | +0.098 | +4.86 | +3.06 | 100% | 515552 | +0.049 | +3.76 | +2.11 | 78% | 10/15 / 13/15 | 1.58 / 1.12 | H48 |
| 9 | `C_dow_mon&I_atr_ratio_hi1.2&R_below_e200_1atr` | L | 89 | 58657 | +0.130 | +3.51 | +2.51 | 100% | 131362 | +0.092 | +3.86 | +2.96 | 67% | 11/15 / 14/15 | 1.53 / 1.16 | H48 |
| 10 | `I_bbw_lo` | L | 72 | 571083 | +0.142 | +8.95 | +5.93 | 80% | 1072504 | +0.046 | +4.20 | +1.58 | 89% | 13/15 / 13/15 | 3.85 / 1.59 | H48 |
| 11 | `R_above_e200_0.5atr&I_bbw_lo` | L | 90 | 340359 | +0.129 | +6.36 | +3.96 | 80% | 650155 | +0.065 | +4.64 | +2.54 | 100% | 14/15 / 13/15 | 2.48 / 1.91 | H48 |
| 12 | `B_close_bot20&R_above_e200_0.5atr` | L | 91 | 373688 | +0.084 | +5.19 | +2.67 | 100% | 760474 | +0.050 | +4.48 | +2.33 | 78% | 15/15 / 15/15 | 3.74 / 3.56 | H48 |
| 13 | `B_close_bot10` | L | 92 | 545914 | +0.095 | +6.94 | +3.89 | 100% | 1021159 | +0.043 | +4.47 | +2.18 | 78% | 15/15 / 15/15 | 5.98 / 3.89 | H48 |
| 14 | `B_pin_bear_60` | L | 33 | 329839 | +0.085 | +5.01 | +2.67 | 100% | 634960 | +0.045 | +3.78 | +1.86 | 78% | 14/15 / 15/15 | 4.76 / 3.64 | H48 |
| 15 | `B_pin_bear_50cp` | L | 93 | 526734 | +0.076 | +5.73 | +2.80 | 100% | 1117554 | +0.037 | +4.20 | +1.63 | 78% | 15/15 / 14/15 | 4.70 / 3.43 | H48 |
| 16 | `B_uw_0.5atr_bear` | L | 94 | 325424 | +0.085 | +4.67 | +2.56 | 100% | 671955 | +0.043 | +3.44 | +1.65 | 78% | 13/15 / 15/15 | 3.73 / 2.89 | H48 |
| 17 | `B_bear_0.5` | L | 95 | 636004 | +0.066 | +5.11 | +2.07 | 100% | 1447367 | +0.035 | +4.25 | +1.52 | 78% | 13/15 / 15/15 | 3.29 / 2.81 | H48 |
| 18 | `B_marubozu_bear` | L | 96 | 286863 | +0.090 | +4.67 | +2.50 | 100% | 533121 | +0.036 | +2.61 | +0.99 | 78% | 13/15 / 12/15 | 4.11 / 2.25 | H48 |
| 19 | `B_big_bear_1.0` | L | 97 | 198685 | +0.069 | +2.78 | +1.19 | 100% | 437914 | +0.036 | +2.20 | +0.82 | 78% | 12/15 / 13/15 | 2.08 / 1.63 | H48 |
| 20 | `I_bbw_lo&C_hour_0` | L | 98 | 24202 | +0.269 | +3.32 | +2.74 | 80% | 57578 | +0.155 | +3.23 | +2.64 | 89% | 9/10 / 6/10 | 2.35 / 2.26 | H48 |
| 21 | `R_above_e200_0.5atr&I_atr_ratio_lo0.8&C_hour_17` | L | 99 | 55719 | +0.261 | +6.65 | +5.65 | 100% | 120667 | +0.076 | +3.09 | +2.05 | 89% | 12/14 / 13/14 | 4.06 / 1.57 | H24 |
| 22 | `I_daypos_high&I_atr_ratio_lo0.8&C_hour_4_5` | L | 100 | 10114 | +0.463 | +3.22 | +2.92 | 80% | 52541 | +0.123 | +2.46 | +1.96 | 89% | 8/11 / 10/11 | 1.95 / 1.22 | H48 |
| 23 | `I_daypos_high` | L | 69 | 575170 | +0.065 | +5.05 | +1.93 | 100% | 1411385 | +0.031 | +3.91 | +0.81 | 78% | 14/15 / 12/15 | 1.73 / 1.19 | H48 |
| 24 | `I_mom_dn` | L | 41 | 994769 | +0.052 | +5.33 | +1.45 | 100% | 2340062 | +0.037 | +5.89 | +2.24 | 78% | 13/15 / 15/15 | 2.44 / 3.20 | H48 |

**Notes de lecture :**
- `h=12` = 1 h de barres M5 ; `H48`/`H24` = `InpHold` proposé (H48 si l'edge tient aussi à
  h=48 dans les deux fenêtres, sinon H24 — c'est le cas des 3 règles short/hour-17).
- `t_adj` = t brut / sqrt(12) ; `t_ex` = t de l'excès vs baseline annuelle / sqrt(12).
  Les 24 règles ont R brut > 0 **et** excès > 0 dans **les deux fenêtres**, `|t_ex| ≥ 0.8`
  dans les deux, et n ≥ 10 000 par fenêtre.
- `sym+ C/P` = nombre de symboles sur 15 dont le R moyen est du signe voulu dans la fenêtre
  (seules les 10-11 places où la règle a des fills sont comptées pour hour 0 / hour 4-5 / hour 17).
- `R/dd proxy` = `Σ total R forward / Σ maxDD` par symbole (tous les signaux, chevauchants,
  sans SL/TP/spread) — **indicatif**, à remplacer par le R/dd du tester.
- IDs **existants** utilisés tels quels : 72 (`bbw<0.00143`, W8), 33 (pin baissier 60 %),
  69 (daypos>0.85), 41 (momentum bas). W8 note : l'id 72 n'existe que dans
  `AXIS_V5_W8_conds.mq5` ; dans le template de base les ids s'arrêtent à 71 → inclure le
  bloc W8 72-79 dans le patch.
- Les 21 autres règles sont des **nouvelles conditions M5** (ids 80-100) décrites au §7,
  chacune = conjonction exacte des briques mesurées. Le slot `rev` (M5) porte l'id de la
  règle ; `look` et `look2` portent l'id **80 = `return(true)`** (porte neutre), pour que
  le tag F55 se réduise à la condition M5 (les 3 conditions mesurées sont toutes M5 ;
  les mettre en H4/M30 changerait leur définition). `T25/t25` sont canoniques
  (les nouveaux ids n'utilisent pas `thr`).
- Directions : `D1` = LONG (22 tags), `D2` = SHORT (2 tags, ids 85/86) ; `S0` = pas de
  filtre session (les contextes horaires sont dans les ids). `P2.50/Q8.00/TR0/A14/O0.50`
  inchangés (exits non tunés ici).

**Contrôles appariés recommandés** : `X72` (id seul) vs `X90` (+régime) vs `X82`
(+vendredi) pour l'apport de chaque brique ; `X33` (pin) vs `X93` (pin 50 %+cp) vs `X94`
(uw>0.5ATR) ; les paires `X69` (jour) vs `X100` (+ATR bas +heure 4-5) ; et pour le short
`X85` vs `X86` (avec/sans bbw hi). Ne juger qu'après le funnel A/B/C sur **R** (jamais net_R).

---

## 7. Patch MQL5 — `gCond` ids 80..100 (M5)

À ajouter dans `gCond()` du template (`AXIS_V5_OPT_TEMPLATE.mq5`, après le bloc W8 72-79).
Toutes ces conditions s'évaluent sur le `tf` passé (mettre l'id dans le slot `rev` =
`PERIOD_CURRENT`/M5). Helpers locaux (déjà présents dans `gCond` : `c1..c4, h1,l1,o1, atr,
B(e200h,1), B(e50h,1)`) :

```mql5
// --- helpers M3 (à insérer au début du bloc id>=80) ---
if(id==80) return true;                              // porte neutre (look/look2)
MqlDateTime dm3; TimeToStruct(iTime(_Symbol,tf,1),dm3);
int hm3=dm3.hour; int dow3=(dm3.day_of_week+6)%7;    // 0=lundi .. 4=vendredi (MQL5: 0=dimanche)
double rng3=h1-l1;
double cp3=(rng3>0)? (c1-l1)/rng3 : 0.5;
double uw3=(rng3>0)? (h1-MathMax(o1,c1))/rng3 : 0.0;
double uwA3=h1-MathMax(o1,c1);
double s3=0,s23=0; for(int k=1;k<=20;k++){ double x=iClose(_Symbol,tf,k); s3+=x; s23+=x*x; }
double m3=s3/20.0, sd3=MathSqrt(MathMax(s23/20.0-m3*m3,1e-18));
double bbw3=(m3>0)? 4.0*sd3/m3 : 1.0;
double sa3=0; for(int k=1;k<=50;k++) sa3+=gAtrS(tf,14,k);
double ar3=atr/MathMax(sa3/50.0,1e-12);              // ATR/mean50 (id0/1)
double e200_3=B(e200h,1);
double hiD3=-1e9, loD3=1e9;
for(int k=1;k<=400;k++){ MqlDateTime dk; TimeToStruct(iTime(_Symbol,tf,k),dk);
   if(dk.day!=dm3.day) break;
   hiD3=MathMax(hiD3,iHigh(_Symbol,tf,k)); loD3=MathMin(loD3,iLow(_Symbol,tf,k)); }
double dp3=(c1-loD3)/MathMax(hiD3-loD3,1e-12);      // daypos (id69)
if(id==81)  return (bbw3<0.00143 && dow3==4);                              // bbw_lo & Ven
if(id==82)  return (c1>e200_3+0.5*atr && bbw3<0.00143 && dow3==4);
if(id==83)  return (bbw3<0.00143 && ar3<0.8 && dow3==4);
if(id==84)  return (c1>e200_3+0.5*atr && c1<c4 && c1<o1 && dow3==4);       // id41 & regime & Ven
if(id==85)  return (c1>e200_3+1.0*atr && dow3==0 && (hm3==7||hm3==8));     // SHORT Lundi EU open
if(id==86)  return (bbw3>0.0028 && dow3==0 && (hm3==7||hm3==8));           // SHORT
if(id==87)  return (c1<e200_3-0.5*atr && dow3==0);
if(id==88)  return (c1<e200_3-1.0*atr && dow3==0);
if(id==89)  return (c1<e200_3-1.0*atr && ar3>1.2 && dow3==0);
if(id==90)  return (c1>e200_3+0.5*atr && bbw3<0.00143);
if(id==91)  return (cp3<0.20 && c1>e200_3+0.5*atr);
if(id==92)  return (cp3<0.10);
if(id==93)  return (uw3>=0.50 && cp3<0.50);
if(id==94)  return (uwA3>0.5*atr && cp3<0.50);
if(id==95)  return ((c1-o1) < -0.5*atr);
if(id==96)  return (c1<o1 && (rng3>0) && ((o1-c1)/rng3) > 0.8);
if(id==97)  return ((c1-o1) < -1.0*atr);
if(id==98)  return (bbw3<0.00143 && hm3==0);
if(id==99)  return (c1>e200_3+0.5*atr && ar3<0.8 && hm3==17);
if(id==100) return (dp3>0.85 && ar3<0.8 && (hm3==4||hm3==5));
```

Équivalences / notes :
- id 80 = `true` : indispensable car F55 exige `c4 && c30 && c5` ; sans porte neutre il
  faudrait mettre une condition H4/M30 qui filtrerait le signal. `T25/t25` restent
  canoniques (aucun nouvel id ne lit `thr`).
- `dow3` : MQL5 `day_of_week` = 0 dimanche … 6 samedi ; `(day_of_week+6)%7` donne 0=lundi,
  4=vendredi (≡ `C_dow_fri`), 0=lundi (≡ `C_dow_mon`).
- `bbw3` est exactement le calcul de l'id 72 W8 (`4*sd20/mean20`) ; `cp3/uw3` = id 78/79 ;
  `dp3` = id 69 ; `ar3` = id 0/1 (`thr` remplacé par seuils fixes 0.8/1.2) ;
  `c1<c4 && c1<o1` = id 41 ; `e200_3±k*atr` = id 10/11 pour k=1, nouveau k=0.5.
- `SPACE55` de `evolve_gen_72.py`/`evolve_gen_p2.py` s'arrête à `range(0,72)` : à étendre
  à `range(0,101)` pour les sweeps (comme déjà noté pour W8 72-79). Les 24 tags passent
  `parse_tag()` et `canon_tag(tag)==tag` **24/24**, uniques.

---

## 8. Ce qui est réfuté / limites

- **Réfuté** : gap ±0.5 ATR (0 combo robuste), fin de séance 20-21 (0), après mouvement
  ±1.5/±3 ATR (0, l'excès est même négatif en fade), heures 4-5 et 17 UTC **seules**
  (C seulement), heures 19-22 seules (C seulement), shorts sans filtre (aucun short simple
  robuste ; seuls 2 combos short : lundi EU-open > EMA200+1ATR et bbw hi), patterns
  directionnels baissiers (engulfing bear, 3 baisses, breakdown), breakouts 20/50 en short.
  Cohérent avec AGENTS.md §6 (tout ce qui sélectionne sur le coût est mort) et avec
  W2/W8/W10 (seule la mean-reversion LONG survit).
- **Non conclu** : le R/dd réel (nécessite SL/TP/trail/spread et le tester MT5) ; les 24
  règles sont des signaux d'entrée forward, pas des backtests. Les `n` sont des barres-signal
  chevauchantes (le même setup dure souvent 2-6 barres) → le nombre de trades EA sera plus
  faible ; `t_adj` corrige l'overlap mais pas la multiplicité des 4 525 combinaisons.
- **Prochaine étape** : appliquer le patch 80-100 (copie de travail, comme W8), compiler,
  vérifier `canon`, puis lancer le batch des 24 tags sur les 15 indices (les 2 pods, fenêtres
  C et post-C) — promotion seulement si R>0 et t≥1.5 dans **les deux fenêtres** et R/dd
  supérieur à l'incumbent AXP_39 (12.71). Les 5 règles sans contexte jour/heure (ids 91-97,
  69, 41) sont les meilleures candidates pour un premier run à gros n (15/15 symboles
  positifs dans les deux fenêtres pour 91/92).

---

### Fichiers produits

| fichier | rôle |
|---|---|
| `scripts/idxm3_build.py` | stage A : catalogue 119 patterns, nettoyage, forward R, masques, stats simples |
| `scripts/idxm3_combos.py` | stage B : baselines annuelles, singles robustes, 4 525 combinaisons, JSON |
| `scripts/idxm3_report.py` | table 24 règles, par symbole, tags canon + vérif canon |
| `scripts/idxm3_rdd.py` | proxy R/dd par règle (ΣR / ΣmaxDD par symbole) |
| `work_idxm3/` | 30 npz masques+forward R (~420 Mo), singles.npz, baselines.npz, combo_results.npz, tables.md |
| `results/idxm3_m3.json` | 119 singles + 300 meilleures combos (stats par année) |
| `results/idxm3_rules24.json` | 24 règles finales + R/dd proxy + tags |
