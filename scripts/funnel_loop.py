#!/usr/bin/env python3
"""Boucle de stepping du funnel (un process par pod) : prend le symbole qui a le plus de
candidats en A/B, step sous le lock, sauvegarde, recommence. Remplace les one-shots
funnel_batch (qui mouraient apres un crash scp)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from collections import Counter


def main(pod):
    lock = "C:/EAFarm/funnel_%s.lock" % pod
    r = F.PodRunner(pod)
    while True:
        try:
            st = F.load(pod)
            other = F.load("p2" if pod == "72" else "72")
            cc = Counter(v["sym"] for v in st["cands"].values() if v.get("stage") == "C")
            c = Counter(v["sym"] for v in st["cands"].values() if v.get("stage") in ("A", "B"))
            pool = cc if cc else c          # priorite : les candidats a re-tester en C (data nettoyee)
            if not pool:
                time.sleep(60); continue
            sym = pool.most_common(1)[0][0]; c = pool
            got = False
            for _ in range(1200):
                try: os.mkdir(lock); got = True; break
                except FileExistsError: time.sleep(5)
            if not got: continue
            try:
                print("[%s] loop step %s %s (A+B=%d)" % (time.strftime("%H:%M:%S"), pod, sym, c[sym]), flush=True)
                F.step(pod, sym, r, st, other=other)
                F.save(pod, st)
            finally:
                try: os.rmdir(lock)
                except OSError: pass
                time.sleep(30)   # yield : laisse les sweeps/injecteurs en attente prendre le lock
        except Exception as e:
            print("[%s] loop err %s" % (time.strftime("%H:%M:%S"), str(e)[-200:]), flush=True)
            time.sleep(30)


if __name__ == "__main__":
    main(sys.argv[1])
