#!/usr/bin/env python3
"""Sweep sl/tp/hold en R NET (parse du funnel), par paquets de <=24 tags."""
import json, os, sys, itertools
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
    for sl, tp, h in itertools.product([1.0, 1.5, 2.0, 2.5, 3.0], [4.0, 5.0, 8.0, 10.0], [48, 96, 144]):
        t = tag_of(canon(dict(g0, sl=sl, tp=tp, hold=h)))
        combos[t] = "%.1f/%.0f/%d" % (sl, tp, h)
    tags = list(combos)
    out = {}
    r = F.PodRunner("p2")
    for i in range(0, len(tags), 24):
        chunk = tags[i:i + 24]
        try:
            per = r.run(sym, chunk + [F.CONTROL], [("2012.03.01", "2018.01.01")])
            d = per.get(0) or {}
            for t in chunk:
                if t in d: out[combos[t]] = (round(d[t]["R"], 1), d[t]["n"])
        except Exception as e:
            print("ERREUR chunk", i, str(e)[-100:], flush=True)
    rows = sorted(out.items(), key=lambda x: -x[1][0])
    print("== %s (net, 2012-2017)" % sym)
    for lab, (R, n) in rows[:15]:
        print("  %-10s R=%7.1f n=%d" % (lab, R, n))
    print("  ...")
    for lab, (R, n) in rows[-3:]:
        print("  %-10s R=%7.1f n=%d" % (lab, R, n))
    json.dump(dict(rows), open(os.path.join(RES, "net_sweep_%s.json" % sym), "w"), indent=1)


if __name__ == "__main__":
    main()
