# F55 condition ids (gCond) — AXIS_V5_OPT_TEMPLATE.mq5

Source: `C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5`, `gCond()` (~line 222).

`gCond(id, tf, e20h, e50h, e200h, adxhh, thr, off)` returns a **single boolean**.
All prices/ATR/RSI/vol are computed on the chosen `tf` with shift 1 (the just-closed bar).
`thr` is a **percent** (divide by 100). `B(h,i)` reads buffer 0 at shift `i`.

### How F55 maps the three knobs (line 956-959)

| knob | tf | cond call | thr used |
|---|---|---|---|
| `InpLook` | H4 | `gCond(InpLook, PERIOD_H4, hE4_20, hE4_50, hE4_200, hADX4, InpThr, InpOffset)` | `InpThr` |
| `InpLook2` | M30 | `gCond(InpLook2, PERIOD_M30, hE30_20, hE30_50, hE30_200, hADX30, InpThr2, InpOffset)` | `InpThr2` |
| `InpRev` | M5 (= `PERIOD_CURRENT`) | `gCond(InpRev, PERIOD_CURRENT, hM5_20, hMA50, hMA3, hADX, InpThr, InpOffset)` | `InpThr` |

F55 entry: `if (c4 && c30 && c5) { lng=true; sht=true; }` — the three conditions are
**direction-agnostic gates** (an AND-filter); they do not pick long vs short. (Contrast F56,
which uses paired ids 54/55, 56/57 … for directional `tl`/`ts`.)

## id → description (0..63)

| id | Description |
|---|---|
| 0 | ATR expansion: current ATR(14) > (1 + thr/100) × mean ATR(14) over 50 bars |
| 1 | ATR contraction: current ATR(14) < (1 − thr/100) × mean ATR(14) over 50 bars |
| 2 | Volume spike: vol[1] > (1 + thr/100) × 20-bar avg volume |
| 3 | Low volume: vol[1] < (1 − thr/100) × 20-bar avg volume |
| 4 | RSI(14) < 35 |
| 5 | RSI(14) > 65 |
| 6 | ADX(14) > 25 (trend strength) |
| 7 | ADX(14) < 20 (no trend) |
| 8 | Close in bottom 25% of 20-bar range (near low) |
| 9 | Close in top 25% of 20-bar range (near high) |
| 10 | Close < EMA200 − 1×ATR (oversold vs 200EMA) |
| 11 | Close > EMA200 + 1×ATR (overextended vs 200EMA) |
| 12 | Bull pullback: EMA50>EMA200, low≤EMA20, close>EMA20 |
| 13 | Bear pullback: EMA50<EMA200, high≥EMA20, close<EMA20 |
| 14 | Bull pullback to EMA50: EMA50>EMA200, low≤EMA50, close>EMA50 |
| 15 | Bear pullback to EMA50: EMA50<EMA200, high≥EMA50, close<EMA50 |
| 16 | Bullish: low<20-bar low then close back above it (stop-hunt reclaim) |
| 17 | Bearish: high>20-bar high then close back below it |
| 18 | Same as 16 but 50-bar lookback |
| 19 | Same as 17 but 50-bar lookback |
| 20 | Bull retrace: EMA50>EMA200 and close in 21–38% of 20-bar range (range≥2×ATR) |
| 21 | Bear retrace: EMA50<EMA200 and close in 62–79% of 20-bar range |
| 22 | 3-bar higher low: low[1] > high[3] |
| 23 | 3-bar lower high: low[3] > high[1] |
| 24 | low[1] − high[3] > 0.25×ATR (stronger 3-bar gap up) |
| 25 | low[3] − high[1] > 0.25×ATR (stronger 3-bar gap down) |
| 26 | Bullish candle: close−open > 1.5×ATR |
| 27 | Bearish candle: close−open < −1.5×ATR |
| 28 | Close > 20-bar high (breakout) |
| 29 | Close < 20-bar low (breakdown) |
| 30 | Close > 50-bar high (breakout) |
| 31 | Close < 50-bar low (breakdown) |
| 32 | Bull pin/hammer: lower wick ≥ 60% of bar range |
| 33 | Bear pin: upper wick ≥ 60% of bar range |
| 34 | Bullish engulfing (c1>o1, c2<o2, c1≥h2, o1≤c2) |
| 35 | Bearish engulfing |
| 36 | Narrowest range of last 7 bars AND close>open (inside-bar breakout up) |
| 37 | Narrowest range of last 7 bars AND close<open (inside-bar breakout down) |
| 38 | RSI(14) < 30 |
| 39 | RSI(14) > 70 |
| 40 | Momentum up: close[1] > close[4] and close[1] > open[1] |
| 41 | Momentum down: close[1] < close[4] and close[1] < open[1] |
| 42 | Break above recent swing high (fractal in bars 2..40): c1>pivot, c2≤pivot |
| 43 | Break below recent swing low (fractal in bars 2..40): c1<pivot, c2≥pivot |
| 44 | Rejection off 20-bar highs: high≥hi−0.1×ATR, close<high−0.5×ATR |
| 45 | Rejection off 20-bar lows: low≤lo+0.1×ATR, close>low+0.5×ATR |
| 46 | 6h box: low pokes below box low −0.25×ATR and close back above box low |
| 47 | 6h box: high pokes above box high +0.25×ATR and close back below box high |
| 48 | 6h box: close > box high +0.25×ATR |
| 49 | 6h box: close < box low −0.25×ATR |
| 50 | low[1] − high[3] > 1×ATR (strong 3-bar gap up) |
| 51 | low[3] − high[1] > 1×ATR (strong 3-bar gap down) |
| 52 | Same as 50 |
| 53 | Same as 51 |
| 54 | 2σ band (EMA34±2·std34): close crosses back above lower band (c2<lo2, c1>lo1) |
| 55 | 2σ band: close crosses back below upper band (c2>hi2, c1<hi1) |
| 56 | Z-score HMA turning up from deep negative: h1>h2, ALMA>0, h2<−2 |
| 57 | Z-score HMA turning down from deep positive: h1<h2, ALMA<0, h2>2 |
| 58 | Z-score HMA < −2.5 (deep negative) |
| 59 | Z-score HMA > 2.5 (deep positive) |
| 60 | Z-score HMA crosses above 0 (h1>0, h2≤0) |
| 61 | Z-score HMA crosses below 0 (h1<0, h2≥0) |
| 62 | Z-score ALMA crosses above 0 (a1>0, a2≤0) |
| 63 | Z-score ALMA crosses below 0 (a1<0, a2≥0) |

Notes on ids 56–63: `gPrepSZ` builds a 21-bar z-score of typical price `(H+L+C)/3` per bar,
then HMA/ALMA are computed on that z-score series. "h" = HMA, "a" = ALMA, shift 1 vs 2.

## Specific questions

- **id 3 (M30, look2=3, used by 31/33 DEMO/VEILLE):** low-volume bar — current M30 volume
  is less than `(1 − InpThr2/100)` × 20-bar average M30 volume (a "quiet" bar).
- **id 0 (M5, rev=0):** ATR/volatility expansion — current M5 ATR(14) is greater than
  `(1 + InpThr/100)` × the 50-bar mean of ATR(14) (a volatility burst).
- **Most-used look ids (H4):**
  - **3** = low volume (quiet bar)
  - **6** = ADX > 25 (trend present)
  - **40** = close > close[4] and close > open (up-momentum)
  - **22** = low[1] > high[3] (3-bar higher low)
  - **11** = close > EMA200 + 1×ATR (strong bullish extension)
  - **9** = close in top 25% of 20-bar range (near 20-bar high)
  - **2** = volume spike (vol > (1+thr/100)×avg20)
  - **10** = close < EMA200 − 1×ATR (strong bearish extension)
