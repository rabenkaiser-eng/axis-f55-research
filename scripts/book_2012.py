#!/usr/bin/env python3
"""Test 2012-2017 : book (DEMO/VEILLE) + meilleurs candidats des symboles rejetes (XAU, indices...)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

RES = F.RES
W = [("2012.03.01", "2018.01.01")]
EXTRA = ["XAUUSD", "USA500IDXUSD", "USATECHIDXUSD", "USSC2000IDXUSD", "FRAIDXEUR", "GBRIDXGBP", "DEUIDXEUR",
         "ESPIDXEUR", "ITAIDXEUR", "JPNIDXJPY", "EUSIDXEUR", "CHEIDXCHF", "HKGIDXHKD", "AUDUSD", "EURUSD", "NZDUSD"]


def pick():
    by = {}
    for pod in ("72", "p2"):
        st = json.load(open(F.path(pod)))
        for c in st["cands"].values():
            a = (c.get("res") or {}).get("A") or {}
            if not a: continue
            if c["stage"] not in ("DEMO", "DEMO_PROV", "VEILLE") and c["sym"] not in EXTRA: continue
            by.setdefault(c["sym"], [])
            if len(by[c["sym"]]) < 3 and c["tag"] not in [t for t, _ in by[c["sym"]]]:
                by[c["sym"]].append((c["tag"], c["stage"]))
    return by


def main():
    by = pick()
    r = F.PodRunner("p2")
    out = json.load(open(os.path.join(RES, "book_2012.json"))) if os.path.exists(os.path.join(RES, "book_2012.json")) else {}
    for sym, tags in by.items():
        if sym in out and out[sym]: continue
        per = r.run(sym, [t for t, _ in tags], W)
        d = per.get(0) or {}
        for t, st in tags:
            x = d.get(t)
            if x: out.setdefault(sym, {})[t] = dict(R=x["R"], n=x["n"], dd=x["dd"], t=x.get("t"), stage=st)
        print("==", sym, {k[:30]: (v["R"], v["n"]) for k, v in (out.get(sym) or {}).items()}, flush=True)
        json.dump(out, open(os.path.join(RES, "book_2012.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
