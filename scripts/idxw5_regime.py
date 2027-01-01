# W5 - combos x regime H4 (bull EMA50>EMA200, ATR ratio) + qq combos supplementaires
import numpy as np, glob
from scipy.signal import lfilter

ROOT = "C:/EAFarm/duka_m5"
OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]
COMBOS = [(9, 4, 29), (9, 4, 66), (9, 4, 8), (5, 4, 66), (9, 5, 5), (28, 9, 5),
          (14, 4, 29), (12, 4, 29), (20, 4, 29), (20, 4, 66), (9, 66, 8), (5, 4, 29)]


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
    return dict(c=bc, o=bo, h=bh, l=bl, atr=atr, a20=a20, a50=a50, a200=a200, atrr=atrr, rsi=rsi,
                hi20=hi20, lo20=lo20, rng=rng, pos21=pos21, pos50=pos50, bull=(a50 > a200).astype(float))


def cond(f, ids):
    c1 = f["c"]; h1 = f["h"]; l1 = f["l"]; o1 = f["o"]; atr = f["atr"]
    out = {}
    for i in ids:
        if i == 4: b = f["rsi"] < 35.0
        elif i == 5: b = f["rsi"] > 65.0
        elif i == 8: b = f["pos21"] < 0.25
        elif i == 9: b = f["pos21"] > 0.75
        elif i == 12: b = (f["a50"] > f["a200"]) & (l1 <= f["a20"]) & (c1 > f["a20"])
        elif i == 14: b = (f["a50"] > f["a200"]) & (l1 <= f["a50"]) & (c1 > f["a50"])
        elif i == 20:
            b = (f["a50"] > f["a200"]) & (f["rng"] >= 2 * atr) & \
                (c1 >= f["lo20"] + 0.21 * f["rng"]) & (c1 <= f["lo20"] + 0.38 * f["rng"])
        elif i == 28: b = c1 > f["hi20"]
        elif i == 29: b = c1 < f["lo20"]
        elif i == 66: b = f["pos50"] < 0.10
        else: raise ValueError(i)
        out[i] = np.nan_to_num(b.astype(bool))
    return out


def main():
    nC = len(COMBOS)
    # bins : 0=bull,1=bear x 0=base,1=atrr<0.8,2=0.8-1.2,3=>=1.2 ; plus bull only (H4) 0/1
    R = np.zeros((nC, 2, 3, 4))   # n, sumf1, hit, sumabs
    for s in SYMS:
        t, o, h, l, c, v = load_sym(s)
        n = len(t)
        pc = np.concatenate([[c[0]], c[:-1]])
        tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        atr = wavg(tr, 14); atr = np.where(atr > 0, atr, np.nan)
        f1 = np.full(n, np.nan); ok1 = np.zeros(n, bool)
        ok1[:n - 12] = (t[12:] - t[:n - 12]) <= 12 * 300 + 600
        f1[:n - 12] = np.where(ok1[:n - 12], (c[12:] - c[:n - 12]) / atr[:n - 12], np.nan)
        f1 = np.clip(f1, -10, 10); af1 = np.abs(f1)
        good = np.isfinite(f1)
        bt4, _, _, _, _ = resample(t, o, h, l, c, 14400)
        bt3, _, _, _, _ = resample(t, o, h, l, c, 1800)
        p4 = np.maximum(np.searchsorted(bt4, t // 14400) - 1, 0)
        p3 = np.maximum(np.searchsorted(bt3, t // 1800) - 1, 0)
        f4d = feats(t, o, h, l, c, 14400); f3d = feats(t, o, h, l, c, 1800); f5d = feats(t, o, h, l, c, 300)
        C4 = {k: v[p4] for k, v in cond(f4d, set(x[0] for x in COMBOS)).items()}
        C3 = {k: v[p3] for k, v in cond(f3d, set(x[1] for x in COMBOS)).items()}
        C5 = cond(f5d, set(x[2] for x in COMBOS))
        bull = f4d["bull"][p4]
        atrr5 = f5d["atrr"]
        # baseline (long, toutes barres) par regime
        for b in (0, 1):
            br = (bull > 0.5) if b == 1 else (bull <= 0.5)
            for a in range(3):
                if a == 0: am = atrr5 < 0.8
                elif a == 1: am = (atrr5 >= 0.8) & (atrr5 < 1.2)
                else: am = atrr5 >= 1.2
                mm = br & am & good
                R[nC - 1 if False else 0, b, a, 0] += 0  # noop
        for ci, (a, bl, r) in enumerate(COMBOS):
            m = C4[a] & C3[bl] & C5[r] & good
            for b in (0, 1):
                br = (bull > 0.5) if b == 1 else (bull <= 0.5)
                for aa in range(3):
                    if aa == 0: am = atrr5 < 0.8
                    elif aa == 1: am = (atrr5 >= 0.8) & (atrr5 < 1.2)
                    else: am = atrr5 >= 1.2
                    mm = m & br & am
                    R[ci, b, aa, 0] += mm.sum()
                    R[ci, b, aa, 1] += f1[mm].sum()
                    R[ci, b, aa, 2] += (f1[mm] > 0).sum()
                    R[ci, b, aa, 3] += af1[mm].sum()
        print("done", s, flush=True)
    np.savez_compressed(f"{OUT}/regime.npz", R=R, labels=np.array([f"{a}_{b}_{c}" for a, b, c in COMBOS]))
    print("saved")


if __name__ == "__main__":
    main()
