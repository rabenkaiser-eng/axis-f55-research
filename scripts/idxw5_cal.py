# W5 - calendrier indices depuis duka_m5 (2012-2017 seulement)
# numpy pur, 1 process. Sort table npz + matrices de correlation.
import numpy as np, os, glob, json

ROOT = "C:/EAFarm/duka_m5"
OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
os.makedirs(OUT, exist_ok=True)

SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]


def load_sym(s):
    fs = sorted(glob.glob(f"{ROOT}/{s}/*.csv"))
    arrs = []
    for f in fs:
        d = np.loadtxt(f, delimiter=",", skiprows=1)
        if d.ndim == 1:
            d = d[None, :]
        arrs.append(d)
    d = np.vstack(arrs)
    t = d[:, 0].astype(np.int64)
    o = np.argsort(t, kind="mergesort")
    d = d[o]; t = t[o]
    keep = np.ones(len(t), bool)
    keep[1:] = t[1:] != t[:-1]
    d = d[keep]; t = t[keep]
    keep = d[:, 2] > d[:, 3]          # virer barres plates (filler)
    d = d[keep]; t = t[keep]
    return t, d[:, 1], d[:, 2], d[:, 3], d[:, 4], d[:, 5]


def ema(x, n):
    a = 2.0 / (n + 1.0)
    out = np.empty_like(x)
    e = x[0]; out[0] = e
    for i in range(1, len(x)):
        e = e + a * (x[i] - e)
        out[i] = e
    return out


def wavg(x, k):
    """moyenne glissante CAUSALE : out[i] = mean(x[i-k+1..i])"""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    cs = np.cumsum(np.r_[0.0, x])
    out[k - 1:] = (cs[k:] - cs[:-k]) / k
    return out


def resample(t, o, h, l, c, sec):
    b = t // sec
    first_idx = np.concatenate([[0], np.where(b[1:] != b[:-1])[0] + 1])
    last_idx = np.concatenate([first_idx[1:] - 1, [len(b) - 1]])
    ub = b[first_idx]
    return ub, o[first_idx], np.maximum.reduceat(h, first_idx), \
        np.minimum.reduceat(l, first_idx), c[last_idx], first_idx, last_idx


def year_of(day):
    return np.where(day < 15706, 2012, np.where(day < 16071, 2013, np.where(day < 16436, 2014,
            np.where(day < 16801, 2015, np.where(day < 17167, 2016, np.where(day < 17532, 2017,
            np.where(day < 17897, 2018, 2019)))))))


def main():
    rows = []
    meta = {}
    gaprec = []
    dclose = {}
    hclose = {}
    for si, s in enumerate(SYMS):
        t, o, h, l, c, v = load_sym(s)
        n = len(t)
        pc = np.concatenate([[c[0]], c[:-1]])
        tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        atr = wavg(tr, 14)
        atr[atr <= 0] = np.nan
        atrpct = atr / c
        atr_ratio = atr / np.maximum(wavg(np.nan_to_num(atr), 50), 1e-12)
        # H4
        bu, bo, bh, bl, bc, _, _ = resample(t, o, h, l, c, 14400)
        e20 = ema(bc, 20); e50 = ema(bc, 50); e200 = ema(bc, 200)
        bi = np.searchsorted(bu, t // 14400)
        pv = np.maximum(bi - 1, 0)
        bull = e50[pv] > e200[pv]
        # M30 : close vs EMA200 M30 (proxy de tendance M30)
        b3, o3, h3, l3, c3, _, _ = resample(t, o, h, l, c, 1800)
        e30_200 = ema(c3, 200)
        i3 = np.searchsorted(b3, t // 1800)
        p3 = np.maximum(i3 - 1, 0)
        brk30 = c > e30_200[p3]
        # forward returns
        # fwd returns GAP-SAFE (fenetre continue en temps : pas de saut de session)
        f1 = np.full(n, np.nan); f4 = np.full(n, np.nan); f8 = np.full(n, np.nan)
        ok1 = np.zeros(n, bool); ok4 = np.zeros(n, bool); ok8 = np.zeros(n, bool)
        ok1[:n - 12] = (t[12:] - t[:n - 12]) <= 12 * 300 + 600
        ok4[:n - 48] = (t[48:] - t[:n - 48]) <= 48 * 300 + 1200
        ok8[:n - 96] = True   # f8 = 96 barres sans contrainte de gap (comme le EA qui tient overnight)
        f1[:n - 12] = np.where(ok1[:n - 12], (c[12:] - c[:n - 12]) / atr[:n - 12], np.nan)
        f4[:n - 48] = np.where(ok4[:n - 48], (c[48:] - c[:n - 48]) / atr[:n - 48], np.nan)
        f8[:n - 96] = np.where(ok8[:n - 96], (c[96:] - c[:n - 96]) / atr[:n - 96], np.nan)
        # gaps de session (barre i -> i+1 avec trou > 15 min) : rendement overnight
        gap = np.zeros(n); gap[:-1] = (t[1:] - t[:-1]) > 900
        gret = np.full(n, np.nan)
        gret[:-1] = np.where(gap[:-1], (c[1:] - c[:-1]) / np.maximum(atr[:-1], 1e-12), np.nan)
        idxg = np.where(gap)[0]
        if len(idxg):
            ix2 = np.minimum(idxg + 1, n - 1)
            gaprec.append(np.stack([np.full(len(idxg), si, float),
                                    ((t[idxg] // 3600) % 24).astype(float),
                                    ((t[ix2] // 3600) % 24).astype(float),
                                    ((t[ix2] - t[idxg]) // 60).astype(float),
                                    np.clip(gret[idxg], -10, 10)], axis=1))
        hour = (t // 3600) % 24
        day = t // 86400
        yrs = year_of(day)
        meta[s] = dict(n=n, y0=int(yrs[0]), y1=int(yrs[-1]), t0=int(t[0]), t1=int(t[-1]))
        f1 = np.clip(f1, -10, 10); f4 = np.clip(f4, -10, 10); f8 = np.clip(f8, -10, 10)
        key = day * 24 + hour
        uk, inv = np.unique(key, return_inverse=True)
        cnt = np.bincount(inv)
        def grp(x):
            ok = np.isfinite(x)
            s1 = np.bincount(inv[ok], weights=x[ok], minlength=len(uk))
            c1 = np.bincount(inv[ok], minlength=len(uk))
            return np.where(c1 > 0, s1 / np.maximum(c1, 1), np.nan)
        uday = (uk // 24).astype(np.int32)
        uhour = (uk % 24).astype(np.int8)
        uyear = year_of(uday).astype(np.int16)
        udow = ((uday + 3) % 7).astype(np.int8)
        rows.append(dict(s=si, hour=uhour, day=uday, year=uyear, dow=udow,
                         n=cnt.astype(np.int32), f1=grp(f1), f4=grp(f4), f8=grp(f8),
                         absf=grp(np.abs(f1)), atr=grp(atrpct), atrr=grp(atr_ratio),
                         bull=grp(bull.astype(float)), brk=grp(brk30.astype(float))))
        # daily closes et H1 closes
        bd, od, hd, ld, cd, _, _ = resample(t, o, h, l, c, 86400)
        dclose[s] = (bd, cd)
        bh1, oh1, hh1, lh1, ch1, _, _ = resample(t, o, h, l, c, 3600)
        hclose[s] = (bh1, ch1)
        print("done", s, meta[s], flush=True)

    allr = {}
    for k in ["hour", "day", "year", "dow", "n", "f1", "f4", "f8", "absf", "atr", "atrr", "bull", "brk"]:
        allr[k] = np.concatenate([r[k] for r in rows])
    allr["sym"] = np.concatenate([np.full(len(r["hour"]), r["s"], dtype=np.int8) for r in rows])
    np.savez_compressed(f"{OUT}/table.npz", **allr)
    json.dump({"syms": SYMS, "meta": meta}, open(f"{OUT}/meta.json", "w"), indent=1)

    # correlation daily et H1
    for name, dc in (("daily", dclose), ("h1", hclose)):
        common = None
        for s in SYMS:
            b = set(dc[s][0].tolist())
            common = b if common is None else (common & b)
        common = sorted(common)
        kk = np.array(common)
        R = np.full((len(SYMS), len(kk)), np.nan)
        for i, s in enumerate(SYMS):
            b, cl = dc[s]
            mp = dict(zip(b.tolist(), cl.tolist()))
            v = np.array([mp[k] for k in common])
            R[i, 1:] = v[1:] / v[:-1] - 1.0
            R[i, 0] = np.nan
        R[:, 0] = R[:, 1]
        C = np.corrcoef(R)
        np.save(f"{OUT}/corr_{name}.npy", C)
        print(name, "common keys", len(common))
    G = np.vstack(gaprec)
    np.savez_compressed(f"{OUT}/gaps.npz", sym=G[:, 0].astype(np.int8), h0=G[:, 1].astype(np.int8),
                        h1=G[:, 2].astype(np.int8), lenmin=G[:, 3].astype(np.int16), gret=G[:, 4])
    print("gaps", G.shape)
    print("ALL DONE")


if __name__ == "__main__":
    main()
