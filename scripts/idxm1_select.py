#!/usr/bin/env python3
"""idxm1_select.py - selection/validation des triples gCond a partir de scan_accum.npz"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idxm1_lib as L

Z = np.load("C:/EAFarm/work_idxm1/scan_accum.npz")
IDS = list(L.IDS); NID = len(IDS); SYMS = L.SYMS; HZ = [12, 48]

def wstats(w):
    N = Z["%s_Ny" % w]; S = Z["%s_Sy" % w]; Q = Z["%s_Qy" % w]
    Nt = N.sum(0); St = S.sum(0); Qt = Q.sum(0)
    Ns = Z["%s_Ns" % w]; Ss = Z["%s_Ss" % w]
    return N, S, Q, Nt, St, Qt, Ns, Ss

WC = wstats("C"); WP = wstats("P")

def metrics(Nt, St, Qt, hz):
    n = Nt
    mean = np.where(n > 0, St / np.maximum(n, 1), np.nan)
    var = np.where(n > 0, Qt / np.maximum(n, 1) - mean * mean, np.nan)
    var = np.maximum(var, 1e-18)
    se = np.sqrt(var / np.maximum(n, 1))
    t = (mean / se) / np.sqrt(float(hz))
    return n, mean, t

def year_stats(Ny, Sy, minn=50):
    ny = Ny.shape[0]
    valid = Ny >= minn
    ym = np.where(valid, Sy / np.maximum(Ny, 1), np.nan)
    pos = np.sum(valid & (Sy > 0), axis=0)
    return ym, pos, valid.sum(0), ny

def sym_stats(Ns, Ss):
    # Ns (6,2,40,40,40)
    ns = Ns; ms = np.where(Ns > 0, Ss / np.maximum(Ns, 1), np.nan)
    return ns, ms

def analyze(verbose=True):
    out = []
    for hi, hz in enumerate(HZ):
        NC, SC, QC, NCt, SCt, QCt, NsC, SsC = WC
        NP, SP, QP, NPt, SPt, QPt, NsP, SsP = WP
        nC, mC, tC = metrics(NCt[hi], SCt[hi], QCt[hi], hz)
        nP, mP, tP = metrics(NPt[hi], SPt[hi], QPt[hi], hz)
        ymC, posC, valC, nyC = year_stats(WC[0][:, hi], WC[1][:, hi])
        ymP, posP, valP, nyP = year_stats(WP[0][:, hi], WP[1][:, hi])
        nsC, msC = sym_stats(NsC[:, hi], SsC[:, hi])
        nsP, msP = sym_stats(NsP[:, hi], SsP[:, hi])
        for d, dname in ((1, "LONG"), (-1, "SHORT")):
            tCd = d * tC; tPd = d * tP; mCd = d * mC; mPd = d * mP
            ymCd = d * ymC; ymPd = d * ymP
            # candidate indices: top50 t_adj in C and in P, top50 mean in C and P
            def topidx(score, nmask, K=50):
                sc = np.where(nmask >= 300, score, -1e18)
                flat = np.argsort(sc.ravel())[::-1][:K]
                return [(np.unravel_index(f, (NID, NID, NID)), f) for f in flat]
            cand = set()
            for score, cnt in [(tCd, nC), (tPd, nP), (mCd, nC), (mPd, nP)]:
                for (i, j, k), f in topidx(score, cnt):
                    if np.isfinite(score[i, j, k]):
                        cand.add((i, j, k))
            if verbose:
                print("h=%d %s candidates union=%d" % (hz, dname, len(cand)))
            for (i, j, k) in cand:
                if nC[i,j,k] < 300 or nP[i,j,k] < 300:
                    continue
                if not (np.isfinite(tCd[i,j,k]) and np.isfinite(tPd[i,j,k])):
                    continue
                nposC = int(posC[i,j,k]); nvalC = int(valC[i,j,k])
                nposP = int(posP[i,j,k]); nvalP = int(valP[i,j,k])
                # per symbol positive counts
                symposC = int(np.sum(np.isfinite(msC[:,i,j,k]) & (d*msC[:,i,j,k] > 0) & (nsC[:,i,j,k] >= 50)))
                symposP = int(np.sum(np.isfinite(msP[:,i,j,k]) & (d*msP[:,i,j,k] > 0) & (nsP[:,i,j,k] >= 50)))
                rec = dict(hz=hz, dir=dname, look=int(IDS[i]), look2=int(IDS[j]), rev=int(IDS[k]),
                           i=int(i), j=int(j), k=int(k),
                           nC=int(nC[i,j,k]), rC=float(mCd[i,j,k]), tC=float(tCd[i,j,k]),
                           nP=int(nP[i,j,k]), rP=float(mPd[i,j,k]), tP=float(tPd[i,j,k]),
                           posC=nposC, valC=nvalC, posP=nposP, valP=nvalP, nyC=int(nyC), nyP=int(nyP),
                           symposC=symposC, symposP=symposP,
                           yrC=[(round(float(ymCd[t,i,j,k]),4) if np.isfinite(ymCd[t,i,j,k]) else None) for t in range(nyC)],
                           yrP=[(round(float(ymPd[t,i,j,k]),4) if np.isfinite(ymPd[t,i,j,k]) else None) for t in range(nyP)])
                out.append(rec)
    return out

if __name__ == "__main__":
    recs = analyze()
    print("total candidates", len(recs))
    # strict filters
    def ok(r):
        return (r["rC"] > 0 and r["rP"] > 0 and r["tC"] >= 1.5 and r["tP"] >= 1.5)
    pos_both = [r for r in recs if ok(r)]
    print("pass r>0 & t>=1.5 both:", len(pos_both))
    for nyC_frac, label in [(4, "C>=4/5"), (5, "C=5/5")]:
        pass
    # year positivity thresholds
    def ypass(r, c_need, p_need):
        return r["posC"] >= c_need and r["posP"] >= p_need
    for c_need, p_need in [(4, 7), (4, 8), (5, 8)]:
        sel = [r for r in pos_both if ypass(r, c_need, p_need)]
        print("  + year C>=%d/5 P>=%d/9 : %d" % (c_need, p_need, len(sel)))
    sel = [r for r in pos_both if ypass(r, 4, 7)]
    # rank by min(tC,tP) maybe
    sel.sort(key=lambda r: min(r["tC"], r["tP"]), reverse=True)
    print("\nTOP 30 (C>=4/5, P>=7/9) sorted by min(tC,tP):")
    for r in sel[:30]:
        print("h%-2d %-5s L%-2d l%-2d X%-2d nC=%6d R=%+.3f t=%+.2f [%d/%d] | nP=%6d R=%+.3f t=%+.2f [%d/%d] sym %d/%d" %
              (r["hz"], r["dir"], r["look"], r["look2"], r["rev"], r["nC"], r["rC"], r["tC"], r["posC"], r["valC"],
               r["nP"], r["rP"], r["tP"], r["posP"], r["valP"], r["symposC"], r["symposP"]))
    json.dump(recs, open("C:/EAFarm/work_idxm1/candidates.json", "w"))
