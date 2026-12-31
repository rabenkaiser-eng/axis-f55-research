#!/usr/bin/env python3
"""Oracle F55 : entrees F55, sortie parfaite au MFE. Compare R reel vs R@MFE.
  python scripts/f55_oracle_idx.py [d1 d2]
"""
import json, os, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

RES = F.RES
IDX = ["USA500IDXUSD", "USATECHIDXUSD", "USSC2000IDXUSD", "DEUIDXEUR", "GBRIDXGBP", "FRAIDXEUR",
       "USA30IDXUSD", "HKGIDXHKD", "ITAIDXEUR", "JPNIDXJPY", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
       "AUSIDXAUD", "XAUUSD"]


def best_tags():
    out = {}
    for pod in ("72", "p2"):
        st = json.load(open(F.path(pod)))
        for c in st["cands"].values():
            if c["sym"] not in IDX: continue
            a = (c.get("res") or {}).get("A") or {}
            if not a:
                continue
            rd = a["R"] / a["dd"] if a.get("dd") else 0
            if c["sym"] not in out or rd > out[c["sym"]][0]:
                out[c["sym"]] = (rd, c["tag"])
    return {k: v[1] for k, v in out.items()}


def parse_traces(r):
    txt = r.sh("cat /root/mt5/traces_funnel/*.txt 2>/dev/null | grep '^V5TRADE' | head -400000")
    per = {}
    for line in txt.splitlines():
        p = line.split()
        if len(p) < 9: continue
        tag = p[1]
        try:
            rr = float(p[4]); mfe = float(p[8]); mae = float(p[9])
        except Exception:
            continue
        d = per.setdefault(tag, [0, 0.0, 0.0, 0.0])
        d[0] += 1; d[1] += rr; d[2] += mfe; d[3] += mae
    return per


def main():
    d1 = sys.argv[1] if len(sys.argv) > 1 else "2012.03.01"
    d2 = sys.argv[2] if len(sys.argv) > 2 else "2018.01.01"
    tags = best_tags()
    r = F.PodRunner("p2")
    out = {}
    for sym, tag in tags.items():
        try:
            per = r.run(sym, [tag, F.CONTROL], [(d1, d2)])
            pt = parse_traces(r)
            v = pt.get(tag)
            if not v:
                print("%-14s  trace vide" % sym, flush=True); continue
            n, sr, smfe, mae = v
            out[sym] = dict(tag=tag, n=n, R=round(sr, 1), R_mfe=round(smfe, 1), mae=round(mae, 1))
            print("%-14s n=%4d  R=%7.1f  R@MFE=%8.1f  x%.1f  (R/trade %.2f vs MFE/trade %.2f)" % (
                sym, n, sr, smfe, (smfe / sr) if sr > 0 else 0, sr / n, smfe / n), flush=True)
            json.dump(out, open(os.path.join(RES, "f55_oracle_idx.json"), "w"), indent=1)
        except Exception as e:
            print("%-14s ERREUR %s" % (sym, str(e)[-120:]), flush=True)


if __name__ == "__main__":
    main()
