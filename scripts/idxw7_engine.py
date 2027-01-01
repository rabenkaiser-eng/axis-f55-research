#!/usr/bin/env python3
"""idxw7_engine — W7 famille TREND / EXPANSION ATR sur indices M5 (duka_m5, fenetre C 2013-2017).

But : testabilite de la regle  (ATR14/ATR50 H4 > 1+thr/100) ET (regime EMA H4/H1)  en LONG / SHORT,
avec sorties type EA (SL/TP ATR, hold, day-cross, sameDayClose 21h), une seule position a la fois.

Portage fidele de AXIS_V5_OPT_TEMPLATE.mq5 :
  - portes gCond : gAtrS = SMA14 de TR (PAS Wilder), ratio = SMA14 / moyenne50(SMA14)
  - ATR de sortie : iATR (RMA Wilder 14) sur M5, valeur a la barre signal s (= B(hATR,1))
  - entree = open[s+1] (le tick ouvre s+1 apres evaluation du signal a la cloture de s)
  - SL teste avant TP ; gap -> fill a l'open ; TP = tp/sl en R ; hold = InpMaxBars barres
  - crossed (jour calendaire > jour de la barre signal) et sameDayClose (h>=21 & h_signal<21)
    -> sortie a la cloture de la barre
  - sortie a la barre j -> nouveau signal accepte des s >= j
Barres plates (h<=l, filler marche ferme) supprimees (comme W1/W5).
Spread NON modelise (duka_m5 = bid, pas de carnet) -> R brut, voir la note.
"""
import os, glob, json, sys, time
import numpy as np
from scipy.signal import lfilter

ROOT = "C:/EAFarm/duka_m5"
OUTDIR = "C:/EAFarm/repo_agent/results"

SYMS_CORE = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]
SYMS_EXT = ["USA30IDXUSD", "HKGIDXHKD", "JPNIDXJPY", "EUSIDXEUR", "ESPIDXEUR",
            "CHEIDXCHF", "AUSIDXAUD", "GBRIDXGBP"]
SYMS_ALL = SYMS_CORE + SYMS_EXT

SESS = {0: None, 1: (7, 16), 2: (13, 21), 3: (0, 8), 4: (4, 22), 5: (7, 20),
        6: (8, 20), 7: (12, 22), 8: (13, 23), 9: (0, 12), 10: (6, 14),
        11: (14, 20), 12: (8, 18), 13: (0, 9), 14: "16-2", 15: (6, 21), 16: "!=21"}


# --------------------------------------------------------------------------- data
def load_sym(s):
    fs = sorted(glob.glob(f"{ROOT}/{s}/*.csv"))
    ds = []
    for f in fs:
        d = np.loadtxt(f, delimiter=",", skiprows=1, usecols=(0, 1, 2, 3, 4, 5))
        if d.ndim == 1:
            d = d[None, :]
        ds.append(d)
    d = np.vstack(ds)
    d = d[np.argsort(d[:, 0], kind="mergesort")]
    keep = np.ones(len(d), bool)
    keep[1:] = d[1:, 0] != d[:-1, 0]
    d = d[keep]
    keep = d[:, 2] > d[:, 3]          # virer barres plates
    d = d[keep]
    return (d[:, 0].astype(np.int64), d[:, 1], d[:, 2], d[:, 3], d[:, 4], d[:, 5])


# --------------------------------------------------------------------------- indicators
def tr_series(h, l, c):
    tr = np.empty(len(c))
    tr[0] = h[0] - l[0]
    pc = c[:-1]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - pc), np.abs(l[1:] - pc)))
    return tr


def ema(x, p):
    a = 2.0 / (p + 1.0)
    y, _ = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])
    return y


def rma(x, p):
    a = 1.0 / p
    y, _ = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])
    return y


def wavg(x, k):
    x = np.asarray(x, float)
    cs = np.concatenate(([0.0], np.cumsum(x)))
    out = np.full(len(x), np.nan)
    out[k - 1:] = (cs[k:] - cs[:-k]) / k
    return out


def resample(t, o, h, l, c, sec):
    b = t // sec
    first = np.concatenate(([0], np.where(b[1:] != b[:-1])[0] + 1))
    last = np.concatenate((first[1:] - 1, [len(b) - 1]))
    return (b[first] * sec, o[first], np.maximum.reduceat(h, first),
            np.minimum.reduceat(l, first), c[last])


def htf_feats(t, o, h, l, c, sec):
    bu, bo, bh, bl, bc = resample(t, o, h, l, c, sec)
    tr = tr_series(bh, bl, bc)
    a14 = wavg(tr, 14)
    a14[:13] = a14[13] if np.isfinite(a14[13]) else 0.0
    s50 = wavg(a14, 50)
    atrr = a14 / np.maximum(s50, 1e-12)
    return dict(bu=bu, bo=bo, bh=bh, bl=bl, bc=bc, tr=tr, a14=a14, s50=s50, atrr=atrr,
                e20=ema(bc, 20), e50=ema(bc, 50), e200=ema(bc, 200))


def map_htf(bu, t, sec):
    """pour chaque barre signal s=0..n-2 : index de la derniere bucket HTF CLOTUREE
    au moment du tick qui ouvre la barre s+1 (= bucket strictement avant bucket(t[s+1]))."""
    tb = (t[1:].astype(np.int64) // sec) * sec
    j = np.searchsorted(bu, tb, side="left") - 1
    return j


def take(arr, j, fill=np.nan):
    out = np.full(len(j), fill, dtype=arr.dtype)
    ok = j >= 0
    out[ok] = arr[j[ok]]
    return out


def shift1(x, fill=np.nan):
    out = np.full(len(x), fill, dtype=x.dtype)
    out[1:] = x[:-1]
    return out


# --------------------------------------------------------------------------- features
def build_sym(s):
    t, o, h, l, c, v = load_sym(s)
    n = len(t)
    tr = tr_series(h, l, c)
    sma14 = wavg(tr, 14)
    sma14[:13] = np.nan
    atr_w = rma(tr, 14)                       # iATR (Wilder) -> exits
    day = (t // 86400).astype(np.int64)
    hour = ((t // 3600) % 24).astype(np.int64)
    # --- M5 (signal bar s = 0..n-2)
    ns = n - 1
    idx = slice(0, ns)
    d5 = dict(t=t, o=o, h=h, l=l, c=c, v=v, atr_w=atr_w, day=day, hour=hour, n=n, ns=ns)
    d5["sma14"] = sma14[idx]
    s50_5 = wavg(np.nan_to_num(sma14, nan=0.0), 50)
    d5["atrr5"] = np.where(np.arange(n) >= 62, sma14 / np.maximum(s50_5, 1e-12), np.nan)[idx]
    # RSI gRsiS(14) : moyenne simple des hausses / baisses sur 14 diffs finissant a s
    dd_ = np.zeros(n)
    dd_[1:] = np.diff(c)
    up = np.maximum(dd_, 0.0)
    dn = np.maximum(-dd_, 0.0)
    cup = np.concatenate(([0.0], np.cumsum(up)))
    cdn = np.concatenate(([0.0], np.cumsum(dn)))
    up14 = np.full(n, np.nan)
    dn14 = np.full(n, np.nan)
    up14[14:] = cup[15:] - cup[1:-14]
    dn14[14:] = cdn[15:] - cdn[1:-14]
    rsi = 100.0 - 100.0 / (1.0 + up14 / np.maximum(dn14, 1e-12))
    rsi = np.where(dn14 <= 0, 100.0, rsi)
    d5["rsi"] = rsi[idx]
    # pos21 / pos50 (plus haut/bas des 20 / 50 barres precedant s)
    def pos(nb):
        hi = np.full(n, -1e9)
        lo = np.full(n, 1e9)
        for k in range(1, nb + 1):
            hi[k:] = np.maximum(hi[k:], h[:-k])
            lo[k:] = np.minimum(lo[k:], l[:-k])
        return (c - lo) / np.maximum(hi - lo, 1e-12)
    d5["pos21"] = pos(20)[idx]
    d5["pos50"] = pos(50)[idx]
    # EMA M5
    e20 = ema(c, 20)
    e50 = ema(c, 50)
    e200 = ema(c, 200)
    e34 = ema(c, 34)
    m34 = wavg(c, 34)
    v34 = wavg(c * c, 34) - m34 * m34
    s34 = np.sqrt(np.maximum(v34, 1e-12))
    d5.update(e20=e20[idx], e50=e50[idx], e200=e200[idx],
              e34_1=e34[idx], e34_2=shift1(e34)[idx],
              s34_1=s34[idx], s34_2=shift1(s34)[idx],
              c_1=c[idx], c_2=shift1(c)[idx],
              h_1=h[idx], l_1=l[idx], o_1=o[idx])
    # --- H4 / H1 / M30
    for tag, sec in (("H4", 14400), ("H1", 3600), ("M30", 1800)):
        f = htf_feats(t, o, h, l, c, sec)
        j = map_htf(f["bu"], t, sec)
        okj = j >= 62
        vv = np.zeros(ns)
        def g(name, dtype=np.float64, fill=np.nan):
            out = np.full(ns, fill, dtype=dtype)
            ok = okj
            src = f[name]
            out[ok] = src[j[ok]]
            return out
        pre = {"H4": "4", "H1": "1", "M30": "30"}[tag]
        d5["atrr" + pre] = g("atrr")
        d5["c" + pre] = g("bc")
        d5["e20_" + pre] = g("e20")
        d5["e50_" + pre] = g("e50")
        d5["e200_" + pre] = g("e200")
        d5["bh" + pre] = g("bh")
        d5["bl" + pre] = g("bl")
        d5["sma14_" + pre] = g("a14")
        # pos21 sur la TF (bucket)
        bh = f["bh"]; bl = f["bl"]; bc = f["bc"]
        hi = np.full(len(bh), -1e9); lo = np.full(len(bh), 1e9)
        for k in range(1, 21):
            hi[k:] = np.maximum(hi[k:], bh[:-k])
            lo[k:] = np.minimum(lo[k:], bl[:-k])
        p21 = (bc - lo) / np.maximum(hi - lo, 1e-12)
        p50h = np.full(len(bh), -1e9); p50l = np.full(len(bh), 1e9)
        for k in range(1, 51):
            p50h[k:] = np.maximum(p50h[k:], bh[:-k])
            p50l[k:] = np.minimum(p50l[k:], bl[:-k])
        p50 = (bc - p50l) / np.maximum(p50h - p50l, 1e-12)
        out = np.full(ns, np.nan)
        out[okj] = p21[j[okj]]
        d5["pos21_" + pre] = out
        out = np.full(ns, np.nan)
        out[okj] = p50[j[okj]]
        d5["pos50_" + pre] = out
    # --- filtre de tradabilite : ATR effondre (barres filler volume=0 de vacances,
    #     ex. DEU 2013-12-27 atr=0.005 pt -> +7052 R artificiel) -> pas d'entree
    csa = np.concatenate(([0.0], np.cumsum(atr_w)))
    ma = np.full(n, np.nan)
    ma[287:] = (csa[288:] - csa[:-288]) / 288.0
    trad = (atr_w >= 0.2 * ma) & (atr_w > 0)
    trad[:288] = False
    d5["tradeable"] = trad[idx]
    # --- saisons / heures (barre signal)
    d5["hour_s"] = hour[idx]
    d5["day_s"] = day[idx]
    return d5


# --------------------------------------------------------------------------- conditions
def cond_generic(d, idc, tf, thr, off=0.5):
    """gCond(id) sur la TF donnee (vecteurs alignes sur la barre signal s).
    tf in {'M5','M30','H4','H1'} ; seuls les ids utilises par W7 sont portes."""
    ns = d["ns"]
    sfx = {"M5": "5", "M30": "30", "H4": "4", "H1": "1"}[tf]
    if idc == 0:
        return d["atrr" + sfx] > (1.0 + thr / 100.0)
    if idc == 1:
        return d["atrr" + sfx] < (1.0 - thr / 100.0)
    if idc in (4, 5, 38, 39):
        if tf != "M5":
            return np.zeros(ns, bool)
        if idc == 4: return d["rsi"] < 35.0
        if idc == 5: return d["rsi"] > 65.0
        if idc == 38: return d["rsi"] < 30.0
        return d["rsi"] > 70.0
    if idc in (8, 9):
        if tf == "M5": p = d["pos21"]
        else: p = d["pos21_" + sfx]
        return (p < 0.25) if idc == 8 else (p > 0.75)
    if idc in (66, 67):
        if tf == "M5": p = d["pos50"]
        else: p = d["pos50_" + sfx]
        return (p < 0.10) if idc == 66 else (p > 0.90)
    if idc in (64, 65):
        if tf == "M5":
            rng = d["h_1"] - d["l_1"]; at = d["sma14"]
        else:
            rng = d["bh" + sfx] - d["bl" + sfx]; at = d["sma14_" + sfx]
        if idc == 64: return rng > (1.0 + thr / 100.0) * at
        return rng < (1.0 - thr / 100.0) * at
    if idc in (12, 13, 14, 15):
        if tf != "M5":
            return np.zeros(ns, bool)
        e20, e50, e200 = d["e20"], d["e50"], d["e200"]
        c1, l1, h1 = d["c_1"], d["l_1"], d["h_1"]
        if idc == 12: return (e50 > e200) & (l1 <= e20) & (c1 > e20)
        if idc == 13: return (e50 < e200) & (h1 >= e20) & (c1 < e20)
        if idc == 14: return (e50 > e200) & (l1 <= e50) & (c1 > e50)
        return (e50 < e200) & (h1 >= e50) & (c1 < e50)
    if idc in (54, 55):
        if tf != "M5":
            return np.zeros(ns, bool)
        c1, c2 = d["c_1"], d["c_2"]
        lo1 = d["e34_1"] - 2.0 * d["s34_1"]; hi1 = d["e34_1"] + 2.0 * d["s34_1"]
        lo2 = d["e34_2"] - 2.0 * d["s34_2"]; hi2 = d["e34_2"] + 2.0 * d["s34_2"]
        if idc == 54: return (c2 < lo2) & (c1 > lo1)
        return (c2 > hi2) & (c1 < hi1)
    if idc in (10, 11):
        if tf == "M5":
            at = d["sma14"]; cl = d["c_1"]; e2 = d["e200"]
        else:
            at = d["sma14_" + sfx]; cl = d["c" + sfx]; e2 = d["e200_" + sfx]
        v = (cl - e2) / at
        return (v < -1.0) if idc == 10 else (v > 1.0)
    if idc in (26, 27):
        if tf != "M5":
            return np.zeros(ns, bool)
        b = d["c_1"] - d["o_1"]; at = d["sma14"]
        return (b > 1.5 * at) if idc == 26 else (b < -1.5 * at)
    if idc in (40, 41):
        if tf != "M5":
            return np.zeros(ns, bool)
        c1 = d["c_1"]; c4 = np.concatenate([np.full(4, c1[0]), c1[:-4]])
        o1 = d["o_1"]
        if idc == 40: return (c1 > c4) & (c1 > o1)
        return (c1 < c4) & (c1 < o1)
    return np.zeros(ns, bool)


def regime_mask(d, reg):
    """retourne (ok_long, ok_short) pour le code InpTrend de F59."""
    ns = d["ns"]
    one = np.ones(ns, bool); zero = np.zeros(ns, bool)
    c4 = d["c4"]; e4_50 = d["e50_4"]; e4_200 = d["e200_4"]
    c1 = d["c1"]; e1_50 = d["e50_1"]; e1_200 = d["e200_1"]
    if reg == 0:
        return one, one
    if reg == 1:   # close > EMA200 M5 (gate global du template)
        c5 = d["c_1"]; e5 = d["e200"]
        return c5 > e5, c5 < e5
    if reg == 2:
        return c4 > e4_200, c4 < e4_200
    if reg == 3:
        return e4_50 > e4_200, e4_50 < e4_200
    if reg == 4:
        return c1 > e1_200, c1 < e1_200
    if reg == 5:
        return e1_50 > e1_200, e1_50 < e1_200
    if reg == 6:
        return (c4 > e4_200) & (e4_50 > e4_200), (c4 < e4_200) & (e4_50 < e4_200)
    if reg == 7:
        return (c4 > e4_200) & (c1 > e1_200), (c4 < e4_200) & (c1 < e1_200)
    if reg == 8:   # ADX H4 > 25 -> non porte en python (pas de handle) : traite comme 0
        return one, one
    return one, one


def session_mask(d, sess):
    if sess == 0:
        return np.ones(d["ns"], bool)
    hh = d["hour_s"]
    cfg = SESS.get(sess, None)
    if cfg is None: return np.ones(d["ns"], bool)
    if cfg == "16-2": return (hh >= 16) | (hh < 2)
    if cfg == "!=21": return hh != 21
    a, b = cfg
    return (hh >= a) & (hh < b)


def build_signal(d, cfg):
    thr = cfg["thr"]; reg = cfg.get("reg", 0); dirn = cfg.get("dir", 1)
    trig = cfg.get("trig", 0); trig2 = cfg.get("trig2", 25); g30 = cfg.get("g30", 0)
    sess = cfg.get("sess", 0)
    ns = d["ns"]
    if thr <= -100:
        atrgate = np.ones(ns, bool)
    else:
        atrgate = np.isfinite(d["atrr4"]) & (d["atrr4"] > 1.0 + thr / 100.0)
    okL, okS = regime_mask(d, reg)
    gate = atrgate & session_mask(d, sess) & d["tradeable"]
    if trig > 0:
        gate = gate & cond_generic(d, trig, "M5", trig2, 0.5)
    if g30 > 0:
        gate = gate & cond_generic(d, g30, "M30", trig2, 0.5)
    if dirn == 1:
        return gate & okL
    elif dirn == 2:
        return gate & okS
    else:
        return gate & (okL | okS)


# --------------------------------------------------------------------------- simulator
def simulate(d, sig, sl_mult, tp_mult, hold, side=1):
    """Retourne (rr, s_idx, x_idx) ; une position a la fois, portage StepVirtuals.
    side=+1 long / -1 short."""
    t = d["t"]; o = d["o"]; h = d["h"]; l = d["l"]; c = d["c"]
    atr = d["atr_w"]; day = d["day"]; hour = d["hour"]
    n = d["n"]
    idx = np.nonzero(sig)[0]
    m = len(idx)
    out_rr = []; out_s = []; out_x = []
    next_free = 0
    while True:
        q = np.searchsorted(idx, next_free, side="left")
        if q >= m:
            break
        s = int(idx[q])
        j1 = s + 1
        if j1 >= n:
            break
        entry = o[j1]
        a = atr[s]
        if not (a > 0) or entry <= 0:
            next_free = j1
            continue
        slD = sl_mult * a
        tpD = tp_mult * a
        j2 = min(s + hold, n - 1)        # derniere barre testee (vBar = hold)
        kk_sl = kk_tp = kk_sess = -1
        seg_l = l[j1:j2 + 1]
        hs = h[j1:j2 + 1]
        if side > 0:
            slp = entry - slD
            tpp = entry + tpD
            msl = seg_l <= slp
            mtp = hs >= tpp
        else:
            slp = entry + slD
            tpp = entry - tpD
            msl = hs >= slp
            mtp = seg_l <= tpp
        if msl.any():
            kk_sl = int(np.argmax(msl)) + 1
        if mtp.any():
            kk_tp = int(np.argmax(mtp)) + 1
        # session (crossed / sameDayClose)
        ds = day[s]; hs_ = hour[s]
        days = day[j1:j2 + 1]
        hrs = hour[j1:j2 + 1]
        msess = (days > ds) | ((days == ds) & (hrs >= 21) & (hs_ < 21))
        if msess.any():
            kk_sess = int(np.argmax(msess)) + 1
        kk_hold = j2 - s
        # candidats (offset k >= 1)
        cands = []
        if kk_sl > 0: cands.append((kk_sl, 0))
        if kk_tp > 0: cands.append((kk_tp, 1))
        if kk_sess > 0: cands.append((kk_sess, 2))
        cands.append((kk_hold, 3))
        kmin = min(c[0] for c in cands)
        # priorite : SL avant TP avant sess/hold
        kinds = [kd for (k, kd) in cands if k == kmin]
        kind = min(kinds)
        jx = s + kmin
        if kind == 0:
            if side > 0:
                fl = min(slp, o[jx])
                rr = (fl - entry) / slD
            else:
                fl = max(slp, o[jx])
                rr = (entry - fl) / slD
        elif kind == 1:
            rr = tp_mult / sl_mult
        else:
            rr = side * (c[jx] - entry) / slD
        out_rr.append(rr); out_s.append(s); out_x.append(jx)
        next_free = jx                      # signal a la barre jx accepte (meme tick)
    return (np.array(out_rr, dtype=np.float64), np.array(out_s, dtype=np.int64),
            np.array(out_x, dtype=np.int64))


def _trail_cand(t, side, entry, slD, mfe):
    """UpdateTrail du template (ids 1..15 seulement : ne dependent que de entry/slD/mfe)."""
    if t <= 0: return None
    if 1 <= t <= 12:
        ai = (t - 1) // 4; gi = (t - 1) % 4
        A = (1.0, 0.5, 1.5)[ai]; G = (0.25, 0.5, 0.75, 1.0)[gi]
        if mfe >= A: return entry + side * (mfe - G) * slD
        return None
    if 13 <= t <= 15:
        A = {13: 0.5, 14: 1.0, 15: 1.5}[t]
        if mfe >= A: return entry
        return None
    return None


def simulate_trail(d, sig, sl_mult, tp_mult, hold, side=1, trail=0):
    """Version lente (boucle bar a bar) pour tester les trails EA ids 1..15."""
    t = d["t"]; o = d["o"]; h = d["h"]; l = d["l"]; c = d["c"]
    atr = d["atr_w"]; day = d["day"]; hour = d["hour"]
    n = d["n"]
    idx = np.nonzero(sig)[0]
    m = len(idx)
    out_rr = []; out_s = []; out_x = []
    next_free = 0
    while True:
        q = np.searchsorted(idx, next_free, side="left")
        if q >= m: break
        s = int(idx[q]); j1 = s + 1
        if j1 >= n: break
        entry = float(o[j1]); a = float(atr[s])
        if not (a > 0) or entry <= 0:
            next_free = j1; continue
        slD = sl_mult * a; tpD = tp_mult * a
        slp = entry - side * slD
        tpp = entry + side * tpD
        ds = day[s]; hs_ = hour[s]
        j2 = min(s + hold, n - 1)
        mfe = 0.0
        rr = None; jx = j2
        for j in range(j1, j2 + 1):
            hv = h[j]; lv = l[j]; ov = o[j]; cv = c[j]
            # SL / TP avec le SL courant (trail applique a la barre precedente)
            hit_sl = (lv <= slp) if side > 0 else (hv >= slp)
            hit_tp = (hv >= tpp) if side > 0 else (lv <= tpp)
            if hit_sl:
                fl = min(slp, ov) if side > 0 else max(slp, ov)
                rr = side * (fl - entry) / slD; jx = j; break
            if hit_tp:
                rr = tp_mult / sl_mult; jx = j; break
            if day[j] > ds or (day[j] == ds and hour[j] >= 21 and hs_ < 21) or j == j2:
                rr = side * (cv - entry) / slD; jx = j; break
            # MFE puis update trail (pour la barre suivante)
            fav = (hv - entry) if side > 0 else (entry - lv)
            if fav / slD > mfe: mfe = fav / slD
            cand = _trail_cand(trail, side, entry, slD, mfe)
            if cand is not None:
                if side > 0:
                    if cand > slp: slp = cand
                else:
                    if cand < slp: slp = cand
        if rr is None:
            rr = side * (c[jx] - entry) / slD
        out_rr.append(rr); out_s.append(s); out_x.append(jx)
        next_free = jx
    return (np.array(out_rr, dtype=np.float64), np.array(out_s, dtype=np.int64),
            np.array(out_x, dtype=np.int64))


# --------------------------------------------------------------------------- stats
def year_of_epoch(ts):
    return (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)


def stats_from(rr, years, t=None, s=None, x=None):
    n = len(rr)
    if n == 0:
        return dict(n=0, R=0.0, mean=0.0, t=0.0, dd=0.0, rdd=0.0, years={})
    tot = float(rr.sum()); mean = tot / n
    sd = float(rr.std(ddof=1)) if n > 1 else 0.0
    tstat = (mean / (sd / np.sqrt(n))) if sd > 0 else 0.0
    eq = np.cumsum(rr)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    dd = float(np.max(peak - eq)); dd = max(dd, 0.0)
    yrs = {}
    for y in (2012, 2013, 2014, 2015, 2016, 2017):
        m = years == y
        if m.sum() > 0:
            yrs[str(y)] = dict(n=int(m.sum()), R=round(float(rr[m].sum()), 3),
                               mean=round(float(rr[m].mean()), 4))
    return dict(n=int(n), R=round(tot, 3), mean=round(mean, 4), t=round(tstat, 3),
                dd=round(dd, 3), rdd=round(tot / dd, 3) if dd > 1e-9 else 0.0, years=yrs)


def eval_cfg(d, cfg, cache={}):
    sig = build_signal(d, cfg)
    side = -1 if cfg.get("dir", 1) == 2 else 1
    rr, s, x = simulate(d, sig, cfg["sl"], cfg["tp"], cfg["hold"], side)
    yrs = year_of_epoch(d["t"][s]) if len(s) else np.array([])
    st = stats_from(rr, yrs)
    st["cfg"] = cfg
    return st, rr, s, x


def run_grid(syms, cfgs, tag="", verbose=True):
    res = {}
    t0 = time.time()
    for si, sym in enumerate(syms):
        d = build_sym(sym)
        if verbose:
            print(f"[{tag}] {sym}: n={d['n']} bars (load+feat {time.time()-t0:.1f}s)", flush=True)
        for cfg in cfgs:
            key = cfg_key(cfg)
            st, rr, s, x = eval_cfg(d, cfg)
            st["n"] = int(st["n"])
            st["years"] = st["years"]
            res.setdefault(key, {"cfg": cfg, "per_sym": {}})
            res[key]["per_sym"][sym] = dict(n=st["n"], R=st["R"], mean=st["mean"], t=st["t"], years=st["years"],
                                            dd=st["dd"], rdd=st["rdd"])
            # portefeuille : garder (rr, entry time, exit time) pour fusion
            res[key]["_tr"][sym] = (rr, d["t"][s] if len(s) else np.array([]),
                                     d["t"][x] if len(x) else np.array([]))
        if verbose:
            print(f"[{tag}] {sym} done ({time.time()-t0:.1f}s)", flush=True)
        del d
    return res


def cfg_key(cfg):
    return (f"T{cfg['thr']}_R{cfg.get('reg',0)}_D{cfg.get('dir',1)}"
            f"_L{cfg.get('trig',0)}_l{cfg.get('g30',0)}_t{cfg.get('trig2',25)}"
            f"_S{cfg.get('sess',0)}_P{cfg.get('sl',2.0)}_Q{cfg.get('tp',8.0)}_H{cfg.get('hold',96)}")


def portfolio_stats(trmap):
    """fusionne les trades de tous les symboles par temps d'entree, calcule
    R total, dd (courbe en R ordonnee par entree), t, n, par annee."""
    rows = []
    for sym, (rr, ts, tx) in trmap.items():
        for k in range(len(rr)):
            rows.append((int(ts[k]), float(rr[k]), int(tx[k])))
    if not rows:
        return dict(n=0, R=0.0, mean=0.0, t=0.0, dd=0.0, rdd=0.0, years={}, nsym=0)
    rows.sort(key=lambda z: (z[0], z[1]))
    ts = np.array([r[0] for r in rows], dtype=np.int64)
    rr = np.array([r[1] for r in rows])
    yrs = year_of_epoch(ts)
    st = stats_from(rr, yrs)
    st["nsym"] = len(trmap)
    return st


if __name__ == "__main__":
    # test de vitesse / sanity sur 1 symbole
    d = build_sym("USA500IDXUSD")
    print("bars", d["n"], "signal bars", d["ns"])
    for cfg in [dict(thr=10, reg=3, dir=1, sl=2.0, tp=8.0, hold=96),
                dict(thr=10, reg=3, dir=2, sl=2.0, tp=8.0, hold=96),
                dict(thr=-100, reg=0, dir=1, sl=2.0, tp=8.0, hold=96),
                dict(thr=-100, reg=0, dir=2, sl=2.0, tp=8.0, hold=96)]:
        t0 = time.time()
        st, rr, s, x = eval_cfg(d, cfg)
        print(cfg_key(cfg), st, f"({time.time()-t0:.2f}s)")
