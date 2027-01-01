#!/usr/bin/env python3
"""idxw9_engine — W9 risk & exit engine on index M5 fills 2012-2017.

Lit C:/EAFarm/fill_<SYM>.csv (time,open,high,low,close,vol/spread).
Reconstruit les entrees reelles du template AXIS_V5_OPT_TEMPLATE.mq5 :
  A   : ESPIDXEUR F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62 (gagnant)
  A13 : meme regle L10+X62 sur les 13 indices (pool)
  B13 : F55 porte H4 look=10 (survente EMA200) transition False->True, long, 13 indices
Porte d'exit = StepVirtuals/UpdateTrail (lignes 1073-1220) :
  SL=sl*vAtr(entree), TP=tp*vAtr ; SL avant TP ; gap -> open
  hold (InpMaxBars), crossed (nouveau jour vs vT0), sameDayClose (h>=21 & entree h<21)
  InpTrail : ids 1..47 + 1000+kind*100+a*10+q (kind 1..8,12..16 portes ;
  33-35 = SAR, 39-44 = VWAP volume, 9/10/11 = VWAP/SAR non portes : pas de tick volume/SAR).
  HMA1 = EMA(InpLook=10) ; HMA3 = EMA200 ; BB = iBands(look=10, 2.0) ; hh20/ll20 = plus haut/bas 20 barres.
Portes W9 en plus : sortie sur retour sous EMA (10/20/50/200), sortie horaire (heure >= H),
switch de session (template/none/crossed/sameday), sizing par volatilite (ATR vs ATR moyen 288).
"""
import os, sys, json, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

BASE = "C:/EAFarm"
SYMS = ["ESPIDXEUR", "USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "EUSIDXEUR",
        "FRAIDXEUR", "XAUUSD", "USA30IDXUSD", "HKGIDXHKD", "JPNIDXJPY",
        "CHEIDXCHF", "AUSIDXAUD", "GBRIDXGBP"]
MAXK = 576


# ------------------------------------------------------------------ data
def load_fill(sym):
    p = os.path.join(BASE, "fill_%s.csv" % sym)
    a = np.loadtxt(p, delimiter=",", usecols=(0, 1, 2, 3, 4), dtype=np.float64)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    a = a[np.argsort(a[:, 0], kind="mergesort")]
    keep = np.ones(len(a), dtype=bool)
    keep[1:] = a[1:, 0] != a[:-1, 0]
    return a[keep]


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
    cs = np.concatenate(([0.0], np.nancumsum(np.nan_to_num(x))))
    out = np.full(n, np.nan)
    out[w - 1:] = (cs[w:] - cs[:-w]) / w
    bad = np.concatenate(([0], np.cumsum(np.isnan(x))))
    badm = (bad[w:] - bad[:-w]) > 0
    tmp = out[w - 1:]
    tmp[badm] = np.nan
    out[w - 1:] = tmp
    return out


def rolling_std(x, w):
    m = rolling_mean(x, w)
    m2 = rolling_mean(x * x, w)
    return np.sqrt(np.maximum(m2 - m * m, 0.0))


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
    return uniq, o[idx], np.maximum.reduceat(h, idx), np.minimum.reduceat(l, idx), c[end]


def tf_gate(t, o, h, l, c, secs, kind):
    uniq, bo, bh, bl_, bc = resample(t, o, h, l, c, secs)
    tr = tr_series(bh, bl_, bc)
    atr_s = rolling_mean(tr, 14)
    if kind == "H4":
        e200 = ema(bc, 200)
        c4 = (bc - e200) / atr_s < -1.0
        return uniq.astype(np.int64) * secs, c4
    else:
        n = len(bc)
        ratio = atr_s[49:] / (rolling_mean(atr_s, 50)[49:]) if n > 50 else np.array([])
        c30 = np.zeros(n, dtype=bool)
        if n > 50:
            ok = ~np.isnan(ratio) & (atr_s[49:] > 0)
            c30[49:][ok] = ratio[ok] > 1.25
        return uniq.astype(np.int64) * secs, c30


def rev62_m5(h, l, c):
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
    W = sliding_window_view(z[20:], 21)
    mn = W.min(axis=1); mx = W.max(axis=1)
    rng = np.where(mx > mn, mx - mn, 1.0)
    st = np.full(n, np.nan)
    st[40:] = (z[40:] - mn) / rng * 4.0 - 2.0
    wts = np.exp(-(np.arange(21.0) ** 2) / (2.0 * 210.0 ** 2))
    wts /= wts.sum()
    A = np.convolve(np.nan_to_num(st, nan=0.0), wts, mode="full")[:n]
    out = np.zeros(n, dtype=bool)
    out[62:] = (A[62:] > 0.0) & (A[61:-1] <= 0.0)
    return out


def rolling_extreme(x, w, mode="max"):
    out = x.copy()
    for k in range(1, w):
        sh = np.concatenate((np.full(k, np.nan), x[:-k]))
        out = np.fmax(out, sh) if mode == "max" else np.fmin(out, sh)
    return out


# ------------------------------------------------------------------ features
def build_symbol(sym, want_paths_for=("A", "B")):
    arr = load_fill(sym)
    t = arr[:, 0]; o = arr[:, 1]; h = arr[:, 2]; l = arr[:, 3]; c = arr[:, 4]
    n = len(t)
    tr = tr_series(h, l, c)
    atr_w = rma(tr, 14)
    atr_s = rolling_mean(tr, 14)
    h4_starts, c4 = tf_gate(t, o, h, l, c, 14400, "H4")
    m30_starts, c30 = tf_gate(t, o, h, l, c, 1800, "M30")
    b_next_h4 = (t[1:].astype(np.int64) // 14400) * 14400
    j4 = np.searchsorted(h4_starts, b_next_h4, side="left") - 1
    b_next_m30 = (t[1:].astype(np.int64) // 1800) * 1800
    j30 = np.searchsorted(m30_starts, b_next_m30, side="left") - 1
    c4bar = np.zeros(n - 1, dtype=bool); c30bar = np.zeros(n - 1, dtype=bool)
    ok4 = j4 >= 0; ok30 = j30 >= 0
    c4bar[ok4] = c4[j4[ok4]]; c30bar[ok30] = c30[j30[ok30]]
    c5 = rev62_m5(h, l, c)[:-1]
    evA = np.nonzero(c4bar & c30bar & c5)[0].astype(np.int64)
    c4p = np.concatenate(([False], c4bar))
    evB = np.nonzero(c4bar & (~c4p[:-1]))[0].astype(np.int64)
    evA = evA[evA + 1 < n]; evB = evB[evB + 1 < n]
    # warm-up : H4 EMA200 (~33 j) + ATR non nul/non degenere
    valid = (np.isfinite(atr_w) & (atr_w > 1e-4 * c) &
             (np.arange(n) > 314) & (t >= t[0] + 40 * 86400))
    evA = evA[valid[evA]]; evB = evB[valid[evB]]
    feat = dict(t=t, o=o, h=h, l=l, c=c, atr_w=atr_w, atr_s=atr_s, c4bar=c4bar)
    feat["ema10"] = ema(c, 10); feat["ema20"] = ema(c, 20)
    feat["ema50"] = ema(c, 50); feat["ema200"] = ema(c, 200)
    feat["sma10"] = rolling_mean(c, 10)
    sd10 = rolling_std(c, 10)
    feat["bbup"] = feat["sma10"] + 2.0 * sd10
    feat["bblo"] = feat["sma10"] - 2.0 * sd10
    feat["hh20"] = rolling_extreme(h, 20, "max")
    feat["ll20"] = rolling_extreme(l, 20, "min")
    for N in (5, 10, 15, 20, 25, 30, 35, 40):
        feat["ll%d" % N] = rolling_extreme(l, N, "min")
    atr_med = rolling_mean(atr_w, 288)
    feat["atr_med"] = atr_med
    return feat, evA, evB


def build_paths(feat, ev, maxk=MAXK):
    t = feat["t"]; o = feat["o"]; h = feat["h"]; l = feat["l"]; c = feat["c"]
    n = len(t)
    m = len(ev)
    k_idx = np.arange(1, maxk + 1)[None, :]
    j = ev[:, None] + k_idx
    end = np.minimum(j, n - 1)
    P = dict(ev=ev, j=j, m=m, maxk=maxk)
    P["end"] = j >= n
    fd = np.float32
    P["o"] = o[end].astype(fd); P["h"] = h[end].astype(fd); P["l"] = l[end].astype(fd); P["c"] = c[end].astype(fd)
    atr = feat["atr_w"]
    P["atr"] = np.where(np.isnan(atr[end]), 0.0, atr[end]).astype(fd)
    P["entry"] = o[np.minimum(ev + 1, n - 1)]
    P["entry_atr"] = np.where(np.isfinite(atr[ev]) & (atr[ev] > 0), atr[ev], 0.0)
    P["t_ev"] = t[ev].astype(np.float64)
    P["ev"] = ev.astype(np.int64)
    P["atrr"] = P["entry_atr"] / np.where(np.isnan(feat["atr_med"][ev]) | (feat["atr_med"][ev] <= 0),
                                          1.0, feat["atr_med"][ev])
    tj = t[end]; ts = t[ev][:, None]
    dayj = (tj.astype(np.int64) // 86400); days = (ts.astype(np.int64) // 86400)
    hj = ((tj.astype(np.int64) % 86400) // 3600); hs = ((ts.astype(np.int64) % 86400) // 3600)
    P["crossed"] = dayj > days
    P["sameday"] = (dayj == days) & (hj >= 21) & (hs < 21)
    P["hour_j"] = hj; P["hour_s"] = hs
    for k in ("ema10", "ema20", "ema50", "ema200", "sma10", "bbup", "bblo", "hh20", "ll20"):
        P[k] = feat[k][end].astype(fd)
    P["lows"] = {N: feat["ll%d" % N][end].astype(fd) for N in (5, 10, 15, 20, 25, 30, 35, 40)}
    c4bar = feat["c4bar"]
    c4_j = np.zeros(j.shape, dtype=bool)
    okj = j < n
    c4_j[okj] = c4bar[np.clip(j[okj], 0, len(c4bar) - 1)]
    P["c4bar_j"] = c4_j
    return P


def concat_P(Ps):
    if len(Ps) == 1:
        return Ps[0]
    out = {}
    skip = {"lows", "m", "maxk"}
    keys = [k for k in Ps[0] if k not in skip]
    for k in keys:
        out[k] = np.concatenate([p[k] for p in Ps], axis=0)
    out["lows"] = {N: np.concatenate([p["lows"][N] for p in Ps], axis=0) for N in Ps[0]["lows"]}
    out["m"] = sum(p["m"] for p in Ps)
    out["maxk"] = Ps[0]["maxk"]
    return out


# ------------------------------------------------------------------ trail candidate
AV = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
PV = [0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0]


def trail_cand(tid, entry, mfe, slD, atr1, P, idx, k):
    """Candidat SL (long) pour un code InpTrail, portage UpdateTrail.
    Retourne cand (array) ; l'appelant fait vSL=max(vSL,cand)."""
    base = entry - slD            # aucun changement
    peak = entry + mfe * slD
    t = int(tid)
    if 1 <= t <= 12:
        ai = (t - 1) // 4; gi = (t - 1) % 4
        A_ = AV[[1, 2, 5][ai]] if False else [1.0, 0.5, 1.5][ai]
        G = [0.25, 0.5, 0.75, 1.0][gi]
        return np.where(mfe >= A_, entry + (mfe - G) * slD, base)
    if 13 <= t <= 15:
        A_ = {13: 0.5, 14: 1.0, 15: 1.5}[t]
        return np.where(mfe >= A_, entry, base)
    if 16 <= t <= 23:
        bi = (t - 16) // 4; ki = (t - 16) % 4
        A_ = 1.0 if bi == 0 else 0.5
        K = [0.5, 1.0, 1.5, 2.0][ki]
        return np.where(mfe >= A_, peak - K * atr1, base)
    if 24 <= t <= 26:
        A_ = {24: 0.5, 25: 0.75, 26: 1.0}[t]
        return np.where(mfe >= A_, P["ema10"][idx, k], base)
    if 27 <= t <= 29:
        A_ = {27: 0.5, 28: 0.75, 29: 1.0}[t]
        return np.where(mfe >= A_, P["sma10"][idx, k], base)
    if 30 <= t <= 32:
        A_ = {30: 0.5, 31: 0.75, 32: 1.0}[t]
        return np.where(mfe >= A_, P["bbup"][idx, k], base)
    if 36 <= t <= 38:
        A_ = {36: 0.5, 37: 0.75, 38: 1.0}[t]
        return np.where(mfe >= A_, P["ema200"][idx, k], base)
    if 45 <= t <= 47:
        A_ = {45: 0.0, 46: 0.5, 47: 1.0}[t]
        return np.where(mfe >= A_, P["hh20"][idx, k] - 2.0 * atr1, base)
    if 48 <= t <= 52:
        # W9 : trail ATR pur (kind-2) avec P hors table template (3.0/2.5/1.2/1.5/2.2 ATR), A=0
        Kv = {48: 3.0, 49: 2.5, 50: 1.2, 51: 1.5, 52: 2.2}[t]
        return peak - Kv * atr1
    if 53 <= t <= 57:
        # W9 : hybride BE-temps (>=8 barres -> SL=entree) + trail (A=0)
        be = np.where((k + 1) >= 8, entry, base)
        if t == 53: tr = peak - 2.0 * atr1
        elif t == 54: tr = peak - 1.0 * atr1
        elif t == 55: tr = peak - 2.5 * atr1
        elif t == 56: tr = peak - 1.0 * slD
        else: tr = peak - 3.0 * atr1
        return np.maximum(be, tr)
    if t >= 1000:
        c = t - 1000
        kind = c // 100; ai2 = (c // 10) % 10; pi = c % 10
        A_ = AV[ai2] if ai2 < 6 else 0.5
        Pv = PV[pi] if pi < 8 else 0.5
        act = mfe >= A_
        if kind == 1:
            cand = peak - Pv * slD
        elif kind == 2:
            cand = peak - Pv * atr1
        elif kind == 3:
            cand = peak * (1.0 - Pv / 100.0)
        elif kind == 4:
            cand = P["ema10"][idx, k]
        elif kind == 5:
            cand = P["ema200"][idx, k]
        elif kind == 6:
            cand = P["sma10"][idx, k]
        elif kind == 7:
            cand = P["bbup"][idx, k]
        elif kind == 8:
            cand = P["ema10"][idx, k] - Pv * atr1
        elif kind == 12:
            cand = P["hh20"][idx, k] - Pv * atr1
        elif kind == 13:
            N = (pi + 1) * 5
            N = min(40, max(5, N))
            cand = P["lows"][N][idx, k]
        elif kind == 14:
            cand = entry.copy()
        elif kind == 15:
            cand = entry + (pi * 0.25) * slD
        elif kind == 16:
            N = (pi + 1) * 2
            cand = np.where((k + 1) >= N, entry, base)
        else:
            return base
        return np.where(act, cand, base)
    return base


# ------------------------------------------------------------------ simulator
def sim_config(P, sl_mult, tp_mult, hold, trail=0, session="template",
               ema_exit=None, hour_exit=None):
    """session: 'template' | 'none' | 'crossed' | 'sameday'"""
    ev = P["ev"]
    m = len(ev)
    entry = P["entry"]
    slD = sl_mult * P["entry_atr"]
    slD = np.where(slD > 0, slD, 1e-12)
    if tp_mult is not None and tp_mult >= 0:
        tp_abs = tp_mult * P["entry_atr"]
        no_tp = False
    else:
        tp_abs = np.full(m, np.inf)
        no_tp = True
    sl_price = entry - slD
    mfe = np.zeros(m)
    done = np.zeros(m, dtype=bool)
    rr = np.zeros(m)
    exit_k = np.full(m, -1, dtype=np.int64)
    exit_reason = np.zeros(m, dtype=np.int8)   # 1 SL 2 TP 3 hold 4 session 5 ema/hour 6 end
    maxk = P["maxk"]
    O = P["o"]; H = P["h"]; L = P["l"]; C = P["c"]; A = P["atr"]
    if session == "template":
        SES = P["crossed"] | P["sameday"]
    elif session == "crossed":
        SES = P["crossed"]
    elif session == "sameday":
        SES = P["sameday"]
    else:
        SES = None
    if hour_exit is not None:
        HEX = (P["hour_j"] >= hour_exit) & (P["hour_s"] < hour_exit)
    else:
        HEX = None
    if ema_exit is not None:
        EEX = P["c"] < P[ema_exit]
    else:
        EEX = None
    for k in range(maxk):
        alive = ~done
        if not alive.any():
            break
        idx = np.nonzero(alive)[0]
        hi = H[idx, k]; lo = L[idx, k]; cl = C[idx, k]; op = O[idx, k]
        e = entry[idx]; sd_ = slD[idx]
        fav = hi - e
        mfe[idx] = np.maximum(mfe[idx], fav / sd_)
        sl = sl_price[idx]
        hit_sl = lo <= sl
        hit_tp = (~hit_sl) & (hi >= e + tp_abs[idx])
        bars = k + 1
        hit_hold = (bars >= hold) | P["end"][idx, k]
        if SES is not None:
            hit_hold = hit_hold | SES[idx, k]
        if HEX is not None:
            hit_hold = hit_hold | HEX[idx, k]
        if EEX is not None:
            hit_hold = hit_hold | EEX[idx, k]
        ex_sl = idx[hit_sl]
        if len(ex_sl):
            fl = np.minimum(sl_price[ex_sl], O[ex_sl, k])
            rr[ex_sl] = (fl - entry[ex_sl]) / slD[ex_sl]
            done[ex_sl] = True; exit_k[ex_sl] = k; exit_reason[ex_sl] = 1
        ex_tp = idx[hit_tp]
        if len(ex_tp):
            rr[ex_tp] = (tp_mult / sl_mult) if not no_tp else 0.0
            done[ex_tp] = True; exit_k[ex_tp] = k; exit_reason[ex_tp] = 2
        rest = idx[~(hit_sl | hit_tp)]
        if len(rest):
            hh = hit_hold[np.searchsorted(idx, rest)]
            go = rest[hh]
            if len(go):
                rr[go] = (C[go, k] - entry[go]) / slD[go]
                done[go] = True; exit_k[go] = k
                exit_reason[go] = 3
            keep = rest[~hh]
            if len(keep) and trail > 0:
                cand = trail_cand(int(trail), entry[keep], mfe[keep], slD[keep],
                                  A[keep, k], P, keep, k)
                sl_price[keep] = np.maximum(sl_price[keep], cand)
    if (~done).any():
        i = np.nonzero(~done)[0]
        rr[i] = (C[i, maxk - 1] - entry[i]) / slD[i]
        done[i] = True; exit_k[i] = maxk - 1; exit_reason[i] = 6
    exit_j = ev + 1 + exit_k
    return dict(rr=rr, exit_j=exit_j, exit_k=exit_k, reason=exit_reason)


def sequential(ev, exit_j):
    keep = []
    nxt = -1
    for q in range(len(ev)):
        s = int(ev[q])
        if s < nxt:
            continue
        keep.append(q)
        nxt = int(exit_j[q])
    return np.array(keep, dtype=np.int64)


def yr_of(ts):
    return ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970


def stats(r, years=None, t_ev=None):
    r = np.asarray(r, dtype=float)
    n = len(r)
    if n == 0:
        return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, dd_pct03=0.0, years={})
    eq = np.cumsum(r)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    dd = float(np.max(peak - eq))
    tot = float(r.sum()); mean = tot / n
    sd = float(r.std(ddof=1)) if n > 1 else 0.0
    tstat = (mean / (sd / np.sqrt(n))) if sd > 0 else 0.0
    out = dict(n=n, R=round(tot, 4), mean=round(mean, 4), dd=round(dd, 4),
               rdd=round(tot / dd, 3) if dd > 0 else (999.0 if tot > 0 else 0.0),
               t=round(float(tstat), 3), dd_pct03=round(dd * 0.30, 3), years={})
    if years is not None:
        m13 = years >= 2013
        r13 = r[m13]
        if len(r13):
            e13 = np.cumsum(r13)
            pk13 = np.maximum.accumulate(np.concatenate(([0.0], e13)))[1:]
            dd13 = float(np.max(pk13 - e13))
            sd13 = float(r13.std(ddof=1)) if len(r13) > 1 else 0.0
            out["y13_17"] = dict(n=int(len(r13)), R=round(float(r13.sum()), 4),
                                 mean=round(float(r13.mean()), 4), dd=round(dd13, 4),
                                 rdd=round(float(r13.sum()) / dd13, 3) if dd13 > 0 else 0.0,
                                 t=round(float(r13.mean() / (sd13 / np.sqrt(len(r13)))), 3) if sd13 > 0 else 0.0)
    if years is not None:
        for y in sorted(set(years.tolist())):
            if y < 2013:
                continue
            m = years == y
            rr_ = r[m]
            e2 = np.cumsum(rr_)
            pk = np.maximum.accumulate(np.concatenate(([0.0], e2)))[1:]
            dd2 = float(np.max(pk - e2))
            out["years"][int(y)] = dict(n=int(m.sum()), R=round(float(rr_.sum()), 3),
                                        mean=round(float(rr_.mean()), 4) if m.sum() else 0.0,
                                        dd=round(dd2, 3),
                                        rdd=round(float(rr_.sum()) / dd2, 2) if dd2 > 0 else 0.0)
    return out


def evaluate(P, res, years=None, sizing=None):
    """filtre sequentiel + stats (eventuellement sizing par trade)."""
    ev = P["ev"]
    keep = sequential(ev, res["exit_j"])
    r = res["rr"][keep]
    y = yr_of(P["t_ev"][keep]) if years is None else years[keep]
    if sizing is not None:
        s = sizing(P, keep, r, y)
        r = r * s
        out = stats_weighted(r, y)
        return out, keep
    return stats(r, y), keep


def stats_weighted(r, years):
    return stats(r, years)


# ------------------------------------------------------------------ sizing variants
def sizing_vec(P, keep, r, y, kind="none", p=0.5, floor=0.5, cap=1.0):
    """multiplier par trade. atrr = entry_atr / rolling_mean(atr,288)."""
    if kind == "none":
        return np.ones(len(r))
    atrr = P["atrr"][keep]
    if kind == "invvol":
        s = np.clip(1.0 / np.maximum(atrr, 1e-6) ** p, floor, cap)
        return s
    if kind == "invvol_2sided":
        s = np.clip(1.0 / np.maximum(atrr, 1e-6) ** p, floor, cap)
        return s
    if kind == "dd_brake":
        s = np.ones(len(r))
        loss_run = 0; win_run = 0; cur = 1.0
        for i, ri in enumerate(r):
            s[i] = cur
            if ri < 0:
                loss_run += 1; win_run = 0
            else:
                win_run += 1; loss_run = 0
            if loss_run >= 2:
                cur = floor
            if win_run >= 2:
                cur = 1.0
        return s
    if kind == "vol_shock":
        # reduit la taille si ATR(entree) > cap*mediane
        return np.where(atrr > cap, floor, 1.0)
    return np.ones(len(r))


if __name__ == "__main__":
    # sanity
    t0 = time.time()
    feat, evA, evB = build_symbol("ESPIDXEUR")
    P = build_paths(feat, evA)
    P["t_ev"] = feat["t"][evA]
    r0 = sim_config(P, 2.5, 8.0, 96, trail=0)
    st0, keep = evaluate(P, r0)
    print("A ESPIDXEUR baseline sl2.5 tp8 h96 tr0:", st0)
    print("events=%d keep=%d (%.1fs)" % (len(evA), len(keep), time.time() - t0))
