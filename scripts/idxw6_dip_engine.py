#!/usr/bin/env python3
"""idxw6_dip_engine — W6 famille DIP (mean-reversion LONG 1h) sur indices M5 2013-2017.

Moteur numpy pur (1 process). Replique la logique d'entree de la future famille 58
(InpFam==58) et la logique de sortie du template AXIS_V5_OPT_TEMPLATE.mq5
(StepVirtuals : SL/TP ATR, hold max, crossed, sameDayClose, trail optionnel).

Regle DIP (variantes 1..8, identiques au code MQL5 de AXIS_V5_W6_DIP.mq5) :
  b_ema : c1 < EMA20_M5 et c1 < EMA50_M5 et c1 < EMA200_M5
  b_rsi : RSI14_M5 (gRsiS, moyenne simple) < InpThr
  b_cp  : (c1-l1)/(h1-l1) < 0.35
  b_lw  : (min(o1,c1)-l1)/(h1-l1) > 0.15
  b_bb  : 4*std20(close)/close*10000 < InpThr2 (bp)
  b_hh  : c1 < max(high, 100 barres avant)   (=dhh100 > 0)
  b_h4  : c1 < EMA200_H4 (derniere barre H4 cloturee)
  b_h1  : c1 < EMA200_H1 (derniere barre H1 cloturee)
  variante 1 = b_ema & b_rsi
  variante 2 = + b_cp
  variante 3 = + b_cp & b_lw
  variante 4 = + b_cp & b_lw & b_bb
  variante 5 = b_ema & b_rsi & b_bb & b_hh
  variante 6 = b_ema & b_rsi & b_bb & b_h4
  variante 7 = b_ema & b_rsi & b_cp & b_lw & b_bb & b_hh & b_h4
  variante 8 = score >= 5 / 8 des b_*
"""
import os, sys, time, json
from collections import deque
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

BASE = r"C:/EAFarm"
OUT = os.path.join(BASE, "repo_agent", "results", "idxw6_dip.json")
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]


# ------------------------------------------------------------------ data
def load_sym(sym):
    ddir = os.path.join(BASE, "duka_m5", sym)
    parts = []
    for fn in sorted(os.listdir(ddir)):
        if not fn.endswith(".csv"):
            continue
        p = os.path.join(ddir, fn)
        a = np.loadtxt(p, delimiter=",", skiprows=1, usecols=(0, 1, 2, 3, 4), dtype=np.float64)
        if a.ndim == 1:
            a = a.reshape(1, -1)
        parts.append(a)
    arr = np.concatenate(parts, axis=0)
    arr = arr[np.argsort(arr[:, 0], kind="mergesort")]
    keep = np.ones(len(arr), dtype=bool)
    keep[1:] = arr[1:, 0] != arr[:-1, 0]
    arr = arr[keep]
    # barres plates (marche ferme) supprimees comme W1 : evite ATR=0
    keep = (arr[:, 2] - arr[:, 3]) > 0
    arr = arr[keep]
    return arr  # t,o,h,l,c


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
    return uniq.astype(np.int64) * secs, bo, bh, bl_, bc


def map_htf(t, uniq_starts, val, secs):
    """valeur HTF (derniere barre HTF cloturee) pour chaque barre M5 i (entree a i+1)."""
    n = len(t)
    out = np.full(n, np.nan)
    if n < 2:
        return out
    b_next = (t[1:].astype(np.int64) // secs) * secs
    j = np.searchsorted(uniq_starts, b_next, side="left") - 1
    ok = j >= 0
    out[:-1][ok] = val[j[ok]]
    out[-1] = out[-2]
    return out


def rolling_max_prev(x, w):
    """max des w valeurs precedentes (i-w..i-1)."""
    n = len(x)
    out = np.full(n, np.nan)
    dq = deque()
    for i in range(n):
        if i - 1 >= 0:
            val = x[i - 1]
            while dq and dq[-1][1] <= val:
                dq.pop()
            dq.append((i - 1, val))
        while dq and dq[0][0] < i - w:
            dq.popleft()
        if dq:
            out[i] = dq[0][1]
    return out


def rsi_sma(c, p=14):
    n = len(c)
    d = np.zeros(n)
    d[1:] = c[1:] - c[:-1]
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    su = rolling_mean(up, p)
    sd = rolling_mean(dn, p)
    rsi = 100.0 - 100.0 / (1.0 + su / np.maximum(sd, 1e-12))
    rsi = np.where(sd <= 0, 100.0, rsi)
    return rsi


def build_features(sym):
    arr = load_sym(sym)
    t, o, h, l, c = arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 3], arr[:, 4]
    n = len(t)
    tr = tr_series(h, l, c)
    atr_w = rma(tr, 14)
    atr_s = rolling_mean(tr, 14)
    e20 = ema(c, 20)
    e50 = ema(c, 50)
    e200 = ema(c, 200)
    rsi = rsi_sma(c, 14)
    # bb width bp : 4*sd20/close*10000
    cs = np.concatenate(([0.0], np.cumsum(c)))
    cs2 = np.concatenate(([0.0], np.cumsum(c * c)))
    m20 = np.full(n, np.nan)
    v20 = np.full(n, np.nan)
    m20[19:] = (cs[20:] - cs[:-20]) / 20.0
    v20[19:] = (cs2[20:] - cs2[:-20]) / 20.0 - m20[19:] ** 2
    sd20 = np.sqrt(np.maximum(v20, 0.0))
    bbw_bp = 4.0 * sd20 / np.maximum(c, 1e-12) * 10000.0
    rng = h - l
    cp = (c - l) / rng
    lw = (np.minimum(o, c) - l) / rng
    hh100 = rolling_max_prev(h, 100)
    dhh = (hh100 - c) / np.where(atr_s > 0, atr_s, 1e-12)
    # HTF EMA200 / EMA50
    u1, _, _, _, bc1 = resample(t, o, h, l, c, 3600)
    u4, _, _, _, bc4 = resample(t, o, h, l, c, 14400)
    e200_h1 = map_htf(t, u1, ema(bc1, 200), 3600)
    e200_h4 = map_htf(t, u4, ema(bc4, 200), 14400)
    e50_h4 = map_htf(t, u4, ema(bc4, 50), 14400)
    hour = ((t.astype(np.int64) % 86400) // 3600).astype(np.int32)
    year = (t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970).astype(np.int32)
    # validite : warmup indicateurs
    valid = np.zeros(n, dtype=bool)
    valid[210:] = True
    valid &= np.isfinite(atr_w) & np.isfinite(atr_s) & (atr_w > 0) & (atr_s > 0)
    valid &= np.isfinite(bbw_bp) & np.isfinite(e200_h4) & np.isfinite(e200_h1)
    return dict(t=t, o=o, h=h, l=l, c=c, n=n, tr=tr, atr_w=atr_w, atr_s=atr_s,
                e20=e20, e50=e50, e200=e200, rsi=rsi, bbw_bp=bbw_bp, cp=cp, lw=lw,
                hh100=hh100, dhh=dhh, e200_h1=e200_h1, e200_h4=e200_h4, e50_h4=e50_h4,
                hour=hour, year=year, valid=valid)


def session_mask(hour, sess):
    h = hour
    if sess == 0:
        return np.ones(len(h), dtype=bool)
    if sess == 14:
        return (h >= 16) | (h < 2)
    if sess == 3:
        return (h >= 0) & (h < 8)
    if sess == 16:
        return h != 21
    if sess == 1:
        return (h >= 7) & (h < 16)
    if sess == 2:
        return (h >= 13) & (h < 21)
    return np.ones(len(h), dtype=bool)


def dip_conditions(F, rsi_thr, bbw_thr):
    c = F["c"]
    b_ema = (c < F["e20"]) & (c < F["e50"]) & (c < F["e200"])
    b_rsi = F["rsi"] < rsi_thr
    b_cp = F["cp"] < 0.35
    b_lw = F["lw"] > 0.15
    b_bb = F["bbw_bp"] < bbw_thr
    b_hh = F["dhh"] > 0.0
    b_h4 = c < F["e200_h4"]
    b_h1 = c < F["e200_h1"]
    return dict(ema=b_ema, rsi=b_rsi, cp=b_cp, lw=b_lw, bb=b_bb, hh=b_hh,
                h4=b_h4, h1=b_h1)


def variant_mask(B, v):
    if v == 1:
        return B["ema"] & B["rsi"]
    if v == 2:
        return B["ema"] & B["rsi"] & B["cp"]
    if v == 3:
        return B["ema"] & B["rsi"] & B["cp"] & B["lw"]
    if v == 4:
        return B["ema"] & B["rsi"] & B["cp"] & B["lw"] & B["bb"]
    if v == 5:
        return B["ema"] & B["rsi"] & B["bb"] & B["hh"]
    if v == 6:
        return B["ema"] & B["rsi"] & B["bb"] & B["h4"]
    if v == 7:
        return B["ema"] & B["rsi"] & B["cp"] & B["lw"] & B["bb"] & B["hh"] & B["h4"]
    # 8 = score >= 5/8
    sc = (B["ema"].astype(np.int8) + B["rsi"].astype(np.int8) + B["cp"].astype(np.int8)
          + B["lw"].astype(np.int8) + B["bb"].astype(np.int8) + B["hh"].astype(np.int8)
          + B["h4"].astype(np.int8) + B["h1"].astype(np.int8))
    return sc >= 5


# ------------------------------------------------------------------ paths
def build_paths(F, ev, maxk=96):
    t, o, h, l, c = F["t"], F["o"], F["h"], F["l"], F["c"]
    n = len(t)
    atr = np.where(np.isnan(F["atr_w"]), 0.0, F["atr_w"])
    m = len(ev)
    k_idx = np.arange(1, maxk + 1)[None, :]
    j = ev[:, None] + k_idx
    end = np.minimum(j, n - 1)
    P = dict(ev=ev, end=j >= n)
    P["j"] = j
    P["o"] = o[end]
    P["h"] = h[end]
    P["l"] = l[end]
    P["c"] = c[end]
    P["atr"] = atr[end]
    P["entry"] = o[np.minimum(ev + 1, n - 1)]
    P["entry_atr"] = atr[ev]
    tj = t[end]
    ts = t[ev][:, None]
    dayk = lambda x: (x.astype(np.int64) // 86400)
    hj = ((tj.astype(np.int64) % 86400) // 3600)
    hs = ((ts.astype(np.int64) % 86400) // 3600)
    P["crossed"] = dayk(tj) > dayk(ts)
    P["sameday"] = (dayk(tj) == dayk(ts)) & (hj >= 21) & (hs < 21)
    P["years"] = (t[ev].astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970).astype(np.int32)
    P["ev_year"] = P["years"]
    return P


def sim(P_sub, sl_mult, tp_mult, hold, trail=0):
    ev = P_sub["ev"]
    m = len(ev)
    if m == 0:
        return np.zeros(0), np.zeros(0, dtype=np.int64)
    entry = P_sub["entry"]
    entry_atr = P_sub["entry_atr"]
    slD = sl_mult * entry_atr
    tp_abs = tp_mult * entry_atr
    sl_price = entry - slD
    mfe = np.zeros(m)
    done = np.zeros(m, dtype=bool)
    rr = np.zeros(m)
    exit_j = np.full(m, -1, dtype=np.int64)
    maxk = P_sub["o"].shape[1]
    O, H, L, C = P_sub["o"], P_sub["h"], P_sub["l"], P_sub["c"]
    CR, SD, END = P_sub["crossed"], P_sub["sameday"], P_sub["end"]
    for k in range(maxk):
        idx = np.nonzero(~done)[0]
        if len(idx) == 0:
            break
        h = H[idx, k]; l = L[idx, k]; c = C[idx, k]; o = O[idx, k]
        e = entry[idx]; sdv = slD[idx]
        safe = np.where(sdv > 0, sdv, 1e-12)
        fav = (h - e) / safe
        mfe[idx] = np.maximum(mfe[idx], fav)
        sl = sl_price[idx]
        hit_sl = l <= sl
        hit_tp = (~hit_sl) & (h >= e + tp_abs[idx])
        bars = k + 1
        hit_hold = (bars >= hold) | CR[idx, k] | SD[idx, k] | END[idx, k]
        ex_sl = idx[hit_sl]
        if len(ex_sl):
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
            go = rest[hh]
            if len(go):
                rr[go] = (C[go, k] - entry[go]) / slD[go]
                done[go] = True
                exit_j[go] = ev[go] + k + 1
            keep = rest[~hh]
            if len(keep) and trail > 0:
                cand = entry[keep] + (mfe[keep] - float(trail)) * slD[keep]
                sl_price[keep] = np.maximum(sl_price[keep], cand)
    if (~done).any():
        i = np.nonzero(~done)[0]
        rr[i] = (C[i, maxk - 1] - entry[i]) / slD[i]
        exit_j[i] = ev[i] + maxk
    return rr, exit_j


def sequential(ev, exit_j):
    m = len(ev)
    keep = []
    i = 0
    while i < m:
        keep.append(i)
        na = exit_j[i]
        j = int(np.searchsorted(ev, na, side="left"))
        i = max(i + 1, j)
    return np.array(keep, dtype=np.int64)


def stats(rr, idx, years=None, year_lo=2013, year_hi=2017):
    if len(idx) == 0:
        return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, pos=0)
    r = rr[idx]
    if years is not None and len(years) == len(rr):
        yy = years[idx]
        ok = (yy >= year_lo) & (yy <= year_hi)
        r = r[ok]
        if len(r) == 0:
            return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, pos=0)
    eq = np.cumsum(r)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    dd = float(np.max(peak - eq))
    n = len(r)
    tot = float(r.sum())
    mean = tot / n
    sd = float(r.std(ddof=1)) if n > 1 else 0.0
    tstat = mean / (sd / np.sqrt(n)) if sd > 0 else 0.0
    return dict(n=n, R=round(tot, 4), mean=round(mean, 4), dd=round(dd, 4),
                rdd=round(tot / dd, 3) if dd > 0 else (99.0 if tot > 0 else 0.0),
                t=round(tstat, 3), pos=int((r > 0).sum()))


def per_year(rr, idx, years):
    out = {}
    for y in range(2013, 2018):
        yy = years[idx]
        sel = idx[yy == y]
        r = rr[sel]
        out[str(y)] = dict(n=int(len(r)), R=round(float(r.sum()), 3),
                           mean=round(float(r.mean()), 4) if len(r) else 0.0)
    return out


def main():
    t0 = time.time()
    print("loading...", flush=True)
    FE = {}
    for sym in SYMS:
        FE[sym] = build_features(sym)
        F = FE[sym]
        yy = F["year"]
        print("  %-13s bars=%d  valid2013-17=%d  t=%.1fs" % (
            sym, F["n"], int((F["valid"] & (yy >= 2013) & (yy <= 2017)).sum()), time.time() - t0), flush=True)

    # ------------------------------------------------ stage 1 : forward stats (screen)
    print("stage1 forward stats...", flush=True)
    idx_syms = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR"]
    rsis = [35, 40, 45, 50]
    bbws = [12, 15, 18, 22]
    s1 = []
    for v in range(1, 9):
        for rt in rsis:
            for bt in (bbws if v >= 4 else [15]):
                cnt = 0
                fwd = []
                per = {}
                for sym in idx_syms:
                    F = FE[sym]
                    B = dip_conditions(F, rt, bt)
                    m = variant_mask(B, v) & F["valid"] & session_mask(F["hour"], 0)
                    ev = np.nonzero(m)[0]
                    ev = ev[ev + 1 < F["n"]]
                    # h=12 forward R en unites ATR
                    sel = ev[ev + 12 < F["n"]]
                    rr12 = (F["c"][sel + 12] - F["o"][sel + 1]) / F["atr_w"][sel]
                    yrs = F["year"][sel]
                    ok = (yrs >= 2013) & (yrs <= 2017)
                    cnt += int(ok.sum())
                    fwd.append(rr12[ok])
                    per[sym] = int(ok.sum())
                fwd = np.concatenate(fwd) if fwd else np.zeros(0)
                mu = float(fwd.mean()) if len(fwd) else 0.0
                tt = float(mu / (fwd.std(ddof=1) / np.sqrt(len(fwd)))) if len(fwd) > 1 and fwd.std() > 0 else 0.0
                s1.append(dict(v=v, rsi=rt, bbw=bt, n=cnt, fwd12=round(mu, 4),
                               t_fwd12=round(tt, 2), per_sym=per))
    s1.sort(key=lambda x: (-x["fwd12"]))
    print("  top stage1:")
    for row in s1[:12]:
        print("   v%d rsi=%d bbw=%d n=%d fwd12=%+.4f t=%+.2f per=%s" % (
            row["v"], row["rsi"], row["bbw"], row["n"], row["fwd12"], row["t_fwd12"], row["per_sym"]), flush=True)

    # signal configs to keep for full exits: all with n>=300 OR top 25 (dedup)
    cand = [r for r in s1 if r["n"] >= 300]
    if len(cand) > 60:
        cand = cand[:60]
    # make sure every variant appears at least once (best fwd12 of each variant)
    seen = set(r["v"] for r in cand)
    for v in range(1, 9):
        if v not in seen:
            cand.append(next(r for r in s1 if r["v"] == v))
    print("  full-exit signal configs: %d (%.1fs)" % (len(cand), time.time() - t0), flush=True)

    # ------------------------------------------------ stage 2 : full exit grid
    exits = []
    for sl in (1.5, 2.0, 2.5):
        for tp in (4.0, 6.0, 8.0):
            for hold in (48, 96):
                exits.append((sl, tp, hold, 0))
    sessions = [0, 14]
    maxk = 96
    total_sims = 0
    results = []
    # accumulate per cfg: key (sess, exit) -> list of (rr, years, sym)
    for ci, cfg in enumerate(cand):
        v, rt, bt = cfg["v"], cfg["rsi"], cfg["bbw"]
        acc = {}
        for sym in idx_syms:
            F = FE[sym]
            B = dip_conditions(F, rt, bt)
            m = variant_mask(B, v) & F["valid"]
            ev = np.nonzero(m)[0]
            ev = ev[ev + 1 < F["n"]]
            if len(ev) == 0:
                continue
            P = build_paths(F, ev, maxk=maxk)
            for sess in sessions:
                msk = session_mask(F["hour"], sess)[P["ev"]]
                if not msk.any():
                    continue
                idx = np.nonzero(msk)[0]
                Ps = {k: (v_[idx] if isinstance(v_, np.ndarray) and v_.ndim >= 1 and len(v_) == len(P["ev"]) else v_) for k, v_ in P.items()}
                for (sl, tp, hold, trail) in exits:
                    rr, exit_j = sim(Ps, sl, tp, hold, trail)
                    keep = sequential(Ps["ev"], exit_j)
                    if len(keep) == 0:
                        continue
                    total_sims += 1
                    key = (sess, sl, tp, hold, trail)
                    acc.setdefault(key, []).append((rr[keep], Ps["years"][keep], sym, int(len(keep))))
        for key, lst in acc.items():
            sess, sl, tp, hold, trail = key
            rr_cat = np.concatenate([x[0] for x in lst])
            yr_cat = np.concatenate([x[1] for x in lst])
            st = stats(rr_cat, np.arange(len(rr_cat)), yr_cat)
            if st["n"] < 100:
                continue
            per_sym_n = {x[2]: x[3] for x in lst}
            results.append(dict(v=v, rsi=rt, bbw=bt, sess=sess, sl=sl, tp=tp,
                                hold=hold, trail=trail, **st,
                                per_sym_n=per_sym_n, cfg_n_fwd=cfg["n"],
                                fwd12=cfg["fwd12"]))
        if (ci + 1) % 10 == 0:
            print("  cfg %d/%d (%.1fs, sims=%d)" % (ci + 1, len(cand), time.time() - t0, total_sims), flush=True)

    results.sort(key=lambda r: (-r["rdd"], -r["R"]))
    print("stage2 done: %d results (%.1fs)" % (len(results), time.time() - t0), flush=True)
    print("top 15 by R/dd:")
    for r in results[:15]:
        print("  v%d rsi=%d bbw=%d S%d sl=%.1f tp=%.0f H%d n=%d R=%+.2f mean=%+.3f dd=%.2f rdd=%.2f t=%+.2f" % (
            r["v"], r["rsi"], r["bbw"], r["sess"], r["sl"], r["tp"], r["hold"],
            r["n"], r["R"], r["mean"], r["dd"], r["rdd"], r["t"]), flush=True)
    print("top 10 by total R (n>=200):")
    resR = [r for r in results if r["n"] >= 200]
    resR.sort(key=lambda r: -r["R"])
    for r in resR[:10]:
        print("  v%d rsi=%d bbw=%d S%d sl=%.1f tp=%.0f H%d n=%d R=%+.2f mean=%+.3f dd=%.2f rdd=%.2f t=%+.2f" % (
            r["v"], r["rsi"], r["bbw"], r["sess"], r["sl"], r["tp"], r["hold"],
            r["n"], r["R"], r["mean"], r["dd"], r["rdd"], r["t"]), flush=True)

    # ------------------------------------------------ detailed for best config(s)
    top = results[:12]
    detailed = []
    for r in top:
        # recompute per-year + per-symbol + XAU for that config
        det = dict(r)
        rr_by_sym = {}
        rr_all = []
        yr_all = []
        for sym in SYMS:
            F = FE[sym]
            B = dip_conditions(F, r["rsi"], r["bbw"])
            m = variant_mask(B, r["v"]) & F["valid"] & session_mask(F["hour"], r["sess"])
            ev = np.nonzero(m)[0]
            ev = ev[ev + 1 < F["n"]]
            if len(ev) == 0:
                rr_by_sym[sym] = dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0)
                continue
            P = build_paths(F, ev, maxk=r["hold"])
            rr, exit_j = sim(P, r["sl"], r["tp"], r["hold"], r["trail"])
            keep = sequential(P["ev"], exit_j)
            yrs = P["years"][keep]
            ok = (yrs >= 2013) & (yrs <= 2017)
            if sym != "XAUUSD":
                rr_all.append(rr[keep][ok])
                yr_all.append(yrs[ok])
            rr_by_sym[sym] = stats(rr[keep], np.arange(len(keep)), yrs)
            rr_by_sym[sym]["per_year"] = per_year(rr[keep], np.arange(len(keep)), yrs) if sym != "XAUUSD" else per_year(rr[keep], np.arange(len(keep)), yrs)
        rr_cat = np.concatenate(rr_all) if rr_all else np.zeros(0)
        yr_cat = np.concatenate(yr_all) if yr_all else np.zeros(0, dtype=np.int32)
        det["pooled_check"] = stats(rr_cat, np.arange(len(rr_cat)), yr_cat)
        det["per_year_pooled"] = per_year(rr_cat, np.arange(len(rr_cat)), yr_cat)
        det["per_sym"] = rr_by_sym
        detailed.append(det)

    out = dict(
        meta=dict(
            symbols=SYMS, window="2013-2017 (fenetre C seulement)",
            bars_note="barres plates h==l supprimees; warmup 210 barres; entree open[i+1] apres signal close[i]",
            exit_note="SL/TP ATR (ATR Wilder14), SL teste avant TP, hold max, crossed (jour), sameDayClose 21h UTC",
            per_year=[2013, 2014, 2015, 2016, 2017],
            n_stage1=len(s1), n_stage2=len(results),
            elapsed_s=round(time.time() - t0, 1)),
        stage1_top=s1[:40],
        results_top=results[:60],
        detailed=detailed,
    )
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print("saved", OUT, "elapsed %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
