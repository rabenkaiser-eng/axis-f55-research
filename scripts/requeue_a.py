#!/usr/bin/env python3
"""requeue_a.py POD [THR] — remet en A les REJET_A qui passeraient la nouvelle porte cout
(R>0, R2 > -THR*R, voisins>=70%). Prend le lock, modifie l'etat, relache."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

pod = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.30
lock = "C:/EAFarm/funnel_%s.lock" % pod
for _ in range(1200):
    try: os.mkdir(lock); break
    except FileExistsError: time.sleep(5)
try:
    st = F.load(pod)
    n = 0
    for k, v in st["cands"].items():
        if v.get("stage") != "REJET_A": continue
        m = re.search(r"R=(-?[\d.]+) coutx2=(-?[\d.]+) voisins\+ (\d+)%", v.get("why") or "")
        if not m: continue
        R, cx, pos = float(m.group(1)), float(m.group(2)), int(m.group(3))
        if R > 0 and cx > -thr * R and pos >= F.NEIGH_POS:
            v["stage"] = "A"; v["res"] = {}; v["why"] = ""; v["fail"] = 0; n += 1
    F.save(pod, st)
    print("requeue_a %s thr=%.2f -> %d" % (pod, thr, n), flush=True)
finally:
    try: os.rmdir(lock)
    except OSError: pass
