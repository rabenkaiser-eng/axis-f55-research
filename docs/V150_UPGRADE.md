# V150 UPGRADE — sessions + trailing + sélection symboles (2026-12-28)

## 1. Base : coût Upcomers
- `upcomers_costs.json` (spread prix par symbole×heure) → branché dans `reverse_lab.Engine`
  (`spread_h[24]`) + `score_v2.py` des 2 pods (`UPCOST`, backup `.bak_uc`).
- Alias : LIGHTCMDUSD→USOIL, BRENTCMDUSD→UKOIL. Fallback `Engine.spread` = SPREAD_PX complet.

## 2. Exhaustif V150 (63k combos × 6 exits) avec coût Upcomers — 12 symboles
| symbole | fit top | combo |
|---|---|---|
| GBRIDXGBP | 16.49 | S atrHi×atrHi×boxBrkDn sl2 tp8 H144 |
| USSC2000IDXUSD | 14.51 | (top à lire) |
| EURJPY | 10.47 | S H4:rsiHi × … |
| USA30IDXUSD | 9.83 | S volLo×atrHi×adxLo sl1 tp8 H96 |
| DEUIDXEUR | 9.50 | S atrHi×atrHi×chochS sl1.5 tp8 H96 |
| FRAIDXEUR | 9.49 | S atrHi×atrHi×fvgMidS sl2 tp8 H144 |
| USATECHIDXUSD | 8.99 | S atrHi×atrHi×atrHi sl1.5 tp8 H96 |
| USA500IDXUSD | 8.91 | S atrHi×atrHi×rsiLo sl2 tp8 H144 |
| USDJPY | 8.32 | L H4:adxHi … |
| XAUUSD | 7.56 | L atrHi×atrHi×retrL_ema20 sl2 tp8 H144 |
| EURUSD | 5.45 | S turtleS_N20×volHi×emaUp sl1.5 tp8 H96 |
| GBPUSD | 4.56 | (top à lire) |

Fichiers : `v150_exhaustive_<SYM>.json`.

## 3. Session filter + trailing (v150_upgrade.py)
Pour chaque symbole : recherche fenêtre horaire circulaire (4-24h, 24 départs) puis sweep
~800 codes trailing (tick_replay). Résultat par symbole (`v150_up_<SYM>.json`) :

| symbole | base | session (h0,L) | TR | final | n | totR | DD | R/DD |
|---|---|---|---|---|---|---|---|---|
| GBRIDXGBP | 16.49 | h2 L20 | 2604 | **20.20** | 374 | 244.3 | 10.5 | 23.19 |
| USA30IDXUSD | 9.83 | h1 L18 | 2007 | **19.70** | 215 | 89.8 | 19.1 | 4.70 |
| USSC2000IDXUSD | 14.51 | — | — | **17.45** | 341 | 141.6 | 12.0 | 11.77 |
| EURJPY | 10.47 | — | — | **14.69** | 513 | 243.8 | 12.7 | 19.19 |
| DEUIDXEUR | 9.50 | h1 L14 | 2306 | **14.56** | 416 | 261.4 | 15.9 | 16.46 |
| USA500IDXUSD | 8.91 | h7 L20 | 2631 | **14.15** | 637 | 198.3 | 18.2 | 10.92 |
| USATECHIDXUSD | 8.99 | h23 L16 | 2300 | **13.73** | 594 | 252.8 | 16.5 | 15.34 |
| FRAIDXEUR | 9.49 | h0 L18 | 2050 | **13.06** | 386 | 190.8 | 7.9 | 24.30 |
| USDJPY | 8.32 | — | — | **12.81** | 296 | 169.9 | 7.7 | 22.04 |
| XAUUSD | 7.56 | h21 L20 | 2327 | **8.77** | 367 | 145.2 | 9.0 | 16.07 |
| GBPUSD | 4.56 | (sess 5.19) | 0 | **5.19** | 223 | 151.0 | 15.6 | 9.69 |

Tous les symboles : 4/4 années positives (2019, 2020, 2023, 2024).

## 4. Livre V150 combiné (11 symboles, session+TR)
**n=4362 · totR=2088.8 · DD=24.2 · R/DD=86.46** (`v150_book_select.py` → `v150_book_select.json`).

⚠️ Caveat : la fenêtre horaire (h0, L) est choisie sur 240 essais → surfit possible.
Le trailing (TR) vient aussi d'un sweep de ~800 codes.

## 5. Équivalence Python ↔ MT5
40 variantes TR×session injectées dans le round 700331, scorées en MT5 :
**Spearman 0.945** (Python vs MT5), MT5 top TR=2033 S=0 → 3.418 (Python 3.169, n 424/413).
→ TR=2033 : 2.16 → 3.42 (+58 %) confirmé en MT5. `val40.py` / `/tmp/eval40.json`.

## 6. Portage MT5 (F54)
- `AXIS_V5_OPT_TEMPLATE.mq5` : ajout **InpFam==54** (V150) — backup `.bak_f54`.
  - handles `hATR4`/`hATR30` (ATR H4/M30), `ok3` = M30 atrHi (InpTrend!=2) ou M30 volHi (InpTrend==2) ;
  - H4 atrHi : `ATR4(1)/moy50(ATR4) > 1+InpThr/100` ;
  - gâchette M5 selon `InpLook` : 0=rsi(14)<35, 1=fvgAny, 2=fvgMid(0.25ATR), 3=M5 atrHi,
    4=choch (casse swing), 5=emaUp/emaDn (|c-ema200|>ATR) ;
  - direction via `InpDir` (1=long, 2=short).
- Test compilé `AXIS_V5_OPT_TEST54.mq5` → **0 errors** (`.ex5` généré).
- 15 génomes **F54** poussés dans `python_eval_EURUSD.txt` et `python_eval_USA500IDXUSD.txt`
  sur les 2 pods (`f54_tags.txt`).

## 7. Commandes
```
python v150_exhaustive.py <SYM>          # exhaustif (63k combos)
python v150_upgrade.py <SYM> 1           # session + trailing
python v150_book_select.py               # livre combiné
python v150_rescore2.py <SYM>            # new (Upcomers) vs old fit
python v150_oos2026.py                   # test 2026 ticks Dukascopy
```
