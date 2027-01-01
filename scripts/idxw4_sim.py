#!/usr/bin/env python3
"""idxw4_sim — mini simulateur d'exits (SL/TP ATR, trail, hold, session) sur M5 indices.

Replique la logique d'exit du template AXIS_V5_OPT_TEMPLATE.mq5 (StepVirtuals / UpdateTrail):
  - ATR d'exit = iATR (Wilder, RMA14) ; ATR des portes = gAtrS (SMA14 de TR)
  - SL = sl*vAtr, TP = tp*vAtr ; SL teste avant TP ; gap -> fill a l'open de la barre
  - sortie max Bars (hold), changement de jour (crossed), sameDayClose (h>=21 & entree h<21)
  - UpdateTrail (InpTrail) : ids 1..47 + 1000+c codes, et trail simple 'k ATR'
Deux jeux d'entrees :
  A. ESPIDXEUR F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96 (gagnant)
  B. evenements 'mean-reversion long survente EMA200' (porte H4 look=10) sur 5 indices M5
"""
import os, sys, time, json
import numpy as np

BASE_DIR = r"C:/EAFarm"
OUT = os.path.join(BASE_DIR, "repo_agent", "results", "idxw4_exits.json")

SYMS = {
    "ESPIDXEUR": ("m5_new", "bar_ESPIDXEUR_M5.csv"),
    "USA500IDXUSD": ("m5_2018", "bar_USA500IDXUSD_M5.csv"),
    "USATECHIDXUSD": ("m5_new", "bar_USATECHIDXUSD_M5.csv"),
    "DEUIDXEUR": ("m5_2018", "bar_DEUIDXEUR_M5.csv"),
    "XAUUSD": ("m5_2018", "bar_XAUUSD_M5.csv"),
}


# ----------------------------------------------------------------------------- data
def load_m5(sym):
    parts = []
    ddir = os.path.join(BASE_DIR, "duka_m5", sym)
    if os.path.isdir(ddir):
        for fn in sorted(os.listdir(ddir)):
            if fn.endswith(".csv"):
                p = os.path.join(ddir, fn)
                a = _read_csv(p)
                if a is not None:
                    parts.append(a)
    sub, fn = SYMS[sym]
    p = os.path.join(BASE_DIR, sub, fn)
    a = _read_csv(p)
    if a is not None:
        parts.append(a)
    arr = np.concatenate(parts, axis=0)
    arr = arr[np.argsort(arr[:, 0], kind="mergesort")]
    keep = np.ones(len(arr), dtype=bool)
    keep[1:] = arr[1:, 0] != arr[:-1, 0]
    arr = arr[keep]
    return arr  # cols: t,o,h,l,c


def _read_csv(p):
    if not os.path.exists(p):
        return None
    a = np.loadtxt(p, delimiter=",", skiprows=1, usecols=(0, 1, 2, 3, 4), dtype=np.float64)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return a


# ----------------------------------------------------------------------------- indicators
def tr_series(h, l, c):
    n = len(c)
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    pc = c[:-1]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    return tr


def rma(x, p):
    out = np.empty_like(x)
    out[:p] = np.nan
    out[p - 1] = x[:p].mean()
    a = 1.0 / p
    for i in range(p, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def rolling_mean(x, w):
    n = len(x)
    cs = np.concatenate(([0.0], np.cumsum(x)))
    out = np.full(n, np.nan)
    out[w - 1:] = (cs[w:] - cs[:-w]) / w
    return out


def ema(x, p):
    out = np.empty_like(x)
    out[0] = x[0]
    a = 2.0 / (p + 1.0)
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def resample(t, o, h, l, c, secs):
    blk = (t.astype(np.int64) // secs)
    uniq, idx, cnt = np.unique(blk, return_index=True, return_counts=True)
    end = idx + cnt - 1
    bo = o[idx]
    bh = np.maximum.reduceat(h, idx)
    bl_ = np.minimum.reduceat(l, idx)
    bc = c[end]
    return blk, uniq, bo, bh, bl_, bc


def tf_gate_arrays(t, o, h, l, c, secs, look_kind):
    """retourne (block_start_epoch array, c4_bool, c30_bool) evalues sur la barre 1 MQL."""
    blk, uniq, bo, bh, bl_, bc = resample(t, o, h, l, c, secs)
    tr = tr_series(bh, bl_, bc)
    atr_sma = rolling_mean(tr, 14)
    if look_kind == "H4":
        e200 = ema(bc, 200)
        # gCond(10): (c1 - EMA200)/atr_sma < -1.0
        c4 = (bc - e200) / atr_sma < -1.0
        return uniq.astype(np.int64) * secs, c4, None
    else:  # M30 gCond(0): atr/mean50(atr) > 1.25
        n = len(bc)
        f = np.full(n, np.nan)
        cs = np.concatenate(([0.0], np.cumsum(np.nan_to_num(atr_sma, nan=0.0))))
        w = 50
        f[w - 1:] = cs[w:] - cs[:-w]
        ok = np.zeros(n, dtype=bool)
        valid = ~np.isnan(atr_sma)
        ratio = np.full(n, np.nan)
        ratio[w - 1:] = atr_sma[w - 1:] / (f[w - 1:] / w)
        # need all 50 valid
        c30 = np.zeros(n, dtype=bool)
        for j in range(w - 1, n):
            if valid[j - 49:j + 1].all() and atr_sma[j] > 0:
                c30[j] = ratio[j] > 1.25
        return uniq.astype(np.int64) * secs, c30, None


def rev62_m5(h, l, c):
    """gCond(62) sur M5 : a1>0 && a2<=0 (ALMA du canal stochastique z-score)."""
    from numpy.lib.stride_tricks import sliding_window_view
    n = len(c)
    tp = (h + l + c) / 3.0
    cs = np.concatenate(([0.0], np.cumsum(tp)))
    cs2 = np.concatenate(([0.0], np.cumsum(tp * tp)))
    mean21 = np.full(n, np.nan)
    mean21[20:] = (cs[21:] - cs[:-21]) / 21.0
    msq = np.full(n, np.nan)
    msq[20:] = (cs2[21:] - cs2[:-21]) / 21.0
    sd = np.sqrt(np.maximum(msq - mean21 * mean21, 1e-12))
    z = (tp - mean21) / sd
    z[:20] = np.nan
    W = sliding_window_view(z[20:], 21)          # W[i] = z[20+i .. 40+i]
    mn = W.min(axis=1); mx = W.max(axis=1)
    rng = np.where(mx > mn, mx - mn, 1.0)
    zend = z[40:]                                  # z[40+i]
    stv = (zend - mn) / rng * 4.0 - 2.0
    st = np.full(n, np.nan)
    st[40:] = stv
    wts = np.exp(-(np.arange(21.0) ** 2) / (2.0 * 210.0 ** 2))
    wts /= wts.sum()
    A = np.convolve(np.nan_to_num(st, nan=0.0), wts, mode="full")[:n]
    out = np.zeros(n, dtype=bool)
    out[62:] = (A[62:] > 0.0) & (A[61:-1] <= 0.0)
    return out


# ----------------------------------------------------------------------------- events
def build_events(sym, kind="A"):
    arr = load_m5(sym)
    t = arr[:, 0]; o = arr[:, 1]; h = arr[:, 2]; l = arr[:, 3]; c = arr[:, 4]
    n = len(t)
    tr = tr_series(h, l, c)
    atr_w = rma(tr, 14)              # iATR (Wilder) pour les exits
    atr_s = rolling_mean(tr, 14)     # gAtrS pour les portes
    h4_starts, c4, _ = tf_gate_arrays(t, o, h, l, c, 14400, "H4")
    m30_starts, c30, _ = tf_gate_arrays(t, o, h, l, c, 1800, "M30")
    # mapping barre M5 fermee i -> derniere barre H4/M30 terminee au moment de l'ouverture de i+1
    b_next_h4 = (t[1:].astype(np.int64) // 14400) * 14400
    j4 = np.searchsorted(h4_starts, b_next_h4, side="left") - 1
    b_next_m30 = (t[1:].astype(np.int64) // 1800) * 1800
    j30 = np.searchsorted(m30_starts, b_next_m30, side="left") - 1
    ok4 = (j4 >= 0)
    ok30 = (j30 >= 0)
    c4bar = np.zeros(n - 1, dtype=bool)
    c30bar = np.zeros(n - 1, dtype=bool)
    c4bar[ok4] = c4[j4[ok4]]
    c30bar[ok30] = c30[j30[ok30]]
    if kind == "A":
        c5 = rev62_m5(h, l, c)[:-1]
        sig = c4bar & c30bar & c5
    else:
        # evenement = entree dans la zone survente (transition False->True de c4)
        c4p = np.concatenate(([False], c4bar))
        sig = c4bar & (~c4p[:-1])
    ev = np.nonzero(sig)[0].astype(np.int64)  # index de la barre fermee (signal)
    ev = ev[ev + 1 < n]
    # caracteristiques utiles
    meta = dict(t=t, o=o, h=h, l=l, c=c, atr_w=atr_w, atr_s=atr_s, c4bar=c4bar)
    return meta, ev


def build_paths(meta, ev, maxk=576):
    """matrice par evenement : barres j = s+1 .. s+maxk (pad avec derniere barre)."""
    t = meta["t"]; o = meta["o"]; h = meta["h"]; l = meta["l"]; c = meta["c"]
    atr = meta["atr_w"]; c4bar = meta["c4bar"]
    n = len(t)
    m = len(ev)
    k_idx = np.arange(1, maxk + 1)[None, :]  # (1,maxk)
    j = ev[:, None] + k_idx
    end = np.minimum(j, n - 1)
    P = dict(ev=ev, end=j >= n)
    P["j"] = j
    P["o"] = o[end]
    P["h"] = h[end]
    P["l"] = l[end]
    P["c"] = c[end]
    P["atr"] = atr_safe = np.where(np.isnan(atr[end]), 0.0, atr[end])
    P["entry"] = o[np.minimum(ev + 1, n - 1)]
    P["entry_atr"] = np.where(np.isnan(atr[ev]), 0.0, atr[ev])
    # session flags : evalues sur l'heure/jour de la barre j vs barre signal s (vT0)
    tj = t[end]
    ts = t[ev][:, None]
    def daykey(x):
        return (x.astype(np.int64) // 86400)
    hj = ((tj.astype(np.int64) % 86400) // 3600)
    hs = ((ts.astype(np.int64) % 86400) // 3600)
    P["crossed"] = (daykey(tj) > daykey(ts))
    P["sameday"] = (daykey(tj) == daykey(ts)) & (hj >= 21) & (hs < 21)
    P["hour_j"] = hj
    # c4bar (porte H4) tel que vu a l'ouverture de la barre j+1 : index de barre fermee j
    c4_j = np.zeros(j.shape, dtype=bool)
    okj = (j < n)
    c4_j[okj] = c4bar[np.clip(j[okj], 0, len(c4bar) - 1)]
    P["c4bar_j"] = c4_j
    return P


# ----------------------------------------------------------------------------- simulator
def sim_config(P, sl_mult, tp_mult, hold, trail=0, session=True, trail_mode="atr",
               extra_exit=None):
    """trail: 0=off; 1..10 = peak - trail*ATR (ATR entree) ; 101..147 = id InpTrail EA."""
    ev = P["ev"]
    m = len(ev)
    entry = P["entry"]
    entry_atr = P["entry_atr"]
    slD = sl_mult * entry_atr
    tp_abs = tp_mult * entry_atr
    sl_price = entry - slD
    mfe = np.zeros(m)
    done = np.zeros(m, dtype=bool)
    rr = np.zeros(m)
    exit_j = np.full(m, -1, dtype=np.int64)
    maxk = P["o"].shape[1]
    O = P["o"]; H = P["h"]; L = P["l"]; C = P["c"]; A = P["atr"]
    CR = P["crossed"]; SD = P["sameday"]
    trail_w = (np.arange(21.0) ** 2)
    if extra_exit is not None:
        EX = extra_exit
    else:
        EX = None
    for k in range(maxk):
        alive = ~done
        if not alive.any():
            break
        idx = np.nonzero(alive)[0]
        h = H[idx, k]; l = L[idx, k]; c = C[idx, k]; o = O[idx, k]
        e = entry[idx]; sd_ = slD[idx]
        fav = h - e
        cur_mfe = np.maximum(mfe[idx], fav / np.where(sd_ > 0, sd_, 1e-12))
        mfe[idx] = cur_mfe
        sl = sl_price[idx]
        # SL d'abord
        hit_sl = l <= sl
        hit_tp = (~hit_sl) & (h >= e + tp_abs[idx])
        # sortie session / hold / fin de donnees
        bars = k + 1
        endd = P["end"][idx, k] if k < P["end"].shape[1] else np.zeros(len(idx), dtype=bool)
        hit_hold = (bars >= hold) | (CR[idx, k] if session else False) | (SD[idx, k] if session else False) | endd
        hit_ex = np.zeros(len(idx), dtype=bool)
        if EX is not None:
            hit_ex = EX[idx, k]
        # exits
        ex_sl = idx[hit_sl]
        if len(ex_sl):
            fl = np.minimum(sl_price[ex_sl] if False else sl_price[ex_sl], O[ex_sl, k])
            # fl = (vSL > op1) ? op1 : vSL  -> min(vSL, open)
            fl = np.minimum(sl_price[ex_sl], O[ex_sl, k])
            rr[ex_sl] = (fl - entry[ex_sl]) / slD[ex_sl]
            done[ex_sl] = True
            exit_j[ex_sl] = ev[ex_sl] + k + 1
        ex_tp = idx[hit_tp]
        if len(ex_tp):
            rr[ex_tp] = tp_mult / sl_mult
            done[ex_tp] = True
            exit_j[ex_tp] = ev[ex_tp] + k + 1
        rest = idx[~(hit_sl | hit_tp)]
        if len(rest):
            hh = hit_hold[np.searchsorted(idx, rest)]
            hx = hit_ex[np.searchsorted(idx, rest)]
            go = rest[hh | hx]
            if len(go):
                rr[go] = (C[go, k] - entry[go]) / slD[go]
                done[go] = True
                exit_j[go] = ev[go] + k + 1
            keep = rest[~(hh | hx)]
            if len(keep) and trail > 0:
                if trail_mode == "atr":
                    cand = entry[keep] + mfe[keep] * slD[keep] - float(trail) * entry_atr[keep]
                else:
                    cand = ea_trail_cand(int(trail), entry[keep], mfe[keep], slD[keep], A[keep, k], P, keep, k)
                sl_price[keep] = np.maximum(sl_price[keep], cand)
    # sortie forcee fin de donnees
    if (~done).any():
        i = np.nonzero(~done)[0]
        # derniere barre dispo
        kk = np.array([max(0, min(maxk - 1, len(P["j"][0]) - 1)) for _ in i])
        rr[i] = (C[i, maxk - 1] - entry[i]) / slD[i]
        done[i] = True
        exit_j[i] = ev[i] + maxk
    return dict(rr=rr, exit_j=exit_j, entry_j=ev)


def ea_trail_cand(tid, entry, mfe, slD, atr1, P, idx, k):
    """Portage UpdateTrail (long) pour ids 1..47 (SAR 33-35 non porte -> no-op)."""
    cand = entry - slD
    peak = entry + mfe * slD
    t = tid
    if 1 <= t <= 12:
        ai = (t - 1) // 4; gi = (t - 1) % 4
        A_ = [1.0, 0.5, 1.5][ai]; G = [0.25, 0.5, 0.75, 1.0][gi]
        act = mfe >= A_
        c = entry + (mfe - G) * slD
        cand = np.where(act, c, entry - slD)
    elif 13 <= t <= 15:
        A_ = {13: 0.5, 14: 1.0, 15: 1.5}[t]
        cand = np.where(mfe >= A_, entry, entry - slD)
    elif 16 <= t <= 23:
        bi = (t - 16) // 4; ki = (t - 16) % 4
        A_ = 1.0 if bi == 0 else 0.5
        K = [0.5, 1.0, 1.5, 2.0][ki]
        c = peak - K * atr1
        cand = np.where(mfe >= A_, c, entry - slD)
    elif 24 <= t <= 26 or 27 <= t <= 29 or 30 <= t <= 32 or 36 <= t <= 38:
        A_ = {24: 0.5, 25: 0.75, 26: 1.0, 27: 0.5, 28: 0.75, 29: 1.0,
              30: 0.5, 31: 0.75, 32: 1.0, 36: 0.5, 37: 0.75, 38: 1.0}[t]
        c = P["ex_" + str(t)][idx, k]
        cand = np.where(mfe >= A_, c, entry - slD)
    elif 39 <= t <= 44:
        A_ = 0.5 if t in (39, 42) else (0.75 if t in (40, 43) else 1.0)
        c = P["vwap20"][idx, k] if t <= 41 else P["vwap20"][idx, k] - P["vwsd20"][idx, k]
        cand = np.where(mfe >= A_, c, entry - slD)
    elif 45 <= t <= 47:
        A_ = {45: 0.0, 46: 0.5, 47: 1.0}[t]
        c = P["hh20"][idx, k] - 2.0 * atr1
        cand = np.where(mfe >= A_, c, entry - slD)
    return cand


# ----------------------------------------------------------------------------- sequential (1 position a la fois, comme le EA)
def sequential(P_ev, rr, exit_j):
    """filtre non-overlap : un signal i est pris si i >= exit_j de la position precedente."""
    keep = []
    next_allowed = -1
    for q in range(len(P_ev)):
        s = int(P_ev[q])
        if s < next_allowed:
            continue
        keep.append(q)
        next_allowed = int(exit_j[q])
    return np.array(keep, dtype=np.int64)


def stats(rr, ev, t, idx, years=None):
    if len(idx) == 0:
        return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0)
    r = rr[idx]
    eq = np.cumsum(r)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq))) if True else None
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    dd = float(np.max(peak - eq))
    dd = max(dd, 0.0)
    n = len(r)
    tot = float(r.sum())
    mean = tot / n
    sd = float(r.std(ddof=1)) if n > 1 else 0.0
    tstat = (mean / (sd / np.sqrt(n))) if sd > 0 else 0.0
    return dict(n=n, R=round(tot, 4), mean=round(mean, 4), dd=round(dd, 4),
                rdd=round(tot / dd, 3) if dd > 0 else (999.0 if tot > 0 else 0.0),
                t=round(tstat, 3))


def year_of(ts):
    # ts epoch (broker time naif) -> annee via epoch UTC
    return (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
