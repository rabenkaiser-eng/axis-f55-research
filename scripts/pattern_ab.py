#!/usr/bin/env python3
"""A/B : cadre F55 gagnant + swap du gene M5 (X = InpRev) sur les patterns."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
LOCK = "C:/EAFarm/funnel_p2.lock"   # mutex avec funnel.py step (meme instance i1503 sur p2)
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"  # cadre gagnant X0 (rev=0, TR0), pas X42
PAT = {0: "atr-exp", 17: "turtle17", 19: "turtle19", 23: "fvg23", 25: "fvg25", 43: "choch43",
       35: "engulf35", 33: "pin33", 55: "kelt55", 59: "stochZ59", 57: "stochZ57", 61: "stochZ61"}


def acquire_lock(timeout=600):
    """Attend que le step funnel du pod p2 libere l'instance i1503 (max timeout s)."""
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
    os.environ["FUNNEL_PARALLEL"] = "1"   # i1503 est separee des i1500-1502 de la factory : pas d'attente de round
    if not acquire_lock():
        print("lock %s deja pris (step funnel en cours ou stale) — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("2019.01.01", "2026.09.30")  # fitness, pas 2012-2018 (.hcc)
        g0 = canon(parse_tag(BASE))
        tags = {}
        for v, lab in PAT.items():
            tags[tag_of(canon(dict(g0, rev=v)))] = lab
        tags[tag_of(g0)] = "base(X0)"  # controle = cadre gagnant (rev=0 = ATR expansion)
        lst = list(tags)   # 12 tags uniques (11 patterns + base X0) ; pas de pad : InpIdx 0..12 = 13 passes
        # NB: l'ancien pad `while len(lst) < 24` dupliquait chaque tag (25 passes dont 12 en double)
        # et doublait le temps de run opt (InpIdx=0||0||1||N||Y = un sweep, pas un GA).
        r = F.PodRunner("p2")
        out = {}
        pj = os.path.join(RES, "pattern_ab.json")
        try:
            prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception:
            prev = {}
        for sym in ("USATECHIDXUSD", "USA500IDXUSD", "FRAIDXEUR", "GBRIDXGBP", "ITAIDXEUR"):
            if sym in prev and prev[sym]:          # resume : symbole deja score (non vide) -> on ne le refait pas
                print("== %s (resume, skip)" % sym, flush=True)
                out[sym] = prev[sym]
                continue
            try:
                d = {}
                n = None
                long_panne = 0
                for att in range(4):                    # panne intermittente du terminal (parse vide) : rejoue le symbole
                    per = r.run(sym, lst + [F.CONTROL], [(d1, d2)], tdir="patab")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST["p2"][0])  # 0 => terminal en panne ; >0 => aucun trade ; None => muet
                    if n is not None and n > 0:        # des trades ont ete collectes mais parse vide : pas une panne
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
                    time.sleep(20 + 20 * att)          # backoff croissant : laisse le dispatcher wine/IPC se relancer
                rows = sorted([(v["R"], v["n"], tags.get(t, "other")) for t, v in d.items()], reverse=True)
                print("== %s" % sym, flush=True)
                for R, n, lab in rows[:6]:
                    print("   %-10s R=%7.1f n=%d" % (lab, R, n), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n) for a, n, l in rows]
                json.dump(out, open(os.path.join(RES, "pattern_ab.json"), "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
