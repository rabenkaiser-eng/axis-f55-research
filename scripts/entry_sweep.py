#!/usr/bin/env python3
"""Tweak des genes d'ENTREE autour d'une base (sortie fixee au meilleur combo net)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import SPACE55, canon, parse_tag, tag_of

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
    sym = sys.argv[1]
    sl, tp, hold = float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
    g0 = canon(parse_tag(base_tag(sym)))
    g0 = canon(dict(g0, sl=sl, tp=tp, hold=hold))
    mut = {}
    for k in ("look", "look2", "rev", "thr", "thr2", "off", "sess", "dirn"):
        vals = sorted(set(SPACE55[k]))
        if g0[k] not in vals: continue
        i = vals.index(g0[k])
        for q in (i - 2, i - 1, i + 1, i + 2):
            if 0 <= q < len(vals):
                mut[tag_of(canon(dict(g0, **{k: vals[q]})))] = "%s=%s" % (k, vals[q])
    tags = list(mut)
    out = {"base": (None, None)}
    r = F.PodRunner("p2")
    res = r.run(sym, [tag_of(g0)] + tags[:23], [("2012.03.01", "2018.01.01")])
    d = res.get(0) or {}
    rows = []
    for t, v in d.items():
        rows.append((v["R"], v["n"], mut.get(t, "base")))
    for i in range(23, len(tags), 24):
        ch = tags[i:i + 24]
        res = r.run(sym, ch, [("2012.03.01", "2018.01.01")])
        d = res.get(0) or {}
        for t, v in d.items(): rows.append((v["R"], v["n"], mut.get(t, t)))
    rows.sort(reverse=True)
    print("== %s entry sweep (sortie %s/%s/%s)" % (sym, sl, tp, hold))
    for R, n, lab in rows[:15]:
        print("  %-12s R=%7.1f n=%d" % (lab, R, n))
    json.dump([dict(lab=l, R=a, n=n) for a, n, l in rows], open(os.path.join(RES, "entry_sweep_%s.json" % sym), "w"), indent=1)


if __name__ == "__main__":
    main()
