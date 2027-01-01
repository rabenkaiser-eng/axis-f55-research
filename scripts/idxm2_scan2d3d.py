#!/usr/bin/env python3
"""M2 - 2D pair scan (top60 1D conditions) + 3D triple scan (top20 pairs x 60 conds).
Uses step-8 pooled subsample for speed; validation/refine runs separately on full M5.
Saves work_idxm2/pairs.csv, work_idxm2/triples.csv, work_idxm2/conds60.json
"""
import os, sys, time, json
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"
WORK = os.path.join(BASE, "work_idxm2")
HOR = (12, 48, 96)
STEP4 = 4
STEP = 8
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
    off = 0
    for s, ln in zip(syms, lens):
        z = np.load(os.path.join(WORK, "feat_%s.npz" % s))
        sl = slice(off, off + ln)
        for j, nm in enumerate(names):
            X[j, sl] = z["f_" + nm][::step]
        for hi, h in enumerate(HOR):
            R[hi, sl] = z["R%d" % h][::step]
        win[sl] = z["win"][::step]
        off += ln
        del z
    return names, X, R, win


def st_(n, s, s2, base, h, step):
    n = np.asarray(n, dtype=np.float64); s = np.asarray(s, dtype=np.float64); s2 = np.asarray(s2, dtype=np.float64)
    mean = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    var = np.where(n > 0, s2 / np.maximum(n, 1) - mean * mean, np.nan)
    sd = np.sqrt(np.maximum(var, 1e-12))
    t = mean * np.sqrt(np.maximum(n, 1)) / sd / np.sqrt(float(h) / float(step))
    ex = mean - base
    tex = ex * np.sqrt(np.maximum(n, 1)) / sd / np.sqrt(float(h) / float(step))
    return n, mean, t, ex, tex


def main():
    t0 = time.time()
    df1 = pd.read_csv(os.path.join(WORK, "scan1d_step4.csv"))
    # select 60 masks: eligible on C, best (tC) per mask
    el = df1[(df1.nC >= 2000) & (df1.tC >= 3.0) & (df1.meanC > 0) & (df1.meanP > 0)]
    g = el.sort_values("tC", ascending=False).groupby(["fi", "side", "q"]).head(1)
    g = g.sort_values("tC", ascending=False).head(60)
    conds = []
    for _, r in g.iterrows():
        conds.append({"feat": r.feat, "fi": int(r.fi), "side": int(r.side), "q": float(r.q),
                      "thr": float(r.thr), "dir": int(r.dir), "h": int(r.h),
                      "tC1d": float(r.tC), "meanC1d": float(r.meanC), "meanP1d": float(r.meanP),
                      "nC1d": int(r.nC)})
    print("selected 60 masks from", len(el), "eligible rows (", g.shape[0], "masks )", flush=True)

    names, X, R, win = load_pooled(MAIN, STEP)
    n = X.shape[1]
    print("step %d pooled n=%d load %.1fs" % (STEP, n, time.time() - t0), flush=True)
    M = np.zeros((len(conds), n), dtype=np.float32)
    for i, c in enumerate(conds):
        x = X[c["fi"]]
        ok = np.isfinite(x)
        if c["side"] == 0:
            M[i] = (ok & (x <= c["thr"])).astype(np.float32)
        else:
            M[i] = (ok & (x >= c["thr"])).astype(np.float32)
    del X
    c_ind = (win == 0).astype(np.float32)
    print("masks built %.1fs, densities %s" % (time.time() - t0, np.round(M.mean(axis=1), 4)[:10]), flush=True)

    nc = len(conds)
    pair_rows = []
    for hi, h in enumerate(HOR):
        r = R[hi]
        valid = np.isfinite(r).astype(np.float32)
        r0 = np.where(np.isfinite(r), r, 0.0).astype(np.float32)
        r2 = r0 * r0
        # full
        A = M * valid
        nF = M @ A.T
        B = M * r0
        sF = B @ A.T
        B *= r0  # now M*r^2
        qF = B @ A.T
        del A, B
        # C window
        vc = valid * c_ind
        A = M * vc
        nC = M @ A.T
        B = M * (r0 * c_ind)
        sC = B @ A.T
        B *= r0
        qC = B @ A.T
        del A, B
        nP = nF - nC; sP = sF - sC; qP = qF - qC
        # baseline
        totC = sC.diagonal().sum(); cntC = nC.diagonal().sum()
        # use diagonal sums as proxy for baseline of full pool
        baseC = float((r0 * valid * c_ind).sum() / max(valid.sum() * 0 + (valid * c_ind).sum(), 1))
        baseP = float((r0 * valid * (1 - c_ind)).sum() / max((valid * (1 - c_ind)).sum(), 1))
        baseF = float((r0 * valid).sum() / max(valid.sum(), 1))
        nFf = nF.ravel(); sFf = sF.ravel(); qFf = qF.ravel()
        nCf = nC.ravel(); sCf = sC.ravel(); qCf = qC.ravel()
        nPf = nP.ravel(); sPf = sP.ravel(); qPf = qP.ravel()
        I, J = np.triu_indices(nc, k=1)
        idx = I * nc + J
        N, MF, TF, _, _ = st_(nFf[idx], sFf[idx], qFf[idx], baseF, h, STEP)
        _, MC, TC, EXC, TEXC = st_(nCf[idx], sCf[idx], qCf[idx], baseC, h, STEP)
        _, MP, TP, EXP, TEXP = st_(nPf[idx], sPf[idx], qPf[idx], baseP, h, STEP)
        nCv = nCf[idx]; nPv = nPf[idx]
        good = np.isfinite(MC) & (nCv > 0) & (nPv > 0) & np.isfinite(MP)
        for dr in (1, -1):
            sg = 1.0 if dr == 1 else -1.0
            for k in np.where(good)[0]:
                pair_rows.append((int(I[k]), int(J[k]), dr, h, int(N[k]), sg * MF[k], sg * TF[k],
                                  int(nCv[k]), sg * MC[k], sg * TC[k], sg * EXC[k], sg * TEXC[k],
                                  int(nPv[k]), sg * MP[k], sg * TP[k]))
        print(" h=%d done %.1fs" % (h, time.time() - t0), flush=True)

    pdf = pd.DataFrame(pair_rows, columns=[
        "i", "j", "dir", "h", "n", "mean", "t_adj", "nC", "meanC", "tC", "exC", "texC",
        "nP", "meanP", "tP"])
    pdf.to_csv(os.path.join(WORK, "pairs_step%d.csv" % STEP), index=False)
    print("pairs rows", len(pdf), "%.1fs" % (time.time() - t0))

    # select top 20 pairs for 3D: eligible, rank by meanC (edge strength)
    pel = pdf[(pdf.nC >= 1000) & (pdf.tC >= 3.0) & (pdf.meanC > 0) & (pdf.meanP > 0)]
    print("eligible pair rows:", len(pel), "unique pairs:",
          pel.groupby(["i", "j", "dir"]).ngroups)
    top_pairs = pel.sort_values("meanC", ascending=False).groupby(["i", "j"]).head(1)
    top_pairs = top_pairs.sort_values("meanC", ascending=False).head(20)
    print(top_pairs[["i", "j", "dir", "h", "nC", "meanC", "tC", "meanP", "tP"]].to_string(index=False))

    # 3D: top20 pairs x all 60 conds (both dirs, 3 h)
    trip_rows = []
    c_ind64 = (win == 0)
    for pi, (_, pr) in enumerate(top_pairs.iterrows()):
        pm = (M[int(pr.i)] > 0) & (M[int(pr.j)] > 0)
        pmf = pm.astype(np.float32)
        if pmf.sum() < 200:
            continue
        for hi, h in enumerate(HOR):
            r = R[hi]
            valid = np.isfinite(r)
            vmask = pm & valid
            r0 = np.where(vmask, r, 0.0).astype(np.float64)
            w = vmask.astype(np.float64)
            wc = (vmask & c_ind64).astype(np.float64)
            # row sums over cond dimension: M @ vector
            nF = M @ w
            sF = (M @ (w * r0))
            qF = (M @ (w * r0 * r0))
            nC = M @ wc
            sC = (M @ (wc * r0))
            qC = (M @ (wc * r0 * r0))
            nP = nF - nC; sP = sF - sC; qP = qF - qC
            baseF = r0.sum() / max(w.sum(), 1)
            baseC = (r0 * c_ind64).sum() / max((w * c_ind64).sum(), 1)
            baseP = (r0 * (1 - c_ind64)).sum() / max((w * (1 - c_ind64)).sum(), 1)
            NF, MF, TF, _, _ = st_(nF, sF, qF, baseF, h, STEP)
            _, MC, TC, EXC, TEXC = st_(nC, sC, qC, baseC, h, STEP)
            _, MP, TP, EXP, TEXP = st_(nP, sP, qP, baseP, h, STEP)
            for k in range(nc):
                if int(nF[k]) < 200:
                    continue
                for dr in (1, -1):
                    sg = 1.0 if dr == 1 else -1.0
                    trip_rows.append((int(pr.i), int(pr.j), k, int(pr.h), dr, h,
                                      int(NF[k]), sg * MF[k], sg * TF[k],
                                      int(nC[k]), sg * MC[k], sg * TC[k],
                                      int(nP[k]), sg * MP[k], sg * TP[k]))
        print(" pair %d/%d done %.1fs" % (pi + 1, len(top_pairs), time.time() - t0), flush=True)
    tdf = pd.DataFrame(trip_rows, columns=[
        "i", "j", "k", "h_pair", "dir", "h", "n", "mean", "t_adj",
        "nC", "meanC", "tC", "nP", "meanP", "tP"])
    tdf.to_csv(os.path.join(WORK, "triples_step%d.csv" % STEP), index=False)
    print("triples rows", len(tdf), "%.1fs" % (time.time() - t0))
    tel = tdf[(tdf.nC >= 1000) & (tdf.tC >= 3.0) & (tdf.meanC > 0) & (tdf.meanP > 0)]
    print("eligible triples:", len(tel))
    print(tel.sort_values("meanC", ascending=False).head(20)[
        ["i", "j", "k", "dir", "h", "nC", "meanC", "tC", "meanP", "tP"]].to_string(index=False))
    with open(os.path.join(WORK, "conds60.json"), "w") as f:
        json.dump({"conds": conds, "top_pairs": top_pairs[["i", "j", "dir", "h", "meanC", "tC", "meanP", "tP"]].to_dict("records")}, f, indent=1)


if __name__ == "__main__":
    main()
