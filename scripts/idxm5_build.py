# M5 build: features M5 + contexte croise (panier) + calendrier, echantillonne 1/6
# 1 process numpy/pandas, RAM < 600 Mo. Sortie: work_idxm5/ds_<SYM>.npz
import os, sys, time, json
import numpy as np
import pandas as pd
from datetime import date, timedelta

ROOT = "C:/EAFarm"
OUT = os.path.join(ROOT, "work_idxm5")
os.makedirs(OUT, exist_ok=True)

SYMS = ["USA500IDXUSD","USATECHIDXUSD","USA30IDXUSD","DEUIDXEUR","FRAIDXEUR",
        "GBRIDXGBP","JPNIDXJPY","AUSIDXAUD","XAUUSD","ESPIDXEUR","EUSIDXEUR",
        "HKGIDXHKD","CHEIDXCHF","ITAIDXEUR","USSC2000IDXUSD"]
BASKET = ["USA500IDXUSD","USATECHIDXUSD","USA30IDXUSD","DEUIDXEUR","FRAIDXEUR",
          "GBRIDXGBP","JPNIDXJPY","AUSIDXAUD"]  # 8 indices actions
CTX_EXTRA = ["XAUUSD"]
STRIDE = 6
WARM = 10000
HMAX = 288

def load_raw(sym):
    parts = []
    d = os.path.join(ROOT, "duka_m5", sym)
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".csv"):
                yr = int(fn[:4])
                if yr >= 2013:  # 2012 partiel ignore
                    parts.append(os.path.join(d, fn))
    for sub in ("m5_2018", "m5_new"):
        p = os.path.join(ROOT, sub, f"bar_{sym}_M5.csv")
        if os.path.exists(p):
            parts.append(p)
    dfs = []
    for p in parts:
        df = pd.read_csv(p, usecols=["time","open","high","low","close","volume"],
                         dtype={"time":np.int64,"open":np.float64,"high":np.float64,
                                "low":np.float64,"close":np.float64,"volume":np.float64})
        dfs.append(df)
    df = pd.concat(dfs, ignore_index=True)
    df = df.sort_values("time").drop_duplicates("time")
    # nettoyage obligatoire: barres plates + barres quasi-plates (fills 2013-2014, range < 0.2 bp)
    df = df[df["high"] > df["low"]]
    rngpct = (df["high"] - df["low"]) / df["close"]
    df = df[rngpct >= 2e-5]
    return df.reset_index(drop=True)

def rmean(x, n):
    cs = np.cumsum(np.insert(np.nan_to_num(x, nan=0.0), 0, 0.0))
    out = np.full(len(x), np.nan)
    out[n-1:] = (cs[n:] - cs[:-n]) / n
    return out

def ema(x, span):
    return pd.Series(x).ewm(span=span, adjust=False).mean().to_numpy()

def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0)
    au = rmean(up, n); ad = rmean(dn, n)
    rs = au / np.where(ad <= 0, 1e-12, ad)
    return 100.0 - 100.0 / (1.0 + rs)

def roll_min(x, n):
    return pd.Series(x).rolling(n).min().to_numpy()
def roll_max(x, n):
    return pd.Series(x).rolling(n).max().to_numpy()
def roll_std(x, n):
    return pd.Series(x).rolling(n).std().to_numpy()

def htf_feats(t, o, h, l, c, P):
    bucket = (t // P).astype(np.int64)
    first = np.r_[0, np.where(np.diff(bucket) != 0)[0] + 1]
    last = np.r_[first[1:] - 1, len(t) - 1]
    bstart = bucket[first]
    ho = o[first]; hh = np.maximum.reduceat(h, first)
    hl = np.minimum.reduceat(l, first); hc = c[last]
    n = len(hc)
    ap = np.empty(n); ap[0] = hh[0]-hl[0]; ap[1:] = hc[:-1]
    tr = np.maximum.reduce([hh - hl, np.abs(hh - ap), np.abs(hl - ap)])
    atr = rmean(tr, 14); atr50 = rmean(tr, 50)
    ema50 = ema(hc, 50); ema200 = ema(hc, 200)
    mx = roll_max(hh, 21); mn = roll_min(hl, 21)
    pos21 = (hc - mn) / np.where(mx - mn <= 0, 1e-12, mx - mn)
    r14 = rsi(hc, 14)
    ret1 = np.full(n, np.nan); ret1[1:] = (hc[1:] - hc[:-1]) / atr[1:]
    d = {
        "rsi": r14,
        "atrr": atr / np.where(atr50 <= 0, np.nan, atr50),
        "pos21": pos21,
        "ret1_atr": ret1,
        "e50_200": (ema50 - ema200) / atr,
        "d_e200": (hc - ema200) / atr,
        "bull": (ema50 > ema200).astype(np.float64),
    }
    idx = np.searchsorted(bstart, bucket) - 1  # bucket precedent (derniere HTF cloturee)
    valid = idx >= 0
    ic = np.clip(idx, 0, n - 1)
    out = {}
    for k, v in d.items():
        arr = np.full(len(t), np.nan)
        arr[valid] = v[ic[valid]]
        out[k] = arr
    return out

# ---------------- US holidays ----------------
def easter(y):
    a = y % 19; b = y // 100; c = y % 100
    d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19*a + b - d - g + 15) % 30
    i = c // 4; k = c % 4
    l = (32 + 2*e + 2*i - h - k) % 7
    m = (a + 11*h + 22*l) // 451
    mo = (h + l - 7*m + 114) // 31
    da = ((h + l - 7*m + 114) % 31) + 1
    return date(y, mo, da)

def nth_weekday(y, m, wd, n):
    d = date(y, m, 1)
    cnt = 0
    while True:
        if d.weekday() == wd:
            cnt += 1
            if cnt == n: return d
        d += timedelta(days=1)

def last_weekday(y, m, wd):
    d = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
    while d.weekday() != wd:
        d -= timedelta(days=1)
    return d

def observed(d):
    if d.weekday() == 5: return d - timedelta(days=1)
    if d.weekday() == 6: return d + timedelta(days=1)
    return d

def us_holidays(y0, y1):
    s = set()
    for y in range(y0, y1 + 1):
        hs = [observed(date(y, 1, 1)), nth_weekday(y, 1, 0, 3), nth_weekday(y, 2, 0, 3),
              easter(y) - timedelta(days=2), last_weekday(y, 5, 0), observed(date(y, 7, 4)),
              nth_weekday(y, 9, 0, 1), nth_weekday(y, 11, 3, 4), observed(date(y, 12, 25))]
        if y >= 2022: hs.append(observed(date(y, 6, 19)))
        s.update(hs)
    return s

HOL = us_holidays(2013, 2026)

# ---------------- contexte: charger les closes du panier ----------------
print("loading basket closes...", flush=True)
BSTORE = {}
for s in BASKET + CTX_EXTRA:
    df = load_raw(s)
    BSTORE[s] = (df["time"].to_numpy(np.int64), df["close"].to_numpy(np.float64))
    print("  ", s, len(df), flush=True)

NAMES = None
def build_sym(sym):
    global NAMES
    t0 = time.time()
    df = load_raw(sym)
    t = df["time"].to_numpy(np.int64)
    o = df["open"].to_numpy(np.float64); h = df["high"].to_numpy(np.float64)
    l = df["low"].to_numpy(np.float64); c = df["close"].to_numpy(np.float64)
    v = df["volume"].to_numpy(np.float64)
    N = len(t)
    pc = np.empty(N); pc[0] = c[0]; pc[1:] = c[:-1]
    tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    atr = rmean(tr, 14); atr50 = rmean(tr, 50)
    atr = np.where(atr <= 0, np.nan, atr)
    atr50 = np.where(atr50 <= 0, np.nan, atr50)
    ret = lambda k: (c - np.r_[np.full(k, np.nan), c[:-k]]) / atr
    e20 = ema(c, 20); e50 = ema(c, 50); e200 = ema(c, 200)
    ma20 = rmean(c, 20); sd20 = roll_std(c, 20)
    mx20 = roll_max(h, 20); mn20 = roll_min(l, 20)
    mx50 = roll_max(h, 50); mn50 = roll_min(l, 50)
    mx100 = roll_max(h, 100); mn100 = roll_min(l, 100)
    r14 = rsi(c, 14)
    rng = np.where(h - l <= 0, np.nan, h - l)
    v20 = np.where(rmean(v, 20) <= 0, np.nan, rmean(v, 20))
    v50 = np.where(rmean(v, 50) <= 0, np.nan, rmean(v, 50))
    F = {}
    for k in (1, 2, 3, 5, 6, 12, 24, 48, 96, 288):
        F[f"ret{k}_atr"] = ret(k)
    F["ret1_bp"] = np.r_[np.nan, np.diff(c) / c[:-1] * 10000.0]
    F["atr_pct"] = atr / c * 10000.0
    F["atr_ratio50"] = atr / atr50
    F["atr_slope12"] = atr / np.r_[np.full(12, np.nan), atr[:-12]]
    F["rsi14"] = r14
    F["e20_atr"] = (c - e20) / atr
    F["e50_atr"] = (c - e50) / atr
    F["e200_atr"] = (c - e200) / atr
    F["e20_50_atr"] = (e20 - e50) / atr
    F["e50_200_atr"] = (e50 - e200) / atr
    F["bbpos20"] = (c - ma20) / np.where(sd20 <= 0, np.nan, 2 * sd20)
    F["bbw20_bp"] = 4 * sd20 / c * 10000.0
    F["pos21"] = (c - mn20) / np.where(mx20 - mn20 <= 0, np.nan, mx20 - mn20)
    F["pos51"] = (c - mn50) / np.where(mx50 - mn50 <= 0, np.nan, mx50 - mn50)
    F["pos101"] = (c - mn100) / np.where(mx100 - mn100 <= 0, np.nan, mx100 - mn100)
    F["dhh20"] = (mx20 - c) / atr
    F["dll20"] = (c - mn20) / atr
    F["dhh50"] = (mx50 - c) / atr
    F["dll50"] = (c - mn50) / atr
    F["dhh100"] = (mx100 - c) / atr
    F["dll100"] = (c - mn100) / atr
    F["body_atr"] = (c - o) / atr
    F["range_atr"] = (h - l) / atr
    F["uw_atr"] = (h - np.maximum(o, c)) / atr
    F["lw_atr"] = (np.minimum(o, c) - l) / atr
    F["cp"] = (c - l) / rng
    F["volr20"] = v / v20
    F["volr50"] = v / v50
    F["green"] = (c > o).astype(np.float64)
    # HTF
    m30 = htf_feats(t, o, h, l, c, 1800)
    for k in ("rsi", "atrr", "pos21", "ret1_atr", "e50_200"):
        F[f"m30_{k}"] = m30[k]
    h4 = htf_feats(t, o, h, l, c, 14400)
    for k in ("rsi", "atrr", "pos21", "ret1_atr", "e50_200", "d_e200", "bull"):
        F[f"h4_{k}"] = h4[k]

    # ---- sample indices
    idx = np.arange(WARM, N - HMAX, STRIDE)
    ts = t[idx]
    # calendrier
    dt = pd.to_datetime(ts, unit="s", utc=True)
    ctx = {}
    ctx["hour_sin"] = np.sin(2 * np.pi * dt.hour / 24.0)
    ctx["hour_cos"] = np.cos(2 * np.pi * dt.hour / 24.0)
    # trading day flags (mois debut/fin)
    all_dt = pd.to_datetime(t, unit="s", utc=True)
    dates = pd.Series(all_dt.date).drop_duplicates().sort_values().reset_index(drop=True)
    ddf = pd.DataFrame({"d": dates})
    ddf["ym"] = ddf["d"].map(lambda x: (x.year, x.month))
    gcount = ddf.groupby("ym").cumcount()
    gsize = ddf.groupby("ym")["d"].transform("size")
    first2 = set(ddf["d"][gcount < 2])
    last2 = set(ddf["d"][gcount >= gsize - 2])
    rows_d = idx  # placeholder
    # mois flag sur les dates echantillonnees
    dt_dates = pd.Series(dt.date)
    mflag = np.where(dt_dates.isin(first2), 1, np.where(dt_dates.isin(last2), -1, 0)).astype(np.int8)
    ushol = np.array([d in HOL for d in dt.date], dtype=np.int8)

    # ---- contexte croise (aux seuls timestamps echantillonnes)
    rets = {}
    for s in BASKET + CTX_EXTRA:
        tm, cm = BSTORE[s]
        pos_now = np.searchsorted(tm, ts, side="right") - 1
        for lb, tag in ((3600, "1h"), (14400, "4h"), (86400, "1d")):
            pos_b = np.searchsorted(tm, ts - lb, side="right") - 1
            ok = (pos_now >= 0) & (pos_b >= 0)
            r = np.full(len(ts), np.nan)
            r[ok] = np.log(cm[pos_now[ok]] / cm[pos_b[ok]]) * 10000.0
            rets[(s, tag)] = r
    M = len(BASKET)
    for tag in ("1h", "4h", "1d"):
        mat = np.vstack([rets[(s, tag)] for s in BASKET])  # M x n
        ctx[f"basket_ret_{tag}"] = np.nanmean(mat, axis=0)
        ctx[f"breadth_{tag}"] = np.nanmean(np.sign(mat), axis=0)
        ctx[f"basket_disp_{tag}"] = np.nanstd(mat, axis=0)
        ctx[f"basket_vol_{tag}"] = np.nanmean(np.abs(mat), axis=0)
    # RS = rendement propre - panier
    tm, cm = BSTORE[sym] if sym in BSTORE else (t, c)
    for lb, tag in ((3600, "1h"), (14400, "4h"), (86400, "1d")):
        pos_now = np.searchsorted(tm, ts, side="right") - 1
        pos_b = np.searchsorted(tm, ts - lb, side="right") - 1
        ok = (pos_now >= 0) & (pos_b >= 0)
        own = np.full(len(ts), np.nan)
        own[ok] = np.log(cm[pos_now[ok]] / cm[pos_b[ok]]) * 10000.0
        ctx[f"rs_{tag}"] = own - ctx[f"basket_ret_{tag}"]
    # paires
    u5 = rets[("USA500IDXUSD", "1h")]; ut = rets[("USATECHIDXUSD", "1h")]
    ctx["us_agree_1h"] = np.sign(u5) * np.sign(ut)
    ctx["us_diff_1h"] = ut - u5
    u5_4 = rets[("USA500IDXUSD", "4h")]; ut_4 = rets[("USATECHIDXUSD", "4h")]
    ctx["us_agree_4h"] = np.sign(u5_4) * np.sign(ut_4)
    ctx["us_diff_4h"] = ut_4 - u5_4
    xa = rets[("XAUUSD", "1h")]
    ctx["xau_us500_1h"] = xa - u5
    ctx["xau_us500_agree_1h"] = np.sign(xa) * np.sign(u5)
    ctx["usa500_ret_1h"] = u5
    ctx["usatech_ret_1h"] = ut
    ctx["xau_ret_1h"] = xa
    ctx["deu_ret_1h"] = rets[("DEUIDXEUR", "1h")]
    ctx["usa500_ret_4h"] = u5_4
    ctx["xau_ret_4h"] = rets[("XAUUSD", "4h")]

    names_full = list(F.keys())
    names_ctx = list(ctx.keys())
    names = names_full + names_ctx
    Xfull = np.vstack([F[k][idx] for k in names_full]).T
    Xctx = np.vstack([ctx[k] for k in names_ctx]).T
    X = np.hstack([Xfull, Xctx]).astype(np.float32)
    # targets
    fwd = lambda k: ((c[idx + k] - c[idx]) / atr[idx]).astype(np.float32)
    R12 = fwd(12); R48 = fwd(48); R96 = fwd(96); R288 = fwd(288)
    if NAMES is None:
        NAMES = names
    else:
        assert NAMES == names, "feature names mismatch"
    # lignes valides (features finies hors minute)
    keep = np.isfinite(X).all(axis=1) & np.isfinite(R12) & np.isfinite(R48) & np.isfinite(R96)
    # minute n'est pas une feature ML mais gardee comme info -> on la sort
    cal = {
        "year": dt.year.to_numpy().astype(np.int16),
        "month": dt.month.to_numpy().astype(np.int8),
        "day": dt.day.to_numpy().astype(np.int8),
        "hour": dt.hour.to_numpy().astype(np.int8),
        "dow": dt.dayofweek.to_numpy().astype(np.int8),
        "dom": dt.day.to_numpy().astype(np.int8),
        "mflag": mflag,
        "ushol": ushol,
    }
    np.savez_compressed(os.path.join(OUT, f"ds_{sym}.npz"),
        X=X[keep], feature_names=np.array(names),
        R12=R12[keep], R48=R48[keep], R96=R96[keep], R288=R288[keep],
        ts=ts[keep].astype(np.int64),
        **{k: v[keep] for k, v in cal.items()})
    print(f"{sym}: N={N} sampled={len(idx)} kept={keep.sum()} feats={len(names)} t={time.time()-t0:.1f}s", flush=True)

if __name__ == "__main__":
    which = sys.argv[1:] if len(sys.argv) > 1 else SYMS
    for s in which:
        build_sym(s)
    with open(os.path.join(OUT, "feature_names.json"), "w") as f:
        json.dump(NAMES, f)
    print("DONE")
