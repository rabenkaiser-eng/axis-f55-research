#!/usr/bin/env python3
"""thr2 sweep — cadre F55 gagnant x thr2 ∈ {25,40,50,70}, 5 symboles faibles (p2).

Thèse (notes/gene_stats.md §1) : thr2 est le 2e levier le plus fort (lift +28.6 entre
thr2=25 et thr2=50, monotone 40<50<70) mais la masse des candidats est garée au mauvais
endroit (thr2=25, mean 4.75). On sonde le cadre gagnant verbatim (look2=3, X0=ATR-exp,
dir=2, sl=2.50, tp=8.00, hold=144) en ne bougeant QUE thr2.

Contrôle = t25 (status quo). Une seule variable par run (AGENTS.md §5 : R, jamais net_R ;
rank sur R/DD ; n, marchés, t, split par année).

Symboles = gene_stats.md §3 bottom-5 (best-score le plus bas, tous sur p2) :
ESPIDXEUR, EUSIDXEUR, CHEIDXCHF, JPNIDXJPY, BRENTCMDUSD.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
LOCK = "C:/EAFarm/funnel_p2.lock"   # mutex i1503 p2 avec funnel.py step et pattern_ab.py
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"  # cadre gagnant
THR2 = {25: "t25(statusquo)", 40: "t40", 50: "t50(win)", 70: "t70"}
SYMS = ("ESPIDXEUR", "EUSIDXEUR", "CHEIDXCHF", "JPNIDXJPY", "BRENTCMDUSD")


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
    os.environ["FUNNEL_PARALLEL"] = "1"   # i1503 séparée des i1500-1502 de la factory
    if not acquire_lock():
        print("lock %s déjà pris (funnel/pattern_ab en cours ou stale) — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")   # fitness (pas 2012-2018)
        g0 = canon(parse_tag(BASE))
        tags = {}
        for v, lab in THR2.items():
            tags[tag_of(canon(dict(g0, thr2=v)))] = lab
        lst = list(tags)   # 4 tags uniques ; pas de pad : InpIdx 0..3 = 4 passes
        r = F.PodRunner("p2")
        out = {}
        pj = os.path.join(RES, "thr2_sweep.json")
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
                n = None
                long_panne = 0
                for att in range(4):                    # panne intermittente du terminal : rejoue
                    per = r.run(sym, lst, [(d1, d2)], tdir="thr2")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST["p2"][0])
                    if n is not None and n > 0:
                        print("   [%s] aucun trade (collector=%d) — retry inutile" % (sym, n), flush=True)
                        break
                    if n is None and att == 0:          # collector absent des le 1er essai : terminal mort
                        print("   [%s] terminal mort (collector absent) — abandon" % (sym,), flush=True)
                        break
                    if n == 0:
                        long_panne += 1                 # run complet a 0 passe : vraie panne dispatcher/wine
                    if long_panne >= 2:
                        print("   [%s] terminal en panne confirmee (2 runs a 0 passe) — abandon" % (sym,), flush=True)
                        break
                    print("   [%s] parse vide (att %d/4) : %s" % (sym, att + 1,
                          "terminal en panne" if n == 0 else "collector muet"), flush=True)
                    time.sleep(20 + 20 * att)
                rows = sorted([(v["R"], v["n"], tags.get(t, "other")) for t, v in d.items()], reverse=True)
                print("== %s" % sym, flush=True)
                for R, n, lab in rows:
                    print("   %-14s R=%7.1f n=%d" % (lab, R, n), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n) for a, n, l in rows]
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
