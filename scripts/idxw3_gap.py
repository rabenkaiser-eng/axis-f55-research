#!/usr/bin/env python3
"""idxw3_gap — taille des gaps d'ouverture vs ATR(M5,14) sur les indices, fenetre C (2013-2017).

But : quantifier le risque de gap qui rend le SL a InpSLMult*ATR(M5) non borne en R
(StepVirtuals : si l'open du lendemain est sous le SL, rr=(open-entry)/sl).
Lecture seule de C:/EAFarm/duka_m5/<SYM>/<year>.csv. numpy pur, pas de pandas.
"""
import os, sys
import numpy as np

BASE = "C:/EAFarm/duka_m5"
SYMS = ("USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD", "GBRIDXGBP",
        "USA30IDXUSD", "ESPIDXEUR", "EUSIDXEUR", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD")


def load(sym):
    rows = []
    d = os.path.join(BASE, sym)
    if not os.path.isdir(d):
        return None
    for f in sorted(os.listdir(d)):
        if not f.endswith(".csv"):
            continue
        p = os.path.join(d, f)
        try:
            a = np.loadtxt(p, delimiter=",", skiprows=1)
        except Exception:
            continue
        if a.ndim != 2 or a.shape[0] < 100:
            continue
        rows.append(a)
    if not rows:
        return None
    a = np.vstack(rows)
    return a


def atr14(h, l, c):
    pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    # moyenne mobile simple 14 (approximation de iATR; l'ATR Wilder est du meme ordre)
    k = 14
    cs = np.cumsum(np.insert(tr, 0, 0.0))
    out = np.full_like(tr, np.nan)
    out[k - 1:] = (cs[k:] - cs[:-k]) / k
    return out


def main():
    print("gap = open[i] - close[i-1] ; ATR = ATR14(M5) simple ; gapA = |gap|/ATR")
    print("%-14s %8s %7s %7s %7s %7s %7s %8s %9s %8s" % (
        "sym", "bars", "p50", "p90", "p99", "p99.9", "max", "n>2.5a", "n>10a", "meanR>2.5"))
    for sym in SYMS:
        a = load(sym)
        if a is None:
            print("%-14s  (pas de csv)" % sym); continue
        a = a[np.argsort(a[:, 0])]
        o, h, l, c = a[:, 1], a[:, 2], a[:, 3], a[:, 4]
        atr = atr14(h, l, c)
        gap = np.zeros_like(c); gap[1:] = o[1:] - c[:-1]
        m = (~np.isnan(atr)) & (atr > 0) & (np.arange(len(c)) > 0)
        ga = np.abs(gap[m]) / atr[m]
        n = int(m.sum())
        q = np.percentile(ga, [50, 90, 99, 99.9])
        n25 = int((ga > 2.5).sum()); n10 = int((ga > 10).sum())
        # perte moyenne en R d'un trade long dont le SL=2.5*ATR est saute au gap
        big = ga[ga > 2.5]
        meanR = float((big / 2.5).mean()) if len(big) else 0.0
        print("%-14s %8d %7.2f %7.2f %7.2f %7.2f %7.1f %8d %9d %8.2f" % (
            sym, n, q[0], q[1], q[2], q[3], ga.max(), n25, n10, meanR))
        # concentration horaire des gros gaps
        if n25:
            hrs = ((a[m, 0].astype(np.int64) // 3600) % 24)[ga > 2.5]
            u, cnt = np.unique(hrs, return_counts=True)
            top = sorted(zip(cnt.tolist(), u.tolist()), reverse=True)[:4]
            print("      heures des gaps>2.5ATR : %s" % ", ".join("%02dh:%d" % (hh, cc) for cc, hh in top))


if __name__ == "__main__":
    main()
