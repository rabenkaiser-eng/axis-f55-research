#!/usr/bin/env python3
"""idxm1_dd.py - R/dd (max drawdown en R, sequence chronologique poollee)
pour les candidats issus de idxm1_select.py."""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idxm1_lib as L

OUT = "C:/EAFarm/work_idxm1/dd_metrics.json"

def main():
    recs = json.load(open("C:/EAFarm/work_idxm1/candidates.json"))
    cands = [r for r in recs if r["rC"] > 0 and r["rP"] > 0 and r["tC"] >= 1.5 and r["tP"] >= 1.5]
    print("candidates passed r/t:", len(cands), flush=True)
    res = {"C": [None] * len(cands), "P": [None] * len(cands)}
    # precompute keys
    keys = [(r["hz"], 1 if r["dir"] == "LONG" else -1, r["i"], r["j"], r["k"]) for r in cands]
    t0 = time.time()
    for w in ("C", "P"):
        lt = [[] for _ in cands]
        lr = [[] for _ in cands]
        for sym in L.SYMS:
            d = L.load_window(sym, w)
            if d is None:
                continue
            t, o, h, l, c, v = d
            n = len(c)
            rw = L.atr_wilder(h, l, c, 14)
            c5 = L.cond_masks(o, h, l, c, v, t)
            om, hm, lm, cm, vm, tm, inv, uniq = L.resample(t, o, h, l, c, v, 1800)
            bm = L.cond_masks(om, hm, lm, cm, vm, tm)
            oh, hh, lh, ch, vh, th, invh, uniqh = L.resample(t, o, h, l, c, v, 14400)
            ah = L.cond_masks(oh, hh, lh, ch, vh, th)
            b_prev = np.zeros_like(bm); b_prev[1:] = bm[:-1]
            b_m5 = b_prev[inv]
            tb = uniq * 1800
            h4_times = uniqh * 14400
            cur_h4 = (tb // 14400) * 14400
            h4idx = np.searchsorted(h4_times, cur_h4, side="left") - 1
            hi_m5 = h4idx[inv]
            ok = hi_m5 >= 0
            a_m5 = np.zeros((n, L.NID), dtype=bool)
            a_m5[ok] = ah[hi_m5[ok]]
            rr = {}
            vv = {}
            for hz in (12, 48):
                r = np.full(n, np.nan)
                if n > hz:
                    r[:-hz] = (c[hz:] - c[:-hz]) / np.maximum(rw[:-hz], 1e-12)
                rr[hz] = r
                vv[hz] = np.isfinite(r) & (rw > 1e-5 * c)
            for ci, (hz, dsign, i, j, k) in enumerate(keys):
                m = a_m5[:, i] & b_m5[:, j] & c5[:, k] & vv[hz]
                if m.any():
                    ls = lt[ci]; lrs = lr[ci]
                    ls.append(t[m])
                    lrs.append((dsign * rr[hz][m]).astype(np.float32))
            print("  %s %s (%.1fs)" % (w, sym, time.time() - t0), flush=True)
        for ci, (hz, dsign, i, j, k) in enumerate(keys):
            if not lt[ci]:
                res[w][ci] = dict(n=0, totalR=0.0, maxdd=0.0, rdd=0.0, mean=0.0)
                continue
            tt = np.concatenate(lt[ci]); rr_ = np.concatenate(lr[ci])
            order = np.argsort(tt, kind="mergesort")
            rr_ = rr_[order]
            eq = np.cumsum(rr_.astype(np.float64))
            peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
            dd = float(np.max(peak - eq))
            tot = float(eq[-1])
            res[w][ci] = dict(n=int(len(rr_)), totalR=tot, maxdd=dd,
                              rdd=float(tot / dd) if dd > 1e-9 else float("inf"),
                              mean=float(tot / len(rr_)))
        print("window %s done (%.1fs)" % (w, time.time() - t0), flush=True)
    json.dump({"cands": cands, "res": res}, open(OUT, "w"))
    print("saved", OUT, flush=True)

if __name__ == "__main__":
    main()
