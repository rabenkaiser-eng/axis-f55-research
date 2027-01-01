#!/usr/bin/env python3
"""W10 - daily-return correlation of indices + C/post-C split of part1 stats."""
import os, json
import numpy as np
import pandas as pd

BASE = r"C:/EAFarm"
J = os.path.join(BASE, "repo_agent", "results", "idxw10_switch.json")
IDX = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "USSC2000IDXUSD",
       "DEUIDXEUR", "FRAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "ITAIDXEUR", "CHEIDXCHF",
       "GBRIDXGBP", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD", "XAUUSD"]


def daily_close(sym):
    ts = []
    cs = []
    dd = os.path.join(BASE, "duka_m5", sym)
    files = []
    if os.path.isdir(dd):
        files += [os.path.join(dd, f) for f in sorted(os.listdir(dd)) if f.endswith(".csv")]
    for sub in ("m5_new", "m5_2018"):
        p = os.path.join(BASE, sub, "bar_%s_M5.csv" % sym)
        if os.path.exists(p):
            files.append(p)
    for p in files:
        df = pd.read_csv(p, usecols=[0, 4], names=["t", "c"], header=0)
        a = df.to_numpy(dtype=np.float64)
        a = a[a[:, 1] > 0]
        if len(a):
            ts.append(a[:, 0]); cs.append(a[:, 1])
    t = np.concatenate(ts); c = np.concatenate(cs)
    o = np.argsort(t, kind="mergesort"); t = t[o]; c = c[o]
    keep = np.ones(len(t), bool); keep[1:] = t[1:] != t[:-1]
    t = t[keep]; c = c[keep]
    day = (t.astype(np.int64) // 86400)
    last = np.concatenate([np.where(np.diff(day) != 0)[0], [len(day) - 1]])
    return pd.Series(c[last], index=day[last] * 86400)


def corr_window(ser, lo, hi, minper=60):
    cols = {}
    for s, x in ser.items():
        x2 = x[(x.index >= lo) & (x.index <= hi)]
        if len(x2) >= 100:
            cols[s] = x2.pct_change().dropna()
    df = pd.DataFrame(cols)
    C = df.corr(min_periods=minper)
    names = list(C.columns)
    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = C.iloc[i, j]
            if np.isfinite(v):
                pairs.append([names[i], names[j], round(float(v), 3)])
    pairs.sort(key=lambda z: z[2])
    avg = {}
    for c in names:
        v = C.loc[c].drop(c).dropna()
        if len(v):
            avg[c] = round(float(v.mean()), 3)
    mat = {c: {k: (None if not np.isfinite(v) else round(float(v), 3)) for k, v in C.loc[c].items()}
           for c in names}
    return avg, mat, pairs, len(df)


def main():
    d = json.load(open(J))
    ser = {}
    for s in IDX:
        try:
            ser[s] = daily_close(s)
        except Exception as e:
            print("skip", s, e)
    C0, C1 = 1330560000, 1514764800
    P0, P1 = 1514764800, 1790812800
    aC, mC, pC, nC = corr_window(ser, C0, C1)
    aP, mP, pP, nP = corr_window(ser, P0, P1)
    aA, mA, pA, nA = corr_window(ser, C0, P1)
    comp = []
    for s in IDX:
        if s in aC and s in aP:
            comp.append(dict(sym=s, avgC=aC[s], avgP=aP[s],
                             avg_all=round(0.5 * (aC[s] + aP[s]), 3)))
    comp.sort(key=lambda x: x["avg_all"])
    d["corr"] = dict(avg_C=aC, avg_postC=aP, avg_all=aA,
                     mat_C=mC, mat_postC=mP, mat_all=mA,
                     low_pairs_C=pC[:30], low_pairs_postC=pP[:30], low_pairs_all=pA[:30],
                     complementary=comp, n_days=dict(C=nC, postC=nP, all=nA))

    # ---- C vs post-C split from per-year H4 stats
    y = d["part1_year_H4"]
    split = {}
    for reg in ("bull", "bear"):
        for g in ("mom_long", "mr_long"):
            for h in ("12", "48", "96", "288"):
                cells = y[reg][g][h]
                out = {}
                for wname, yrs in (("C_2012_2017", range(2012, 2018)), ("postC_2018_2026", range(2018, 2027))):
                    n = 0; s = 0.0
                    for yr in yrs:
                        v = cells.get(str(yr))
                        if v:
                            n += v["n"]; s += v["n"] * v["mean"]
                    out[wname] = dict(n=int(n), mean=round(s / n, 4) if n else None)
                split.setdefault(reg, {}).setdefault(g, {})[h] = out
    d["part1_split_windows_H4"] = split
    json.dump(d, open(J, "w"), indent=1)
    print("complementary (avg corr C / postC):")
    for x in comp:
        print(" ", x)
    print("low pairs postC:", pP[:12])
    print("low pairs all:", pA[:12])
    print("saved patched")


if __name__ == "__main__":
    main()
