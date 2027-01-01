#!/usr/bin/env python3
"""W10 - REGIME SWITCH family engine on indices (M5, numpy, single process).

Data:
  2012-2017 : C:/EAFarm/duka_m5/<SYM>/*.csv          (fenetre C)
  2018-2026 : C:/EAFarm/m5_new|m5_2018/bar_<SYM>_M5.csv (SEL+B, out-of-C)
Objective:
  1) regime = EMA50(TF) > EMA200(TF) on H4 (and H1/M30 variant), causal (last closed HTF bar)
     inside each regime, expected forward R (in ATR14 M5) at h=12/48/96/288 of
     (a) momentum long (ret1>0 -> long), (b) mean-reversion long (ret1<0 -> long),
     plus symmetric follow/fade; with ATR-ratio filter (ATR/mean50 ATR bins).
  2) daily-return correlation matrix across indices -> complementary basket names.
  3) design the switch rule (bull=follow momentum, bear=mean-reversion long) and
     simulate R with template-like exits (SL/TP ATR, hold, day-cross, 21h close) per year.
Output: results/idxw10_switch.json
"""
import os, json, math, time
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"
OUT = os.path.join(BASE, "repo_agent", "results", "idxw10_switch.json")
IDX = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "USSC2000IDXUSD",
       "DEUIDXEUR", "FRAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "ITAIDXEUR", "CHEIDXCHF",
       "GBRIDXGBP", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD", "XAUUSD"]
HORIZONS = (12, 48, 96, 288)
TFS = (("H4", 14400), ("H1", 3600), ("M30", 1800))


# ---------------------------------------------------------------- data
def _read(p):
    df = pd.read_csv(p, usecols=[0, 1, 2, 3, 4], names=["t", "o", "h", "l", "c"], header=0)
    return df.to_numpy(dtype=np.float64)


def load_sym(sym):
    parts = []
    dd = os.path.join(BASE, "duka_m5", sym)
    if os.path.isdir(dd):
        for fn in sorted(os.listdir(dd)):
            if fn.endswith(".csv"):
                a = _read(os.path.join(dd, fn))
                if a is not None and len(a):
                    parts.append(a)
    for sub in ("m5_new", "m5_2018"):
        p = os.path.join(BASE, sub, "bar_%s_M5.csv" % sym)
        if os.path.exists(p):
            a = _read(p)
            if a is not None and len(a):
                parts.append(a)
    if not parts:
        return None
    arr = np.concatenate(parts, axis=0)
    arr = arr[np.argsort(arr[:, 0], kind="mergesort")]
    keep = np.ones(len(arr), dtype=bool)
    keep[1:] = arr[1:, 0] != arr[:-1, 0]
    arr = arr[keep]
    # drop closed-market flat bars (h==l)
    arr = arr[arr[:, 2] > arr[:, 3]]
    return arr


# ---------------------------------------------------------------- indicators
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


def ema_fast(x, p):
    """EMA seeded at x[0]; scipy lfilter if available."""
    a = 2.0 / (p + 1.0)
    try:
        from scipy.signal import lfilter
        return lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])[0]
    except Exception:
        out = np.empty_like(x)
        out[0] = x[0]
        for i in range(1, len(x)):
            out[i] = out[i - 1] + a * (x[i] - out[i - 1])
        return out


def resample(t, o, h, l, c, secs):
    blk = (t.astype(np.int64) // secs)
    first = np.concatenate([[0], np.where(blk[1:] != blk[:-1])[0] + 1])
    last = np.concatenate([first[1:] - 1, [len(blk) - 1]])
    return blk[first], o[first], np.maximum.reduceat(h, first), np.minimum.reduceat(l, first), c[last]


def tf_bull(t, o, h, l, c, secs):
    """causal bull (EMA50>EMA200) mapped onto M5 bars: last CLOSED HTF bucket."""
    bt, bo, bh, bl, bc = resample(t, o, h, l, c, secs)
    e50 = ema_fast(bc, 50)
    e200 = ema_fast(bc, 200)
    bull = (e50 > e200)
    # valid only after 200 HTF bars warm-up
    bull[:200] = False
    valid = np.zeros(len(bt), dtype=bool); valid[200:] = True
    # bucket of each M5 bar -> last closed HTF bar strictly before current bucket
    j = np.searchsorted(bt, t // secs, side="left") - 1
    out = np.zeros(len(t), dtype=bool)
    ok = j >= 0
    out[ok] = bull[j[ok]]
    okv = j >= 0
    out[~okv] = False
    # warmup mask
    wu = np.zeros(len(t), dtype=bool); wu[ok] = valid[j[ok]]
    return out, wu


# ---------------------------------------------------------------- part 1 stats
KEYS1 = ["mom_long", "mr_long", "follow", "fade"]
ATRB = ["all", "hi", "mid", "lo"]


def stat_add(D, key, r, mask):
    if not mask.any():
        return
    x = r[mask]
    x = x[np.isfinite(x)]
    if not len(x):
        return
    n = len(x); s = float(x.sum()); ss = float((x * x).sum())
    a = D.setdefault(key, [0, 0.0, 0.0])
    a[0] += n; a[1] += s; a[2] += ss



CFG_DEFS = [("switch_H4", 2.5, 8.0, 96), ("switch_H4", 2.5, 8.0, 48),
            ("switch_H4", 2.5, 8.0, 288), ("switch_H4", 2.0, 8.0, 96),
            ("switch_H4_inv", 2.5, 8.0, 96), ("always_mom", 2.5, 8.0, 96),
            ("always_mr", 2.5, 8.0, 96), ("switch_H1", 2.5, 8.0, 96),
            ("switch_M30", 2.5, 8.0, 96), ("switch_H4_atrhi", 2.5, 8.0, 96),
            ("switch_H4_atrlo", 2.5, 8.0, 96)]
ALL_TRADES = {"%s_P%.1f_Q%.1f_H%d" % (a, b, c, d): [] for a, b, c, d in CFG_DEFS}
tr_by_sym = {}


def sim(t, o, h, l, c, atr, wu, yrs, sig, sl=2.5, tp=8.0, hold=96):
    """template-like long-only simulator: SL/TP ATR, hold, day-cross, 21h close."""
    n = len(t)
    sig = sig & wu & np.isfinite(atr) & (atr > 0)
    day = (t.astype(np.int64) // 86400)
    hr = ((t.astype(np.int64) % 86400) // 3600)
    trades = []
    i = 0
    while i < n - 2:
        if not sig[i]:
            i += 1; continue
        j0 = i + 1
        entry = o[j0]
        a = atr[i]
        if not np.isfinite(a) or a <= 0:
            i += 1; continue
        slD = sl * a; slp = entry - slD; tpp = entry + tp * a
        d0 = day[i]; h0 = hr[i]
        done = False
        j = j0
        end = min(n - 1, i + hold)
        while j <= end:
            if l[j] <= slp:
                fl = min(slp, o[j])
                rr = (fl - entry) / slD
                done = True; break
            if h[j] >= tpp:
                rr = tp / sl
                done = True; break
            crossed = day[j] > d0
            sdc = (day[j] == d0) and (hr[j] >= 21) and (h0 < 21)
            if crossed or sdc or (j - i) >= hold:
                rr = (c[j] - entry) / slD
                done = True; break
            j += 1
        if not done:
            rr = (c[end] - entry) / slD
            j = end
        trades.append((int(t[i]), int(t[j]), float(rr), int(yrs[i])))
        i = j
        if i <= j0:
            i = j0 + 1
    return trades


def summarize(trades):
    if not trades:
        return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, wr=0.0, per_year={})
    tr = sorted(trades, key=lambda x: (x[1], x[0]))
    r = np.array([x[2] for x in tr])
    eq = np.cumsum(r)
    eq2 = np.concatenate(([0.0], eq))
    peak = np.maximum.accumulate(eq2)
    dd = float(np.max(peak - eq2))
    mu = r.mean(); sd = r.std(ddof=1) if len(r) > 1 else 0.0
    tstat = (r.sum() / math.sqrt(len(r))) / sd if sd > 0 else 0.0
    py = {}
    for x in tr:
        d = py.setdefault(str(x[3]), [0, 0.0])
        d[0] += 1; d[1] += x[2]
    py = {k: dict(n=v[0], R=round(v[1], 2), mean=round(v[1] / v[0], 4)) for k, v in sorted(py.items())}
    return dict(n=len(r), R=round(float(r.sum()), 2), mean=round(float(mu), 4),
                dd=round(dd, 2), rdd=round(float(r.sum()) / dd, 2) if dd > 0 else 0.0,
                t=round(float(tstat), 2), wr=round(float((r > 0).mean()), 3), per_year=py)


def main():
    t0 = time.time()
    S = {}       # stats pool: (tf, reg, h, grp, atrb) -> [n,sum,sumsq]
    SY = {}      # per-year: (tf,reg,h,grp,atrb,year) -> [n,sum]
    daily = {}   # sym -> (dates, closes)
    h4_bull_by_sym = {}
    print("loading + part1 ...", flush=True)
    for sym in IDX:
        arr = load_sym(sym)
        if arr is None or len(arr) < 5000:
            print("skip", sym, None if arr is None else len(arr), flush=True); continue
        t = arr[:, 0]; o = arr[:, 1]; h = arr[:, 2]; l = arr[:, 3]; c = arr[:, 4]
        n = len(t)
        tr = tr_series(h, l, c)
        atr = rma(tr, 14)
        atr = np.where(atr > 0, atr, np.nan)
        atrm = rolling_mean(np.nan_to_num(atr, nan=0.0), 50)
        atrr = atr / np.where(atrm > 0, atrm, np.nan)
        ret1 = np.empty(n); ret1[0] = 0.0; ret1[1:] = c[1:] - c[:-1]
        yrs = (t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
        # daily closes
        dd = (t.astype(np.int64) // 86400)
        lastidx = np.concatenate([np.where(np.diff(dd) != 0)[0], [n - 1]])
        daily[sym] = (dd[lastidx], c[lastidx])

        regs = {}
        for tfname, secs in TFS:
            bull_t, wu_t = tf_bull(t, o, h, l, c, secs)
            regs[tfname] = (bull_t, wu_t)
            if tfname == "H4":
                h4_reg = (t, c, atr, atrr, bull_t, wu_t, o, h, l, ret1, yrs)

        for tfname, _ in TFS:
            bull, wu = regs[tfname]
            for hz in HORIZONS:
                if n <= hz + 1:
                    continue
                fwd = np.full(n, np.nan)
                fwd[:n - hz] = (c[hz:] - c[:n - hz]) / atr[:n - hz]
                fwd = np.clip(fwd, -25, 25)
                good = np.isfinite(fwd) & wu
                sgn = np.sign(ret1)
                mom_long = ret1 > 0
                mr_long = ret1 < 0
                follow = np.where(sgn > 0, fwd, -fwd)   # follow move (long if up, short if down)
                fade = -follow
                grps = dict(mom_long=(fwd, mom_long), mr_long=(fwd, mr_long),
                            follow=(follow, sgn != 0), fade=(fade, sgn != 0))
                yr = yrs
                for reg, rmask in (("bull", bull & good), ("bear", (~bull) & good)):
                    abins = {"all": np.ones(n, bool),
                             "hi": atrr >= 1.25,
                             "mid": (atrr >= 0.8) & (atrr < 1.25),
                             "lo": atrr < 0.8}
                    for gname, (gv, gm) in grps.items():
                        for ab, am in abins.items():
                            mk = rmask & gm & am
                            stat_add(S, (tfname, reg, hz, gname, ab), gv, mk)
                            if tfname == "H4":
                                for y in np.unique(yr[mk]) if mk.any() else []:
                                    m2 = mk & (yr == y)
                                    x = gv[m2]
                                    if len(x):
                                        a = SY.setdefault((tfname, reg, hz, gname, ab, int(y)), [0, 0.0])
                                        a[0] += len(x); a[1] += float(x.sum())
        # ---- inline switch simulation for this symbol (keeps RAM flat) ----
        t_, c_, atr_, atrr_, bull_, wu_, o_, h_, l_, ret1_, yrs_ = h4_reg
        bull1_, wu1_ = regs["H1"]; bull30_, wu30_ = regs["M30"]
        mom_ = ret1_ > 0; mr_ = ret1_ < 0
        sw_ = (bull_ & mom_) | ((~bull_) & mr_)
        sigs_ = {
            "switch_H4": sw_,
            "switch_H4_inv": (bull_ & mr_) | ((~bull_) & mom_),
            "always_mom": mom_,
            "always_mr": mr_,
            "switch_H1": ((bull1_ & mom_) | ((~bull1_) & mr_)) & wu1_,
            "switch_M30": ((bull30_ & mom_) | ((~bull30_) & mr_)) & wu30_,
            "switch_H4_atrhi": sw_ & (atrr_ >= 1.25),
            "switch_H4_atrlo": sw_ & (atrr_ < 0.8),
        }
        for sname, sl, tp, hold in CFG_DEFS:
            key = "%s_P%.1f_Q%.1f_H%d" % (sname, sl, tp, hold)
            tr = sim(t_, o_, h_, l_, c_, atr_, wu_, yrs_, sigs_[sname], sl=sl, tp=tp, hold=hold)
            ALL_TRADES[key].extend(tr)
            if key == "switch_H4_P2.5_Q8.0_H96":
                tr_by_sym[sym] = tr
        print("  ok", sym, n, flush=True)

    # reduce part1
    part1 = {}
    for (tf, reg, hz, grp, ab), (cnt, s, ss) in S.items():
        mu = s / cnt
        sd = math.sqrt(max(ss / cnt - mu * mu, 0.0))
        tnaive = (s / math.sqrt(cnt)) / sd if sd > 0 else 0.0
        # overlap adjustment: sqrt(hz) for bar-overlapping forward windows
        tadj = tnaive / math.sqrt(hz)
        part1.setdefault(tf, {}).setdefault(reg, {}).setdefault(str(hz), {}).setdefault(grp, {})[ab] = dict(
            n=int(cnt), mean=round(mu, 4), t=round(tnaive, 2), t_adj=round(tadj, 2))
    # per-year for H4 all-atr
    part1y = {}
    for (tf, reg, hz, grp, ab, y), (cnt, s) in SY.items():
        if ab != "all":
            continue
        part1y.setdefault(reg, {}).setdefault(grp, {}).setdefault(str(hz), {})[str(y)] = dict(
            n=int(cnt), mean=round(s / cnt, 4))

    # ---------------------------------------------------------------- correlation
    syms = [s for s in IDX if s in daily]
    # use daily returns per window
    def corr_window(lo_epoch, hi_epoch):
        ser = {}
        for s in syms:
            d, cl = daily[s]
            m = (d >= lo_epoch) & (d <= hi_epoch)
            d2, cl2 = d[m], cl[m]
            if len(d2) < 100:
                continue
            r = np.diff(cl2) / np.where(cl2[:-1] != 0, cl2[:-1], np.nan)
            ser[s] = pd.Series(r, index=d2[1:])
        if len(ser) < 2:
            return {}, {}, []
        df = pd.DataFrame(ser)
        C = df.corr(min_periods=60)
        pairs = []
        cols = list(C.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                v = C.iloc[i, j]
                if np.isfinite(v):
                    pairs.append((cols[i], cols[j], round(float(v), 3)))
        pairs.sort(key=lambda x: x[2])
        avg = {c: round(float(C.loc[c].drop(c).mean()), 3) for c in cols if np.isfinite(C.loc[c].drop(c).mean())}
        return avg, {c: {k: (None if not np.isfinite(v) else round(float(v), 3)) for k, v in C.loc[c].items()} for c in cols}, pairs
    # epochs: 2012-03-01 .. 2018-01-01 (C), 2018-01-01 .. 2026-10-01 (post-C)
    e_c0 = 1330560000; e_c1 = 1514764800; e_p0 = 1514764800; e_p1 = 1790812800
    corrC_avg, corrC_mat, corrC_pairs = corr_window(e_c0, e_c1)
    corrP_avg, corrP_mat, corrP_pairs = corr_window(e_p0, e_p1)
    corrAll_avg, corrAll_mat, corrAll_pairs = corr_window(e_c0, e_p1)
    # complementary names: low average correlation in BOTH windows (stability)
    comp = []
    for s in syms:
        if s in corrC_avg and s in corrP_avg:
            comp.append(dict(sym=s, avgC=corrC_avg[s], avgP=corrP_avg[s],
                             avg_all=round(0.5 * (corrC_avg[s] + corrP_avg[s]), 3)))
    comp.sort(key=lambda x: x["avg_all"])

    # ---------------------------------------------------------------- part 2 switch simulation results
    print("summarising switch configs ...", flush=True)
    configs = {}
    for key, trs in ALL_TRADES.items():
        configs[key] = summarize(trs)

    def window_sum(trades, y0, y1):
        return summarize([x for x in trades if y0 <= x[3] <= y1])
    sw = ALL_TRADES["switch_H4_P2.5_Q8.0_H96"]
    win = {"C_2012_2017": window_sum(sw, 2012, 2017),
           "postC_2018_2026": window_sum(sw, 2018, 2026)}
    per_sym_sw = {}
    for sym, tr in tr_by_sym.items():
        per_sym_sw[sym] = {"C": window_sum(tr, 2012, 2017), "postC": window_sum(tr, 2018, 2026)}
    sim_syms = list(tr_by_sym.keys())

    out = dict(
        generated=time.strftime("%Y-%m-%d %H:%M:%S"),
        data_note="duka_m5 = 2012-2017 (fenetre C) ; m5_new/m5_2018 = 2018-01..2026-09 ; flat bars (h==l) dropped",
        symbols_loaded=syms,
        part1=part1,
        part1_year_H4=part1y,
        corr=dict(avg_C=corrC_avg, avg_postC=corrP_avg, avg_all=corrAll_avg,
                  mat_C=corrC_mat, mat_postC=corrP_mat, mat_all=corrAll_mat,
                  low_pairs_C=corrC_pairs[:25], low_pairs_postC=corrP_pairs[:25],
                  low_pairs_all=corrAll_pairs[:25], complementary=comp),
        switch_sim=dict(configs=configs, switch_Windows=win, per_sym_switch=per_sym_sw,
                        n_symbols=len(sim_syms)),
    )
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1)
    print("saved", OUT, "in %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
