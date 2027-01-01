#!/usr/bin/env python3
"""idx_trend_inject.py POD [NSYM]

Pour chaque symbole present dans results/idx_trend_sweep.json : prend les 3 meilleurs tags
(labels dX_tY_LZ) du sweep trend et les injecte en stage A du funnel_state_<POD>, puis
lance funnel.step (sous le lock du pod).
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
import idx_trend_sweep as Z

RES = F.RES


def acquire(pod, timeout=3600):
    lock = "C:/EAFarm/funnel_%s.lock" % pod
    for _ in range(timeout // 10):
        try: os.mkdir(lock); return lock
        except FileExistsError: time.sleep(10)
    return None


def main(pod):
    pj = os.path.join(RES, "idx_trend_sweep.json")
    d = json.load(open(pj))
    lab2tag = {v: k for k, v in Z.build().items()}
    lock = acquire(pod)
    if not lock:
        print("lock timeout", flush=True); return
    try:
        st = F.load(pod)
        syms = []
        for sym, rows in d.items():
            for row in rows[:3]:
                t = lab2tag.get(row["lab"])
                if not t: continue
                key = sym + "|" + t
                if key in st["cands"]: continue
                st["cands"][key] = dict(sym=sym, tag=t, tri=F.triplet(t), fit=9.5, stage="A", seen=False, res={},
                                        why="", fail=0, since=time.strftime("%Y-%m-%d %H:%M"))
            if sym not in syms: syms.append(sym)
        F.save(pod, st)
        r = F.PodRunner(pod)
        other = F.load("p2" if pod == "72" else "72")
        for sym in syms:
            print("[%s] step %s %s" % (time.strftime("%H:%M:%S"), pod, sym), flush=True)
            F.step(pod, sym, r, st, other=other)
            F.save(pod, st)
        F.report()
    finally:
        try: os.rmdir(lock)
        except OSError: pass


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "72")
