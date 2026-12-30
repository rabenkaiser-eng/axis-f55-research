#!/usr/bin/env python3
"""Stage E — test multi-paires des candidats DEMO/VEILLE du funnel.

Pour chaque candidat DEMO (ou VEILLE), rejoue le meme tag sur d'autres paires du meme pod
(periode 2018-03-01 -> 2019-01-01, hors fitness) et compte combien sont positives.

  python scripts/multipair.py [N_SYMS]        -> results/multipair.md / multipair.json
Acces : POD_HOST, POD_KEY, PORT_72, PORT_P2 (FUNNEL_PARALLEL=1 conseille si la factory tourne).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

SYMS = {"72": ["USA500IDXUSD","USATECHIDXUSD","EURJPY","USA30IDXUSD","GBPUSD","USDJPY","XAUUSD",
               "DEUIDXEUR","GBRIDXGBP","FRAIDXEUR","USSC2000IDXUSD"],
        "p2": ["EURUSD","XAGUSD","LIGHTCMDUSD","BRENTCMDUSD","COPPERCMDUSD","AUSIDXAUD","ESPIDXEUR",
               "ITAIDXEUR","NLDIDXEUR","EUSIDXEUR","CHEIDXCHF","JPNIDXJPY","HKGIDXHKD","AUDUSD",
               "USDCAD","USDCHF","NZDUSD","EURGBP","GBPJPY","NZDJPY"]}
PERIOD = [("2018.03.01", "2019.01.01")]

def main(n=5):
    os.environ.setdefault("FUNNEL_PARALLEL", "1")
    rp0 = os.path.join(F.RES, "multipair.json")
    out = json.load(open(rp0)) if os.path.exists(rp0) else {}
    for pod in ("72", "p2"):
        st = F.load(pod)
        cands = [c for c in st["cands"].values() if c["stage"] in ("DEMO", "VEILLE")]
        if not cands: continue
        r = F.PodRunner(pod)
        others = [s for s in SYMS[pod]]
        for c in cands:
            if "%s|%s" % (pod, c["tag"]) in out: continue
            targets = [s for s in others if s != c["sym"]][:n]
            res = {}
            for s in targets:
                try:
                    per = r.run(s, [c["tag"], F.CONTROL], PERIOD)
                    m = F.merge(per, c["tag"])
                    res[s] = dict(R=round(m["R"], 1), n=m["n"], t=m["t"]) if m else None
                except Exception as e:
                    res[s] = "ERR " + str(e)[-80:]
            ok = [s for s, v in res.items() if isinstance(v, dict) and v["R"] > 0]
            out["%s|%s" % (pod, c["tag"])] = dict(sym=c["sym"], stage=c["stage"], res=res,
                                                  n_pos=len(ok), n_tested=len(targets))
            print("%s %s %s -> %d/%d positives %s" % (pod, c["sym"], c["tag"][:44], len(ok), len(targets), ok), flush=True)
    rp = os.path.join(F.RES, "multipair.json")
    json.dump(out, open(rp, "w"), indent=1)
    L = ["# Multi-paires (2018) : candidats DEMO/VEILLE", ""]
    for k, v in out.items():
        L.append("- **%s %s** : %d/%d paires positives" % (v["sym"], k.split("|")[1], v["n_pos"], v["n_tested"]))
        for s, x in v["res"].items():
            L.append("  - %s : %s" % (s, x))
    open(os.path.join(F.RES, "multipair.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
