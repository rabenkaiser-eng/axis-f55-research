"""W2 reverse-from-oracle: build sampled feature+outcome dataset from duka_m5 indices.

For every M5 bar (close of bar i = decision time):
 - features computable at that close (numpy/pandas, pure vectorised)
 - forward outcome over H=48 bars (4h), entry = open[i+1]
   * MFE/MAE in ATR14 units (long and short)
   * oracle_L = MFE_L>=2 & MAE_L>=-1 ; oracle_S = mirror
   * R for TP in {2,3,4} ATR / SL 2.5 ATR (SL first when both touched same bar)
Sampling: every 4th bar (~72/day) to keep RAM < 2GB.
"""
import os, json, time
import numpy as np
import pandas as pd

ROOT = "C:/EAFarm/duka_m5"
OUT = "C:/EAFarm/repo_agent/work_idxw2"
os.makedirs(OUT, exist_ok=True)

SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD",
        "USA30IDXUSD", "HKGIDXHKD", "JPNIDXJPY", "EUSIDXEUR", "ESPIDXEUR",
        "CHEIDXCHF", "AUSIDXAUD", "GBRIDXGBP", "ITAIDXEUR"]
YEARS = [2013, 2014, 2015, 2016, 2017]
H = 48          # forward bars
SL_MULT = 2.5
TPS = (2.0, 3.0, 4.0)
STEP = 4        # sample every 4th bar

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


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


def load_sym(sym):
    parts = []
    for y in YEARS:
        f = os.path.join(ROOT, sym, "%d.csv" % y)
        if os.path.exists(f):
            d = pd.read_csv(f)
            if len(d):
                parts.append(d)
    if not parts:
        return None
    df = pd.concat(parts, ignore_index=True)
    df = df.drop_duplicates(subset="time").sort_values("time").reset_index(drop=True)
    # drop stale/flat bars (high==low): duka_m5 indices 2013-2014 are 20-50% stale fills
    # (flat price for hours outside session / missing data).  They zero out ATR/RSI.
    df = df[(df["high"] - df["low"]) > 0].reset_index(drop=True)
    return df


def htf_feats(t, o, h, l, c, block_sec):
    """Resample to HTF blocks, compute ema50/200, dist to ema200 in ATR, atr ratio.
    Returns per-M5-bar values using the LAST COMPLETED htf bar (no lookahead)."""
    bid = (t // block_sec)
    s = pd.DataFrame({"bid": bid, "o": o, "h": h, "l": l, "c": c})
    g = s.groupby("bid", sort=True)
    ho = g["o"].first().to_numpy()
    hh = g["h"].max().to_numpy()
    hl = g["l"].min().to_numpy()
    hc = g["c"].last().to_numpy()
    bkeys = g.size().index.to_numpy()
    nh = len(hc)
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
    # map to M5 bars: use previous completed block (bid - 1)
    pos = np.searchsorted(bkeys, bid, side="left") - 1
    def pick(arr):
        out = np.full(len(t), np.nan)
        ok = pos >= 0
        out[ok] = arr[pos[ok]]
        return out
    return pick(e50_200), pick(d_e200), pick(atr_ratio)


def build_sym(sym):
    df = load_sym(sym)
    if df is None:
        return None
    t = df["time"].to_numpy(np.int64)
    o = df["open"].to_numpy(np.float64)
    h = df["high"].to_numpy(np.float64)
    l = df["low"].to_numpy(np.float64)
    c = df["close"].to_numpy(np.float64)
    v = df["volume"].to_numpy(np.float64)
    n = len(c)
    if n < 500:
        return None
    sc = pd.Series(c)
    pc = np.roll(c, 1); pc[0] = c[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    atr = wilder(tr, 14)
    atr_mean50 = pd.Series(atr).rolling(50, min_periods=20).mean().to_numpy()
    atr_ratio = atr / np.maximum(atr_mean50, 1e-12)

    volm = pd.Series(v).rolling(20, min_periods=5).mean().to_numpy()
    volr20 = v / np.maximum(volm, 1e-12)
    volr20 = np.where(np.isfinite(volr20), np.clip(volr20, 0, 5), 1.0)

    # RSI14 Wilder
    d = np.diff(c, prepend=c[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = wilder(up, 14); ad = wilder(dn, 14)
    rsi = 100.0 - 100.0 / (1.0 + au / np.maximum(ad, 1e-12))

    # ADX14
    pdm = np.where(h - np.roll(h, 1) > np.roll(l, 1) - l, np.maximum(h - np.roll(h, 1), 0), 0.0)
    ndm = np.where(np.roll(l, 1) - l > h - np.roll(h, 1), np.maximum(np.roll(l, 1) - l, 0), 0.0)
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
    pri_hi20 = np.roll(hi20, 1); pri_hi20[:1] = hi20[:1]
    pri_lo20 = np.roll(lo20, 1); pri_lo20[:1] = lo20[:1]
    # proper prior-20 excl current: rolling(20).max().shift(1)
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
    # warmup mask (ema200 + rolling50)
    warm = np.zeros(n, dtype=bool)
    warm[260:] = True
    for col in range(F.shape[1]):
        warm &= np.isfinite(F[:, col])
    # clip extreme values (rsi/adx are 0..100 scales)
    F = np.clip(F, -100, 100)

    # ---------- forward outcomes ----------
    def pad48(x):
        return np.concatenate([x, np.full(H, np.nan)])
    hp = pad48(h); lp = pad48(l); cp = pad48(c)
    entry = np.concatenate([o[1:], [np.nan]])
    atr_s = np.maximum(atr, 1e-12)

    mfeL = np.zeros(n); maeL = np.zeros(n)
    mfeS = np.zeros(n); maeS = np.zeros(n)
    tp_idx = {k: np.full(n, H + 1, dtype=np.int16) for k in TPS}
    sl_idxL = np.full(n, H + 1, dtype=np.int16)
    tp_idxS = {k: np.full(n, H + 1, dtype=np.int16) for k in TPS}
    sl_idxS = np.full(n, H + 1, dtype=np.int16)
    closeH = cp[H:H + n]
    for k in range(1, H + 1):
        hi = hp[k:k + n]
        lo = lp[k:k + n]
        up_move = (hi - entry) / atr_s
        dn_move = (entry - lo) / atr_s
        mfeL = np.fmax(mfeL, up_move); maeL = np.fmin(maeL, -dn_move + 0.0)
        mfeS = np.fmax(mfeS, dn_move); maeS = np.fmin(maeS, -up_move + 0.0)
        for kk in TPS:
            m = (tp_idx[kk] == H + 1) & (hi >= entry + kk * atr_s)
            tp_idx[kk][m] = k
            m = (tp_idxS[kk] == H + 1) & (entry - lo >= kk * atr_s)
            tp_idxS[kk][m] = k
        m = (sl_idxL == H + 1) & (lo <= entry - SL_MULT * atr_s)
        sl_idxL[m] = k
        m = (sl_idxS == H + 1) & (hi >= entry + SL_MULT * atr_s)
        sl_idxS[m] = k

    def Rmat(tpidx, slidx):
        out = []
        for kk in TPS:
            ti = tpidx[kk]; si = slidx
            r = np.where(si <= ti, -1.0, kk / SL_MULT)
            neither = (ti > H) & (si > H)
            mtm = (closeH - entry) / (SL_MULT * atr_s)
            r = np.where(neither, mtm, r)
            # short direction mirror: handle outside
            out.append(r)
        return np.column_stack(out)
    RL = Rmat(tp_idx, sl_idxL)
    # short: pnl = -(close-entry); tp/sl already mirrored
    def RmatS(tpidx, slidx):
        out = []
        for kk in TPS:
            ti = tpidx[kk]; si = slidx
            r = np.where(si <= ti, -1.0, kk / SL_MULT)
            neither = (ti > H) & (si > H)
            mtm = (entry - closeH) / (SL_MULT * atr_s)
            r = np.where(neither, mtm, r)
            out.append(r)
        return np.column_stack(out)
    RS = RmatS(tp_idxS, sl_idxS)

    oraL = ((mfeL >= 2.0) & (maeL >= -1.0)).astype(np.float32)
    oraS = ((mfeS >= 2.0) & (maeS >= -1.0)).astype(np.float32)
    valid = warm & np.isfinite(entry) & np.isfinite(closeH) & (np.arange(n) % STEP == 0)
    valid &= (np.arange(n) < n - H - 1)
    idx = np.where(valid)[0]
    year = pd.to_datetime(t[idx], unit="s").year.to_numpy().astype(np.int16)
    return dict(
        F=F[idx], idx_year=year,
        oraL=oraL[idx], oraS=oraS[idx],
        RL=RL[idx].astype(np.float32), RS=RS[idx].astype(np.float32),
        mfeL=mfeL[idx].astype(np.float32), maeL=maeL[idx].astype(np.float32),
        mfeS=mfeS[idx].astype(np.float32), maeS=maeS[idx].astype(np.float32),
        time=t[idx].astype(np.int64),
    )


def main():
    t0 = time.time()
    cols = {k: [] for k in ["F", "year", "sym", "oraL", "oraS", "RL", "RS", "mfeL", "maeL", "mfeS", "maeS", "time"]}
    meta = {}
    for si, sym in enumerate(SYMS):
        t1 = time.time()
        r = build_sym(sym)
        if r is None:
            print("skip", sym); continue
        m = len(r["F"])
        cols["F"].append(r["F"])
        cols["year"].append(r["idx_year"])
        cols["sym"].append(np.full(m, si, dtype=np.uint8))
        for k in ["oraL", "oraS", "RL", "RS", "mfeL", "maeL", "mfeS", "maeS", "time"]:
            cols[k].append(r[k])
        meta[sym] = m
        print("%-16s rows=%7d  %.1fs" % (sym, m, time.time() - t1), flush=True)
    out = {k: np.concatenate(v) for k, v in cols.items()}
    np.savez(os.path.join(OUT, "dataset.npz"), **out)
    with open(os.path.join(OUT, "meta.json"), "w") as f:
        json.dump(dict(syms=SYMS, feat_names=FEAT_NAMES, rows=meta,
                       H=H, SL=SL_MULT, TPS=list(TPS), step=STEP), f, indent=1)
    print("TOTAL rows=%d  %.1fs" % (len(out["F"]), time.time() - t0))


if __name__ == "__main__":
    main()
