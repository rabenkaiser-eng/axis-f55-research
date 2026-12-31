#!/usr/bin/env python3
"""Sweep des genes de SORTIE (sl, tp, hold, trail) autour de la base -> R + MFE."""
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


def variants(tag):
    g0 = canon(parse_tag(tag)); out = {}
    for k, vals in (("sl", [1.0, 1.5, 2.0, 2.5, 3.0]), ("tp", [4.0, 5.0, 8.0, 10.0]),
                    ("hold", [48, 96, 144, 288]), ("trail", [0, 1302, 1326, 1303, 2631, 2057, 1000])):
        for v in vals:
            if v == g0[k]: continue
            out[tag_of(canon(dict(g0, **{k: v})))] = "%s=%s" % (k, v)
    return out


def parse(r):
    txt = r.sh("cat /root/mt5/traces_funnel/*.txt 2>/dev/null | grep '^V5TRADE' || true")
    per = {}
    for line in txt.splitlines():
        p = line.split()
        if len(p) < 10: continue
        try: rr = float(p[4]); mfe = float(p[8])
        except Exception: continue
        d = per.setdefault(p[1], [0, 0.0, 0.0]); d[0] += 1; d[1] += rr; d[2] += mfe
    return per


def main():
    sym = sys.argv[1] if len(sys.argv) > 1 else "XAUUSD"
    d1 = sys.argv[2] if len(sys.argv) > 2 else "2012.03.01"
    d2 = sys.argv[3] if len(sys.argv) > 3 else "2018.01.01"
    b = base_tag(sym)
    vs = variants(b)
    tags = [b] + list(vs)
    print("%s  base %s" % (sym, b), flush=True)
    r = F.PodRunner("p2")
    r.run(sym, tags, [(d1, d2)])
    pt = parse(r)
    rows = []
    for t in tags:
        v = pt.get(t)
        if not v or v[0] < 20: continue
        rows.append((v[1], v[2], v[0], vs.get(t, "base")))
    rows.sort(reverse=True)
    print("%-14s %8s %8s %5s" % ("variant", "sumR", "sumMFE", "n"))
    for sr, sm, n, lab in rows:
        print("%-14s %8.1f %8.1f %5d" % (lab, sr, sm, n))
    json.dump([dict(lab=l, R=r_, MFE=m, n=n) for r_, m, n, l in rows],
              open(os.path.join(RES, "exit_test_%s.json" % sym), "w"), indent=1)


if __name__ == "__main__":
    main()
