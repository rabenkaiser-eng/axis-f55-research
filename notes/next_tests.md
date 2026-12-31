# Funnel queue audit + next test batch

Read-only audit of `results/funnel_state_72.json` (245 cands) and
`results/funnel_state_p2.json` (255 cands), 2026-12-31. Nothing was run on the pod.

Stage semantics used here: **`A` = waiting (no `res.A` yet, only pre-screen `fit`)**,
**`B` = running on pod 72 (has `res.A`)**. Every other stage (REJET_A/B/C/D, DEMO,
DEMO_PROV, VEILLE) is already judged and parked.

---

## 1. Stage A — waiting queue

| file | count | symbols (n each) |
|---|---|---|
| funnel_state_72.json | **50** | FRAIDXEUR 10 · XAUUSD 10 · USA500IDXUSD 10 · USATECHIDXUSD 10 · USSC2000IDXUSD 10 |
| funnel_state_p2.json | **10** | ESPIDXEUR 10 |
| **total waiting** | **60** | 6 symbols |

All 60 waiting candidates have `res: {}` — **no A R/dd exists for any of them yet**,
so "best A R/dd" in stage A is N/A by construction. The only signal available is the
pre-screen `fit`. Top 10 waiting candidates by `fit`:

| # | fit | sym | tri (look-look2-rev) | fail |
|---|---|---|---|---|
| 1 | 2.8447 | ESPIDXEUR | 10-24-9 | 0 |
| 2 | 2.0012 | XAUUSD | 0-60-0 | 0 |
| 3 | 1.5948 | USATECHIDXUSD | 12-0-42 | 0 |
| 4 | 1.5640 | ESPIDXEUR | 10-24-39 | 0 |
| 5 | 1.5587 | USATECHIDXUSD | 26-0-60 | 0 |
| 6 | 1.5544 | USA500IDXUSD | 0-10-46 | 1 |
| 7 | 1.5532 | USATECHIDXUSD | 26-0-32 | 0 |
| 8 | 1.4902 | USATECHIDXUSD | 9-7-19 | 0 |
| 9 | 1.4838 | USATECHIDXUSD | 26-0-3 | 0 |
| 10 | 1.4492 | ESPIDXEUR | 40-0-0 | 0 |

Note: most waiting candidates sit in `look2=0` (USATECH) or `look2=24` (ESPIDXEUR), i.e.
**not** on the winning `look2=3` axis — the queue is parked off the strongest gene (see
`notes/gene_stats.md`). The high-`fit` queue entries are therefore not necessarily the
highest-value probes.

## 2. Stage B — the 5 on pod 72 (all FRAIDXEUR)

| tri | R | dd | **R/dd** | n | t |
|---|---|---|---|---|---|
| 40-10-15 | 72.21 | 10.24 | **7.05** | 209 | 3.323 |
| 25-6-31 | 53.51 | 8.54 | **6.27** | 159 | 1.774 |
| 25-6-8 | 74.56 | 14.98 | **4.98** | 166 | 2.151 |
| 24-5-24 | 28.76 | 6.19 | **4.65** | 153 | 1.678 |
| 25-6-32 | 106.94 | 25.96 | **4.12** | 352 | 2.19 |

Best on R/dd is **40-10-15 (7.05, t=3.32)** — also the best t. The highest total R
(106.94) is the *worst* on R/dd (dd 25.96), which is exactly the AGENTS.md §5 trap: rank
on R÷dd, not total. None of the five uses `look2=3`.

## 3. Current champion A R/dd per weak symbol (both files)

Ranked worst→best (these are the symbols the next batch targets):

| sym | best A R/dd | stage of champion |
|---|---|---|
| ESPIDXEUR | 3.27 | REJET_A |
| GBRIDXGBP | 6.47 | REJET_B |
| FRAIDXEUR | 7.05 | B (running) |
| HKGIDXHKD | 8.25 | REJET_C |
| USA500IDXUSD | 8.61 | REJET_C |
| USATECHIDXUSD | 12.59 | REJET_C |
| EURUSD | 13.88 | REJET_C |
| ITAIDXEUR | 14.96 | REJET_B |

---

## 4. Proposed next batch (12 tags) — winning frame + directional M5 trigger

**Frame (from `gene_stats.md` §2):** `L3` (H4 volLo) · `l3` (M30 volLo) · `T25` ·
`t∈{40,50,70}` · `R0` (trend off) · `V0` · `S2` (session) · `D2` (short only) ·
`A14` · `O0.50` · `P2.50` (sl) · `Q8.00` (tp) · `TR0` (no trail) · `H144` (hold).

**Single changed axis:** `X` (= `rev`, the M5 condition id) swapped from the blind
`X0` (ATR expansion) to a *directional short* pattern id, per `f55_patterns.md`.
`InpDir=2` matches the short side of every pattern (all odd ids below).

Pattern id → thesis (from `f55_patterns.md`):
17/19 turtle-soup short (sweep+reclaim), 23/25 bearish FVG (gap down), 33 bear pin,
35 bearish engulfing, 43 CHoCH short (structure break — the only one that may *add*
fills), 55 Keltner upper-band reject, 57/59/61 Stoch-Z bear-cross / overbought / zero-cross-down.

Batch (12 = 8 symbols; ESPIDXEUR, GBRIDXGBP, FRAIDXEUR, USA500 get 2 each as the 4
weakest; thr2=50 default, 40 on the two looser probes, 70 on one strict probe):

| # | sym | thr2 | X (rev) | tag |
|---|---|---|---|---|
| 1 | ESPIDXEUR | 50 | 43 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X43_P2.50_Q8.00_TR0_H144` |
| 2 | ESPIDXEUR | 40 | 25 | `F55_L3_l3_T25_t40_R0_V0_S2_D2_A14_O0.50_X25_P2.50_Q8.00_TR0_H144` |
| 3 | GBRIDXGBP | 50 | 25 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X25_P2.50_Q8.00_TR0_H144` |
| 4 | GBRIDXGBP | 50 | 59 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X59_P2.50_Q8.00_TR0_H144` |
| 5 | FRAIDXEUR | 50 | 17 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X17_P2.50_Q8.00_TR0_H144` |
| 6 | FRAIDXEUR | 70 | 23 | `F55_L3_l3_T25_t70_R0_V0_S2_D2_A14_O0.50_X23_P2.50_Q8.00_TR0_H144` |
| 7 | HKGIDXHKD | 50 | 19 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X19_P2.50_Q8.00_TR0_H144` |
| 8 | USA500IDXUSD | 50 | 55 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X55_P2.50_Q8.00_TR0_H144` |
| 9 | USA500IDXUSD | 40 | 57 | `F55_L3_l3_T25_t40_R0_V0_S2_D2_A14_O0.50_X57_P2.50_Q8.00_TR0_H144` |
| 10 | USATECHIDXUSD | 50 | 33 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X33_P2.50_Q8.00_TR0_H144` |
| 11 | ITAIDXEUR | 50 | 35 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X35_P2.50_Q8.00_TR0_H144` |
| 12 | EURUSD | 50 | 61 | `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X61_P2.50_Q8.00_TR0_H144` |

Coverage: all 11 requested pattern ids {17,19,23,25,33,35,43,55,57,59,61} appear (25 twice);
all 8 weak symbols appear. Tags written to `results/pattern_tags.json`.

**Expected direction of travel** (per `f55_patterns.md`): fewer fills, higher mean R, because
every pattern adds a directional confirmation the direction-blind `rev=0` lacks; only `43`
(CHoCH) may also *add* fills. Score on **R** (never net_R), rank on **total R ÷ maxDD**, quote
n, market count, t, and a per-year split (AGENTS.md §5).

## 5. What is left / next decision points

- The 60 waiting candidates are **not** on `look2=3`; the 12 tags above are the correction.
- The control for this batch is the winning frame verbatim (`X0`, i.e.
  `F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144`); reproduce it first
  and discard the run if it moves (AGENTS.md §4).
- If the directional-M5 axis lifts R/dd on the 4 weakest symbols, the follow-up is a
  thr2 sweep (40/50/70) on the single best pattern id only.
