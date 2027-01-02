#!/usr/bin/env python3
"""Sweep des trails kind 1/2/3 (1000+k*100+a*10+q) sur la base d'un indice."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES


def base_tag(sym):
    best = (0, None)
    for pod in ("72", "p2"):
        st = json.load(open(F.path(pod)))
        for c in st["cands"].values():
            if c["sym"] != sym: continue
            a = (c.get("res") or {}).get("A") or {}
            rd = (a["R"] / a["dd"]) if a.get("dd") else 0
            if rd > best[0]: best = (rd, c["tag"])
    return best[1]


def main():
    sym = sys.argv[1] if len(sys.argv) > 1 else "XAUUSD"
    g0 = canon(parse_tag(base_tag(sym)))
    combos = {}
    for kind in (1,):
        for a in range(6):
            for q in range(8):
                tr = 1000 + kind * 100 + a * 10 + q
                combos[tag_of(canon(dict(g0, trail=tr)))] = "T%d A%d P%d" % (kind, a, q)
    tags = [tag_of(g0)] + list(combos)
    print("%s base %s + %d trails" % (sym, tag_of(g0), len(combos)), flush=True)
    r = F.PodRunner("p2")
    r.run(sym, tags, [("2012.03.01", "2018.01.01")])
    txt = r.sh("cat /root/mt5/traces_funnel/*.txt 2>/dev/null | grep '^V5TRADE' || true")
    per = {}
    for line in txt.splitlines():
        p = line.split()
        if len(p) < 10: continue
        try: rr = float(p[4]); mfe = float(p[8])
        except Exception: continue
        d = per.setdefault(p[1], [0, 0.0, 0.0]); d[0] += 1; d[1] += rr; d[2] += mfe
    rows = sorted([(v[1], v[2], v[0], combos.get(t, "base")) for t, v in per.items() if v[0] >= 20], reverse=True)
    print("%-12s %8s %8s %5s" % ("trail", "sumR", "sumMFE", "n"))
    for sr, sm, n, lab in rows[:20]:
        print("%-12s %8.1f %8.1f %5d" % (lab, sr, sm, n))
    json.dump([dict(lab=l, R=a, MFE=m, n=n) for a, m, n, l in rows], open(os.path.join(RES, "trail_sweep_%s.json" % sym), "w"), indent=1)


if __name__ == "__main__":
    main()
