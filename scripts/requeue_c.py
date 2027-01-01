#!/usr/bin/env python3
"""requeue_c.py POD [SYMS...] — remet en C les REJET_C (echec au mur C) apres nettoyage de l'historique
(barres plates ATR=0). Prend le lock, modifie l'etat, relache. SYMS vide = tous."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

pod = sys.argv[1]; syms = set(sys.argv[2:])
lock = "C:/EAFarm/funnel_%s.lock" % pod
for _ in range(1200):
    try: os.mkdir(lock); break
    except FileExistsError: time.sleep(5)
try:
    st = F.load(pod); n = 0
    for k, v in st["cands"].items():
        if v.get("stage") != "REJET_C": continue
        if syms and v["sym"] not in syms: continue
        v["stage"] = "C"; v["why"] = ""; v["fail"] = 0
        v["res"].pop("C", None)
        n += 1
    F.save(pod, st)
    print("requeue_c %s -> %d" % (pod, n), flush=True)
finally:
    try: os.rmdir(lock)
    except OSError: pass
