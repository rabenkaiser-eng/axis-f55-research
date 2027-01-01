#!/usr/bin/env python3
"""idxw6_refine — raffinement autour de v5 (b_ema & b_rsi & b_bb & b_hh) + trail/session."""
import os, sys, time, json
import numpy as np
from idxw6_dip_engine import (load_sym, build_features, dip_conditions, variant_mask,
                              session_mask, build_paths, sim, sequential, stats, per_year)

OUT = r"C:/EAFarm/repo_agent/results/idxw6_refine.json"
IDX = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR"]
XAU = "XAUUSD"


def run_cfg(FE, v, rt, bt, sess, sl, tp, hold, trail, syms):
    acc = []
    for sym in syms:
        F = FE[sym]
        B = dip_conditions(F, rt, bt)
        m = variant_mask(B, v) & F["valid"] & session_mask(F["hour"], sess)
        ev = np.nonzero(m)[0]
        ev = ev[ev + 1 < F["n"]]
        if len(ev) == 0:
            continue
        P = build_paths(F, ev, maxk=hold)
        rr, exit_j = sim(P, sl, tp, hold, trail)
        keep = sequential(P["ev"], exit_j)
        if len(keep) == 0:
            continue
        acc.append((sym, rr[keep], P["years"][keep]))
    if not acc:
        return None
    rr_cat = np.concatenate([x[1] for x in acc])
    yr_cat = np.concatenate([x[2] for x in acc])
    st = stats(rr_cat, np.arange(len(rr_cat)), yr_cat)
    st["per_year"] = per_year(rr_cat, np.arange(len(rr_cat)), yr_cat)
    st["per_sym"] = {}
    for sym, rr, yrs in acc:
        st["per_sym"][sym] = stats(rr, np.arange(len(rr)), yrs)
    return st


def main():
    t0 = time.time()
    FE = {s: build_features(s) for s in IDX + [XAU]}
    print("loaded %.1fs" % (time.time() - t0), flush=True)
    out = dict(results=[], trail=[], sess=[], xau=None, v4=None)
    # 1) grid v5
    for bt in (15, 18, 22):
        for rt in (35, 38, 40, 42, 45, 50):
            for sl in (1.0, 1.25, 1.5, 2.0):
                for tp in (8.0, 10.0):
                    for hold in (48, 96):
                        st = run_cfg(FE, 5, rt, bt, 0, sl, tp, hold, 0, IDX)
                        if st and st["n"] >= 150:
                            out["results"].append(dict(v=5, rsi=rt, bbw=bt, sess=0, sl=sl, tp=tp,
                                                       hold=hold, trail=0, **{k: v for k, v in st.items() if k not in ("per_sym", "per_year")}))
        print(" bbw", bt, "%.1fs" % (time.time() - t0), flush=True)
    out["results"].sort(key=lambda r: (-r["rdd"], -r["R"]))
    print("top refine by R/dd:")
    for r in out["results"][:12]:
        print("  rsi=%d bbw=%d sl=%.2f tp=%.0f H%d n=%d R=%+.1f mean=%+.3f dd=%.1f rdd=%.2f t=%+.2f" % (
            r["rsi"], r["bbw"], r["sl"], r["tp"], r["hold"], r["n"], r["R"], r["mean"], r["dd"], r["rdd"], r["t"]), flush=True)
    b = out["results"][0]
    print("best:", b, flush=True)

    # 2) trail sweep on best
    for tr in (0, 1, 2, 3, 4, 5):
        st = run_cfg(FE, b["v"], b["rsi"], b["bbw"], 0, b["sl"], b["tp"], b["hold"], tr, IDX)
        if st:
            out["trail"].append(dict(trail=tr, **{k: v for k, v in st.items() if k not in ("per_sym", "per_year")}))
            print(" trail", tr, {k: st[k] for k in ("n", "R", "mean", "dd", "rdd", "t")}, flush=True)

    # 3) session sweep on best
    for sess in (0, 1, 2, 3, 14, 16):
        st = run_cfg(FE, b["v"], b["rsi"], b["bbw"], sess, b["sl"], b["tp"], b["hold"], 0, IDX)
        if st:
            out["sess"].append(dict(sess=sess, **{k: v for k, v in st.items() if k not in ("per_sym", "per_year")}))
            print(" sess", sess, {k: st[k] for k in ("n", "R", "mean", "dd", "rdd", "t")}, flush=True)

    # 4) detailed per-year / per-sym / XAU for best
    out["xau"] = dict(best=run_cfg(FE, b["v"], b["rsi"], b["bbw"], 0, b["sl"], b["tp"], b["hold"], 0, [XAU]),
                      idx=run_cfg(FE, b["v"], b["rsi"], b["bbw"], 0, b["sl"], b["tp"], b["hold"], 0, IDX))
    # 5) v4 comparator
    st4 = run_cfg(FE, 4, 50, 18, 0, 1.5, 8.0, 48, 0, IDX)
    out["v4"] = st4
    print("v4:", {k: st4[k] for k in ("n", "R", "mean", "dd", "rdd", "t")} if st4 else None, flush=True)
    print("best detail per_year:", out["xau"]["idx"]["per_year"], flush=True)
    print("XAU:", {k: out["xau"]["best"][k] for k in ("n", "R", "mean", "dd", "rdd", "t")}, flush=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print("saved", OUT, "%.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
