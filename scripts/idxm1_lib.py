#!/usr/bin/env python3
"""idxm1_lib.py - bibliotheque M1 : conditions gCond 0..79 (sous-ensemble 40 ids)
sur M5/M30/H4, causal, alignees sur la grille M5, + primitives numpy.

Semantique : index j = derniere barre CLOTUREE (equivaut MQL shift 1).
Donc c1=c[j], c2=c[j-1], h3=h[j-2], atr=A[j], etc.
"""
import os
import numpy as np
from scipy.signal import lfilter

DATA_DUKA = "C:/EAFarm/duka_m5"
DATA_2018 = "C:/EAFarm/m5_2018"
DATA_NEW = "C:/EAFarm/m5_new"

SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR"]
YEARS_C = [2013, 2014, 2015, 2016, 2017]
YEARS_P = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]

IDS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17,
       22, 23, 28, 29, 40, 41,
       64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79]
NID = len(IDS)
THR_IDS = {0, 1, 2, 3, 64, 65}
THR_VAL = 20.0

DESC = {
    0: "ATR-exp ATR14 > (1+t/100) meanATR50",
    1: "ATR-contract ATR14 < (1-t/100) meanATR50",
    2: "vol spike", 3: "low volume",
    4: "RSI<35", 5: "RSI>65", 6: "ADX>25", 7: "ADX<20",
    8: "pos20<0.25", 9: "pos20>0.75",
    10: "close<EMA200-1ATR", 11: "close>EMA200+1ATR",
    12: "bull pullback EMA20", 13: "bear pullback EMA20",
    14: "bull pullback EMA50", 15: "bear pullback EMA50",
    16: "stop-hunt reclaim 20", 17: "stop-hunt fade 20",
    22: "3-bar higher low", 23: "3-bar lower high",
    28: "breakout 20", 29: "breakdown 20",
    40: "momentum up", 41: "momentum down",
    64: "rng_atr high t20", 65: "rng_atr low t20",
    66: "pos50<0.10", 67: "pos50>0.90",
    68: "day_pos<0.15", 69: "day_pos>0.85",
    70: "box6h_pos<0.20", 71: "box6h_pos>0.80",
    72: "BB width low", 73: "BB width high",
    74: "did (+DI-DI)<-12.43", 75: "e50_200<-3.259", 76: "e50_200>3.0",
    77: "dhh100/atr>9.219", 78: "cp<0.2129", 79: "lw<0.06803",
}


# ---------------- primitives ----------------
def ema(x, n):
    a = 2.0 / (n + 1.0)
    y = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1.0 - a)])
    return y[0]


def wilder(x, n):
    a = 1.0 / n
    y = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1.0 - a)])
    return y[0]


def sma(x, n):
    c = np.cumsum(np.concatenate(([0.0], np.nan_to_num(x, nan=0.0))))
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rsum(x, n):
    c = np.cumsum(np.concatenate(([0.0], x)))
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = c[n:] - c[:-n]
    return out


def rolling_max(x, n):
    out = np.full(len(x), np.nan)
    if n > len(x):
        return out
    from numpy.lib.stride_tricks import sliding_window_view as swv
    CH = 20000
    for s in range(0, len(x) - n + 1, CH):
        e = min(s + CH, len(x) - n + 1)
        out[s + n - 1:e + n - 1] = swv(x[s:e + n - 1], n).max(axis=1)
    return out


def rolling_min(x, n):
    return -rolling_max(-x, n)


def shift(x, k):
    out = np.full(len(x), np.nan)
    if k == 0:
        return x.copy()
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def tr_arr(h, l, c):
    pc = shift(c, 1)
    pc[0] = c[0]
    return np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))


def atr_wilder(h, l, c, n=14):
    return wilder(tr_arr(h, l, c), n)


def atr_simple(h, l, c, n=14):
    """gAtrS(tf,14,1) au sens du template (moyenne simple des TR)."""
    return sma(tr_arr(h, l, c), n)


def rsi_simple(c, n=14):
    """gRsiS(tf,14,1) : moyenne simple up/dn sur n transitions."""
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    us = rsum(up, n)
    ds = rsum(dn, n)
    out = np.where(ds <= 0, 100.0, 100.0 - 100.0 / (1.0 + us / np.maximum(ds, 1e-12)))
    return out


def adx_wilder(h, l, c, n=14):
    up = h - shift(h, 1)
    dn = shift(l, 1) - l
    up[0] = 0.0; dn[0] = 0.0
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = tr_arr(h, l, c)
    atr = wilder(tr, n)
    pdi = 100.0 * wilder(pdm, n) / np.maximum(atr, 1e-12)
    ndi = 100.0 * wilder(ndm, n) / np.maximum(atr, 1e-12)
    dx = 100.0 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-12)
    return wilder(dx, n), pdi, ndi


def _group_bounds(g):
    n = len(g)
    starts = np.flatnonzero(np.r_[True, g[1:] != g[:-1]])
    ends = np.r_[starts[1:], n]
    return starts, ends


def day_run_hi_lo(t, h, l):
    day = (t.astype(np.int64) // 86400)
    starts, ends = _group_bounds(day)
    hi = np.empty(len(t)); lo = np.empty(len(t))
    for s, e in zip(starts, ends):
        hi[s:e] = np.maximum.accumulate(h[s:e])
        lo[s:e] = np.minimum.accumulate(l[s:e])
    return hi, lo


def box_run_hi_lo_excl(t, h, l, secs=21600):
    blk = (t.astype(np.int64) // secs)
    starts, ends = _group_bounds(blk)
    n = len(t)
    bh = np.full(n, -1e18); bl = np.full(n, 1e18)
    ok = np.zeros(n, dtype=bool)
    for s, e in zip(starts, ends):
        if e - s < 2:
            continue
        bh[s + 1:e] = np.maximum.accumulate(h[s:e - 1])
        bl[s + 1:e] = np.minimum.accumulate(l[s:e - 1])
        ok[s + 1:e] = True
    return bh, bl, ok


# ---------------- chargement ----------------
def load_window(sym, window):
    """window 'C' = duka 2013-2017 ; 'P' = m5_2018/m5_new 2018-2026."""
    ts, os_, hs, ls, cs, vs = [], [], [], [], [], []
    if window == "C":
        for y in YEARS_C:
            p = os.path.join(DATA_DUKA, sym, "%d.csv" % y)
            if not os.path.exists(p):
                continue
            a = np.loadtxt(p, delimiter=",", skiprows=1)
            if a.size == 0:
                continue
            ts.append(a[:, 0]); os_.append(a[:, 1]); hs.append(a[:, 2])
            ls.append(a[:, 3]); cs.append(a[:, 4]); vs.append(a[:, 5])
    else:
        p = os.path.join(DATA_2018, "bar_%s_M5.csv" % sym)
        if not os.path.exists(p):
            p = os.path.join(DATA_NEW, "bar_%s_M5.csv" % sym)
        if not os.path.exists(p):
            return None
        a = np.loadtxt(p, delimiter=",", skiprows=1)
        ts.append(a[:, 0]); os_.append(a[:, 1]); hs.append(a[:, 2])
        ls.append(a[:, 3]); cs.append(a[:, 4]); vs.append(a[:, 5])
    if not ts:
        return None
    t = np.concatenate(ts); o = np.concatenate(os_); h = np.concatenate(hs)
    l = np.concatenate(ls); c = np.concatenate(cs); v = np.concatenate(vs)
    keep = (h > l) & np.isfinite(c)
    return t[keep], o[keep], h[keep], l[keep], c[keep], v[keep]


def resample(t, o, h, l, c, v, secs):
    idx = (t.astype(np.int64) // secs)
    uniq, inv = np.unique(idx, return_inverse=True)
    n = len(uniq)
    H = np.full(n, -1e18); np.minimum.at(H, inv, 0)  # placeholder
    H = np.full(n, -1e18); np.maximum.at(H, inv, h)
    L = np.full(n, 1e18); np.minimum.at(L, inv, l)
    C = np.zeros(n); C[inv] = c
    V = np.bincount(inv, weights=v, minlength=n)
    _, firstpos = np.unique(inv, return_index=True)
    O = o[firstpos].copy() if len(firstpos) == n else None
    if O is None or len(O) != n:
        O = np.zeros(n)
        for b in range(n):
            O[b] = o[np.searchsorted(inv, b)]
    T = uniq * secs
    return O.astype(float), H, L, C, V, T, inv, uniq


# ---------------- conditions ----------------
def cond_masks(o, h, l, c, v, t):
    """Retourne (n,40) bool, colonnes dans l'ordre IDS."""
    n = len(c)
    out = np.zeros((n, NID), dtype=bool)
    if n < 300:
        return out
    tr = tr_arr(h, l, c)
    A = sma(tr, 14)                      # gAtrS(tf,14,1)
    Amean50 = sma(A, 50)
    volavg20 = sma(v, 20)
    rsi = rsi_simple(c, 14)
    adx, pdi, ndi = adx_wilder(h, l, c, 14)
    e20 = ema(c, 20); e50 = ema(c, 50); e200 = ema(c, 200)

    one = shift(c, 1); o2 = shift(o, 2); h2 = shift(h, 2); l2 = shift(l, 2)
    c2 = shift(c, 2); h3 = shift(h, 3); l3 = shift(l, 3); c4 = shift(c, 4)
    c1 = c; o1 = o; h1 = h; l1 = l
    atr = A
    # rolling extremes (au sens MQL k=2..N+1 = barres j-1..j-N)
    hi_exc20 = shift(rolling_max(h, 20), 1)
    lo_exc20 = shift(rolling_min(l, 20), 1)
    hi_exc50 = shift(rolling_max(h, 50), 1)
    lo_exc50 = shift(rolling_min(l, 50), 1)
    hi_inc100 = rolling_max(h, 100)
    # bandes BB largeur (20)
    m20 = sma(c, 20)
    sd20 = np.sqrt(np.maximum(sma(c * c, 20) - m20 * m20, 0.0))
    bbw = np.where(m20 > 0, 4.0 * sd20 / np.maximum(m20, 1e-12), 1.0)
    rng = h1 - l1
    cp = np.where(rng > 0, (c1 - l1) / np.maximum(rng, 1e-12), np.nan)
    lw = np.where(rng > 0, (np.minimum(o1, c1) - l1) / np.maximum(rng, 1e-12), np.nan)
    # day pos / box 6h
    day_hi, day_lo = day_run_hi_lo(t, h, l)
    bh, bl, bok = box_run_hi_lo_excl(t, h, l, 21600)

    warm = np.zeros(n, dtype=bool)
    warm[250:] = True

    def put(k, m):
        out[:, k] = np.asarray(m, dtype=bool) & warm & np.isfinite(A) & (A > 0)

    r_ok = np.isfinite(A) & (A > 0)
    atr_safe = np.maximum(A, 1e-12)

    for k, cid in enumerate(IDS):
        if cid == 0:
            m = (A / np.maximum(Amean50, 1e-12)) > (1.0 + THR_VAL / 100.0)
        elif cid == 1:
            m = (A / np.maximum(Amean50, 1e-12)) < (1.0 - THR_VAL / 100.0)
        elif cid == 2:
            m = (v / np.maximum(volavg20, 1.0)) > (1.0 + THR_VAL / 100.0)
        elif cid == 3:
            m = (v / np.maximum(volavg20, 1.0)) < (1.0 - THR_VAL / 100.0)
        elif cid == 4:
            m = rsi < 35.0
        elif cid == 5:
            m = rsi > 65.0
        elif cid == 6:
            m = adx > 25.0
        elif cid == 7:
            m = adx < 20.0
        elif cid == 8:
            p = (c1 - lo_exc20) / np.maximum(hi_exc20 - lo_exc20, 1e-12)
            m = p < 0.25
        elif cid == 9:
            p = (c1 - lo_exc20) / np.maximum(hi_exc20 - lo_exc20, 1e-12)
            m = p > 0.75
        elif cid == 10:
            m = ((c1 - e200) / atr_safe) < -1.0
        elif cid == 11:
            m = ((c1 - e200) / atr_safe) > 1.0
        elif cid == 12:
            m = (e50 > e200) & (l1 <= e20) & (c1 > e20)
        elif cid == 13:
            m = (e50 < e200) & (h1 >= e20) & (c1 < e20)
        elif cid == 14:
            m = (e50 > e200) & (l1 <= e50) & (c1 > e50)
        elif cid == 15:
            m = (e50 < e200) & (h1 >= e50) & (c1 < e50)
        elif cid == 16:
            m = (l1 < lo_exc20) & (c1 > lo_exc20)
        elif cid == 17:
            m = (h1 > hi_exc20) & (c1 < hi_exc20)
        elif cid == 22:
            m = (l1 - h3) > 0.0
        elif cid == 23:
            m = (l3 - h1) > 0.0
        elif cid == 28:
            m = c1 > hi_exc20
        elif cid == 29:
            m = c1 < lo_exc20
        elif cid == 40:
            m = (c1 > c4) & (c1 > o1)
        elif cid == 41:
            m = (c1 < c4) & (c1 < o1)
        elif cid == 64:
            m = rng > (1.0 + THR_VAL / 100.0) * atr_safe
        elif cid == 65:
            m = rng < (1.0 - THR_VAL / 100.0) * atr_safe
        elif cid == 66:
            p = (c1 - lo_exc50) / np.maximum(hi_exc50 - lo_exc50, 1e-12)
            m = p < 0.10
        elif cid == 67:
            p = (c1 - lo_exc50) / np.maximum(hi_exc50 - lo_exc50, 1e-12)
            m = p > 0.90
        elif cid == 68:
            p = (c1 - day_lo) / np.maximum(day_hi - day_lo, 1e-12)
            m = p < 0.15
        elif cid == 69:
            p = (c1 - day_lo) / np.maximum(day_hi - day_lo, 1e-12)
            m = p > 0.85
        elif cid == 70:
            p = (c1 - bl) / np.maximum(bh - bl, 1e-12)
            m = bok & (p < 0.20)
        elif cid == 71:
            p = (c1 - bl) / np.maximum(bh - bl, 1e-12)
            m = bok & (p > 0.80)
        elif cid == 72:
            m = bbw < 0.00143
        elif cid == 73:
            m = bbw > 0.0028
        elif cid == 74:
            m = (pdi - ndi) < -12.43
        elif cid == 75:
            m = ((e50 - e200) / atr_safe) < -3.259
        elif cid == 76:
            m = ((e50 - e200) / atr_safe) > 3.0
        elif cid == 77:
            m = ((hi_inc100 - c1) / atr_safe) > 9.219
        elif cid == 78:
            m = np.isfinite(cp) & (cp < 0.2129)
        elif cid == 79:
            m = np.isfinite(lw) & (lw < 0.06803)
        else:
            m = np.zeros(n, dtype=bool)
        # warmup + ATR valide + donnees finies
        out[:, k] = np.asarray(m, dtype=bool) & warm & r_ok
    return out
