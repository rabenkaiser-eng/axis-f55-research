#!/usr/bin/env python3
"""Holdout FX du cadre gagnant X0 — suite du verdict pattern_ab_verdict.md.

Le cadre F55 gagnant (L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144)
est un gagnant in-sample (res.A = 2019-2021) qui perd out-of-sample sur les 5 indices
faibles-C (pattern_ab_verdict.md). Le book DEMO reel est FX. Question : le cadre tient-il
sur les symboles FX du book, en periode pleine 2019.01.01-2026.09.30 ?

Une seule variable : aucun swap de gene. On rejoue le cadre verbatim (X0=ATR-exp, dir=2 short)
sur les 6 symboles FX du book p2. Score sur R (jamais net_R), rank sur R/dd.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
LOCK = "C:/EAFarm/funnel_p2.lock"   # mutex i1503 p2 avec funnel.py step / thr2_sweep / pattern_ab
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"  # cadre gagnant
SYMS = ("GBPJPY", "NZDJPY", "NZDUSD", "USDCHF", "USDCAD", "AUSIDXAUD")   # FX du book p2


def acquire_lock(timeout=600):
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


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"   # i1503 separee des i1500-1502 de la factory
    if not acquire_lock():
        print("lock %s deja pris (funnel/thr2_sweep en cours ou stale) — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")   # periode pleine (out-of-sample vs res.A 2019-2021)
        g0 = canon(parse_tag(BASE))
        tag = tag_of(g0)
        r = F.PodRunner("p2")
        out = {}
        pj = os.path.join(RES, "frame_holdout_fx.json")
        try:
            prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception:
            prev = {}
        for sym in SYMS:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True)
                out[sym] = prev[sym]
                continue
            try:
                d = {}
                for att in range(4):                    # panne intermittente du terminal : rejoue
                    per = r.run(sym, [tag, F.CONTROL], [(d1, d2)], tdir="fxhold")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST["p2"][0])
                    if n is not None and n > 0:
                        print("   [%s] aucun trade (collector=%d) — retry inutile" % (sym, n), flush=True)
                        break
                    print("   [%s] parse vide (att %d/4) : %s" % (sym, att + 1,
                          "terminal en panne" if n == 0 else "collector muet"), flush=True)
                    time.sleep(20 + 20 * att)
                v = d.get(tag) or {}
                print("== %s  R=%7.1f n=%d dd=%.2f" % (sym, v.get("R", 0), v.get("n", 0), v.get("dd", 0)), flush=True)
                out[sym] = dict(R=round(v.get("R", 0), 1), n=v.get("n", 0),
                                dd=round(v.get("dd", 0), 2), t=round(v.get("t", 0), 3))
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
