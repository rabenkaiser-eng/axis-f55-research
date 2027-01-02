#!/usr/bin/env python3
"""idx_batch_sweep.py POD BATCH(A|B|C) — sweep 2 fenetres (C 2012-17 + 2019-26) d'un batch
de 24 tags idxw3 sur les 6 symboles indices du pod. Usage: python scripts/idx_batch_sweep.py 72 A"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
import idxw3_batches as W3

RES = F.RES
POD = sys.argv[1]; BATCH = sys.argv[2].upper()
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
    tags = {"A": W3.batch_a, "B": W3.batch_b, "C": W3.batch_c}[BATCH]()
    short = {}
    for i, t in enumerate(tags):
        g = t.split("_")
        short[t] = "%s_%s_%s" % (g[0], g[1], g[4])   # Ffam_Llook_Rtrend (ou L/D)
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True); return
    try:
        lst = list(tags)
        print("== %d tags %s" % (len(lst), BATCH), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "idx_batch_%s_%s.json" % (BATCH, POD))
        try: prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception: prev = {}
        out = {}
        for sym in SYMS[POD]:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True); out[sym] = prev[sym]; continue
            try:
                per = {}
                for att in range(3):
                    per = r.run(sym, lst, PERIODS, tdir="idxw3" + BATCH.lower())
                    per = {k: {t: v for t, v in d.items() if v and t in set(lst)} for k, d in per.items()}  # per = {periode: {tag: stats}}
                    if any(per.get(k) for k in per): break
                    n = r.collected(F.INST[POD][0])
                    if n is None or n == 0: time.sleep(20 + 20 * att)
                per = {k: {t: v for t, v in d.items() if v and t in set(lst)} for k, d in per.items()}  # per = {periode: {tag: stats}}
                res = {}
                for k, d in per.items():
                    rows = sorted([(v["R"], v["n"], short.get(t, t), v.get("dd", 0), v.get("t", 0)) for t, v in d.items()], reverse=True)
                    res[k] = rows[:8]
                    print("== %s [per %d]" % (sym, k), flush=True)
                    for R, n, lab, dd, tt in rows[:8]:
                        print("   %-22s R=%8.1f n=%5d dd=%5.1f t=%5.2f" % (lab, R, n, dd, tt), flush=True)
                out[sym] = res
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
