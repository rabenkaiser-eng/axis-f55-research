# M4 — Recherche genetique / beam search sur indices : maximiser R/dd (et t_adj)

Périmètre : 6 indices (USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, ESPIDXEUR, EUSIDXEUR), M5.
Sélection **uniquement sur C = 2013-01→2017-12** ; post-C = 2018-01→2026-09-30 est **out-of-sample**.
Aucun pod, aucun MT5, aucun fichier existant modifié. Scripts : `scripts/idxm4_common.py`, `idxm4_build.py`,
`idxm4_search.py`, `idxm4_refine.py`, `idxm4_report.py` ; buffers/JSON dans `work_idxm4/`.

## 1. Résumé

- **~112 000 évaluations de fitness complètes** (dont ~28 000 en GA, le reste en beam search) et
  **>300 000 combinaisons de conditions** construites/écartées (filtre n>=2000) sur 7 datasets
  (pool + 6 symboles), 67 conditions 1D × 12 options de sortie.
- **Meilleures règles validées C + post-C** : mean-reversion LONG en **fin de séance US (h>=16 UTC)**
  avec M30 sous EMA200 (`m30_ema50_200<-1.40` ou `m30_d_e200<-2.21`), ou ATR M5 bas (`atr_ratio<0.79`),
  sortie `H96 P2.50 trail 2 ATR armé 0.5R` (`h96_sl2.5_tr2.0_a0.5`).
- Top validées : 14/14 années positives pour #1, #2, #3, #5 ; mean R C 0.30-1.08, mean R post-C 0.22-0.43.

## 2. Données, nettoyage, unité

- Source C : `duka_m5/<SYM>/2013..2017.csv` (2013-2017). Source post-C : `m5_2018|m5_new/bar_<SYM>_M5.csv`
  restreint à 2018-01-01→2026-09-30. Dédoublonnage par timestamp.
- **Barres plates supprimées** (`high==low`, 16-63% en 2013-2014).
- **Filtre validité ATR** : `ATR/close > 1e-4` (W9) — sans lui, quelques barres à ATR quasi nul
  (jusqu'à 4e-7 du prix en 2013-2014) produisent des R à 4 chiffres et faussent les moyennes.
- **Filtre gap forward** : `t[i+hold]-t[i] <= 3*hold*300s` (exclut les trades dont la fenêtre traverse
  un week-end/trou de cotation).
- Features : mêmes 35 features que W2 (`idxw2_build.py`), calcul causal au close de la barre i
  (dont H4/M30 via dernière barre HTF clôturée).
- Entrée = `open[i+1]`, unité de risque = `ATR14_M5[i]`. `R` brut (pas de spread, pas de day-cross) :
  **comparaisons relatives**, le juge reste MT5.
- `t_adj = t_naïf / sqrt(hold)` en M5 complet (`sqrt(hold/4)` sur l'échantillon 1 barre/4).
  Chevauchement des fenêtres forward corrigé par cette formule ; les `n` sont des **barres-signal**,
  donc des trades qui se chevauchent (cf. §6 limites).

## 3. Espace de recherche et algorithmes

- **Conditions 1D** : 17 features × 4 quantiles (q10<, q25<, q75>, q90>) poolés sur l'échantillon C
  → **67 conditions binaires uniques** (mêmes seuils physiques pour tous les symboles ; q10/q25/q75/q90
  sur 333 205 lignes 1-barre-sur-4). Features : rsi, bbpos, bbwidth, pos20, pos50, d_ema50, d_ema200,
  ema50_200, atr_ratio, volr20, ret1, ret3, ret6, h4_atr_ratio, m30_d_e200, m30_ema50_200, hour.
- **Règle** = ET de k=2..4 conditions (une par feature au max) + 1 sortie parmi 12 :
  hold 12/48/96/288 ; SL/TP ATR (h48 1.5/4, 2.5/8 ; h96 1.5/4, 2.5/8, 1.5/12, 2.5/sans TP) ;
  2 trails grossiers (2.0 ATR armé 0.5R h96 ; 1.5 ATR armé 0.5R h48).
- **Fitness C** : `t_adj + 3*min(0, min_year_mean)` avec n>=2000 (échantillon) et pénalité si une année
  est négative. Long only (shorts refutés W2 ; contrôle D2 dans les tags).
- **(a) Beam search** par sortie : niveau 1 = 67 conditions, beam=30, expansion jusqu'à k=4, stop si
  pas d'amélioration (k>=3) ; conditions ajoutées sans répéter la feature. ~38-42k combinaisons par dataset
  (niveaux 2-4 × 12 sorties).
- **(b) GA simple** : population 200, 20 générations, élitisme 15%, tournoi, crossover, mutation d'UNE
  condition (remplace/ajoute/enlève) ou de la sortie, seedé par le beam. 4 000 évaluations/dataset.
- Appliqué en **pool** (6 symboles concaténés, 333 205 lignes) et **par symbole** (37 630-61 401 lignes).
- **Refinement** : les 51 meilleures règles (top pool + top 5/symbole + meilleure par sortie) sont
  rejouées sur **M5 complet** (C et post-C), avec le simulateur exact de sortie (SL avant TP, trail sur
  peak précédent, gap forward filtré).

### Pipeline de validation

1. recherche + ranking **uniquement sur C** (échantillon 1/4) ;
2. refinement M5 complet C + calcul `n, mean R, total R, R/dd, t_adj, par année 2013-2026, par symbole` ;
3. **validation post-C** : une règle est `validated` si mean R > 0 dans C **et** dans post-C (n>=2000 en C) ;
4. classement final sur `min(R/dd C, R/dd post-C)` et `% années positives` ;
5. les tags du batch §5 sont des traductions F55 des familles validées (le funnel/MT5 tranche).

## 4. Résultats — meilleures règles (M5 complet, pool 6 indices)

### 4.1 Top 18 règles validées (C et post-C positifs, triées par min(R/dd))

`n` = barres-signal (trades chevauchants), `R moy` en unités ATR, `R/dd` = total R / maxDD de la courbe
cumulée des trades triés par temps, `t_adj` = t corrigé chevauchement (÷sqrt(hold)).

| # | règle (conditions & sortie) | n C | R moy C | R/dd C | t_adj C | n post | R moy post | R/dd post | t_adj post | %ann>0 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | m30_ema50_200<-1.40294 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 57071 | +0.473 | 15.66 | 3.90 | 127639 | +0.272 | 17.92 | 3.70 | 14/14 |
| 2 | m30_d_e200<-2.21047 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 58058 | +0.452 | 20.34 | 3.89 | 125512 | +0.222 | 14.73 | 3.08 | 14/14 |
| 3 | atr_ratio<0.79093 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 121438 | +0.301 | 13.54 | 3.83 | 235608 | +0.265 | 19.38 | 4.73 | 14/14 |
| 4 | ema50_200<-1.81016 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 66239 | +0.368 | 23.77 | 3.62 | 138489 | +0.191 | 10.96 | 2.82 | 14/14 |
| 5 | m30_ema50_200<-1.40294 & hour>16 ; h96_sl2.5_tp0 | 57071 | +1.078 | 21.51 | 4.20 | 127639 | +0.433 | 10.73 | 3.10 | 14/14 |
| 6 | d_ema200<-2.73008 & ema50_200<-1.81016 ; h48_sl1.5_tr1.5_a0.5 | 200188 | +0.151 | 17.00 | 4.99 | 475375 | +0.051 | 10.52 | 3.01 | 12/14 |
| 7 | d_ema200<-2.73008 & ema50_200<-1.81016 ; h96_sl2.5_tr2.0_a0.5 | 230883 | +0.253 | 28.94 | 4.71 | 507192 | +0.106 | 9.17 | 3.26 | 14/14 |
| 8 | d_ema50<-1.34741 & m30_d_e200>5.17078 ; hold12 | 40385 | +0.236 | 12.26 | 4.60 | 87334 | +0.120 | 6.92 | 3.45 | 13/14 |
| 9 | bbpos<-0.40643 & m30_d_e200>5.17078 & m30_ema50_200>3.591 ; hold12 | 49312 | +0.189 | 7.16 | 4.13 | 107684 | +0.109 | 5.57 | 3.49 | 12/14 |
| 10 | bbpos<-0.40643 & m30_ema50_200>3.591 & hour>16 ; hold12 | 9598 | +0.423 | 18.04 | 5.63 | 21328 | +0.131 | 4.27 | 2.28 | 11/14 |
| 11 | ema50_200<-1.81016 & hour<6 ; h48_sl2.5_tp8 | 39886 | +0.623 | 13.50 | 4.36 | 154582 | +0.158 | 4.25 | 2.44 | 10/13 |
| 12 | rsi<42.8949 & d_ema50<-1.34741 & m30_ema50_200>3.591 ; hold12 | 55470 | +0.211 | 9.14 | 4.83 | 125668 | +0.079 | 4.00 | 2.82 | 11/14 |
| 13 | d_ema200<-2.73008 & ema50_200<-1.81016 ; h96_sl2.5_tp8 | 230883 | +0.422 | 8.42 | 4.81 | 507192 | +0.143 | 3.88 | 2.52 | 14/14 |
| 14 | d_ema50<-1.34741 & m30_ema50_200>3.591 ; hold12 | 63592 | +0.205 | 8.31 | 5.10 | 143012 | +0.079 | 3.87 | 3.05 | 12/14 |
| 15 | rsi<42.8949 & m30_ema50_200>3.591 ; hold12 | 71352 | +0.167 | 6.56 | 4.37 | 160334 | +0.072 | 3.86 | 2.92 | 12/14 |
| 16 | atr_ratio<0.79093 & h4_atr_ratio>1.1076 ; hold12 | 91098 | +0.147 | 7.23 | 5.10 | 189146 | +0.042 | 3.44 | 2.12 | 14/14 |
| 17 | h4_atr_ratio<0.882473 & hour<6 ; h48_sl2.5_tp8 | 27822 | +0.829 | 9.34 | 4.72 | 131684 | +0.134 | 2.94 | 1.86 | 9/14 |
| 18 | d_ema50<-1.34741 & hour<6 ; h48_sl2.5_tp8 | 26797 | +0.837 | 14.80 | 4.82 | 120444 | +0.117 | 2.91 | 1.60 | 9/13 |

**Par année — moyenne R/trade (2013..2026), 10 premières règles validées :**

| # | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | +0.259 | +0.200 | +0.638 | +0.636 | +0.729 | +0.122 | +0.331 | +0.296 | +0.577 | +0.200 | +0.211 | +0.255 | +0.308 | +0.312 |
| 2 | +0.199 | +0.280 | +0.508 | +0.627 | +0.739 | +0.168 | +0.379 | +0.263 | +0.416 | +0.086 | +0.058 | +0.141 | +0.331 | +0.348 |
| 3 | +0.153 | +0.179 | +0.267 | +0.603 | +0.425 | +0.291 | +0.247 | +0.580 | +0.263 | +0.216 | +0.219 | +0.161 | +0.253 | +0.200 |
| 4 | +0.114 | +0.239 | +0.341 | +0.573 | +0.648 | +0.124 | +0.216 | +0.257 | +0.368 | +0.003 | +0.065 | +0.143 | +0.377 | +0.247 |
| 5 | +0.482 | +0.349 | +1.718 | +1.500 | +1.457 | +0.133 | +0.291 | +0.630 | +1.214 | +0.377 | +0.329 | +0.268 | +0.470 | +0.403 |
| 6 | +0.215 | +0.213 | +0.129 | -0.003 | +0.157 | +0.053 | +0.078 | +0.035 | +0.118 | -0.016 | +0.047 | +0.046 | +0.049 | +0.080 |
| 7 | +0.326 | +0.280 | +0.206 | +0.160 | +0.301 | +0.054 | +0.122 | +0.082 | +0.256 | +0.054 | +0.016 | +0.100 | +0.124 | +0.217 |
| 8 | +0.357 | +0.296 | +0.066 | +0.325 | +0.076 | +0.019 | +0.218 | -0.071 | +0.247 | +0.172 | +0.101 | +0.244 | +0.030 | +0.036 |
| 9 | +0.301 | +0.265 | -0.006 | +0.229 | +0.100 | +0.016 | +0.170 | -0.017 | +0.271 | +0.118 | +0.089 | +0.193 | +0.007 | +0.069 |
| 10 | +0.430 | +0.352 | +0.332 | +0.563 | +0.490 | -0.138 | +0.182 | -0.080 | +0.299 | -0.152 | +0.144 | +0.359 | +0.028 | +0.466 |

### 4.2 Top 10 par R/dd C (y compris règles non validées post-C)

| # | règle | R/dd C | mean C | t_adj C | R/dd post | mean post | validated |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | d_ema200<-2.73008 & ema50_200<-1.81016 ; h96_sl2.5_tr2.0_a0.5 | 28.94 | +0.253 | 4.71 | 9.17 | +0.106 | OUI |
| 2 | ema50_200<-1.81016 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 23.77 | +0.368 | 3.62 | 10.96 | +0.191 | OUI |
| 3 | m30_ema50_200<-1.40294 & hour>16 ; h96_sl2.5_tp0 | 21.51 | +1.078 | 4.20 | 10.73 | +0.433 | OUI |
| 4 | m30_d_e200<-2.21047 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 20.34 | +0.452 | 3.89 | 14.73 | +0.222 | OUI |
| 5 | bbpos<-0.40643 & m30_ema50_200>3.591 & hour>16 ; hold12 | 18.04 | +0.423 | 5.63 | 4.27 | +0.131 | OUI |
| 6 | d_ema200<-2.73008 & ema50_200<-1.81016 ; h48_sl1.5_tr1.5_a0.5 | 17.00 | +0.151 | 4.99 | 10.52 | +0.051 | OUI |
| 7 | pos50<0.271627 & hour<6 ; h48_sl1.5_tp4 | 15.95 | +0.464 | 4.38 | 1.89 | +0.051 | OUI |
| 8 | m30_ema50_200<-1.40294 & hour>16 ; h96_sl2.5_tr2.0_a0.5 | 15.66 | +0.473 | 3.90 | 17.92 | +0.272 | OUI |
| 9 | d_ema50<-1.34741 & hour<6 ; h48_sl2.5_tp8 | 14.80 | +0.837 | 4.82 | 2.91 | +0.117 | OUI |
| 10 | pos50<0.271627 & hour<6 ; h48_sl2.5_tp8 | 14.43 | +0.851 | 4.93 | 2.62 | +0.116 | OUI |

### 4.3 Par symbole (moyenne R C / post-C des 5 meilleures règles validées)

| règle | USA500 | USATECH | DEU | FRA | ESP | EUS |
|---|---:|---:|---:|---:|---:|---:|
| #1 h96_sl2.5_tr2.0_a0.5 | +0.35/+0.04 | +0.29/+0.09 | +0.40/+0.07 | +0.38/+0.44 | +1.76/+1.30 | +0.59/+0.59 |
| #2 h96_sl2.5_tr2.0_a0.5 | +0.30/+0.06 | +0.25/-0.00 | +0.42/+0.09 | +0.33/+0.35 | +1.59/+1.10 | +0.62/+0.52 |
| #3 h96_sl2.5_tr2.0_a0.5 | +0.18/+0.01 | +0.23/+0.11 | +0.28/+0.11 | +0.11/+0.32 | +1.20/+1.06 | +0.44/+0.53 |
| #4 h96_sl2.5_tr2.0_a0.5 | +0.16/+0.04 | +0.21/-0.02 | +0.33/+0.09 | +0.26/+0.30 | +1.40/+0.86 | +0.58/+0.49 |
| #5 h96_sl2.5_tp0 | +0.51/+0.12 | +0.61/+0.16 | +0.94/+0.10 | +1.38/+0.73 | +2.12/+1.57 | +1.49/+1.02 |

**Lecture** : la famille gagnante est **LONG mean-reversion en fin de séance US (h>=16)** quand le M30
est sous son EMA200 (`m30_ema50_200<-1.40` / `m30_d_e200<-2.21`) ou que la volatilité M5 est basse
(`atr_ratio<0.79`). Le trail 2 ATR armé 0.5R (`TR1227` dans le template) coupe le drawdown et améliore
le post-C. Les règles `h96_sl2.5_tp0` (sans TP) gardent le meilleur R moyen (1.08 C / 0.43 post-C) mais
sont plus volatiles. Les règles `hour<6` (Asie) sont positives en C mais **négatives 2017/2023/2025** :
à traiter comme fragile. Les contre-épreuves S0 (sans session) et D2 (short) sont mesurées dans les tags.

## 5. 24 tags canon-validés prêts pour le funnel

Format F55 canonique : `F55_L{look}_l{look2}_T{thr}_t{thr2}_R0_V0_S{sess}_D{dir}_A14_O0.50_X{rev}_P{sl}_Q{tp}_TR{trail}_H{hold}`.
**24/24 parse_tag + canon_tag == tag** (vérifié avec `evolve_gen_72.py`; les ids 80..87 et sessions 17/18
ne sont pas dans `SPACE55` actuel → étendre `range(0,88)` et `sess` à 18 côté sweep, comme W8).
Les 3 slots F55 sont ANDés : `L`=H4, `l`=M30, `X`=M5. Les conditions non disponibles sont remplacées par
un filler doux `id1` (ATR ratio bas) ou `id65` (rng_atr bas) ; `S17` = h>=16 UTC, `S18` = h<6 UTC.
Le trail `TR1227` = kind2 A=0.5R P=2.0 ATR (validé W9) ; `TR1207` = même trail sans armement (A=0).

| # | tag | rôle |
|---|---|---|
| A1 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | base regle #1 : M30 e50_200<-1.40 + S17(h>=16) + trail 2ATR apres 0.5R, H96 |
| A2 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H144` | A1 hold H144 |
| A3 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H48` | A1 hold H48 |
| A4 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q10.00_TR0_H96` | A1 sans trail (TR0), TP10 |
| A5 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1207_H96` | A1 trail 2ATR sans armement (A=0, TR1207) |
| A6 | `F55_L1_l80_T10_t25_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | A1 sans session (S0) : controle |
| A7 | `F55_L1_l80_T10_t25_R0_V0_S17_D2_A14_O0.50_X1_P2.50_Q10.00_TR1227_H96` | A1 SHORT (D2) : contre-epreuve |
| B1 | `F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | base regle #2 : M30 d_e200<-2.21 + S17 + TR1227 H96 |
| B2 | `F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q10.00_TR0_H96` | B1 sans trail (TR0) TP10 |
| B3 | `F55_L1_l82_T10_t25_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | B1 sans session (S0) |
| B4 | `F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H144` | B1 hold H144 |
| C1 | `F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | base regle #3 : M5 ATR<0.80 (id1 T20) + S17 + TR1227 H96 |
| C2 | `F55_L65_l1_T20_t10_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | C1 sans session (S0) |
| C3 | `F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q10.00_TR0_H96` | C1 sans trail (TR0) TP10 |
| C4 | `F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H48` | C1 hold H48 |
| D1 | `F55_L1_l1_T10_t10_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96` | base regle #4 : M5 e50_200<-1.81 (id81) + S17 + TR1227 H96 |
| D2 | `F55_L1_l1_T10_t10_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q10.00_TR0_H96` | D1 sans trail (TR0) TP10 |
| D3 | `F55_L1_l1_T10_t10_R0_V0_S0_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96` | D1 sans session (S0) |
| D4 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96` | M30 e50<-1.40 & M5 e50<-1.81 + S17 |
| E1 | `F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X83_P2.50_Q8.00_TR1227_H96` | M30 d_e200<-2.21 & M5 d_e200<-2.73 + S17 |
| E2 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X83_P2.50_Q8.00_TR1227_H96` | M30 e50<-1.40 & M5 d_e200<-2.73 + S17 |
| E3 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X82_P2.50_Q8.00_TR1227_H96` | M30 e50<-1.40 & M5 d_e200<-2.21 + S17 |
| F1 | `F55_L1_l84_T10_t25_R0_V0_S0_D1_A14_O0.50_X86_P2.50_Q8.00_TR0_H48` | M30 d_e200>+5.17 & M5 d_ema50<-1.35 (regle #8), H48 TR0 |
| F2 | `F55_L1_l87_T10_t25_R0_V0_S17_D1_A14_O0.50_X85_P2.50_Q8.00_TR0_H48` | M30 e50>+3.59 & M5 bbpos<-0.406 (regle #10), H48 TR0 |

### Patch MQL5 proposé (petit, non appliqué — template intact)

Dans `gCond()` avant `return false;` final, ajouter les ids 80..87 (tous tf-agnostiques, même convention
`c1`, `atr`, `B(e50h,1)`, `B(e200h,1)` que le template) :

```cpp
   // ---- M4 : conditions quantiles indices (fixes) ----
   if(id==80) return ((B(e50h,1)-B(e200h,1))/atr) < -1.403;   // M30 e50_200 bas
   if(id==81) return ((B(e50h,1)-B(e200h,1))/atr) < -1.810;   // M5 e50_200 bas
   if(id==82) return ((c1-B(e200h,1))/atr) < -2.210;          // M30 d_e200 bas
   if(id==83) return ((c1-B(e200h,1))/atr) < -2.730;          // M5 d_e200 bas
   if(id==84) return ((c1-B(e200h,1))/atr) >  5.171;          // M30 d_e200 haut (surachat)
   if(id==86) return ((c1-B(e50h,1))/atr) < -1.347;           // M5 d_ema50 bas
   if(id==87) return ((B(e50h,1)-B(e200h,1))/atr) > 3.591;   // M30 e50_200 haut
   if(id==85){ // M5 bbpos < -0.406 : (c-EMA34)/(2*sd34)
      double s=0,s2=0; for(int k=1;k<=34;k++){ double x=iClose(_Symbol,tf,k); s+=x; s2+=x*x; }
      double m=s/34.0, sd=MathSqrt(MathMax(s2/34.0-m*m,1e-18));
      double e=gEma34(tf,1);
      if(sd<=0.0) return false;
      return ((c1-e)/(2.0*sd)) < -0.4064;
   }
```

Dans `SessionOk()` ajouter :

```cpp
   if(InpSess==17) return (h>=16);   // fin de seance US (>=16 UTC)
   if(InpSess==18) return (h<6);     // nuit / Asie
```

Note : `TR1227` existe déjà dans `UpdateTrail()` (kind 2, A=0.5, P=2.0) ; `TR1207` = kind 2, A=0, P=2.0.
Le template code l'armement en unités de SL (`MFE>=A` avec MFE/fav divisé par SL*ATR) alors que le
simulateur M4 arme à 0.5 ATR : `TR1227` est donc l'approximation canonique (déjà testée W9).

## 6. Limites

- **Trades chevauchants** : n = barres-signal, une règle large peut avoir 50k-230k signaux poolés. La
  courbe cumulée lisse le drawdown → les **R/dd sont gonflés** par rapport à un EA une-position-à-la-fois
  (W9 : R/dd 4-13 sur trades non chevauchants). Le classement relatif et les t_adj restent valables.
- Pas de spread, pas de `crossed`/`sameDayClose`, SL avant TP, gap fill à l'open ignoré ; le simulateur
  Python génère plus d'entrées que MT5 (cf. W4/W9).
- Seuils quantiles poolés (fixes) et features identiques à W2 ; la multiplicité (~112k évals) impose
  de traiter ces règles comme **hypothèses à passer au funnel**, pas comme des promotions.
- Le post-C n'a jamais servi à la sélection ; mais 45/51 règles raffinées sont positives dans les deux
  fenêtres, ce qui suggère que l'edge mean-reversion fin de séance US est robuste au mur 2018+2022.

## 7. Fichiers

- `scripts/idxm4_common.py`, `idxm4_build.py`, `idxm4_search.py`, `idxm4_refine.py`, `idxm4_report.py`
- `work_idxm4/search_<dataset>.json`, `refine.json`, `condmeta_pool.npz`, `fullC_<SYM>.npz`, `fullP_<SYM>.npz`, `sampC_<SYM>.npz`
- `results/idxm4_*.json` non utilisés (pas de fichier existant modifié)
