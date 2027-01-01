# W5 - conditions gCond (proxy fidele des ids utilises) + grille combos x session
# Convention : pour chaque barre TF j = "derniere barre CLOTUREE", on calcule la condition
# telle que gCond la voit (c1=iClose(tf,1) -> c[j], etc.). Mapping vers M5 :
#   H4/M30 : j = bucket(b) - 1 ;  M5 : j = i (barre i = derniere barre cloturee)
import numpy as np, os, glob, json
from scipy.signal import lfilter

ROOT = "C:/EAFarm/duka_m5"
OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]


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


def resample(t, o, h, l, c, sec):
    b = t // sec
    first = np.concatenate([[0], np.where(b[1:] != b[:-1])[0] + 1])
    last = np.concatenate([first[1:] - 1, [len(b) - 1]])
    return b[first], o[first], np.maximum.reduceat(h, first), np.minimum.reduceat(l, first), c[last]


def wavg(x, k):
    """moyenne glissante CAUSALE : out[i] = mean(x[i-k+1..i]) (les k dernieres valeurs)"""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    cs = np.cumsum(np.r_[0.0, x])
    out[k - 1:] = (cs[k:] - cs[:-k]) / k
    return out


def feats(t, o, h, l, c, sec):
    """indicateurs par barre TF ; index j = derniere barre CLOTUREE."""
    bt, bo, bh, bl, bc = resample(t, o, h, l, c, sec)
    n = len(bt)
    pc = np.concatenate([[bc[0]], bc[:-1]])
    tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
    atr = wavg(tr, 14)
    atr = np.where(atr > 0, atr, np.nan)
    a20 = ema(bc, 20); a50 = ema(bc, 50); a200 = ema(bc, 200)
    atr50 = wavg(tr, 50)
    d = np.diff(bc, prepend=bc[0])
    up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0)
    mu = wavg(up, 14); md = wavg(dn, 14)
    rsi = 100 - 100 / (1 + mu / np.maximum(md, 1e-12))
    hi20 = np.full(n, -1e9); lo20 = np.full(n, 1e9)
    for k in range(1, 21):
        hi20[k:] = np.maximum(hi20[k:], bh[:-k])
        lo20[k:] = np.minimum(lo20[k:], bl[:-k])
    rng = hi20 - lo20
    pos21 = (bc - lo20) / np.maximum(rng, 1e-12)
    e34 = ema(bc, 34)
    m34 = wavg(bc, 34); v34 = wavg(bc * bc, 34) - m34 * m34
    s34 = np.sqrt(np.maximum(v34, 1e-12))
    def lag(x, k=1):
        return np.concatenate([np.full(k, x[0]), x[:-k]])
    return dict(c=bc, o=bo, h=bh, l=bl, atr=atr, a20=a20, a50=a50, a200=a200,
                atrr=atr / np.maximum(atr50, 1e-12), rsi=rsi,
                hi20=hi20, lo20=lo20, rng=rng, pos21=pos21, e34=e34, s34=s34,
                c_2=lag(bc, 1), c_4=lag(bc, 3), atr_2=lag(atr, 1),
                a20_2=lag(a20, 1), a50_2=lag(a50, 1), a200_2=lag(a200, 1),
                e34_2=lag(e34, 1), s34_2=lag(s34, 1))


def cond_tf(f, ids):
    c1 = f["c"]; c2 = f["c_2"]; c4 = f["c_4"]
    h1 = f["h"]; l1 = f["l"]; o1 = f["o"]
    atr = f["atr"]
    out = {}
    for i in ids:
        if i == 0: b = f["atrr"] > 1.25
        elif i == 1: b = f["atrr"] < 0.75
        elif i == 4: b = f["rsi"] < 35.0
        elif i == 5: b = f["rsi"] > 65.0
        elif i == 8: b = f["pos21"] < 0.25
        elif i == 9: b = f["pos21"] > 0.75
        elif i == 10: b = (c1 - f["a200"]) / atr < -1.0
        elif i == 11: b = (c1 - f["a200"]) / atr > 1.0
        elif i == 12: b = (f["a50"] > f["a200"]) & (l1 <= f["a20"]) & (c1 > f["a20"])
        elif i == 13: b = (f["a50"] < f["a200"]) & (h1 >= f["a20"]) & (c1 < f["a20"])
        elif i == 14: b = (f["a50"] > f["a200"]) & (l1 <= f["a50"]) & (c1 > f["a50"])
        elif i == 15: b = (f["a50"] < f["a200"]) & (h1 >= f["a50"]) & (c1 < f["a50"])
        elif i == 16: b = (l1 < f["lo20"]) & (c1 > f["lo20"])
        elif i == 17: b = (h1 > f["hi20"]) & (c1 < f["hi20"])
        elif i == 20:
            b = (f["a50"] > f["a200"]) & (f["rng"] >= 2 * atr) & \
                (c1 >= f["lo20"] + 0.21 * f["rng"]) & (c1 <= f["lo20"] + 0.38 * f["rng"])
        elif i == 21:
            b = (f["a50"] < f["a200"]) & (f["rng"] >= 2 * atr) & \
                (c1 >= f["lo20"] + 0.62 * f["rng"]) & (c1 <= f["lo20"] + 0.79 * f["rng"])
        elif i == 26: b = (c1 - o1) > 1.5 * atr
        elif i == 27: b = (c1 - o1) < -1.5 * atr
        elif i in (28, 30): b = c1 > f["hi20"]
        elif i in (29, 31): b = c1 < f["lo20"]
        elif i == 40: b = (c1 > c4) & (c1 > o1)
        elif i == 41: b = (c1 < c4) & (c1 < o1)
        elif i == 54: b = (c2 < f["e34_2"] - 2 * f["s34_2"]) & (c1 > f["e34"] - 2 * f["s34"])
        elif i == 55: b = (c2 > f["e34_2"] + 2 * f["s34_2"]) & (c1 < f["e34"] + 2 * f["s34"])
        elif i == 64: b = (h1 - l1) > 1.25 * atr
        elif i == 65: b = (h1 - l1) < 0.75 * atr
        elif i == 66: b = f["pos21"] < 0.10
        elif i == 67: b = f["pos21"] > 0.90
        else: raise ValueError(i)
        out[i] = np.nan_to_num(b.astype(bool)) & np.isfinite(atr)
    return out


LOOKS = [10, 14, 20, 26, 28, 54, 55, 11, 12, 4, 5, 8, 9, 0, 1]
LOOK2S = [0, 1, 8, 9, 16, 28, 54, 55, 64, 66, 4, 5]
REVS = [54, 55, 4, 5, 8, 9, 28, 29, 64, 66, 67, 26, 27]


def main():
    marg = {}
    combo_hour = {}
    baseline = {}
    for si, s in enumerate(SYMS):
        t, o, h, l, c, v = load_sym(s)
        n = len(t)
        pc = np.concatenate([[c[0]], c[:-1]])
        tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        atr = wavg(tr, 14)
        atr = np.where(atr > 0, atr, np.nan)
        f1 = np.full(n, np.nan); f4 = np.full(n, np.nan); f8 = np.full(n, np.nan)
        ok1 = np.zeros(n, bool); ok4 = np.zeros(n, bool); ok8 = np.zeros(n, bool)
        ok1[:n - 12] = (t[12:] - t[:n - 12]) <= 12 * 300 + 600
        ok4[:n - 48] = (t[48:] - t[:n - 48]) <= 48 * 300 + 1200
        ok8[:n - 96] = (t[96:] - t[:n - 96]) <= 96 * 300 + 2400
        f1[:n - 12] = np.where(ok1[:n - 12], (c[12:] - c[:n - 12]) / atr[:n - 12], np.nan)
        f4[:n - 48] = np.where(ok4[:n - 48], (c[48:] - c[:n - 48]) / atr[:n - 48], np.nan)
        f8[:n - 96] = np.where(ok8[:n - 96], (c[96:] - c[:n - 96]) / atr[:n - 96], np.nan)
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
        f4d = feats(t, o, h, l, c, 14400)
        f3d = feats(t, o, h, l, c, 1800)
        f5d = feats(t, o, h, l, c, 300)
        C4 = {k: v[p4] for k, v in cond_tf(f4d, LOOKS).items()}
        C3 = {k: v[p3] for k, v in cond_tf(f3d, LOOK2S).items()}
        C5 = cond_tf(f5d, REVS)        # longueur = nb barres M5, aligne sur barre i
        # baseline par heure
        ba = np.zeros((7, 24))
        ba[0] = np.bincount(hour[good], minlength=24)
        ba[1] = np.bincount(hour[good], weights=f1[good], minlength=24)
        ba[2] = np.bincount(hour[good], weights=f4z[good], minlength=24)
        ba[3] = np.bincount(hour[good], weights=f8z[good], minlength=24)
        ba[4] = np.bincount(hour[good], weights=af1[good], minlength=24)
        ba[5] = np.bincount(hour[good], weights=(ok4m & good)[good].astype(float), minlength=24)
        ba[6] = np.bincount(hour[good], weights=(ok8m & good)[good].astype(float), minlength=24)
        baseline[s] = ba

        def acc(D, key, mm):
            a = D.get(key)
            if a is None:
                a = np.zeros((7, 24)); D[key] = a
            a[0] += np.bincount(hour[mm], minlength=24)
            a[1] += np.bincount(hour[mm], weights=f1[mm], minlength=24)
            a[2] += np.bincount(hour[mm], weights=f4z[mm], minlength=24)
            a[3] += np.bincount(hour[mm], weights=f8z[mm], minlength=24)
            a[4] += np.bincount(hour[mm], weights=af1[mm], minlength=24)
            a[5] += np.bincount(hour[mm], weights=(ok4m & mm)[mm].astype(float), minlength=24)
            a[6] += np.bincount(hour[mm], weights=(ok8m & mm)[mm].astype(float), minlength=24)

        for tag, D in (("H4", C4), ("M30", C3), ("M5", C5)):
            for k, m in D.items():
                acc(marg, f"{tag}_{k}", m & good)
        for lk in LOOKS:
            for l2 in LOOK2S:
                base = C4[lk] & C3[l2] & good
                for rv in REVS:
                    m = base & C5[rv]
                    if m.any():
                        acc(combo_hour, f"{lk}_{l2}_{rv}", m)
        print("sym done", s, "good", int(good.sum()), flush=True)
    np.savez_compressed(f"{OUT}/conds.npz",
        marg_keys=np.array(list(marg.keys())), marg=np.array([marg[k] for k in marg]),
        combo_keys=np.array(list(combo_hour.keys())), combo=np.array([combo_hour[k] for k in combo_hour]),
        base=np.array([baseline[s] for s in SYMS]))
    print("saved conds", len(marg), len(combo_hour))


if __name__ == "__main__":
    main()
