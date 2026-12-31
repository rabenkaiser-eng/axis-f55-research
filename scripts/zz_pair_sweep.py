#!/usr/bin/env python3
"""zz_pair_sweep — F55 x analyse zigzag/features (PATTERNS_WORK2) sur les symboles faibles.

Thesis (PATTERNS_WORK2.md, feature_oracle_map2) :
  - le 1er facteur commun = regime H4 volHi (ATR H4 > ~1.3x sa moyenne)        -> look=0, thr=30
  - M30 top : atr_ratio@HI (ATR-exp) ou vol_ratio@HI (spike volume)            -> look2=0(thr2 30) | look2=2(thr2 50)
  - M5 top events : turtle soup 16/18/19, fvg 22/23, disp 26/27, breakdown 29/31,
    pin 32/33, pos48@LO 8 -> rev = 0 + ces ids.
Variant de cadre : look=0 (h4 volHi) la ou le cadre gagnant 2019-2021 utilisait look=3 (volLo H4).

Single sweep: 2 blocs look2 x 12 valeurs de rev = 24 tags ; pleine periode 2019.01.01-2026.09.30.
Score sur R (jamais net_R), rank R/dd ; n, t, split par annee.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
LOCK = "C:/EAFarm/funnel_p2.lock"   # mutex i1503 p2 avec funnel.py step / pattern_ab / frame_holdout_fx
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"  # cadre gagnant (reference)
REV = [0, 8, 16, 18, 19, 22, 23, 26, 27, 29, 31, 32]                        # 0 = ATR-exp M5, 8 = pos48@LO, etc.
BLOCKS = [(0, 30, "a"), (2, 50, "v")]                                       # (look2, thr2, label)
SYMS = ("ESPIDXEUR", "GBRIDXGBP", "FRAIDXEUR", "HKGIDXHKD",
        "USA500IDXUSD", "USATECHIDXUSD", "EURUSD", "ITAIDXEUR")             # 8 symboles les plus faibles (next_tests.md §3)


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
    for l2, t2, lab in BLOCKS:
        for rv in REV:
            g = canon(dict(g0, look=0, thr=30, look2=l2, thr2=t2, rev=rv))
            tags[tag_of(g)] = "%s_L2%d_r%d" % (lab, l2, rv)
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")   # fitness, pas 2012-2018 (.hcc)
        tags = build()
        lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner("p2")
        pj = os.path.join(RES, "zz_pair_sweep.json")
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
                d = {}
                n = None
                long_panne = 0
                for att in range(4):
                    per = r.run(sym, lst, [(d1, d2)], tdir="zzpair")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST["p2"][0])
                    if n is not None and n > 0:
                        print("   [%s] aucun trade (collector=%d) — retry inutile" % (sym, n), flush=True)
                        break
                    if n is None and att == 0:
                        print("   [%s] terminal mort (collector absent) — abandon" % sym, flush=True)
                        break
                    if n == 0:
                        long_panne += 1
                    if long_panne >= 2:
                        print("   [%s] terminal en panne confirmee (2 runs a 0 passe) — abandon" % sym, flush=True)
                        break
                    print("   [%s] parse vide (att %d/4) : %s" % (sym, att + 1,
                          "terminal en panne" if n == 0 else "collector muet"), flush=True)
                    time.sleep(20 + 20 * att)
                rows = sorted([(v["R"], v["n"], tags.get(t, "other"), v.get("dd", 0)) for t, v in d.items()], reverse=True)
                print("== %s" % sym, flush=True)
                for R, n, lab, dd in rows[:8]:
                    print("   %-12s R=%7.1f n=%5d dd=%5.1f" % (lab, R, n, dd), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n, dd=round(dd or 0, 2)) for a, n, l, dd in rows]
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
