"""M4 common: data loading, features (same as W2 build), exit simulator."""
import os
import numpy as np
import pandas as pd

BASE = "C:/EAFarm"
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR"]
WORK = os.path.join(BASE, "repo_agent", "work_idxm4")
os.makedirs(WORK, exist_ok=True)
YEARS_C = [2013, 2014, 2015, 2016, 2017]

FEAT_NAMES = [
    "atr_ratio", "volr20", "rsi", "adx", "pos20", "pos50",
    "d_ema20", "d_ema50", "d_ema200", "ema50_200", "e200_slope",
    "rng_atr", "body_atr", "uw", "lw",
    "ret1", "ret3", "ret6", "ret12",
    "bbpos", "bbwidth", "z21", "zchg",
    "hh20", "ll20", "sweepL", "sweepH",
    "hour", "dow",
    "h4_ema50_200", "h4_d_e200", "h4_atr_ratio",
    "m30_ema50_200", "m30_d_e200", "m30_atr_ratio",
]

# exit option definitions: name, hold, sl, tp, trail_k, arm (R on MFE)
EXITS = [
    ("hold12", 12, 0.0, 0.0, 0.0, 0.0),
    ("hold48", 48, 0.0, 0.0, 0.0, 0.0),
    ("hold96", 96, 0.0, 0.0, 0.0, 0.0),
    ("hold288", 288, 0.0, 0.0, 0.0, 0.0),
    ("h48_sl1.5_tp4", 48, 1.5, 4.0, 0.0, 0.0),
    ("h48_sl2.5_tp8", 48, 2.5, 8.0, 0.0, 0.0),
    ("h96_sl1.5_tp4", 96, 1.5, 4.0, 0.0, 0.0),
    ("h96_sl2.5_tp8", 96, 2.5, 8.0, 0.0, 0.0),
    ("h96_sl1.5_tp12", 96, 1.5, 12.0, 0.0, 0.0),
    ("h96_sl2.5_tp0", 96, 2.5, 0.0, 0.0, 0.0),
    ("h96_sl2.5_tr2.0_a0.5", 96, 2.5, 0.0, 2.0, 0.5),
    ("h48_sl1.5_tr1.5_a0.5", 48, 1.5, 0.0, 1.5, 0.5),
]
EXIT_NAMES = [e[0] for e in EXITS]


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


def load_csv_c(sym):
    parts = []
    for y in YEARS_C:
        f = os.path.join(BASE, "duka_m5", sym, "%d.csv" % y)
        if os.path.exists(f):
            d = pd.read_csv(f, usecols=["time", "open", "high", "low", "close", "volume"])
            if len(d):
                parts.append(d)
    if not parts:
        return None
    df = pd.concat(parts, ignore_index=True)
    df = df.drop_duplicates(subset="time").sort_values("time").reset_index(drop=True)
    df = df[(df["high"] - df["low"]) > 0].reset_index(drop=True)
    return df


def load_csv_post(sym):
    f = None
    for sub in ("m5_2018", "m5_new"):
        p = os.path.join(BASE, sub, "bar_%s_M5.csv" % sym)
        if os.path.exists(p):
            f = p
            break
    if f is None:
        return None
    df = pd.read_csv(f, usecols=["time", "open", "high", "low", "close", "volume"])
    df["time"] = df["time"].astype(np.int64)
    # restrict 2018-01-01 .. 2026-09-30
    lo = 1514764800
    hi = 1790726400 + 86400
    df = df[(df["time"] >= lo) & (df["time"] <= hi)]
    df = df.drop_duplicates(subset="time").sort_values("time").reset_index(drop=True)
    df = df[(df["high"] - df["low"]) > 0].reset_index(drop=True)
    return df


def htf_feats(t, o, h, l, c, block_sec):
    bid = (t // block_sec)
    s = pd.DataFrame({"bid": bid, "o": o, "h": h, "l": l, "c": c})
    g = s.groupby("bid", sort=True)
    hh = g["h"].max().to_numpy()
    hl = g["l"].min().to_numpy()
    hc = g["c"].last().to_numpy()
    bkeys = g.size().index.to_numpy()
    cs = pd.Series(hc)
    e50 = cs.ewm(span=50, adjust=False).mean().to_numpy()
    e200 = cs.ewm(span=200, adjust=False).mean().to_numpy()
    pc = np.roll(hc, 1); pc[0] = hc[0]
    tr = np.maximum(hh - hl, np.maximum(np.abs(hh - pc), np.abs(hl - pc)))
    atr = wilder(tr, 14)
    atr_mean = pd.Series(atr).rolling(50, min_periods=10).mean().to_numpy()
    atr_ratio = atr / np.maximum(atr_mean, 1e-12)
    e50_200 = (e50 - e200) / np.maximum(atr, 1e-12)
    d_e200 = (hc - e200) / np.maximum(atr, 1e-12)
    pos = np.searchsorted(bkeys, bid, side="left") - 1
    def pick(arr):
        out = np.full(len(t), np.nan)
        ok = pos >= 0
        out[ok] = arr[pos[ok]]
        return out
    return pick(e50_200), pick(d_e200), pick(atr_ratio)


def compute_features(df):
    t = df["time"].to_numpy(np.int64)
    o = df["open"].to_numpy(np.float64)
    h = df["high"].to_numpy(np.float64)
    l = df["low"].to_numpy(np.float64)
    c = df["close"].to_numpy(np.float64)
    v = df["volume"].to_numpy(np.float64)
    n = len(c)
    sc = pd.Series(c)
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    atr = wilder(tr, 14)
    atr_mean50 = pd.Series(atr).rolling(50, min_periods=20).mean().to_numpy()
    atr_ratio = atr / np.maximum(atr_mean50, 1e-12)

    volm = pd.Series(v).rolling(20, min_periods=5).mean().to_numpy()
    volr20 = v / np.maximum(volm, 1e-12)
    volr20 = np.where(np.isfinite(volr20), np.clip(volr20, 0, 5), 1.0)

    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = wilder(up, 14); ad = wilder(dn, 14)
    rsi = 100.0 - 100.0 / (1.0 + au / np.maximum(ad, 1e-12))

    hp1 = np.roll(h, 1); lp1 = np.roll(l, 1)
    pdm = np.where(h - hp1 > lp1 - l, np.maximum(h - hp1, 0), 0.0)
    ndm = np.where(lp1 - l > h - hp1, np.maximum(lp1 - l, 0), 0.0)
    pdm[0] = 0; ndm[0] = 0
    ap = wilder(pdm, 14); an = wilder(ndm, 14)
    pdi = 100.0 * ap / np.maximum(atr, 1e-12)
    ndi = 100.0 * an / np.maximum(atr, 1e-12)
    dx = 100.0 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-12)
    adx = wilder(dx, 14)

    e20 = sc.ewm(span=20, adjust=False).mean().to_numpy()
    e50 = sc.ewm(span=50, adjust=False).mean().to_numpy()
    e200 = sc.ewm(span=200, adjust=False).mean().to_numpy()
    e34 = sc.ewm(span=34, adjust=False).mean().to_numpy()
    s34 = sc.rolling(34, min_periods=20).std(ddof=0).to_numpy()
    e200_prev = np.roll(e200, 10); e200_prev[:10] = e200[:10]
    e200_slope = (e200 - e200_prev) / np.maximum(atr * 10, 1e-12)

    hi20 = pd.Series(h).rolling(20, min_periods=20).max().to_numpy()
    lo20 = pd.Series(l).rolling(20, min_periods=20).min().to_numpy()
    hi50 = pd.Series(h).rolling(50, min_periods=30).max().to_numpy()
    lo50 = pd.Series(l).rolling(50, min_periods=30).min().to_numpy()
    pos20 = (c - lo20) / np.maximum(hi20 - lo20, 1e-12)
    pos50 = (c - lo50) / np.maximum(hi50 - lo50, 1e-12)
    pri_hi20 = pd.Series(h).rolling(20, min_periods=20).max().shift(1).to_numpy()
    pri_lo20 = pd.Series(l).rolling(20, min_periods=20).min().shift(1).to_numpy()
    hh20 = (c - pri_hi20) / np.maximum(atr, 1e-12)
    ll20 = (pri_lo20 - c) / np.maximum(atr, 1e-12)
    sweepL = (l - pri_lo20) / np.maximum(atr, 1e-12)
    sweepH = (h - pri_hi20) / np.maximum(atr, 1e-12)

    rng_ = h - l
    rng_atr = rng_ / np.maximum(atr, 1e-12)
    body_atr = (c - o) / np.maximum(atr, 1e-12)
    uw = (h - np.maximum(o, c)) / np.maximum(rng_, 1e-12)
    lw = (np.minimum(o, c) - l) / np.maximum(rng_, 1e-12)

    def lag(x, k):
        y = np.empty_like(x); y[:k] = np.nan; y[k:] = x[:-k]; return y
    ret1 = (c - lag(c, 1)) / atr
    ret3 = (c - lag(c, 3)) / atr
    ret6 = (c - lag(c, 6)) / atr
    ret12 = (c - lag(c, 12)) / atr

    bbpos = (c - e34) / np.maximum(2.0 * s34, 1e-12)
    bbwidth = 4.0 * s34 / np.maximum(atr, 1e-12)

    tp = (h + l + c) / 3.0
    tps = pd.Series(tp)
    zmean = tps.rolling(21, min_periods=21).mean().to_numpy()
    zstd = tps.rolling(21, min_periods=21).std(ddof=0).to_numpy()
    z21 = (tp - zmean) / np.maximum(zstd, 1e-12)
    zchg = z21 - lag(z21, 1)

    hour = ((t // 3600) % 24).astype(np.float64)
    dow = (((t // 86400) + 3) % 7).astype(np.float64)

    h4 = htf_feats(t, o, h, l, c, 14400)
    m30 = htf_feats(t, o, h, l, c, 1800)

    F = np.column_stack([
        atr_ratio, volr20, rsi, adx, pos20, pos50,
        (c - e20) / atr, (c - e50) / atr, (c - e200) / atr,
        (e50 - e200) / atr, e200_slope,
        rng_atr, body_atr, uw, lw,
        ret1, ret3, ret6, ret12,
        bbpos, bbwidth, z21, zchg,
        hh20, ll20, sweepL, sweepH,
        hour, dow,
        h4[0], h4[1], h4[2], m30[0], m30[1], m30[2],
    ]).astype(np.float32)
    warm = np.zeros(n, dtype=bool)
    warm[260:] = True
    for col in range(F.shape[1]):
        warm &= np.isfinite(F[:, col])
    F = np.clip(F, -100, 100)
    return dict(t=t, o=o, h=h, l=l, c=c, atr=np.maximum(atr, 1e-12), F=F, warm=warm)


def simulate_exit(entry_i, o, h, l, c, atr, exit_def):
    """Exact-ish long exit simulation for entries at bar index entry_i (decision bar).
    Entry price = open[entry_i+1], risk unit ATR[entry_i].  SL tested before TP each bar;
    trail stop based on prior peak (conservative).  Returns R array."""
    name, hold, sl, tp, trail_k, arm = exit_def
    idx = np.asarray(entry_i, dtype=np.int64)
    E = o[idx + 1]
    A = atr[idx]
    N = len(idx)
    R = np.zeros(N, dtype=np.float64)
    if sl <= 0 and tp <= 0 and trail_k <= 0:
        R = (c[idx + hold] - E) / A
        return R.astype(np.float32)
    active = np.ones(N, dtype=bool)
    peak = np.zeros(N, dtype=np.float64)
    R[:] = 0.0
    has_sl = sl > 0
    has_tp = tp > 0
    has_tr = trail_k > 0
    for k in range(1, hold + 1):
        j = idx + k
        hi = h[j]; lo = l[j]; cl = c[j]
        # stop in R units
        if has_tr:
            armed = peak >= arm
            stopR = np.where(armed, np.maximum(peak - trail_k, -sl if has_sl else -1e9),
                             -sl if has_sl else -1e9)
            has_stop = has_sl | armed
        else:
            stopR = np.full(N, -sl if has_sl else -1e9)
            has_stop = np.full(N, has_sl)
        hit_sl = active & has_stop & (lo <= E + stopR * A)
        if hit_sl.any():
            R[hit_sl] = stopR[hit_sl]
            active[hit_sl] = False
        if has_tp:
            hit_tp = active & (hi >= E + tp * A)
            if hit_tp.any():
                R[hit_tp] = tp
                active[hit_tp] = False
        up = (hi - E) / A
        peak = np.where(up > peak, up, peak)
        if k == hold:
            last = active
            if last.any():
                R[last] = (cl[last] - E[last]) / A[last]
            active[:] = False
            break
    return R.astype(np.float32)
