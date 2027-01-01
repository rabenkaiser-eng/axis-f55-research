"""M4 refinement: evaluate shortlisted rules on FULL M5 (C 2013-2017 and post-C 2018-2026).
Selection was performed only on C sample; post-C is out-of-sample validation.
Outputs refine.json with per-window / per-year / per-symbol stats and R/dd."""
import os, sys, json, time
import numpy as np
import pandas as pd
import idxm4_common as C

WORK = C.WORK
FEAT = C.FEAT_NAMES
FI = {n: i for i, n in enumerate(FEAT)}
EXITS = C.EXITS
EN = C.EXIT_NAMES


def load_candidates(npool=18, nsym=5, per_exit=1):
    cands = {}
    def add(cond_ids, e, src):
        key = (tuple(int(x) for x in cond_ids), int(e))
        if len(key[0]) < 2 or len(key[0]) > 4:
            return
        cands.setdefault(key, set()).add(src)
    for name in ["pool"] + C.SYMS:
        d = json.load(open(os.path.join(WORK, "search_%s.json" % name)))
        top = [r for r in d["top"] if 2 <= len(r["cond_ids"]) <= 4]
        ntake = npool if name == "pool" else nsym
        for r in top[:ntake]:
            add(r["cond_ids"], r["exit"], name)
        if name == "pool":
            # best per exit
            seen_e = {}
            for r in top:
                e = r["exit"]
                if e not in seen_e:
                    seen_e[e] = r
                    add(r["cond_ids"], e, name + "_exitbest")
    return cands


def cond_meta_load():
    npz = np.load(os.path.join(WORK, "condmeta_pool.npz"), allow_pickle=True)
    meta = [(str(a), str(b), float(c)) for a, b, c in npz["conds"]]
    labels = ["%s%s%.6g" % (fn, op, thr) for fn, op, thr in meta]
    return meta, labels


def build_mask(F, conds, meta):
    m = np.ones(F.shape[0], dtype=bool)
    for c in conds:
        fn, op, thr = meta[c]
        v = F[:, FI[fn]]
        m &= (v < thr) if op == "<" else (v > thr)
    return m


def year_of(t):
    return pd.to_datetime(t, unit="s").year.to_numpy(np.int16)


def window_stats(t, R, year, sym, hold):
    """t,R,year,sym arrays for one window pool. Returns stats dict."""
    if len(t) == 0:
        return dict(n=0)
    order = np.argsort(t, kind="mergesort")
    t = t[order]; R = R[order]; year = year[order]; sym = sym[order]
    n = int(len(R))
    mean = float(R.mean()); std = float(R.std())
    total = float(R.sum())
    cum = np.cumsum(R.astype(np.float64))
    peak = np.maximum.accumulate(cum)
    dd = peak - cum
    maxdd = float(dd.max()) if n else 0.0
    rdd = float(total / maxdd) if maxdd > 1e-9 else float("nan")
    tnaive = mean / std * np.sqrt(n) if std > 1e-12 else 0.0
    tadj = tnaive / np.sqrt(hold)  # full M5 step=1
    yrs = {}
    for y in range(2013, 2027):
        mk = year == y
        if mk.any():
            rr = R[mk]
            yrs[str(y)] = dict(n=int(mk.sum()), mean=float(rr.mean()),
                               total=float(rr.sum()),
                               pos=bool(rr.sum() > 0))
    vals = [v["mean"] for v in yrs.values() if v["n"] >= 20]
    pos_years = sum(1 for x in vals if x > 0)
    bysym = {}
    for si, s in enumerate(C.SYMS):
        mk = sym == si
        if mk.any():
            rr = R[mk]
            bysym[s] = dict(n=int(mk.sum()), mean=float(rr.mean()),
                            total=float(rr.sum()))
    return dict(n=n, mean=mean, total=total, maxdd=maxdd, rdd=rdd,
                t_adj=float(tadj), by_year={str(y): v for y, v in yrs.items()},
                n_years=len(vals), pos_years=pos_years,
                pct_years_pos=float(pos_years / max(len(vals), 1)),
                by_sym=bysym)


def main():
    t_start = time.time()
    meta, labels = cond_meta_load()
    cands = load_candidates(npool=18, nsym=5, per_exit=1)
    keys = list(cands.keys())
    print("candidates:", len(keys), flush=True)
    # storage per candidate per window: lists of arrays
    store = {}
    for key in keys:
        store[key] = {
            "C": {"t": [], "R": [], "year": [], "sym": []},
            "P": {"t": [], "R": [], "year": [], "sym": []},
        }
    for si, s in enumerate(C.SYMS):
        t0 = time.time()
        for win, fn in (("C", "fullC_%s.npz" % s), ("P", "fullP_%s.npz" % s)):
            d = np.load(os.path.join(WORK, fn))
            t = d["t"]; o = d["o"]; h = d["h"]; l = d["l"]; c = d["c"]; atr = d["atr"]; F = d["F"]
            n = len(c)
            warm = np.zeros(n, dtype=bool)
            warm[260:] = True
            warm &= np.isfinite(F).all(axis=1)
            yr = year_of(t)
            symi = np.full(n, si, dtype=np.int8)
            for key in keys:
                conds, e = key
                hold = EXITS[e][1]
                m = build_mask(F, conds, meta)
                m &= warm
                m[max(0, n - hold - 1):] = False
                idx = np.flatnonzero(m)
                if len(idx):
                    okv = (atr[idx] / np.maximum(c[idx], 1e-12) > 1e-4) & (c[idx] > 0)
                    okv &= (t[idx + hold] - t[idx]) <= hold * 900
                    idx = idx[okv]
                if len(idx) == 0:
                    continue
                R = C.simulate_exit(idx, o, h, l, c, atr, EXITS[e])
                st = store[key][win]
                st["t"].append(t[idx].astype(np.int32))
                st["R"].append(R)
                st["year"].append(yr[idx])
                st["sym"].append(symi[idx])
            del d, t, o, h, l, c, atr, F, warm, yr, symi
        print("  %s done %.1fs (%.1fs)" % (s, time.time() - t0, time.time() - t_start), flush=True)

    # assemble and compute stats
    out = []
    for key in keys:
        conds, e = key
        hold = EXITS[e][1]
        res = dict(conds=list(conds), cond_text=[labels[c] for c in conds],
                   exit=int(e), exit_name=EN[e], hold=hold)
        for win in ("C", "P"):
            st = store[key][win]
            if st["t"]:
                t = np.concatenate(st["t"]); R = np.concatenate(st["R"])
                year = np.concatenate(st["year"]); sym = np.concatenate(st["sym"])
                ws = window_stats(t, R, year, sym, hold)
            else:
                ws = dict(n=0)
            res[win] = ws
        # aggregate 2013-2026 from both windows
        allt = []; allR = []; ally = []; alls = []
        for win in ("C", "P"):
            st = store[key][win]
            allt += st["t"]; allR += st["R"]; ally += st["year"]; alls += st["sym"]
        if allt:
            t = np.concatenate(allt); R = np.concatenate(allR)
            year = np.concatenate(ally); sym = np.concatenate(alls)
            res["all"] = window_stats(t, R, year, sym, hold)
        else:
            res["all"] = dict(n=0)
        # summary score: C R/dd primary, require post-C positive validation flag
        c_rdd = res["C"].get("rdd", float("nan"))
        p_rdd = res["P"].get("rdd", float("nan"))
        c_mean = res["C"].get("mean", 0)
        p_mean = res["P"].get("mean", 0)
        res["validated"] = bool(res["C"].get("n", 0) >= 2000 and c_mean > 0 and p_mean > 0)
        res["c_rdd"] = c_rdd
        res["p_rdd"] = p_rdd
        out.append(res)
    # ranking
    out_c = sorted([r for r in out if r["C"].get("n", 0) >= 2000],
                   key=lambda r: -(r["C"].get("rdd", -1e9) if np.isfinite(r["C"].get("rdd", -1e9)) else -1e9))
    out_val = sorted([r for r in out if r["validated"]],
                     key=lambda r: -(min(r["C"].get("rdd", 0) if np.isfinite(r["C"].get("rdd", 0)) else 0,
                                         r["P"].get("rdd", 0) if np.isfinite(r["P"].get("rdd", 0)) else 0)))
    res = dict(n_eval_candidates=len(keys), elapsed=float(time.time() - t_start),
               ranking_c_rdd=out_c, ranking_validated=out_val, all=out)
    json.dump(res, open(os.path.join(WORK, "refine.json"), "w"), indent=1)
    print("saved refine.json, %.1fs" % (time.time() - t_start), flush=True)
    # print top 15 by C R/dd
    print("\nTOP by C R/dd (n>=2000 full):")
    for r in out_c[:15]:
        print("  C rdd %.2f (n %d mean %.3f tadj %.2f) | P rdd %.2f (n %d mean %.3f) | %s | %s" % (
            r["C"].get("rdd", float("nan")), r["C"].get("n", 0), r["C"].get("mean", 0),
            r["C"].get("t_adj", 0), r["P"].get("rdd", float("nan")),
            r["P"].get("n", 0), r["P"].get("mean", 0), r["exit_name"], " & ".join(r["cond_text"])))
    print("\nTOP validated (C and post-C mean>0) by min(R/dd):")
    for r in out_val[:15]:
        print("  minrdd %.2f | C rdd %.2f n %d mean %.3f tadj %.2f | P rdd %.2f n %d mean %.3f | %s | %s" % (
            min(r["C"]["rdd"], r["P"]["rdd"]), r["C"]["rdd"], r["C"]["n"], r["C"]["mean"],
            r["C"]["t_adj"], r["P"]["rdd"], r["P"]["n"], r["P"]["mean"],
            r["exit_name"], " & ".join(r["cond_text"])))


if __name__ == "__main__":
    main()
