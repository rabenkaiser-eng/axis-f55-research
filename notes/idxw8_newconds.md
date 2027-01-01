# W8 — NOUVEAUX gCond ids 72..79 (oracle W1 → MQL5 compilé + vérif Python + 24 tags)

Périmètre : **indices seulement**, M5 `C:/EAFarm/duka_m5`, 5 symboles
(USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, XAUUSD), **2013-2017 = fenêtre C
uniquement** (le mur). Aucun run MT5, aucun pod, aucun fichier existant modifié.

## 1. Fichiers livrés

| fichier | rôle |
|---|---|
| `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W8_conds.mq5` | **copie de travail** du template avec les ids 72..79 dans `gCond()` (template intact) |
| `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W8_conds.ex5` | binaire compilé |
| `.../AXIS_V5_W8_conds.log` | log de compile |
| `C:/EAFarm/repo_agent/scripts/idxw8_newconds.py` | vérification Python (mêmes features, mêmes seuils, 5 indices 2013-2017) |
| `C:/EAFarm/repo_agent/results/idxw8_newconds.json` | chiffres complets (poolé + par symbole + par année) |
| `C:/EAFarm/repo_agent/results/idxw8_tags.json` | les 24 tags |

### Compilation (obligatoire)

```
MetaEditor64.exe /compile:"...\AXIS_V5_W8_conds.mq5" /log:"...\AXIS_V5_W8_conds.log"
-> Result: 0 errors, 2 warnings, 5300 ms elapsed
-> AXIS_V5_W8_conds.ex5 présent (88 084 octets)
```
Les 2 warnings sont les `OrderSend` du template (lignes 167/197), **aucun warning/erreur
sur le code W8**. `MetaEditor64` a retourné 1 (comportement connu) : jugé sur le log + `.ex5`.

## 2. Mapping id → feature → code MQL5

Toutes les features sont calculées sur le `tf` passé à `gCond()` (donc **slot = tf** :
`look` = H4, `look2` = M30, `rev` = PERIOD_CURRENT/M5). Aucun nouveau handle : les ids
réutilisent les buffers déjà initialisés (`e50h`, `e200h`, `adxhh` dont buffer 1 = +DI,
buffer 2 = −DI) + `iClose/iHigh/iLow/iOpen` du tf. Seuils **physiques fixes** (pas de
gène `thr`, donc `T25` canonique — voir §5).

| id | feature | tf conseillé | prédicat codé dans `gCond()` | seuil W1 |
|---|---|---|---|---|
| 72 | `bbw_rel` (largeur BB20/prix) bas | M5 (`rev`) | `4·sd20(close)/mean20(close) < 0.00143` | q25 |
| 73 | `bbw_rel` haut | M5 (`rev`) | `4·sd20/mean20 > 0.0028` | q75 |
| 74 | `h4_did` (+DI − DI) bas | H4 (`look`) | `BufB(adxhh,1,1) − BufB(adxhh,2,1) < −12.43` | q20 |
| 75 | `h4_e50_200` (EMA50−EMA200)/ATR bas | H4 (`look`) | `(B(e50h,1) − B(e200h,1))/atr < −3.259` | q20 |
| 76 | `h4_e50_200` haut | H4 (`look`) | `(B(e50h,1) − B(e200h,1))/atr > +3.0` | q80 |
| 77 | `dhh100` (distance au plus haut 100 barres / ATR) haut | M5 (`rev`) | `(max(high,100) − c1)/atr > 9.219` | q80 |
| 78 | `cp` (close dans la bougie) bas | M5 (`rev`) | `(c1 − l1)/(h1 − l1) < 0.2129` | q25 |
| 79 | `lw` (mèche basse / range) bas | M5 (`rev`) | `(min(o1,c1) − l1)/(h1 − l1) < 0.06803` | q25 |

Notes d'implémentation :
- Les 8 ids sont **direction-agnostiques** (comme tous les ids F55) : ce sont des portes
  AND. Le sens vient de `D1/D2`. Les ids 73/76 (hauts) sont les contre-épreuves.
- `iADX` MQL5 : buffer 0 = ADX (déjà utilisé par id 6/7), buffer 1 = +DI, buffer 2 = −DI.
- `sd20`/`mean20` sur les 20 dernières barres **incluant la barre clôturée** (shift 1),
  même convention que le reste de `gCond()` (c1..c4) et que W1.
- `dhh100` sur 100 barres incluant la barre 1 (comme `rolling_max(h,100)` de W1).

## 3. Vérification Python (mêmes features, mêmes seuils fixes, 2013-2017)

`E[R] = (close[t+h] − close[t]) / ATR14_M5[t]`, LONG, poolé 5 indices, barres plates
exclues (même méthode que W1). `excess` = E[R] − baseline inconditionnelle de la même
année ; `t_ex` = t de l'excès **corrigé overlap** (÷√h) ; `%an.` = années avec excès > 0
(n ≥ 50/année). Fenêtre **C seulement**.

| id | feature | tf | h | n | E[R] | excess | t_ex | pos % | excès 2013..2017 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 72 | bbw_rel low | M5 | 12 | 331 276 | +0.1566 | **+0.0966** | **+3.27** | **80 %** | +0.104 +0.184 +0.059 −0.006 +0.028 |
| 72 | bbw_rel low | M5 | 48 | 331 201 | +0.3619 | +0.1578 | +1.04 | 60 % | +0.175 +0.415 −0.148 −0.190 +0.077 |
| 73 | bbw_rel high | M5 | 12 | 582 524 | −0.0007 | **−0.0411** | **−3.32** | 40 % | −0.049 −0.140 +0.014 +0.001 −0.061 |
| 73 | bbw_rel high | M5 | 48 | 582 475 | +0.0477 | −0.0885 | −1.82 | 20 % | −0.034 −0.345 +0.034 −0.001 −0.171 |
| 74 | h4_did low | H4 | 12 | 283 901 | +0.1038 | **+0.0571** | **+2.09** | **100 %** | +0.072 +0.083 +0.036 +0.044 +0.041 |
| 74 | h4_did low | H4 | 48 | 283 865 | +0.3420 | +0.1858 | +1.39 | 100 % | +0.201 +0.281 +0.121 +0.099 +0.196 |
| 75 | h4_e50_200 low | H4 | 12 | 109 660 | +0.0678 | +0.0257 | +0.77 | 80 % | −0.021 +0.006 +0.006 +0.053 +0.282 |
| 75 | h4_e50_200 low | H4 | 48 | 109 660 | +0.1821 | +0.0439 | +0.28 | 60 % | −0.113 −0.046 +0.097 +0.077 +0.789 |
| 76 | h4_e50_200 high | H4 | 12 | 430 293 | +0.0141 | −0.0420 | −2.32 | 0 % | −0.005 −0.101 −0.029 −0.032 −0.036 |
| 76 | h4_e50_200 high | H4 | 48 | 430 221 | +0.0301 | −0.1674 | −2.08 | 0 % | −0.034 −0.343 −0.103 −0.151 −0.172 |
| 77 | dhh100 high | M5 | 12 | 258 569 | +0.1369 | **+0.0871** | **+2.93** | **80 %** | +0.149 +0.142 +0.086 +0.071 −0.072 |
| 77 | dhh100 high | M5 | 48 | 258 472 | +0.4233 | +0.2562 | +1.58 | 80 % | +0.623 +0.365 +0.191 +0.032 −0.097 |
| 78 | cp low | M5 | 12 | 343 654 | +0.0924 | **+0.0434** | **+1.97** | **100 %** | +0.056 +0.072 +0.048 +0.013 +0.009 |
| 78 | cp low | M5 | 48 | 343 602 | +0.2313 | +0.0652 | +0.59 | 100 % | +0.058 +0.160 +0.032 +0.024 +0.010 |
| 79 | lw low | M5 | 12 | 384 341 | +0.0988 | **+0.0473** | **+2.03** | **80 %** | +0.052 +0.092 +0.046 +0.009 −0.000 |
| 79 | lw low | M5 | 48 | 384 280 | +0.2991 | +0.1262 | +1.06 | 100 % | +0.182 +0.231 +0.032 +0.040 +0.046 |

### Par symbole (h=12, excès / t_ex / n)

| id | USA500 | USATECH | DEU | FRA | XAUUSD |
|---|---|---|---|---|---|
| 72 bbw low | +0.032 (0.6) | +0.071 (1.3) | **+0.372 (3.1)** | **+0.231 (3.0)** | −0.047 (−1.2) |
| 73 bbw high | −0.018 (−0.6) | −0.013 (−0.5) | −0.046 (−1.7) | −0.066 (−2.5) | −0.046 (−1.9) |
| 74 did low | +0.077 (1.4) | +0.103 (2.1) | +0.184 (1.7) | +0.138 (2.5) | −0.097 (−2.8) |
| 75 e50_200 low | −0.060 (−0.4) | +0.087 (0.6) | +0.027 (0.3) | +0.184 (1.6) | −0.004 (−0.1) |
| 76 e50_200 high | −0.021 (−0.5) | −0.046 (−1.5) | −0.006 (−0.1) | −0.085 (−1.9) | −0.081 (−1.9) |
| 77 dhh100 high | +0.117 (2.3) | +0.102 (2.1) | +0.108 (0.9) | +0.155 (2.6) | −0.004 (−0.1) |
| 78 cp low | +0.079 (1.9) | +0.042 (0.9) | +0.088 (1.2) | +0.059 (1.2) | −0.026 (−0.8) |
| 79 lw low | +0.054 (1.4) | +0.043 (0.9) | +0.167 (1.9) | +0.048 (1.0) | −0.048 (−1.4) |

### Lecture (3 points)

1. **Les seuils fixes reproduisent W1** sur les 4 indices : `bbw_rel` bas est le meilleur
   (excès +0.097, t_ex 3.27, 80 % des années ; DEU +0.372 / FRA +0.231), `dhh100` haut
   +0.087 (t 2.93), `h4_did` bas +0.057 (t 2.09, **100 % des années**), `cp` bas +0.043
   (t 1.97, 100 %), `lw` bas +0.047 (t 2.03, 80 %). Les versions HAUT sont négatives
   (73 : t −3.32 ; 76 : t −2.32, 0 % des années) → la paire bas/haut est cohérente.
2. **`h4_e50_200` bas (id 75) est le maillon faible avec un seuil FIXE** : −3.259 en
   unité ATR H4 ne sélectionne que 109 660 barres (8.2 % du pool) et surtout **XAUUSD
   (70 769 des 109 660)** ; sur les 4 indices il ne reste que DEU/FRA positifs et
   USA/USATECH négatifs → t_ex poolé 0.77. Le q20 de W1 était **par symbole** ; le seuil
   fixe n'est pas transférable tel quel. À garder pour mémoire mais **pas prioritaire**.
3. **XAUUSD est nul/négatif sur les 7 features LONG** (comme W1 §5 le disait) : les tags
   LONG indices doivent exclure XAUUSD. XAUUSD n'est pas retesté en short ici.

## 4. Limites (à lire avant d'exploiter)

- **Fenêtre C seulement (2013-2017 = le mur)** : rien ne dit que ces portes tiennent en
  A/B/SEL (2018-2026). Ce sont des hypothèses à passer au sweep, pas des promotions.
- **Seuils fixes** (et non quantiles par symbole) : les n et les t diffèrent légèrement
  de W1 (surtout id 75). Les seuils sont dans le code, pas dans `thr`/`thr2`.
- **Multiplicité** : 8 ids × 2 horizons, t_ex 2–3.3 → aucun n'est significatif après
  Bonferroni (~3.9). Seul `bbw_rel` bas (3.27) et `bbw_rel` haut (−3.32) approchent.
- **Pas un backtest** : forward R ≠ R réalisé par l'EA (pas de SL/TP/trail/spread/hold).
- **`SPACE55` d'`evolve_gen_72.py` s'arrête à 71** (fichier existant non modifié) :
  les tags ci-dessous passent `parse_tag()` et `canon_tag(tag) == tag` **24/24** (vérifié),
  tous les autres gènes ∈ SPACE55 ; seuls `look/look2/rev ∈ 72..79` sont hors de la liste
  `range(0,72)` de SPACE55 — il faudra étendre cette liste à `range(0,80)` côté sweep
  (ou accepter les tags tels quels, `canon()` ne les rejette pas).

## 5. 24 tags F55 prêts au sweep (24/24 parse + canon stable, 24 uniques)

Exits figés `P2.50_Q8.00_TR0`, `A14_V0_R0_O0.50` ; `T25/t25` partout où le gène n'est pas
lu (canon). `look` = H4, `look2` = M30, `rev` = M5. **Idées de paires à 1 gène** :
A1↔A2 (hold), A1↔A3 (72 bas vs 73 haut), A1↔E4 (dir), B1↔B2 (hold),
B1↔E1 (look2), D1↔D2 (rev 72 vs 78), C1↔E2 (hold), C3↔? ; contrôle interne = la paire
doit avoir R(dir opposé) < 0.

| # | tag | rôle |
|---|---|---|
| A1 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H48` | base : H4 id0 t20 + M30 id65 t50 + **M5 bbw_rel bas (72)** |
| A2 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H96` | A1 hold H96 |
| A3 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X73_P2.50_Q8.00_TR0_H48` | A1 **X72→X73** (bbw haut, contrôle négatif) |
| A4 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X77_P2.50_Q8.00_TR0_H48` | A1 **X72→X77** (dhh100 haut) |
| A5 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H48` | A1 **X72→X78** (cp bas) |
| A6 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X79_P2.50_Q8.00_TR0_H48` | A1 **X72→X79** (lw bas) |
| B1 | `F55_L74_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | base : **H4 did bas (74)** + M30 id65 + M5 id1 t20 |
| B2 | `F55_L74_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | B1 hold H96 |
| B3 | `F55_L75_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | B1 **L74→L75** (h4_e50_200 bas) |
| B4 | `F55_L75_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | B3 hold H96 |
| B5 | `F55_L76_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | B1 **L74→L76** (e50_200 haut, contrôle) |
| C1 | `F55_L74_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H48` | **L74 × X72** (did bas + bbw bas) |
| C2 | `F55_L74_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X77_P2.50_Q8.00_TR0_H48` | **L74 × X77** (did bas + dhh100) |
| C3 | `F55_L74_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H48` | **L74 × X78** (did bas + cp bas) |
| C4 | `F55_L75_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X79_P2.50_Q8.00_TR0_H48` | **L75 × X79** (e50_200 bas + lw bas) |
| C5 | `F55_L76_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X73_P2.50_Q8.00_TR0_H48` | **L76 × X73** (double contrôle haut) |
| D1 | `F55_L0_l1_T30_t20_R0_V0_S14_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H96` | base session : H4 id0 t30 + M30 id1 + **X72** + **S14** |
| D2 | `F55_L0_l1_T30_t20_R0_V0_S14_D1_A14_O0.50_X78_P2.50_Q8.00_TR0_H96` | D1 **X72→X78** (cp bas) |
| D3 | `F55_L0_l1_T30_t20_R0_V0_S0_D1_A14_O0.50_X77_P2.50_Q8.00_TR0_H48` | D1 hors S14 : **X77** |
| E1 | `F55_L74_l1_T20_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | **L74** + M30 id1 t20 + M5 id1 |
| E2 | `F55_L74_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X77_P2.50_Q8.00_TR0_H96` | C2 hold H96 |
| E3 | `F55_L75_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H48` | **L75** × X72 |
| E4 | `F55_L0_l65_T20_t50_R0_V0_S0_D2_A14_O0.50_X72_P2.50_Q8.00_TR0_H48` | A1 **D1→D2** (contre-épreuve short) |
| E5 | `F55_L10_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X72_P2.50_Q8.00_TR0_H48` | **H4 id10** (close<EMA200−1ATR) + M30 id65 + **X72** |

### Règle de décision (reprise de W1 §5)

Garder un tag seulement si, sur les **deux fenêtres** (C = 2012.03–2018.01 **et**
SEL+B = 2019.01–2026.09), `R > 0` avec `t ≥ 1.5` dans les deux et `n ≥ 150`/fenêtre ;
classer sur `R/dd` ; scorer sur `R` (jamais `net_R`). Exclure XAUUSD des tags LONG.
