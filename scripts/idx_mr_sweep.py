#!/usr/bin/env python3
"""idx_mr_sweep — mean-reversion LONG sur les indices (buy the lower band / oversold).

These (user) : les indices sont plus faciles a trader, leger biais long, Keltner/%B : acheter
la bande basse. L'etat funnel n'a que 8 candidats dir=1 avec rev>=54 (ids 54-63 = bande 2sigma
/ Z-score) -> jamais explore.
24 tags : dir=1 (long only), look2=3, look=3, T25 t50, P2.50 Q8.00 TR0 H144
  - 18 rev mean-reversion : 54 56 58 60 62 4 38 8 10 12 14 16 18 20 32 34 45 46 (trend=0)
  - +6 avec trend=1 (filtre EMA200) sur 54 58 60 16 32 46
4 indices : USA500, USATECH, DEUIDXEUR, XAUUSD ; 2019.01.01-2026.09.30.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
POD = sys.argv[1] if len(sys.argv) > 1 else "72"
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"
REVS = [54, 56, 58, 60, 62, 4, 38, 8, 10, 12, 14, 16, 18, 20, 32, 34, 45, 46]
TREND_REVS = [54, 58, 60, 16, 32, 46]
SYMS = ("USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "XAUUSD")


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
    for rv in REVS:
        g = canon(dict(g0, rev=rv, dirn=1, trend=0))
        tags[tag_of(g)] = "mr_r%d" % rv
    for rv in TREND_REVS:
        g = canon(dict(g0, rev=rv, dirn=1, trend=1))
        tags[tag_of(g)] = "mrT_r%d" % rv
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True); return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")
        tags = build(); lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "idx_mr_sweep.json")
        try: prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: prev = {}
        out = {}
        for sym in SYMS:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True); out[sym] = prev[sym]; continue
            try:
                d = {}; n = None; lp = 0
                for att in range(4):
                    per = r.run(sym, lst, [(d1, d2)], tdir="idxmr")
                    d = per.get(0) or {}
                    if d: break
                    n = r.collected(F.INST[POD][0])
                    if n is not None and n > 0: break
                    if n is None and att == 0: break
                    if n == 0: lp += 1
                    if lp >= 2: break
                    time.sleep(20 + 20 * att)
                rows = sorted([(v["R"], v["n"], tags.get(t, "other"), v.get("dd", 0)) for t, v in d.items()], reverse=True)
                print("== %s" % sym, flush=True)
                for R, n, lab, dd in rows[:10]:
                    print("   %-12s R=%7.1f n=%5d dd=%5.1f" % (lab, R, n, dd), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n, dd=round(dd or 0, 2)) for a, n, l, dd in rows]
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
