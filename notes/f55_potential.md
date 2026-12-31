# F55 deeper analysis - low-result / high-potential candidates

Sources: `results/funnel_state_72.json` + `results/funnel_state_p2.json` (combined, 440 candidates with a `res.A`).

Definitions (per task): `R` = net R with cost x1 | `R2` = net R with cost x2 ·
`cost = R - R2` (one spread unit, in R) | `gross R = R + cost = 2*R - R2` (zero-spread R).

---

## 1. Best candidate per symbol (ranked by net `R/dd`)

| sym | stage | R (net) | cost | gross R | n | t | R/dd |
|---|---:|---:|---:|---:|---:|---:|---:|
| AUDUSD | REJET_C | 64.08 | 50.95 | 115.03 | 287 | 3.522 | 9.13 |
| AUSIDXAUD | REJET_B | 49.39 | 13.08 | 62.47 | 245 | 3.441 | 11.65 |
| BRENTCMDUSD | REJET_B | 30.37 | 18.00 | 48.37 | 213 | 2.203 | 5.05 |
| CHEIDXCHF | REJET_A | 27.79 | 43.85 | 71.64 | 280 | 1.313 | 4.77 |
| DEUIDXEUR | REJET_B | 57.93 | 24.03 | 81.96 | 190 | 3.164 | 7.33 |
| ESPIDXEUR | REJET_A | 28.85 | 43.15 | 72.00 | 188 | 1.010 | 3.27 |
| EURGBP | REJET_C | 156.58 | 122.80 | 279.38 | 411 | 8.918 | 27.96 |
| EURJPY | REJET_B | 212.90 | 35.44 | 248.34 | 685 | 8.134 | 34.23 |
| EURUSD | REJET_C | 71.78 | 26.96 | 98.74 | 201 | 3.812 | 13.88 |
| EUSIDXEUR | REJET_B | 34.52 | 27.19 | 61.71 | 157 | 1.994 | 4.65 |
| FRAIDXEUR | PANNE | 72.21 | 21.56 | 93.77 | 209 | 3.323 | 7.05 |
| GBPJPY | DEMO | 251.60 | 19.72 | 271.32 | 341 | 11.624 | 72.93 |
| GBPUSD | DEMO | 176.55 | 35.04 | 211.59 | 267 | 8.389 | 31.19 |
| GBRIDXGBP | REJET_B | 80.59 | 24.66 | 105.25 | 298 | 2.961 | 6.47 |
| HKGIDXHKD | REJET_C | 71.70 | 31.32 | 103.02 | 207 | 2.716 | 8.25 |
| ITAIDXEUR | REJET_B | 104.26 | 26.03 | 130.29 | 369 | 3.758 | 14.96 |
| JPNIDXJPY | REJET_B | 34.02 | 24.15 | 58.17 | 177 | 1.973 | 5.27 |
| LIGHTCMDUSD | REJET_B | 36.75 | 21.66 | 58.41 | 153 | 2.879 | 6.89 |
| NZDJPY | REJET_D | 167.26 | 46.04 | 213.30 | 274 | 8.235 | 30.92 |
| NZDUSD | REJET_B | 239.97 | 21.74 | 261.71 | 383 | 10.209 | 59.99 |
| USA30IDXUSD | REJET_C | 102.52 | 15.65 | 118.17 | 267 | 2.897 | 8.02 |
| USA500IDXUSD | REJET_C | 50.44 | 12.97 | 63.41 | 164 | 3.205 | 8.61 |
| USATECHIDXUSD | REJET_C | 58.15 | 14.10 | 72.25 | 201 | 3.133 | 12.59 |
| USDCAD | REJET_B | 112.49 | 12.87 | 125.36 | 274 | 5.043 | 21.26 |
| USDCHF | DEMO | 302.12 | 11.68 | 313.80 | 405 | 14.803 | 84.63 |
| USDJPY | REJET_C | 163.93 | 58.66 | 222.59 | 914 | 5.868 | 25.61 |
| USSC2000IDXUSD | REJET_C | 80.55 | 23.70 | 104.25 | 331 | 3.114 | 11.06 |
| XAUUSD | REJET_B | 184.09 | 42.32 | 226.41 | 246 | 3.330 | 13.94 |

## 2. Low net R, high gross potential (net R <= 0)

Only **3** of 440 candidates have net R <= 0; all three still have **positive gross R**,
i.e. the strategy edge exists and is wiped out **solely** by the spread charge.

| # | sym | tag | net R | cost | gross R | n | current sl |
|---|---|---|---:|---:|---:|---:|---:|
| 1 | BRENTCMDUSD | `F55_L17_l29_T25_t25_R0_V0_S0_D1_A14_O0.50_X3_P1.50_Q5.00_TR0_H144` | -0.18 | 48.99 | 48.81 | 173 | 1.50 |
| 2 | LIGHTCMDUSD | `F55_L29_l8_T25_t25_R0_V0_S11_D1_A14_O0.50_X25_P2.50_Q8.00_TR2621_H288` | -6.83 | 31.14 | 24.31 | 191 | 2.50 |
| 3 | ESPIDXEUR | `F55_L40_l7_T25_t25_R0_V1_S1_D1_A21_O0.50_X1_P4.00_Q3.00_TR2420_H96` | -0.22 | 20.93 | 20.71 | 189 | 4.00 |

All three are pure spread casualties: `gross R > 0` but `net R <= 0` means `cost >= gross`.

---

## 3. Gene reading of the DEMO / VEILLE candidates

Tag format: `F55_L{look}_l{look2}_T{thr}_t{thr2}_R{rev}_V{volf}_S{sess}_D{dir}_A{atrper}_O{off}_X{m5id}_P{sl}_Q{tp}_TR{trail}_H{hold}`

33 DEMO / DEMO_PROV / VEILLE candidates.

| sym | stage | look | look2 | rev | thr | thr2 | sess | dir | sl | tp | hold |
|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| EURJPY | DEMO_PROV | 6 | 3 | 0 | 25 | 50 | 4 | 2 | 2.00 | 8.00 | 144 |
| EURJPY | DEMO_PROV | 22 | 3 | 0 | 25 | 20 | 15 | 2 | 2.50 | 8.00 | 144 |
| GBPUSD | VEILLE | 22 | 3 | 0 | 25 | 25 | 15 | 2 | 2.00 | 8.00 | 144 |
| GBPUSD | VEILLE | 6 | 3 | 0 | 25 | 50 | 2 | 2 | 3.00 | 8.00 | 96 |
| EURJPY | DEMO_PROV | 40 | 3 | 0 | 25 | 50 | 15 | 2 | 2.50 | 5.00 | 48 |
| EURJPY | DEMO_PROV | 2 | 3 | 0 | 40 | 25 | 5 | 2 | 2.50 | 8.00 | 48 |
| USDJPY | DEMO | 3 | 3 | 0 | 50 | 25 | 4 | 1 | 2.00 | 8.00 | 144 |
| USDJPY | DEMO | 3 | 3 | 0 | 50 | 25 | 4 | 1 | 2.50 | 4.00 | 144 |
| USDJPY | VEILLE | 3 | 3 | 0 | 50 | 25 | 4 | 1 | 1.50 | 8.00 | 144 |
| USA30IDXUSD | VEILLE | 10 | 38 | 0 | 25 | 25 | 4 | 2 | 2.00 | 8.00 | 288 |
| GBPUSD | DEMO | 3 | 3 | 0 | 20 | 50 | 2 | 2 | 2.00 | 8.00 | 48 |
| GBPUSD | VEILLE | 3 | 3 | 0 | 20 | 25 | 15 | 2 | 2.00 | 8.00 | 48 |
| USDCAD | VEILLE | 6 | 3 | 0 | 25 | 50 | 2 | 2 | 2.50 | 5.00 | 48 |
| USDCHF | DEMO | 40 | 3 | 0 | 25 | 50 | 7 | 2 | 3.00 | 8.00 | 144 |
| USDCHF | DEMO | 9 | 3 | 0 | 25 | 50 | 7 | 2 | 3.00 | 10.00 | 288 |
| USDCHF | VEILLE | 22 | 3 | 0 | 50 | 50 | 15 | 2 | 3.00 | 8.00 | 144 |
| NZDUSD | DEMO | 3 | 3 | 0 | 25 | 40 | 7 | 2 | 2.50 | 8.00 | 144 |
| GBPJPY | DEMO | 3 | 3 | 0 | 15 | 25 | 7 | 1 | 2.00 | 10.00 | 96 |
| GBPJPY | DEMO | 40 | 3 | 0 | 25 | 50 | 2 | 2 | 2.00 | 10.00 | 48 |
| GBPJPY | VEILLE | 40 | 3 | 0 | 25 | 40 | 7 | 2 | 2.00 | 10.00 | 48 |
| GBPJPY | DEMO | 3 | 3 | 0 | 15 | 30 | 2 | 2 | 3.00 | 10.00 | 96 |
| GBPJPY | DEMO | 6 | 3 | 0 | 25 | 50 | 2 | 2 | 3.00 | 10.00 | 48 |
| NZDJPY | DEMO | 3 | 3 | 0 | 25 | 40 | 7 | 2 | 3.00 | 10.00 | 96 |
| AUSIDXAUD | VEILLE | 7 | 10 | 0 | 25 | 25 | 15 | 1 | 3.00 | 10.00 | 288 |
| USDCHF | VEILLE | 9 | 3 | 0 | 25 | 50 | 7 | 2 | 3.00 | 8.00 | 144 |
| USDCHF | DEMO | 40 | 3 | 0 | 25 | 70 | 2 | 2 | 3.00 | 8.00 | 144 |
| USDCHF | VEILLE | 40 | 3 | 0 | 25 | 30 | 8 | 2 | 3.00 | 8.00 | 144 |
| USDCHF | VEILLE | 11 | 3 | 0 | 25 | 65 | 4 | 2 | 3.00 | 8.00 | 96 |
| USDCHF | DEMO | 3 | 3 | 0 | 20 | 40 | 7 | 2 | 3.00 | 8.00 | 144 |
| USDCHF | VEILLE | 22 | 3 | 0 | 25 | 70 | 2 | 2 | 2.50 | 10.00 | 144 |
| USDCHF | VEILLE | 40 | 3 | 0 | 25 | 50 | 7 | 2 | 3.00 | 10.00 | 96 |
| USDCHF | DEMO | 11 | 3 | 0 | 25 | 40 | 7 | 2 | 2.50 | 8.00 | 288 |
| USDCHF | VEILLE | 6 | 3 | 0 | 25 | 50 | 8 | 2 | 3.00 | 5.00 | 144 |

Recurring values (count across the 33 DEMO/VEILLE candidates):

| gene | value distribution |
|---|---|
| `look` | 3x10, 40x7, 6x5, 22x4, 9x2, 11x2, 2x1, 10x1, 7x1 |
| `look2` | 3x31, 38x1, 10x1 |
| `rev` | 0x33 |
| `thr` | 25x23, 50x4, 20x3, 15x2, 40x1 |
| `thr2` | 50x13, 25x9, 40x5, 30x2, 70x2, 20x1, 65x1 |
| `sess` | 7x10, 2x8, 4x6, 15x6, 8x2, 5x1 |
| `dir` | 2x28, 1x5 |
| `sl` | 3.00x15, 2.00x9, 2.50x8, 1.50x1 |
| `tp` | 8.00x19, 10.00x10, 5.00x3, 4.00x1 |
| `hold` | 144x15, 48x8, 96x6, 288x4 |

---

## 4. Pistes: retest with wider SL (2.0-2.5)

Relative cost = `cost / gross`. Since cost ~ `spread_bp / risk_bp`, widening SL (larger risk_bp)
cuts the relative cost roughly proportionally. Candidates below combine a **tight current SL**
(1.0-1.5) with a **high relative cost**, so a SL of 2.0-2.5 is the cheapest way to recover gross edge.

| sym | tag | current sl | net R | cost | gross R | rel cost |
|---|---|---:|---:|---:|---:|---:|
| BRENTCMDUSD | `F55_L17_l29_T25_t25_R0_V0_S0_D1_A14_O0.50_X3_P1.50_Q5.00_TR0_H144` | 1.50 | -0.18 | 48.99 | 48.81 | 100% |
| CHEIDXCHF | `F55_L7_l0_T15_t25_R0_V0_S12_D1_A14_O0.50_X0_P1.50_Q10.00_TR2345_H96` | 1.50 | 5.48 | 39.80 | 45.28 | 88% |
| FRAIDXEUR | `F55_L3_l33_T50_t25_R0_V0_S15_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H144` | 1.00 | 44.20 | 143.35 | 187.55 | 76% |
| FRAIDXEUR | `F55_L3_l32_T40_t25_R0_V0_S9_D1_A14_O0.50_X32_P1.50_Q10.00_TR0_H96` | 1.50 | 61.62 | 121.82 | 183.44 | 66% |
| JPNIDXJPY | `F55_L10_l7_T25_t25_R0_V0_S6_D1_A21_O0.50_X32_P1.50_Q8.00_TR2617_H144` | 1.50 | 45.98 | 88.42 | 134.40 | 66% |

Notes:
- **BRENTCMDUSD** is the cleanest case: net R = -0.18 is zero to two decimals, gross +48.8, i.e. the edge is entirely eaten by spread at sl 1.50.
- **FRAIDXEUR** (sl 1.00) is the biggest gross edge of the list (+187.6) and the tightest SL; moving to 2.0-2.5 should cut the 76% relative cost most dramatically.
- The other two `net R <= 0` casualties are **already wide** (LIGHTCMDUSD sl 2.50, ESPIDXEUR sl 4.00): they are spread-dominated at the current SL and are not the best wider-SL bets.
- Caveat (per repo history): pure cost-selectivity has repeatedly died in this funnel; treat these as retest hypotheses, not conclusions. Confirm on `R` and `R/dd`, never on `net_R`.
