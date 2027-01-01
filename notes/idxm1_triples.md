# M1 — SCAN MASSIF DES TRIPLES gCond (structure F55 : H4 x M30 x M5)

Scripts : `scripts/idxm1_lib.py` (conditions + primitives), `scripts/idxm1_scan.py`
(scan/accumulation), `scripts/idxm1_select.py` (selection C/P), `scripts/idxm1_dd.py`
(R/dd), `scripts/idxm1_tags.py` (tags canon). Buffers : `C:/EAFarm/work_idxm1/`
(`scan_accum.npz`, `candidates.json`, `dd_metrics.json`, `tags24.json`, `tags24.txt`).

## 1. Donnees et fenetres

6 indices, M5 OHLCV, barres plates (`high==low`) retirees avant tout calcul :

| fenetre | source | annees | barres M5 retenues (6 symboles) |
|---|---|---|---:|
| C | `duka_m5/<SYM>/<year>.csv` | 2013-2017 (5 ans) | 1 336 296 (dont ESP 151k, EUS 201k) |
| post-C | `m5_2018/bar_*` + `m5_new/bar_*` | 2018-01-02 -> 2026-09-30 (9 ans) | 2 852 110 |

Symboles : USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, ESPIDXEUR, EUSIDXEUR.
(En post-C : USA500 et DEU dans `m5_2018`, les 4 autres dans `m5_new` ;
FRA/ESP/EUS ont moins de lignes que USA500/USATECH/DEU, fichiers 320k-397k vs 590k.)

Nettoyage supplementaire de l'unite R : `valid = ATR14_Wilder > 1e-5 * close`
(comme W1) — sans ce filtre les barres quasi-plates a ATR minuscule gonflent R.

Baseline inconditionnelle LONG (pool 6 symboles) :

| fenetre | h=12 | h=48 |
|---|---:|---:|
| C | +0.0551 | +0.1883 |
| post-C | +0.0243 | +0.1025 |

Tout R est **brut** (drift inclus) comme demande ; l'exces vs baseline est donc
plus faible a h=48. Un resultat `R>0` doit etre lu avec cette baseline.

## 2. Conditions reimplementees (40 ids)

Semantique exacte du template (`gCond`, index j = derniere barre CLOTUREE = MQL shift 1) :
`gAtrS` = moyenne SIMPLE des TR(14), `gRsiS` = RSI simple 14, ADX/+DI/-DI = Wilder 14,
EMA standard, warmup 250 barres du TF, alignement causal sur la grille M5 : pour une
barre M5 du bucket M30 courant, on utilise la condition M30 du bucket **precedent**
et la condition H4 du dernier H4 **clos**. 12 tests croises contre le calcul brute-force
M5 : n et somme R identiques a l'unite (~1e-6).

40 ids retenus : `0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,22,23,28,29,40,41,`
`64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79`.
Seuils canoniques : ids `0,1,2,3,64,65` -> `thr=20` (H4/M5 et M30) ; les autres ne lisent
pas `thr` -> `25` (valeur canon imposee). Non inclus (budget / connus faibles W1) :
18-21, 24-27, 30-39, 42-59, 56-63.

## 3. Scan

Grille complete **40 x 40 x 40 = 64 000 triples**, x 2 directions (LONG, SHORT = miroir
exact `-R`) x 2 horizons = **256 000 evaluations**. R forward =
`(close[t+h]-close[t])/ATR14_M5[t]`, h in {12, 48} barres M5.

Vectorisation exacte : les conditions H4 et M30 sont constantes sur un bucket M30 ; on
agrege d'abord par bucket M30 `(n, somme R, somme R^2)` pour chacune des 40 conditions M5,
puis contraction `(40 x M30) @ (M30 x 120)` par condition H4. Accumulation separee par
annee et par symbole (precision float64). Cout total : ~2 min, 1 process, <200 Mo RAM.

Filtre scan : `n >= 300` dans la fenetre. Selection : union des top 50 en C et top 50 en P
(par `t_adj`, plus top 50 par R moyen) -> 677 candidats.
`t_adj = t_naif / sqrt(h)` (retours chevauchants).

## 4. Validation croisee C -> post-C (et inverse)

67 candidats passent `R>0 ET t_adj>=1.5` dans **les deux** fenetres.
Puis annees positives (an avec n>=50 et R>0) : `C >= 4/5` et `post-C >= 8/9`
(80 % des annees de chaque fenetre) -> **29 occurrences validees** (25 tags uniques).
Apres dedup par tag canonique (le tag ne porte pas l'horizon scanne, `H48` fixe) :
**24 tags** classes par `min(R/dd C, R/dd post-C)`.

- **Aucun SHORT ne passe le filtre strict** (tous les 29 valides sont LONG).
- Tous les 29 sont a `L7` (ADX H4 < 20 = regime sans tendance H4) sauf 3 : `L10` (close <
  EMA200-1ATR H4), `L75` (e50_200 < -3.26 ATR H4), `L9` (pos20 > 0.75 H4).
- Le mecanisme dominant est donc : **regime H4 sans tendance + porte M30 + trigger M5**,
  en LONG, a h=12 (1 h) et h=48 (4 h), positif sur 6/6 symboles dans la majorite des cas.

`R/dd` = total R / maxDD en R sur la sequence chronologique poollee des 6 symboles
(proxy forward, pas les sorties EA ; les trades simultanes de 6 symboles sont additionnes).
`sym` = symboles positifs dans LES DEUX fenetres (n>=100 par fenetre).

## 5. Table des 24 meilleurs

| # | triple | h scan | nC | R C | t C | ans C | R/dd C | nP | R P | t P | ans P | R/dd P | sym |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | L7 l5 X69 | h12 | 48945 | +0.262 | +5.12 | 5/5 | 12.79 | 116444 | +0.128 | +4.24 | 9/9 | 9.49 | 6/6 |
| 2 | L7 l73 X69 | h12 | 80926 | +0.154 | +4.01 | 4/5 | 9.56 | 193687 | +0.105 | +4.47 | 8/9 | 8.84 | 6/6 |
| 3 | L7 l1 X11 | h12 | 66237 | +0.218 | +4.13 | 5/5 | 7.17 | 153817 | +0.153 | +4.68 | 9/9 | 8.53 | 6/6 |
| 4 | L7 l67 X76 | h12 | 53084 | +0.202 | +4.07 | 4/5 | 6.96 | 132416 | +0.122 | +4.21 | 8/9 | 7.22 | 6/6 |
| 5 | L10 l7 X3 | h12 | 84843 | +0.265 | +3.98 | 5/5 | 7.79 | 220589 | +0.103 | +4.25 | 8/9 | 6.73 | 6/6 |
| 6 | L7 l69 X69 | h12 | 59085 | +0.200 | +4.33 | 4/5 | 9.26 | 144915 | +0.115 | +4.15 | 8/9 | 6.69 | 6/6 |
| 7 | L7 l1 X69 | h12 | 22454 | +0.279 | +2.91 | 5/5 | 6.57 | 59687 | +0.221 | +4.23 | 9/9 | 8.42 | 6/6 |
| 8 | L7 l9 X3 | h12 | 139101 | +0.140 | +4.58 | 5/5 | 8.23 | 310826 | +0.079 | +4.11 | 8/9 | 6.56 | 6/6 |
| 9 | L7 l67 X11 | h12 | 68990 | +0.160 | +3.80 | 4/5 | 6.50 | 168863 | +0.102 | +4.02 | 8/9 | 6.81 | 6/6 |
| 10 | L75 l1 X3 | h12 | 14270 | +0.623 | +2.64 | 4/4 | 7.20 | 42147 | +0.232 | +3.78 | 8/9 | 6.42 | 5/6 |
| 11 | L7 l9 X11 | h12 | 133398 | +0.145 | +4.66 | 5/5 | 7.34 | 305006 | +0.080 | +4.17 | 8/9 | 6.26 | 6/6 |
| 12 | L7 l11 X69 | h12 | 64976 | +0.161 | +3.65 | 4/5 | 6.08 | 160668 | +0.111 | +4.21 | 9/9 | 9.45 | 6/6 |
| 13 | L7 l69 X11 | h48 | 75541 | +0.520 | +2.78 | 4/5 | 6.04 | 182165 | +0.378 | +3.48 | 8/9 | 9.90 | 6/6 |
| 14 | L7 l69 X3 | h48 | 82828 | +0.462 | +2.54 | 4/5 | 5.96 | 190944 | +0.370 | +3.48 | 8/9 | 9.92 | 5/6 |
| 15 | L9 l11 X41 | h12 | 140508 | +0.094 | +3.03 | 5/5 | 5.36 | 314509 | +0.074 | +3.98 | 8/9 | 8.68 | 6/6 |
| 16 | L7 l40 X11 | h48 | 99421 | +0.288 | +1.72 | 5/5 | 4.50 | 229964 | +0.357 | +3.69 | 9/9 | 10.32 | 5/6 |
| 17 | L7 l1 X76 | h12 | 38311 | +0.240 | +3.40 | 4/5 | 3.84 | 92471 | +0.179 | +4.29 | 8/9 | 7.81 | 6/6 |
| 18 | L7 l3 X11 | h12 | 173605 | +0.076 | +2.62 | 4/5 | 3.17 | 367049 | +0.076 | +4.20 | 9/9 | 7.19 | 6/6 |
| 19 | L7 l65 X11 | h48 | 101836 | +0.356 | +1.96 | 4/5 | 3.17 | 221500 | +0.433 | +3.96 | 8/9 | 8.71 | 6/6 |
| 20 | L7 l71 X3 | h48 | 109800 | +0.253 | +1.60 | 4/5 | 3.13 | 246073 | +0.323 | +3.47 | 8/9 | 9.70 | 4/6 |
| 21 | L7 l73 X11 | h48 | 194685 | +0.232 | +2.07 | 5/5 | 3.01 | 441842 | +0.332 | +4.80 | 8/9 | 10.33 | 6/6 |
| 22 | L7 l11 X3 | h12 | 227529 | +0.049 | +2.07 | 4/5 | 2.16 | 506585 | +0.058 | +3.80 | 8/9 | 7.76 | 5/6 |
| 23 | L7 l3 X76 | h48 | 91973 | +0.306 | +1.60 | 4/5 | 2.15 | 205558 | +0.436 | +3.88 | 8/9 | 9.47 | 4/6 |
| 24 | L7 l6 X11 | h48 | 87969 | +0.267 | +1.66 | 4/5 | 1.40 | 185526 | +0.383 | +3.63 | 8/9 | 5.52 | 4/6 |

Lecture : `L{look}` = cond H4, `l{look2}` = cond M30, `X{rev}` = cond M5, toutes LONG.
Ex. #1 = H4 ADX<20 ET M30 RSI(14 simple)>65 ET M5 day_pos>0.85 (cloture dans le haut du
range du jour) -> LONG.
Ex. #5 = H4 close<EMA200-1ATR ET M30 ADX<20 ET M5 low-volume -> LONG.
Ex. #10 = H4 EMA50-EMA200 < -3.26 ATR ET M30 ATR-contraction t20 ET M5 low-volume -> LONG.

## 6. Batch de 24 tags canon-validés (prets funnel)

Sorties figees : `P2.50_Q8.00_TR0`, `A14`, `O0.50`, `R0`, `V0`, `S0` (toutes heures),
`D1` (LONG), `H48` (valeur canonique minimale ; l'horizon scanne h12/h48 est dans la table
ci-dessus, pas dans le tag). Validés par `parse_tag`, `canon_tag(tag)==tag` et appartenance
a `SPACE55` (24/24 uniques). Seuils : `T=20` si look ou rev dans {0,1,2,3,64,65} (ici les
rev=3), sinon 25 ; `t=20` si look2 dans cet ensemble (l1, l3, l65), sinon 25.

```
F55_L7_l5_T25_t25_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48
F55_L7_l73_T25_t25_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48
F55_L7_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l67_T25_t25_R0_V0_S0_D1_A14_O0.50_X76_P2.50_Q8.00_TR0_H48
F55_L10_l7_T20_t25_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48
F55_L7_l69_T25_t25_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48
F55_L7_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48
F55_L7_l9_T20_t25_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48
F55_L7_l67_T25_t25_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L75_l1_T20_t20_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48
F55_L7_l9_T25_t25_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l11_T25_t25_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48
F55_L7_l69_T25_t25_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l69_T20_t25_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48
F55_L9_l11_T25_t25_R0_V0_S0_D1_A14_O0.50_X41_P2.50_Q8.00_TR0_H48
F55_L7_l40_T25_t25_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X76_P2.50_Q8.00_TR0_H48
F55_L7_l3_T25_t20_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l65_T25_t20_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l71_T20_t25_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48
F55_L7_l73_T25_t25_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
F55_L7_l11_T20_t25_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48
F55_L7_l3_T25_t20_R0_V0_S0_D1_A14_O0.50_X76_P2.50_Q8.00_TR0_H48
F55_L7_l6_T25_t25_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48
```

## 7. Symboles valides par tag (positif dans C ET post-C, n>=100 dans chaque)

- tous les 6 : tags #1,2,3,4,5,6,7,8,9,11,12,13,15,17,18,19,21
- 5/6 : #10 (sans USA500), #14 (sans EUS), #16 (sans ESP), #22 (sans ESP)
- 4/6 : #20 (USA500/USATECH/DEU/ESP), #23 et #24 (USATECH/DEU/FRA/ESP)

## 8. Limites

1. **Pas un backtest EA** : R forward fixe a h=12/48 sans SL/TP/trail/hold ; le funnel
   MT5 reste seul juge. `R/dd` est un proxy forward (somme chronologique 6 symboles).
2. **Multiplicite** : 256 000 evaluations, selection regardee sur les deux fenetres ;
   les t_adj 2-5 ne sont pas des t Bonferroni. C'est un filtre d'hypotheses.
3. **Drift** : R brut positif porte par la derive haussiere des indices (baseline C h12
   +0.055, post-C h12 +0.024 ; h48 +0.188 / +0.102). L'exces des meilleurs tags reste
   positif (~+0.10 a +0.15 a h12, ~+0.1 a +0.3 a h48) mais plus petit que R brut.
4. **H48** : `hold` canonique minimal de `SPACE55`; l'horizon scanne h12 n'est pas
   representable dans le tag. Les tags issus de h12 et h48 ont ete dedupliques (garder
   la meilleure variante par min R/dd), d'ou 25 tags uniques sur 29 occurrences, top 24.
5. Aucun SHORT valide n'a survecu au filtre strict ; `D2` n'est donc pas propose ici.
6. Post-C 2026 est partiel (jusqu'au 30/09) ; FRA/ESP/EUS ont des fichiers post-C plus
   courts que USA500/USATECH/DEU.
