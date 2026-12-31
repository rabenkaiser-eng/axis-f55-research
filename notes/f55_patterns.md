# F55 + chart patterns / indicators — combination proposals

Read-only notes. Sources: `C:/EAFarm/repo_agent/notes/f55_potential.md`,
`C:/EAFarm/patterns_lab.py` / `pattern_atlas.py` / `pattern_miner.py`,
`C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5` (`gCond()` + F56 block).

---

## 0. What F55 actually is (mechanics that constrain every proposal)

`InpFam==55` is a 3-way AND of `gCond()` ids, one per timeframe:

```cpp
bool c4  = gCond(InpLook,  PERIOD_H4,  ...);   // gene `look`
bool c30 = gCond(InpLook2, PERIOD_M30, ...);   // gene `look2`
bool c5  = gCond(InpRev,   PERIOD_CURRENT(M5), ...); // gene `rev`
if(c4 && c30 && c5){ lng=true; sht=true; }      // BOTH directions set true
```

Two consequences that decide everything:

1. **The three slots are regime filters, not direction selectors.** Whatever directional id
   you put in a slot, the code still sets `lng=true && sht=true`. Trade direction is forced
   afterwards by `InpDir` (1=long, 2=short, 0=defaults to long). So "combining F55 with a
   directional pattern" means: put the directional pattern in the **M5 slot (`InpRev`)** AND set
   `InpDir` to match it, so the AND only fires on that side's setups.
2. **The winning frame decodes to:**
   - `look2=3` → M30 **volume low** (`id==3`: vol/avg20 < 1−thr2/100) — quiet M30.
   - `rev=0` → M5 **ATR expansion** (`id==0`: ATR14/avg50 > 1+thr/100) — explosive M5.
   - `look` ∈ {3,6,40,22,11,9,2,10} → H4 regime filter (volLo, ADX>25, mom-up, FVG-up,
     above ema200, upper-quartile close, volHi, below ema200).
   - `dir=2` (28/33 candidates) → **short only**, sl 2–3, tp 5–10, hold 48–288.

   Net: *quiet M30 (volume contraction) + explosive M5 (ATR expansion) + H4 bias, short.*
   It is a compression→breakdown short, and the M5 trigger (`rev=0`) is **direction-blind**:
   it fires on any volatility expansion, then `InpDir=2` blindly forces a short. On choppy
   indices roughly half of those expansions go up first → the obvious lever is to make the
   M5 trigger *directional*.

The F56 block is the existing "indicator + bias" family: M5 trigger ∈ {KC %B cross id 54/55,
Stoch-Z ids 56–63} AND a trend bias (`InpTrend` 1–5: close vs ema200, or ema50 vs ema200 on
M5/M30/H4). It has **no M30 slot** — that is what F55 adds. The cleanest way to merge them
without code edits is to port F56's ids (54–63) into F55's `InpRev` slot.

### gCond id cheat-sheet (only the ones that matter here)

| id | pattern / indicator | long/short |
|---|---|---|
| 0 / 1 | ATR expansion / contraction vs 50-bar mean | neutral |
| 2 / 3 | volume high / low vs 20-bar mean | neutral |
| 6 / 7 | ADX >25 / <20 | neutral |
| 8 / 9 | close in lower / upper 25% of 20-bar range | neutral |
| 10 / 11 | (close−ema200)/atr < −1 / > +1 | neutral |
| 12/13, 14/15 | pullback to ema20 / ema50 in trend | L / S |
| 16/17, 18/19 | turtle soup (sweep + reclaim) N=20 / N=50 | L / S |
| 20 / 21 | OTE 62–79% retracement | L / S |
| 22/23, 24/25 | FVG any / ≥0.25·atr (3-bar gap) | L / S |
| 26 / 27 | displacement (body > 1.5·atr) | L / S |
| 28/29, 30/31 | breakout N=20 / N=50 | L / S |
| 32 / 33 | pin bar (wick ≥60%) | L / S |
| 34 / 35 | engulfing | L / S |
| 36 / 37 | NR7 (compression) | L / S |
| 38 / 39 | RSI <30 / >70 | L / S |
| 40 / 41 | momentum 3-bar | L / S |
| 42 / 43 | CHoCH (break last pivot high/low) | L / S |
| 44 / 45 | double top / bottom | S / L |
| 46–49 | 6h-box sweep / breakout | L / S |
| 54 / 55 | **Keltner %B** cross up/dn (F56) | L / S |
| 56/57 | **Stoch-Z** bull/bear cross (F56) | L / S |
| 58/59 | Stoch-Z oversold / overbought (F56) | L / S |
| 60/61 | Stoch-Z zero cross up/dn (F56) | L / S |
| 62/63 | Stoch-Z ALMA cross (ltm bull/bear, F56) | L / S |

`patterns_lab.py` / `pattern_miner.py` detect exactly these primitives (turtle soup, OTE, FVG,
displacement, breakout, pin, engulfing, NR7, RSI, momentum, CHoCH, double top/bottom, Keltner
%B, Stoch-Z) and score them forward by median MFE−MAE in ATR — i.e. the pattern catalogue and
the `gCond` ids are the same thing, so every idea below is directly expressible as a gene.

---

## Proposals (start from the winning frame, then swap/add one gene)

Form: **F55 + pattern X → genes to enable → expected effect → symbols.**

Weak-C targets named by the task: **USATECH, USA500, FRAIDXEUR, GBRIDXGBP, ITAIDXEUR**.

### 1. Turtle-soup short on M5 (liquidity sweep + reclaim) — `InpRev=17` (or `19`)
Keep `look2=3` (M30 volLo), `look` = any H4 filter, set **`InpRev=17`** (N=20 sweep of prior
swing high then close back inside), **`InpDir=2`**.
- **Why:** the frame already waits for a quiet M30; a turtle soup confirms the M5 expansion is a
  *false break* (sweep of stops) that is now rejecting — exactly the short you want on an index
  that runs session highs/lows.
- **Effect:** filters out the ~half of `atrHi` expansions that keep running up (no reclaim);
  fewer, higher-quality shorts.
- **Symbols:** USA500, USATECH (frequent London/NY session-high sweeps), GBRIDXGBP.

### 2. Bearish FVG as M5 trigger — `InpRev=23` (any) or `25` (≥0.25·atr)
Keep `look2=3`, set **`InpRev=23`/`25`**, **`InpDir=2`**.
- **Why:** an FVG proves the expansion is a real *directional displacement* (gap left behind),
  not chop. It tags the ignition bar with a direction the `rev=0` trigger lacks.
- **Effect:** filter out — keeps only gap-driven breakdowns; drops the no-gap expansions.
- **Symbols:** GBRIDXGBP, FRAIDXEUR, ITAIDXEUR (European index opens gap the most).

### 3. CHoCH short (break of structure) as M5 trigger — `InpRev=43`
Keep `look2=3`, set **`InpRev=43`** (close below last swing low), **`InpDir=2`**.
- **Why:** the frame is a compression→breakdown; CHoCH is the literal *structure break* of that
  compression. It can fire on normal volatility, so it also **adds trades** that the
  `ATR > 1.15×mean` threshold of `rev=0` misses on calmer weak-C symbols.
- **Effect:** mostly filter (only structure breaks) with a small *add* of quiet breakouts.
- **Symbols:** FRAIDXEUR, ITAIDXEUR, USA500.

### 4. Bearish engulfing as M5 trigger — `InpRev=35`
Keep `look2=3`, set **`InpRev=35`**, **`InpDir=2`**.
- **Why:** one-bar rejection candle confirms supply at the expansion high; a cheap, robust
  candle-pattern direction stamp on top of the quiet-M30 + expansion setup.
- **Effect:** filter out — only expansions that close with a bearish engulf.
- **Symbols:** GBRIDXGBP, USA500.

### 5. Pin-bar rejection short as M5 trigger — `InpRev=33`
Keep `look2=3`, set **`InpRev=33`** (upper wick ≥60% of range), **`InpDir=2`**.
- **Why:** the classic rejection short at an H4 resistance; pairs naturally with the H4 `look`
  filters (id 9 upper-quartile close, id 11 above ema200) to time the fade.
- **Effect:** filter out — keeps only rejection expansions.
- **Symbols:** USATECH, USA500 (long-uptrend indices where shorts must be rejections, not
  trend-fights).

### 6. Keltner %B re-entry short (port F56's `id 55` into F55) — `InpRev=55`
Keep `look2=3`, set **`InpRev=55`** (`c2 > +2σ band && c1 < +2σ band`), **`InpDir=2`**.
- **Why:** this is the F56 KC block, transplanted into F55's proven H4×M30 context. It fires
  only when price crosses back *inside* the +2σ Keltner band — a mean-reversion short at an
  extreme, which is what the quiet-M30 frame wants on mean-reverting indices.
- **Effect:** filter out — only upper-band rejections.
- **Symbols:** USA500, USATECH (most mean-reverting of the weak-C group).

### 7. Stochastic Z-score overbought / bear cross (port F56's Stoch-Z) — `InpRev=59` (OB) or `57`/`61`
Keep `look2=3`, set **`InpRev=59`** (HMA z-score > +2.5) for a fade, or **`57`** (bear cross) /
**`61`** (zero cross-down) for a momentum short, **`InpDir=2`**.
- **Why:** the Stoch-Z is F56's oscillator; combined with M30 volLo it becomes an
  oscillator-timed short on a quiet tape instead of firing mid-range.
- **Effect:** filter out — only overbought / cross-confirmed expansions.
- **Symbols:** GBRIDXGBP, ITAIDXEUR.

### 8. (Bonus, no new pattern) add the F56-style trend bias to the short frame — `InpTrend=1`
F55 already honours the global `InpTrend==1` filter (`c1 < M5 ema200` → allowS only). Setting
**`InpTrend=1`** on the winning short frame restricts entries to shorts *below* the M5 ema200,
killing counter-trend longs that `InpDir=2` can still take.
- **Effect:** filter out — a trend gate, not a pattern, but it is the F56 bias mechanism and it
  is available with zero code edits.
- **Symbols:** USATECH, USA500 (uptrend indices where below-ema200 shorts are the only
  consistently paying ones).

---

## How to test (one A/B per idea, exactly one gene moved)

1. Control = the winning frame verbatim (short-only, `look2=3`, `rev=0`, a `look` from
   {3,6,40,22,11,9,2,10}). Reproduce its fills first; if the control moves, discard the run.
2. Each idea changes **only** `InpRev` (and `InpDir` if the pattern is directional) — never more
   than one axis per run.
3. Sweep the weak-C five per idea: USATECH, USA500, FRAIDXEUR, GBRIDXGBP, ITAIDXEUR.
4. Score on **`R`** (never `net_R`), rank on **total R ÷ maxDD**, quote n, market count, t, and a
   per-year split (per `AGENTS.md` §5).
5. Watch the mechanical trap: a directional `InpRev` id with a mismatched `InpDir` produces
   nonsense (e.g. a long taken on a bearish turtle soup) — always set `InpDir` to the pattern side.

Expected direction of travel for all ideas 1–7: **fewer fills, higher mean R**, because every
pattern adds a directional confirmation that the direction-blind `rev=0` trigger lacks. Idea 3
(CHoCH) is the one that may also *add* fills by catching structure breaks below the ATR-expansion
threshold.
