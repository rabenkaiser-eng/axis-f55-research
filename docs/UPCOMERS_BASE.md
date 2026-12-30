# UPCOMERS BASE — 2026-12-28

## Donnees
- Source : `C:/EAFarm/SHARED/BACKUP_DATA_UPCOMERS_SERVER_20260909/history/<SYM>/2026.hcc`
  (format 60 octets `<qddddqiq>` = time, o, h, l, c, tickvol, spread_pts, rv)
  → parseur `HISTORY/research/parse_hcc_v11.py`, réutilisé dans `upcomers_lib.py`.
- 49 symboles, ~60k barres M1 chacun, **échantillon ~6 jours/mois** (47 jours pour USA500, 44 EURUSD) sur 2026-01→09.
- Conversion en M5 : `C:/EAFarm/m5_up/bar_<SYM>_M5.csv` (time,o,h,l,c,vol,spread_pts).
  Regénérable : `python upcomers_lib.py`.
- Table de coût : `upcomers_costs.json` = {sym: {heure: spread_prix}} (médiane par heure,
  points convertis en prix : 0.01 indices/or, 0.001 XAG/JPY, 0.00001 FX). Regénérable : `python upcomers_costs.py`.

## Mapping (notre nom → Upcomers)
USA500IDXUSD→SPCUSD.c · USA30IDXUSD→DJCUSD.c · DEUIDXEUR→GECEUR.c · FRAIDXEUR→FRCEUR.c
· GBRIDXGBP→UKCGBP.c · USATECHIDXUSD→NACUSD.c · XAUUSD/XAGUSD/FX→idem
· USSC2000IDXUSD et ITAIDXEUR **absents** · USATECH.IDX vide.

## Spreads Upcomers vs notre SPREAD_PX
| symbole | notre | Upcomers méd | ratio |
|---|---|---|---|
| USA500IDXUSD | 0.42 | 0.48 | 1.14 |
| USA30IDXUSD | 3.40 | 1.50 | 0.44 |
| DEUIDXEUR | 1.50 | 3.70 | 2.47 |
| GBRIDXGBP | 0.78 | 1.00 | 1.28 |
| XAUUSD | 0.30 | 0.26 | 0.87 |
| XAGUSD | 0.03 | 0.048 | 1.61 |
| USATECHIDXUSD | 0.80 | 1.75 | 2.19 |
| FRAIDXEUR | 0.60 | 1.20 | 2.00 |
EURUSD : spread Upcomers ≈ 0 (1 pt à 23h) vs notre 0.00004 → fallback sur l'ancien modèle (spread_h=0).

## Comparaison des feeds (EURUSD 2026, minutes communes 48 980)
- corrélation rendements M1 **0.718** · écart prix médian **0.00004** · ratio rayon moyen **1.03**
→ volatilité identique, feed décalé.

## Recalibrage coût (fait)
- `reverse_lab.py` : `_sim_kernel` accepte `spread_h` (24 valeurs prix) — utilisé par `Engine`
  si `upcomers_costs.json` couvre le symbole (sinon ancien `spread*hmult`).
- `score_v2.py` (les 2 pods, backup `score_v2.py.bak_uc`) : `UPCOST` lit `/root/mt5/upcomers_costs.json`
  et remplace `SPREAD_PX*HMULT` par le spread horaire Upcomers quand disponible.
- `upcomers_costs.json` poussé sur les 2 pods.

## Effet sur le V150 (USA500, rescore top-300)
| combo | ancien fit | fit Upcomers |
|---|---|---|
| H4:atrHi × M30:atrHi × M5:rsiLo S sl2 tp8 H144 (n=576) | 8.683 | **8.910** |
| H4:atrHi × M30:atrHi × M5:fvgAnyS S sl1 tp8 H96 (n=887) | 6.821 | **7.695** (#2) |
| H4:atrHi × M30:atrHi × M5:atrHi S sl2 tp8 H144 (n=664) | 7.677 | 7.672 |
| H4:atrHi × M30:atrHi × M5:fvgMidS S sl1 tp8 H96 (n=713) | 6.857 | 7.259 |
Les stops serrés (sl1) gagnent → fvgAnyS passe #2.

## Test sur données Upcomers 2026 (échantillon)
V150 top sur USA500 Upcomers M5 : n=11, totR −3.9 → **non concluant** (trop peu de jours, 6/mois).
Script : `upcomers_v150.py`.

## Lancer
- `python upcomers_lib.py` (convertit tout en m5_up)
- `python upcomers_costs.py` (table spreads)
- `python v150_rescore.py USA500IDXUSD` (rescore V150 avec coût Upcomers)
- `python upcomers_v150.py USA500IDXUSD` (test 2026 Upcomers)

## EURUSD exhaustive (fait avec cout Upcomers 2026)
`python v150_exhaustive.py EURUSD` → 63 822 combos / 252 636 evals → top :
| combo | fit | n |
|---|---|---|
| **S H4:turtleS_N20 × M30:volHi × M5:emaUp sl1.5 tp8 H96** | **5.448** | 323 |
| S H4:turtleS_N20 × M30:volHi × M5:emaUp sl1.0 tp8 H96 | 4.635 | 398 |
| S H4:turtleS_N20 × M30:volHi × M5:emaUp sl2.0 tp8 H144 | 3.894 | 279 |
| L H4:atrHi × M30:atrHi × M5:emaUp sl1.5 tp8 H96 | 3.709 | 682 |
Fichier : `v150_exhaustive_EURUSD.json` (13 608 positifs).

## Livre V150 combine (USA500 + EURUSD, cout Upcomers)
| | n | totR | mean | DD | R/DD |
|---|---|---|---|---|---|
| USA500 top (atrHi×atrHi×rsiLo S sl2 tp8 H144) | 576 | 204.2 | 0.354 | 24.4 | 8.36 |
| EURUSD top (turtleS_N20×volHi×emaUp S sl1.5 tp8 H96) | 323 | 137.5 | 0.426 | 13.9 | 9.88 |
| **COMBINE** | **899** | **341.7** | | **16.7** | **20.46** |
(avant : R/DD combine 17.5 ; `v150_book.py`.)
