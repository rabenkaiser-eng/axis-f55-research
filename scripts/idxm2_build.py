#!/usr/bin/env python3
"""M2 - build ~54 causal M5 features + forward R targets per index symbol.
Saves C:/EAFarm/work_idxm2/feat_<SYM>.npz (per-feature keys for partial load).
One symbol at a time, numpy/pandas, single process, low RAM.
"""
import os, sys, time
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"
WORK = os.path.join(BASE, "work_idxm2")
os.makedirs(WORK, exist_ok=True)
HORIZONS = (12, 48, 96)


def _read(p):
    df = pd.read_csv(p, usecols=["time", "open", "high", "low", "close", "volume"],
                     dtype={"time": np.int64, "open": np.float64, "high": np.float64,
                            "low": np.float64, "close": np.float64, "volume": np.float64})
    return df.to_numpy()


def load_sym(sym):
    parts = []
    dd = os.path.join(BASE, "duka_m5", sym)
    if os.path.isdir(dd):
        for fn in sorted(os.listdir(dd)):
            if fn.endswith(".csv"):
                a = _read(os.path.join(dd, fn))
                if len(a):
                    parts.append(a)
    for sub in ("m5_new", "m5_2018"):
        p = os.path.join(BASE, sub, "bar_%s_M5.csv" % sym)
        if os.path.exists(p):
            a = _read(p)
            if len(a):
                parts.append(a)
    if not parts:
        return None
    arr = np.concatenate(parts, axis=0)
    arr = arr[np.argsort(arr[:, 0], kind="mergesort")]
    keep = np.ones(len(arr), dtype=bool)
    keep[1:] = arr[1:, 0] != arr[:-1, 0]
    arr = arr[keep]
    # drop closed-market flat bars (high==low)
    arr = arr[arr[:, 2] > arr[:, 3]]
    return arr


def ema(x, span):
    return pd.Series(x).ewm(span=span, adjust=False).mean().to_numpy()


def ema_wilder(x, p):
    return pd.Series(x).ewm(alpha=1.0 / p, adjust=False).mean().to_numpy()


def roll_mean(x, w):
    return pd.Series(x).rolling(w, min_periods=w).mean().to_numpy()


def roll_std(x, w):
    return pd.Series(x).rolling(w, min_periods=w).std(ddof=0).to_numpy()


def roll_max(x, w):
    return pd.Series(x).rolling(w, min_periods=w).max().to_numpy()


def roll_min(x, w):
    return pd.Series(x).rolling(w, min_periods=w).min().to_numpy()


def rsi14(c):
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    u = ema_wilder(up, 14)
    v = ema_wilder(dn, 14)
    rs = u / np.maximum(v, 1e-12)
    return 100.0 - 100.0 / (1.0 + rs)


def atr14(h, l, c):
    pc = np.concatenate(([c[0]], c[:-1]))
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return ema_wilder(tr, 14)


def adx14(h, l, c):
    up = np.concatenate(([0.0], h[1:] - h[:-1]))
    dn = np.concatenate(([0.0], l[:-1] - l[1:]))
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr14(h, l, c)
    pdi = 100.0 * ema_wilder(pdm, 14) / np.maximum(a, 1e-12)
    ndi = 100.0 * ema_wilder(ndm, 14) / np.maximum(a, 1e-12)
    dx = 100.0 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-12)
    adx = ema_wilder(dx, 14)
    return adx, pdi - ndi


def resample(t, o, h, l, c, v, secs):
    blk = (t // secs).astype(np.int64)
    first = np.concatenate(([0], np.where(blk[1:] != blk[:-1])[0] + 1))
    last = np.concatenate((first[1:] - 1, [len(blk) - 1]))
    return (blk[first] * secs, o[first], np.maximum.reduceat(h, first),
            np.minimum.reduceat(l, first), c[last], np.add.reduceat(v, first))


def htf_block(t, o, h, l, c, v, secs, warm=250):
    """Returns dict of HTF feature arrays indexed by HTF bucket, plus bucket starts."""
    bt, bo, bh, bl, bc, bv = resample(t, o, h, l, c, v, secs)
    nb = len(bt)
    atr = atr14(bh, bl, bc)
    adx, did = adx14(bh, bl, bc)
    e20 = ema(bc, 20); e50 = ema(bc, 50); e200 = ema(bc, 200)
    ma20 = roll_mean(bc, 20); sd20 = roll_std(bc, 20)
    atr50 = roll_mean(atr, 50)
    vol20 = roll_mean(bv, 20)
    d = {}
    d["ret1"] = (np.log(bc / np.maximum(np.concatenate(([bc[0]], bc[:-1])), 1e-12))) / np.maximum(atr / bc, 1e-12)
    d["ret4"] = (np.log(bc / np.maximum(np.concatenate(([bc[0]] * 4, bc[:-4])), 1e-12))) / np.maximum(atr / bc, 1e-12)
    d["rng"] = (bh - bl) / np.maximum(atr, 1e-12)
    d["d_e20"] = (bc - e20) / np.maximum(atr, 1e-12)
    d["d_e50"] = (bc - e50) / np.maximum(atr, 1e-12)
    d["d_e200"] = (bc - e200) / np.maximum(atr, 1e-12)
    d["e50_200"] = (e50 - e200) / np.maximum(atr, 1e-12)
    d["atrr"] = atr / np.maximum(atr50, 1e-12)
    d["adx"] = adx
    d["did"] = did
    d["bbpos"] = (bc - ma20) / np.maximum(2.0 * sd20, 1e-12)
    d["bbw"] = 4.0 * sd20 / np.maximum(ma20, 1e-12)
    d["volr"] = bv / np.maximum(vol20, 1e-12)
    for k in d:
        arr = np.array(d[k], dtype=np.float64, copy=True)
        arr[:warm] = np.nan
        d[k] = arr
    return bt, d


def map_to_m5(t, bt, arr, secs):
    """Causal map: last COMPLETED HTF bucket strictly before t."""
    idx = np.searchsorted(bt, (t // secs) * secs, side="left") - 1
    out = np.full(len(t), np.nan)
    ok = idx >= 0
    out[ok] = arr[idx[ok]]
    return out


def build(sym):
    t0 = time.time()
    arr = load_sym(sym)
    if arr is None or len(arr) < 5000:
        print("skip", sym, "no data")
        return
    t = arr[:, 0].astype(np.int64)
    o = arr[:, 1].astype(np.float64); h = arr[:, 2]; l = arr[:, 3]
    c = arr[:, 4]; v = arr[:, 5]
    print(sym, "raw bars", len(t), "flat-dropped", flush=True)
    n = len(t)

    atr = atr14(h, l, c)
    atr50 = roll_mean(atr, 50)
    ma20 = roll_mean(c, 20); sd20 = roll_std(c, 20)
    rsi = rsi14(c)
    adx, did = adx14(h, l, c)
    e20 = ema(c, 20); e50 = ema(c, 50); e200 = ema(c, 200)
    macd = ema(c, 12) - ema(c, 26)
    sig = ema(macd, 9)
    v20 = roll_mean(v, 20); v50 = roll_mean(v, 50)
    atr_safe = np.maximum(atr, 1e-12)
    atr_rel = np.maximum(atr / c, 1e-9)

    F = {}
    # returns in ATR units
    for k in (1, 2, 4, 8, 16, 32, 96):
        prev = np.concatenate((np.full(k, c[0]), c[:-k]))
        F["ret%d" % k] = np.log(c / prev) / atr_rel
    rng = h - l
    F["rng"] = rng / atr_safe
    F["body"] = (c - o) / atr_safe
    F["cp"] = (c - l) / np.maximum(rng, 1e-12)
    F["uw"] = (h - np.maximum(o, c)) / np.maximum(rng, 1e-12)
    F["lw"] = (np.minimum(o, c) - l) / np.maximum(rng, 1e-12)
    F["rsi14"] = rsi
    F["bbpos"] = (c - ma20) / np.maximum(2.0 * sd20, 1e-12)
    F["bbwidth"] = 4.0 * sd20 / np.maximum(ma20, 1e-12) * 1000.0
    F["atr_ratio"] = atr / np.maximum(atr50, 1e-12)
    F["adx14"] = adx
    F["did"] = did
    F["macd"] = macd / atr_safe
    F["macdh"] = (macd - sig) / atr_safe
    F["d_ema20"] = (c - e20) / atr_safe
    F["d_ema50"] = (c - e50) / atr_safe
    F["d_ema200"] = (c - e200) / atr_safe
    F["e50_200"] = (e50 - e200) / atr_safe
    for nn in (10, 20, 50, 100):
        F["d_hh%d" % nn] = (roll_max(h, nn) - c) / atr_safe
        F["d_ll%d" % nn] = (c - roll_min(l, nn)) / atr_safe
    F["volr20"] = v / np.maximum(v20, 1e-12)
    F["volr50"] = v / np.maximum(v50, 1e-12)
    hour = ((t % 86400) // 3600).astype(np.float64)
    F["hour"] = hour
    dow = ((t // 86400 + 3) % 7).astype(np.float64)  # 1970-01-01=Thu(3)
    F["dow"] = dow

    # HTF aggregates
    for tag, secs in (("h1", 3600), ("h4", 14400)):
        bt, d = htf_block(t, o, h, l, c, v, secs)
        if tag == "h1":
            keys = ["ret1", "ret4", "rng", "d_e20", "d_e50", "d_e200", "e50_200",
                    "atrr", "adx", "did", "bbpos", "bbw", "volr"]
        else:
            keys = ["ret1", "rng", "d_e20", "d_e50", "e50_200", "atrr", "adx",
                    "did", "bbpos", "volr"]
        for k in keys:
            F["%s_%s" % (tag, k)] = map_to_m5(t, bt, d[k], secs)

    names = list(F.keys())
    X = np.empty((n, len(names)), dtype=np.float32)
    for j, k in enumerate(names):
        X[:, j] = F[k].astype(np.float32)
        F[k] = None

    # warm-up: first 300 M5 bars invalid
    X[:300, :] = np.nan
    # targets
    R = {}
    for hh in HORIZONS:
        fwd = np.concatenate((c[hh:], np.full(hh, np.nan)))
        R["R%d" % hh] = ((fwd - c) / atr_safe).astype(np.float32)
    year = np.array([int(pd.Timestamp(int(x), unit="s").year) for x in t[::500]], dtype=np.int16)
    # faster year via datetime64
    year = (t.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int16) + 1970)
    win = (year >= 2018).astype(np.int8)  # 0=C(<=2017), 1=post-C(>=2018)

    out = os.path.join(WORK, "feat_%s.npz" % sym)
    save = {"names": np.array(names)}
    for j, k in enumerate(names):
        save["f_" + k] = X[:, j]
    for hh in HORIZONS:
        save["R%d" % hh] = R["R%d" % hh]
    save["year"] = year
    save["win"] = win
    save["time"] = t
    np.savez(out, **save)
    print("%s: %d bars, %d features, %.1fs -> %s" % (sym, n, len(names), time.time() - t0, out), flush=True)


if __name__ == "__main__":
    syms = sys.argv[1:] or ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]
    for s in syms:
        build(s)
