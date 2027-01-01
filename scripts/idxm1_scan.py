#!/usr/bin/env python3
"""idxm1_scan.py - scan massif des triples gCond F55 (H4 look x M30 look2 x M5 rev).

Grille : 40 conditions (IDS de idxm1_lib) sur H4, M30, M5.
R forward = (close[t+h]-close[t])/ATR14_M5[t], h in {12,48}, LONG (SHORT = miroir).
Accumulation exacte par an et par symbole via agregation sur les buckets M30
(les cond H4 et M30 sont constantes sur un bucket M30) -> matmul (40 x M30) @ (M30 x 120).

Sortie : C:/EAFarm/work_idxm1/scan_accum.npz
"""
import json, os, sys, time, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idxm1_lib as L

OUTDIR = "C:/EAFarm/work_idxm1"
HORIZONS = [12, 48]
NID = L.NID
NSYM = len(L.SYMS)


def year_index(tb, years):
    epoch = datetime.date(1970, 1, 1)
    cal = np.array([(datetime.date(y, 1, 1) - epoch).days for y in years] +
                   [(datetime.date(years[-1] + 1, 1, 1) - epoch).days], dtype=np.int64)
    days = (tb.astype(np.int64) // 86400)
    yi = np.searchsorted(cal, days, side="right") - 1
    ok = (yi >= 0) & (yi < len(years))
    return yi, ok


def run_window(window, accN_year, accS_year, accQ_year, accN_sym, accS_sym, accQ_sym,
               base, syms=None, verbose=True):
    if syms is None:
        syms = L.SYMS
    years = L.YEARS_C if window == "C" else L.YEARS_P
    ny = len(years)
    t0 = time.time()
    for sym in syms:
        si = L.SYMS.index(sym)
        d = L.load_window(sym, window)
        if d is None:
            print("  MISSING", sym, window, flush=True)
            continue
        t, o, h, l, c, v = d
        n = len(c)
        rw = L.atr_wilder(h, l, c, 14)
        c5 = L.cond_masks(o, h, l, c, v, t)

        om, hm, lm, cm, vm, tm, inv, uniq = L.resample(t, o, h, l, c, v, 1800)
        bm = L.cond_masks(om, hm, lm, cm, vm, tm)
        oh, hh, lh, ch, vh, th, invh, uniqh = L.resample(t, o, h, l, c, v, 14400)
        ah = L.cond_masks(oh, hh, lh, ch, vh, th)

        m = len(cm)
        starts = np.flatnonzero(np.r_[True, inv[1:] != inv[:-1]])
        if len(starts) != m:
            # securite : certains buckets sans barre M5 ne devraient pas exister
            starts = np.r_[starts, n]
        tb = uniq * 1800
        b_eff = np.zeros_like(bm)
        b_eff[1:] = bm[:-1]
        h4_times = uniqh * 14400
        cur_h4 = (tb // 14400) * 14400
        h4idx = np.searchsorted(h4_times, cur_h4, side="left") - 1
        a_eff = np.zeros((m, NID), dtype=bool)
        msk = h4idx >= 0
        a_eff[msk] = ah[h4idx[msk]]

        yidx_b, ok_y = year_index(tb, years)
        row_y = []
        for yi in range(ny):
            rows = np.flatnonzero(ok_y & (yidx_b == yi))
            row_y.append(rows)

        for hi, hz in enumerate(HORIZONS):
            r = np.full(n, np.nan)
            if n > hz:
                r[:-hz] = (c[hz:] - c[:-hz]) / np.maximum(rw[:-hz], 1e-12)
            valid = np.isfinite(r) & (rw > 1e-5 * c)
            # baseline (tous les points valides)
            base[si, hi, 0] += valid.sum()
            base[si, hi, 1] += r[valid].sum()
            base[si, hi, 2] += (r[valid] ** 2).sum()
            rc = np.where(valid, r, 0.0)
            r2 = np.where(valid, r * r, 0.0)
            nb = np.zeros((m, NID), dtype=np.float64)
            sb = np.zeros((m, NID), dtype=np.float64)
            qb = np.zeros((m, NID), dtype=np.float64)
            for k in range(NID):
                col = c5[:, k] & valid
                if not col.any():
                    continue
                nb[:, k] = np.add.reduceat(col.astype(np.float32), starts)
                sb[:, k] = np.add.reduceat(np.where(col, rc, 0.0), starts)
                qb[:, k] = np.add.reduceat(np.where(col, r2, 0.0), starts)
            Y = np.concatenate([nb, sb, qb], axis=1).astype(np.float32)
            for i in range(NID):
                if not a_eff[:, i].any():
                    continue
                X = a_eff[:, i][:, None] & b_eff
                for yi, rows in enumerate(row_y):
                    if len(rows) == 0:
                        continue
                    Xy = X[rows]
                    if not Xy.any():
                        continue
                    Rm = Xy.astype(np.float32).T @ Y[rows]
                    n_add = Rm[:, 0:NID]
                    s_add = Rm[:, NID:2 * NID]
                    q_add = Rm[:, 2 * NID:3 * NID]
                    accN_year[yi, hi, i] += n_add
                    accS_year[yi, hi, i] += s_add
                    accQ_year[yi, hi, i] += q_add
                    accN_sym[si, hi, i] += n_add
                    accS_sym[si, hi, i] += s_add
                    accQ_sym[si, hi, i] += q_add
        if verbose:
            print("  %s/%s n=%d M30=%d H4=%d (%.1fs)" %
                  (window, sym, n, m, len(ch), time.time() - t0), flush=True)


def full_run():
    t0 = time.time()
    nys = {w: len(L.YEARS_C if w == "C" else L.YEARS_P) for w in ("C", "P")}
    acc = {}
    for w in ("C", "P"):
        ny = nys[w]
        acc[w] = dict(
            Ny=np.zeros((ny, 2, NID, NID, NID), dtype=np.float64),
            Sy=np.zeros((ny, 2, NID, NID, NID), dtype=np.float64),
            Qy=np.zeros((ny, 2, NID, NID, NID), dtype=np.float64),
            Ns=np.zeros((NSYM, 2, NID, NID, NID), dtype=np.float64),
            Ss=np.zeros((NSYM, 2, NID, NID, NID), dtype=np.float64),
            Qs=np.zeros((NSYM, 2, NID, NID, NID), dtype=np.float64),
        )
    base = np.zeros((2, NSYM, 2, 3), dtype=np.float64)
    for wi, w in enumerate(("C", "P")):
        a = acc[w]
        run_window(w, a["Ny"], a["Sy"], a["Qy"], a["Ns"], a["Ss"], a["Qs"], base[wi])
    out = {}
    for w in ("C", "P"):
        a = acc[w]
        out["%s_Ny" % w] = a["Ny"]; out["%s_Sy" % w] = a["Sy"]; out["%s_Qy" % w] = a["Qy"]
        out["%s_Ns" % w] = a["Ns"]; out["%s_Ss" % w] = a["Ss"]; out["%s_Qs" % w] = a["Qs"]
    out["base"] = base
    out["ids"] = np.array(L.IDS)
    out["syms"] = np.array(L.SYMS)
    out["years_C"] = np.array(L.YEARS_C)
    out["years_P"] = np.array(L.YEARS_P)
    os.makedirs(OUTDIR, exist_ok=True)
    np.savez(os.path.join(OUTDIR, "scan_accum.npz"), **out)
    np.save(os.path.join(OUTDIR, "progress_done.npy"), np.array([time.time() - t0]))
    print("DONE %.1fs -> %s" % (time.time() - t0, OUTDIR), flush=True)


def test_one():
    t0 = time.time()
    w = "C"
    a = dict(Ny=np.zeros((1, 2, NID, NID, NID)), Sy=np.zeros((1, 2, NID, NID, NID)),
             Qy=np.zeros((1, 2, NID, NID, NID)), Ns=np.zeros((NSYM, 2, NID, NID, NID)),
             Ss=np.zeros((NSYM, 2, NID, NID, NID)), Qs=np.zeros((NSYM, 2, NID, NID, NID)))
    # hack: run_window expects year array of right size; use C but acc only 1 year -> use real ny
    ny = len(L.YEARS_C)
    for k in ("Ny", "Sy", "Qy"):
        a[k] = np.zeros((ny, 2, NID, NID, NID))
    base = np.zeros((NSYM, 2, 3))
    run_window("C", a["Ny"], a["Sy"], a["Qy"], a["Ns"], a["Ss"], a["Qs"], base,
               syms=["USA500IDXUSD"], verbose=True)
    print("TEST DONE %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_one()
    else:
        full_run()
