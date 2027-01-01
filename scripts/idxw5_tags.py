# W5 - stats des combos candidats (24 tags) par session et par symbole
import numpy as np, glob, json
from scipy.signal import lfilter

ROOT = "C:/EAFarm/duka_m5"
OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]
SESS = {0: None, 1: (7, 16), 2: (13, 21), 3: (0, 8), 4: (4, 22), 5: (7, 20),
        6: (8, 20), 7: (12, 22), 8: (13, 23), 9: (0, 12), 10: (6, 14),
        11: (14, 20), 12: (8, 18), 13: (0, 9), 14: "16-2", 15: (6, 21), 16: "!=21"}

# combos candidats (look H4, look2 M30, rev M5)
COMBOS = [
    (5, 5, 5, "mom triple RSI>65"),
    (11, 5, 5, "H4 >EMA200+1ATR, M30/M5 RSI>65"),
    (9, 5, 5, "H4 pos21>0.75, M30/M5 RSI>65"),
    (28, 5, 5, "H4 breakout20, M30/M5 RSI>65"),
    (5, 9, 5, "H4 RSI>65, M30 pos21>0.75, M5 RSI>65"),
    (5, 64, 5, "H4 RSI>65, M30 rng<0.75atr, M5 RSI>65"),
    (5, 5, 54, "H4/M30 RSI>65 + M5 bande 2sig reentry"),
    (5, 5, 8, "H4/M30 RSI>65 + M5 pos21<0.25"),
    (5, 5, 29, "H4/M30 RSI>65 + M5 plus-bas 20 barres"),
    (11, 5, 54, "H4 >EMA200+1ATR, M30 RSI>65, M5 2sig"),
    (10, 5, 5, "H4 <EMA200-1ATR, M30/M5 RSI>65"),
    (0, 5, 5, "H4 atrr>1.25, M30/M5 RSI>65"),
    (10, 0, 54, "H4 oversold, M30 atrr>1.25, M5 2sig"),
    (10, 54, 54, "H4 oversold, M30 2sig, M5 2sig"),
    (20, 1, 54, "H4 bull retrace 21-38%, M30 atrr<0.75, M5 2sig"),
    (14, 1, 54, "H4 bull pullback EMA50, M30 atrr<0.75, M5 2sig"),
    (54, 0, 54, "H4 2sig, M30 atrr>1.25, M5 2sig"),
    (54, 54, 54, "triple 2sig"),
    (5, 66, 5, "H4 RSI>65, M30 pos50<0.10, M5 RSI>65"),
    (5, 5, 9, "H4/M30 RSI>65 + M5 pos21>0.75"),
    (28, 9, 5, "H4 breakout20, M30 pos21>0.75, M5 RSI>65"),
    (54, 5, 5, "H4 2sig, M30/M5 RSI>65"),
    (10, 5, 54, "H4 oversold, M30 RSI>65, M5 2sig"),
    (20, 5, 5, "H4 bull retrace, M30/M5 RSI>65"),
]
IDX = {}
for i, (a, b, c, lab) in enumerate(COMBOS):
    for k in (a, b, c):
        IDX.setdefault(k, None)


def load_sym(s):
    fs = sorted(glob.glob(f"{ROOT}/{s}/*.csv"))
    d = np.vstack([np.loadtxt(f, delimiter=",", skiprows=1) for f in fs])
    t = d[:, 0].astype(np.int64)
    o = np.argsort(t, kind="mergesort"); d = d[o]; t = t[o]
    keep = np.ones(len(t), bool); keep[1:] = t[1:] != t[:-1]
    d = d[keep]; t = t[keep]
    keep = d[:, 2] > d[:, 3]
    return t[keep], d[keep, 1], d[keep, 2], d[keep, 3], d[keep, 4], d[keep, 5]


def ema(x, n):
    a = 2.0 / (n + 1.0)
    return lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])[0]


def wavg(x, k):
    """moyenne glissante CAUSALE : out[i] = mean(x[i-k+1..i]) (les k dernieres valeurs)"""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    cs = np.cumsum(np.r_[0.0, x])
    out[k - 1:] = (cs[k:] - cs[:-k]) / k
    return out


def resample(t, o, h, l, c, sec):
    b = t // sec
    first = np.concatenate([[0], np.where(b[1:] != b[:-1])[0] + 1])
    last = np.concatenate([first[1:] - 1, [len(b) - 1]])
    return b[first], o[first], np.maximum.reduceat(h, first), np.minimum.reduceat(l, first), c[last]


def feats(t, o, h, l, c, sec):
    bt, bo, bh, bl, bc = resample(t, o, h, l, c, sec)
    n = len(bt)
    pc = np.concatenate([[bc[0]], bc[:-1]])
    tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
    atr = wavg(tr, 14); atr = np.where(atr > 0, atr, np.nan)
    a20 = ema(bc, 20); a50 = ema(bc, 50); a200 = ema(bc, 200)
    atrr = atr / np.maximum(wavg(tr, 50), 1e-12)
    dd = np.diff(bc, prepend=bc[0])
    up = np.where(dd > 0, dd, 0.0); dn = np.where(dd < 0, -dd, 0.0)
    mu = wavg(up, 14); md = wavg(dn, 14)
    rsi = 100 - 100 / (1 + mu / np.maximum(md, 1e-12))
    hi20 = np.full(n, -1e9); lo20 = np.full(n, 1e9)
    for k in range(1, 21):
        hi20[k:] = np.maximum(hi20[k:], bh[:-k]); lo20[k:] = np.minimum(lo20[k:], bl[:-k])
    rng = hi20 - lo20
    pos21 = (bc - lo20) / np.maximum(rng, 1e-12)
    hi50 = np.full(n, -1e9); lo50 = np.full(n, 1e9)
    for k in range(1, 51):
        hi50[k:] = np.maximum(hi50[k:], bh[:-k]); lo50[k:] = np.minimum(lo50[k:], bl[:-k])
    pos50 = (bc - lo50) / np.maximum(hi50 - lo50, 1e-12)
    e34 = ema(bc, 34); m34 = wavg(bc, 34)
    s34 = np.sqrt(np.maximum(wavg(bc * bc, 34) - m34 * m34, 1e-12))
    def lag(x, k=1):
        return np.concatenate([np.full(k, x[0]), x[:-k]])
    return dict(c=bc, o=bo, h=bh, l=bl, atr=atr, a20=a20, a50=a50, a200=a200, atrr=atrr, rsi=rsi,
                hi20=hi20, lo20=lo20, rng=rng, pos21=pos21, pos50=pos50, e34=e34, s34=s34,
                c_2=lag(bc, 1), e34_2=lag(e34, 1), s34_2=lag(s34, 1))


def cond(f, ids):
    c1 = f["c"]; c2 = f["c_2"]; h1 = f["h"]; l1 = f["l"]; o1 = f["o"]; atr = f["atr"]
    out = {}
    for i in ids:
        if i == 0: b = f["atrr"] > 1.25
        elif i == 1: b = f["atrr"] < 0.75
        elif i == 5: b = f["rsi"] > 65.0
        elif i == 8: b = f["pos21"] < 0.25
        elif i == 9: b = f["pos21"] > 0.75
        elif i == 10: b = (c1 - f["a200"]) / atr < -1.0
        elif i == 11: b = (c1 - f["a200"]) / atr > 1.0
        elif i == 14: b = (f["a50"] > f["a200"]) & (l1 <= f["a50"]) & (c1 > f["a50"])
        elif i == 20:
            b = (f["a50"] > f["a200"]) & (f["rng"] >= 2 * atr) & \
                (c1 >= f["lo20"] + 0.21 * f["rng"]) & (c1 <= f["lo20"] + 0.38 * f["rng"])
        elif i == 28: b = c1 > f["hi20"]
        elif i == 29: b = c1 < f["lo20"]
        elif i == 54: b = (c2 < f["e34_2"] - 2 * f["s34_2"]) & (c1 > f["e34"] - 2 * f["s34"])
        elif i == 64: b = (h1 - l1) > 1.25 * atr
        elif i == 66: b = f["pos50"] < 0.10
        else: raise ValueError(i)
        out[i] = np.nan_to_num(b.astype(bool)) & np.isfinite(atr)
    return out


def main():
    nC = len(COMBOS)
    sess_acc = np.zeros((nC, 7, 17))    # n, sumf1, sumf4, sumf8, sumabs, nf4, nf8
    sym_acc = np.zeros((nC, len(SYMS), 4))  # n, sumf1, sumabs, years_span_count
    hour_acc = np.zeros((nC, 5, 24))
    years = 5.0
    for si, s in enumerate(SYMS):
        t, o, h, l, c, v = load_sym(s)
        n = len(t)
        pc = np.concatenate([[c[0]], c[:-1]])
        tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        atr = wavg(tr, 14); atr = np.where(atr > 0, atr, np.nan)
        f1 = np.full(n, np.nan); f4 = np.full(n, np.nan); f8 = np.full(n, np.nan)
        ok1 = np.zeros(n, bool); ok4 = np.zeros(n, bool)
        ok1[:n - 12] = (t[12:] - t[:n - 12]) <= 12 * 300 + 600
        ok4[:n - 48] = (t[48:] - t[:n - 48]) <= 48 * 300 + 1200
        f1[:n - 12] = np.where(ok1[:n - 12], (c[12:] - c[:n - 12]) / atr[:n - 12], np.nan)
        f4[:n - 48] = np.where(ok4[:n - 48], (c[48:] - c[:n - 48]) / atr[:n - 48], np.nan)
        f8[:n - 96] = (c[96:] - c[:n - 96]) / atr[:n - 96]
        f1 = np.clip(f1, -10, 10); f4 = np.clip(f4, -10, 10); f8 = np.clip(f8, -10, 10)
        af1 = np.abs(f1)
        hour = ((t // 3600) % 24).astype(np.int8)
        good = np.isfinite(f1)
        f4z = np.where(np.isfinite(f4), f4, 0.0); f8z = np.where(np.isfinite(f8), f8, 0.0)
        ok4m = np.isfinite(f4); ok8m = np.isfinite(f8)
        bt4, _, _, _, _ = resample(t, o, h, l, c, 14400)
        bt3, _, _, _, _ = resample(t, o, h, l, c, 1800)
        p4 = np.maximum(np.searchsorted(bt4, t // 14400) - 1, 0)
        p3 = np.maximum(np.searchsorted(bt3, t // 1800) - 1, 0)
        f4d = feats(t, o, h, l, c, 14400); f3d = feats(t, o, h, l, c, 1800); f5d = feats(t, o, h, l, c, 300)
        c4all = cond(f4d, set(x[0] for x in COMBOS))
        c3all = cond(f3d, set(x[1] for x in COMBOS))
        c5all = cond(f5d, set(x[2] for x in COMBOS))
        C4 = {k: v[p4] for k, v in c4all.items()}
        C3 = {k: v[p3] for k, v in c3all.items()}
        for ci, (a, b, r, lab) in enumerate(COMBOS):
            m = C4[a] & C3[b] & c5all[r] & good
            nm = int(m.sum())
            if nm == 0:
                continue
            sym_acc[ci, si, 0] = nm
            sym_acc[ci, si, 1] = f1[m].sum()
            sym_acc[ci, si, 2] = af1[m].sum()
            v = [nm, f1[m].sum(), f4z[m].sum(), f8z[m].sum(), af1[m].sum(),
                 int((ok4m & m).sum()), int((ok8m & m).sum())]
            for s_ in range(17):
                hm = (np.arange(24) >= (SESS[s_][0] if isinstance(SESS[s_], tuple) else 0)) & \
                     (np.arange(24) < (SESS[s_][1] if isinstance(SESS[s_], tuple) else 24)) \
                    if isinstance(SESS[s_], tuple) else (
                        np.ones(24, bool) if SESS[s_] is None else
                        ((np.arange(24) != 21) if SESS[s_] == "!=21" else ((np.arange(24) >= 16) | (np.arange(24) < 2))))
                ms = m & hm[hour]
                sess_acc[ci, 0, s_] += ms.sum()
                sess_acc[ci, 1, s_] += f1[ms].sum()
                sess_acc[ci, 2, s_] += f4z[ms].sum()
                sess_acc[ci, 3, s_] += f8z[ms].sum()
                sess_acc[ci, 4, s_] += af1[ms].sum()
                sess_acc[ci, 5, s_] += (ok4m & ms).sum()
                sess_acc[ci, 6, s_] += (ok8m & ms).sum()
            hour_acc[ci, 0] += np.bincount(hour[m], minlength=24)
            hour_acc[ci, 1] += np.bincount(hour[m], weights=f1[m], minlength=24)
            hour_acc[ci, 2] += np.bincount(hour[m], weights=f4z[m], minlength=24)
            hour_acc[ci, 3] += np.bincount(hour[m], weights=f8z[m], minlength=24)
            hour_acc[ci, 4] += np.bincount(hour[m], weights=af1[m], minlength=24)
        print("done", s, flush=True)
    np.savez_compressed(f"{OUT}/tags.npz", sess=sess_acc, sym=sym_acc, hour=hour_acc,
                        labels=np.array([f"{a}_{b}_{r}" for a, b, r, _ in COMBOS]),
                        desc=np.array([d for _, _, _, d in COMBOS]))
    print("saved")


if __name__ == "__main__":
    main()
