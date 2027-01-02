#!/usr/bin/env python3
"""idx_wlist_sweep.py POD NAME — sweep 2 fenetres (C 2012-17 + 2019-26) de la liste de tags
results/idx_wlist_<NAME>.json sur les 6 symboles indices du pod."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

RES = F.RES
POD = sys.argv[1]; NAME = sys.argv[2].upper()
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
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


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    tags = json.load(open(os.path.join(RES, "idx_wlist_%s.json" % NAME.lower())))
    abbr = {}
    for t in tags:
        g = t.split("_")
        abbr[t] = "%s_%s_%s_%s_%s_%s" % (g[1], g[2], g[4], g[7], g[11] if len(g) > 11 else "?", g[-1])
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True); return
    try:
        print("== %d tags %s" % (len(tags), NAME), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "idx_wlist_%s_%s.json" % (NAME.lower(), POD))
        try: prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: prev = {}
        out = {}
        for sym in SYMS[POD]:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True); out[sym] = prev[sym]; continue
            try:
                per = {}
                for att in range(3):
                    per = r.run(sym, tags, PERIODS, tdir="idxwl" + NAME.lower())
                    per = {k: {t: v for t, v in d.items() if v and t in set(tags)} for k, d in per.items()}  # per = {periode: {tag: stats}}
                    if any(per.get(k) for k in per): break
                    n = r.collected(F.INST[POD][0])
                    if n is None or n == 0: time.sleep(20 + 20 * att)
                per = {k: {t: v for t, v in d.items() if v and t in set(tags)} for k, d in per.items()}  # per = {periode: {tag: stats}}
                res = {}
                for k, d in per.items():
                    rows = sorted([(v["R"], v["n"], abbr.get(t, t), v.get("dd", 0), v.get("t", 0)) for t, v in d.items()], reverse=True)
                    res[k] = rows[:10]
                    print("== %s [per %d]" % (sym, k), flush=True)
                    for R, n, lab, dd, tt in rows[:10]:
                        print("   %-30s R=%8.1f n=%5d dd=%5.1f t=%5.2f" % (lab, R, n, dd, tt), flush=True)
                out[sym] = res
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
