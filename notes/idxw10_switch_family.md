# W10 — FAMILLE "REGIME SWITCH" + PORTEFEUILLE INDICES (moteur Python + F60 MQL5 compilé)

Périmètre : indices seulement. Aucun run MT5/tester, aucun pod, aucun fichier existant modifié.
Scripts neufs : `scripts/idxw10_switch.py` (moteur numpy, 1 process, ~6 min, RAM ~300 Mo),
`scripts/idxw10_corr.py` (corrélations + split fenêtres C/post-C).
Résultats : `results/idxw10_switch.json`, `results/idxw10_tags.json`.
EA compilé : `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W10_SWITCH.mq5` + `.ex5`.

## 0. Données et méthode (à lire avant les chiffres)

- **Données** : `duka_m5/<SYM>/*.csv` = 2012-2017 (**fenêtre C**) **+**
  `m5_new/bar_<SYM>_M5.csv` / `m5_2018/bar_<SYM>_M5.csv` = 2018-01-02 → 2026-09-30
  (**post-C**) pour **les 15 indices** (couvre le constat « bull 2012-17 / bear 2018+2022 »).
  Les barres plates (`high==low`, marché fermé) sont supprimées. 15 symboles,
  0.38–1.05 M barres M5 chacun (~10.1 M barres au total).
- **Unité** : `R = (close[t+h] − close[t]) / ATR14_M5[t]`, long. Short = `−R`.
  `h ∈ {12, 48, 96, 288}` barres M5 (= 1 h / 4 h / 8 h / 24 h).
- **Régime causal** : EMA50/EMA200 sur barres H4 agrégées (idem H1, M30), remappées sur
  chaque barre M5 en n'utilisant que la **dernière barre HTF clôturée** (warm-up 200 barres HTF).
  `bull = EMA50 > EMA200`, `bear = EMA50 ≤ EMA200`.
- **Groupes mesurés** dans chaque régime : `mom_long` = `ret1>0 → long` ; `mr_long` = `ret1<0 → long` ;
  `follow` = suivre le mouvement dans les 2 sens (`sign(ret1)·fwdR`) ; `fade` = le contrer (`−follow`).
- **t ajusté overlap** : `t_adj = t_naïf / sqrt(h)` (fenêtres forward glissantes).
- **Simulateur d'exits** : logique du template portée (SL/TP = `sl/tp·ATR14` entrée = open barre
  suivante, SL testé avant TP, gap → open, sortie max `hold`, **day-cross**, **sameDayClose h≥21**).
  ⚠️ Comme W4 : ce simulateur Python génère ~1.4× plus d'entrées que le tester MT5 → les R
  ci-dessous sont des **comparaisons relatives** (mêmes entrées/même moteur), le juge reste MT5.

---

## 1. Ce que dit le moteur : momentum vs mean-reversion PAR REGIME

### 1.1 H4, poolé 2012-2026, tous ATR (mean R par trade ; n ; t_adj)

| régime | h | `mom_long` (ret1>0→L) | `mr_long` (ret1<0→L) | `follow` (2 sens) | `fade` (2 sens) |
|---|---:|---|---|---|---|
| **bull** | 12 | +0.0085 (n 3.32M, t 1.53) | **+0.0313** (n 3.23M, t 5.46) | −0.0111 (t −2.79) | +0.0111 (t 2.79) |
| **bull** | 48 | +0.0717 (t 3.01) | **+0.0928** (t 3.82) | −0.0095 (t −0.56) | +0.0095 (t 0.56) |
| **bull** | 96 | +0.1689 (t 3.59) | **+0.1839** (t 3.84) | −0.0053 (t −0.16) | +0.0053 (t 0.16) |
| **bull** | 288 | +0.5486 (t 4.44) | **+0.5715** (t 4.55) | −0.0044 (t −0.05) | +0.0044 (t 0.05) |
| **bear** | 12 | +0.0357 (n 1.84M, t 4.73) | **+0.0515** (n 1.81M, t 6.71) | −0.0076 (t −1.40) | +0.0076 (t 1.40) |
| **bear** | 48 | +0.1623 (t 5.08) | **+0.1817** (t 5.60) | −0.0082 (t −0.36) | +0.0082 (t 0.36) |
| **bear** | 96 | +0.3411 (t 5.37) | **+0.3475** (t 5.39) | −0.0002 (t −0.01) | +0.0002 (t 0.01) |
| **bear** | 288 | +1.0227 (t 6.13) | +1.0172 (t 6.02) | +0.0116 (t 0.10) | −0.0116 (t −0.10) |

**Résultat 1 (négatif sur la prémisse)** : sur M5 `ret1`, **la mean-reversion LONG bat le momentum
LONG dans les DEUX régimes et à tous les horizons** (bull h12 : +0.031 vs +0.009 ; bear h12 :
+0.052 vs +0.036 ; l'écart est le plus net en bull). Il n'y a **pas de retournement de signe
momentum↔MR** entre régime H4 bull et bear. En symétrique, `fade` (contrer) est positif dans les
deux régimes (`follow` négatif en bull) → le bord est contrarian partout, pas basculant.
Idem en régime **H1** (bull h12 : mr +0.042 vs mom +0.008 ; bear : mr +0.034 ≈ mom +0.034) et
**M30** (bull h12 : mr +0.048 vs mom +0.012 ; bear : mr +0.027 ≈ mom +0.028).

### 1.2 Le « retournement » existe, mais c'est le drift calendaire, pas le régime H4

Split C (2012-2017) vs post-C (2018-2026), H4, mean R :

| régime | groupe | h | **C 2012-17** (n) | **post-C 2018-26** (n) |
|---|---|---:|---|---|
| bull | mom_long | 12 | +0.0075 (972k) | +0.0089 (2.34M) |
| bull | mr_long | 12 | +0.0385 (957k) | +0.0283 (2.28M) |
| bear | mom_long | 12 | +0.0584 (548k) | +0.0260 (1.29M) |
| bear | mr_long | 12 | +0.0842 (541k) | +0.0376 (1.27M) |
| bull | mr_long | 96 | +0.1504 | +0.1980 |
| bear | mr_long | 96 | +0.4811 | +0.2905 |

Par année (H4, bull, `mr_long`, h=12) : 2015 −0.025 ; 2018 −0.035 ; 2022 −0.018 (les 3 seules
négatives) vs 2013 +0.070, 2017 +0.096, 2019 +0.058, 2025 +0.063. **Les années perdantes
(2015, 2018, 2022) sont négatives pour les DEUX groupes** (bull mom h12 : 2018 −0.037, 2022
−0.060) : c'est le marché qui baisse, pas le momentum qui s'inverse par rapport à la MR.

### 1.3 Filtre ATR (`atr_ratio = ATR14 / moyenne50 ATR`)

| cellule (H4) | ATR bas (<0.8) | ATR mid (0.8–1.25) | ATR haut (≥1.25) |
|---|---:|---:|---:|
| bull h12 mr_long | +0.0317 (n 828k, t 2.65) | +0.0413 (n 1.74M, t 5.34) | +0.0044 (n 661k, t 0.37) |
| bull h96 mr_long | +0.2618 (t 2.48) | +0.1990 (t 3.06) | +0.0464 (t 0.52) |
| bear h12 mr_long | +0.0787 (t 4.77) | +0.0470 (t 4.58) | +0.0300 (t 1.88) |
| bull h96 mom_long | +0.2558 (t 2.48) | +0.1664 (t 2.61) | +0.0648 (t 0.74) |

→ **ATR haut tue l'edge** (t < 1) ; ATR bas/mid porte tout. Cohérent avec W4 : filtrer l'ATR
élevé (ou garder `volf` bas) est le seul axe ATR utile, et il ne crée pas de bascule de régime.

---

## 2. Corrélations inter-indices (rendements quotidiens)

Corrélation moyenne par symbole (15 indices ; C = 2012-17, post-C = 2018-26) — les plus
**complémentaires** (corr faible) en tête :

| indice | corr moy C | corr moy post-C | moyenne |
|---|---:|---:|---:|
| **XAUUSD** | **−0.134** | **+0.111** | **−0.012** |
| **HKGIDXHKD** | 0.397 | 0.355 | **0.376** |
| ITAIDXEUR | 0.382 | 0.625 | 0.504 |
| JPNIDXJPY | 0.474 | 0.584 | 0.529 |
| AUSIDXAUD | 0.501 | 0.623 | 0.562 |
| ESPIDXEUR | 0.567 | 0.565 | 0.566 |
| CHEIDXCHF | 0.530 | 0.615 | 0.573 |
| USATECHIDXUSD | 0.568 | 0.597 | 0.583 |
| GBRIDXGBP | 0.627 | 0.649 | 0.638 |
| USA30IDXUSD | 0.615 | 0.667 | 0.641 |
| USA500IDXUSD | 0.631 | 0.672 | 0.651 |
| DEUIDXEUR | 0.636 | 0.692 | 0.664 |
| FRAIDXEUR | 0.661 | 0.680 | 0.671 |
| EUSIDXEUR | 0.664 | 0.701 | 0.682 |

Paires les plus décorrélées : XAU vs tout (0.06–0.15 en post-C : ESP 0.064, CHE 0.069, FRA 0.085,
DEU 0.100, USA500 0.127) ; **hors XAU** : USATECH–HKG **0.313** (post-C 0.294), USA500–HKG 0.332,
USA30–HKG 0.325, HKG–AUS 0.360, HKG–JPN 0.371, USATECH–ESP 0.404. Les US (USA500/USATECH)
sont à **0.936** entre eux (post-C) et les européens DEU/FRA/EUS/ESP à 0.75–0.85 → un panier
ne doit prendre **qu'un seul nom US et un seul nom EU**.
**Panier complémentaire proposé (4 sleeves)** : `{XAUUSD, HKGIDXHKD, JPNIDXJPY (ou AUSIDXAUD),
USATECHIDXUSD (ou USA500IDXUSD)}` — corr moyenne pondérée ~0.35, XAU ≈ 0. Corr complètes par
fenêtre dans `results/idxw10_switch.json` (`corr.mat_C`, `corr.mat_postC`).

---

## 3. Règle "switch" mesurée (SL/TP ATR + hold + day-cross + 21h)

Entrées sans chevauchement (1 position/symbole), long only, entrée à l'open de la barre suivant
le signal, `P=2.5, Q=8.0, H=96` par défaut, pool des 15 indices (2012-2026, 15.4 M barres) :

| config (D1 long) | n | R total | mean R | maxDD (R) | **R/DD** | t | win |
|---|---:|---:|---:|---:|---:|---:|---:|
| `switch_H4` L0 (bull→momentum, bear→MR) | 312 416 | +5 172.3 | +0.0166 | 1 413.3 | **3.66** | 5.91 | 34.9 % |
| `switch_H4_inv` L1 (bull→MR, bear→mom) | 315 852 | +5 448.4 | +0.0172 | 1 579.0 | 3.45 | 6.18 | 34.8 % |
| **`always_mr` L2 (MR long partout, sans régime)** | 319 497 | **+6 144.7** | **+0.0192** | **1 346.1** | **4.56** | **6.93** | 34.9 % |
| `always_mom` L3 (momentum long partout) | 308 780 | +4 444.3 | +0.0144 | 1 632.1 | 2.72 | 5.12 | 34.9 % |
| `switch_H1` | 313 514 | +4 814.0 | +0.0154 | 1 456.0 | 3.31 | 5.49 | 34.9 % |
| `switch_M30` | 313 977 | +4 562.5 | +0.0145 | 1 531.0 | 2.98 | 5.20 | 34.8 % |
| `switch_H4` + ATR≥1.25 | 165 894 | +2 240.8 | +0.0135 | 667.8 | 3.36 | 3.49 | 33.6 % |
| `switch_H4` + ATR<0.80 | 134 837 | +2 663.2 | +0.0198 | 915.4 | 2.91 | 4.54 | 37.1 % |
| `switch_H4` P2.0 Q8 H96 | 361 201 | +7 098.6 | +0.0197 | 1 665.1 | 4.26 | 6.59 | 30.4 % |
| `switch_H4` H48 | 420 556 | +4 979.0 | +0.0118 | 1 702.0 | 2.93 | 5.28 | 38.7 % |
| `switch_H4` H288 | 274 545 | +5 190.0 | +0.0189 | 1 226.6 | **4.23** | 6.15 | 32.9 % |

**Verdict 2 (négatif sur la règle switch)** : la bascule « bull→momentum / bear→MR » (**L0**,
celle demandée) fait **3.66 R/DD**, **moins bien que la MR long sans aucun régime (L2, 4.56)**
et à peine mieux que la bascule inverse (L1, 3.45) ou que le momentum seul (L3, 2.72). Le régime
H4 n'ajoute donc presque rien : la règle utile est **MR long (ret1<0 → long)**, le régime ne
sert qu'à choisir entre deux moitiés du même bord contrariant. H4 > H1 > M30 (le HTF lisse).

### 3.1 `switch_H4` par fenêtre et par année (P2.5 Q8 H96)

| fenêtre | n | R | mean | dd | R/DD | t |
|---|---:|---:|---:|---:|---:|---:|
| C 2012-2017 | 94 073 | +923.7 | +0.0098 | 1 413.3 | 0.65 | 1.88 |
| post-C 2018-2026 | 218 343 | +4 248.6 | +0.0195 | 1 246.4 | 3.41 | 5.87 |

Par année (R) : 2012 −38 ; 2013 +502 ; 2014 +419 ; **2015 −586** ; 2016 −141 ; 2017 +768 ;
**2018 −512** ; 2019 +1 396 ; 2020 +364 ; 2021 +415 ; **2022 −784** ; 2023 +1 105 ;
2024 +1 022 ; 2025 +1 353 ; 2026 −112.
→ Les 3 années « mur C/B » (2015, 2018, 2022) restent négatives. Le R/dd 4.56 global est
tiré par post-C ; **en C le R/DD est 0.65 (n=94k)** → un sleeve indices n'est pas encore
au niveau FX (R/dd 12.7).

### 3.2 Par symbole (switch_H4, C vs post-C)

| symbole | C n | C R | C R/DD | post-C n | post-C R | post-C R/DD |
|---|---:|---:|---:|---:|---:|---:|
| USATECHIDXUSD | 6 771 | +423.4 | **4.76** | 18 186 | +680.4 | **6.14** |
| USA30IDXUSD | 6 847 | +374.2 | 3.87 | 18 083 | +552.3 | 6.77 |
| DEUIDXEUR | 7 434 | +275.4 | 2.67 | 18 400 | +389.1 | 3.37 |
| USA500IDXUSD | 7 045 | +158.9 | 1.35 | 17 975 | +666.8 | 8.43 |
| JPNIDXJPY | 7 605 | +128.3 | 0.71 | 17 104 | +510.6 | 4.99 |
| ITAIDXEUR | 2 568 | +55.6 | 0.51 | 8 063 | +250.8 | 1.29 |
| AUSIDXAUD | 7 763 | +23.0 | 0.12 | 15 250 | +118.3 | 1.13 |
| FRAIDXEUR | 7 437 | −74.3 | −0.39 | 11 176 | +103.3 | 0.98 |
| EUSIDXEUR | 5 697 | −57.0 | −0.31 | 10 138 | +66.6 | 0.44 |
| ESPIDXEUR | 5 078 | −66.4 | −0.43 | 9 622 | +243.4 | 1.39 |
| GBRIDXGBP | 7 242 | −32.0 | −0.21 | 17 485 | +103.4 | 0.82 |
| CHEIDXCHF | 5 418 | −89.2 | −0.50 | 10 288 | −24.6 | −0.14 |
| HKGIDXHKD | 3 945 | −60.8 | −0.30 | 11 203 | −269.9 | −0.65 |
| XAUUSD | 13 223 | −135.5 | −0.47 | 19 092 | +581.2 | 3.90 |
| USSC2000IDXUSD | 0 | — | — | 16 278 | +276.9 | 2.99 |

→ **3 symboles positifs dans les DEUX fenêtres avec R/DD > 1 : USATECH, USA30, DEU** (+ USA500
et JPN positifs mais R/DD < 1 en C). XAU fort en post-C mais négatif en C ; HKG le pire.

---

## 4. Famille MQL5 `InpFam==60` "SWITCH"

Fichier de travail (copie du template, template intact) :
`C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W10_SWITCH.mq5`
Compilation : `MetaEditor64.exe … /compile:… /log:…` → **`Result: 0 errors, 2 warnings`**
(les 2 warnings sont préexistants : `OrderSend` non vérifié l.167/197) **+ `.ex5` 86 900 octets**
(14:43). Log : `AXIS_V5_W10_SWITCH.log`.

Code ajouté (branche `else if(InpFam==60)` après F56, handles existants `hE4_50`/`hE4_200`) :

```mql5
else if(InpFam==60){ // W10 REGIME SWITCH : regime H4 (EMA50>EMA200) -> momentum vs mean-reversion
   double e50h=B(hE4_50,1), e200h=B(hE4_200,1);
   bool bull=(e50h>0 && e200h>0 && e50h>e200h);
   bool mom=(c1>c2);   // ret1 M5 > 0
   bool tl=false, ts=false;
   if(InpLook==0){ tl=(bull&&mom)||(!bull&&!mom); ts=(bull&&!mom)||(!bull&&mom); }
   else if(InpLook==1){ tl=(bull&&!mom)||(!bull&&mom); ts=(bull&&mom)||(!bull&&!mom); }
   else if(InpLook==2){ tl=(!mom); ts=mom; }
   else { tl=mom; ts=(!mom); }
   if(InpRev==1){ bool xx=tl; tl=ts; ts=xx; }
   lng=tl; sht=ts;
}
```

- `InpLook` = **mode** : `0` = switch demandé (bull→momentum, bear→MR, mesure 3.66 R/DD) ;
  `1` = switch inversé (bull→MR, bear→momentum, 3.45) ; `2` = **toujours MR** (4.56, le meilleur) ;
  `3` = toujours momentum (2.72).
- `InpDir` : `D1` long only, `D2` short only, `D0` = les deux (prend `lng` si vrai sinon short).
- `InpRev==1` inverse long/short ; `InpTrend/Volf/Sess/InpSLMult/InpTPMult/InpTrail/InpHold`
  restent les gates/exits standards du template. `InpLook2` est un gène mort en F60 (laisser `l10`).
- Le switch est **sans paramètre de seuil** : `momentum = c1>c2` (ret1>0), `MR = c1<c2`.
- Non testé au tester MT5 (interdit ici) : le simulateur Python diverge du tester (~1.4× fills,
  cf W4) → **les R ci-dessus sont des comparaisons relatives**, pas des R MT5.

## 5. 24 tags F60 prêts à tester (canon-validés 24/24, `evolve_gen_72.canon`)

Tous `S0 V0 R0 A14 O0.50 X0 l10 T25 t25`, `Q8.00 TR0 D1` :
`F60_L{mode}_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P{sl}_Q8.00_TR0_H{hold}`
- `P2.50` × modes `{L0,L1,L2,L3}` × holds `{48,96,144,288}` = 16 tags
- `P2.00` × modes `{L0,L1,L2,L3}` × holds `{96,288}` = 8 tags

```
F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48
F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H144
F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H288
F60_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48
F60_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F60_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H144
F60_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H288
F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48
F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H144
F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H288
F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48
F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96
F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H144
F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H288
F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H96
F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H288
F60_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H96
F60_L1_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H288
F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H96
F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H288
F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H96
F60_L3_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.00_Q8.00_TR0_H288
```

Contrôles appariés intégrés : `L0` (switch demandé) vs `L1` (switch inversé) vs `L2` (MR pure) vs
`L3` (momentum pur) à exits identiques ; `P2.50` vs `P2.00` ; `H48/96/144/288`.
Symboles prioritaires (positifs dans les 2 fenêtres) : **USATECHIDXUSD, USA30IDXUSD, DEUIDXEUR**,
puis USA500IDXUSD, JPNIDXJPY. Panier décorrélé : **XAUUSD, HKGIDXHKD, JPNIDXJPY/AUSIDXAUD,
USATECHIDXUSD**.

## 6. Ce qui reste / honnêteté

1. **La prémisse « switch momentum↔MR par régime H4 » n'est pas vérifiée** sur M5 `ret1` :
   la MR long gagne dans les deux régimes ; le switch L0 sous-performe la MR pure L2 (3.66 vs
   4.56 R/DD). Le seul « switch » valorisable est calendaire/drift, pas régime H4.
2. **C reste faible** : switch_H4 en C = R/DD 0.65 (t 1.88), contre 3.41 en post-C. Un book
   indices reste un sleeve 3 symboles (USATECH/USA30/DEU), pas un déblocage des 15.
3. Les chiffres ne sont pas des R MT5 : le vrai juge est le tester (lancer les 24 tags sur les
   4–5 symboles prioritaires, 2 fenêtres, avec le contrôle de non-régression FX).
4. À explorer ensuite (non fait) : MR long + filtre ATR bas (le seul filtre qui améliore le
   mean : +0.0198/trade vs 0.0135 pour ATR haut) et le mode L2 sur les 3 symboles gagnants.
