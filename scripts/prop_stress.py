#!/usr/bin/env python3
"""Stress du book prop : cout spread x2/x3 + swap par nuit de rollover (21h UTC).
R et R2 (cout x1 / x2) viennent du funnel : sum(cout) = R - R2, donc cout/trade = (R-R2)/n.
  python scripts/prop_stress.py
"""
import json, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prop

RES = prop.RES

def rollovers(t0, t1):
    """nb de 21:00 UTC franchis dans (t0, t1]."""
    d0 = t0 - (t0 % 86400) + 21 * 3600
    if d0 <= t0: d0 += 86400
    n = 0
    while d0 <= t1:
        n += 1; d0 += 86400
    return n

def stressed(cs, mult=1.0, swap=0.0):
    out = []
    for c in cs:
        res = c["res"].get("B") or c["res"].get("C") or {}
        R, R2, n = res.get("R", 0.0), res.get("R2", 0.0), res.get("n", 0)
        if not n: continue
        cpt = max(0.0, (R - R2) / n)              # cout spread x1 par trade (en R)
        tr = []
        for t0, t1, bars, r in c["tr"]:
            s = (mult - 1.0) * cpt + swap * cpt * rollovers(t0, t1)
            tr.append((t0, t1, bars, r - s))
        cc = dict(c); cc["tr"] = tr
        out.append(cc)
    return out

def run(stages, label, **kw):
    R = prop.rules()
    cs = prop.strategies(stages)
    cs = stressed(cs, **kw)
    if not cs: print(label, "aucun candidat"); return
    book, x = prop.build(cs, R)
    s = prop.series(book, R) if book else []
    if not s: print(label, "aucun book viable"); return
    g = x[0]
    mon = [sum(a for a, _ in s[i:i + 21]) * g for i in range(0, len(s) - 20, 21)]
    p10, k10, t10 = prop.simulate(s, 0.10, R)
    m10 = [sum(a for a, _ in s[i:i + 21]) * 0.10 for i in range(0, len(s) - 20, 21)]
    print("%-28s strats %2d/%2d  best risk %.2f%%  P(pass10) %.0f%% P(casse10) %.1f%%  %%/mo(10) %.2f%%  (%.0f%% mois +)" % (
        label, len(book), len(cs), 100 * g, 100 * p10, 100 * k10, sum(m10) / len(m10), 100 * sum(m > 0 for m in m10) / len(m10)))

def main():
    for stages, nm in ((("DEMO", "DEMO_PROV"), "DEMO"), (("DEMO", "DEMO_PROV", "VEILLE"), "DEMO+VEILLE")):
        print("==", nm)
        run(stages, "base (cout x1)")
        run(stages, "cout x2", mult=2.0)
        run(stages, "cout x2 + swap 0.25x/nuit", mult=2.0, swap=0.25)
        run(stages, "cout x2 + swap 0.50x/nuit", mult=2.0, swap=0.50)
        run(stages, "cout x2 + swap 1.00x/nuit", mult=2.0, swap=1.00)
        run(stages, "cout x3 + swap 0.50x/nuit", mult=3.0, swap=0.50)

if __name__ == "__main__":
    main()
