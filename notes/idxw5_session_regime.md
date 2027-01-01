# W5 — Session / heure / jour / régime des indices (calendrier duka_m5) + corrélations + 24 tags

Mission W5. Lecture seule de `C:/EAFarm/duka_m5/*` (M5, 14 indices). **Aucun run MT5, aucun pod touché,
aucun fichier existant modifié.** Scripts créés : `scripts/idxw5_{cal,report,cond,condrep,extra,tags,
tagsrep,tags2,tags2rep,regime}.py`, cache chiffré sous `scripts/idxw5_cache/`.

---

## 0. Périmètre et méthode — À LIRE D'ABORD

- **`duka_m5` s'arrête au 2017-12-31** (`…/2017.csv` dernier fichier, dernière barre 2017-12-29).
  Il n'y a **aucune** donnée 2018-2026 en local : l'analyse porte donc **uniquement sur la fenêtre C
  du funnel (2012-03 → 2018-01, en pratique 2013-2017)**. Le `B` (2018, 2021-22) et le `SEL`
  (2019-2026) ne peuvent pas être vérifiés ici — c'est une limite dure, pas un oubli.
- Couverture réelle après nettoyage : 14 symboles (`USA500IDXUSD, USATECHIDXUSD, USA30IDXUSD,
  DEUIDXEUR, FRAIDXEUR, GBRIDXGBP, ITAIDXEUR, EUSIDXEUR, ESPIDXEUR, CHEIDXCHF, JPNIDXJPY,
  HKGIDXHKD, AUSIDXAUD, XAUUSD`), **2013-2017** pour tous ; `HKGIDXHKD` à partir de 2014 ;
  `ESPIDXEUR` et `XAUUSD` ont 1-2 ans de plus (2012 : 303 jours seulement → 8 845 obs, à ignorer).
  `USSC2000IDXUSD` **n'existe pas** dans duka_m5.
- Nettoyage : doublons supprimés, **barres plates (high==low) supprimées** — ce sont des barres
  de remplissage des heures fermées : 50 % du fichier 2013, 20 % du 2014 pour USA500, ~0 % après 2014.
  Les timestamps sont bien en **UTC** (le trou quotidien du flux suit la DST de New York).
- Mesure principale = **espérance de mouvement LONG** : `f1 = (close[i+12]/close[i] − 1) / ATR14(i)`,
  en unités ATR (12 barres M5 = 1 h), **fenêtre glissante sans saut de session** (`t[i+12]−t[i] ≤ 70 min`).
  `f4` idem 48 barres (4 h, même filtre), `f8` = 96 barres sans filtre (comme le hold EA qui porte
  l'overnight). Le prix d'entrée est le close de la barre i (≈ open de i+1 du EA).
- 1 observation = **symbole × jour × heure** (moyenne des barres de cette heure). n = 259 921 obs
  (2013-2017), **baseline : mean_f1 = +0.0373 ATR, hit 51.8 %** ; mean_f4 = +0.144, mean_f8 = +0.248.
  t = sur les obs individuelles (non chevauchantes à l'heure, les f4/f8 restent chevauchants).
- **Condition gCond** : ré-implémentées en numpy avec la convention exacte du template
  (`gCond(id, tf)` au temps t lit la dernière barre TF **clôturée**) : `gAtrS` = moyenne 14 TR,
  `gRsiS` = RSI « Cutler » 14 (celle du EA), EMA 20/50/200, positions 21/51 barres.
  `H4` et `M30` sont décalés d'une barre TF (bucket−1) comme `B(hE4_200,1)`.
  Périmètre : ids calculés = H4 {0,1,4,5,8,9,10,11,12,14,20,26,28}, M30 {0,1,4,5,8,9,16,28,54,55,64,66},
  M5 {4,5,8,9,26,27,28,29,54,55,64,66,67} (les ids 56-63 stoch-Z/HMA/ALMA ne sont pas reproduits ;
  `ADX` non plus → ids 6/7 absents).
- ⚠️ Piège payé : `np.convolve(x, ones(k)/k, mode="same")` avec **k pair regarde 6 barres dans le futur**
  (offset (k−1)//2) → un premier passage a produit des « edges » RSI de +1.4 ATR/h qui étaient
  purement du look-ahead. Tous les chiffres ci-dessous viennent de la version **causale** (`wavg`)
  après correction ; si quelqu'un refait ce calcul, vérifier ce point.

---

## 1. HEURE UTC — où est le mouvement long

Table (2013-2017, 14 symboles, 1 obs = sym×jour×heure ; `mean_f1` en ATR, `EW` = moyenne équipondérée
des 14 symboles) :

| h UTC | n obs | mean_f1 | t | hit% | mean\|f1\| | f4 | f8 | EW |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 5438 | **+0.150** | +4.47 | 52.4 | 2.19 | +0.267 | +0.514 | +0.188 |
| 1 | 7068 | +0.063 | +2.47 | 52.5 | 1.84 | +0.213 | +0.254 | +0.052 |
| 2 | 6881 | +0.019 | +0.94 | 51.0 | 1.50 | +0.387 | +0.195 | +0.052 |
| 3 | 6288 | −0.040 | −1.51 | 49.1 | 1.82 | +0.373 | +0.266 | +0.010 |
| 4 | 6181 | **+0.218** | +7.16 | 55.0 | 2.14 | +0.290 | +0.338 | +0.232 |
| 5 | 6796 | **+0.267** | +7.26 | 53.3 | 2.60 | +0.008 | +0.268 | +0.380 |
| 6 | 11184 | −0.006 | −0.22 | 49.6 | 2.42 | −0.074 | +0.096 | −0.004 |
| 7 | 15764 | **−0.081** | −4.17 | 48.4 | 2.13 | +0.014 | +0.152 | −0.080 |
| 8 | 16434 | −0.012 | −0.84 | 51.5 | 1.66 | +0.083 | +0.230 | −0.006 |
| 9 | 16637 | +0.010 | +0.73 | 51.5 | 1.57 | +0.115 | +0.330 | +0.014 |
| 10 | 16593 | **+0.093** | +6.13 | 52.3 | 1.75 | +0.176 | +0.448 | +0.098 |
| 11 | 16610 | +0.043 | +2.54 | 51.6 | 1.97 | +0.197 | +0.428 | +0.049 |
| 12 | 16718 | +0.022 | +1.14 | 50.8 | 2.32 | +0.199 | +0.439 | +0.025 |
| 13 | 16873 | +0.068 | +3.28 | 52.2 | 2.50 | +0.159 | +0.400 | +0.070 |
| 14 | 17012 | +0.039 | +2.23 | 52.4 | 2.00 | +0.152 | +0.280 | +0.036 |
| 15 | 14978 | +0.011 | +0.82 | 52.5 | 1.53 | +0.171 | +0.237 | +0.028 |
| 16 | 13802 | +0.026 | +1.89 | 53.0 | 1.45 | +0.178 | +0.279 | +0.028 |
| 17 | 13265 | **+0.160** | +9.07 | 54.5 | 1.75 | +0.058 | +0.341 | +0.178 |
| 18 | 12897 | +0.063 | +3.51 | 54.3 | 1.83 | −0.345 | +0.232 | +0.093 |
| 19 | 9192 | −0.055 | −2.39 | 51.2 | 1.88 | −0.443 | +0.170 | −0.098 |
| 20 | 3497 | **−0.092** | −2.49 | 48.4 | 1.72 | −0.273 | +0.312 | −0.077 |
| 21 | 1549 | −0.049 | −0.75 | 51.6 | 1.86 | +0.239 | +0.570 | −0.040 |
| 22 | 3330 | −0.019 | −0.41 | 49.5 | 2.07 | +0.256 | +0.678 | −0.050 |
| 23 | 4934 | −0.035 | −0.75 | 49.9 | 2.72 | +0.348 | +0.613 | −0.010 |

**Profil horaire de-moyenné par symbole** (moyenne des 14 symboles de `mean_f1(h) − mean_f1(sym)`),
pour séparer l'heure de la dérive 2013-2017 propre à chaque actif :

```
h      0     1     2     3     4     5     6     7     8     9    10    11    12    13    14    15    16    17    18    19    20    21    22    23
dev  +0.12 +0.01 +0.01 -0.05 +0.16 +0.27 -0.06 -0.11 -0.04 -0.02 +0.06 +0.00 -0.03 +0.03 +0.00 -0.00 +0.00 +0.14 +0.06 -0.03 -0.19 -0.15 -0.12 -0.07
```

Lecture :
- **Heures qui portent le drift long** : **4-5 UTC** (+0.16/+0.27), **17 UTC** (+0.14, t=9.1, hit 54.5 %),
  **0 UTC** (+0.12), **10 UTC** (+0.06), **18 UTC** (+0.06).
- **Heures qui le détruisent** : **20-23 UTC** (surtout 20 : −0.19 ; 21 : −0.15 ; 22 : −0.12 ; 23 : −0.07),
  **6-8 UTC** (−0.06/−0.11/−0.04) et 19 : −0.03. Le fuseau 19-22 UTC est **le pire du calendrier**.
- **Non, « USA500 long seulement 13-20 UTC » n'est PAS ce que dit la donnée.** USA500 par session :
  S0 (+0.064), S2 13-20 (+0.075), S14 16-02 (+0.061), S3 00-07 (+0.084), S10 06-13 (+0.049) :
  l'écart 13-20 vs tout est de +0.011 ATR. Ses meilleures heures sont 0 (+0.25), 4 (+0.27),
  17 (+0.16), 13 (+0.16), 10 (+0.15), 5 (+0.15) ; les seules négatives sont 20 (−0.00), 22 (−0.09),
  23 (−0.02). Idem USATECH, USA30, DEU, FRA, GBR : le pic est **4-5 UTC** (DEU +0.94, GBR +1.00 à 5 h !)
  et 0 UTC, pas la séance cash US. Ce qui est spécifique aux indices US c'est le **trou 19-22 UTC**
  (fermeture) et non un edge concentré 13-20.
- `mean|f1|` (vol) est élevé 12-13 h (2.3-2.5) et 23 h (2.7), bas 9 h (1.6) et 15-16 h (1.5) :
  l'heure règle surtout le **dénominateur** (ATR) et la fréquence des signaux, pas le signe.
- Par symbole (extraits, `mean_f1` par heure) :
  - USA500 : 4 (+0.27) 0 (+0.25) 17 (+0.16) 13 (+0.16) 10 (+0.15) 5 (+0.15) ; pires 22 (−0.09), 23 (−0.02), 19 (−0.02)
  - USATECH : 4 (+0.37) 0 (+0.26) 5 (+0.24) 10 (+0.18) 11 (+0.16) 17 (+0.13) ; pires 7 (−0.03), 6 (−0.03)
  - DEU : 5 (+0.94) 4 (+0.39) 0 (+0.31) 17 (+0.18) 6 (+0.15) ; pires 21 (−0.19), 20 (−0.14), 19 (−0.12)
  - GBR : 5 (+1.00) 4 (+0.44) 6 (+0.20) 17 (+0.18) ; pires 20 (−0.50), 21 (−0.45)
  - JPN : 17 (+0.27) 10 (+0.18) 6 (+0.13) 18 (+0.13) ; pires 22 (−1.00), 23 (−0.28)
  - XAUUSD : 21 (+0.40) 5 (+0.27) 1 (+0.23) 4 (+0.17) ; pires 7 (−0.27), 20 (−0.27), 6 (−0.22)
  - HKG : 17 (+0.25) 15 (+0.24) 10 (+0.15) 11 (+0.10) ; pires 19 (−0.40), 4 (−0.33)
  - AUS : 13 (+0.34) 22 (+0.27) 17 (+0.20) 14 (+0.18) 10 (+0.17) ; pires 20 (−0.16)
  - ESP/EUS/ITA/CHE : profils plats (|mean_f1| < 0.05), EUS/ESP/CHE négatifs 6-8 UTC.
  → **chaque indice a sa propre horloge (celle de sa place) ; aucune fenêtre unique ne les couvre tous.**

---

## 2. JOUR DE LA SEMAINE (0 = lundi)

| dow | n obs | mean_f1 | t | hit% | mean\|f1\| |
|---|---:|---:|---:|---:|---:|
| 0 lun | 50374 | +0.022 | +2.39 | 50.8 | 1.86 |
| 1 mar | 53044 | +0.049 | +5.40 | 51.6 | 1.90 |
| 2 mer | 53064 | +0.058 | +6.56 | 51.8 | 1.86 |
| 3 jeu | 52457 | +0.035 | +3.83 | 51.8 | 1.89 |
| 4 ven | 49520 | **+0.082** | +9.23 | 52.8 | 1.81 |
| 6 dim | 1474 | −0.084 | −1.27 | 48.2 | 2.08 |

Effet **faible et monotone** : vendredi > mercredi > mardi > jeudi > lundi ; le lundi est le seul jour
sous 51 % de hit (le week-end n'existe pas sur indices : 0 barre samedi, ~1 474 obs dimanche = XAU/AUS).
Pas de quoi en faire un filtre (le EA n'a pas d'input jour de toute façon ; c'est une info pour
l'interprétation, pas un levier).

---

## 3. SESSIONS `InpSess` 0..16 (table du template `SessionOk`)

Fenêtres exactes lues dans `AXIS_V5_OPT_TEMPLATE.mq5:132-154` (rappel : 0=aucun filtre, 16 = `h!=21`) :

| sess | fenêtre UTC | n obs | part% | mean_f1 | t | hit% | f4 | f8 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | toutes | 259921 | 100.0 | +0.0373 | +8.51 | 51.8 | +0.146 | +0.313 |
| 1 | 7-15 | 147619 | 53.3 | +0.0223 | +3.94 | 51.5 | +0.140 | +0.328 |
| **2** | **13-20** | 101516 | 41.2 | **+0.0439** | +6.57 | 52.7 | +0.126 | +0.283 |
| 3 | 0-7 | 65600 | 24.2 | +0.0450 | +4.67 | 50.9 | +0.132 | +0.229 |
| 4 | 4-21 | 225982 | 87.1 | +0.0388 | +8.35 | 51.9 | +0.118 | +0.303 |
| 5 | 7-19 | 196775 | 73.1 | +0.0309 | +6.46 | 52.0 | +0.132 | +0.309 |
| 6 | 8-19 | 181011 | 67.6 | +0.0407 | +8.27 | 52.3 | +0.145 | +0.322 |
| 7 | 12-21 | 119783 | 48.7 | +0.0396 | +6.28 | 52.5 | +0.143 | +0.311 |
| 8 | 13-22 | 106395 | 44.2 | +0.0406 | +6.15 | 52.6 | +0.135 | +0.306 |
| 9 | 0-11 | 131874 | 48.0 | +0.0392 | +6.43 | 51.3 | +0.138 | +0.293 |
| **10** | **6-13** | 126813 | 45.4 | **+0.0188** | +2.94 | 51.1 | +0.116 | +0.325 |
| **11** | **14-19** | 81146 | 31.8 | **+0.0446** | +6.41 | **53.0** | +0.125 | +0.258 |
| 12 | 8-17 | 158922 | 58.0 | +0.0444 | +8.46 | 52.2 | +0.155 | +0.342 |
| 13 | 0-8 | 82034 | 30.2 | +0.0336 | +4.08 | 51.0 | +0.122 | +0.229 |
| **14** | **16-1** | 74972 | 32.6 | **+0.0456** | +5.73 | 52.6 | +0.167 | +0.332 |
| 15 | 6-20 | 211456 | 80.7 | +0.0269 | +5.70 | 51.8 | +0.116 | +0.298 |
| 16 | h≠21 | 258372 | 98.5 | +0.0378 | +8.61 | 51.8 | +0.146 | +0.309 |

- Les meilleures fenêtres larges sont **S2 (13-20), S11 (14-19), S12 (8-17), S14 (16-01), S3 (0-7)** ;
  les pires **S10 (6-13 : +0.019, t 2.9)** et **S1 (7-15 : +0.022)**. Écart max ~+0.026 ATR/h entre la
  meilleure et la pire → **le filtre session joue sur ~+0.02 ATR/heure en moyenne inconditionnelle**,
  soit 0.5× l'écart-type d'une barre : c'est un levier de second ordre pour le drift brut.
- `S16 (h≠21)` : +0.0378 vs S0 +0.0373 pour 1.5 % de barres en moins → exclure l'heure 21 ne coûte
  rien (et évite le rollover), voir §4.
- Par symbole (mean_f1 par session) :

| sym | S0 | S2 13-20 | S11 14-19 | S14 16-01 | S10 6-13 | S8 13-22 | S1 7-15 | S12 8-17 | S3 0-7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| USA500 | +0.064 | +0.075 | +0.050 | +0.061 | +0.049 | +0.071 | +0.058 | +0.071 | +0.084 |
| USATECH | +0.072 | +0.044 | +0.033 | +0.057 | +0.064 | +0.044 | +0.068 | +0.078 | **+0.095** |
| USA30 | +0.069 | +0.068 | +0.039 | +0.051 | +0.047 | +0.066 | +0.052 | +0.067 | **+0.125** |
| DEU | +0.056 | +0.033 | +0.050 | +0.059 | +0.016 | +0.027 | +0.007 | +0.029 | **+0.176** |
| FRA | +0.048 | +0.017 | +0.036 | +0.060 | +0.012 | +0.015 | +0.008 | +0.038 | **+0.119** |
| GBR | +0.046 | +0.022 | +0.034 | +0.001 | +0.036 | +0.008 | +0.013 | +0.032 | **+0.183** |
| JPN | +0.034 | +0.088 | **+0.094** | +0.009 | +0.074 | +0.042 | +0.059 | +0.085 | +0.009 |
| HKG | +0.032 | +0.003 | −0.015 | +0.037 | +0.064 | +0.003 | +0.052 | +0.061 | +0.007 |
| AUS | +0.070 | +0.149 | +0.117 | +0.061 | +0.088 | **+0.156** | +0.095 | +0.115 | +0.007 |
| XAU | −0.019 | −0.053 | −0.026 | +0.023 | −0.105 | −0.028 | −0.074 | −0.038 | +0.019 |
| ESP | +0.005 | +0.040 | +0.027 | +0.074 | −0.003 | +0.040 | −0.003 | +0.012 | −0.098 |
| EUS | −0.002 | +0.018 | +0.024 | +0.044 | −0.019 | +0.018 | −0.002 | +0.019 | −0.167 |
| CHE | +0.028 | +0.089 | +0.110 | +0.147 | −0.021 | +0.089 | +0.006 | +0.049 | −0.187 |
| ITA | +0.029 | +0.023 | +0.013 | – | +0.033 | +0.023 | +0.029 | +0.046 | −0.201 |

→ **OUI à une session pour les indices US/EU : la nuit 0-7 UTC.** Pour USA500/DEU/FRA/GBR/ESP/EUS/CHE
`S3 (0-7)` est la meilleure fenêtre (+0.08 à +0.18) et `S10 (6-13)` la pire (−0.02 à +0.05).
Pour JPN/AUS/CHE c'est **S11/S2** ; pour HKG S10/S12. XAU est le seul à préférer 16-01.

---

## 4. ROLLOVER 21-22 UTC

- Le **trou quotidien du flux** (barres manquantes, USA500 et DEU) : en **hiver 21:00-22:00 UTC**,
  en **été 20:00-21:00 UTC** (comptages mensuels USA500 : barres h20 = 1179–1240 en jan/fév/nov/déc
  vs 302–444 en avr-oct ; h21 = 400–449 en jan/fév vs 53–186 en été ; h22 = 57–62 en jan vs 295–528
  en été). Le seul paysage 2015-2017 diffère de 2013-2014 (le flux s'arrêtait une heure plus tôt :
  USA500 h21 = 805/915 barres en 2013/2014 → 383/97/38 en 2015/2016/2017 ; h22 = 1185/1634 → 289/0/0).
  **`InpSess=16` (h≠21) est cohérent** avec ce calendrier, mais le trou est 20-21 en été : si on veut
  vraiment éviter le rollover, **exclure 20 à 22 UTC** (aucun InpSess ne le fait ; S2 13-20 s'en approche).
- Espérance LONG à 1 h autour du rollover (tous symboles) : h20 **−0.092** (t −2.49), h21 **−0.049**,
  h22 −0.019, h23 −0.035. Mais **f8 (hold 8 h, gaps inclus) à 21/22/23 = +0.570/+0.678/+0.613**
  vs +0.313 en moyenne : la nuit paie, la 1re heure après le trou ne paie pas.
- **Gaps de session** (25 311 trous >15 min, `scripts/idxw5_cache/gaps.npz`) : rendement moyen du gap
  **+0.157 ATR** (médiane +0.008, |gap| moyen 2.45 ATR). Par heure de fermeture : h0=20 → **+0.264**
  (n=6 285, fermeture US 20-21 UTC), h0=19 → +0.064 (n=4 522, fermeture EU 19-20), h0=15 → +0.272
  (n=2 052, fermeture 15-16), h0=3 → +0.047 (n=928, HKG), h0=12 → −0.383 (n=275, fermeture HKG midi).
  Par heure d'ouverture : **h1=6/7/8 → +0.199/+0.247/+0.297** (n=5067/4768/1336) = le gap d'ouverture
  Europe est haussier 2013-2017.
  → une partie du drift 4-5 UTC est **récupérée par le gap 6 UTC**, pas par un mouvement continu :
  entrer à 4-5 UTC et sortir avant 6 h ne capture qu'une fraction.
- Rollover par symbole (mean_f1 h20/h21) : USA500 +0.30/– ; USATECH +0.19/– ; USA30 +0.27/– ;
  DEU −0.14/−0.19 ; FRA −0.44/−0.21 ; GBR −0.50/−0.45 ; JPN +0.06/−0.02 ; HKG —/– ; AUS −0.16/+0.26 ;
  XAU −0.27/+0.40 ; ESP −0.50/– ; EUS −0.73/– ; CHE +0.05/–. Les indices US montent jusqu'à 20 UTC,
  les indices EU décrochent dès 19-20 UTC.

---

## 5. RÉGIME (EMA50>EMA200 H4 ; volatilité ATR ; tendance)

Baseline long (toutes heures) par (bull = EMA50_H4 > EMA200_H4) × (atrr = ATR14_M5 / moyenne 50) :

| bull | atrr | n obs | part% | mean_f1 | t | hit% |
|---:|---|---:|---:|---:|---:|---:|
| 0 | <0.8 | 28030 | 10.9 | **+0.093** | +6.78 | 52.4 |
| 0 | 0.8-1.2 | 39028 | 14.9 | +0.058 | +5.32 | 51.7 |
| 0 | ≥1.2 | 25507 | 9.3 | +0.013 | +0.99 | 51.2 |
| 1 | <0.8 | 50874 | 20.1 | **+0.087** | +8.47 | 52.7 |
| 1 | 0.8-1.2 | 69939 | 27.5 | +0.023 | +2.73 | 51.6 |
| 1 | ≥1.2 | 46504 | 17.2 | **−0.034** | −3.32 | 51.0 |

- **Le régime « bull » n'aide pas le long inconditionnel** : bull +0.027 vs bear (EMA50<EMA200) +0.057.
- **La volatilité calme (atrr<0.8) est le meilleur régime long** (+0.087/+0.093) ; bull + volatilité
  haute est le pire (−0.034, t −3.3). (C'est cohérent avec le cond le plus positif en marginal :
  `M30_1` = atrr<0.75 sur M30 → +0.088.)
- **Régime × session** (mean_f1) : en **bull**, les fenêtres positives sont S2 +0.052, S11 +0.059,
  S12 +0.050, S6 +0.046, S4 +0.031 ; négatives/plates S3 −0.004, S13 −0.004, S10 +0.005, S15 +0.025.
  En **bear**, c'est l'inverse : S3 **+0.129**, S13 **+0.099**, S9 +0.077, S14 +0.066 ;
  S2 +0.028, S11 +0.017, S1 +0.019. → **le choix de session dépend du régime H4** : 13-20 UTC en
  tendance haussière H4, 0-8 UTC en tendance baissière (rebonds).
- Tendance : H4 `pos21>0.75` (id 9, 36 % des barres) +0.062, `c>20-bar high` (id 28) +0.061,
  `c>EMA200+ATR` (id 11, 56 %) +0.032 ; `pos21<0.25` (id 8) +0.001 ; `c<EMA200−ATR` (id 10) +0.026 ;
  pas de prime directionnelle nette hors conditions combinées (§7).

---

## 6. PAR ANNÉE (2013 → 2017 ; 2012 = 8 845 obs, 2 symboles, non exploitable)

| année | n obs | bull share | mean_f1 | mean\|f1\| | ATR% moyen |
|---|---:|---:|---:|---:|---:|
| 2012 | 8845 | 0.47 | −0.014 | 1.89 | 0.095 |
| 2013 | 51086 | 0.71 | +0.059 | 2.07 | 0.079 |
| 2014 | 66135 | 0.64 | +0.041 | 2.06 | 0.071 |
| 2015 | 53263 | 0.54 | +0.004 | 1.88 | 0.102 |
| 2016 | 53111 | 0.59 | +0.015 | 1.83 | 0.103 |
| 2017 | 53412 | 0.79 | +0.078 | 1.86 | 0.060 |

Stabilité des heures (mean_f1) : les heures 4-5 sont positives **chaque année** (2013 +0.15/+0.40 ;
2014 +0.36/+0.45 ; 2015 +0.14/+0.09 ; 2016 +0.18/+0.07 ; 2017 +0.11/+0.05) ; 17 UTC positive chaque
année (+0.13/+0.22/+0.11/+0.11/+0.26) ; 20 UTC négative 4 années sur 5 ; 7 UTC négative 3/5 (−0.16
−0.02 −0.09 +0.01 −0.15) ; 10 UTC positive 4/5. Les heures sont donc **plus stables que la moyenne
annuelle** (2015-2016 = années plates : +0.004/+0.015).
Condition `M5 RSI>65` (id 5) par année : +0.092 / −0.023 / +0.005 / +0.029 / +0.058 → **aucune
stabilité** (ratio vs base : 1.7 / −0.5 / 1.3 / 1.9 / 0.7). `M5_54` (bande 2σ) : −0.049 / −0.010 /
−0.052 / +0.051 / +0.106 → **la MR 54 seule n'est pas un edge stable** sur indices en C (contrairement
à l'espoir de la note précédente).

---

## 7. QUELLES CONDITIONS `gCond` PORTENT LE SIGNAL (2013-2017, in-sample)

### 7.1 Marginal (toutes heures, mean_f1 en ATR ; base +0.036)

Positifs : `M30_1` (atrr M30 <0.75) **+0.088** (×2.4, 17.6 %) ; `M30_5` (RSI M30 >65) +0.074 ;
`M30_66` (pos50 M30 <0.10) +0.071 ; `H4_5` (RSI H4>65) +0.064 ; `H4_9` (pos21 H4>0.75) +0.062 ;
`H4_28` (c>high 20 H4) +0.061 ; `M30_9` (pos21 M30>0.75) +0.060 ; `M5_27` (bougie M5 −1.5 ATR) +0.058 ;
`H4_0` (atrr H4>1.25) +0.053 ; `M5_55` +0.053 ; `H4_55` +0.051 ; `M30_4` (RSI M30<35) +0.049 ;
`M30_28` +0.044 ; `H4_26` (bougie H4 +1.5 ATR) +0.042 ; `M30_8` +0.041 ; `M5_9` +0.040 ;
`H4_1` +0.040 ; `M5_66` +0.038 ; `M5_67` +0.034 ; `M5_29` (c<low 20 M5) +0.034 ; `H4_11` +0.032 ;
`H4_54` +0.031 ; `M5_8` +0.031 ; `H4_10` +0.026 ; `H4_20` +0.025 ; `M5_5` +0.026 ; `M5_4` +0.017 ;
`M5_54` +0.009 ; `M30_54` −0.044 ; `H4_14` (pullback EMA50 H4) **−0.046**.
→ Aucun cond seul ne dépasse ×2.5 de la base : l'edge est **dans la combinaison**, pas dans un id.

### 7.2 La famille qui sort : ACHAT DE REPLI DANS UN H4 HAUSSIER

Grille 336 combos (H4 look × M30 look2 × M5 rev), puis shortlist de 24 (sortie `tags2rep.txt`).
Le seul cluster cohérent, stable en année **et** en symbole :

| combo (L_l_X) | lecture | freq % | n/an (14 sym) | mean_f1 | hit % | f4 | f8 |
|---|---|---:|---:|---:|---:|---:|---:|
| **9_4_29** | H4 pos21>0.75 ; M30 RSI<35 ; M5 c<low20 | 0.21 | 1242 | **+0.402** | 59.3 | +0.68 | +0.64 |
| **9_4_66** | H4 pos21>0.75 ; M30 RSI<35 ; M5 pos50<0.10 | 0.65 | 3856 | **+0.398** | 59.3 | +0.65 | +0.75 |
| **9_4_8** | H4 pos21>0.75 ; M30 RSI<35 ; M5 pos21<0.25 | 1.18 | 6949 | **+0.310** | 57.6 | +0.54 | +0.59 |
| **5_4_29** | H4 RSI>65 ; M30 RSI<35 ; M5 c<low20 | 0.18 | 1070 | +0.356 | 58.2 | +0.69 | +0.62 |
| **5_4_66** | H4 RSI>65 ; M30 RSI<35 ; M5 pos50<0.10 | 0.56 | 3300 | +0.332 | 58.2 | +0.58 | +0.85 |
| **9_66_8** | H4 pos21>0.75 ; M30 pos50<0.10 ; M5 pos21<0.25 | 0.26 | 1567 | +0.305 | 58.4 | +0.49 | +0.57 |
| **9_8_29** | H4 pos21>0.75 ; M30 pos21<0.25 ; M5 c<low20 | 0.35 | 2082 | +0.293 | 57.8 | +0.53 | +0.51 |
| 9_66_66 | H4 pos21>0.75 ; M30 pos50<0.10 ; M5 pos50<0.10 | 0.16 | 947 | +0.296 | 58.6 | +0.45 | +0.68 |
| 9_5_5 | H4 RSI>65 ; M30 RSI>65 ; M5 RSI>65 (momentum) | 3.83 | 22633 | +0.088 | 50.0 | +0.29 | +0.36 |
| 28_9_5 | H4 c>high20 ; M30 pos21>0.75 ; M5 RSI>65 | 1.59 | 9389 | +0.091 | 49.9 | +0.40 | +0.39 |
| 5_4_5 | H4 RSI>65 ; M30 RSI<35 ; M5 RSI>65 | 0.22 | 1307 | −0.044 | 48.3 | +0.08 | +0.31 |
| 9_4_5 | H4 pos21>0.75 ; M30 RSI<35 ; M5 RSI>65 | 0.24 | 1418 | −0.106 | 48.1 | −0.00 | −0.07 |
| 20_1_66 | H4 retrace 21-38 % ; M30 atrr<0.75 ; M5 pos50<0.10 | 0.14 | 827 | −0.172 | 49.6 | −0.27 | −0.10 |
| 14_1_8 | H4 pullback EMA50 ; M30 atrr<0.75 ; M5 pos21<0.25 | 0.12 | 698 | −0.180 | 49.6 | +0.29 | +0.72 |

- **Stabilité annuelle de 9_4_29 / 9_4_66 / 9_4_8** : mean_f1 par an
  9_4_29 : +0.41 / +0.66 / +0.18 / +0.46 / +0.25 (2013→2017, tous > 0) ;
  9_4_66 : +0.45 / +0.55 / +0.27 / +0.44 / +0.29 ;
  9_4_8 : +0.40 / +0.40 / +0.20 / +0.37 / +0.19.
  Aucun autre combo testé n'est positif les 5 années.
- **Stabilité par symbole** (9_4_66, mean_f1/n-an) : USA500 +0.58/342, USATECH +0.45/327, USA30 +0.56/310,
  DEU +0.33/287, FRA +0.50/325, GBR +0.45/309, JPN +0.39/357, AUS +0.33/372, XAU +0.57/365,
  EUS +0.35/206, CHE +0.19/253, ITA +0.13/91, ESP +0.07/201, HKG +0.07/111.
  → **les 9 gros marchés (US500/USATECH/USA30/DEU/FRA/GBR/JPN/AUS/XAU) portent tout** ; ESP/HKG/ITA/EUS
  sont à écarter de cette famille. Même classement pour 9_4_29.
- **Régime des combos de repli** (mean_f1, 2013-2017 ; détail `regime.npz`) :
  bull×atrr<0.8 : 9_4_29 +0.70 (117/an) · 9_4_66 +0.75 (448) · 9_4_8 +0.52 (734) · 5_4_66 +0.73 (388) ;
  bull×0.8-1.2 : +0.26…+0.33 ; bull×≥1.2 : +0.17…+0.30 ;
  bear×atrr<0.8 : +0.39…+0.84 (n faible 45-306) ; bear×0.8-1.2 : +0.14…+0.32 ; bear×≥1.2 : +0.43…+0.64.
  Tous les régimes sont positifs ; le plus faible est **atrr milieu (0.8-1.2)** en bear, le plus fort
  **atrr bas** et **bear×vol haute**. Le sens de tendance H4 seul importe peu (la porte `pos21>0.75`
  H4 fait déjà le tri).
- **Les variantes momentum (9_5_5, 28_9_5) sont fortement dépendantes de l'heure** :
  9_5_5 mean_f1 par heure = +0.00 (h0), +0.11, +0.01, +0.12, +0.27 (h4), −0.02 (h5), −0.14 (h6),
  −0.04 (h7), +0.10 (h8), +0.06, +0.08, **+0.25 (h11)**, **+0.24 (h12)**, **+0.25 (h13)**,
  +0.18 (h14), +0.17 (h15), +0.24 (h16), **+0.32 (h17)**, −0.16 (h18), −0.24 (h19),
  **−0.67 (h20)**, **−0.82 (h21)**, **−0.50 (h22)**, −0.51 (h23) ; 28_9_5 : même forme
  (h17 +0.31, h20 −0.83, h21 −1.62). **C'est LA fenêtre horaire du momentum long : 11-17 UTC,
  et surtout pas après 18 UTC.** C'est le seul cas où « ne trader que la séance US » est justifié.
- Les combos de repli (`9_4_*`) sont, eux, positifs presque partout : heure par heure pour 9_4_66 :
  h0 +0.83, h1 +0.52, h3 +0.64, h4 +0.54, h5 +0.72, h6 +0.45, h7 +0.43, h11 +0.55, h12 +0.59,
  h13 +0.71, h16 +0.62, h17 +0.65, h22 +0.81, h23 +1.30 ; faibles : h9 +0.15, h10 +0.18, h15 +0.10,
  h18 +0.03, h19 −0.13. Par session : S14 (16-01) +0.50, S10 (6-13) +0.41, S0 +0.40, S2 (13-20) +0.32,
  S11 (14-19) +0.23, S7 +0.33, S8 +0.32.
- **Le `rev` qui compte n'est pas 54 mais les triggers de repli** : `M5_29` (nouveau plus-bas 20 barres
  M5), `M5_66` (pos50<0.10), `M5_8` (pos21<0.25), combinés à M30 survendu (`4` RSI<35 ou `66`).
  Note : `M30_5`/`M5_5` (RSI>65) sont positifs en marginal mais **tuent** la famille repli
  (`9_4_5` −0.11) → ne pas mélanger momentum et repli dans le même tag.

---

## 8. CORRÉLATION ENTRE INDICES — quel panier diversifie

Rendements **daily** (624 jours communs 2013-2017) — matrice complète dans
`scripts/idxw5_cache/corr_daily.npy` (H1 : `corr_h1.npy`) :

| | USA500 | USATEC | USA30 | DEU | FRA | GBR | ITA | EUS | ESP | CHE | JPN | HKG | AUS | XAU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| USA500 | 1.00 | 0.88 | 0.95 | 0.51 | 0.57 | 0.66 | 0.23 | 0.48 | 0.30 | 0.44 | 0.45 | 0.21 | 0.50 | −0.02 |
| USATEC | 0.88 | 1.00 | 0.76 | 0.36 | 0.39 | 0.53 | 0.07 | 0.31 | 0.16 | 0.32 | 0.31 | 0.17 | 0.37 | 0.07 |
| USA30 | 0.95 | 0.76 | 1.00 | 0.54 | 0.59 | 0.66 | 0.28 | 0.51 | 0.34 | 0.45 | 0.49 | 0.24 | 0.52 | −0.08 |
| DEU | 0.51 | 0.36 | 0.54 | 1.00 | 0.92 | 0.70 | 0.78 | 0.94 | 0.79 | 0.68 | 0.71 | 0.45 | 0.59 | −0.46 |
| FRA | 0.57 | 0.39 | 0.59 | 0.92 | 1.00 | 0.76 | 0.79 | 0.96 | 0.82 | 0.68 | 0.71 | 0.42 | 0.60 | −0.43 |
| GBR | 0.66 | 0.53 | 0.66 | 0.70 | 0.76 | 1.00 | 0.52 | 0.70 | 0.55 | 0.56 | 0.55 | 0.43 | 0.59 | −0.23 |
| ITA | 0.23 | 0.07 | 0.28 | 0.78 | 0.79 | 0.52 | 1.00 | 0.85 | 0.88 | 0.56 | 0.64 | 0.47 | 0.48 | −0.48 |
| EUS | 0.48 | 0.31 | 0.51 | 0.94 | 0.96 | 0.70 | 0.85 | 1.00 | 0.88 | 0.70 | 0.73 | 0.46 | 0.59 | −0.50 |
| ESP | 0.30 | 0.16 | 0.34 | 0.79 | 0.82 | 0.55 | 0.88 | 0.88 | 1.00 | 0.60 | 0.65 | 0.45 | 0.49 | −0.46 |
| CHE | 0.44 | 0.32 | 0.45 | 0.68 | 0.68 | 0.56 | 0.56 | 0.70 | 0.60 | 1.00 | 0.57 | 0.38 | 0.48 | −0.48 |
| JPN | 0.45 | 0.31 | 0.49 | 0.71 | 0.71 | 0.55 | 0.64 | 0.73 | 0.65 | 0.57 | 1.00 | 0.45 | 0.53 | −0.51 |
| HKG | 0.21 | 0.17 | 0.24 | 0.45 | 0.42 | 0.43 | 0.47 | 0.46 | 0.45 | 0.38 | 0.45 | 1.00 | 0.42 | −0.28 |
| AUS | 0.50 | 0.37 | 0.52 | 0.59 | 0.60 | 0.59 | 0.48 | 0.59 | 0.49 | 0.48 | 0.53 | 0.42 | 1.00 | −0.29 |
| XAU | −0.02 | 0.07 | −0.08 | −0.46 | −0.43 | −0.23 | −0.48 | −0.50 | −0.46 | −0.48 | −0.51 | −0.28 | −0.29 | 1.00 |

- **Moyenne des 91 paires : daily 0.427, H1 0.427 (H1 toutes plages 0.463)** ; min −0.51 (JPN–XAU),
  max 0.96 (FRA–EUS) → les indices sont **beaucoup plus corrélés entre eux que contre XAU**.
- **Clusters** (à ne pas dupliquer dans un panier) :
  US = {USA500, USA30 (0.95), USATECH (0.88/0.76)} ; EU = {DEU, FRA (0.92), EUS (0.94/0.96),
  ITA (0.78-0.85), ESP (0.79-0.88), CHE (0.68-0.70), GBR (0.70-0.76)} — quasi un seul actif ;
  JPN–EU 0.71-0.73 ; AUS–EU 0.59-0.60.
- **Vrais diversificateurs** : **XAUUSD** (négatif avec toute l'Europe −0.42…−0.51, ~0 avec les US
  −0.02…+0.08) et **HKGIDXHKD** (0.17-0.24 avec les US, 0.42-0.46 avec l'Europe) ; secondairement
  ITA/ESP vs US (0.07-0.34, mais ITA/ESP sont les moins bons symboles du §7.2 et ITA a un flux troué).
- **Intra-session** (H1, `extra.txt` §5) : 13-20 UTC → US500-USATECH 0.86, US500-DEU **0.71**,
  US500-HKG 0.50, US500-JPN 0.63, US500-XAU **−0.28**, DEU-XAU −0.28, DEU-FRA 0.89 ; 0-7 UTC (Asie) →
  US500-JPN 0.71, DEU-JPN 0.74, US500-AUS 0.69, US500-DEU 0.69 ; 7-15 UTC → US500-USATECH 0.87,
  US500-DEU 0.70, DEU-FRA 0.88. **La corrélation US–EU monte de 0.51 (daily) à 0.71 pendant 13-20 UTC**
  (les deux séances se recouvrent) : un panier US+EU long est **un seul pari** en séance US.
- **Recommandation panier** (pour une sleeve long-only multi-indices) :
  `1 US (USA500 ou USATECH) + 1 EU (DEU ou FRA, un seul) + XAUUSD` = 3 poches réellement distinctes ;
  ajouter HKG (ou JPN) si on veut une poche Asie, avec une corrélation 0.21-0.45 avec les US.
  **Ne pas** mettre 2 US (0.88-0.95) ni 2 EU (0.88-0.96) ni US+EUS/ESP en croyant diversifier.
  Réserve : ces corrélations sont celles des **rendements** journaliers/H1, pas des PnL de stratégie ;
  un drawdown commun (2015-2016) reste probable et doit être mesuré par le portefeuille, pas déduit d'ici.

---

## 9. LES 24 TAGS PROPOSÉS (F55, InpSess × look × look2 × rev)

Format canonique (vérifié compatible `evolve_gen_72.canon()` : look/look2/rev ∉ 0..3 → `T25`/`t25`
sont neutres, `R0`, `V0`, `D1`, `A14`, `O0.50`, `P2.50`, `Q8.00`, `TR0`, `H96` ; H144 en variante
pour la comparabilité funnel). Aucun diff EA, tous les ids existent dans `gCond`.

**6 combos × 4 sessions {S0 = contrôle, S2 = 13-20, S8 = 13-22, S14 = 16-01} = 24 tags.**
- Combos (ids) : A `L9_l4_X29` ; B `L9_l4_X66` ; C `L9_l4_X8` ; D `L5_l4_X66` ; E `L9_l66_X8` ;
  F `L9_l5_X5` (contrôle momentum, dépendant de l'heure).
- S0 = contrôle apparié pour chaque combo (mesure l'apport net de la session) ; S2 vs S8 teste
  l'inclusion du rollover 21-22 (S2 ne l'inclut pas, S8 oui) ; S14 teste la soirée US + Asie.

```
F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S8_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S8_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S8_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L5_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L5_l4_T25_t25_R0_V0_S2_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L5_l4_T25_t25_R0_V0_S8_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L5_l4_T25_t25_R0_V0_S14_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S0_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S2_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S8_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l66_T25_t25_R0_V0_S14_D1_A14_O0.50_X8_P2.50_Q8.00_TR0_H96
F55_L9_l5_T25_t25_R0_V0_S0_D1_A14_O0.50_X5_P2.50_Q8.00_TR0_H96
F55_L9_l5_T25_t25_R0_V0_S2_D1_A14_O0.50_X5_P2.50_Q8.00_TR0_H96
F55_L9_l5_T25_t25_R0_V0_S8_D1_A14_O0.50_X5_P2.50_Q8.00_TR0_H96
F55_L9_l5_T25_t25_R0_V0_S14_D1_A14_O0.50_X5_P2.50_Q8.00_TR0_H96
```

Lecture des ids : `L9` = H4 `close` dans le top 25 % du range 21 barres ; `L5` = RSI14 H4 > 65 ;
`l4` = RSI14 M30 < 35 ; `l66` = `close` dans le bas 10 % du range 51 barres M30 ; `X29` = `close` sous
le plus-bas 20 barres M5 ; `X66` = bas 10 % du range 51 barres M5 ; `X8` = bas 25 % du range 21 barres
M5 ; `X5` = RSI14 M5 > 65. `R0` : pas de biais EMA200 M5 ; `D1` long seul ; `A14` ATR M5 ; `P2.50/Q8.00`
exits standards ; `H96`.

**Règle de décision (à figer avant le run)** :
1. Les 6 tags `S0` sont les contrôles appariés : l'effet session = `R(S) − R(S0)` pour le même combo ;
   ne rien conclure d'un écart < 15 % sur R (les écarts de mean_f1 par session des combos de repli
   sont de l'ordre de ±0.1 ATR, dans le bruit).
2. Un tag n'est promu que si **R > 0 avec t ≥ 1.5 dans les deux fenêtres** (2012-03→2018-01 **et**
   2019-01→2026-09 sur les pods — la 2e n'est pas vérifiable ici), n ≥ 150 par fenêtre, classement
   sur R/dd (score sur `R`, jamais `net_R`). Contrôle de non-régression : le tag FX de référence
   doit reproduire ses totaux dans le même run, sinon jeter le run.
3. Attente réaliste (rappel du §1.3 de `idx_breakthrough.md`) : ces signaux donnent
   **~1 070 à 6 950 barres-condition par an sur 14 symboles** (9_4_29 : ~89/symbole/an ; 9_4_8 :
   ~496/symbole/an) → largement assez pour n ≥ 150 sur 2012-2017 ; mais le EA ne tient qu'une position
   à la fois, donc les fills réels seront plus bas, et le R/trade indice est structurellement ~2× plus
   mince que FX (0.14 vs 0.285). Cible : **une sleeve 1-3 symboles** (USA500/USATECH/DEU/XAU), pas les 15.
4. Variantes utiles si le batch principal passe A/B : `S10` (6-13, fenêtre EU matin) et `S11` (14-19)
   pour la question horaire pure ; `H144` pour la comparabilité funnel ; et pour la famille momentum
   (combo F) tester explicitement **S2 vs S14** : le profil horaire de 9_5_5 dit que S2 (13-20)
   contient 13-17 (+0.18..+0.32) mais aussi 18-20 (−0.16/−0.24/−0.67) → S11 (14-19) est la vraie
   fenêtre du momentum, S2 est mitigée, S14 (16-01) doit perdre. À vérifier par le run, pas à supposer.

---

## 10. LIMITES / CE QUI N'EST PAS ÉTABLI

- **2018-2026 absent** (duka_m5 s'arrête fin 2017) : aucun moyen de tester la fenêtre B (2018+2021-22)
  ni SEL (2019-2026) ici. Les 24 tags doivent être jugés sur les pods pour cette moitié.
- Tout est **in-sample et sélectionné** (grille de 336 combos + 24 combos ciblés) : le +0.40 ATR/h de
  9_4_29 est le maximum d'une grille, pas une estimation non biaisée. À dégrader d'autant plus que
  n par symbole est petit (~90/an pour 9_4_29).
- Mesures **bar-level** : pas de spread, pas de SL/TP/trail/hold simulés. Un `mean_f1` de +0.40 ATR
  ne se traduit pas en +0.40 R : le funnel indice mesure 0.14 R/trade en moyenne, et la note
  précédente a montré qu'une famille momentum (`look=26`) qui semblait bonne en A finissait à
  −2488 R en C sous les exits standard. Le seul juge reste le MT5 tester.
- `M30_1` / `M5_5` / `M5_54` etc. : chaque condition seule est au mieux ×2.4 de la base, et les
  edges ne s'additionnent pas linéairement ; t non corrigés pour tests multiples.
- Les ids 56-63 (stoch-Z/HMA/ALMA), 6/7 (ADX) et les conditions `InpVolF` (volume) ne sont pas
  ré-implémentés → non couverts.
- Corrélations = rendements, pas PnL ; le panier diversifié doit être validé par le portefeuille
  (les drawdowns 2015-2016 sont vraisemblablement communs).
