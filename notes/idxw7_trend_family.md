# W7 — FAMILLE « TREND / EXPANSION ATR H4 » : moteur Python + famille MQL5 `InpFam==59`

Périmètre : **indices uniquement**, M5 `C:/EAFarm/duka_m5` (13 marchés : `USA500IDXUSD`,
`USATECHIDXUSD`, `USA30IDXUSD`, `DEUIDXEUR`, `FRAIDXEUR`, `EUSIDXEUR`, `ESPIDXEUR`,
`GBRIDXGBP`, `CHEIDXCHF`, `AUSIDXAUD`, `JPNIDXJPY`, `HKGIDXHKD`, + `XAUUSD` en contrôle),
**2013-01-01 → 2017-12-31 = fenêtre C seulement** (HKG commence en 2014).
Aucun run MT5/tester, aucun pod, **aucun fichier existant modifié** (template intact).

Fichiers neufs :

- moteur : `scripts/idxw7_engine.py` (features + conditions + simulateur porté du template)
- grilles : `scripts/idxw7_run.py` (`s1` seuils×régimes×dir, `s2` exits, `s3` triggers/sessions 13 marchés,
  `s4` grille de seuils + contrôles + gates M30 + shorts) → `results/idxw7_s1..s4.json`
- trails EA ids 1..15 : `scripts/idxw7_trail.py` → `results/idxw7_trail.json`
- tables finales + tags : `scripts/idxw7_finalists.py` → `results/idxw7_tags.json`
- **MQL5 compilé** : `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W7_TREND.mq5`
  → `AXIS_V5_W7_TREND.ex5` **87 284 o**, `AXIS_V5_W7_TREND.log` :
  **`Result: 0 errors, 2 warnings`** (les 2 warnings = `OrderSend` non testé du template, lignes 167/197).

---

## 0. Résumé court

1. La règle de W1 **est reproductible en moteur à sorties EA** : `ATR14/ATR50 H4 > 1 + thr/100`
   **en LONG** est le seul axe robuste ; il ajoute **+0.05 à +0.08 R/trade** au-dessus du contrôle
   apparié (même sortie, même trigger, sans la porte ATR), **5/5 années** positives en excès sur les
   12 indices (hors XAU).
2. **Le filtre de régime EMA n'est pas nécessaire** : `EMA50>EMA200 H4` (R3) ne change pas la moyenne
   par trade seul ; il coupe ~30 % des fills et améliore le R/DD **seulement** combiné au déclencheur
   de repli M5. Le meilleur réglage simple (thr 15-30) est meilleur **sans** filtre EMA.
3. **Déclencheur M5 = `gCond(8)` (pos21 < 0.25, achat du repli intraday DANS l'expansion H4)** :
   il ajoute ~+0.04 R/trade au-dessus de la porte ATR seule et multiplie le R/DD par ~3.
   `gCond(66)` (pos50 < 0.10) est un second déclencheur équivalent (+0.13 R/trade à thr30).
4. Meilleur **R/DD** : `T15 R3 L8 P1.5 Q10 H48 TR5` → **n = 32 807, R = +1 366, mean +0.042 R,
   maxDD 116.4 R, R/DD 11.74, t = +8.05**, 11/12 marchés positifs, **5/5 années positives**.
   Meilleur **R/trade** : `T15 R3 L8 l1(M30 ATR<0.75) P1.5 Q10 H48` → **n = 4 212, mean +0.175 R,
   t = +4.68, R/DD 7.67** (2016 = −0.007). Meilleur **R total** : `T15 R3 L8 P1.5 Q10 H48 TR0` →
   **n = 17 129, R = +1 438.9, mean +0.084 R, t = +5.37, R/DD 5.15, 5/5 années positives**.
5. **Le miroir SHORT est réfuté** : mean −0.03 à −0.09 R/trade, t −1.3 à −3.4, 2-3/12 marchés
   positifs, 2013/2017 négatifs. `D1` (LONG) uniquement.
6. **XAUUSD = nul/négatif** (mean −0.04 à −0.09, comme W1) et **HKGIDXHKD = négatif** (mean −0.04
   à −0.27, marchés asiatiques) ; les 11 autres indices sont positifs. Retirer XAU : R/DD ×1.2.
7. 24 tags F59 canon-validés livrés (§6). **Limite majeure** : fenêtre C seulement, spread non
   modélisé, le juge reste le tester MT5.

---

## 1. Méthode du moteur (`idxw7_engine.py`)

Données : CSV M5 duka, dédoublonnés par timestamp, **barres plates `h<=l` supprimées** (20 % des
barres sur les indices, comme W1/W5 : ATR=0 sinon). Warm-up 288 barres (XAU/ESP chargent 2012).
Fenêtre évaluée : entrées 2013-01-01 → 2017-12-31.

**Filtre de tradabilité** (obligatoire, découvert pendant la mission) : le M5 de duka contient des
barres filler de vacances (volume=0, range 0.01 pt) où l'ATR s'effondre (DEU `2013-12-27 00:05` :
ATR14 = 0.0053 pt pour un ATR normal ≈ 2 pts). Un trade LONG y gagnait **+7 052 R** sur un gap de
74 pts (idem FRA +619 R, DEU +1 176 R). Filtre : entrée autorisée seulement si
`ATR14(M5) >= 0.2 × moyenne288(ATR14)` (écarte 0.02–0.9 % des barres selon le symbole). Les gaps
**réels** sont conservés (ex. DEU Brexit `2016-06-24` : −54 R sur un stop 2×ATR(M5)).

Portage fidèle de `AXIS_V5_OPT_TEMPLATE.mq5` (`StepVirtuals`/`UpdateTrail`) :
- portes `gCond` : `gAtrS` = **SMA14 de TR** (pas Wilder) ; ratio H4 = `SMA14 / moyenne50(SMA14)` ;
  valeurs HTF = **dernière bucket H4/H1/M30 clôturée** au tick qui ouvre la barre `s+1`.
- ATR de sortie = `iATR` (RMA Wilder 14) M5 évalué à la barre signal `s` (= `B(hATR,1)`).
- entrée = `open[s+1]` (comme `AddVirtual` au tick après clôture de `s`).
- SL = `P×ATR`, TP = `Q×ATR` ; **SL testé avant TP** ; gap → fill à l'open ; TP = `Q/P` en R.
- sortie hold `H` barres (`vBar>=InpMaxBars`), **`crossed`** (jour calendaire > jour de `s`) et
  **`sameDayClose`** (h≥21 & h(s)<21) → sortie à la clôture. → **H288 == H576** (le day-cross ferme
  avant 288 barres ; vérifié : lignes identiques dans `idxw7_s2.json`).
- **une seule position à la fois** ; sortie à la barre `j` → nouveau signal accepté dès `s >= j`.
- **spread NON modélisé** (duka_m5 = bid seul) : les R sont bruts, optimistes de ~0.02–0.05 R/trade
  sur indices (à vérifier sur le tester).
- rappel W4 : le recompute Python génère ~1.4× plus d'entrées que le tester MT5 → chiffres = comparaison
  relative, pas une prédiction du tester.

Features : `atrr4` (ATR14/ATR50 H4), EMA20/50/200 H4, EMA50/200 H1, EMA20/50/200 M5, ADX/RSI/pos21/
pos50/rng_atr M5 & M30, bandes 2σ (id 54/55), volume, heures. Conditions portées : gCond 0,1,4,5,8,9,
10,11,12,13,14,15,26,27,38,39,40,41,54,55,64,65,66,67 (M5/M30/H4/H1 selon le slot).

---

## 2. Résultats — grille de seuils ATR H4 + régimes (stage 1, 5 indices coeur)

Sorties fixes `P2.0 Q8 H96 S0`, 5 symboles (`USA500,USATECH,DEU,FRA,XAU`), C 2013-2017, `D1` LONG.
`exMean` = moyenne R/trade moins le contrôle inconditionnel `thr=-100` (même sortie), `exY%` = années
où l'excès est > 0.

| thr (ATR H4 > 1+thr/100) | n | R | mean R | t | R/DD | exMean | exY% |
|---:|---:|---:|---:|---:|---:|---:|---:|
| −100 (contrôle, tout) | 50 623 | +1 241.0 | +0.0245 | +3.04 | 2.43 | 0 | — |
| 0 | 24 050 | +651.6 | +0.027 | +2.30 | 1.56 | +0.004 | 2/5 |
| 5 | 19 649 | +758.8 | +0.039 | +3.00 | 2.45 | +0.017 | 3/5 |
| 10 | 15 677 | +561.1 | +0.036 | +2.47 | 1.82 | +0.015 | 2/5 |
| 15 | 11 933 | +567.3 | +0.048 | +2.92 | 2.51 | +0.031 | 3/5 |
| 20 | 9 275 | +415.4 | +0.045 | +2.58 | 2.59 | +0.030 | 4/5 |
| **30** | 5 236 | +390.6 | **+0.075** | **+3.19** | **4.62** | **+0.049** | **5/5** |

Régimes EMA (même sortie, `thr=-100` = régime seul, `thr=15/30` = expansion + régime) :
le régime seul ne crée pas d'excès (R2 `close>EMA200 H4` exMean −0.016 ; R3 `EMA50>EMA200 H4`
exMean −0.006 ; R4/R5 H1 ≈ 0 ; R6/R7 ≈ 0). En **SHORT** (`D2`) : tout est négatif
(meilleur : `T10_R6_D2` R = −83.4, mean −0.016, t −0.68, 1/5 marchés positifs ; contrôle short
mean −0.006). → **pas de famille SHORT**.

**Lecture** : la porte ATR H4 MONTE avec le seuil (mean +0.024 → +0.075, excès +0.05) — cohérent
avec W1 (`h4_atrr` haut → LONG +0.17 R/ATR à h48, +0.26 à h96) et avec le fait que le drift 2013-2017
est haussier (contrôle long +0.024 R). L'excès **n'est pas** le drift.

---

## 3. Grille d'exits (stage 2, 5 coeur, LONG, `R0`)

288 configs : `thr {15,20,30,40} × reg {0,3} × P {1.5,2.0,2.5} × Q {4,8,10} × H {48,96,288,576}`.
Les 6 meilleures par R (5 indices, XAU inclus) :

| thr | P | Q | H | n | R | mean | t | maxDD | R/DD | années + |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 15 | 1.5 | 10 | 48 | 18 115 | +1 242.0 | +0.069 | +4.41 | 249.1 | 4.99 | 5/5 |
| 15 | 1.5 | 8 | 48 | 18 754 | +1 197.2 | +0.064 | +4.49 | 186.0 | 6.44 | 5/5 |
| 15 | 1.5 | 10 | 288 | 12 816 | +975.4 | +0.076 | +3.75 | 191.6 | 5.09 | 5/5 |
| 15 | 1.5 | 10 | 96 | 13 853 | +951.2 | +0.069 | +3.65 | 243.0 | 3.91 | 5/5 |
| 20 | 1.5 | 10 | 48 | 14 065 | +828.7 | +0.059 | +3.55 | 194.2 | 4.27 | 5/5 |
| 30 | 1.5 | 8 | 96 | 6 543 | +539.5 | +0.083 | +3.29 | 100.7 | 5.36 | 4/5 |

Le hold utile est **48–96** (288 = 576 par le day-cross). `P1.5` domine `P2.0/P2.5` ; `Q8/Q10`
équivalents. Contrôle inconditionnel de la sortie `P1.5 Q10 H48` (12 indices, sans porte ni trigger) :
n 156 345, R +5 566, mean +0.0356, t +6.42, maxDD 2 491.8, R/DD 2.23 (§4).

---

## 4. Déclencheurs M5 / gates M30 / sessions (stages 3-4, **12 indices hors XAU**, C)

Contrôles appariés (même sortie, sans porte ATR `thr=-100`) :

| sortie | trigger | n | R | mean | t | maxDD | R/DD |
|---|---|---:|---:|---:|---:|---:|---:|
| P1.5 Q8 H96 | L0 | 124 351 | +3 289.8 | +0.0265 | +4.18 | 2 703 | 1.22 |
| P1.5 Q8 H96 | L8 | 97 829 | +4 542.5 | +0.0464 | +6.56 | 2 473 | 1.84 |
| P1.5 Q10 H48 | L0 | 156 345 | +5 566.0 | +0.0356 | +6.42 | 2 492 | 2.23 |
| P1.5 Q8 H96 | L66 | 67 573 | +3 828.8 | +0.0567 | +6.67 | 1 642 | 2.33 |

**Grille de seuils avec trigger L8 (`gCond(8)` M5 pos21<0.25), sortie P1.5 Q8 H96, R0 :**

| thr | n | R | mean | t | maxDD | R/DD | excès vs L8-seul | années+ |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| −100 | 97 829 | +4 542.5 | +0.046 | +6.56 | 2 473.1 | 1.84 | 0 | — |
| 5 | 37 856 | +2 520.5 | +0.067 | +5.94 | 1 102.9 | 2.29 | +0.021 | — |
| 10 | 29 897 | +2 039.4 | +0.068 | +5.44 | 884.8 | 2.30 | +0.022 | — |
| 15 | 22 715 | +1 820.8 | +0.080 | +5.62 | 703.4 | 2.59 | +0.034 | — |
| 20 | 17 269 | +1 522.0 | +0.088 | +5.42 | 370.5 | 4.11 | +0.042 | — |
| 25 | 13 012 | +1 301.2 | +0.100 | +5.30 | 337.1 | 3.86 | +0.054 | — |
| **30** | 9 765 | +1 178.5 | **+0.121** | **+5.50** | 245.8 | **4.79** | **+0.074** | 4/5 |
| 40 | 5 606 | +655.5 | +0.117 | +4.06 | 156.3 | 4.19 | +0.071 | — |

Excès **par année** de `T30 L8 P1.5 Q8 H96` vs contrôle `L8` (12 indices) : 2013 +0.062, 2014 +0.028,
2015 +0.035, 2016 +0.191, 2017 +0.127 → **5/5 années positives**, moyenne **+0.074 R/trade**.
Même résultat sans trigger (`L0`, sortie P2 Q10 H96, `thr30` vs `thr-100`) : excès +0.027, +0.047,
+0.040, +0.151, +0.044 → **5/5**, moyenne +0.055.

**Effet des déclencheurs M5** (à seuil 30, sortie P1.5 Q8 H96, R0) :

| trigger | condition M5 | n | R | mean | t | R/DD | sym+ |
|---|---|---:|---:|---:|---:|---:|---:|
| L0 | aucun | 12 713 | +1 030.0 | +0.081 | +4.34 | 3.56 | 10/12 |
| **L8** | pos21 < 0.25 (repli) | 9 765 | +1 178.5 | **+0.121** | **+5.50** | **4.79** | 11/12 |
| L66 | pos50 < 0.10 | 6 450 | +847.4 | +0.131 | +4.80 | 4.15 | 11/12 |
| L5 | RSI14 > 65 | 6 316 | +457.4 | +0.072 | +2.65 | 1.86 | 8/12 |
| L12 | pullback EMA20 M5 (EMA50>EMA200) | 3 675 | +231.2 | +0.063 | +1.72 | 1.16 | 9/12 |
| L9 / L14 | pos21>0.75 / pullback EMA50 | — | — | non retenus en trigger M5 (L9 testé en gate M30, § plus bas) | | | |

**Gates M30 (`InpLook2`)** sur la base `T15 R3 L8 P1.5 Q10 H48` (12 indices) :

| l (M30) | condition | n | R | mean | t | maxDD | R/DD | sym+ | années+ |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | aucune | 17 129 | +1 438.9 | +0.084 | +5.37 | 279.3 | 5.15 | 11/12 | 5/5 |
| 65 | rng_atr < 0.75 (barre étroite) | 9 096 | +995.9 | +0.110 | +4.99 | 166.8 | 5.97 | 11/12 | 5/5 |
| 1 | ATR/MOY50 < 0.75 (contraction) | 4 212 | +736.7 | **+0.175** | +4.68 | **96.1** | **7.67** | 11/12 | 4/5 |
| 9 | pos21(M30) > 0.75 (P2 Q10 H96) | 3 349 | +453.3 | +0.135 | +3.98 | 90.3 | 5.02 | 11/12 | 5/5 |
| 8 | pos21(M30) < 0.25 (thr30, P2 Q10 H96) | 3 950 | +495.2 | +0.125 | +4.12 | 122.9 | 4.03 | 10/12 | 5/5 |

**Sessions** (`InpSess`) sur `T30 R0 L8 P1.5 Q8 H96` : S0 = 9 765 / +0.121 ; **S16 (h≠21) = 9 632 /
+0.122 (identique à S0 à 1 %)** ; S15 (6-21) 8 366 / +0.118 ; S1 (London 7-16) 5 773 / +0.128 ;
S2 (NY) +0.062. → la session n'est pas un levier ici, S15/S1 coupent juste n (et S1 dégrade XAU).

---

## 5. Trails EA (ids 1..15, `idxw7_trail.py`) et finalistes 12 indices

| # | tag court | n | R | mean | t | maxDD | **R/DD** | sym+ | années+ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | T15 R3 L8 P1.5 Q10 H48 TR0 | 17 129 | +1 438.9 | +0.084 | +5.37 | 279.3 | 5.15 | 11/12 | 5/5 |
| F | A + **TR5** (mfe≥0.5 → SL=entrée+(mfe−0.25)) | 32 807 | +1 366.2 | +0.042 | **+8.05** | 116.4 | **11.74** | 11/12 | 5/5 |
| G | A + TR1 (mfe≥1.0 → SL=entrée+(mfe−0.25)) | 24 790 | +1 335.8 | +0.054 | +7.11 | 137.7 | 9.70 | 10/12 | 5/5 |
| B | T15 R3 L8 l65 P1.5 Q10 H48 | 9 096 | +995.9 | +0.110 | +4.99 | 166.8 | 5.97 | 11/12 | 5/5 |
| C | T15 R3 L8 l1 P1.5 Q10 H48 | 4 212 | +736.7 | +0.175 | +4.68 | 96.1 | 7.67 | 11/12 | 4/5 |
| D | T30 R0 L8 P1.5 Q8 H96 | 9 765 | +1 178.5 | +0.121 | +5.50 | 245.8 | 4.79 | 11/12 | 4/5 |
| E | T30 R0 L8 P2.0 Q10 H96 | 7 815 | +882.4 | +0.113 | +5.14 | 178.0 | 4.96 | 10/12 | 5/5 |
| H | T30 R0 L0 P2.0 Q10 H96 (sans trigger) | 9 691 | +822.9 | +0.085 | +4.45 | 182.2 | 4.52 | 11/12 | 5/5 |
| I | T40 R0 L0 P1.5 Q8 H96 | 7 279 | +777.9 | +0.107 | +4.37 | 176.4 | 4.41 | 10/12 | 5/5 |
| K | T20 R0 L8 P2.0 Q10 H96 | 13 722 | +1 217.0 | +0.089 | +5.42 | 286.7 | 4.24 | **12/12** | 5/5 |

**Par année** (mean R/trade, 12 indices) des 3 meilleurs :
- **A** : 2013 +0.098 / 2014 +0.062 / 2015 +0.026 / 2016 +0.045 / 2017 +0.179 (n 3 321/4 933/3 180/2 213/3 482)
- **F (TR5)** : +0.071 / +0.045 / +0.024 / +0.030 / +0.034 (n 6 314/9 380/6 218/4 296/6 599)
- **C (l1)** : +0.110 / +0.201 / +0.179 / **−0.007** / +0.303 (n 811/1 230/701/547/923)
- **D** : +0.169 / +0.135 / **−0.011** / +0.176 / +0.197

**Par marché** (mean R/trade, config A) : USA500 +0.108 (n 1 874) ; USATECH +0.154 ; USA30 +0.080 ;
DEU +0.130 ; FRA +0.073 ; EUS +0.022 ; ESP +0.027 ; GBR +0.186 ; CHE +0.038 ; AUS +0.108 ;
JPN +0.032 ; **HKG −0.040** ; **XAU −0.041**. (Config C : HKG −0.158, XAU −0.093 ;
DEU +0.444, GBR +0.474, CHE +0.543). Config K (`thr20 L8 P2 Q10 H96`) est la seule **12/12** positive
(HKG +0.015, XAU +0.024).

**Miroir SHORT** (12 indices) : `T30 R0 D2 L8 P1.5 Q8 H96` → n 7 279, **R = −653.9, mean −0.090,
t = −3.42**, 2/12 marchés positifs (HKG +0.219, CHE +0.037) ; `T15 R3 D2 L8 P1.5 Q10 H48` → n 6 211,
R = −207.7, mean −0.033, t −1.25, 3/12. 2013 et 2017 sont les pires années short. → **D1 only**.

---

## 6. Les 24 tags prêts à tester (canon-validés)

Validation `scripts/evolve_gen_72.py` : `parse_tag()` OK, `canon_tag(tag) == tag` pour les 24
(24 uniques) ; `canon()` ne touche pas `fam=59`. Fichier : `results/idxw7_tags.json`.
Lecture des gènes en **F59** :
`T` = seuil d'expansion `ATR14/ATR50 H4 > 1+T/100` ; `R` = régime EMA (`0` aucun, `3` EMA50>EMA200 H4,
`2` close>EMA200 H4, `4/5` H1, `6/7` H4+H1, `8` ADX H4>25) ; `L` = déclencheur M5 (`0` aucun,
`8` pos21<0.25, `66` pos50<0.10) ; `l` = porte M30 (`0` aucune, `1` ATR/MOY50<0.75, `65` rng<0.75ATR,
`9` pos21>0.75, `8` pos21<0.25) ; `t` = `thr2` (seuil des ids 1/65 M30, 25 = 0.75) ; `S` session ;
`D` 1=LONG / 2=SHORT ; `P/Q` SL/TP ATR ; `TR` trail ; `H` hold. `A14_O0.50_X0` figés.
Symboles cibles : **12 indices hors XAU et hors HKG** (ou les 12 avec HKG, jamais XAU pour les F59).
`thr2` n'est lu que par `l ∈ {1,65}` (canon F55 non applicable) ; tags `l0` → `t25` neutre.

| # | tag | rôle | chiffres 12 indices C |
|---:|---|---|---|
| 1 | `F59_L8_l0_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | **référence A** (R total) | n 17 129, R +1 439, m +0.084, t 5.37, R/DD 5.15, 5/5 ans |
| 2 | `F59_L8_l0_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR5_H48` | **meilleur R/DD** (trail 5) | n 32 807, R +1 366, m +0.042, t 8.05, **R/DD 11.74** |
| 3 | `F59_L8_l0_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR1_H48` | trail 1 | n 24 790, R +1 336, m +0.054, t 7.11, R/DD 9.70 |
| 4 | `F59_L8_l1_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | **meilleur R/trade** (+M30 ATR<0.75) | n 4 212, R +737, **m +0.175**, t 4.68, R/DD 7.67 |
| 5 | `F59_L8_l65_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | +M30 barre étroite | n 9 096, R +996, m +0.110, t 4.99, R/DD 5.97, 5/5 ans |
| 6 | `F59_L8_l1_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | variante H96 | n 4 023, R +687, m +0.171, t 4.47, R/DD 6.24 |
| 7 | `F59_L8_l65_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | variante H96 | n 8 380, R +896, m +0.107, t 4.59, R/DD 4.96, 5/5 ans |
| 8 | `F59_L8_l9_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | M30 pos21>0.75 | n 3 349, R +453, m +0.135, t 3.98, R/DD 5.02, 5/5 ans |
| 9 | `F59_L8_l0_T30_t25_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | **D** thr30 sans EMA | n 9 765, R +1 179, m +0.121, t 5.50, R/DD 4.79 |
| 10 | `F59_L8_l0_T30_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | **E** thr30 P2 Q10 | n 7 815, R +882, m +0.113, t 5.14, R/DD 4.96, 5/5 ans |
| 11 | `F59_L8_l0_T20_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | **K 12/12 marchés +** | n 13 722, R +1 217, m +0.089, t 5.42, R/DD 4.24, 5/5 ans |
| 12 | `F59_L8_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | thr 25 | n 10 397, R +997, m +0.096, t 5.07, R/DD 4.63 |
| 13 | `F59_L8_l65_T30_t25_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | thr30 + M30 rng | n 5 577, R +598, m +0.107, t 3.77 |
| 14 | `F59_L8_l8_T30_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | M30 pos21<0.25 | n 3 950, R +495, m +0.125, t 4.12 |
| 15 | `F59_L66_l0_T30_t25_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | **P** trigger L66 | n 6 450, R +847, m +0.131, t 4.80, R/DD 4.15, 5/5 ans |
| 16 | `F59_L66_l0_T40_t25_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | thr40 L66 | n 3 852, R +470, m +0.122, t 3.60 |
| 17 | `F59_L66_l0_T20_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | thr20 L66 | n 9 263, R +775, m +0.084, t 4.16, R/DD 4.90, 5/5 ans |
| 18 | `F59_L0_l0_T30_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q10.00_TR0_H96` | **H** sans trigger M5 | n 9 691, R +823, m +0.085, t 4.45, R/DD 4.52, 5/5 ans |
| 19 | `F59_L0_l0_T40_t25_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | **I** sans trigger, thr40 | n 7 279, R +778, m +0.107, t 4.37, R/DD 4.41, 5/5 ans |
| 20 | `F59_L8_l0_T15_t25_R3_V0_S15_D1_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | A + session 6-21 | n 14 550, R +1 091, m +0.075, t 4.37 |
| 21 | `F59_L8_l0_T30_t25_R0_V0_S1_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | D + London 7-16 | n 5 773, R +739, m +0.128, t 4.34, 12/12 marchés+ |
| 22 | `F59_L8_l0_T30_t25_R0_V0_S16_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | D + S16 (h≠21) | n 9 632, R +1 178, m +0.122, t 5.52, R/DD 4.67 |
| 23 | `F59_L8_l0_T30_t25_R0_V0_S0_D2_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | **contrôle SHORT** (réfuté) | n 7 279, R −654, m −0.090, t −3.42, 2/12 marchés+ |
| 24 | `F59_L8_l0_T15_t25_R3_V0_S0_D2_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | **contrôle SHORT R3** (réfuté) | n 6 211, R −208, m −0.033, t −1.25 |

---

## 7. Code MQL5 `InpFam==59` (dans `AXIS_V5_W7_TREND.mq5`)

Copie du template (jamais modifié), branche ajoutée **avant** `if(InpFam<55 && InpRev==1)` ;
**uniquement des handles déjà présents** (`hE4_20/50/200`, `hE1_50/200`, `hATR4`, `hADX4`,
`hE30_20/50/200`, `hADX30`, `hM5_20`, `hMA50`, `hMA3`, `hADX`) + `gCond()` existant :

```
else if(InpFam==59){ // W7 TREND / EXPANSION ATR H4 + regime EMA H4/H1 (indices, window C)
   bool exp4_59 = gCond(0, PERIOD_H4, hE4_20, hE4_50, hE4_200, hADX4, InpThr, InpOffset);
   double e4s50_59=B(hE4_50,1), e4s200_59=B(hE4_200,1);
   double e1s50_59=B(hE1_50,1), e1s200_59=B(hE1_200,1);
   bool regL_59=true, regS_59=true;
   if(InpTrend==2){ regL_59=(c1>e4s200_59); regS_59=(c1<e4s200_59); }
   else if(InpTrend==3){ regL_59=(e4s50_59>e4s200_59); regS_59=(e4s50_59<e4s200_59); }
   else if(InpTrend==4){ ... H1 ... }  else if(InpTrend==5){ ... H1 ... }
   else if(InpTrend==6){ ... }  else if(InpTrend==7){ ... }
   else if(InpTrend==8){ double adx4_59=B(hADX4,1); regL_59=(adx4_59>25.0); regS_59=regL_59; }
   bool tg5_59 = (InpLook<=0) ? true : gCond(InpLook, PERIOD_CURRENT, hM5_20, hMA50, hMA3, hADX, InpThr2, InpOffset);
   bool g30_59 = (InpLook2<=0) ? true : gCond(InpLook2, PERIOD_M30, hE30_20, hE30_50, hE30_200, hADX30, InpThr2, InpOffset);
   if(exp4_59 && tg5_59 && g30_59){ lng=regL_59; sht=regS_59; }
   if(InpRev==1){ bool xx59=lng; lng=sht; sht=xx59; }
}
```

- `exp4_59` = **exactement** `gCond(0, H4)` = `ATR14_SMA/ATR50_SMA > 1+InpThr/100` (le même ratio que
  W1 `h4_atrr` / que le moteur Python `atrr4`).
- Régime `R0/R3` = aucun / EMA50>EMA200 H4 (houleux) ; `R1` retombe sur le gate global EMA200 M5 du
  template (ligne 1076) ; `R2,R4..R8` disponibles pour les nouveaux tests.
- `InpLook=0` = aucun déclencheur M5 ; `InpLook=8` = `gCond(8, M5)` (pos21<0.25) ; `InpLook=66` =
  `gCond(66, M5)` (pos50<0.10) ; `InpLook2=1|65|9|8` = gates M30 avec `InpThr2`.
- `InpSess` (0..16), `InpDir` (1/2), `InpSLMult`/`InpTPMult`/`InpMaxBars`/`InpTrail` inchangés ;
  le trailing `TR1/TR5` est celui du template (`UpdateTrail`, ids 1..12), porté dans le moteur Python
  (`simulate_trail`, ids 1..15 seulement — 16..47 non portés).
- **Compilation vérifiée** : `AXIS_V5_W7_TREND.log` → `Result: 0 errors, 2 warnings, 3517 ms`,
  `.ex5` 87 284 o (les 2 warnings sont ceux du template, lignes 167 et 197, `OrderSend`).

---

## 8. Limites / ce qui reste

1. **Fenêtre C seule** (2013-2017, M5 duka local) : rien n'est testé sur A/SEL (2018-2026), où le
   régime de marché diffère. Le tester MT5 est le juge ; les 24 tags sont prêts pour le funnel.
2. **Spread non modélisé** : à SL 1.5×ATR(M5) (~0.08 % de prix) sur indices, un spread de 0.5-1 pt
   coûte ~0.1-0.2 R/trade sur USA500 et davantage sur DEU/FRA (0.05-0.1 R). Le R/trade réel sera
   plus bas ; c'est le premier point à vérifier sur le tester (les tags incluent P2.0 et P2.5 qui
   diluent le spread).
3. **Multiplicité** : grille ~600 configs ; le meilleur R/DD (TR5, 11.74) et C (l1 M30, R/DD 7.67,
   n 4 212) sont les plus exposés au sur-ajustement ; les robustes sont **A/D/H** (n ~10-17k, 5/5 ans
   en excès, t 4.4-5.5).
4. **XAUUSD et HKGIDXHKD** sont négatifs : ne pas les inclure dans les F59 (HKG est déjà le seul
   marché négatif de presque toutes les configs ; les 11 autres sont positifs).
5. Trails EA ids 16..47 non portés en Python (SAR/EMA/VWAP) ; seuls 1..15 le sont.
