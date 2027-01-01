#!/usr/bin/env python3
"""M2 - quick trigger refinement: add M5 trigger (available as gCond ids) to top HTF dip masks."""
import os, json, time
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"; WORK = os.path.join(BASE, "work_idxm2")
MAIN = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]
HOR = (48, 96)

def main():
    t0 = time.time()
    names = None
    # base masks (feature fi, side, thr)
    z = np.load(os.path.join(WORK, "feat_XAUUSD.npz"))
    names = [str(s) for s in z["names"]]; del z
    idx = {n: i for i, n in enumerate(names)}
    bases = {
        "h1_e50_200<=-1.978 & hour>=17": [(idx["h1_e50_200"], 0, -1.978), (idx["hour"], 1, 17.0)],
        "h4_e50_200<=-1.462 & hour>=17": [(idx["h4_e50_200"], 0, -1.462), (idx["hour"], 1, 17.0)],
        "h1_d_e200<=-2.158 & hour>=17": [(idx["h1_d_e200"], 0, -2.158), (idx["hour"], 1, 17.0)],
    }
    # triggers expressed on saved M5 features (dense full M5, not subsample)
    trig = {
        "none": None,
        "cp<0.213 (id78)": ("cp", -0.2129, 0),
        "lw<0.068 (id79)": ("lw", -0.06803, 0),
        "pos20low (id8)": ("pos20", 0.25, 0),
        "bbpos<-0.3": ("bbpos", -0.3, 0),
        "bbpos<0": ("bbpos", 0.0, 0),
        "ret1<=0 (mr)": ("ret1", 0.0, 0),
        "volr20<=0.8": ("volr20", 0.8, 0),
        "atr_ratio<0.8 (id1)": ("atr_ratio", 0.8, 0),
    }
    keys = ["%s | %s | h%d" % (b, t, h) for b in bases for t in trig for h in HOR]
    acc = {k: np.zeros(6) for k in keys}  # n,s,q,nC,sC,qC
    accP = {k: np.zeros(3) for k in keys}
    for sym in MAIN:
        z = np.load(os.path.join(WORK, "feat_%s.npz" % sym))
        F = {n: z["f_" + n] for n in names}
        win = z["win"]
        for bname, exprs in bases.items():
            bm = np.ones(len(win), bool)
            for (fi, side, thr) in exprs:
                x = F[names[fi]]
                bm &= np.isfinite(x) & ((x <= thr) if side == 0 else (x >= thr))
            for tname, tdef in trig.items():
                tm = bm.copy()
                if tdef is not None:
                    nm, thr, side = tdef
                    if nm == "pos20":
                        dh = F["d_hh20"]; dl = F["d_ll20"]
                        rng = dh + dl
                        tm &= np.isfinite(rng) & (rng > 0) & (dl / np.maximum(rng, 1e-9) < thr)
                    else:
                        x = F[nm]
                        tm &= np.isfinite(x) & (x <= thr)
                for h in HOR:
                    key = "%s | %s | h%d" % (bname, tname, h)
                    r = z["R%d" % h].astype(np.float64)
                    ok = tm & np.isfinite(r)
                    rv = r[ok]
                    n_ = len(rv); s_ = rv.sum(); q_ = (rv * rv).sum()
                    cC = ok & (win == 0)
                    rC = r[cC]
                    cP = ok & (win == 1)
                    rP = r[cP]
                    acc[key][0] += n_; acc[key][1] += s_; acc[key][2] += q_
                    acc[key][3] += len(rC); acc[key][4] += rC.sum(); acc[key][5] += (rC * rC).sum()
                    accP[key][0] += len(rP); accP[key][1] += rP.sum(); accP[key][2] += (rP * rP).sum()
        del z, F
        print("sym %s %.1fs" % (sym, time.time() - t0), flush=True)
    rows = []
    for k in keys:
        b, t, hs = k.split(" | ")
        h = int(hs[1:])
        n, s, q, nC, sC, qC = acc[k]
        nP, sP, qP = accP[k]
        def st(n_, s_, q_, hh):
            if n_ < 10: return (n_, np.nan, np.nan)
            m = s_ / n_; var = max(q_ / n_ - m * m, 1e-12)
            t_ = m * np.sqrt(n_) / np.sqrt(var) / np.sqrt(hh)
            return int(n_), m, t_
        _, mF, tF = st(n, s, q, h)
        _, mC, tC = st(nC, sC, qC, h)
        _, mP, tP = st(nP, sP, qP, h)
        rows.append(dict(base=b, trig=t, h=h, n=int(n), mean=mF, t_adj=tF,
                         nC=int(nC), meanC=mC, tC=tC, nP=int(nP), meanP=mP, tP=tP))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(WORK, "triggers.csv"), index=False)
    print(df.sort_values(["base", "h", "meanC"], ascending=[True, True, False]).to_string(index=False))

if __name__ == "__main__":
    main()
