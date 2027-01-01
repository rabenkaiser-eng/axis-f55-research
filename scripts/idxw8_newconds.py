#!/usr/bin/env python3
"""idxw8_newconds.py — verification independante des NOUVEAUX gCond ids 72..79 (W8).

Reproduit la semantique causale de idxw1_oracle_features (feature sur la barre t,
forward R = (close[t+h]-close[t])/ATR14_M5[t], long) sur duka_m5 2013-2017,
5 symboles (USA500, USATECH, DEU, FRA, XAU).

Ids testes (seuils physiques figes dans AXIS_V5_W8_conds.mq5) :
  72 bbw_rel < 0.00143      (M5/rev)   73 bbw_rel > 0.0028
  74 h4_did  < -12.43       (H4/look)
  75 h4_e50_200 < -3.259    (H4/look)  76 h4_e50_200 > +3.0
  77 dhh100  > 9.219        (M5/rev)
  78 cp      < 0.2129       (M5/rev)   79 lw < 0.06803 (M5/rev)

Sortie : results/idxw8_newconds.json
"""
import json, os, sys, time, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idxw1_oracle_features as O

REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "results", "idxw8_newconds.json")
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]
YEARS = [2013, 2014, 2015, 2016, 2017]
HORIZONS = [12, 48]

IDS = {
    72: ("bbw_rel low (<0.00143)", "M5"),
    73: ("bbw_rel high (>0.0028)", "M5"),
    74: ("h4_did low (<-12.43)", "H4"),
    75: ("h4_e50_200 low (<-3.259)", "H4"),
    76: ("h4_e50_200 high (>+3.0)", "H4"),
    77: ("dhh100 high (>9.219)", "M5"),
    78: ("cp low (<0.2129)", "M5"),
    79: ("lw low (<0.06803)", "M5"),
}


def h4_prev_map(t, o, h, l, c, v):
    secs = 14400
    idx = (t.astype(np.int64) // secs)
    uniq, inv = np.unique(idx, return_inverse=True)
    n = len(uniq)
    Hh = np.full(n, -1e18); Hl = np.full(n, 1e18); Hc = np.zeros(n)
    np.maximum.at(Hh, inv, h); np.minimum.at(Hl, inv, l)
    Hc[inv] = c
    A4 = O.atr14(Hh, Hl, Hc)
    ADX4, DID4 = O.adx14(Hh, Hl, Hc)
    E50 = O.ema(Hc, 50); E200 = O.ema(Hc, 200)
    e50_200 = (E50 - E200) / np.maximum(A4, 1e-12)
    arr_did = np.full(n, np.nan); arr_did[1:] = DID4[:-1]
    arr_e = np.full(n, np.nan); arr_e[1:] = e50_200[:-1]
    return arr_did[inv], arr_e[inv]


def main():
    t0 = time.time()
    cal = [(datetime.date(y, 1, 1) - datetime.date(1970, 1, 1)).days for y in YEARS]
    cal.append((datetime.date(YEARS[-1] + 1, 1, 1) - datetime.date(1970, 1, 1)).days)
    cal = np.array(cal)
    ny, nh, ns, ni = len(YEARS), len(HORIZONS), len(SYMS), len(IDS)
    base_n = np.zeros((nh, ny)); base_s = np.zeros((nh, ny))
    N = np.zeros((ni, nh, ny)); S = np.zeros((ni, nh, ny)); Q = np.zeros((ni, nh, ny))
    SN = np.zeros((ni, ns, nh)); SS = np.zeros((ni, ns, nh)); SQ = np.zeros((ni, ns, nh))
    ids = sorted(IDS)

    for si, sym in enumerate(SYMS):
        d = O.load_sym(sym, YEARS)
        if d is None:
            print("skip", sym); continue
        t, o, h, l, c, v = d
        A = O.atr14(h, l, c); As = np.maximum(A, 1e-12)
        fw = np.full((nh, len(c)), np.nan)
        for hi, hz in enumerate(HORIZONS):
            fw[hi][:-hz] = (c[hz:] - c[:-hz]) / As[:-hz]
        days = (t.astype(np.int64) // 86400)
        yidx = np.searchsorted(cal, days, side="right") - 1
        ok_y = (yidx >= 0) & (yidx < ny)
        yidx = np.where(ok_y, yidx, 0)
        valid = np.isfinite(c) & (A > 1e-5 * c)
        for hi in range(nh):
            m = valid & np.isfinite(fw[hi]) & ok_y
            base_n[hi] += np.bincount(yidx[m], minlength=ny)
            base_s[hi] += np.bincount(yidx[m], weights=fw[hi][m], minlength=ny)

        # --- M5 features (barre t) ---
        m20 = O.sma(c, 20)
        v20 = O.sma(c * c, 20) - m20 * m20
        sd20 = np.sqrt(np.maximum(v20, 0.0))
        bbw_rel = 4.0 * sd20 / np.maximum(m20, 1e-12)
        hh100 = O.rolling_max(h, 100)
        dhh100 = (hh100 - c) / As
        rng = h - l
        rngs = np.maximum(rng, 1e-12)
        cp = (c - l) / rngs
        lw = (np.minimum(o, c) - l) / rngs
        # --- H4 features (derniere barre H4 cloturee) ---
        h4_did, h4_e50_200 = h4_prev_map(t, o, h, l, c, v)

        masks = {
            72: bbw_rel < 0.00143,
            73: bbw_rel > 0.0028,
            74: h4_did < -12.43,
            75: h4_e50_200 < -3.259,
            76: h4_e50_200 > 3.0,
            77: dhh100 > 9.219,
            78: (rng > 0) & (cp < 0.2129),
            79: (rng > 0) & (lw < 0.06803),
        }
        for k, iid in enumerate(ids):
            mm = masks[iid] & valid & ok_y
            if not mm.any():
                continue
            ys = yidx[mm]
            for hi in range(nh):
                f = fw[hi][mm]
                ok = np.isfinite(f)
                if not ok.any():
                    continue
                yy = ys[ok]; ff = f[ok]
                N[k, hi] += np.bincount(yy, minlength=ny)
                S[k, hi] += np.bincount(yy, weights=ff, minlength=ny)
                Q[k, hi] += np.bincount(yy, weights=ff * ff, minlength=ny)
                SN[k, si, hi] = ok.sum()
                SS[k, si, hi] = ff.sum()
                SQ[k, si, hi] = (ff * ff).sum()
        print("  %s (%.0fs)" % (sym, time.time() - t0), flush=True)

    BASE = np.where(base_n > 0, base_s / np.maximum(base_n, 1), 0.0)
    rows = []
    for k, iid in enumerate(ids):
        desc, tf = IDS[iid]
        for hi, hz in enumerate(HORIZONS):
            n_y = N[k, hi]
            n_ = n_y.sum()
            if n_ < 50:
                continue
            s_ = S[k, hi].sum(); m = s_ / n_
            var = max(Q[k, hi].sum() / n_ - m * m, 1e-18)
            se = np.sqrt(var / n_)
            t_adj = m / se / np.sqrt(float(hz))
            yr_n = n_y
            yr_m = np.where(yr_n > 0, S[k, hi] / np.maximum(yr_n, 1), 0.0)
            yu = yr_n >= 50
            w = np.where(yu, yr_n, 0.0)
            wt = max(w.sum(), 1.0)
            base_w = float((BASE[hi] * w).sum() / wt)
            excess = float((np.where(yu, yr_m - BASE[hi], 0.0) * w).sum() / wt)
            t_ex = (m - base_w) / se / np.sqrt(float(hz))
            ex_yr = yr_m - BASE[hi]
            pos = float(((ex_yr > 0) & yu).sum() / max(yu.sum(), 1))
            pos_raw = float(((yr_m > 0) & yu).sum() / max(yu.sum(), 1))
            per_sym = {}
            for sj, sy in enumerate(SYMS):
                nn = SN[k, sj, hi]; ss = SS[k, sj, hi]
                if nn < 50:
                    continue
                mm = ss / nn
                vv = max(SQ[k, sj, hi] / nn - mm * mm, 1e-18)
                se2 = np.sqrt(vv / nn)
                per_sym[sy] = [int(nn), round(float(mm - base_w), 4),
                               round(float((mm - base_w) / se2 / np.sqrt(float(hz))), 2)]
            rows.append(dict(id=iid, desc=desc, tf=tf, hz=hz, n=int(n_),
                             mean=float(m), excess=excess,
                             t_adj=float(t_adj), t_ex_adj=float(t_ex),
                             pos_years=pos, pos_years_raw=pos_raw,
                             per_year=[round(float(x), 4) for x in ex_yr],
                             per_year_mean=[round(float(x), 4) for x in yr_m],
                             per_sym=per_sym))
    json.dump(dict(syms=SYMS, years=YEARS, horizons=HORIZONS,
                   baseline=BASE.tolist(), rows=rows), open(OUT, "w"), indent=1)

    print("\n=== W8 nouveaux gCond ids 72..79 — 5 indices 2013-2017 (pooled) ===")
    print("%-3s %-28s %-2s %3s %7s %7s %7s %7s %7s %5s  %s" %
          ("id", "feature", "tf", "h", "n", "E[R]", "excess", "t_ex", "t_adj", "pos%", "excess/year"))
    for r in rows:
        print("%-3d %-28s %-2s %3d %7d %+7.4f %+7.4f %+7.2f %+7.2f %5.0f  %s" %
              (r["id"], r["desc"], r["tf"], r["hz"], r["n"], r["mean"], r["excess"],
               r["t_ex_adj"], r["t_adj"], 100 * r["pos_years"],
               " ".join("%+.3f" % x for x in r["per_year"])))
    print("\n=== detail par symbole (excess, t_ex) ===")
    for r in rows:
        if r["hz"] != 12:
            continue
        print("id%-2d %-28s | " % (r["id"], r["desc"]) +
              " ".join("%s:%+.3f(t=%+.1f,n=%d)" % (k[:5], v[1], v[2], v[0])
                       for k, v in r["per_sym"].items()))
    print("\nrows=%d -> %s (%.0fs)" % (len(rows), OUT, time.time() - t0))


if __name__ == "__main__":
    main()
