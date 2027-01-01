#!/usr/bin/env python3
"""idxw4_exits — grid d'exits (hold/tp/sl/trail) sur 2 jeux d'entrees M5 indices.

Sortie : results/idxw4_exits.json + affichage condense.
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idxw4_sim as S

RES = os.path.join(S.BASE_DIR, "repo_agent", "results")
HOLDS = [48, 96, 144, 288, 576]
TPS = [4, 6, 8, 10, 12]
SLS = [1.5, 2.0, 2.5, 3.0, 4.0]
TRAILS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]   # 0=off, k = peak - k*ATR(entree)
YEARS_C = list(range(2012, 2018))
YEARS_S = list(range(2019, 2027))


def yr(ts):
    return ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970


def eval_windows(P, ev, t, res, wmasks):
    out = {}
    sy = yr(t[ev])
    for wn, mask in wmasks.items():
        idx0 = np.nonzero(mask(sy))[0]
        if len(idx0) == 0:
            out[wn] = dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, years={})
            continue
        keep = S.sequential(ev[idx0], res["rr"][idx0], res["exit_j"][idx0])
        st = S.stats(res["rr"][idx0], ev[idx0], t, keep)
        # par annee
        peryear = {}
        evk = ev[idx0][keep]; rrk = res["rr"][idx0][keep]
        yk = yr(t[evk])
        for y in sorted(set(yk.tolist())):
            m = yk == y
            r = rrk[m]
            eq = np.cumsum(r)
            peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
            dd = float(np.max(peak - eq))
            peryear[int(y)] = dict(n=int(m.sum()), R=round(float(r.sum()), 3),
                                   mean=round(float(r.mean()), 4) if m.sum() else 0.0,
                                   dd=round(dd, 3),
                                   rdd=round(float(r.sum()) / dd, 2) if dd > 0 else 0.0)
        out[wn] = dict(n=st["n"], R=st["R"], mean=st["mean"], dd=st["dd"], rdd=st["rdd"],
                       t=st["t"], years=peryear)
    return out


def run_symbol(sym, kind, max_cfg=None):
    t0 = time.time()
    meta, ev = S.build_events(sym, kind)
    t = meta["t"]
    P = S.build_paths(meta, ev, maxk=576)
    wmasks = {"C_2012_2017": lambda y: (y >= 2012) & (y <= 2017),
              "SEL_2019_2026": lambda y: (y >= 2019) & (y <= 2026)}
    rows = []
    cfg_id = 0
    for sl in SLS:
        for tp in TPS:
            for hold in HOLDS:
                for tr in TRAILS:
                    if max_cfg and cfg_id >= max_cfg:
                        break
                    res = S.sim_config(P, sl, tp, hold, trail=tr)
                    w = eval_windows(P, ev, t, res, wmasks)
                    rows.append(dict(sl=sl, tp=tp, hold=hold, trail=tr, **w))
                    cfg_id += 1
    print("  %s/%s events=%d cfg=%d en %.1fs" % (sym, kind, len(ev), len(rows), time.time() - t0), flush=True)
    return dict(sym=sym, kind=kind, n_events=int(len(ev)), rows=rows), meta, ev, P


def extra_exit_study(P, ev, t, ema_arrays, sl=2.5, tp=8.0, hold=288, trail=0):
    """sorties 'retour EMA' / 'retour H4' en plus des SL/TP/hold."""
    n = len(t)
    j = np.minimum(P["j"], n - 1)
    ex = {}
    for p, arr in ema_arrays.items():
        ex["ema%d_cross" % p] = P["c"] < arr[j]
    ex["c4_clear"] = ~P["c4bar_j"]
    sy = yr(t[ev])
    wmasks = {"C_2012_2017": lambda y: (y >= 2012) & (y <= 2017),
              "SEL_2019_2026": lambda y: (y >= 2019) & (y <= 2026)}
    out = {}
    # reference sans sortie signal
    res0 = S.sim_config(P, sl, tp, hold, trail=trail)
    out["none"] = eval_windows(P, ev, t, res0, wmasks)
    for name, EX in ex.items():
        res = S.sim_config(P, sl, tp, hold, trail=trail, extra_exit=EX)
        out[name] = eval_windows(P, ev, t, res, wmasks)
    return out


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    outp = os.path.join(RES, "idxw4_exits.json")
    out = {}
    if os.path.exists(outp):
        try:
            out = json.load(open(outp))
        except Exception:
            out = {}
    t0 = time.time()
    jobs = [("ESPIDXEUR", "A"), ("ESPIDXEUR", "B"), ("USA500IDXUSD", "B"),
            ("USATECHIDXUSD", "B"), ("DEUIDXEUR", "B"), ("XAUUSD", "B")]
    for sym, kind in jobs:
        key = "%s_%s" % (sym, kind)
        if which == "all" or which == key:
            print("== %s %s" % (sym, kind), flush=True)
            r, meta, ev, P = run_symbol(sym, kind)
            out[key] = r
            json.dump(out, open(outp, "w"))
    print("TOTAL %.1fs" % (time.time() - t0), flush=True)
