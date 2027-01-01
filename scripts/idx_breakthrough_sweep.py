#!/usr/bin/env python3
"""idx_breakthrough_sweep — proposition #1 de notes/idx_breakthrough.md.

F55 mean-reversion LONG + porte de regime H4 : look {10,14,20} x rev {54,56,60,62} x trend {0,1}
= 24 tags. Deux fenetres dans le meme run : C (2012-2017) et SEL+B (2019-2026).
Usage : python scripts/idx_breakthrough_sweep.py 72|p2
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
POD = sys.argv[1] if len(sys.argv) > 1 else "72"
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
BASE = "F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X54_P2.50_Q8.00_TR0_H96"
LOOKS, REVS, TRENDS = (10, 14, 20), (54, 56, 60, 62), (0, 1)
SYMS = {"72": ("USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD", "GBRIDXGBP"),
        "p2": ("USA30IDXUSD", "ESPIDXEUR", "EUSIDXEUR", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD")}
PERIODS = [("2012.03.01", "2018.01.01"), ("2019.01.01", "2026.09.30")]


def acquire_lock(timeout=14400):
    for _ in range(timeout // 10):
        try: os.mkdir(LOCK); return True
        except FileExistsError: time.sleep(10)
    return False


def release_lock():
    try: os.rmdir(LOCK)
    except OSError: pass


def build():
    g0 = canon(parse_tag(BASE))
    tags = {}
    for tr in TRENDS:
        for lk in LOOKS:
            for rv in REVS:
                g = canon(dict(g0, look=lk, rev=rv, trend=tr))
                tags[tag_of(g)] = "L%d_X%d_R%d" % (lk, rv, tr)
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True); return
    try:
        tags = build(); lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "idx_breakthrough_sweep_%s.json" % POD)
        try: prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: prev = {}
        out = {}
        for sym in SYMS[POD]:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True); out[sym] = prev[sym]; continue
            try:
                per = {}
                for att in range(3):
                    per = r.run(sym, lst, PERIODS, tdir="idxbt")
                    if any(per.get(k) for k in per): break
                    n = r.collected(F.INST[POD][0])
                    if n is None or n == 0:
                        time.sleep(20 + 20 * att)
                res = {}
                for k, d in per.items():
                    rows = sorted([(v["R"], v["n"], tags.get(t, "other"), v.get("dd", 0), v.get("t", 0)) for t, v in d.items()], reverse=True)
                    res[k] = rows[:8]
                    print("== %s [per %d]" % (sym, k), flush=True)
                    for R, n, lab, dd, tt in rows[:8]:
                        print("   %-14s R=%7.1f n=%5d dd=%5.1f t=%5.2f" % (lab, R, n, dd, tt), flush=True)
                out[sym] = res
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
