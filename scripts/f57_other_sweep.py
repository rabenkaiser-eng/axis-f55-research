#!/usr/bin/env python3
"""f57_other_sweep — F57 sur les AUTRES paires FX (hors book DEMO) : EURUSD, EURGBP, AUDUSD, USDCAD.

Memes 24 tags que f57_sweep (18 genomes DEMO passés en F57 + 6 cadres) mais sur les 4 FX
qui n'ont AUCUN DEMO dans le book. 2019.01.01-2026.09.30.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
import f57_sweep as Z

RES = F.RES
POD = sys.argv[1] if len(sys.argv) > 1 else "p2"
LOCK = "C:/EAFarm/funnel_%s.lock" % POD
SYMS = ("EURUSD", "EURGBP", "AUDUSD", "USDCAD")


def acquire_lock(timeout=14400):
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
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")
        tags = Z.build()
        lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner(POD)
        pj = os.path.join(RES, "f57_other_sweep.json")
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
                    per = r.run(sym, lst, [(d1, d2)], tdir="f57o")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST[POD][0])
                    if n is not None and n > 0:
                        break
                    if n is None and att == 0:
                        print("   [%s] terminal mort — abandon" % sym, flush=True); break
                    if n == 0:
                        long_panne += 1
                    if long_panne >= 2:
                        print("   [%s] panne confirmee — abandon" % sym, flush=True); break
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
