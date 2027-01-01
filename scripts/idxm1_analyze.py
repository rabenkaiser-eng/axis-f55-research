#!/usr/bin/env python3
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idxm1_lib as L

Z = np.load("C:/EAFarm/work_idxm1/scan_accum.npz")
IDS = list(L.IDS); NID = len(IDS); SYMS = L.SYMS
HZ = [12, 48]

def stats(win):
    N = Z["%s_Ny" % win].sum(0)       # (2,40,40,40)
    S = Z["%s_Sy" % win].sum(0)
    Q = Z["%s_Qy" % win].sum(0)
    return N, S, Q

def deriv(N, S, Q, hz):
    n = N
    mean = np.where(n > 0, S / np.maximum(n, 1), np.nan)
    var = np.where(n > 0, Q / np.maximum(n, 1) - mean * mean, np.nan)
    var = np.maximum(var, 1e-18)
    se = np.sqrt(var / np.maximum(n, 1))
    tnaive = mean / se
    tadj = tnaive / np.sqrt(float(hz))
    return n, mean, tadj

def year_tab(win):
    Ny = Z["%s_Ny" % win]; Sy = Z["%s_Sy" % win]
    ny = Ny.shape[0]
    ym = np.where(Ny >= 50, Sy / np.maximum(Ny, 1), np.nan)
    pos = np.sum((Ny >= 50) & (Sy > 0), axis=0)
    validy = np.sum(Ny >= 50, axis=0)
    return ym, pos, validy, ny

# quick exploration of top combos in C and P
for hi, hz in enumerate(HZ):
    NC, SC, QC = stats("C")
    NP, SP, QP = stats("P")
    nC, mC, tC = deriv(NC[hi], SC[hi], QC[hi], hz)
    nP, mP, tP = deriv(NP[hi], SP[hi], QP[hi], hz)
    print("h=%d  C combos n>=300: %d / %d ; P: %d" % (hz, (nC>=300).sum(), NID**3, (nP>=300).sum()))
    for name, mm in [("LONG", 1), ("SHORT", -1)]:
        tC2 = mm*tC; tP2 = mm*tP; mC2 = mm*mC; mP2 = mm*mP
        # top by t_adj C with n>=300
        idx = np.where((nC>=300) & np.isfinite(tC2), tC2, -1e9)
        flat = np.argsort(idx.ravel())[::-1][:10]
        print("  top10 C %s h=%d:" % (name, hz))
        for f in flat:
            i, j, k = np.unravel_index(f, (NID, NID, NID))
            print("    L%d l%d X%d nC=%d R=%+.3f t=%.2f | nP=%d R=%+.3f t=%.2f" %
                  (IDS[i], IDS[j], IDS[k], nC[i,j,k], mC2[i,j,k], tC2[i,j,k],
                   nP[i,j,k], mP2[i,j,k], tP2[i,j,k]))
