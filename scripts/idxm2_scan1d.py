#!/usr/bin/env python3
"""M2 - 1D threshold scan (feature x quantile x side x dir x horizon), pooled indices.
Selection window C = year<=2017, validation post-C = year>=2018.
Saves work_idxm2/scan1d.csv + work_idxm2/scan1d_meta.npz (thresholds) .
Usage: python idxm2_scan1d.py [STEP] [SYM,SYM,...]
"""
import os, sys, time, json
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"
WORK = os.path.join(BASE, "work_idxm2")
HOR = (12, 48, 96)
QS = (0.05, 0.10, 0.20, 0.25, 0.75, 0.80, 0.90, 0.95)
MAIN = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]


def load_pooled(syms, step):
    z0 = np.load(os.path.join(WORK, "feat_%s.npz" % syms[0]))
    names = [str(s) for s in z0["names"]]
    del z0
    F = len(names)
    lens = []
    for s in syms:
        z = np.load(os.path.join(WORK, "feat_%s.npz" % s))
        lens.append(len(z["year"][::step]))
        del z
    n = int(sum(lens))
    X = np.empty((F, n), dtype=np.float32)
    R = np.empty((3, n), dtype=np.float32)
    win = np.empty(n, dtype=np.int8)
    year = np.empty(n, dtype=np.int16)
    off = 0
    for s, ln in zip(syms, lens):
        z = np.load(os.path.join(WORK, "feat_%s.npz" % s))
        sl = slice(off, off + ln)
        for j, nm in enumerate(names):
            X[j, sl] = z["f_" + nm][::step]
        for hi, h in enumerate(HOR):
            R[hi, sl] = z["R%d" % h][::step]
        win[sl] = z["win"][::step]
        year[sl] = z["year"][::step]
        off += ln
        del z
    return names, X, R, win, year


def stats_from_prefix(n, s, s2, base, h, step):
    n = np.asarray(n, dtype=np.float64)
    s = np.asarray(s, dtype=np.float64)
    s2 = np.asarray(s2, dtype=np.float64)
    out_n = n
    mean = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    var = np.where(n > 0, s2 / np.maximum(n, 1) - mean * mean, np.nan)
    sd = np.sqrt(np.maximum(var, 1e-12))
    t = mean * np.sqrt(np.maximum(n, 1)) / sd
    t_adj = t / np.sqrt(float(h) / float(step))
    ex = mean - base
    tex = ex * np.sqrt(np.maximum(n, 1)) / sd
    return out_n, mean, t_adj, ex, tex


def main():
    step = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    syms = sys.argv[2].split(",") if len(sys.argv) > 2 else MAIN
    t0 = time.time()
    names, X, R, win, year = load_pooled(syms, step)
    F = len(names)
    n = X.shape[1]
    print("pooled n=%d F=%d step=%d (syms=%s) load %.1fs" % (n, F, step, ",".join(syms), time.time() - t0), flush=True)

    rows = []
    thr_tab = {}  # (f, side, q) -> threshold
    for f in range(F):
        x = X[f]
        ok = np.isfinite(x)
        xv = x[ok]
        qv = np.quantile(xv, QS)
        for side in (0, 1):  # 0 low (x<=t), 1 high (x>=t)
            for qi, q in enumerate(QS):
                thr_tab[(f, side, q)] = float(qv[qi])
        for hi, h in enumerate(HOR):
            r = R[hi]
            okh = ok & np.isfinite(r)
            xs = x[okh]
            rs = r[okh].astype(np.float64)
            ws = win[okh]
            order = np.argsort(xs, kind="stable")
            xs = xs[order]; rs = rs[order]; ws = ws[order]
            nn = len(xs)
            if nn < 1000:
                continue
            c_ind = (ws == 0)
            cs_r = np.concatenate(([0.0], np.cumsum(rs)))
            cs_r2 = np.concatenate(([0.0], np.cumsum(rs * rs)))
            cs_rC = np.concatenate(([0.0], np.cumsum(rs * c_ind)))
            cs_r2C = np.concatenate(([0.0], np.cumsum(rs * rs * c_ind)))
            cs_nC = np.concatenate(([0], np.cumsum(c_ind.astype(np.int64))))
            nC_tot = cs_nC[-1]; sC_tot = cs_rC[-1]; s2C_tot = cs_r2C[-1]
            nP_tot = nn - nC_tot; sP_tot = cs_r[-1] - sC_tot; s2P_tot = cs_r2[-1] - s2C_tot
            baseC = sC_tot / max(nC_tot, 1); baseP = sP_tot / max(nP_tot, 1); baseF = cs_r[-1] / max(nn, 1)
            for side in (0, 1):
                for qi, q in enumerate(QS):
                    thr = qv[qi]
                    if side == 0:
                        k = int(np.searchsorted(xs, thr, side="right"))
                        k0 = 0; k1 = k
                    else:
                        k0 = int(np.searchsorted(xs, thr, side="left"))
                        k1 = nn
                    if k1 <= k0:
                        continue
                    n_ = k1 - k0
                    s_ = cs_r[k1] - cs_r[k0]; s2_ = cs_r2[k1] - cs_r2[k0]
                    nC_ = cs_nC[k1] - cs_nC[k0]
                    sC_ = cs_rC[k1] - cs_rC[k0]; s2C_ = cs_r2C[k1] - cs_r2C[k0]
                    nP_ = n_ - nC_; sP_ = s_ - sC_; s2P_ = s2_ - s2C_
                    N, M, T, EX, TEX = stats_from_prefix([n_], [s_], [s2_], baseF, h, step)
                    NC, MC, TC, EXC, TEXC = stats_from_prefix([nC_], [sC_], [s2C_], baseC, h, step)
                    NP, MP, TP, EXP, TEXP = stats_from_prefix([nP_], [sP_], [s2P_], baseP, h, step)
                    for dr in (1, -1):
                        sgn = 1.0 if dr == 1 else -1.0
                        rows.append((names[f], f, side, q, float(thr), dr, h,
                                     int(n_), sgn * M[0], sgn * T[0],
                                     int(nC_), sgn * MC[0], sgn * TC[0], sgn * EXC[0], sgn * TEXC[0],
                                     int(nP_), sgn * MP[0], sgn * TP[0], sgn * EXP[0], sgn * TEXP[0]))
        if (f + 1) % 10 == 0:
            print("  f=%d/%d %.1fs" % (f + 1, F, time.time() - t0), flush=True)

    df = pd.DataFrame(rows, columns=[
        "feat", "fi", "side", "q", "thr", "dir", "h", "n", "mean", "t_adj",
        "nC", "meanC", "tC", "exC", "texC", "nP", "meanP", "tP", "exP", "texP"])
    df.to_csv(os.path.join(WORK, "scan1d_step%d.csv" % step), index=False)
    meta = {"syms": syms, "step": step, "names": names}
    np.savez(os.path.join(WORK, "scan1d_meta_step%d.npz" % step),
             names=np.array(names), syms=np.array(syms), step=step,
             thr_keys=np.array([[f, side, q] for (f, side, q) in thr_tab.keys()], dtype=np.int32),
             thr_vals=np.array(list(thr_tab.values()), dtype=np.float64))
    print("rows=%d  %.1fs" % (len(df), time.time() - t0), flush=True)
    # quick summary
    sel = df[(df.nC >= 2000) & (df.meanC > 0) & (df.texC > 0) & (df.meanP > 0)]
    print("selected-eligible rows:", len(sel), "unique masks:",
          sel.groupby(["fi", "side", "q"]).ngroups)
    top = sel.sort_values("texC", ascending=False).head(25)
    print(top[["feat", "side", "q", "dir", "h", "n", "mean", "t_adj", "meanC", "texC", "meanP", "texP"]].to_string(index=False))


if __name__ == "__main__":
    main()
