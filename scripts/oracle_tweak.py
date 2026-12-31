#!/usr/bin/env python3
"""Oracle F55 : tweak des genes autour du meilleur candidat d'un indice, score = sum(MFE)."""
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


def mutants(tag):
    g0 = canon(parse_tag(tag)); out = set()
    for k in ("look", "look2", "rev", "thr", "thr2", "sess", "dirn", "off", "sl", "tp", "trail", "hold"):
        vals = sorted(set(SPACE55[k]))
        if g0[k] not in vals: continue
        i = vals.index(g0[k])
        for q in (i - 1, i + 1):
            if 0 <= q < len(vals): out.add(tag_of(canon(dict(g0, **{k: vals[q]}))))
    return sorted(out)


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
    if not b: print("pas de base pour", sym); return
    ms = mutants(b)
    tags = [b] + ms
    print("%s base %s  + %d mutants" % (sym, b, len(ms)), flush=True)
    r = F.PodRunner("p2")
    r.run(sym, tags, [(d1, d2)])
    pt = parse(r)
    rows = []
    for t in tags:
        v = pt.get(t)
        if not v or v[0] < 20: continue
        rows.append((v[2], v[1], v[0], t))
    rows.sort(reverse=True)
    print("%-6s %8s %8s %5s  %s" % ("rank", "sumMFE", "sumR", "n", "tag"))
    for i, (sm, sr, n, t) in enumerate(rows[:15]):
        print("%-6d %8.1f %8.1f %5d  %s" % (i + 1, sm, sr, n, t), flush=True)
    json.dump(rows[:40], open(os.path.join(RES, "oracle_tweak_%s.json" % sym), "w"), indent=1)
    print("base: MFE=%.1f R=%.1f n=%d" % ([x for x in rows if x[3] == b] or [(0,0,0)])[0][:3] if rows else "?")


if __name__ == "__main__":
    main()
