#!/usr/bin/env python3
"""idx_trend2_sweep — creuser le gene TREND sur les indices : hold (duree) x dir x look.

idx_trend_sweep (24 tags, hold fixe 144 = 12h) : trend=1 positif in-sample sur les 4 indices
mais les candidats qui passent A/B meurent en C (2012-2017). Les trades tiennent 12h (H144)
-> on teste la DUREE (hold 48 = 4h et 288 = 24h) et dir {1,2} sur les looks gagnants
{3,11,22,40,42} : 2 dirs x 5 looks x 2 holds = 20 + 4 controles = 24 tags.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
POD = sys.argv[1] if len(sys.argv) > 1 else "72"
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
BASE = "F55_L3_l3_T25_t50_R0_V0_S2_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"
LOOKS = [3, 11, 22, 40, 42]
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
    for d in (1, 2):
        for lk in LOOKS:
            for h in (48, 288):
                g = canon(dict(g0, look=lk, dirn=d, trend=1, hold=h))
                tags[tag_of(g)] = "d%d_L%d_H%d" % (d, lk, h)
    for lk in (22, 42):
        for h in (48, 288):
            g = canon(dict(g0, look=lk, dirn=2, trend=0, hold=h))
            tags[tag_of(g)] = "ctl_d2_L%d_H%d" % (lk, h)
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
        pj = os.path.join(RES, "idx_trend2_sweep.json")
        try: prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: prev = {}
        out = {}
        for sym in SYMS:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True); out[sym] = prev[sym]; continue
            try:
                d = {}; n = None; lp = 0
                for att in range(4):
                    per = r.run(sym, lst, [(d1, d2)], tdir="idxtr2")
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
                    print("   %-14s R=%7.1f n=%5d dd=%5.1f" % (lab, R, n, dd), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n, dd=round(dd or 0, 2)) for a, n, l, dd in rows]
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
