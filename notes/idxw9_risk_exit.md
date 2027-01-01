# W9 — RISQUE & SORTIE sur indices : moteur Python + variante MQL5 compilée

Périmètre : **indices seulement**, fenêtre **C = 2012-2017** (le M5 local `duka_m5` / `fill_<SYM>.csv`
ne couvre que C ; `fill_ESPIDXEUR.csv` = 178 258 barres M5 identiques à `duka_m5/ESPIDXEUR`).
Aucun run MT5, aucun pod, aucun fichier existant modifié, 1 process numpy (~0.6 Go de RAM).
Livrables : `scripts/idxw9_engine.py` (moteur), `scripts/idxw9_study.py` (balayage complet, ~100 s),
`scripts/idxw9_report.py` (tables), `results/idxw9_all.json` / `idxw9_trailA.json` / `idxw9_pool.json`,
la variante compilée `MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W9_trailplus.mq5` + `.ex5` + `.log`.

## 0. Résumé en 8 lignes

1. Le moteur reproduit W4 au trade près (ESPIDXEUR A baseline : n=150 vs 151, R=+25.19 vs +24.19,
   dd **14.62** identique) ; les chiffres restent **relatifs (mêmes entrées, même moteur)**.
2. **Ce qui coupe le drawdown sans tuer R, ce sont les trails** : `TR1227` (= id23 : trail
   2.0xATR armé à MFE≥0.5R) fait passer le pool 13 indices A13 de dd 94.6 à **34.3 R** pour R
   380.8→363.0 (**R/dd 4.03 → 10.59**, t 4.33→5.51) ; `TR1106` (trail 1.5xSL, A13 sl1.5/tp12/h48)
   donne **R=+642.9, dd 47.8, R/dd 13.46, t=6.04**.
3. Sur les codes **déjà** supportés par le template, les meilleurs sont `TR1227/id23`, `TR7`,
   `TR1106`, `TR1207`, `TR1205`, `TR47`, et `TR2603` (BE-temps après 8 barres) — tous dans `SPACE55`.
4. Les **nouveaux codes** `48..57` (trail ATR pur 1.2/1.5/2.2/2.5/3.0 ATR, et hybride
   « BE après 8 barres + trail ») améliorent B13 : `TR54` (BE8 + ATR1.0) → R/dd **4.73** (sl1.5/tp12/h48)
   vs 1.18 base ; `TR50` (ATR1.2) → 3.84 ; et A13 `TR48` (ATR3.0) → 8.57.
5. **Supprimer le TP** (Q=0.00, seulement valide dans la variante) améliore encore : A13 `TR1227`
   R/dd 10.59 → **12.27** ; B13 `TR1205` 3.23 → **4.10**.
6. **Sorties de session/horaire** : couper les règles du template (`crossed` + `sameDayClose 21h`)
   augmente R (+32 % A13, +24 % B13) sans baisser dd → R/dd 4.03→5.23 (A13), 1.11→1.21 (B13) ;
   `hour19/20` ne coupe vraiment le dd que sur B13 (1.11→1.38). `hold48` seul : A13 R/dd 6.59.
7. **Sorties sur retour sous EMA** (10/20/50/200) : REFUTÉES — elles détruisent le R (A13 380.8→101-160,
   B13 85→1-13) ; elles ne coupent le dd qu'en tuant l'edge.
8. **Réduction de taille par volatilité** (1/ATR^p vs ATR moyen 288, planchers 0.3-0.5) : REFUTÉE en
   R/dd (A13 4.03→3.11-3.33 ; B13 1.11→0.79-0.99) ; seul un frein de série (`dd_brake` : taille /2
   après 2 pertes) est neutre sur B13 (R/dd 1.11→1.57, R inchangé) mais coûte 36 % de R sur A13.

---

## 1. Moteur, entrées, validation

- **Données** : `C:/EAFarm/fill_<SYM>.csv` (time,open,high,low,close,vol/spread) pour 13 indices :
  ESPIDXEUR, USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, EUSIDXEUR, FRAIDXEUR, XAUUSD, USA30IDXUSD,
  HKGIDXHKD, JPNIDXJPY, CHEIDXCHF, AUSIDXAUD, GBRIDXGBP. Couverture : 2012-01 (ESP, XAU) ou 2013-01
  (les autres), HKG 2014-01 → 2017-12-30. Warm-up : 40 j + ATR>1e-4*prix + >314 barres exclus
  (retire 1 trade de jan-2012 sur ESPIDXEUR → n 151→150).
- **Sorties portées à l'identique** de `StepVirtuals`/`UpdateTrail` (template l. 1073-1220) :
  SL = sl×ATR(entrée), TP = tp×ATR(entrée), SL avant TP, gap = fill à l'open ; hold (InpMaxBars),
  `crossed` (changement de jour vs vT0), `sameDayClose` (h≥21 & entrée h<21) ; une position à la fois
  par symbole ; **tous les codes `InpTrail` 1..47 et `1000+kind*100+a*10+q`** (kinds 1,2,3,4,5,6,7,8,
  12,13,14,15,16 ; 33-35 = SAR, 39-44/9/10/11 = VWAP volume non portés — pas de tick volume dans
  les fills). Features : EMA(10/20/50/200), SMA10, BB(10,2.0), HH20/LL20, LL(5..40), ATR Wilder14.
- **3 formats d'entrée** (règles réelles du template) :
  - **A** = ESPIDXEUR `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62` (le gagnant, 161 evts) ;
  - **A13** = même règle L10 (H4 survente EMA200) + M30 atrHi>1.25 + M5 `X62` ALMA cross, sur les 13
    indices, long only, 1 position/symbole puis trades poolés par date (4 784 evts) ;
  - **B13** = porte H4 `look=10` seule (transition False→True = survente EMA200), long, 13 indices
    poolés (1 534 evts).
- **Validation (régression)** : A ESPIDXEUR, sl2.5/tp8/h96/trail0 → n=150, R=+25.19, dd=14.62,
  R/dd=1.72, t=1.34 (W4 : n=151, R=24.19, dd 14.62, R/dd 1.66, t 1.29 — écart = 1 trade de warm-up).
  USA500 B13 : n=103, R=+14.08, dd=18.95 = W4 (106 / 14.08 / 18.95). Les chiffres restent donc
  **des comparaisons relatives dans le simulateur** (recompute ~1.4× plus d'entrées que MT5, cf. W4 §0).

## 2. Trails existants (InpTrail 1..47 et 1000+c) : ce qui coupe le dd sans tuer R

Baselines : **A13** sl2.5/tp8/h96 → n=4036, R=+380.8, dd=94.6, R/dd 4.03, t=4.33.
**B13** sl2.5/tp8/h96 → n=1518, R=+85.3, dd=77.1, R/dd 1.11, t=1.52.
(ESPIDXEUR A seul : n=150, R=+25.19, dd=14.62, R/dd 1.72.)

| code | logique UpdateTrail | A13 sl2.5/tp8/h96 | A13 sl1.5/tp12/h48 | B13 sl2.5/tp8/h96 | B13 sl1.5/tp12/h48 |
|---:|---|---|---|---|---|
| 0 | aucun trail (base) | 4036 / +380.8 / 94.6 / **4.03** | 4441 / +659.0 / 73.2 / **9.01** | 1518 / +85.3 / 77.1 / **1.11** | 1534 / +105.0 / 89.3 / **1.18** |
| **1227** (=id23) | peak−2.0×ATR après MFE≥0.5R | 4519 / +363.0 / 34.3 / **10.59** | 4679 / +542.9 / 54.7 / **9.93** | 1534 / +62.5 / 34.0 / **1.84** | 1534 / +85.9 / 54.5 / **1.58** |
| **7** | peak−0.75×SL après MFE≥0.5R | 4485 / +368.1 / 35.1 / **10.49** | 4708 / +331.9 / 90.2 / 3.68 | 1530 / +68.2 / 31.8 / **2.14** | 1534 / +115.0 / 38.0 / **3.03** |
| **1106** | peak−1.5×SL (P=1.5 slD, A=0) | 4211 / +468.2 / 57.7 / **8.11** | 4617 / +642.9 / 47.8 / **13.46** | 1527 / +79.2 / 49.3 / 1.61 | 1534 / +69.6 / 51.7 / 1.35 |
| **1207** | peak−2.0×ATR (A=0) | 4690 / +296.2 / 35.1 / **8.43** | 4695 / +549.4 / 55.1 / **9.97** | 1534 / +40.5 / 30.6 / 1.32 | 1534 / +85.5 / 47.8 / **1.79** |
| **1205** | peak−1.0×ATR (A=0) | 4762 / +139.5 / 35.5 / 3.93 | 4763 / +248.2 / 60.2 / 4.13 | 1534 / +61.2 / 18.9 / **3.23** | 1534 / +137.7 / 29.7 / **4.64** |
| **47** | HH20−2.0×ATR après MFE≥1R | 4332 / +338.1 / 47.4 / 7.13 | 4641 / +538.7 / 47.9 / **11.26** | 1532 / +66.1 / 50.6 / 1.31 | 1534 / +77.4 / 68.1 / 1.14 |
| 20 (id20) | peak−0.5×ATR après MFE≥0.5R | 4576 / +253.4 / 35.8 / 7.07 | 4720 / +332.2 / 63.7 / 5.22 | 1534 / +83.2 / 29.0 / 2.87 | 1534 / +126.7 / 33.8 / 3.75 |
| 21 (id21) | peak−1.0×ATR après MFE≥0.5R | 4566 / +266.0 / 37.7 / 7.05 | 4717 / +340.7 / 67.0 / 5.09 | 1534 / +82.9 / 27.2 / 3.05 | 1534 / +140.0 / 35.1 / 3.98 |
| **2603** | BE-temps : SL=entrée après 8 barres | 4574 / +268.9 / 57.6 / 4.67 | 4652 / +471.0 / 76.7 / 6.14 | 1529 / +30.7 / 33.5 / 0.92 | 1534 / +36.3 / 60.0 / 0.60 |
| 2604 | BE-temps après 10 barres | 4554 / +309.9 / 61.4 / 5.05 | 4638 / +508.0 / 85.0 / 5.98 | 1528 / +19.6 / 36.1 / 0.54 | 1534 / +31.3 / 62.0 / 0.51 |
| 45/46 | HH20−2×ATR (A=0) / (A=0.5) | 4751 / +117.0 / 37.5 / 3.12 | 4752 / +227.1 / 57.2 / 3.97 | 1534 / +22.5 / 26.1 / 0.86 | 1534 / +64.9 / 38.5 / 1.68 |
| 16 | peak−0.5×ATR après MFE≥1R (t=16) | 4384 / +266.5 / 44.0 / 6.05 | 4664 / +426.9 / 52.2 / 8.19 | 1532 / +73.4 / 48.6 / 1.51 | 1534 / +107.3 / 57.4 / 1.87 |
| 22 | peak−1.5×ATR après MFE≥0.5R | 4542 / +268.2 / 37.8 / 7.09 | 4703 / +396.5 / 65.1 / 6.09 | 1534 / +66.4 / 26.1 / 2.54 | 1534 / +108.9 / 40.1 / 2.71 |

(le détail de tous les codes scannés — 156 codes × 3 bases sur ESPIDXEUR A — est dans
`results/idxw9_trailA.json` §scanA ; le pool dans `idxw9_all.json` §pool.)

Sur ESPIDXEUR A seul (sl2.5/tp8/h96), les meilleurs R/dd sont : `2603` (n158, R+27.03, dd 6.11,
R/dd **4.42**), `7` (R+24.56, dd 5.67, 4.33), `23/1227` (R+18.39, dd 5.43, 3.39), `2410` (BE après MFE≥0.25R :
22.14 / 6.66 / 3.32), `1207` (16.17 / 5.80 / 2.79), `1106` (R+33.26, dd 11.22, 2.96).

**Lecture** : le levier n'est pas le SL ni le TP mais **le trail armé tôt** (dès MFE≥0.5R pour
`1227`/`7`/`20-22`, ou immédiat pour `1106`/`1205`/`1207`) et **le passage à break-even par le temps**
(`2603` : 8 barres). `1227` et `7` coupent dd de 63 % en gardant 95 % du R sur A13 (t 4.3→5.5) ; sur
B13 `1205`/`21`/`7` coupent dd de 55-65 % en gardant ~100-160 % du R.

### Par année (R, 2013→2017 ; 2012 partiel exclu du détail mais compté dans le total)

| config | n | R total | dd | R/dd | 2013 | 2014 | 2015 | 2016 | 2017 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A13 base sl2.5 tp8 h96 | 4036 | +380.8 | 94.6 | 4.03 | +92.7 | +125.1 | −15.3 | +136.3 | +20.7 |
| A13 TR1227 | 4519 | +363.0 | 34.3 | 10.59 | +92.8 | +154.2 | +49.0 | +53.5 | −6.5 |
| A13 TR1205 | 4762 | +139.5 | 35.5 | 3.93 | +81.6 | +38.5 | −16.0 | +20.4 | +8.2 |
| A13 sl1.5 tp12 h48 TR1106 | 4617 | +642.9 | 47.8 | 13.46 | +235.3 | +250.0 | +83.1 | +67.6 | −4.4 |
| A13 sl1.5 tp12 h48 TR1207 | 4695 | +549.4 | 55.1 | 9.97 | +217.0 | +193.1 | +57.5 | +59.1 | +3.5 |
| B13 base sl2.5 tp8 h96 | 1518 | +85.3 | 77.1 | 1.11 | −12.3 | +66.7 | −42.4 | +34.1 | +51.4 |
| B13 sl1.5 tp12 h48 TR54 (new) | 1534 | +138.2 | 29.2 | 4.73 | +7.4 | +36.2 | +3.3 | +60.3 | +30.2 |
| B13 sl1.5 tp12 h48 TR1205 | 1534 | +137.7 | 29.7 | 4.64 | +7.0 | +35.8 | +2.9 | +61.0 | +30.2 |
| B13 sl2.5 tp8 h96 TR54 (new) | 1534 | +61.5 | 18.6 | 3.30 | +0.1 | +15.7 | −1.3 | +29.6 | +17.9 |
| B13 sl2.0 tp12 h96 id20 | 1534 | +122.4 | 23.7 | 5.16 | +23.0 | +45.2 | +2.2 | +31.6 | +18.2 |

**Signal net** : le gain d'exit n'est pas un gain d'année unique ; 2015 (l'année qui tue A13 base,
−15.3 R) passe à +49 R avec TR1227 et +83 R avec TR1106 ; B13 base perd −42 en 2015, TR54/TR1205
la ramènent à +3. Seule 2017 reste fragile partout (−5 à −10 R sur A13).

## 3. Nouveaux codes de trail (variante MQL5 `48..57`) et suppression du TP

Définis dans `AXIS_V5_W9_trailplus.mq5` (UpdateTrail) — table existante : kind2 plafonne à 2.0 ATR,
ids 16-23 n'arment qu'après MFE≥0.5/1.0R :
- `48..52` : trail ATR pur, armé au 1er tick (`peak ∓ K×ATR1`), K = **3.0 / 2.5 / 1.2 / 1.5 / 2.2** ATR ;
- `53..57` : hybride **BE après 8 barres + trail** (`max(BE, peak−K×ATR)`), K = 2.0 / 1.0 / 2.5 / 1.0×SL / 3.0.

| code | logique | A13 sl2.5/tp8 | A13 sl1.5/tp12/h48 | B13 sl2.5/tp8 | B13 sl1.5/tp12/h48 | B13 sl2.0/tp12/h96 |
|---:|---|---|---|---|---|---|
| 48 | ATR 3.0 | R+361.7 dd42.2 **8.57** | R+581.9 dd55.9 **10.42** | 59.8/1.46 | 71.4/1.06 | 90.9/1.79 |
| 49 | ATR 2.5 | R+292.9 dd43.0 6.81 | R+563.6 dd53.2 **10.59** | 39.5/1.04 | 88.8/1.41 | 73.5/1.56 |
| 50 | ATR 1.2 | R+143.8 dd42.6 3.38 | R+259.7 dd71.2 3.65 | 59.3/**2.54** | 135.7/**3.84** | 98.3/3.59 |
| 51 | ATR 1.5 | R+190.5 dd39.6 4.81 | R+337.6 dd69.7 4.84 | 59.4/2.39 | 130.4/3.65 | 97.3/3.37 |
| 52 | ATR 2.2 | R+305.8 dd37.4 8.19 | R+546.8 dd53.7 10.19 | 28.7/0.81 | 68.2/1.27 | 58.4/1.37 |
| 53 | BE8+ATR2.0 | R+259.2 dd35.7 7.25 | R+467.3 dd61.9 7.55 | 39.8/1.40 | 94.1/2.28 | 74.0/2.21 |
| **54** | **BE8+ATR1.0** | R+134.5 dd35.3 3.81 | R+234.5 dd59.7 3.93 | 61.5/**3.30** | 138.2/**4.73** | 99.5/4.43 |
| 55 | BE8+ATR2.5 | R+256.2 dd37.9 6.76 | R+476.9 dd58.4 8.17 | 31.6/1.15 | 82.5/1.85 | 62.7/1.84 |
| 56 | BE8+SL1.0 | R+283.0 dd35.5 7.97 | R+337.0 dd56.9 5.92 | 29.5/1.14 | 137.7/4.72 | 78.3/2.63 |
| 57 | BE8+ATR3.0 | R+261.1 dd41.0 6.36 | R+464.7 dd60.8 7.64 | 35.6/1.20 | 71.4/1.51 | 61.9/1.67 |

**Sans TP** (`InpTPMult<=0`, `Q0.00` — dégénéré dans le template actuel, supporté par la variante) :
| config sl2.5/h96 | A13 n/R/dd/rdd | B13 n/R/dd/rdd |
|---|---|---|
| TR0 tp8 (réf) | 4036 / +380.8 / 94.6 / 4.03 | 1518 / +85.3 / 77.1 / 1.11 |
| TR0 **noTP** | 3961 / +589.0 / 97.9 / **6.02** | 1518 / +110.5 / 86.3 / 1.28 |
| TR1227 tp8 (réf) | 4519 / +363.0 / 34.3 / 10.59 | 1534 / +62.5 / 34.0 / 1.84 |
| **TR1227 noTP** | 4517 / +388.0 / 31.6 / **12.27** | 1534 / +82.5 / 35.4 / 2.33 |
| **TR1205 noTP** | 4762 / +154.1 / 34.4 / 4.48 | 1534 / +76.7 / 18.7 / **4.10** |
| TR54 noTP | 4721 / +272.5 / 34.4 / 7.92 | 1534 / +52.0 / 28.4 / 1.83 |

Le TP 8/12 coupe donc des gagnants sur indices ; sans TP + trail 1227 le R/dd A13 monte à 12.27.
(À vérifier MT5 : `InpTPMult=0` actuel sort à 0 R sur la 1re barre — inutilisable avant la variante.)

## 4. Sorties de session, horaires, retour EMA, hold

**A13** (base sl2.5/tp8/h96, tr0) : | **B13** :
| sortie | A13 n/R/dd/rdd/t | B13 n/R/dd/rdd/t |
|---|---|---|
| template (crossed + sameDayClose 21h) | 4036 / +380.8 / 94.6 / 4.03 / 4.33 | 1518 / +85.3 / 77.1 / 1.11 / 1.52 |
| sans session (hold seul) | 3901 / +502.9 / 96.1 / **5.23** / 5.32 | 1503 / +105.9 / 87.5 / 1.21 / 1.64 |
| crossed seulement | 3951 / +441.3 / 95.6 / **4.62** / 4.91 | 1514 / +98.2 / 80.5 / **1.22** / 1.70 |
| sameDayClose seulement | 3999 / +407.1 / 94.4 / 4.31 / 4.42 | 1513 / +77.0 / 82.5 / 0.93 / 1.24 |
| sortie h≥19 | 4144 / +369.3 / 104.2 / 3.54 / 4.11 | 1520 / +74.1 / 53.8 / **1.38** / 1.24 |
| sortie h≥20 | 4069 / +402.6 / 95.6 / 4.21 / 4.48 | 1525 / +70.7 / 52.8 / **1.34** / 1.24 |
| sortie h≥21 | 4003 / +412.9 / 92.7 / 4.45 / 4.49 | 1513 / +65.4 / 85.7 / 0.76 / 1.06 |
| sortie h≥22 | 3962 / +461.0 / 93.3 / **4.94** / 5.01 | 1509 / +70.9 / 84.2 / 0.84 / 1.12 |
| hold48 (template) | 4265 / +393.5 / 59.7 / **6.59** / 4.79 | 1534 / +73.8 / 54.9 / **1.34** / 1.48 |
| hold48 + TR1227 | 4531 / +366.8 / 36.4 / **10.09** / 5.61 | 1534 / +44.9 / 35.9 / 1.25 / 1.27 |
| hold288 sans session | 3839 / +696.3 / 112.1 / 6.21 / 5.95 | 1435 / +129.5 / 93.5 / 1.39 / 1.81 |
| retour sous EMA10 | 4767 / +100.9 / 58.7 / 1.72 / 1.95 | 1534 / +12.0 / 17.6 / 0.68 / 0.62 |
| retour sous EMA20 | 4742 / +137.5 / 57.3 / 2.40 / 2.43 | 1534 / +1.2 / 21.8 / 0.05 / 0.06 |
| retour sous EMA50 | 4654 / +159.9 / 49.4 / 3.24 / 2.74 | 1534 / +13.4 / 19.1 / 0.70 / 0.74 |
| retour sous EMA200 | 4593 / +153.4 / 31.6 / 4.85 / 3.14 | 1534 / +11.5 / 23.8 / 0.48 / 0.54 |

ESPIDXEUR A seul : `crossed_only` R+29.39 (dd 14.62, rdd 2.01) vs template 25.19/14.62/1.72 ;
`none_overnight` 28.66/19.34/1.48 ; `hold48_ses` 15.05/13.39/1.12 ; `hold24_ses` 16.48/8.22/2.00 ;
retour EMA10/20/50/200 : R −0.55 / +2.80 / +4.89 / +6.48 (dd 6.4-11.0) — même verdict.
- La règle `sameDayClose` (21h) coûte ~+10 R sur A13 et +4 sur B13 ; `crossed` coûte ~+60 R (A13)
  et +13 (B13) mais protège du gap overnight. `none`/`crossed_only` = meilleurs R/dd simples,
  `hour19/20` = seul vrai coupe-dd sur B13 (dd 77→53).
- **Retour EMA = REFUTÉ** comme exit : coupe le dd uniquement parce que ça coupe l'edge (R −60 à −85 %).
- Le **hold** au-delà de 96 ne change presque rien avec les règles de session (elles ferment avant) ;
  `hold48` sans trail est un bon compromis (A13 dd 94.6→59.7, R +3 %).

## 5. Risque : sizing par volatilité (REFUTÉ) et frein de série

`atrr` = ATR(entrée) / moyenne ATR 288 barres ; `invvol` = clip(1/atrr^p, floor, 1.0) (réduit la taille
quand la vol est haute ; le R par trade est multiplié par ce facteur, dd recalculé sur la série
pondérée) ; `vol_shock` = 0.5 si atrr>1.25 ; `dd_brake` = taille /2 après 2 pertes consécutives,
retour à 1 après 2 gains.

| config (A13, sl2.5/tp8/h96) | R | dd | R/dd | | config (B13, idem) | R | dd | R/dd |
|---|---:|---:|---:|---|---|---:|---:|---:|
| aucun (réf) | +380.8 | 94.6 | **4.03** | | aucun (réf) | +85.3 | 77.1 | **1.11** |
| invvol p0.5 floor0.5 | +284.6 | 85.3 | 3.33 | | invvol p0.5 floor0.5 | +56.6 | 67.5 | 0.84 |
| invvol p1.0 floor0.5 | +255.0 | 77.5 | 3.29 | | invvol p1.0 floor0.5 | +48.3 | 60.9 | 0.79 |
| invvol p1.0 floor0.3 | +229.0 | 77.7 | 2.95 | | invvol p1.0 floor0.3 | +40.7 | 60.2 | 0.68 |
| vol_shock 1.25 (÷2) | +232.7 | 74.9 | 3.11 | | vol_shock 1.25 (÷2) | +53.6 | 54.2 | 0.99 |
| dd_brake floor0.5 | +244.5 | 52.6 | 4.65 | | dd_brake floor0.5 | +85.2 | 54.1 | **1.57** |
| TR1207 + invvol p1.0/f0.5 | +200.7 | 31.3 | 6.41 (vs 8.43) | | TR1207 + invvol p1.0/f0.5 | +32.6 | 25.9 | 1.26 (vs 1.32) |
| TR1207 + dd_brake | +167.7 | 21.1 | 7.95 (vs 8.43) | | TR1207 + dd_brake | +29.3 | 23.2 | 1.26 (vs 1.32) |

**Verdict : la réduction de taille par volatilité est REFUTÉE en R/dd** (elle coupe le dd mais coupe
plus de R ; idem sur ESPIDXEUR A : 1.72→1.60 sauf avec TR1207 où 2.79→3.25 car le dd est déjà petit).
Le `dd_brake` est neutre sur B13 (R inchangé, dd −30 %) mais sacrifie 36 % du R sur A13 → non retenu.
**Contrainte prop** : en R, `dd×0.30 %` donne p.ex. A13 base 28.4 % de dd total et **−6.0 % de pire
journée** (13 symboles à 0.30 % simultanément = exposition 3.9 %/jour) → un book 13 indices à 0.30 %
est hors 3 %/5 % par construction ; TR1227 ramène le dd à 10.3 % et la pire journée à −4.8 %, TR1205
B13 à −1.6 % (passe la journée). Le levier « prop » est donc bien le R/dd (trail), pas le sizing.

## 6. Variante MQL5 livrée et compilée

Fichier de travail (copie du template, template intact) :
`C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W9_trailplus.mq5` (+ `.ex5` 87 674 o, `.log`).
Compilation : `MetaEditor64.exe /compile:... /log:<path>` → log :
`Result: 0 errors, 2 warnings, 3738 ms elapsed` (les 2 warnings = `OrderSend` non testé, déjà
présents dans le template ; aucun `") : error "`), `.ex5` régénéré (14:50). `metaeditor.log` confirme
`AXIS_V5_W9_trailplus.mq5 - 0 errors, 2 warnings`.

Modifications (toutes **additives, défauts = comportement template inchangé** → les tags existants
doivent reproduire le contrôle sans changement) :
1. **`UpdateTrail`** : nouveau bloc `else if(t>=48 && t<=57)` — `48..52` trail ATR pur (3.0/2.5/1.2/
   1.5/2.2×ATR, armé au 1er tick) ; `53..57` BE-temps 8 barres + trail (2.0/1.0/2.5×ATR, 1.0×SL,
   3.0×ATR) via `MathMax/MathMin(BE, trail)` (symétrique long/short). Les codes 1..47 et 1000+c ne
   changent pas.
2. **Sortie de session** : nouveaux inputs `int InpSessExit=0;` (0=template crossed+sameDayClose21h,
   1=crossed seul, 2=aucune, 3=sortie horaire à `InpHourExit`) et `int InpHourExit=21;`.
   Dans `StepVirtuals` : `sessExit` remplace `crossed || sameDayClose`.
3. **TP désactivable** : `InpTPMult<=0` ⇒ pas de TP (condition `InpTPMult>0` dans StepVirtuals, et
   `r.tp` non posé dans `Open()`). Les tags Q>0 sont inchangés ; Q0.00 devient « sans TP » au lieu
   d'un exit 0 R immédiat (aucun tag SPACE55 n'utilise Q0.00).
4. **Tag étendu (optionnel, additif)** : `OnInit` lit `parts[16]` = `SE{n}` → `InpSessExit` et
   `parts[17]` = `HR{n}` → `InpHourExit` quand `np>=17/18`. Un tag à 16 champs reste identique.

Exemple de tags pour la variante (nouveaux comportements) :
- trail nouveaux codes : `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P1.50_Q12.00_TR54_H48`
  (le meilleur B13 : sim R/dd 4.73 ; A13 3.93), `..._P2.50_Q8.00_TR54_H96`, `..._P1.50_Q12.00_TR48_H48`
  (A13 10.42 / B13 1.06), `..._P1.50_Q12.00_TR50_H48` (B13 3.84), `..._P2.50_Q8.00_TR1227_H96` (déjà
  gene existant, marche aussi sur le template).
- sans TP : `..._P2.50_Q0.00_TR1227_H96` (**A13 12.27 / B13 2.33**), `..._P2.50_Q0.00_TR1205_H96`
  (B13 4.10), `..._P2.50_Q0.00_TR54_H96` (A13 7.92 / B13 1.83).
- session : `..._P2.50_Q8.00_TR0_H96_SE1` (crossed seul : A13 4.62 / B13 1.22),
  `..._P2.50_Q8.00_TR0_H96_SE2` (sans session : A13 5.23 / B13 1.21),
  `..._P2.50_Q8.00_TR0_H96_SE3_HR20` (sortie h≥20 : A13 4.21 / B13 1.34).
- À combiner au funnel : `TR1227`/`TR54` + `Q0.00` + `SE1` (non simulé ensemble).

## 7. Les 24 tags prêts (gènes EXISTANTS : hold/trail/sl/tp du template actuel)

Préfixe commun : `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_` ; chaque ligne ne diffère que par
`P{sl}_Q{tp}_TR{trail}_H{hold}`. Stats = simulateur W9 (A13 = pool 13 indices règle L10_X62, B13 =
pool 13 indices porte H4 look=10 ; fenêtre C 2012-2017). Format `n / R / dd / R/dd / t`.

| # | tag (suffixe) | description | A13 | B13 |
|---:|---|---|---|---|
| 1 | `P2.50_Q8.00_TR0_H96` | contrôle = config gagnante ESPIDXEUR L10_X62_R0 | 4036 / +380.8 / 94.6 / 4.03 / +4.33 | 1518 / +85.3 / 77.1 / 1.11 / +1.52 |
| 2 | `P2.50_Q8.00_TR1227_H96` | ATR-trail 2.0×ATR après MFE≥0.5R (= id23) | 4519 / +363.0 / 34.3 / **10.59** / +5.51 | 1534 / +62.5 / 34.0 / 1.84 / +1.73 |
| 3 | `P1.50_Q12.00_TR1227_H48` | idem base sl1.5 tp12 h48 | 4679 / +542.9 / 54.7 / 9.93 / +5.63 | 1534 / +85.9 / 54.5 / 1.58 / +1.66 |
| 4 | `P2.00_Q12.00_TR1227_H96` | idem base sl2.0 tp12 h96 | 4615 / +434.2 / 41.9 / 10.37 / +5.54 | 1534 / +78.9 / 36.9 / 2.14 / +1.86 |
| 5 | `P2.50_Q8.00_TR1205_H96` | ATR-trail 1.0×ATR (armé 1er tick) | 4762 / +139.5 / 35.5 / 3.93 / +3.18 | 1534 / +61.2 / 18.9 / **3.23** / +2.58 |
| 6 | `P1.50_Q12.00_TR1205_H48` | idem sl1.5 tp12 h48 | 4763 / +248.2 / 60.2 / 4.13 / +3.33 | 1534 / +137.7 / 29.7 / **4.64** / +3.29 |
| 7 | `P2.00_Q12.00_TR1205_H96` | idem sl2.0 tp12 h96 | 4762 / +193.8 / 41.7 / 4.65 / +3.46 | 1534 / +99.0 / 22.8 / **4.34** / +3.12 |
| 8 | `P2.50_Q8.00_TR7_H96` | trail 0.75R après MFE≥0.5R (id7) | 4485 / +368.1 / 35.1 / **10.49** / +5.52 | 1530 / +68.2 / 31.8 / 2.14 / +1.83 |
| 9 | `P1.50_Q12.00_TR7_H48` | idem sl1.5 tp12 h48 | 4708 / +331.9 / 90.2 / 3.68 / +4.27 | 1534 / +115.0 / 38.0 / 3.03 / +2.41 |
| 10 | `P2.00_Q12.00_TR7_H96` | idem sl2.0 tp12 h96 | 4607 / +361.9 / 47.8 / 7.57 / +5.03 | 1534 / +114.9 / 23.4 / **4.91** / +2.73 |
| 11 | `P2.50_Q8.00_TR1106_H96` | trail 1.5×SL (kind1 P=1.5) | 4211 / +468.2 / 57.7 / **8.11** / +5.74 | 1527 / +79.2 / 49.3 / 1.61 / +1.60 |
| 12 | `P1.50_Q12.00_TR1106_H48` | idem sl1.5 tp12 h48 | 4617 / +642.9 / 47.8 / **13.46** / +6.04 | 1534 / +69.6 / 51.7 / 1.35 / +1.25 |
| 13 | `P2.00_Q12.00_TR1106_H96` | idem sl2.0 tp12 h96 | 4397 / +583.7 / 62.5 / 9.34 / +6.13 | 1530 / +111.1 / 39.7 / 2.80 / +2.07 |
| 14 | `P2.50_Q8.00_TR1207_H96` | ATR-trail 2.0×ATR (W4 TR1207) | 4690 / +296.2 / 35.1 / 8.43 / +5.25 | 1534 / +40.5 / 30.6 / 1.32 / +1.34 |
| 15 | `P1.50_Q12.00_TR1207_H48` | idem sl1.5 tp12 h48 | 4695 / +549.4 / 55.1 / **9.97** / +5.76 | 1534 / +85.5 / 47.8 / 1.79 / +1.69 |
| 16 | `P2.00_Q12.00_TR1207_H96` | idem sl2.0 tp12 h96 | 4689 / +399.8 / 39.5 / **10.13** / +5.50 | 1534 / +74.1 / 37.0 / 2.00 / +1.90 |
| 17 | `P2.50_Q8.00_TR2603_H96` | BE-temps SL=entrée après 8 barres | 4574 / +268.9 / 57.6 / 4.67 / +3.74 | 1529 / +30.7 / 33.5 / 0.92 / +0.80 |
| 18 | `P2.50_Q8.00_TR2604_H96` | BE-temps après 10 barres | 4554 / +309.9 / 61.4 / 5.05 / +4.38 | 1528 / +19.6 / 36.1 / 0.54 / +0.47 |
| 19 | `P2.00_Q12.00_TR47_H96` | HH20−2×ATR après MFE≥1R (id47) | 4491 / +451.2 / 43.5 / **10.37** / +5.32 | 1533 / +97.1 / 50.0 / 1.94 / +1.99 |
| 20 | `P1.50_Q12.00_TR47_H48` | idem sl1.5 tp12 h48 | 4641 / +538.7 / 47.9 / **11.26** / +5.43 | 1534 / +77.4 / 68.1 / 1.14 / +1.50 |
| 21 | `P2.00_Q12.00_TR20_H96` | ATR-trail 0.5×ATR après MFE≥0.5R (id20) | 4659 / +274.0 / 43.3 / 6.34 / +4.66 | 1534 / +122.4 / 23.7 / **5.16** / +3.36 |
| 22 | `P2.00_Q12.00_TR21_H96` | ATR-trail 1.0×ATR après MFE≥0.5R (id21) | 4651 / +277.3 / 43.2 / 6.41 / +4.42 | 1534 / +124.4 / 25.9 / **4.81** / +3.18 |
| 23 | `P2.50_Q8.00_TR1227_H48` | trail 1227 + hold48 | 4531 / +366.8 / 36.4 / **10.09** / +5.61 | 1534 / +44.9 / 35.9 / 1.25 / +1.27 |
| 24 | `P2.50_Q8.00_TR0_H48` | hold48 seul (sans trail) | 4265 / +393.5 / 59.7 / **6.59** / +4.79 | 1534 / +73.8 / 54.9 / 1.34 / +1.48 |

Pour ESPIDXEUR seul (A), les mêmes tags #2/#8/#17/#24 donnent :
#1 contrôle R/dd 1.72 ; #2 (id23) n157 R+18.39 dd5.43 **3.39** ; #8 (id7) n155 R+24.56 dd5.67 **4.33** ;
#17 (TR2603) n158 R+27.03 dd6.11 **4.42** ; #24 (hold48) 15.05/13.39/1.12.
Tous ces tags sont dans `SPACE55` (canon() ne les modifie pas : 1227=k2 a2 q7, 1106=k1 a0 q6, 1207=k2
a0 q7, 1205=k2 a0 q5, 2603/2604=k16 q3/q4, 7/20/21/22/23/47 = ids directs).

## 8. Limites et ce qui reste

- Chiffres **fenêtre C seulement** (M5 local 2012-2017) et **moteur Python** : le juge reste le tester
  MT5 ; le recompute génère ~1.4× plus d'entrées que MT5 (W4 §0), donc les R/dd absolus ne sont pas
  transposables, seuls les écarts entre exits le sont.
- `A13`/`B13` sont des pools de 13 indices : le R/dd poolé suppose 13 positions simultanées ; le
  funnel MT5 juge par (tag, symbole). Les tags §7 sont à passer au funnel **tels quels** (gènes
  existants) ; les comportements nouveaux (§6) nécessitent `AXIS_V5_W9_trailplus.mq5`.
- Codes 33-35 (SAR), 39-44 (VWAP volume), 9-11 non portés (absence de tick volume / SAR non
  implémenté) — 9 ids non testés.
- Le **combinaison** `TR1227 + Q0.00 + SE1` et `TR54 + Q0.00` n'est pas simulée (simulé séparément :
  noTP, session, trail) ; premier test MT5 recommandé.
- 2017 reste négatif pour la plupart des configs A13 (−4 à −10 R) : l'edge ESPIDXEUR L10_X62_R0 est
  un edge C 2013-2016, pas 2017 ; aucun réglage d'exit ne crée d'edge sur XAUUSD (négatif dans les
  deux formats) ni sur HKG/AUS.
- Scripts : `idxw9_engine.py`, `idxw9_study.py`, `idxw9_report.py` ; JSON : `idxw9_all.json`,
  `idxw9_trailA.json`, `idxw9_pool.json` ; variante : `AXIS_V5_W9_trailplus.mq5/.ex5/.log`.
