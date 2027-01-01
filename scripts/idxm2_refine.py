#!/usr/bin/env python3
"""M2 - refine candidate conditions on FULL M5 (step=1, pooled 5 indices):
per-window n/mean/t_adj, per-year mean (exc & raw), R/dd (non-overlapping sequential),
then select final ~24 rules.
Inputs: work_idxm2/{scan1d_step4.csv, pairs_step8.csv, triples_step8.csv, conds60.json}
Output: work_idxm2/refined.csv + work_idxm2/final_rules.json
"""
import os, sys, json, time
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"
WORK = os.path.join(BASE, "work_idxm2")
HOR = (12, 48, 96)
MAIN = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]


def main():
    t0 = time.time()
    with open(os.path.join(WORK, "conds60.json")) as f:
        cj = json.load(f)
    conds = cj["conds"]
    # gather candidates
    cands = []  # dict: exprs=[(fi,side,thr)], dir, h, src, score
    seen = set()

    def add(exprs, dr, h, src, info):
        key = (tuple(sorted(exprs)), dr, h)
        if key in seen:
            return
        seen.add(key)
        cands.append({"exprs": list(exprs), "dir": int(dr), "h": int(h), "src": src, "info": info})

    # 1D top
    d1 = pd.read_csv(os.path.join(WORK, "scan1d_step4.csv"))
    el1 = d1[(d1.nC >= 2000) & (d1.tC >= 3.0) & (d1.meanC > 0) & (d1.meanP > 0)]
    for _, r in el1.sort_values("meanC", ascending=False).head(35).iterrows():
        add([(int(r.fi), int(r.side), float(r.thr))], r.dir, r.h, "1D", f"{r.feat} {'<=' if r.side==0 else '>='} {r.thr:.4g} q{r.q}")
    for _, r in el1.sort_values("tC", ascending=False).head(15).iterrows():
        add([(int(r.fi), int(r.side), float(r.thr))], r.dir, r.h, "1D", f"{r.feat} {'<=' if r.side==0 else '>='} {r.thr:.4g} q{r.q}")

    def label(exprs):
        out = []
        for (fi, side, thr) in exprs:
            c = [c for c in conds if c["fi"] == fi and abs(c["thr"] - thr) < 1e-9]
            nm = c[0]["feat"] if c else "f%d" % fi
            q = (",q%.2f" % c[0]["q"]) if c else ""
            out.append("%s%s%.4g%s" % (nm, "<=" if side == 0 else ">=", thr, q))
        return " & ".join(out)

    # 2D top
    dp = pd.read_csv(os.path.join(WORK, "pairs_step8.csv"))
    elp = dp[(dp.nC >= 1000) & (dp.tC >= 3.0) & (dp.meanC > 0) & (dp.meanP > 0)]
    for _, r in elp.sort_values("meanC", ascending=False).head(45).iterrows():
        add([(conds[int(r.i)]["fi"], conds[int(r.i)]["side"], conds[int(r.i)]["thr"]),
             (conds[int(r.j)]["fi"], conds[int(r.j)]["side"], conds[int(r.j)]["thr"])],
            r.dir, r.h, "2D", "pair %d&%d" % (r.i, r.j))
    # 3D top
    dt = pd.read_csv(os.path.join(WORK, "triples_step8.csv"))
    elt = dt[(dt.nC >= 1000) & (dt.tC >= 3.0) & (dt.meanC > 0) & (dt.meanP > 0)]
    for _, r in elt.sort_values("meanC", ascending=False).head(60).iterrows():
        add([(conds[int(r.i)]["fi"], conds[int(r.i)]["side"], conds[int(r.i)]["thr"]),
             (conds[int(r.j)]["fi"], conds[int(r.j)]["side"], conds[int(r.j)]["thr"]),
             (conds[int(r.k)]["fi"], conds[int(r.k)]["side"], conds[int(r.k)]["thr"])],
            r.dir, r.h, "3D", "trip %d&%d&%d" % (r.i, r.j, r.k))
    print("candidates:", len(cands), "load prep %.1fs" % (time.time() - t0), flush=True)

    need_fi = sorted({fi for c in cands for (fi, _, _) in c["exprs"]})
    z0 = np.load(os.path.join(WORK, "feat_%s.npz" % MAIN[0]))
    names = [str(s) for s in z0["names"]]
    del z0
    ncand = len(cands)
    # accumulators
    acc = {k: np.zeros(ncand) for k in ["n", "s", "q", "nC", "sC", "qC", "nP", "sP", "qP"]}
    years = list(range(2012, 2027))
    yN = {y: np.zeros(ncand) for y in years}
    yS = {y: np.zeros(ncand) for y in years}
    trades_t = [[] for _ in range(ncand)]
    trades_r = [[] for _ in range(ncand)]
    trades_w = [[] for _ in range(ncand)]

    for sym in MAIN:
        z = np.load(os.path.join(WORK, "feat_%s.npz" % sym))
        feats = {fi: z["f_" + names[fi]] for fi in need_fi}
        R = {h: z["R%d" % h] for h in HOR}
        year = z["year"]; tt = z["time"]
        win = z["win"]
        nmask = len(year)
        for ci, cand in enumerate(cands):
            mask = None
            for (fi, side, thr) in cand["exprs"]:
                x = feats[fi]
                m = np.isfinite(x) & ((x <= thr) if side == 0 else (x >= thr))
                mask = m if mask is None else (mask & m)
            r = R[cand["h"]].astype(np.float64)
            ok = mask & np.isfinite(r)
            sg = 1.0 if cand["dir"] == 1 else -1.0
            rv = sg * r
            n_ = ok.sum()
            if n_ == 0:
                continue
            s_ = rv[ok].sum(); q_ = (rv[ok] ** 2).sum()
            acc["n"][ci] += n_; acc["s"][ci] += s_; acc["q"][ci] += q_
            cC = ok & (win == 0); cP = ok & (win == 1)
            acc["nC"][ci] += cC.sum(); acc["sC"][ci] += rv[cC].sum(); acc["qC"][ci] += (rv[cC] ** 2).sum()
            acc["nP"][ci] += cP.sum(); acc["sP"][ci] += rv[cP].sum(); acc["qP"][ci] += (rv[cP] ** 2).sum()
            for y in years:
                ym = ok & (year == y)
                ny = int(ym.sum())
                if ny:
                    yN[y][ci] += ny; yS[y][ci] += rv[ym].sum()
            # non-overlapping sequential trades (chronological), per symbol
            idx = np.flatnonzero(ok)
            hh = cand["h"]
            sel = []
            pos = 0
            L = len(idx)
            while pos < L:
                i0 = idx[pos]
                if np.isfinite(r[i0]):
                    sel.append(i0)
                    pos = int(np.searchsorted(idx, i0 + hh))
                else:
                    pos += 1
            if sel:
                sel = np.array(sel, dtype=np.int64)
                trades_t[ci].append(tt[sel])
                trades_r[ci].append(sg * r[sel])
                trades_w[ci].append(win[sel])
        del z, feats, R
        print(" sym %s done %.1fs" % (sym, time.time() - t0), flush=True)

    # assemble results
    rows = []
    for ci, cand in enumerate(cands):
        n = acc["n"][ci]
        if n < 100:
            continue
        def ms(n_, s_, q_):
            if n_ < 2:
                return n_, np.nan, np.nan
            m = s_ / n_
            var = max(q_ / n_ - m * m, 1e-12)
            sdm = np.sqrt(var)
            t = m * np.sqrt(n_) / sdm / np.sqrt(cand["h"])
            return n_, m, t
        nF, mF, tF = ms(n, acc["s"][ci], acc["q"][ci])
        nC, mC, tC = ms(acc["nC"][ci], acc["sC"][ci], acc["qC"][ci])
        nP, mP, tP = ms(acc["nP"][ci], acc["sP"][ci], acc["qP"][ci])
        ys = {}
        ypos = 0; ytot = 0
        for y in years:
            ny = int(yN[y][ci])
            if ny >= 50:
                ytot += 1
                ym = yS[y][ci] / ny
                ys[y] = round(float(ym), 4)
                if ym > 0:
                    ypos += 1
        pct_years = 100.0 * ypos / max(ytot, 1)
        # R/dd from non-overlapping trades
        if trades_t[ci]:
            ts = np.concatenate(trades_t[ci]); rs = np.concatenate(trades_r[ci]); ws = np.concatenate(trades_w[ci])
            o = np.argsort(ts, kind="mergesort")
            rs = rs[o]; ws = ws[o]
            def stats_rdd(rvec):
                if len(rvec) == 0:
                    return 0.0, 0.0, 0.0
                eq = np.cumsum(rvec)
                peak = np.maximum.accumulate(eq)
                dd = float(np.max(peak - eq))
                tot = float(eq[-1])
                return tot, dd, (tot / dd if dd > 0 else (tot if tot > 0 else 0.0))
            totF, ddF, rddF = stats_rdd(rs)
            totC, ddC, rddC = stats_rdd(rs[ws == 0])
            totP, ddP, rddP = stats_rdd(rs[ws == 1])
            ntrF = len(rs)
        else:
            totF = ddF = rddF = totC = ddC = rddC = totP = ddP = rddP = 0.0
            ntrF = 0
        rows.append({
            "src": cand["src"], "label": label(cand["exprs"]), "exprs": cand["exprs"],
            "dir": cand["dir"], "h": cand["h"], "n": int(nF), "mean": float(mF), "t_adj": float(tF),
            "nC": int(nC), "meanC": float(mC), "tC": float(tC),
            "nP": int(nP), "meanP": float(mP), "tP": float(tP),
            "pct_years_pos": pct_years, "years": ys,
            "ntr": ntrF, "totR": totF, "maxDD": ddF, "Rdd": rddF,
            "totR_C": totC, "maxDD_C": ddC, "Rdd_C": rddC,
            "totR_P": totP, "maxDD_P": ddP, "Rdd_P": rddP,
        })
    out = pd.DataFrame(rows)
    # selection: positive in both windows, tC>=1.5 and tP>=0.8, nC>=300
    ok = out[(out.meanC > 0) & (out.meanP > 0) & (out.tC >= 1.5) & (out.tC.notna()) & (out.nC >= 300)].copy()
    print("refined:", len(out), "positive-both with tC>=1.5:", len(ok), flush=True)
    ok = ok.sort_values("Rdd", ascending=False)
    out.to_csv(os.path.join(WORK, "refined.csv"), index=False)
    cols = ["src", "label", "dir", "h", "n", "mean", "t_adj", "meanC", "tC", "meanP", "tP",
            "pct_years_pos", "ntr", "totR", "maxDD", "Rdd", "Rdd_C", "Rdd_P"]
    print(ok[cols].head(40).to_string(index=False))
    with open(os.path.join(WORK, "refined_top.json"), "w") as f:
        json.dump(ok.head(80)[cols + ["years", "exprs"]].to_dict("records"), f, indent=1, default=str)
    print("done %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
