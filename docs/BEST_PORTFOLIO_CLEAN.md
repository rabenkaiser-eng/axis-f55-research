# BEST PORTFOLIO — version propre (V150 causal) — 2026-12-29

## Composition
`cap2_U5 deep (16 sleeves F31, 9 symboles) + UNION overlay x5 + V150 causal (USA500+EURUSD) + EURUSD long x0.5`
- deep: 16 sleeves F31 (14 tags) sur USA500×2, USATECH×1, GBR×2, DEU×2, USA30×2, XAU×2, FRA×2, LIGHTCMD×2, USDJPY×1
- V150 causal: USA500 `L H4:retrL_ema50 x M30:atrHi x M5:momL` sl1.5 tp8 H96 TR2057 (h14-9), n=316 +81.3 R
              EURUSD `S H4:turtleS_N20 x M30:volHi x M5:emaUp` sl1.5 tp8 H96 TR1302 (h4-21), n=318 +139.8 R
- EURUSD long x0.5: `L H4:volLo x M30:turtleL_N20 x M5:rsiL` sl1 tp8 H96, n=220 +105 R (poids 0.5)
- UNION (55 sleeves) x5 en serie quotidienne

## Filtre hedging
- rejette toute ouverture si position opposee ouverte sur le meme symbole -> 17 trades rejetes
- overlaps opposes: 34 -> **0**

## Stats (2018-01-01 -> 2025-01-01, 84 mois)
| metrique | valeur |
|---|---|
| n trades | 3 721 |
| R total | +957.5 |
| maxDD | 20.3 R |
| **R/DD** | **47.07** |
| pire jour | -11.98 R |
| mois positifs | **86.9 %** |
| R/mois | moyenne 10.8 R, median 11.3 R |
| risque max compatible | **0.246 %/trade** |
| retour 7 ans | **+236 %** (moyenne +2.74 %/mois a 0.246 %) |
| long total | 28 % (EURUSD 41 % long, 9/10 symboles avec du long) |
| hedging | 0 |
| trades/jour | moyenne 2.85, p90 6, max 15 |
| symboles | 10 (+ UNION = 55 sleeves) |

## Variantes
| poids long EURUSD | R/DD | mois+ | maxrisk | ret 7a | med %/mois |
|---|---|---|---|---|---|
| 0 | 50.05 | 83.3 % | 0.250 % | +227 % | 2.82 |
| 0.25 | 48.42 | 85.7 % | 0.250 % | +233 % | 2.67 |
| **0.50** | **47.07** | **86.9 %** | **0.246 %** | **+236 %** | **2.74** |
| 0.75 | 45.87 | 85.7 % | 0.233 % | +229 % | 2.78 |
| 1.00 | 44.78 | 86.9 % | 0.221 % | +224 % | 2.68 |

## Rappel V150 causal (apres fix look-ahead patterns_lab.atr)
- Fix: `patterns_lab.atr` etait une moyenne CENTREE (np.convolve mode="same") -> look-ahead
  (masque atrHi centre: ATR futur 6 barres H4 = 1.148x vs causal 1.007x). Le top V150 USA500
  passait de 8.68 (biais) a -0.38 (causal).
- Apres fix: tops causaux 12 symboles : USATECH 6.89, EURJPY 5.79, EURUSD 5.33, USA30 5.11,
  USDJPY 4.66, GBPUSD 4.56, USA500 4.22, USSC2000 3.73, FRA 3.31, XAU 2.40, DEU 2.24, GBR 2.13.
- V150 causal USA500 + EURUSD (session+trailing) : +81.3 R et +139.8 R.

## OOS 2026 (MT5, partiel)
- `oos_book.py` (20 symboles, 17 tags = 14 F31 du book + 3 F55), traces_oos.
- Couverture reelle : USA500 17/17, USSC2000 17/17, XAGUSD 17/17, DEUIDXEUR 17/17 (retry),
  USA30/AUSIDXAUD/GBR/XAU 2/17 ; autres 0 (terminal MT5 "cannot select symbol in market watch").
- Book sleeves sur USA500 2026 : +6.0 et +8.9 R (n=54,57) -> positif.
- F55 sleeves 2026 : USA30 +24.5 (F55_L14_l40), +16.8 (F55_L3_l16) ; USA500 +3.5/+2.5 ;
  negatifs sur GBR/XAG/USSC2000/AUSIDXAUD.
