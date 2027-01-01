#!/usr/bin/env python3
"""idx_f56_sweep — F56 (tl/ts directionnels apparies + biais HTF) sur indices, dir=0 (both).
Proposition #2 de notes/idx_breakthrough.md : seule famille capable de prendre les 2 sens
selon le regime. 24 tags = look {0..5} (paires 54/55, 56/57, 60/61, 62/63, 58/59, 56|54)
x trend {0,2,3,4} (0=aucun, 2=EMA200 H4, 3=EMA200 M30, 4=EMA50>EMA200 H4).
2 fenetres : C 2012-2017 + 2019-2026.  Usage : python scripts/idx_f56_sweep.py 72|p2
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
POD = sys.argv[1] if len(sys.argv) > 1 else "72"
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
SYMS = {"72": ("USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD", "GBRIDXGBP"),
        "p2": ("USA30IDXUSD", "ESPIDXEUR", "EUSIDXEUR", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD")}
PERIODS = [("2012.03.01", "2018.01.01"), ("2019.01.01", "2026.09.30")]
LOOKS, TRENDS = (0, 1, 2, 3, 4, 5), (0, 2, 3, 4)


def acquire_lock(timeout=14400):
    for _ in range(timeout // 10):
        try: os.mkdir(LOCK); return True
        except FileExistsError: time.sleep(10)
    return False


def release_lock():
    try: os.rmdir(LOCK)
    except OSError: pass


def build():
    tags = {}
    for tr in TRENDS:
        for lk in LOOKS:
            t = "F56_L%d_l10_T25_t25_R%d_V0_S0_D0_A14_O0.50_X0_P2.50_Q8.00_TR0_H96" % (lk, tr)
            g = parse_tag(t); t = tag_of(canon(g))
            tags[t] = "L%d_R%d" % (lk, tr)
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True); return
    try:
        tags = build(); lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "idx_f56_sweep_%s.json" % POD)
        try: prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: prev = {}
        out = {}
        for sym in SYMS[POD]:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True); out[sym] = prev[sym]; continue
            try:
                per = {}
                for att in range(3):
                    per = r.run(sym, lst, PERIODS, tdir="idx56")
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
