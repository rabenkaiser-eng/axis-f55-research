# W4 — Exit / Hold / Trail engineering sur indices M5 (simulateur Python)

Simulateur : `scripts/idxw4_sim.py` + grid `scripts/idxw4_exits.py` (numpy pur, 1 process, ~4 min).
Donnees : `duka_m5/<SYM>/2012..2017.csv` (verifie identique octet pour octet a `fill_ESPIDXEUR.csv`,
178 259 barres M5) + `m5_new|m5_2018` 2018-01..2026-09. **Aucun run MT5, aucun pod, aucun fichier
existant modifie.** Resultats bruts : `results/idxw4_exits.json`, `idxw4_emaexits.json`,
`idxw4_session.json`.

Logique d'exit portee **a l'identique** du template `AXIS_V5_OPT_TEMPLATE.mq5` (`StepVirtuals` +
`UpdateTrail`, lignes 1073-1220) :
- ATR d'exit = `iATR` (Wilder RMA14, `B(hATR,1)`) ; portes (`gCond`) = `gAtrS` (SMA14 de TR, shift 1).
- SL = `sl*vAtr`, TP = `tp*vAtr` ; SL teste avant TP ; gap -> fill a l'open de la barre.
- hold max en barres (`vBar>=InpMaxBars`) ; **`crossed`** (changement de jour vs `vT0`=barre signal)
  et **`sameDayClose`** (h>=21 & entree h<21) : sortie a la cloture de la barre. Une seule position a
  la fois (`AddVirtual` refuse si `vN>0`) ; sortie a la barre j -> nouveau signal accepte des i>=j.
- Trail grille = `peak - k*ATR(entree)` pour k=0..10 (la mission) ; `UpdateTrail` EA est porte pour
  les ids 1..47 sauf 33-35 (SAR).

## 0. Validation vs les chiffres MT5 deja connus (honnete)

Entrees recalculees `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96` sur ESPIDXEUR
(porte H4 `look=10` : `(close-EMA200_H4)/ATR_H4 < -1`, M30 `look2=0` : `ATR/MOY50 > 1.25`, M5
`rev=62` : ALMA du canal z-score qui croise 0 a la hausse).

| fenetre | MT5 `idx_bt_refine_sweep_p2.json` | Python W4 | ecart |
|---|---|---|---|
| C 2012.03-2018.01 | n=106, R=+20.94, dd=12.73, t=1.255 | n=151, R=+24.19, dd=14.62, t=1.29 | +45 fills, R +3.3 |
| SEL 2019.01-2026.09 | n=142, R=+29.58, dd=22.65, t=1.505 | n=159, R=+3.91, dd=23.04, t=0.19 | R -25.7 |

Le recompute Python genere **~1.4x plus d'entrees** que le tester MT5 (ecart de donnees/flux AXB ou de
warm-up des indicateurs, non tranche), et la fenetre 2019-2026 diverge fortement en R. Consequence :
**les chiffres ci-dessous sont des comparaisons relatives d'exits DANS le simulateur** (memes entrees,
meme moteur de sortie) ; le juge reste le tester MT5. Les 24 tags du §6 sont prets pour le funnel.

## 1. Jeux d'entrees

- **(A) gagnant ESPIDXEUR L10_X62_R0** : 387 evenements-signe (162 en C, 181 en SEL).
- **(B) "mean-reversion long survente EMA200"** : transition False->True de la porte H4 `look=10`
  (`close < EMA200_H4 - 1*ATR_H4`), long only, recalculee sur M5 pour ESPIDXEUR, USA500IDXUSD,
  USATECHIDXUSD, DEUIDXEUR, XAUUSD (evenements : 332/322/329/355/444).

## 2. Baseline (sl 2.5 / tp 8 / hold 96 / trail 0 = config du gagnant), 5 indices

| set | fenetre | n | R | R/trade | dd | R/dd | t |
|---|---|---:|---:|---:|---:|---:|---:|
| A ESPIDXEUR | C 2012-17 | 151 | +24.19 | +0.160 | 14.62 | 1.66 | +1.29 |
| A ESPIDXEUR | SEL 2019-26 | 159 | +3.91 | +0.025 | 23.04 | 0.17 | +0.19 |
| B ESPIDXEUR | C | 125 | -2.74 | -0.022 | 25.99 | -0.10 | -0.18 |
| B ESPIDXEUR | SEL | 174 | +33.62 | +0.193 | 12.98 | 2.59 | +1.71 |
| B USA500IDXUSD | C | 106 | +14.08 | +0.133 | 18.95 | 0.74 | +0.75 |
| B USA500IDXUSD | SEL | 182 | +0.48 | +0.003 | 24.32 | 0.02 | +0.03 |
| B USATECHIDXUSD | C | 119 | +3.44 | +0.029 | 20.23 | 0.17 | +0.23 |
| B USATECHIDXUSD | SEL | 183 | -19.58 | -0.107 | 28.17 | -0.69 | -1.25 |
| B DEUIDXEUR | C | 107 | +14.38 | +0.134 | 7.14 | 2.01 | +1.01 |
| B DEUIDXEUR | SEL | 225 | +13.32 | +0.059 | 22.11 | 0.60 | +0.69 |
| B XAUUSD | C | 181 | -25.78 | -0.142 | 31.84 | -0.81 | -1.58 |
| B XAUUSD | SEL | 228 | -4.80 | -0.021 | 12.28 | -0.39 | -0.26 |

## 3. Effet marginal des parametres (moyenne sur toute la grille 5x5x5x11 = 1375 configs)

`mR` = R/trade moyen (n-pondere), `rdd` = moyenne des R/dd. Grille : hold {48,96,144,288,576},
tp {4,6,8,10,12}, sl {1.5,2,2.5,3,4}, trail {0,1..10 ATR}.

### 3a. Set A (ESPIDXEUR L10_X62_R0)

| param | C 2012-2017 (mR / rdd moyen) | SEL 2019-2026 (mR / rdd moyen) |
|---|---|---|
| sl 1.5 | **+0.214** / 2.36 | -0.043 / 0.03 |
| sl 2.0 | +0.144 / 1.75 | +0.030 / 0.38 |
| sl 2.5 | +0.143 / 2.05 | +0.021 / 0.35 |
| sl 3.0 | +0.134 / 2.11 | +0.021 / 0.40 |
| sl 4.0 | +0.079 / 1.57 | +0.028 / 0.72 |
| tp 4 | +0.100 / 1.67 | +0.031 / 0.57 |
| tp 6 | +0.140 / 1.91 | -0.009 / 0.20 |
| tp 8 | +0.144 / 1.94 | +0.004 / 0.29 |
| tp 10 | +0.164 / 2.12 | +0.010 / 0.36 |
| tp 12 | **+0.170** / 2.21 | +0.019 / 0.45 |
| hold 48 | +0.119 / 1.82 | -0.000 / 0.24 |
| hold 96 | +0.148 / 1.98 | +0.000 / 0.24 |
| hold 144 | +0.151 / 2.02 | +0.018 / 0.46 |
| hold 288 | +0.151 / 2.02 | +0.018 / 0.46 |
| hold 576 | +0.151 / 2.02 | +0.018 / 0.46 |
| trail 0 | +0.154 / 1.60 | +0.022 / 0.37 |
| trail 1 | +0.061 / 2.09 | +0.046 / 1.81 |
| trail 2 | +0.133 / **3.64** | +0.047 / 0.75 |
| trail 3 | +0.136 / 2.29 | -0.037 / -0.27 |
| trail 4 | +0.170 / 2.17 | -0.023 / -0.12 |
| trail 5 | +0.173 / 1.96 | -0.018 / +0.01 |
| trail 6 | +0.162 / 1.74 | -0.012 / +0.07 |
| trail 7 | +0.156 / 1.63 | +0.020 / 0.35 |
| trail 8 | +0.151 / 1.57 | +0.024 / 0.38 |
| trail 9 | +0.146 / 1.51 | +0.024 / 0.39 |
| trail 10 | +0.143 / 1.47 | +0.023 / 0.38 |

### 3b. Set B (5 indices, transition survente EMA200 H4)

| param | C 2012-2017 | SEL 2019-2026 |
|---|---|---|
| sl 1.5 | **+0.119** / 1.38 | +0.011 / 0.31 |
| sl 2.0 | +0.094 / 1.21 | +0.028 / 0.64 |
| sl 2.5 | +0.044 / 0.67 | +0.029 / 0.69 |
| sl 3.0 | +0.043 / 0.72 | +0.031 / 0.84 |
| sl 4.0 | +0.026 / 0.61 | +0.020 / 0.79 |
| tp 4 | +0.052 / 0.85 | **+0.031** / 0.88 |
| tp 6 | +0.071 / 1.02 | +0.020 / 0.62 |
| tp 8 | +0.061 / 0.87 | +0.019 / 0.55 |
| tp 10 | +0.066 / 0.88 | +0.021 / 0.57 |
| tp 12 | **+0.075** / 0.97 | +0.029 / 0.65 |
| hold 48 | +0.061 / 0.97 | +0.025 / **0.72** |
| hold 96 | +0.067 / 0.92 | +0.023 / 0.64 |
| hold 144 | +0.066 / 0.90 | +0.023 / 0.63 |
| hold 288 | +0.066 / 0.90 | +0.024 / 0.64 |
| hold 576 | +0.066 / 0.90 | +0.024 / 0.64 |
| trail 0 | +0.062 / 0.70 | +0.024 / 0.55 |
| trail 1 | +0.042 / 0.95 | +0.009 / 0.50 |
| trail 2 | +0.042 / 1.00 | +0.030 / 0.70 |
| trail 3 | +0.084 / **1.81** | +0.023 / **1.08** |
| trail 4 | +0.061 / 0.83 | +0.021 / 0.83 |
| trail 5 | +0.069 / 0.83 | +0.026 / 0.68 |
| trail 6 | +0.077 / 0.86 | +0.026 / 0.64 |
| trail 7 | +0.078 / 0.87 | +0.029 / 0.60 |
| trail 8 | +0.073 / 0.79 | +0.026 / 0.55 |
| trail 9 | +0.066 / 0.74 | +0.024 / 0.53 |
| trail 10 | +0.062 / 0.70 | +0.025 / 0.54 |

**Lectures nettes :**
1. **hold** : au-dela de 144 barres, plus rien ne bouge dans les deux fenetres (les regles `crossed` /
   `sameDayClose` du EA ferment la position avant) ; H144 = H288 = H576 exactement. En SEL, H48 est
   legerement meilleur (set B 0.72 vs 0.64 de rdd) ; en C, H96-H144. H144 est le compromis,
   `hold=576` n'apporte rien.
2. **trail** : `trail 2 ATR` est le seul qui aide **des deux cotes** pour le set A (rdd 3.64 en C,
   0.75 en SEL) ; `trail 1` ameliore le rdd en SEL (1.81) mais coupe les gains en C ; `trail 3` est
   le meilleur rdd du set B (1.81 C / 1.08 SEL) ; les trails 4-6 dopent la moyenne C mais
   **detruisent** SEL en A (mR negatif) ; trail 7+ = quasi inactif. Attention : le template EA ne
   code que des trails <= 2.0 ATR (`1000+c`, kind 2 P in 0.1..2.0) ou <= 2*slD : le trail 3 ATR
   n'est **pas representable** dans le tag actuel -> a ajouter si le funnel confirme.
3. **sl** : en C, SL serre (1.5) est tres rentable ; en SEL il est catastrophique pour le set A
   (mR -0.043) mais ok pour le set B. SL 2.0-2.5 est le seul robuste aux deux fenetres ; SL 4.0
   reduit la moyenne mais ameliore le rdd en SEL A (0.72) — effet "SL large + trail 2 ATR".
4. **tp** : pas de TP trop proche ; en C tp 12 > tp 10 > tp 8 ; en SEL le set A prefere tp 4 ou 12,
   le set B prefere tp 4 puis tp 12. tp 6/8 sont les pires en SEL. Un TP 12 (ou pas de TP) est
   defendable, tp 4-6 seulement avec SL serre.
5. **config robuste** : `sl 1.5 / tp 12 / hold 48 / trail 2 ATR` sort **meilleur au classement
   min(mR_C, mR_SEL)** du set B et top-1 SEL/top-3 C du set A ; `sl 2.0 / tp 12 / hold 96 / trail 0`
   est le meilleur sans trail (mR C +0.115 B, SEL +0.044 B ; A +0.173/+0.071).

## 4. Par annee (R roll et R/trade), configs representatives

### A ESPIDXEUR, baseline (sl2.5 tp8 h96 tr0)
| annee | n | R | R/trade |
|---|---:|---:|---:|
| 2012 | 27 | +0.79 | +0.029 |
| 2013 | 11 | -1.69 | -0.154 |
| 2014 | 30 | +12.86 | +0.429 |
| 2015 | 28 | -6.21 | -0.222 |
| 2016 | 29 | +15.68 | +0.541 |
| 2017 | 26 | +2.76 | +0.106 |
| 2019 | 22 | +4.58 | +0.208 |
| 2020 | 39 | -10.12 | -0.259 |
| 2021 | 21 | -1.03 | -0.049 |
| 2022 | 46 | -1.25 | -0.027 |
| 2023 | 11 | +8.09 | +0.736 |
| 2024 | 7 | -4.87 | -0.696 |
| 2025 | 6 | +3.21 | +0.534 |
| 2026 | 7 | +5.30 | +0.757 |

### A ESPIDXEUR, meilleur robuste (sl1.5 tp12 h48 tr2)
| annee | n | R | R/trade |
|---|---:|---:|---:|
| 2012 | 28 | +5.81 | +0.207 |
| 2013 | 11 | -2.86 | -0.260 |
| 2014 | 33 | +16.09 | +0.488 |
| 2015 | 31 | +1.56 | +0.050 |
| 2016 | 31 | +22.10 | +0.713 |
| 2017 | 27 | -4.72 | -0.175 |
| 2019 | 24 | +2.49 | +0.104 |
| 2020 | 42 | -4.03 | -0.096 |
| 2021 | 23 | +0.17 | +0.008 |
| 2022 | 51 | +9.10 | +0.178 |
| 2023 | 11 | +5.66 | +0.515 |
| 2024 | 9 | +4.35 | +0.483 |
| 2025 | 7 | -2.35 | -0.335 |
| 2026 | 8 | +4.24 | +0.530 |

### B 5 indices (pooled), baseline (sl2.5 tp8 h96 tr0)
| annee | n | R | R/trade |
|---|---:|---:|---:|
| 2012 | 47 | -4.64 | -0.099 |
| 2013 | 118 | -19.95 | -0.169 |
| 2014 | 138 | +0.98 | +0.007 |
| 2015 | 133 | -24.25 | -0.182 |
| 2016 | 121 | +29.79 | +0.246 |
| 2017 | 81 | +21.44 | +0.265 |
| 2019 | 123 | -1.34 | -0.011 |
| 2020 | 108 | +17.76 | +0.164 |
| 2021 | 151 | -3.74 | -0.025 |
| 2022 | 151 | -18.55 | -0.123 |
| 2023 | 133 | +25.11 | +0.189 |
| 2024 | 117 | +1.16 | +0.010 |
| 2025 | 77 | -0.42 | -0.005 |
| 2026 | 132 | +3.06 | +0.023 |

### B 5 indices (pooled), meilleur robuste (sl1.5 tp4 h48 tr2)
| annee | n | R | R/trade |
|---|---:|---:|---:|
| 2012 | 47 | +12.19 | +0.259 |
| 2013 | 119 | -5.34 | -0.045 |
| 2014 | 139 | -1.78 | -0.013 |
| 2015 | 134 | +0.23 | +0.002 |
| 2016 | 122 | +31.88 | +0.261 |
| 2017 | 81 | +2.20 | +0.027 |
| 2019 | 123 | +12.34 | +0.100 |
| 2020 | 109 | +12.85 | +0.118 |
| 2021 | 151 | -10.64 | -0.070 |
| 2022 | 151 | -3.33 | -0.022 |
| 2023 | 133 | +35.07 | +0.264 |
| 2024 | 118 | +1.70 | +0.014 |
| 2025 | 77 | +5.54 | +0.072 |
| 2026 | 132 | -7.75 | -0.059 |

Par symbole (sl1.5 tp4 h48 tr2) : ESPIDXEUR C +4.77 (n128) / SEL +36.59 (n175, t=2.01) ;
USA500 C +15.40 (n106) / SEL +4.33 (n182) ; USATECH C -5.29 (n119) / SEL +4.98 (n183) ;
DEUIDXEUR C +24.91 (n107, t=2.02) / SEL +11.70 (n225) ; XAUUSD C -0.40 (n182) / SEL -11.84 (n229).
**XAUUSD reste negatif** dans presque toutes les configs, USATECH aussi en baseline SEL : le gain
d'exits est un gain de queue (2013/2015/2022) et ne sauve pas un symbole sans edge.

## 5. Effets des autres sorties / de la regle de session

### 5a. Session : `crossed` + `sameDayClose` (regles du EA) vs sans ces regles (sl2.5 tp8 h96 tr0)
| set | fenetre | avec session (n / R) | sans session (n / R) |
|---|---|---:|---:|
| A ESPIDXEUR | C | 151 / +24.19 | 147 / +27.66 |
| A ESPIDXEUR | SEL | 159 / +3.91 | 154 / **+21.78** |
| B ESPIDXEUR | C | 125 / -2.74 | 125 / **+24.65** |
| B ESPIDXEUR | SEL | 174 / +33.62 | 174 / +36.15 |
| B USA500 | C | 106 / +14.08 | 104 / +16.00 |
| B USATECH | SEL | 183 / -19.58 | 178 / -26.83 |
| B DEUIDXEUR | SEL | 225 / +13.32 | 224 / +14.29 |
| B XAUUSD | C | 181 / -25.78 | 180 / **-10.08** |
| B XAUUSD | SEL | 228 / -4.80 | 224 / -5.71 |

Les regles de fin de journee / 21h du template **coupent des gagnants** (surtout SEL set A et set B
ESPIDXEUR) et ne protegent pas XAUUSD ; mais elles limitent aussi le risque overnight et le nombre
de barres. Un tag `S0` avec holding overnight demanderait de modifier `StepVirtuals` (les deux
regles n'ont aucun interrupteur dans le template).

### 5b. Sortie sur retour EMA (M5) ou retour H4, sl2.5 / tp8 / h288 / tr0
Sortie a la cloture des que `close < EMA_p(M5)` ou que la porte H4 `look=10` redevient fausse.
| set | config | C n / R / mR | SEL n / R / mR |
|---|---|---:|---:|
| A ESPIDXEUR | aucune | 151 / +24.3 / +0.161 | 158 / +7.2 / +0.046 |
| | EMA10 | 162 / -0.6 / -0.004 | 181 / +0.8 / +0.005 |
| | EMA20 | 162 / +2.8 / +0.017 | 180 / +2.9 / +0.016 |
| | EMA50 | 161 / +4.7 / +0.029 | 179 / -5.4 / -0.030 |
| | EMA200 | 161 / +6.2 / +0.038 | 179 / +0.3 / +0.002 |
| | c4_clear (H4) | 151 / +24.6 / +0.163 | 158 / +0.7 / +0.005 |
| B ESPIDXEUR | aucune | 124 / -2.7 / -0.022 | 168 / +33.6 / +0.200 |
| | EMA10 | 128 / -0.9 / -0.007 | 175 / +7.2 / +0.041 |
| | EMA20 | 128 / +0.8 / +0.006 | 175 / +8.3 / +0.047 |
| | EMA200 | 128 / +6.2 / +0.048 | 175 / +0.1 / +0.001 |
| | c4_clear | 128 / -4.6 / -0.036 | 175 / +25.9 / +0.148 |
| B USA500 | aucune | 106 / +14.1 / +0.133 | 182 / -2.2 / -0.012 |
| | EMA10 | 106 / +3.7 / +0.035 | 182 / +13.7 / +0.075 |
| | EMA20 | 106 / +3.8 / +0.036 | 182 / +11.8 / +0.065 |
| B USATECH | aucune | 119 / +3.3 / +0.028 | 182 / -23.0 / -0.127 |
| | EMA50 | 119 / +7.1 / +0.060 | 183 / +3.7 / +0.020 |
| B DEUIDXEUR | aucune | 107 / +13.7 / +0.128 | 220 / +14.9 / +0.068 |
| | EMA10 | 107 / +2.7 / +0.025 | 225 / -10.0 / -0.044 |
| | c4_clear | 107 / +11.8 / +0.110 | 225 / +20.2 / +0.090 |
| B XAUUSD | aucune | 181 / -24.6 / -0.136 | 226 / -7.6 / -0.034 |
| | EMA20 | 182 / -3.9 / -0.021 | 229 / +3.6 / +0.016 |
| | EMA50 | 182 / -3.0 / -0.017 | 229 / +5.2 / +0.023 |
| | EMA200 | 182 / -3.9 / -0.021 | 229 / +7.1 / +0.031 |

Avec `tp12` les sorties EMA restent perdantes sur ESPIDXEUR (EMA200 +5.6 vs +34.7 sans sortie en C).
Conclusion : **les sorties sur retour EMA ne remplacent pas le TP/trail** ; sur XAUUSD/DEU elles
coupent surtout les pertes (donc "nettoient" les symboles a edge nul), et `c4_clear` a un effet
quasi nul sur ESPIDXEUR L10_X62_R0 (la porte H4 reste vraie longtemps). Les EMA50/200 seules
n'ameliorent pas la moyenne des gagnants.

## 6. Les 24 tags a tester au funnel (MT5)

Base : `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P{sl}_Q{tp}_{TR}_H{hold}` ; chaque tag ne
differe de la base que par sl/tp/trail/hold. Trail : `TR0` = off, `TR1205` = kind-2 P=1.0 ATR
(`peak - 1.0*ATR`), `TR1207` = kind-2 P=2.0 ATR (tous deux A=0). Les stats "sim" sont celles du
simulateur W4 (indicatives, cf. §0) : mR = R/trade, n-pondere, B5 = 5 indices set B.

| # | tag | hold | trail | tp | sl | A: C n/R/mR | A: SEL n/R/mR | B5 C mR | B5 SEL mR |
|---:|---|---:|---|---:|---:|---|---|---:|---:|
| 1 | `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96` | 96 | TR0 | 8.0 | 2.5 | 151/+24.2/+0.160 | 159/+3.9/+0.025 | +0.005 | +0.023 |
| 2 | `..._P2.50_Q8.00_TR0_H288` | 288 | TR0 | 8.0 | 2.5 | 151/+24.3/+0.161 | 158/+7.2/+0.046 | +0.006 | +0.016 |
| 3 | `..._P2.50_Q8.00_TR1207_H96` | 96 | TR1207 2ATR | 8.0 | 2.5 | 159/+19.7/+0.124 | 175/+6.7/+0.038 | +0.024 | +0.022 |
| 4 | `..._P2.50_Q12.00_TR0_H96` | 96 | TR0 | 12.0 | 2.5 | 150/+32.8/+0.219 | 157/+4.0/+0.026 | +0.022 | +0.028 |
| 5 | `..._P2.50_Q12.00_TR1207_H288` | 288 | TR1207 2ATR | 12.0 | 2.5 | 159/+20.1/+0.126 | 174/+9.1/+0.052 | +0.036 | +0.025 |
| 6 | `..._P2.00_Q12.00_TR0_H96` | 96 | TR0 | 12.0 | 2.0 | 151/+26.1/+0.173 | 162/+11.6/+0.072 | +0.091 | +0.035 |
| 7 | `..._P2.00_Q12.00_TR0_H288` | 288 | TR0 | 12.0 | 2.0 | 151/+28.9/+0.192 | 161/+12.7/+0.079 | +0.087 | +0.030 |
| 8 | `..._P2.00_Q4.00_TR1207_H48` | 48 | TR1207 2ATR | 4.0 | 2.0 | 161/+20.9/+0.130 | 176/+6.6/+0.037 | +0.042 | +0.038 |
| 9 | `..._P2.00_Q4.00_TR1207_H96` | 96 | TR1207 2ATR | 4.0 | 2.0 | 161/+21.5/+0.134 | 176/+7.0/+0.040 | +0.038 | +0.036 |
| 10 | `..._P2.00_Q8.00_TR0_H96` | 96 | TR0 | 8.0 | 2.0 | 152/+19.4/+0.128 | 164/+10.0/+0.061 | +0.065 | +0.020 |
| 11 | `..._P3.00_Q12.00_TR0_H96` | 96 | TR0 | 12.0 | 3.0 | 145/+31.1/+0.214 | 153/+3.9/+0.026 | +0.033 | +0.027 |
| 12 | `..._P3.00_Q8.00_TR0_H96` | 96 | TR0 | 8.0 | 3.0 | 146/+24.0/+0.164 | 155/+0.2/+0.001 | +0.020 | +0.027 |
| 13 | `..._P1.50_Q4.00_TR1207_H48` | 48 | TR1207 2ATR | 4.0 | 1.5 | 162/+30.5/+0.188 | 177/+11.7/+0.066 | +0.061 | +0.046 |
| 14 | `..._P1.50_Q4.00_TR1207_H96` | 96 | TR1207 2ATR | 4.0 | 1.5 | 162/+31.4/+0.194 | 177/+12.4/+0.070 | +0.057 | +0.041 |
| 15 | `..._P1.50_Q6.00_TR0_H144` | 144 | TR0 | 6.0 | 1.5 | 157/+35.9/+0.229 | 172/-21.4/-0.124 | +0.138 | -0.002 |
| 16 | `..._P1.50_Q10.00_TR1207_H48` | 48 | TR1207 2ATR | 10.0 | 1.5 | 161/+36.6/+0.228 | 175/+18.3/+0.105 | +0.065 | +0.036 |
| 17 | `..._P1.50_Q12.00_TR1207_H48` | 48 | TR1207 2ATR | 12.0 | 1.5 | 161/+38.0/+0.236 | 175/+19.6/+0.112 | +0.072 | +0.038 |
| 18 | `..._P1.50_Q12.00_TR1207_H96` | 96 | TR1207 2ATR | 12.0 | 1.5 | 160/+36.4/+0.228 | 175/+18.2/+0.104 | +0.079 | +0.032 |
| 19 | `..._P1.50_Q12.00_TR0_H96` | 96 | TR0 | 12.0 | 1.5 | 155/+41.1/+0.265 | 167/-10.6/-0.064 | +0.120 | -0.000 |
| 20 | `..._P1.50_Q12.00_TR0_H288` | 288 | TR0 | 12.0 | 1.5 | 155/+39.3/+0.253 | 166/-8.4/-0.050 | +0.097 | +0.008 |
| 21 | `..._P1.50_Q8.00_TR0_H96` | 96 | TR0 | 8.0 | 1.5 | 156/+38.4/+0.246 | 169/-14.1/-0.083 | +0.085 | -0.021 |
| 22 | `..._P1.50_Q8.00_TR1205_H96` | 96 | TR1205 1ATR | 8.0 | 1.5 | 162/+14.9/+0.092 | 181/+13.0/+0.072 | +0.067 | +0.010 |
| 23 | `..._P2.50_Q8.00_TR1205_H288` | 288 | TR1205 1ATR | 8.0 | 2.5 | 162/+9.0/+0.056 | 181/+8.2/+0.045 | +0.032 | +0.007 |
| 24 | `..._P2.00_Q4.00_TR1205_H48` | 48 | TR1205 1ATR | 4.0 | 2.0 | 162/+12.3/+0.076 | 181/+5.8/+0.032 | +0.032 | +0.015 |

(Le prefixe `...` = `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_`. Tag #1 = controle = config
du gagnant actuel ; #2 teste le hold 288 (identique en sim a 144/576) ; #3/#5/#13/#17 testent le
trail 2 ATR ; #6/#7/#10 testent sl 2.0 + tp 12/8 ; #19-21 testent sl 1.5 sans trail — le meilleur
absolu en C mais negatif en SEL, a garder pour mesurer le mur C vs SEL.)

Lecture attendue au funnel (a confirmer par MT5) :
- **hold** : ne pas depasser 144 (ou 288) ; H48 est le meilleur en SEL, H96-H144 en C.
- **trail** : tester TR1207 (2 ATR) et TR1205 (1 ATR) ; le trail 3 ATR du set B n'existe pas dans le
  template -> candidat code a ajouter (`1000+c` kind 2 avec P=3.0 ou kind 1 P=1.5*slD).
- **tp** : 12 (ou aucun TP) pour C, 4 avec SL serre / trail pour SEL ; eviter 6-8 seuls en SEL.
- **sl** : 2.0-2.5 robuste ; 1.5 est un pari sur C uniquement (a tester comme sonde du mur C).

## 7. Ce qui est etabli / ce qui reste

- Etabli dans le simulateur (relatif, memes entrees) : (i) hold > 144 inutile a cause des regles
  `crossed`/`sameDayClose` du template ; (ii) un trail 2 ATR (et 1 ATR en SEL) est le seul levier
  d'exit qui ameliore R/dd **sans** sacrifier la moyenne dans les deux fenetres ; (iii) sl 1.5 est
  un piege de regime (tres bon 2012-2017, destructeur 2019-2026) ; (iv) les sorties sur retour
  EMA / retour H4 ne battent pas TP+trail sur ESPIDXEUR ; (v) XAUUSD/USATECH restent negatifs
  quels que soient les exits : aucun reglage d'exit ne cree un edge absent.
- Non tranche : l'ecart de recompute des entrees vs MT5 (n 151 vs 106 en C ; R 3.9 vs 29.6 en SEL),
  qui empeche de chiffrer un gain absolu ; le trail 3 ATR (meilleur rdd set B) n'est pas
  representable dans le tag EA actuel ; les regles de session du template meritent un interrupteur
  (`InpSessionExit=0/1`) a tester car elles coutent ~+4 a +28 R selon fenetre.
- Scripts : `scripts/idxw4_sim.py`, `scripts/idxw4_exits.py` ; JSON : `results/idxw4_exits.json`,
  `results/idxw4_emaexits.json`, `results/idxw4_session.json`.
