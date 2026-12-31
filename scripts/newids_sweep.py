#!/usr/bin/env python3
"""newids_sweep — nouvelles conditions gCond 64..71 (issues de PATTERNS_WORK2) dans F55.

Nouveaux ids (template AXIS_V5_OPT_TEMPLATE.mq5) :
  64 rng_atr high : (high-low) > (1+thr/100)*ATR     (feature #1 de l'analyse : lift 3.44)
  65 rng_atr low
  66/67 pos50 low/high (position dans le range 50 barres : <10% / >90%)
  68/69 day_pos low/high (<15% / >85% du range du jour)
  70/71 box 6h pos low/high (<20% / >80% de la boite 6h)

Batch 24 tags = 8 rev + 8 look + 8 look2 (cadre gagnant L3_l3_T25_t50 X0 P2.50 Q8 TR0 H144).
Symboles = FX du book (USDCHF, GBPJPY, USDJPY, NZDUSD) ; 2019.01.01-2026.09.30.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
POD = sys.argv[1] if len(sys.argv) > 1 else "p2"
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"
NEW = [64, 65, 66, 67, 68, 69, 70, 71]
SYMS = ("USDCHF", "GBPJPY", "USDJPY", "NZDUSD")


def acquire_lock(timeout=1800):
    for _ in range(timeout // 10):
        try:
            os.mkdir(LOCK)
            return True
        except FileExistsError:
            time.sleep(10)
    return False


def release_lock():
    try:
        os.rmdir(LOCK)
    except OSError:
        pass


def build():
    g0 = canon(parse_tag(BASE))
    tags = {}
    for i in NEW:
        tags[tag_of(canon(dict(g0, rev=i)))] = "rev%d" % i
        tags[tag_of(canon(dict(g0, look=i)))] = "look%d" % i
        tags[tag_of(canon(dict(g0, look2=i)))] = "l2_%d" % i
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")
        tags = build()
        lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "newids_sweep_%s.json" % POD)
        try:
            prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception:
            prev = {}
        out = {}
        for sym in SYMS:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True)
                out[sym] = prev[sym]
                continue
            try:
                d = {}; n = None; long_panne = 0
                for att in range(4):
                    per = r.run(sym, lst, [(d1, d2)], tdir="newids")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST[POD][0])
                    if n is not None and n > 0:
                        print("   [%s] aucun trade (collector=%d) — retry inutile" % (sym, n), flush=True)
                        break
                    if n is None and att == 0:
                        print("   [%s] terminal mort (collector absent) — abandon" % sym, flush=True)
                        break
                    if n == 0:
                        long_panne += 1
                    if long_panne >= 2:
                        print("   [%s] terminal en panne confirmee — abandon" % sym, flush=True)
                        break
                    print("   [%s] parse vide (att %d/4) : %s" % (sym, att + 1,
                          "terminal en panne" if n == 0 else "collector muet"), flush=True)
                    time.sleep(20 + 20 * att)
                rows = sorted([(v["R"], v["n"], tags.get(t, "other"), v.get("dd", 0)) for t, v in d.items()], reverse=True)
                print("== %s" % sym, flush=True)
                for R, n, lab, dd in rows[:8]:
                    print("   %-14s R=%7.1f n=%5d dd=%5.1f" % (lab, R, n, dd), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n, dd=round(dd or 0, 2)) for a, n, l, dd in rows]
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
