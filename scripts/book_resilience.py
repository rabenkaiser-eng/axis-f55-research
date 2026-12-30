#!/usr/bin/env python3
"""Resilience des strats du book : distribution, streaks, DD, par annee, concentration."""
import json, os, sys, collections, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F


def load():
    out = []
    for pod in ("72", "p2"):
        d = json.load(open(F.path(pod)))
        for c in d["cands"].values():
            if c["stage"] in ("DEMO", "DEMO_PROV", "VEILLE"):
                out.append((pod, c))
    return out


def stats(tr):
    r = [x[3] for x in tr]
    n = len(r); mu = sum(r) / n; sd = (sum((q - mu) ** 2 for q in r) / max(1, n - 1)) ** 0.5
    wins = sum(1 for q in r if q > 0) / n
    # streaks
    ls = cs = 0
    for q in r:
        cs = cs + 1 if q < 0 else 0; ls = max(ls, cs)
    # equity DD in R
    eq = pk = dd = 0.0
    for q in r:
        eq += q; pk = max(pk, eq); dd = max(dd, pk - eq)
    # top5 concentration
    rs = sorted(r, reverse=True); top5 = sum(rs[:max(1, n // 20)]) / max(1e-9, sum(rs))
    med = st.median(r)
    return dict(n=n, mean=mu, sd=sd, t=mu / sd * n ** 0.5 if sd > 0 else 0, win=wins, dd=dd,
                rdd=sum(r) / dd if dd > 0 else 0, streak=ls, med=med, top5=top5, worst=min(r), best=max(r))


def main():
    cs = load()
    print("| sym | stage | n | meanR | t | win% | R | DD | R/DD | pire serie | medR | top5%% | pire R |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    allr = []
    for pod, c in sorted(cs, key=lambda x: (x[1]["sym"], x[0])):
        tr = c.get("tr") or []
        if not tr: continue
        s = stats(tr); allr += [x[3] for x in tr]
        print("| %s | %s | %d | %.3f | %.1f | %.0f | %.1f | %.1f | %.1f | %d | %.3f | %.0f | %.2f |" % (
            c["sym"], c["stage"], s["n"], s["mean"], s["t"], 100 * s["win"], sum(x[3] for x in tr), s["dd"], s["rdd"],
            s["streak"], s["med"], 100 * s["top5"], s["worst"]))
    s = stats([(0,0,0,x) for x in allr]) if allr else None
    print('\nPOOL: n=%d mean=%.3f t=%.2f win=%.0f%% DD=%.1f R/DD=%.1f' % (s['n'], s['mean'], s['t'], 100*s['win'], s['dd'], s['rdd']))
    tail=[x for x in allr if x<-2]; print('taille R<-2 : %d (%.1f%%) min %.1f' % (len(tail), 100*len(tail)/len(allr), min(allr)))
    # par annee
    print("\n## Par annee (trades cumules du book)")
    by = collections.defaultdict(list)
    for pod, c in cs:
        for t0, t1, sym, r in (c.get("tr") or []):
            import datetime as dt
            by[dt.date.fromtimestamp(t0).year].append(r)
    for y in sorted(by):
        v = by[y]; mu = sum(v) / len(v)
        print("  %d : n=%4d  R=%7.1f  mean=%.3f" % (y, len(v), sum(v), mu))


if __name__ == "__main__":
    main()
