# F55 gene stats — statistical analysis of the funnel candidates

Source: `C:/EAFarm/repo_agent/results/funnel_state_72.json` + `funnel_state_p2.json`
(470 unique candidates, no overlap; 440 carry `res.A` with `dd > 0` and are scored here).

Metric: `score = res.A.R / res.A.dd` (return per unit of drawdown, in R).
Global: **mean 8.48, median 4.21**, n = 440.

Tag parse: `F55_L{look}_l{look2}_T{thr}_t{thr2}_R{rev}_V{volf}_S{sess}_D{dir}_A{atrper}_O{off}_X{m5id}_P{sl}_Q{tp}_TR{trail}_H{hold}`
Genes analysed: look, look2, rev, thr, thr2, sess, dir, off, sl, tp, hold
(volf, atrper, m5id, trail are part of the tag but outside the 11 requested genes).

Gene semantics (from `notes/f55_conditions.md`): `look` = H4 condition id, `look2` = M30
condition id, `rev` = M5 condition id, `thr`/`thr2` = the percent threshold for H4+M5 / M30.
Notably **look2=3 = low-volume M30 bar**, **rev=0 = M5 ATR expansion**, **look=3 = low-volume H4 bar**.

---

## 1. Top values per gene (by mean score, count ≥ 3)

Columns: n = candidate count, mean, median (all in score units), Δ = mean − global mean.

### look (H4 condition id)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 22 | 6 | 29.82 | 20.46 | +21.34 |
| 3 | 27 | 22.23 | 16.72 | +13.75 |
| 11 | 13 | 18.86 | 17.89 | +10.38 |
| 40 | 39 | 18.21 | 5.57 | +9.73 |
| 6 | 18 | 15.04 | 13.67 | +6.56 |
| 2 | 6 | 12.19 | 13.48 | +3.71 |
| 9 | 29 | 11.06 | 5.16 | +2.59 |
| 32 | 9 | 8.88 | 9.41 | +0.41 |

### look2 (M30 condition id) — the single strongest gene
| value | n | mean | median | Δ |
|---|---|---|---|---|
| **3** | **82** | **26.59** | **22.44** | **+18.12** |
| 28 | 3 | 12.91 | 9.13 | +4.43 |
| 9 | 11 | 7.76 | 7.58 | −0.72 |
| 30 | 3 | 7.57 | 7.16 | −0.91 |
| 16 | 8 | 7.35 | 7.97 | −1.13 |
| 46 | 13 | 7.14 | 7.51 | −1.34 |
| 60 | 5 | 7.03 | 5.94 | −1.45 |
| 40 | 18 | 6.43 | 5.58 | −2.05 |

`look2=3` dominates: n=82 with mean 26.6 (median 22.4) vs everything else clustered
below 13. Nothing else is even close.

### rev (M5 condition id)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 0 | 436 | 8.53 | 4.22 | +0.05 |
| 1 | 4 | 2.99 | 2.70 | −5.49 |

`rev=0` is neutral-to-good and is used by 99% of candidates; `rev=1` is a clear loser (only 4 samples).

### thr (H4+M5 percent threshold)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 50 | 15 | 11.39 | 2.73 | +2.91 |
| 25 | 291 | 9.28 | 4.92 | +0.80 |
| 15 | 22 | 8.73 | 2.44 | +0.25 |
| 20 | 52 | 7.57 | 3.67 | −0.91 |
| 10 | 20 | 7.16 | 5.47 | −1.32 |
| 30 | 9 | 4.72 | 2.99 | −3.75 |
| 40 | 8 | 4.56 | 2.14 | −3.92 |
| 35 | 10 | 2.59 | 2.51 | −5.88 |

`thr=50` has the highest mean but a median of only 2.7 (a few big winners pull it up);
`thr=25` is the robust choice (n=291, mean 9.3, median 4.9).

### thr2 (M30 percent threshold) — the second-strongest gene
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 70 | 3 | 53.45 | 53.27 | +44.97 |
| 50 | 31 | 33.30 | 34.23 | +24.83 |
| 40 | 14 | 27.85 | 25.18 | +19.37 |
| 30 | 14 | 18.76 | 13.67 | +10.28 |
| 20 | 16 | 6.68 | 5.53 | −1.80 |
| 10 | 29 | 5.75 | 3.98 | −2.73 |
| 25 | 315 | 4.75 | 3.74 | −3.72 |
| 15 | 17 | 4.59 | 3.51 | −3.89 |

Monotonic: higher `thr2` → higher score. `thr2=50` is the robust sweet spot (n=31, mean 33.3,
median 34.2); `thr2=70` is even higher but n=3. The bulk of candidates sit at `thr2=25`
(mean 4.75) — the population is parked in the wrong place.

### sess (session)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 7 | 53 | 22.84 | 10.14 | +14.36 |
| 2 | 22 | 22.80 | 15.11 | +14.32 |
| 8 | 13 | 12.28 | 3.82 | +3.80 |
| 4 | 44 | 8.80 | 4.68 | +0.33 |
| 15 | 42 | 7.96 | 4.96 | −0.51 |
| 13 | 6 | 5.39 | 4.65 | −3.09 |
| 14 | 5 | 5.33 | 6.05 | −3.15 |
| 3 | 7 | 5.31 | 4.98 | −3.16 |

`sess=7` and `sess=2` are essentially tied for first (mean 22.8); `sess=2` has the higher
median (15.1 vs 10.1) and a 95% win-rate above the median vs 77% for `sess=7`.

### dir (direction)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 2 | 176 | 14.63 | 5.91 | +6.15 |
| 1 | 263 | 4.38 | 3.65 | −4.10 |
| 0 | 1 | 3.38 | 3.38 | −5.10 |

`dir=2` is decisively better than `dir=1` (14.6 vs 4.4); `dir=0` has a single sample.

### off (offset)
Constant at **0.50** across all 440 candidates — no variance, cannot be optimised from this data.

### sl (stop loss)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 3.50 | 17 | 12.91 | 13.18 | +4.43 |
| 2.50 | 88 | 10.32 | 6.33 | +1.84 |
| 3.00 | 158 | 10.16 | 3.40 | +1.68 |
| 2.00 | 78 | 7.12 | 4.75 | −1.36 |
| 1.00 | 23 | 5.50 | 5.21 | −2.98 |
| 1.50 | 57 | 4.84 | 4.00 | −3.64 |
| 4.00 | 19 | 2.14 | 1.45 | −6.33 |

`sl=3.50` is best by all three columns but n=17; `sl=2.50` is the robust high performer (n=88).
`sl=4.00` is the worst (mean 2.14).

### tp (take profit)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 8.00 | 199 | 8.94 | 3.88 | +0.46 |
| 10.00 | 194 | 8.26 | 4.90 | −0.22 |
| 5.00 | 40 | 7.63 | 4.29 | −0.85 |
| 4.00 | 6 | 7.57 | 5.40 | −0.91 |

`tp=8.00` vs `tp=10.00` is marginal (8.9 vs 8.3); both are fine. `tp=3.00` has a single sample.

### hold (hold time)
| value | n | mean | median | Δ |
|---|---|---|---|---|
| 144 | 112 | 12.18 | 4.74 | +3.71 |
| 96 | 128 | 8.68 | 5.22 | +0.21 |
| 288 | 99 | 6.56 | 3.86 | −1.92 |
| 48 | 99 | 5.94 | 3.51 | −2.54 |

`hold=144` leads on mean; `hold=96` leads on median and win-rate (61% above median). `hold=64` has only 2 samples.

---

## 2. Winning frame

The value combination that dominates the high-score (score > median) candidates. Selection rule:
per gene, the value with the highest mean among count ≥ 10, except where the mean-leader is
skewed by a few outliers (median lower than the runner-up), in which case the higher-median
value is chosen. Alternatives in parentheses.

| gene | winning value | note |
|---|---|---|
| look | **3** | (alt 22, 11 — smaller n) |
| look2 | **3** | dominant, n=82 |
| rev | **0** | rev=1 is a loser |
| thr | **25** | robust (thr=50 higher mean but median 2.7) |
| thr2 | **50** | 40–70 all strong; 25 is where the mass sits |
| sess | **2** | (tied with 7; 2 has higher median/win-rate) |
| dir | **2** | clearly beats dir=1 |
| off | **0.50** | constant — no choice |
| sl | **2.50** | (3.50 higher mean, n=17) |
| tp | **8.00** | marginal vs 10.00 |
| hold | **144** | (96 higher median/win-rate) |

**Winning frame:** `L3 _ l3 _ T25 _ t50 _ R0 _ S2 _ D2 _ O0.50 _ P2.50 _ Q8.00 _ H144`
(≈ "quiet M30 bar + quiet H4 bar + M5 volatility burst, high M30 threshold, session 2, dir 2,
2.5 sl, 8.0 tp, 144 hold").

Strongest single effects, in order: **look2=3**, **thr2=40–50**, **dir=2**, **sess∈{2,7}**,
**look=3**. These five together explain most of the separation between the top and bottom symbols.

---

## 3. Ten concrete (sym, gene, value) suggestions to test first

Rule: a symbol whose **best candidate** does not yet use the winning value for that gene.
Ordered by expected gain (gene-level lift of the winning value over the current value),
prioritising the worst symbols. "Best score" = the symbol's current best candidate score.

| # | sym | gene | try value | current value | lift (Δmean) | best score |
|---|---|---|---|---|---|---|
| 1 | ESPIDXEUR | thr2 | **50** | 25 | +28.6 | 3.27 |
| 2 | USA500IDXUSD | thr2 | **50** | 15 | +28.7 | 8.61 |
| 3 | EUSIDXEUR | thr2 | **50** | 25 | +28.6 | 4.65 |
| 4 | ESPIDXEUR | look2 | **3** | 21 | +23.3 | 3.27 |
| 5 | JPNIDXJPY | look2 | **3** | 7 | +23.5 | 5.27 |
| 6 | HKGIDXHKD | look2 | **3** | 42 | +21.5 | 8.25 |
| 7 | CHEIDXCHF | dir | **2** | 1 | +10.2 | 4.77 |
| 8 | FRAIDXEUR | dir | **2** | 1 | +10.2 | 7.05 |
| 9 | BRENTCMDUSD | sl | **2.50** | 4.00 | +8.2 | 5.05 |
| 10 | EUSIDXEUR | rev | **0** | 1 | +5.5 | 4.65 |

Notes on the picks:
- `ESPIDXEUR` (best score 3.27, the worst symbol) has *two* high-lift gaps — #1 and #4 are the
  two most important changes for it.
- `USA500IDXUSD` is the only symbol whose best candidate sits at the worst `thr2=15`; moving it
  to 50 is the single biggest thr2 gap.
- `EUSIDXEUR` is the only symbol whose best candidate uses `rev=1` (the clear loser); flip it to 0.
- `BRENTCMDUSD` is the only best-candidate stuck at the worst `sl=4.00`; move to 2.50.
- The two dir gaps (#7, #8) are the biggest remaining single-gene lever after thr2/look2.
- A combined "apply the full winning frame" run on the bottom five symbols
  (ESPIDXEUR, EUSIDXEUR, CHEIDXCHF, BRENTCMDUSD, JPNIDXJPY) is the natural next probe.
