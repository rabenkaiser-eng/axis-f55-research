#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
idxm3_build.py -- M3 PATTERN MINING (stage A)
Catalogue de patterns M5 causaux (bougies 1-3 barres + structure 20/50 + contexte)
sur les indices, mesure forward R (h=12/48/96) dans C (2013-2017) et post-C (2018-2026).

Un seul process, numpy/pandas, RAM ~<= 400 Mo (1 symbole a la fois).
Sorties:
  work_idxm3/<SYM>_<win>.npz   (lo,hi uint64 masks ; R12/R48/R96 float32 ; yr uint8)
  work_idxm3/singles.npz       (N, SR, SR2 : [2,14,3,K])
  work_idxm3/pattern_names.json
"""
import os, sys, json, time as _time
import numpy as np
import pandas as pd

ROOT = "C:/EAFarm"
OUT = ROOT + "/repo_agent/work_idxm3"
os.makedirs(OUT, exist_ok=True)

SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "GBRIDXGBP",
        "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR", "ITAIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD", "XAGUSD"]
C_YEARS = [2013, 2014, 2015, 2016, 2017]
HS = (12, 48, 96)
NY = 14  # global year index: 2013..2017 -> 0..4 ; 2018..2026 -> 5..13


def year_idx(y):
    y = int(y)
    if y <= 2013:
        return 0
    if y <= 2017:
        return y - 2013
    if y >= 2026:
        return 13
    return 5 + (y - 2018)


def load_csv(path):
    df = pd.read_csv(path, usecols=[0, 1, 2, 3, 4, 5],
                     names=["time", "o", "h", "l", "c", "v"], skiprows=1,
                     dtype={"time": np.int64, "o": np.float32, "h": np.float32,
                            "l": np.float32, "c": np.float32, "v": np.float32})
    df = df.drop_duplicates("time")
    df = df[df["h"] > df["l"]]            # nettoyage barres plates
    df = df[((df["h"] - df["l"]) / df["c"].abs()) >= 2e-5]  # quasi-plates 2013-14
    df = df.sort_values("time").reset_index(drop=True)
    return df


def load_window(sym, win):
    if win == "C":
        parts = []
        for y in C_YEARS:
            p = "%s/duka_m5/%s/%d.csv" % (ROOT, sym, y)
            if os.path.exists(p):
                parts.append(load_csv(p))
        if not parts:
            return None
        df = pd.concat(parts, ignore_index=True)
        df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
        return df
    else:
        for base in ("m5_2018", "m5_new"):
            p = "%s/%s/bar_%s_M5.csv" % (ROOT, base, sym)
            if os.path.exists(p):
                df = load_csv(p)
                df = df[df["time"] >= 1514764800 - 86400 * 2]  # >= ~2018-01-01
                return df
        return None


def shift(x, n=1):
    out = np.empty_like(x)
    out[:n] = np.nan
    out[n:] = x[:-n]
    return out


def rmax(x, n):
    return pd.Series(x).rolling(n, min_periods=1).max().shift(1).to_numpy()


def rmin(x, n):
    return pd.Series(x).rolling(n, min_periods=1).min().shift(1).to_numpy()


def roll_mean(x, n):
    return pd.Series(x).rolling(n, min_periods=n).mean().to_numpy()


def build_patterns(df):
    """Retourne (names, bits uint8 [N,K]) ; tout est causal au close de la barre t."""
    t = df["time"].to_numpy().astype(np.int64)
    o = df["o"].to_numpy().astype(np.float64)
    h = df["h"].to_numpy().astype(np.float64)
    l = df["l"].to_numpy().astype(np.float64)
    c = df["c"].to_numpy().astype(np.float64)
    N = len(c)

    def sh(x, n=1):
        out = np.full(N, np.nan)
        if n < N:
            out[n:] = x[:-n]
        return out

    tr = np.maximum(h - l, np.maximum(np.abs(h - sh(c, 1)), np.abs(l - sh(c, 1))))
    tr[0] = h[0] - l[0]
    atr = pd.Series(tr).rolling(14, min_periods=14).mean().to_numpy()
    atr = np.where(atr > 0, atr, np.nan)
    rng = h - l
    body = c - o
    upper_w = h - np.maximum(o, c)
    lower_w = np.minimum(o, c) - l
    cp = (c - l) / np.where(rng > 0, rng, np.nan)
    rng_atr = rng / atr
    body_atr = body / atr
    uwf = upper_w / np.where(rng > 0, rng, np.nan)
    lwf = lower_w / np.where(rng > 0, rng, np.nan)
    bodyf = np.abs(body) / np.where(rng > 0, rng, np.nan)
    up = c > o
    dn = c < o

    c1, o1, h1, l1 = sh(c, 1), sh(o, 1), sh(h, 1), sh(l, 1)
    c2, o2, h2, l2 = sh(c, 2), sh(o, 2), sh(h, 2), sh(l, 2)
    rng1, body1 = sh(rng, 1), sh(body, 1)
    up1, dn1 = sh(up.astype(np.float64), 1) > 0.5, sh(dn.astype(np.float64), 1) > 0.5
    up2 = up & up1
    dn2 = dn & dn1
    up3 = up2 & (sh(up.astype(np.float64), 2) > 0.5)
    dn3 = dn2 & (sh(dn.astype(np.float64), 2) > 0.5)
    cp_atr = cp  # alias

    # structure 20/50 (barres 2..21 / 2..51 de gCond = t-20..t-1)
    hi20 = rmax(h, 20); lo20 = rmin(l, 20)
    hi50 = rmax(h, 50); lo50 = rmin(l, 50)
    rng20 = hi20 - lo20
    pos20 = (c - lo20) / np.where(rng20 > 0, rng20, np.nan)
    rng50 = hi50 - lo50
    pos50 = (c - lo50) / np.where(rng50 > 0, rng50, np.nan)

    # EMA200 / RSI / ATR ratio / BB
    ema200 = pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    d_e200 = (c - ema200) / atr
    d = np.r_[np.nan, np.diff(c)]
    up_d = np.where(d > 0, d, 0.0); dn_d = np.where(d < 0, -d, 0.0)
    ru = pd.Series(up_d).rolling(14, min_periods=14).mean().to_numpy()
    rd = pd.Series(dn_d).rolling(14, min_periods=14).mean().to_numpy()
    rsi = 100.0 - 100.0 / (1.0 + ru / np.where(rd > 1e-12, rd, 1e-12))
    rsi[rd <= 1e-12] = np.where(ru[rd <= 1e-12] > 0, 100.0, 50.0)
    atr50 = pd.Series(atr).rolling(50, min_periods=50).mean().to_numpy()
    atr_ratio = atr / atr50
    m20 = pd.Series(c).rolling(20, min_periods=20).mean().to_numpy()
    s20 = pd.Series(c).rolling(20, min_periods=20).std(ddof=0).to_numpy()
    bbw = 4.0 * s20 / np.where(m20 > 0, m20, np.nan)
    ema34 = pd.Series(c).ewm(span=34, adjust=False).mean().to_numpy()
    sd34 = pd.Series(c).rolling(34, min_periods=34).std(ddof=0).to_numpy()
    lo34 = ema34 - 2.0 * sd34; hi34 = ema34 + 2.0 * sd34
    lo34_p1 = sh(lo34, 1); hi34_p1 = sh(hi34, 1)

    rng_min7 = pd.Series(rng).rolling(7, min_periods=7).min().to_numpy()

    # box 6h
    blk = t // 21600
    bh = pd.Series(h).groupby(blk).cummax().to_numpy()
    bl = pd.Series(l).groupby(blk).cummin().to_numpy()
    bh_p1 = sh(bh, 1); bl_p1 = sh(bl, 1)
    blk_p1 = sh(blk.astype(np.float64), 1)
    okbox = (blk_p1 == blk) & ~np.isnan(bh_p1)
    # day pos
    day = t // 86400
    dh = pd.Series(h).groupby(day).cummax().to_numpy()
    dl = pd.Series(l).groupby(day).cummin().to_numpy()
    drng = dh - dl
    dpos = (c - dl) / np.where(drng > 0, drng, np.nan)

    # time features
    dt = pd.to_datetime(t, unit="s", utc=True)
    hour = dt.hour.to_numpy()
    dow = dt.dayofweek.to_numpy()
    year = dt.year.to_numpy()

    # ret / gap
    ret12 = (c - sh(c, 12)) / atr
    ret6 = (c - sh(c, 6)) / atr
    ret48 = (c - sh(c, 48)) / atr
    gap_atr = (o - sh(c, 1)) / atr

    # 2-bar candle relations
    engulf_bull = up & dn1 & (c >= h1) & (o <= c1)
    engulf_bear = dn & up1 & (c <= l1) & (o >= c1)
    inside = (h <= h1) & (l >= l1)
    outside = (h > h1) & (l < l1)
    harami_bull = up & dn1 & (c < o1) & (o > c1)
    harami_bear = dn & up1 & (c > o1) & (o < c1)

    P = {}

    def add(name, cond):
        P[name] = np.asarray(cond, dtype=bool) & np.isfinite(atr)

    # --- 1 barre : taille / direction ---
    add("B_big_bull_1.0", body_atr > 1.0)
    add("B_big_bull_1.5", body_atr > 1.5)
    add("B_big_bear_1.0", body_atr < -1.0)
    add("B_big_bear_1.5", body_atr < -1.5)
    add("B_bull_0.5", body_atr > 0.5)
    add("B_bear_0.5", body_atr < -0.5)
    add("B_doji_0.08", np.abs(body) < 0.08 * atr)
    add("B_doji_0.15", np.abs(body) < 0.15 * atr)
    add("B_marubozu_bull", up & (bodyf > 0.8))
    add("B_marubozu_bear", dn & (bodyf > 0.8))
    add("B_close_top10", cp > 0.9)
    add("B_close_top20", cp > 0.8)
    add("B_close_bot10", cp < 0.1)
    add("B_close_bot20", cp < 0.2)
    add("B_pin_bull_60", lwf >= 0.60)
    add("B_pin_bull_50cp", (lwf >= 0.50) & (cp > 0.5))
    add("B_pin_bear_60", uwf >= 0.60)
    add("B_pin_bear_50cp", (uwf >= 0.50) & (cp < 0.5))
    add("B_lw_0.5atr_bull", (lower_w > 0.5 * atr) & (cp > 0.5))
    add("B_uw_0.5atr_bear", (upper_w > 0.5 * atr) & (cp < 0.5))
    add("B_rng_narrow_0.7", rng_atr < 0.7)
    add("B_rng_wide_1.5", rng_atr > 1.5)
    add("B_rng_wide_2.0", rng_atr > 2.0)
    add("B_bodydom_bull", up & (bodyf > 0.7))
    add("B_bodydom_bear", dn & (bodyf > 0.7))

    # --- 2-3 barres : sequences ---
    add("S_up2", up2)
    add("S_down2", dn2)
    add("S_up3", up3)
    add("S_down3", dn3)
    add("S_engulf_bull", engulf_bull)
    add("S_engulf_bear", engulf_bear)
    add("S_inside_bar", inside)
    add("S_outside_bar", outside)
    add("S_harami_bull", harami_bull)
    add("S_harami_bear", harami_bear)
    add("S_bull_close_above_h1", up & dn1 & (c > h1))
    add("S_bear_close_below_l1", dn & up1 & (c < l1))
    add("S_decr_bull2", up2 & (body < 0.7 * body1))
    add("S_decr_bull3", up3 & (body < 0.7 * body1) & (body1 < 0.7 * sh(body, 2)))
    add("S_decr_bear3", dn3 & (-body < 0.7 * (-body1)) & (-body1 < 0.7 * (-sh(body, 2))))
    add("S_incr_bull3", up3 & (body > 1.3 * body1) & (body1 > 1.3 * sh(body, 2)))
    add("S_higher_low2", (l > l1) & (l1 > l2))
    add("S_lower_high2", (h < h1) & (h1 < h2))
    add("S_doji_after_down2", dn2 & (np.abs(body) < 0.15 * atr))
    add("S_doji_after_up2", up2 & (np.abs(body) < 0.15 * atr))
    add("S_hammer_after_down2", dn2 & (lwf >= 0.60))
    add("S_star_after_up2", up2 & (uwf >= 0.60))
    add("S_gap_up_bar", l > h1)
    add("S_gap_down_bar", h < l1)
    add("S_hh_hl_bar", (h > h1) & (l > l1))
    add("S_lh_ll_bar", (h < h1) & (l < l1))

    # --- structure 20/50 + indicateurs (ids gCond) ---
    add("R_rej_low20", (l <= lo20 + 0.1 * atr) & (c > l + 0.5 * atr))       # id45
    add("R_rej_high20", (h >= hi20 - 0.1 * atr) & (c < h - 0.5 * atr))     # id44
    add("R_sweep_reclaim_low20", (l < lo20) & (c > lo20))                  # id16
    add("R_sweep_reject_high20", (h > hi20) & (c < hi20))                  # id17
    add("R_sweep_reclaim_low50", (l < lo50) & (c > lo50))                  # id18
    add("R_sweep_reject_high50", (h > hi50) & (c < hi50))                  # id19
    add("R_break20_high", c > hi20)                                        # id28
    add("R_break20_low", c < lo20)                                         # id29
    add("R_break50_high", c > hi50)                                        # id30
    add("R_break50_low", c < lo50)                                         # id31
    add("R_pos20_bot25", pos20 < 0.25)                                     # id8
    add("R_pos20_top25", pos20 > 0.75)                                     # id9
    add("R_pos50_bot10", pos50 < 0.10)                                     # id66
    add("R_pos50_top90", pos50 > 0.90)                                     # id67
    add("R_ret21_38", (pos20 >= 0.21) & (pos20 <= 0.38) & (rng20 >= 2 * atr))  # id20
    add("R_ret62_79", (pos20 >= 0.62) & (pos20 <= 0.79) & (rng20 >= 2 * atr))  # id21
    add("R_below_e200_1atr", d_e200 < -1.0)                                # id10
    add("R_above_e200_1atr", d_e200 > 1.0)                                 # id11
    add("R_below_e200_0.5atr", d_e200 < -0.5)
    add("R_above_e200_0.5atr", d_e200 > 0.5)
    add("I_rsi_lt30", rsi < 30)                                            # id38
    add("I_rsi_lt35", rsi < 35)                                            # id4
    add("I_rsi_gt65", rsi > 65)                                            # id5
    add("I_rsi_gt70", rsi > 70)                                            # id39
    add("I_atr_ratio_lo0.8", atr_ratio < 0.8)                              # id1
    add("I_atr_ratio_hi1.2", atr_ratio > 1.2)                              # id0
    add("I_bbw_lo", bbw < 0.00143)                                         # id72
    add("I_bbw_hi", bbw > 0.0028)                                          # id73
    add("I_tight20_1.5atr", rng20 < 1.5 * atr)
    add("I_narrow7_bull", (rng <= rng_min7 + 1e-12) & up)                  # id36
    add("I_narrow7_bear", (rng <= rng_min7 + 1e-12) & dn)                  # id37
    add("I_3bar_hl", l > sh(h, 2))                                        # id22
    add("I_3bar_lh", sh(l, 2) > h)                                        # id23
    add("I_3bar_gapup25", (l - sh(h, 2)) > 0.25 * atr)                     # id24
    add("I_3bar_gapdn25", (sh(l, 2) - h) > 0.25 * atr)                     # id25
    add("I_3bar_gapup100", (l - sh(h, 2)) > 1.0 * atr)                     # id50
    add("I_3bar_gapdn100", (sh(l, 2) - h) > 1.0 * atr)                     # id51
    add("I_2sig_lower_cross", (c1 < lo34_p1) & (c > lo34))                 # id54
    add("I_2sig_upper_cross", (c1 > hi34_p1) & (c < hi34))                 # id55
    add("I_mom_up", (c > sh(c, 3)) & up)                                   # id40
    add("I_mom_dn", (c < sh(c, 3)) & dn)                                   # id41
    add("I_box6h_break_up", okbox & (c > bh_p1 + 0.25 * atr))              # id48
    add("I_box6h_break_dn", okbox & (c < bl_p1 - 0.25 * atr))              # id49
    add("I_box6h_poke_up", okbox & (h > bh_p1 + 0.25 * atr) & (c < bh_p1))  # id47
    add("I_box6h_poke_dn", okbox & (l < bl_p1 - 0.25 * atr) & (c > bl_p1))  # id46
    add("I_daypos_low", dpos < 0.15)                                       # id68
    add("I_daypos_high", dpos > 0.85)                                      # id69

    # --- contextes ---
    add("C_hour_4_5", np.isin(hour, (4, 5)))
    add("C_hour_17", hour == 17)
    add("C_hour_0", hour == 0)
    add("C_hour_good", np.isin(hour, (0, 4, 5, 10, 17)))
    add("C_hour_bad", np.isin(hour, (19, 20, 21, 22)))
    add("C_hour_20_21", np.isin(hour, (20, 21)))
    add("C_after_up_1.5atr", ret12 > 1.5)
    add("C_after_dn_1.5atr", ret12 < -1.5)
    add("C_after_up_3atr", ret12 > 3.0)
    add("C_after_dn_3atr", ret12 < -3.0)
    add("C_gap_up_0.5atr", gap_atr > 0.5)
    add("C_gap_dn_0.5atr", gap_atr < -0.5)
    add("C_dow_fri", dow == 4)
    add("C_dow_mon", dow == 0)
    add("C_after_bigbar_bull", (sh(rng_atr, 1) > 1.5) & (sh(body, 1) > 0))
    add("C_after_bigbar_bear", (sh(rng_atr, 1) > 1.5) & (sh(body, 1) < 0))
    add("C_open_eu_7_8", np.isin(hour, (7, 8)))
    add("C_open_us_13_14", np.isin(hour, (13, 14)))
    add("C_after_doji", sh(np.abs(body) / atr, 1) < 0.15)
    add("C_after_pin_bull", sh(lwf, 1) >= 0.60)
    add("C_after_pin_bear", sh(uwf, 1) >= 0.60)

    names = list(P.keys())
    K = len(names)
    assert K <= 128, K
    bits = np.zeros((N, K), dtype=np.uint8)
    for k, nm in enumerate(names):
        bits[:, k] = P[nm].astype(np.uint8)
    return names, bits, atr, year


def pack_bits(bits):
    N, K = bits.shape
    assert K <= 128
    full = np.zeros((N, 128), dtype=np.uint8)
    full[:, :K] = bits
    by = np.packbits(full, axis=1, bitorder="little")  # N x 16 bytes
    w = by.view(np.uint64)  # N x 2
    lo = np.ascontiguousarray(w[:, 0])
    hi = np.ascontiguousarray(w[:, 1])
    return lo, hi


def unpack_bits(lo, hi, K):
    w = np.stack([lo, hi], axis=1)  # N x 2 uint64
    by = np.ascontiguousarray(w).view(np.uint8).reshape(len(lo), 16)
    ub = np.unpackbits(by, axis=1, bitorder="little")
    return ub[:, :K]


def main():
    t0 = _time.time()
    # catalogue de reference (sur un petit extrait pour connaitre K et les noms)
    df0 = load_csv(ROOT + "/m5_2018/bar_USA500IDXUSD_M5.csv")
    names, _, _, _ = build_patterns(df0.head(5000))
    K = len(names)
    print("catalogue K =", K, flush=True)
    json.dump(names, open(OUT + "/pattern_names.json", "w"), indent=1)
    del df0

    N_acc = np.zeros((2, NY, len(HS), K), dtype=np.float64)
    SR_acc = np.zeros_like(N_acc)
    SR2_acc = np.zeros_like(N_acc)

    def accum_bits(bits, Rs, yri):
        yrs = np.unique(yri)
        for y in yrs:
            rows = np.where(yri == y)[0]
            if len(rows) < 100:
                continue
            for s0 in range(0, len(rows), 60000):
                rr = rows[s0:s0 + 60000]
                B = bits[rr].astype(np.float32)
                for hi_, h in enumerate(HS):
                    Rv = Rs[hi_][rr]
                    v = np.isfinite(Rv)
                    if not v.any():
                        continue
                    Bv = B[v]
                    R64 = Rv[v].astype(np.float64)
                    N_acc[wi, y, hi_] += Bv.sum(axis=0)
                    SR_acc[wi, y, hi_] += Bv.T @ R64
                    SR2_acc[wi, y, hi_] += Bv.T @ (R64 * R64)

    for si, sym in enumerate(SYMS):
        for wi, win in enumerate(("C", "post")):
            pz = OUT + "/%s_%s.npz" % (sym, win)
            if os.path.exists(pz):
                z = np.load(pz)
                lo, hi, yri = z["lo"], z["hi"], z["yr"]
                Rs = [z["R12"], z["R48"], z["R96"]]
                bits = unpack_bits(lo, hi, K)
                accum_bits(bits, Rs, yri)
                print("%s %-5s CACHED rows=%d  %.1fs" % (sym, win, len(lo), _time.time() - t0), flush=True)
                del z, bits, lo, hi, Rs
                continue
            df = load_window(sym, win)
            if df is None or len(df) < 5000:
                print("SKIP", sym, win, 0 if df is None else len(df), flush=True)
                continue
            names_, bits, atr, year = build_patterns(df)
            assert names_ == names
            N = len(df)
            c = df["c"].to_numpy().astype(np.float64)
            tarr = df["time"].to_numpy().astype(np.float64)
            Rs = []
            for hi_, h in enumerate(HS):
                R = np.full(N, np.nan)
                if N > h:
                    R[:N - h] = (c[h:] - c[:N - h]) / atr[:N - h]
                    gap = tarr[h:] - tarr[:N - h]
                    bad = (gap > h * 300.0 + 7200.0)
                    R[:N - h][bad] = np.nan
                    lim = (20.0, 50.0, 80.0)[hi_]
                    R = np.clip(R, -lim, lim)
                R[~np.isfinite(R)] = np.nan
                Rs.append(R.astype(np.float32))
            yri = np.array([year_idx(y) for y in year], dtype=np.uint8)
            lo, hi = pack_bits(bits)
            np.savez(pz, lo=lo, hi=hi, R12=Rs[0], R48=Rs[1], R96=Rs[2], yr=yri)
            accum_bits(bits, Rs, yri)
            print("%s %-5s rows=%d  %.1fs" % (sym, win, N, _time.time() - t0), flush=True)
            del df, bits, lo, hi, Rs

    np.savez(OUT + "/singles.npz", N=N_acc, SR=SR_acc, SR2=SR2_acc)
    print("DONE stage A  %.1fs" % (_time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
