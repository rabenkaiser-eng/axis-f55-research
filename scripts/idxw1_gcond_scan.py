#!/usr/bin/env python3
"""idxw1_gcond_scan.py — scan des PREDICATS gCond existants (ids 0..71) sur indices.

Evalue, pour chaque id gCond du template AXIS_V5_OPT_TEMPLATE.mq5 (sur M5, M30, H1, H4),
l'esperance de gain forward en R (unite ATR14 M5) a 12/48/96/288 barres, en LONG.
Reproduit fidelement la semantique "shift 1" du template (le signal est la derniere
barre CLOTUREE, l'entree se fait au close de cette barre).

Sortie : results/idxw1_gcond_scan.json + table console.
Usage : python scripts/idxw1_gcond_scan.py
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idxw1_oracle_features as O

REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "results", "idxw1_gcond_scan.json")
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD"]
YEARS = O.YEARS
HORIZONS = O.HORIZONS
THRS = [10, 20, 30, 50]

S = O.shift
MAX = O.rolling_max
MIN = O.rolling_min


def resample(t, o, h, l, c, v, secs):
    """barres de `secs` secondes ; renvoie (idx_bucket_m5, index_m5_vers_bucket_bar)."""
    idx = (t.astype(np.int64) // secs)
    uniq, inv = np.unique(idx, return_inverse=True)
    n = len(uniq)
    Hh = np.full(n, -1e18); Hl = np.full(n, 1e18); Hc = np.zeros(n); Hv = np.zeros(n)
    np.maximum.at(Hh, inv, h); np.minimum.at(Hl, inv, l)
    Hc[inv] = c
    Hv = np.bincount(inv, weights=v, minlength=n)
    Ho = np.zeros(n)
    _, firstpos = np.unique(inv, return_index=True)
    Ho[inv[firstpos]] = o[firstpos]
    Ht = uniq * secs
    return Ho, Hh, Hl, Hc, Hv, Ht, inv


def series_per_tf(o, h, l, c, v, t, tf):
    """Renvoie (dict de series, inv) ; les series sont indexees par barre du TF."""
    if tf == "M5":
        inv = np.arange(len(c))
        tt = t
    else:
        secs = {"M30": 1800, "H1": 3600, "H4": 14400}[tf]
        o, h, l, c, v, tt, inv = resample(t, o, h, l, c, v, secs)
    A = O.atr14(h, l, c)
    D = dict(A=A, o=o, h=h, l=l, c=c, v=v)
    D["amean50"] = O.sma(A, 50)                     # moyenne des 50 dernieres ATR (approx)
    D["volavg20"] = np.full(len(c), np.nan)
    cvol = np.cumsum(np.concatenate(([0.0], v)))
    n = len(c)
    if n > 20:
        D["volavg20"][19:] = (cvol[20:] - cvol[:n - 19]) / 20.0
    D["rsi"] = O.rsi14(c)
    D["adx"], D["did"] = O.adx14(h, l, c)
    D["e20"] = O.ema(c, 20); D["e50"] = O.ema(c, 50); D["e200"] = O.ema(c, 200)
    hi20 = np.full(n, -1e18); lo20 = np.full(n, 1e18)
    hi50 = np.full(n, -1e18); lo50 = np.full(n, 1e18)
    hi21 = MAX(h, 21); lo21 = MIN(l, 21)       # k=2..21 inclus (equivaut a 20 barres excl. courante)
    D["hi_prev20"] = S(MAX(h, 20), 1)
    D["lo_prev20"] = S(MIN(l, 20), 1)
    D["hi_prev50"] = S(MAX(h, 50), 1)
    D["lo_prev50"] = S(MIN(l, 50), 1)
    # range 20 excluant la barre courante (ids 8/9/16-21/44/45)
    D["hi_exc20"] = MAX(S(h, 1), 20) if True else hi21
    D["lo_exc20"] = MIN(S(l, 1), 20)
    D["hi_tot20"] = hi21; D["lo_tot20"] = lo21   # pour pos50/pos20 "inclus"
    D["hi50"] = MAX(h, 50); D["lo50"] = MIN(l, 50)
    D["hi72"] = MAX(h, 72); D["lo72"] = MIN(l, 72)
    # BB/EMA34 (ids 54/55)
    D["e34"] = O.ema(c, 34)
    c2 = O.sma(c * c, 34)
    D["sd34"] = np.sqrt(np.maximum(c2 - O.sma(c, 34) ** 2, 0.0))
    # day pos (id 68/69) : jours calendaires
    day = (tt.astype(np.int64) // 86400)
    dh = np.zeros(n); dl = np.zeros(n)
    st = 0
    for i in range(1, n + 1):
        if i == n or day[i] != day[st]:
            dh[st:i] = np.maximum.accumulate(h[st:i])
            dl[st:i] = np.minimum.accumulate(l[st:i])
            st = i
    D["day_hi"] = dh; D["day_lo"] = dl
    return D, inv


def preds(D, tf):
    """Retourne dict nom -> (masque bool sur les barres du TF, parametre)."""
    c = D["c"]; o = D["o"]; h = D["h"]; l = D["l"]; v = D["v"]
    A = np.maximum(D["A"], 1e-12)
    c1 = S(c, 1); o1 = S(o, 1); h1 = S(h, 1); l1 = S(l, 1)
    c2 = S(c, 2); o2 = S(o, 2); h2 = S(h, 2); l2 = S(l, 2)
    c3 = S(c, 3); h3 = S(h, 3); l3 = S(l, 3); c4 = S(c, 4)
    atr = S(D["A"], 1)
    atr = np.where(np.isfinite(atr) & (atr > 0), atr, np.nan)
    out = {}

    def put(name, m, param=None):
        out[name] = (np.asarray(m, dtype=bool), param)

    for thr in THRS:
        put("id0_t%d" % thr, S(D["A"], 1) / np.maximum(S(D["amean50"], 1), 1e-12) > (1 + thr / 100.0), thr)
        put("id1_t%d" % thr, S(D["A"], 1) / np.maximum(S(D["amean50"], 1), 1e-12) < (1 - thr / 100.0), thr)
        put("id2_t%d" % thr, S(v, 1) / np.maximum(S(D["volavg20"], 1), 1.0) > (1 + thr / 100.0), thr)
        put("id3_t%d" % thr, S(v, 1) / np.maximum(S(D["volavg20"], 1), 1.0) < (1 - thr / 100.0), thr)
        put("id64_t%d" % thr, (h1 - l1) > (1 + thr / 100.0) * atr, thr)
        put("id65_t%d" % thr, (h1 - l1) < (1 - thr / 100.0) * atr, thr)
    put("id4", S(D["rsi"], 1) < 35.0)
    put("id5", S(D["rsi"], 1) > 65.0)
    put("id38", S(D["rsi"], 1) < 30.0)
    put("id39", S(D["rsi"], 1) > 70.0)
    put("id6", S(D["adx"], 1) > 25.0)
    put("id7", S(D["adx"], 1) < 20.0)
    rng20 = np.maximum(D["hi_tot20"] - D["lo_tot20"], 1e-12)
    p20 = (c - D["lo_tot20"]) / rng20
    put("id8", S(p20, 1) < 0.25)
    put("id9", S(p20, 1) > 0.75)
    put("id10", (c1 - S(D["e200"], 1)) / atr < -1.0)
    put("id11", (c1 - S(D["e200"], 1)) / atr > 1.0)
    put("id12", (S(D["e50"], 1) > S(D["e200"], 1)) & (l1 <= S(D["e20"], 1)) & (c1 > S(D["e20"], 1)))
    put("id13", (S(D["e50"], 1) < S(D["e200"], 1)) & (h1 >= S(D["e20"], 1)) & (c1 < S(D["e20"], 1)))
    put("id14", (S(D["e50"], 1) > S(D["e200"], 1)) & (l1 <= S(D["e50"], 1)) & (c1 > S(D["e50"], 1)))
    put("id15", (S(D["e50"], 1) < S(D["e200"], 1)) & (h1 >= S(D["e50"], 1)) & (c1 < S(D["e50"], 1)))
    put("id16", (l1 < D["lo_exc20"]) & (c1 > D["lo_exc20"]))
    put("id17", (h1 > D["hi_exc20"]) & (c1 < D["hi_exc20"]))
    put("id18", (l1 < S(D["lo_exc20"], 0)) & (c1 > D["lo_exc20"]))
    put("id19", (h1 > D["hi_exc20"]) & (c1 < D["hi_exc20"]))
    put("id20", (S(D["e50"], 1) > S(D["e200"], 1)) & ((D["hi_tot20"] - D["lo_tot20"]) >= 2.0 * atr)
        & (c1 >= D["lo_tot20"] + 0.21 * rng20) & (c1 <= D["lo_tot20"] + 0.38 * rng20))
    put("id21", (S(D["e50"], 1) < S(D["e200"], 1)) & ((D["hi_tot20"] - D["lo_tot20"]) >= 2.0 * atr)
        & (c1 >= D["lo_tot20"] + 0.62 * rng20) & (c1 <= D["lo_tot20"] + 0.79 * rng20))
    put("id22", (l1 - h3) > 0.0)
    put("id23", (l3 - h1) > 0.0)
    put("id24", (l1 - h3) > 0.25 * atr)
    put("id25", (l3 - h1) > 0.25 * atr)
    put("id26", (c1 - o1) > 1.5 * atr)
    put("id27", (c1 - o1) < -1.5 * atr)
    put("id28", c1 > D["hi_prev20"])
    put("id29", c1 < D["lo_prev20"])
    put("id30", c1 > D["hi_prev50"])
    put("id31", c1 < D["lo_prev50"])
    put("id32", (h1 - l1 > 0) & ((np.minimum(o1, c1) - l1) >= 0.60 * (h1 - l1)))
    put("id33", (h1 - l1 > 0) & ((h1 - np.maximum(o1, c1)) >= 0.60 * (h1 - l1)))
    put("id34", (c1 > o1) & (c2 < o2) & (c1 >= h2) & (o1 <= c2))
    put("id35", (c1 < o1) & (c2 > o2) & (c1 <= l2) & (o1 >= c2))
    put("id54", (c2 < S(D["e34"], 2) - 2 * S(D["sd34"], 2)) & (c1 > S(D["e34"], 1) - 2 * S(D["sd34"], 1)))
    put("id55", (c2 > S(D["e34"], 2) + 2 * S(D["sd34"], 2)) & (c1 < S(D["e34"], 1) + 2 * S(D["sd34"], 1)))
    put("id66", (c1 - D["lo50"]) / np.maximum(D["hi50"] - D["lo50"], 1e-12) < 0.10)
    put("id67", (c1 - D["lo50"]) / np.maximum(D["hi50"] - D["lo50"], 1e-12) > 0.90)
    put("id68", (c1 - D["day_lo"]) / np.maximum(D["day_hi"] - D["day_lo"], 1e-12) < 0.15)
    put("id69", (c1 - D["day_lo"]) / np.maximum(D["day_hi"] - D["day_lo"], 1e-12) > 0.85)
    put("id70", (c1 - D["lo72"]) / np.maximum(D["hi72"] - D["lo72"], 1e-12) < 0.20)
    put("id71", (c1 - D["lo72"]) / np.maximum(D["hi72"] - D["lo72"], 1e-12) > 0.80)
    put("id40", (c1 > c4) & (c1 > o1))
    put("id41", (c1 < c4) & (c1 < o1))
    put("id44", (h1 >= D["hi_exc20"] - 0.1 * atr) & (c1 < h1 - 0.5 * atr))
    put("id45", (l1 <= D["lo_exc20"] + 0.1 * atr) & (c1 > l1 + 0.5 * atr))
    return out


def main():
    t0 = time.time()
    acc = {}
    base_n = np.zeros((len(HORIZONS), len(YEARS)))
    base_s = np.zeros((len(HORIZONS), len(YEARS)))
    import datetime
    cal = [(datetime.date(y, 1, 1) - datetime.date(1970, 1, 1)).days for y in YEARS]
    cal.append((datetime.date(YEARS[-1] + 1, 1, 1) - datetime.date(1970, 1, 1)).days)
    for si, sym in enumerate(SYMS):
        d = O.load_sym(sym, YEARS)
        t, o, h, l, c, v = d
        # ATR M5 = unite de R
        A5 = O.atr14(h, l, c)
        As = np.maximum(A5, 1e-12)
        fw = np.full((len(HORIZONS), len(c)), np.nan)
        for hi, hz in enumerate(HORIZONS):
            fw[hi][:-hz] = (c[hz:] - c[:-hz]) / As[:-hz]
        days = (t.astype(np.int64) // 86400)
        yidx = np.searchsorted(np.array(cal), days, side="right") - 1
        ok_y = (yidx >= 0) & (yidx < len(YEARS))
        yidx = np.where(ok_y, yidx, 0)
        valid = np.isfinite(c) & (A5 > 1e-5 * c)
        for hi in range(len(HORIZONS)):
            m = valid & np.isfinite(fw[hi]) & ok_y
            base_n[hi] += np.bincount(yidx[m], minlength=len(YEARS))
            base_s[hi] += np.bincount(yidx[m], weights=fw[hi][m], minlength=len(YEARS))
        for tf in ("M5", "M30", "H1", "H4"):
            D, inv = series_per_tf(d[1], d[2], d[3], d[4], d[5], t, tf)
            P = preds(D, tf)
            # remap TF -> M5 : decalage d'une barre TF (derniere barre CLOTUREE)
            remap = np.full(len(D["c"]), -1, dtype=np.int64)
            if tf == "M5":
                remap = np.arange(len(D["c"]))
            else:
                remap = inv
                # decale : la barre M5 dans le bucket j voit la barre TF j-1
                nb = len(D["c"])
                shift_inv = inv - 1
                shift_inv[inv == 0] = -1
                remap = shift_inv
            for name, (mask, param) in P.items():
                if mask.sum() < 50:
                    continue
                # masque M5 = masque TF indexe par remap
                mm = np.where(remap >= 0, mask[np.maximum(remap, 0)], False)
                mm &= valid
                if mm.sum() < 50:
                    continue
                key = (tf, name)
                a = acc.setdefault(key, [np.zeros((len(SYMS), len(HORIZONS), len(YEARS)))
                                         for _ in range(3)])
                ys = yidx[mm]
                for hi in range(len(HORIZONS)):
                    f = fw[hi][mm]
                    ok = np.isfinite(f)
                    if not ok.any():
                        continue
                    a[0][si, hi] += np.bincount(ys[ok], minlength=len(YEARS))
                    a[1][si, hi] += np.bincount(ys[ok], weights=f[ok], minlength=len(YEARS))
                    a[2][si, hi] += np.bincount(ys[ok], weights=f[ok] * f[ok], minlength=len(YEARS))
        print("  %s (%.0fs)" % (sym, time.time() - t0), flush=True)

    BASE = np.where(base_n > 0, base_s / np.maximum(base_n, 1), 0.0)
    print("\nbaseline E[fwdR] LONG par horizon : " +
          " | ".join("h%d %s" % (hz, " ".join("%+.3f" % x for x in BASE[hi]))
                     for hi, hz in enumerate(HORIZONS)))
    rows = []
    for (tf, name), (N_all, S_all, Q_all) in acc.items():
        N = N_all.sum(0); S_ = S_all.sum(0); Q = Q_all.sum(0)
        for hi, hz in enumerate(HORIZONS):
            n = N[hi]
            n_ = n.sum()
            if n_ < 200:
                continue
            s_ = S_[hi].sum(); m = s_ / n_
            var = max(Q[hi].sum() / n_ - m * m, 1e-18)
            se = np.sqrt(var / n_)
            t_adj = m / se / np.sqrt(float(hz))
            yr_n = n
            yr_m = np.where(yr_n > 0, S_[hi] / np.maximum(yr_n, 1), 0.0)
            yu = yr_n >= 50
            ex = yr_m - BASE[hi]
            w = np.where(yu, yr_n, 0.0)
            wt = max(w.sum(), 1.0)
            base_w = float((BASE[hi] * w).sum() / wt)
            excess = float((np.where(yu, ex, 0.0) * w).sum() / wt)
            t_ex = (m - base_w) / se / np.sqrt(float(hz))
            pos = float(((ex > 0) & yu).sum() / max(yu.sum(), 1))
            ps = {}
            for sj, sy in enumerate(SYMS):
                nn = N_all[sj, hi]; ss = S_all[sj, hi]
                if nn.sum() < 50:
                    continue
                mm = ss.sum() / nn.sum()
                vv = max(Q_all[sj, hi].sum() / nn.sum() - mm * mm, 1e-18)
                se2 = np.sqrt(vv / nn.sum())
                bb = float((BASE[hi] * (nn >= 50)).sum() / max((nn >= 50).sum(), 1))
                ps[sy] = [int(nn.sum()), round(float(mm - bb), 4),
                          round(float((mm - bb) / se2 / np.sqrt(float(hz))), 2)]
            rows.append(dict(tf=tf, id=name, hz=hz, n=int(n_), mean=float(m),
                             excess=excess, t_adj=float(t_adj), t_ex_adj=float(t_ex),
                             pos_years=pos, per_year=[round(float(x), 3) for x in ex],
                             per_sym=ps))
    rows.sort(key=lambda r: -abs(r["t_ex_adj"]))
    json.dump(dict(syms=SYMS, years=YEARS, horizons=HORIZONS, baseline=BASE.tolist(),
                   rows=rows), open(OUT, "w"), indent=1)
    print("rows=%d -> %s (%.0fs)" % (len(rows), OUT, time.time() - t0))

    print("\n=== TOP 40 predicats gCond existants (par |t_ex_adj|, LONG, n>=1000) ===")
    print("%-4s %-10s %4s %7s %7s %7s %6s %6s %5s  %s" %
          ("tf", "id", "hz", "n", "meanR", "excess", "t_ex", "t_adj", "pos%", "per-year excess"))
    shown = 0
    for r in rows:
        if r["n"] < 1000:
            continue
        print("%-4s %-10s %4d %7d %7.4f %+7.4f %6.2f %6.2f %5.0f  %s" %
              (r["tf"], r["id"], r["hz"], r["n"], r["mean"], r["excess"], r["t_ex_adj"],
               r["t_adj"], 100 * r["pos_years"],
               " ".join("%+.3f" % x for x in r["per_year"])))
        shown += 1
        if shown >= 40:
            break
    print("\n=== DETAIL PAR SYMBOLE des 20 meilleurs (exc, t_ex, n) ===")
    for r in rows[:20]:
        if r["n"] < 1000:
            continue
        print("%-4s %-9s h=%3d | " % (r["tf"], r["id"], r["hz"]), end="")
        print(" ".join("%s:%+.3f(t=%.1f,n=%d)" % (k[:6], v[1], v[2], v[0])
                       for k, v in r["per_sym"].items()))

    for tf in ("H4", "M30", "M5"):
        print("\n=== TOP 10 par TF=%s (h=48 et h=96, n>=1000) ===" % tf)
        for hz in (48, 96):
            print(" -- h=%d" % hz)
            shown = 0
            for r in rows:
                if r["tf"] != tf or r["hz"] != hz or r["n"] < 1000:
                    continue
                print("    %-10s n=%7d mean=%7.4f exc=%+7.4f t_ex=%6.2f pos=%3.0f  %s" %
                      (r["id"], r["n"], r["mean"], r["excess"], r["t_ex_adj"],
                       100 * r["pos_years"], " ".join("%+.3f" % x for x in r["per_year"])))
                shown += 1
                if shown >= 10:
                    break


if __name__ == "__main__":
    main()
