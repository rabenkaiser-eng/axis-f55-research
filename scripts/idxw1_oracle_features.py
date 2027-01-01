#!/usr/bin/env python3
"""idxw1_oracle_features.py — ORACLE FEATURES sur les indices (duka_m5, 2013-2017).

Construit une matrice de features causales M5 (+ H1/H4 agregees) sur
USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, XAUUSD (2013-2017),
puis mesure l'esperance de gain forward en unites ATR14 M5 a 12/48/96/288 barres.

Unite de sortie : R = (close[t+h] - close[t]) / ATR14[t] (long). Short = -R.
Sortie : results/idxw1_oracle_features.json + table console.

Usage : python scripts/idxw1_oracle_features.py [SYM ...]
"""
import json, os, sys, time
import numpy as np
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DATA = "C:/EAFarm/duka_m5"
OUT = os.path.join(REPO, "results", "idxw1_oracle_features.json")

SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]
YEARS = [2013, 2014, 2015, 2016, 2017]
HORIZONS = [12, 48, 96, 288]
LEVELS = [0.05, 0.10, 0.20, 0.25, 0.75, 0.80, 0.90, 0.95]   # 4 low + 4 high
# miroir exact de SessionOk() : (a, b) = h in [a, b) ; "wrap" = h>=a or h<b
SESS_WIN = {0: (0, 24), 1: (7, 16), 2: (13, 21), 3: (0, 8), 4: (4, 22), 5: (7, 20),
            6: (8, 20), 7: (12, 22), 8: (13, 23), 9: (0, 12), 10: (6, 14),
            11: (14, 20), 12: (8, 18), 13: (0, 9), 14: "wrap16_2", 15: (6, 21),
            16: "not21"}


def sess_mask(sid, hh):
    w = SESS_WIN[sid]
    if w == "wrap16_2":
        return (hh >= 16) | (hh < 2)
    if w == "not21":
        return hh != 21
    a, b = w
    return (hh >= a) & (hh < b)
# paires symetriques pour le test "deux sens" (long tail basse / short tail haute)
PAIRS = [(0.05, 0.95), (0.10, 0.90), (0.20, 0.80), (0.25, 0.75)]
NH = len(HORIZONS)
NL = len(LEVELS)
NY = len(YEARS)


# ---------------- primitives ----------------
def ema(x, n):
    a = 2.0 / (n + 1.0)
    y = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])
    return y[0]


def wilder(x, n):
    a = 1.0 / n
    y = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])
    return y[0]


def sma(x, n):
    c = np.cumsum(np.concatenate(([0.0], np.nan_to_num(x, nan=0.0))))
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rolling_max(x, n):
    """max sur [i-n+1 .. i] (inclut la barre courante)."""
    out = np.full(len(x), np.nan)
    if n > len(x):
        return out
    from numpy.lib.stride_tricks import sliding_window_view as swv
    CH = 40000
    for s in range(0, len(x) - n + 1, CH):
        e = min(s + CH, len(x) - n + 1)
        out[s + n - 1:e + n - 1] = swv(x[s:e + n - 1], n).max(axis=1)
    return out


def rolling_min(x, n):
    return -rolling_max(-x, n)


def shift(x, k):
    """valeur de la barre i-k (passee)."""
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def rsi14(c):
    d = np.diff(c, prepend=c[0])
    up = wilder(np.where(d > 0, d, 0.0), 14)
    dn = wilder(np.where(d < 0, -d, 0.0), 14)
    return 100.0 - 100.0 / (1.0 + up / np.maximum(dn, 1e-12))


def atr14(h, l, c):
    pc = shift(c, 1)
    pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return wilder(tr, 14)


def adx14(h, l, c, n=14):
    up = h - shift(h, 1)
    dn = shift(l, 1) - l
    up[0] = 0.0; dn[0] = 0.0
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pc = shift(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    atr = wilder(tr, n)
    pdi = 100.0 * wilder(pdm, n) / np.maximum(atr, 1e-12)
    ndi = 100.0 * wilder(ndm, n) / np.maximum(atr, 1e-12)
    dx = 100.0 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-12)
    return wilder(dx, n), pdi - ndi


# ---------------- chargement ----------------
def load_sym(sym, years):
    ts, os_, hs, ls, cs, vs = [], [], [], [], [], []
    for y in years:
        p = os.path.join(DATA, sym, "%d.csv" % y)
        if not os.path.exists(p):
            continue
        a = np.loadtxt(p, delimiter=",", skiprows=1)
        if a.size == 0:
            continue
        ts.append(a[:, 0]); os_.append(a[:, 1]); hs.append(a[:, 2])
        ls.append(a[:, 3]); cs.append(a[:, 4]); vs.append(a[:, 5])
    if not ts:
        return None
    T = (np.concatenate(ts), np.concatenate(os_), np.concatenate(hs),
         np.concatenate(ls), np.concatenate(cs), np.concatenate(vs))
    t, o, h, l, c, v = T
    keep = (h > l) & np.isfinite(c)          # barres plates = marche ferme, exclus
    return (t[keep], o[keep], h[keep], l[keep], c[keep], v[keep])


# ---------------- features ----------------
def htf_features(t, o, h, l, c, v, secs, name):
    """Agrege en barres de `secs` secondes, calcule un jeu de features, remappe
    sur les barres M5 en utilisant la DERNIERE barre HTF CLOTUREE (causale)."""
    idx = (t.astype(np.int64) // secs)
    uniq, inv = np.unique(idx, return_inverse=True)
    n = len(uniq)
    Ho = np.zeros(n); Hh = np.full(n, -1e18); Hl = np.full(n, 1e18)
    Hc = np.zeros(n); Hv = np.zeros(n)
    # premier / dernier open-close
    first = np.full(n, -1)
    np.maximum.at(Hh, inv, h)
    np.minimum.at(Hl, inv, l)
    Hc[inv] = c            # ecrase dans l'ordre -> dernier close du bucket
    Hv = np.bincount(inv, weights=v, minlength=n)
    # open = premier open du bucket
    Hopen = np.zeros(n)
    _, firstpos = np.unique(inv, return_index=True)
    Hopen[inv[firstpos]] = o[firstpos]
    Ho = Hopen
    A = atr14(Hh, Hl, Hc)
    EMA20 = ema(Hc, 20); EMA50 = ema(Hc, 50); EMA200 = ema(Hc, min(200, max(30, n // 4)))
    R = rsi14(Hc)
    ADX, DID = adx14(Hh, Hl, Hc)
    cmean = sma(A, 50)
    ATRR = A / np.maximum(cmean, 1e-12)
    rng = Hh - Hl
    cp = (Hc - Hl) / np.maximum(rng, 1e-12)
    # BB 20,2
    m20 = sma(Hc, 20)
    v20 = sma(Hc * Hc, 20) - m20 * m20
    sd20 = np.sqrt(np.maximum(v20, 0.0))
    bbpos = (Hc - (m20 - 2 * sd20)) / np.maximum(4 * sd20, 1e-12)
    feats = {
        "dE20": (Hc - EMA20) / np.maximum(A, 1e-12),
        "dE50": (Hc - EMA50) / np.maximum(A, 1e-12),
        "dE200": (Hc - EMA200) / np.maximum(A, 1e-12),
        "e50_200": (EMA50 - EMA200) / np.maximum(A, 1e-12),
        "rsi": R, "adx": ADX, "did": DID, "atrr": ATRR, "cp": cp, "bbpos": bbpos,
    }
    out = {}
    # decalage d'une barre HTF : la barre M5 dans le bucket j ne voit que j-1
    for k, a in feats.items():
        arr = np.full(n, np.nan)
        arr[1:] = a[:-1]
        out["%s_%s" % (name, k)] = arr[inv]
    return out


def build_features(t, o, h, l, c, v):
    F = {}
    A = atr14(h, l, c)
    F["atr14"] = A
    As = np.maximum(A, 1e-12)
    rng = h - l
    # --- retours en ATR ---
    for k in (1, 2, 4, 8, 16, 32, 96):
        F["ret%d_atr" % k] = (c - shift(c, k)) / As
    F["ret1_log"] = np.log(c / shift(c, 1))
    # --- bougie ---
    F["rng_atr"] = rng / As
    F["body_atr"] = (c - o) / As
    F["cp"] = (c - l) / np.maximum(rng, 1e-12)
    F["uw"] = (h - np.maximum(o, c)) / np.maximum(rng, 1e-12)
    F["lw"] = (np.minimum(o, c) - l) / np.maximum(rng, 1e-12)
    d = np.diff(c, prepend=c[0])
    sign = np.sign(d)
    streak = np.zeros(len(c)); s = 0
    for i in range(1, len(c)):
        if sign[i] == sign[i - 1] and sign[i] != 0:
            s = s + sign[i]
        else:
            s = sign[i]
        streak[i] = s
    F["streak"] = streak
    # --- position dans le range N barres ---
    for N in (20, 50, 100, 200):
        hh = rolling_max(h, N); ll = rolling_min(l, N)
        F["pos%d" % N] = (c - ll) / np.maximum(hh - ll, 1e-12)
    # --- distances aux plus haut/bas recents (en ATR) ---
    for N in (10, 20, 50, 100, 200):
        hh = rolling_max(h, N); ll = rolling_min(l, N)
        F["dhh%d" % N] = (hh - c) / As          # 0 = au plus haut
        F["dll%d" % N] = (c - ll) / As          # 0 = au plus bas
    # --- breakout vs N barres precedentes (shift 1) ---
    for N in (20, 50):
        hh = shift(rolling_max(h, N), 1); ll = shift(rolling_min(l, N), 1)
        F["bo%d" % N] = (c - hh) / As
        F["bd%d" % N] = (c - ll) / As
    # --- RSI / ADX / MACD / BB ---
    F["rsi14"] = rsi14(c)
    ADX, DID = adx14(h, l, c)
    F["adx14"] = ADX
    F["did"] = DID
    e12 = ema(c, 12); e26 = ema(c, 26)
    macd = e12 - e26
    sig = ema(macd, 9)
    F["macd_atr"] = macd / As
    F["macdh_atr"] = (macd - sig) / As
    m20 = sma(c, 20); v20 = sma(c * c, 20) - m20 * m20
    sd20 = np.sqrt(np.maximum(v20, 0.0))
    F["bbpos"] = (c - (m20 - 2 * sd20)) / np.maximum(4 * sd20, 1e-12)
    F["bbw_atr"] = (4 * sd20) / As
    F["bbw_rel"] = (4 * sd20) / np.maximum(m20, 1e-12)
    # --- ATR ---
    F["atr_ratio50"] = F["atr14"] / np.maximum(sma(A, 50), 1e-12)   # == gCond 0/1
    F["atr_slope10"] = A / np.maximum(shift(A, 10), 1e-12)
    # --- EMA distances ---
    E20 = ema(c, 20); E50 = ema(c, 50); E200 = ema(c, 200)
    F["d_ema20"] = (c - E20) / As
    F["d_ema50"] = (c - E50) / As
    F["d_ema200"] = (c - E200) / As
    F["e20_50"] = (E20 - E50) / As
    F["e50_200"] = (E50 - E200) / As
    F["e200_slope"] = E200 / np.maximum(shift(E200, 50), 1e-12) - 1.0
    # --- volume ---
    F["volr20"] = v / np.maximum(sma(v, 20), 1.0)
    F["volr50"] = v / np.maximum(sma(v, 50), 1.0)
    # --- temps ---
    hour = ((t.astype(np.int64) // 3600) % 24).astype(float)
    dow = (((t.astype(np.int64) // 86400) + 4) % 7).astype(float)   # 1970-01-01 = jeudi
    F["hour"] = hour
    F["dow"] = dow
    F["hod"] = hour + ((t.astype(np.int64) % 3600) / 3600.0)
    F["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    F["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    # --- 6h box: position dans le range des 72 dernieres barres ---
    hh = rolling_max(h, 72); ll = rolling_min(l, 72)
    F["pos72"] = (c - ll) / np.maximum(hh - ll, 1e-12)
    # --- intraday: position dans le range du jour courant (causal) ---
    day = (t.astype(np.int64) // 86400)
    # high/low du jour courant jusqu'a i inclus : boucle rapide par blocs jours
    dh = np.zeros(len(c)); dl = np.zeros(len(c))
    st = 0
    for i in range(1, len(c) + 1):
        if i == len(c) or day[i] != day[st]:
            hh_j = np.maximum.accumulate(h[st:i])
            ll_j = np.minimum.accumulate(l[st:i])
            dh[st:i] = hh_j; dl[st:i] = ll_j
            st = i
    F["day_pos"] = (c - dl) / np.maximum(dh - dl, 1e-12)
    # --- H1 / H4 ---
    F.update(htf_features(t, o, h, l, c, v, 3600, "h1"))
    F.update(htf_features(t, o, h, l, c, v, 14400, "h4"))
    return F


# ---------------- accumulation ----------------
def new_acc(nf, ns):
    # (sym, feat, side, level, horizon, year) -> n, sum, sumsq
    return (np.zeros((ns, nf, 2, NL, NH, NY)),
            np.zeros((ns, nf, 2, NL, NH, NY)),
            np.zeros((ns, nf, 2, NL, NH, NY)))


def main():
    syms = sys.argv[1:] if len(sys.argv) > 1 else SYMS
    t0 = time.time()
    feats_all = None
    acc = None
    thresholds = {}
    names = None
    base_n = np.zeros((NH, NY)); base_s = np.zeros((NH, NY))
    SESS_N = np.zeros((17, NH, NY)); SESS_S = np.zeros((17, NH, NY)); SESS_Q = np.zeros((17, NH, NY))
    HOUR_N = np.zeros((24, NH, NY)); HOUR_S = np.zeros((24, NH, NY)); HOUR_Q = np.zeros((24, NH, NY))
    DOW_N = np.zeros((7, NH, NY)); DOW_S = np.zeros((7, NH, NY)); DOW_Q = np.zeros((7, NH, NY))
    for si, sym in enumerate(syms):
        d = load_sym(sym, YEARS)
        if d is None:
            print("skip %s" % sym); continue
        t, o, h, l, c, v = d
        F = build_features(t, o, h, l, c, v)
        keys = [k for k in F if k != "atr14"]
        if names is None:
            names = keys
            acc = new_acc(len(names), len(syms))
            thresholds = {k: {} for k in names}
        As = np.maximum(F["atr14"], 1e-12)
        # forward R (long) a chaque horizon
        FW = []
        for hz in HORIZONS:
            f = np.full(len(c), np.nan)
            f[:-hz] = (c[hz:] - c[:-hz]) / As[:-hz]
            FW.append(f)
        fw = np.vstack(FW)                                    # (NH, n)
        import datetime
        days = (t.astype(np.int64) // 86400)
        cal = [(datetime.date(y, 1, 1) - datetime.date(1970, 1, 1)).days for y in YEARS]
        cal.append((datetime.date(YEARS[-1] + 1, 1, 1) - datetime.date(1970, 1, 1)).days)
        yidx = np.searchsorted(np.array(cal), days, side="right") - 1
        ok_y = (yidx >= 0) & (yidx < NY)
        yidx = np.where(ok_y, yidx, 0)
        # bars degeneres (marche ferme : h==l==c, ATR=0) -> exclus
        valid = np.isfinite(c) & (F["atr14"] > 1e-5 * c)
        # baseline inconditionnelle par (horizon, annee) pour mesurer l'EXCES
        for hi in range(NH):
            f = fw[hi]
            s2 = valid & np.isfinite(f) & ok_y
            v = f[s2]; ys = yidx[s2]
            base_n[hi] += np.bincount(ys, minlength=NY)
            base_s[hi] += np.bincount(ys, weights=v, minlength=NY)
        # ---- meta : session / heure / dow ----
        hh_i = ((t.astype(np.int64) // 3600) % 24).astype(int)
        dd_i = (((t.astype(np.int64) // 86400) + 4) % 7).astype(int)
        for hi in range(NH):
            f = fw[hi]
            m = valid & np.isfinite(f) & ok_y
            if not m.any():
                continue
            v = f[m]; ys = yidx[m]
            for sid in range(17):
                sel = m & sess_mask(sid, hh_i)
                if not sel.any(): continue
                vv = f[sel]; yy = yidx[sel]
                SESS_N[sid, hi] += np.bincount(yy, minlength=NY)
                SESS_S[sid, hi] += np.bincount(yy, weights=vv, minlength=NY)
                SESS_Q[sid, hi] += np.bincount(yy, weights=vv * vv, minlength=NY)
            for h0 in range(24):
                sel = m & (hh_i == h0)
                if not sel.any(): continue
                vv = f[sel]; yy = yidx[sel]
                HOUR_N[h0, hi] += np.bincount(yy, minlength=NY)
                HOUR_S[h0, hi] += np.bincount(yy, weights=vv, minlength=NY)
                HOUR_Q[h0, hi] += np.bincount(yy, weights=vv * vv, minlength=NY)
            for d0 in range(7):
                sel = m & (dd_i == d0)
                if not sel.any(): continue
                vv = f[sel]; yy = yidx[sel]
                DOW_N[d0, hi] += np.bincount(yy, minlength=NY)
                DOW_S[d0, hi] += np.bincount(yy, weights=vv, minlength=NY)
                DOW_Q[d0, hi] += np.bincount(yy, weights=vv * vv, minlength=NY)
        for fi, k in enumerate(names):
            x = F[k]
            m = np.isfinite(x) & valid
            if m.sum() < 1000:
                continue
            xv = x[m]
            for li, lev in enumerate(LEVELS):
                q = float(np.quantile(xv, lev))
                thresholds[k]["q%.2f" % lev] = q
                if lev <= 0.5:
                    rsel = x < q
                    side = 0
                else:
                    rsel = x > q
                    side = 1
                sel = rsel & m & ok_y
                if not sel.any():
                    continue
                for hi in range(NH):
                    f = fw[hi]
                    s2 = sel & np.isfinite(f)
                    if not s2.any():
                        continue
                    vals = f[s2]; ys = yidx[s2]
                    n = np.bincount(ys, minlength=NY)
                    sm = np.bincount(ys, weights=vals, minlength=NY)
                    sq = np.bincount(ys, weights=vals * vals, minlength=NY)
                    acc[0][si, fi, side, li, hi, :] += n
                    acc[1][si, fi, side, li, hi, :] += sm
                    acc[2][si, fi, side, li, hi, :] += sq
        print("  %s n=%d feats=%d  (%.0fs)" % (sym, len(c), len(names), time.time() - t0),
              flush=True)
        del F, FW, d

    N, S, Q = acc          # (nsym, nf, 2, NL, NH, NY)
    nS = N.shape[0]
    BASE = np.where(base_n > 0, base_s / np.maximum(base_n, 1), 0.0)   # (NH, NY)
    print("\nbaseline non-conditionnelle E[fwdR] par horizon x annee :")
    for hi, hz in enumerate(HORIZONS):
        print("  h=%-4d n=%8d  " % (hz, int(base_n[hi].sum())) +
              " ".join("%d:%+.3f" % (y, BASE[hi, yi]) for yi, y in enumerate(YEARS)))

    def stats(n, s, sq, hi, hz):
        n_ = n.sum()
        if n_ < 50:
            return None
        m = s.sum() / n_
        var = max(sq.sum() / n_ - m * m, 1e-18)
        se = np.sqrt(var / n_)
        t = m / se
        t_adj = t / np.sqrt(float(hz))
        yr_n = n
        yr_m = np.where(yr_n > 0, s / np.maximum(yr_n, 1), 0.0)
        yu = yr_n >= 50
        ex = yr_m - BASE[hi]
        w = np.where(yu, yr_n, 0.0)
        wt = max(w.sum(), 1.0)
        base_w = float((BASE[hi] * w).sum() / wt)
        excess = float((np.where(yu, ex, 0.0) * w).sum() / wt)
        pos = (ex > 0) & yu
        return dict(n=int(n_), mean=float(m), t=float(t), t_adj=float(t_adj),
                    excess=excess, t_ex=float((m - base_w) / se),
                    t_ex_adj=float((m - base_w) / se / np.sqrt(float(hz))),
                    per_year=[round(float(x), 4) for x in ex],
                    pos_years=float(pos.sum() / yu.sum()) if yu.any() else 0.0)

    def pooled(fi, side, li, hi, hz):
        return stats(N[:, fi, side, li, hi].sum(0), S[:, fi, side, li, hi].sum(0),
                     Q[:, fi, side, li, hi].sum(0), hi, hz)

    rows = []
    for fi, k in enumerate(names):
        for hi, hz in enumerate(HORIZONS):
            for li, lev in enumerate(LEVELS):
                side = 0 if lev <= 0.5 else 1
                r = pooled(fi, side, li, hi, hz)
                if r is None:
                    continue
                r.update(feat=k, rule="LONG", side=("low" if side == 0 else "high"),
                         lev=lev, q=thresholds[k]["q%.2f" % lev], hz=hz,
                         fi=fi, sli=[side], sli_idx=li)
                rows.append(r)
            for (lo, hi_l) in PAIRS:
                li_lo = LEVELS.index(lo); li_hi = LEVELS.index(hi_l)
                n = N[:, fi, 0, li_lo, hi].sum(0) + N[:, fi, 1, li_hi, hi].sum(0)
                s_ = S[:, fi, 0, li_lo, hi].sum(0) - S[:, fi, 1, li_hi, hi].sum(0)
                sq = Q[:, fi, 0, li_lo, hi].sum(0) + Q[:, fi, 1, li_hi, hi].sum(0)
                r = stats(n, s_, sq, hi, hz)
                if r is None:
                    continue
                r.update(feat=k, rule="BOTH_MR", side="sym", lev=lo,
                         q=[thresholds[k]["q%.2f" % lo], thresholds[k]["q%.2f" % hi_l]],
                         hz=hz, fi=fi, sli=[0, 1], sli_idx=[li_lo, li_hi])
                rows.append(r)
    rows.sort(key=lambda r: -abs(r["t_adj"]))

    def per_symbol(fi, rule, hi, sli, sli_idx):
        out = {}
        for si, sym in enumerate(syms[:nS]):
            if rule == "LONG":
                side = sli[0]; li = sli_idx
                n = N[si, fi, side, li, hi]; s_ = S[si, fi, side, li, hi]
                sq = Q[si, fi, side, li, hi]
            else:
                li_lo, li_hi = sli_idx
                n = N[si, fi, 0, li_lo, hi] + N[si, fi, 1, li_hi, hi]
                s_ = S[si, fi, 0, li_lo, hi] - S[si, fi, 1, li_hi, hi]
                sq = Q[si, fi, 0, li_lo, hi] + Q[si, fi, 1, li_hi, hi]
            r = stats(n, s_, sq, hi, HORIZONS[hi])
            if r is None:
                out[sym] = None
            else:
                out[sym] = dict(n=r["n"], mean=round(r["mean"], 4),
                                excess=round(r["excess"], 4), t_adj=round(r["t_adj"], 2),
                                pos_years=round(r["pos_years"], 2))
        return out

    json.dump(dict(syms=syms, years=YEARS, horizons=HORIZONS, n_feats=len(names),
                   features=names, thresholds=thresholds, baseline=BASE.tolist(),
                   base_n=base_n.tolist(), rows=rows),
              open(OUT, "w"), indent=1)
    print("\nfeats=%d rows=%d -> %s  (%.0fs)" % (len(names), len(rows), OUT, time.time() - t0))

    def show(title, cond, k=25, dedup=False):
        print("\n=== %s ===" % title)
        print("%-16s %-7s %-4s %-4s %4s %6s %7s %7s %6s %6s %5s  %s" %
              ("feature", "rule", "tail", "lev", "hz", "n", "meanR", "excessR",
               "t_adj", "t_exad", "pos%", "per-year excess"))
        seen = set(); shown = 0
        for r in rows:
            if r["n"] < 300 or not cond(r):
                continue
            if dedup and r["feat"] in seen:
                continue
            seen.add(r["feat"])
            print("%-16s %-7s %-4s %-4.2f %4d %6d %7.4f %+7.4f %6.2f %6.2f %5.0f  %s" % (
                r["feat"], r["rule"], r["side"], r["lev"], r["hz"], r["n"], r["mean"],
                r["excess"], r["t_adj"], r["t_ex_adj"], 100 * r["pos_years"],
                " ".join("%+.3f" % x for x in r["per_year"])))
            shown += 1
            if shown >= k:
                break

    show("TOP 25 GLOBAL par |t_adj| (n>=300)", lambda r: True)
    show("TOP 25 FEATURES DISTINCTES par |t_adj| (1 ligne par feature)",
         lambda r: True, dedup=True)
    show("TOP 25 LONG ONLY (mean>0, t_adj>0)",
         lambda r: r["rule"] == "LONG" and r["mean"] > 0 and r["t_adj"] > 0)
    show("TOP 25 BOTH (MR long-low/short-high, mean>0, t_adj>0)",
         lambda r: r["rule"] == "BOTH_MR" and r["mean"] > 0 and r["t_adj"] > 0)
    for hz in HORIZONS:
        show("TOP 12 a h=%d" % hz, lambda r, hz=hz: r["hz"] == hz, k=12)

    print("\n=== DETAIL PAR SYMBOLE des 25 meilleures (LONG & BOTH, n>=300) ===")
    shown = 0
    for r in rows:
        if r["n"] < 300:
            continue
        ps = per_symbol(r["fi"], r["rule"], HORIZONS.index(r["hz"]), r["sli"], r["sli_idx"])
        r["per_sym"] = ps
        if shown < 25:
            print("%-16s %-7s %-4s %-4.2f h=%3d | " % (r["feat"], r["rule"], r["side"],
                                                       r["lev"], r["hz"]), end="")
            print(" ".join("%s:%+.3f(n=%d,t=%.1f)" % (s[:6], v["excess"], v["n"], v["t_adj"])
                           for s, v in ps.items() if v))
            shown += 1
    json.dump(dict(syms=syms, years=YEARS, horizons=HORIZONS, n_feats=len(names),
                   features=names, thresholds=thresholds, baseline=BASE.tolist(),
                   base_n=base_n.tolist(), rows=rows),
              open(OUT, "w"), indent=1)

    # ---- sessions / heures / dow (LONG, comparaison a la baseline de l'annee) ----
    def meta_table(title, NN, SS, QQ, labels):
        print("\n=== %s ===" % title)
        for hz in HORIZONS:
            hi = HORIZONS.index(hz)
            print(" -- h=%d" % hz)
            for idx in range(NN.shape[0]):
                n = NN[idx, hi]; sm = SS[idx, hi]; sq = QQ[idx, hi]
                r = stats(n, sm, sq, hi, hz)
                if r is None: continue
                print("    %-4s %7d %7.4f %+7.4f %6.2f %6.2f %5.0f  %s" %
                      (labels[idx], r["n"], r["mean"], r["excess"], r["t_adj"],
                       r["t_ex_adj"], 100 * r["pos_years"],
                       " ".join("%+.3f" % x for x in r["per_year"])))

    meta_table("SESSIONS (ids SessionOk 0..16) - LONG", SESS_N, SESS_S, SESS_Q,
               ["S%d" % i for i in range(17)])
    meta_table("HEURES 0..23 - LONG", HOUR_N, HOUR_S, HOUR_Q,
               ["h%02d" % i for i in range(24)])
    meta_table("DOW 0=dim..6=sam - LONG", DOW_N, DOW_S, DOW_Q,
               ["d%d" % i for i in range(7)])
    np.save(os.path.join(REPO, "results", "idxw1_meta.npy"),
            dict(sess=(SESS_N, SESS_S, SESS_Q), hour=(HOUR_N, HOUR_S, HOUR_Q),
                 dow=(DOW_N, DOW_S, DOW_Q), base=BASE, years=YEARS,
                 horizons=HORIZONS), allow_pickle=True)


if __name__ == "__main__":
    main()
