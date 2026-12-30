# TOUS LES LIVRES — consolidé (28 déc 2026)

## 1. Anciens livres du dashboard (registry.py)
| livre | sleeves | Sharpe | maxDD bp | bp/mois | statut |
|---|---|---|---|---|---|
| **UNION** (SKELETON+MTF4) | 55 | **3.30** | 15.6 | +7.49 | VERIFIED |
| SKELETON | 28 | 2.37 | 24.7 | +9.45 | VERIFIED |
| MTF4 | 27 | 2.55 | 22.0 | +5.47 | VERIFIED |
| RULE16 | 14 | 4.19 | — | — | UNMEASURED → retest proxy **négatif** (meanR -0.02 à -0.08) |
| MIX9 | 7 | **−0.68** | 99.6 | −2.27 | **REFUTED** par ses propres fills |
| TIGHT8 | 7 | −0.91 | 54.4 | −1.28 | **REFUTED** |
| OPTI4 | 4 | — | — | — | FRAGILE |

Vérifié recalcul ce jour sur `UNION_DAILY.npy` (55 × 3194 j) :
mean 0.356 bp/j/sleeve → **Sharpe 3.30**, total **+1138.8 bp (moyenne sur 55)**, maxDD 859 (somme).
Segments : +12688 / +26047 / +9722 / +10987 / +3192 (tous positifs).

## 2. Champions du dashboard (champions.py, re-testé)
- **26 champions** (1 par famille×instrument, U-SKELETON / U-MTF4 / M-MEGA4) → **Sharpe 3.37**, 13.9 bp/mois, maxDD 33.7 bp, pire 2 ans +1.80
- **88 sleeves** (toutes) → **Sharpe 4.18**, 26.3 bp/mois, maxDD 54.9 bp

## 3. Nos nouveautés (moteur R/DD, USA500 M5, 2 cellules)
| quoi | fit (brut) | fit équilibré | n | tot R | t | années |
|---|---|---|---|---|---|---|
| **V150 : H4:atrHi × M30:atrHi × M5:rsiLo (S)** | **8.68** | **5.58** | 576 | 199.4 | 4.37 | 2019 +43 / 2020 +93 / 2023 +6 / 2024 +57 |
| V150 : H4:atrHi × M30:atrHi × M5:atrHi (S) | 7.68 | — | 664 | — | — | — |
| Combo lab : rsiS+trend_dn(H4) × retrL_ema20(M5) | 3.14 | — | 227 | — | — | — |
| Combo lab : oteL+momS(H4) × pinL(M5) | 2.74 | — | 320 | — | — | — |
| Combo box : oteL(H4) × box6h_swL(M5) | 2.22 | — | 317 | — | — | — |
| Pattern miner : aboveE20+dn2+rngBig | 1.97 | — | 270 | — | — | — |
| p2 F22 (EURUSD) | 5.58 | — | — | — | — | — |
| p2 F13 (EURUSD) | 6.41 | — | — | — | — | — |
| 72 F31 (USA500) | 4.42 | — | — | — | — | — |

## 4. Mapping features × oracle (H4 × M30)
Lift max **3.10** : `h4_dn × atr_ratio(M30) 8/10`, `h4_rsi<40 × atr_ratio 9/10`, `h4_volHi × vol_ratio`…
→ l'oracle (zz3.0atr / zz2.0atr) est proche de : **volatilité haute H4, volatilité/volume hauts M30, extrême bas du range 20 barres**.

## 5. Patterns fractals (mêmes occurrences sur USA500 et EURUSD)
- FVG any ~22 % des barres M5 (117+105/1000), mid 8 %, big 1 %
- wicks ≥50 % range ~17–19 % ; pinL ~102/1000 (pic 3–4h Asie)
- 6 classes : displacement, retracement EMA, OTE, turtle soup, FVG, breakout
- patterns minés : `dn2+lw60+rngBig` (+0.60 diff), `aboveE20+dn2+rngBig` (+0.56)…
