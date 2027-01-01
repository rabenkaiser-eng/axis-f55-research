#!/usr/bin/env python3
"""idx_bt_refine_sweep — raffinement du gagnant idx_breakthrough (ESPIDXEUR L10_X62_R0,
EUSIDXEUR L20_X62_R0) : hold {48,96,144,288} x sess {0,16} x sl {2.0,2.5,3.0} = 24 tags,
2 fenetres (C 2012-2017 + 2019-2026), sur p2 uniquement."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
POD = "p2"
LOCK = "C:/EAFarm/funnel_p2.lock"
SPECS = {"ESPIDXEUR": "F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96",
         "EUSIDXEUR": "F55_L20_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96"}
PERIODS = [("2012.03.01", "2018.01.01"), ("2019.01.01", "2026.09.30")]


def acquire_lock(timeout=14400):
    for _ in range(timeout // 10):
        try: os.mkdir(LOCK); return True
        except FileExistsError: time.sleep(10)
    return False


def release_lock():
    try: os.rmdir(LOCK)
    except OSError: pass


def build(base):
    g0 = canon(parse_tag(base)); tags = {}
    for h in (48, 96, 144, 288):
        for s in (0, 16):
            for sl in (2.0, 2.5, 3.0):
                g = canon(dict(g0, hold=h, sess=s, sl=sl))
                tags[tag_of(g)] = "H%d_S%d_P%.1f" % (h, s, sl)
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock deja pris — abandon", flush=True); return
    try:
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "idx_bt_refine_sweep_%s.json" % POD)
        try: out = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: out = {}
        for sym, base in SPECS.items():
            if sym in out and out[sym]:
                print("== %s (resume, skip)" % sym, flush=True); continue
            tags = build(base); lst = list(tags)
            print("== %s %d tags" % (sym, len(lst)), flush=True)
            per = {}
            for att in range(3):
                per = r.run(sym, lst, PERIODS, tdir="idxrf")
                if any(per.get(k) for k in per): break
                n = r.collected(F.INST[POD][0])
                if n is None or n == 0: time.sleep(20 + 20 * att)
            res = {}
            for k, d in per.items():
                rows = sorted([(v["R"], v["n"], tags.get(t, "other"), v.get("dd", 0), v.get("t", 0)) for t, v in d.items()], reverse=True)
                res[k] = rows[:10]
                print("== %s [per %d]" % (sym, k), flush=True)
                for R, n, lab, dd, tt in rows[:10]:
                    print("   %-14s R=%7.1f n=%5d dd=%5.1f t=%5.2f" % (lab, R, n, dd, tt), flush=True)
            out[sym] = res
            json.dump(out, open(pj, "w"), indent=1)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
