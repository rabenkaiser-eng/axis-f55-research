# W6 — FAMILLE « DIP » (mean-reversion LONG 1h) : moteur Python + famille MQL5 `InpFam==58`

Périmètre : **indices uniquement**, M5 `C:/EAFarm/duka_m5` (`USA500IDXUSD`, `USATECHIDXUSD`,
`DEUIDXEUR`, `FRAIDXEUR`, + `XAUUSD` en contrôle), **2013-2017 = fenêtre C seulement**.
Aucun run MT5/tester, aucun pod, aucun fichier existant modifié (template intact).
Fichiers neufs :

- moteur : `scripts/idxw6_dip_engine.py` → `results/idxw6_dip.json`
- raffinement : `scripts/idxw6_refine.py` → `results/idxw6_refine.json`
- MQL5 compilé : `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W6_DIP.mq5`
  → `.ex5` **88 114 o** + `.log` **`Result: 0 errors, 2 warnings`** (les 2 warnings sont les
  `OrderSend` non testés déjà présents dans le template).

---

## 0. Résumé court

1. Le « buy the dip » 1h de W1 se code en une **famille 58** qui exige : close sous
   EMA20/50/200 M5 + RSI14 bas + **largeur BB20 étroite** (<15 bp) + close sous le plus haut
   100 barres. Variante retenue : `InpLook=5`.
2. Moteur (sorties EA : SL/TP ATR, hold max, `crossed`, `sameDayClose` 21 h UTC) :
   meilleur réglage **v5 rsi<50, bbw<15 bp, S0, SL 1.0×ATR, TP 8×ATR, H96, trail 0** →
   **n = 8 472, R = +2 790.1 R, mean +0.329 R, maxDD 50.4 R, R/DD 55.3, t = +9.93**,
   **5/5 années positives** (2013 +0.42, 2014 +0.34, 2015 +0.27, 2016 +0.33, 2017 +0.24 R/trade).
3. **XAUUSD = nul** : n = 5 197, R = +53.3, mean +0.010 R, t = +0.30 (R/DD 0.31) → exclure
   l'or des tags DIP, cohérent avec W1.
4. Contrôle « drift » : long toutes les heures (~1 bar sur 12) avec les mêmes exits →
   mean **+0.02 à +0.08 R** (R/DD 0.6–5.8) selon le symbole. L'excès DIP (~+0.33 R) n'est
   donc pas le drift haussier 2013-2017.
5. 24 tags canon-validés livrés (§5) : 16 `F58` + 8 `F55` (combinaisons gCond existants de W1).
   **Limite majeure** : fenêtre C seulement ; le juge est le tester MT5 (cf. §6).

---

## 1. Méthode du moteur

Données : CSV M5 duka, dédoublonnés par timestamp, **barres plates `h==l` supprimées**
(20 % sur indices, comme W1, évite `ATR=0`). Warm-up 210 barres. Entrée = **open de la barre
suivante** (`o[i+1]`) après clôture du signal `i` (barre 1 MQL), comme `AddVirtual` du template.
Fenêtre évaluée : 2013-01-01 → 2017-12-31 (XAUUSD charge 2012 en warm-up).

Features causales (aucune donnée > `i`) :

| feature | définition |
|---|---|
| `b_ema` | `c < EMA20_M5` et `c < EMA50_M5` et `c < EMA200_M5` |
| `b_rsi` | RSI14 M5 **version `gRsiS`** (moyenne simple des gains/pertes 14) `< InpThr` |
| `b_cp` | `(c-l)/(h-l) < 0.35` (clôture dans le bas de la bougie) |
| `b_lw` | `(min(o,c)-l)/(h-l) > 0.15` (mèche basse) |
| `b_bb` | `4*std20(close)/close*10000 < InpThr2` (largeur BB en **bp**, q25 W1 ≈ 14.3) |
| `b_hh` | `c < max(high, 100 barres précédentes)` (`dhh100 > 0`) |
| `b_h4` / `b_h1` | `c < EMA200_H4` / `c < EMA200_H1` (dernière barre HTF **clôturée**) |

Variantes codées dans `InpFam==58` **et** dans le moteur (même mapping `InpLook`) :

| `InpLook` | condition |
|---:|---|
| 1 | `b_ema & b_rsi` |
| 2 | + `b_cp` |
| 3 | + `b_cp & b_lw` |
| 4 | + `b_cp & b_lw & b_bb` |
| **5** | `b_ema & b_rsi & b_bb & b_hh` ← **meilleure** |
| 6 | `b_ema & b_rsi & b_bb & b_h4` |
| 7 | `b_ema & b_rsi & b_cp & b_lw & b_bb & b_hh & b_h4` |
| 8 | score ≥ 5 / 8 des `b_*` |

Sorties portées du template (`StepVirtuals`) : ATR d'exit = Wilder RMA14 ; SL = `sl×ATR`,
TP = `tp×ATR` ; SL testé avant TP ; gap → fill au `open` (SL) ; sortie `hold` max ;
`crossed` (changement de jour) et `sameDayClose` (h ≥ 21 UTC & entrée < 21) ; **une seule
position à la fois** (sélection séquentielle gloutonne). Trail optionnel = `peak − k×ATR(entrée)`
(k balayé 0..5 ; **différent** des codes `InpTrail` 1..47 du template → tags livrés en `TR0`).

Grille : Stage 1 = 92 configs signal (`v` 1..8 × `rsi` 35/40/45/50 × `bbw` 12/15/18/22,
dédupliqué pour v1..3) sur forward 12 barres (les moyennes forward sont polluées par les gaps
extrêmes 2013 : pour le meilleur signal, mean +1.28 ATR mais **médiane +0.39 ATR**,
moyenne winsorisée ±10 = +0.25 ATR, 56.6 % positifs). Stage 2 = 61 configs signal ×
2 sessions {S0,S14} × 18 exits (`sl` 1.5/2.0/2.5 × `tp` 4/6/8 × `hold` 48/96) = **2 196 lignes**.
Stage 3 (`idxw6_refine.py`) = grille fine autour de v5 : `rsi` 35..50 × `bbw` 15/18/22 ×
`sl` 1.0/1.25/1.5/2.0 × `tp` 8/10 × `hold` 48/96 (288 réglages), puis balayages trail/session.

---

## 2. Meilleur réglage (moteur)

**`v5, RSI < 50, BBW < 15 bp, S0, SL 1.0 ATR, TP 8.0 ATR, hold 96, trail 0, D1`**
→ tag de référence : `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96`

### Pool 4 indices (USA500, USATECH, DEU, FRA)

| année | n | R | mean R/trade |
|---|---:|---:|---:|
| 2013 | 1 823 | +759.8 | +0.417 |
| 2014 | 3 309 | +1 132.7 | +0.342 |
| 2015 | 817 | +218.2 | +0.267 |
| 2016 | 753 | +250.1 | +0.332 |
| 2017 | 1 770 | +429.4 | +0.243 |
| **total** | **8 472** | **+2 790.1** | **+0.329** |

**maxDD = 50.4 R, R/DD = 55.3, t = +9.93** (t sur R/trade ; trades séquentiels par symbole,
poolés entre symboles — DD du pool = somme des courbes concaténées, borne haute).

Par symbole (mêmes exits) :

| symbole | n | R | mean | maxDD | R/DD | t |
|---|---:|---:|---:|---:|---:|---:|
| USA500IDXUSD | 2 814 | +714.2 | +0.254 | 48.0 | 14.88 | +4.54 |
| USATECHIDXUSD | 2 036 | +685.9 | +0.337 | 33.7 | 20.33 | +4.94 |
| DEUIDXEUR | 1 954 | +675.9 | +0.346 | 50.1 | 13.48 | +4.95 |
| FRAIDXEUR | 1 668 | +714.1 | +0.428 | 50.4 | 14.17 | +5.59 |
| **XAUUSD (contrôle)** | **5 197** | **+53.3** | **+0.010** | 173.9 | **0.31** | **+0.30** |

XAUUSD par année : 2013 −31.9 / 2014 +95.8 / 2015 +54.2 / 2016 −20.3 / 2017 −44.5 R → nul.

### Top de la grille fine (pool 4 indices, 2013-2017)

| v | rsi | bbw | sess | sl | tp | hold | n | R | mean | dd | R/DD | t |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 50 | 15 | 0 | 1.00 | 8 | 96 | 8 472 | +2 790 | +0.329 | 50.4 | **55.3** | +9.93 |
| 5 | 45 | 15 | 0 | 1.00 | 8 | 48 | 8 145 | +2 477 | +0.304 | 49.6 | 49.9 | +9.50 |
| 5 | 50 | 15 | 0 | 1.00 | 10 | 48 | 9 052 | +2 781 | +0.307 | 57.3 | 48.5 | +9.54 |
| 5 | 50 | 15 | 0 | 1.00 | 8 | 48 | 9 084 | +2 704 | +0.298 | 55.7 | 48.5 | +9.92 |
| 5 | 50 | 18 | 0 | 1.00 | 8 | 48 | 11 999 | +2 930 | +0.244 | 60.5 | 48.4 | +9.62 |
| 5 | 45 | 15 | 0 | 1.25 | 10 | 96 | 6 627 | +2 206 | +0.333 | 46.1 | 47.9 | +9.15 |
| 5 | 40 | 18 | 0 | 1.25 | 8 | 96 | 7 476 | +2 252 | +0.301 | 47.9 | 47.1 | +9.76 |
| 5 | 40 | 18 | 0 | 1.50 | 8 | 96 | 6 822 | +1 878 | +0.275 | 42.9 | 43.8 | +9.49 |
| 5 | 50 | 18 | 0 | 1.50 | 6 | 96 | 9 030 | +1 720 | +0.191 | 39.7 | 43.3 | +8.80 |
| 4 | 50 | 18 | 0 | 1.50 | 8 | 48 | 4 773 | +1 112 | +0.233 | 33.1 | 33.6 | +7.31 |

### Effet des axes

- **Trail simple** (sur le meilleur réglage) : `k=0` R/DD 55.3 ; k=3 55.3 ; k=4 56.9 ; k=5 52.8 ;
  k=1 40.0 ; k=2 41.3 → aucun gain net clair ; garder `TR0`.
- **Session** (meilleur réglage) : S0 R/DD 55.3 (n 8472) ; **S16 (h≠21) 55.7 (n 8416)** ≈ S0 ;
  S3 (0-8 UTC) mean **+0.464** mais n 3441 et R/DD 30.3 ; S14 R/DD 30.3 ; S1/S2 R/DD 7.8/14.3.
  → S0 par défaut, S16 quasi équivalent, S3/S14 à tester comme variantes.
- **Seuils** : bbw 15 bp > 18 > 22 en R/DD ; `rsi` 40–50 domine (plus permissif = plus de fills,
  R/trade baisse un peu) ; `sl` 1.0–1.5 optimal, `tp` 8–10, `hold` 48–96 (le `sameDayClose`
  sort souvent avant).
- **Variante 4** (ajoute `b_cp & b_lw`) : n ~4 800, mean +0.23, R/DD 33.6 → moins bonne que v5.
- **Variante 8** (score ≥5/8) : très gros débit (n ≈ 35 600, R total +2 884) mais mean +0.081,
  maxDD 168 R, R/DD 17.1 → volume sans qualité.
- **Variantes 6/7** (`b_h4`, `b_h1`) : bon forward (t_fwd12 7.1/3.0) mais exits non retenus dans
  le top 60 ; tags exploratoires seulement.

---

## 3. La branche MQL5 (`InpFam==58`)

Fichier de travail : **`C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W6_DIP.mq5`**
(copie du template + insertion d'un unique `else if(InpFam==58){ ... }` avant le bloc
`if(InpFam<55 && InpRev==1)`, rien d'autre modifié).
Compilation :

```
"C:\EAFarm\MT5\IMPLAB\MetaEditor64.exe" /compile:"C:\EAFarm\MT5\IMPLAB\MQL5\Experts\eepeek\AXIS_V5_W6_DIP.mq5" /log
log AXIS_V5_W6_DIP.log : Result: 0 errors, 2 warnings, 3213 ms elapsed
AXIS_V5_W6_DIP.ex5 : 88 114 octets (présent)
```

Lecture des gènes en F58 :

- `InpLook` = **variante** 1..8 (§1) ;
- `InpThr` = seuil **RSI14** (`rsi < InpThr`) ;
- `InpThr2` = seuil **largeur BB en bp** (`4*sd20/close*10000 < InpThr2`) ;
- `InpSess` = `SessionOk()` global (0..16) ; `InpDir=1` (long only) ;
- `InpSLMult` / `InpTPMult` / `InpMaxBars` = exits du template (idem tous familles) ;
- `InpTrail` = codes du template (le moteur n'a balayé qu'un trail simple peak−k·ATR, donc
  tags livrés en `TR0`) ;
- **`InpTrend` doit rester `R0`** : `R1` est le filtre global `c > EMA200 M5`, qui interdit
  par construction toute entrée DIP (close sous EMA200). `InpTrend` 2..5 n'existe pas en F58.
- `InpLook2`, `InpOffset`, `InpAtrPer` (14), `InpVolF` (0) sont neutres.

---

## 4. Ce que le moteur ne prouve pas (à lire avant le run)

1. **Fenêtre C seulement (2013-2017)** : le « mur C » est justement la fenêtre de ce moteur ;
   le mur B (2019-2026) n'est pas couvert par `duka_m5` local. Rien ne garantit le maintien.
2. **2013-2017 est haussier** : le contrôle « long toutes les heures » avec les mêmes exits donne
   déjà mean +0.02 à +0.08 R et R/DD 0.6–5.8 ; l'excès DIP (+0.33 R) est net mais le drift
   explique une partie du niveau absolu, pas l'écart entre les deux.
3. **Gross de spread** : le CSV duka ne facture pas le spread ; le template virtuel ne le
   facture pas non plus. Le tester MT5 AXB + comptabilité interne de l'EA reste seul juge.
4. **Écarts de fills connus** : W4 a mesuré ~1.4× plus d'entrées dans le simulateur Python
   que dans le tester MT5, et une divergence R en 2019-2026. Ici `sameDayClose`, `crossed`,
   une seule position et les gaps SL→open sont portés, mais les n sont à prendre comme des
   ordres de grandeur.
5. **Outliers de gaps** : les retours forward bruts 12 barres contiennent des sauts de 10–47 ATR
   (2013) ; les stats de simulation sont bornées par SL/TP sauf gap SL→open (impact
   défavorable, pas favorable), mais les moyennes forward du Stage 1 sont, elles, polluées
   (utiliser médiane/winsorisé).
6. **Multiplicité** : grille ~2 500 réglages ; le meilleur est choisi sur la même fenêtre C.
   Les tags §5 servent à trancher sur le tester, pas à conclure ici.

---

## 5. Les 24 tags prêts à tester (canon-validés)

Validation `scripts/evolve_gen_72.py` : `parse_tag()` OK et `canon_tag(tag) == tag` pour les
24 (24 uniques). `F58` : `InpLook`=variante, `T`=RSI, `t`=bbw bp ; `F55` : combinaisons gCond
existants issus de W1 (§5 de `idxw1_oracle_features.md`). Exits figés `A14_O0.50_X0` (F58) /
`A14_O0.50` (F55). Symboles cibles : 4 indices (`USA500IDXUSD`, `USATECHIDXUSD`, `DEUIDXEUR`,
`FRAIDXEUR`) ; **XAUUSD exclu** des F58.

### Famille 58 (16 tags)

| # | tag | rôle |
|---|---|---|
| 1 | `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96` | **référence** (meilleur R/DD 55.3) |
| 2 | `F58_L5_l25_T50_t15_R0_V0_S16_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96` | S0→S16 (h≠21) |
| 3 | `F58_L5_l25_T50_t15_R0_V0_S14_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96` | S0→S14 (fin US/nuit) |
| 4 | `F58_L5_l25_T50_t15_R0_V0_S3_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96` | S0→S3 (Asie, mean +0.46) |
| 5 | `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.25_Q8.00_TR0_H96` | SL 1.0→1.25 |
| 6 | `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | SL 1.0→1.50 |
| 7 | `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H48` | H96→H48 |
| 8 | `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.00_Q10.00_TR0_H48` | TP 8→10, H48 |
| 9 | `F58_L5_l25_T45_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96` | RSI 50→45 |
| 10 | `F58_L5_l25_T45_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.25_Q10.00_TR0_H96` | RSI45, SL1.25, TP10 |
| 11 | `F58_L5_l25_T40_t18_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | RSI40, bbw18, SL1.5 |
| 12 | `F58_L5_l25_T45_t18_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | RSI45, bbw18, SL1.5 |
| 13 | `F58_L4_l25_T50_t18_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H48` | variante 4 (+cp+lw) |
| 14 | `F58_L6_l25_T45_t12_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | variante 6 (+EMA200 H4), exploratoire |
| 15 | `F58_L8_l25_T50_t12_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H48` | variante 8 (score≥5/8, gros n) |
| 16 | `F58_L7_l25_T45_t12_R0_V0_S0_D1_A14_O0.50_X0_P1.50_Q8.00_TR0_H96` | variante 7 (toutes portes), exploratoire |

### Combinaisons gCond existants F55 (8 tags, canon-validés)

| # | tag | rôle |
|---|---|---|
| 17 | `F55_L0_l65_T30_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | H4 ATR-exp t30 + M30 barre étroite + M5 contraction, H96 |
| 18 | `F55_L0_l65_T30_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | idem #17, H96→H48 |
| 19 | `F55_L0_l1_T30_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H96` | M30 id1 t20 au lieu de l65 |
| 20 | `F55_L10_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | H4 id10 (close<EMA200−1ATR) |
| 21 | `F55_L70_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | H4 id70 (box 6h pos<0.20) |
| 22 | `F55_L70_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | idem #21, trigger M30 id1 |
| 23 | `F55_L15_l65_T25_t50_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR0_H48` | H4 id15 (bear pullback EMA50) |
| 24 | `F55_L0_l65_T20_t50_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48` | M5 id69 (close haut du range jour) |

Contrôles internes recommandés : #1 vs #5/#6 (SL), #1 vs #7 (H), #1 vs #9 (RSI), #1 vs #11/#12
(RSI×bbw), #17 vs #18 (H), #21 vs #22 (look2), #1..4 (session).

---

## 6. Livrables

- MQL5 compilé : `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_W6_DIP.ex5`
  (source `AXIS_V5_W6_DIP.mq5`, log `AXIS_V5_W6_DIP.log`, `Result: 0 errors`).
- Moteur : `C:/EAFarm/repo_agent/scripts/idxw6_dip_engine.py`,
  `C:/EAFarm/repo_agent/scripts/idxw6_refine.py` ;
  résultats : `results/idxw6_dip.json`, `results/idxw6_refine.json`.
- Prochaine étape (hors périmètre W6) : injecter les 24 tags, sweep 2 fenêtres C + SEL/B,
  garder si `R>0` et `t≥1.5` dans les deux avec `n≥150`/fenêtre, classer sur `R/dd`.
