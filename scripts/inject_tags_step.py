#!/usr/bin/env python3
"""inject_tags_step.py POD JSONFILE  — injecte {sym: [tags]} puis step (sous le lock)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

def acquire(pod, timeout=14400):
    lock = "C:/EAFarm/funnel_%s.lock" % pod
    for _ in range(timeout // 10):
        try: os.mkdir(lock); return lock
        except FileExistsError: time.sleep(10)
    return None

def main(pod, jf):
    d = json.load(open(jf))
    lock = acquire(pod)
    if not lock: print("lock timeout", flush=True); return
    try:
        st = F.load(pod)
        for sym, tags in d.items():
            for t in tags:
                key = sym + "|" + t
                if key in st["cands"]: continue
                st["cands"][key] = dict(sym=sym, tag=t, tri=F.triplet(t), fit=9.5, stage="A", seen=False, res={},
                                        why="", fail=0, since=time.strftime("%Y-%m-%d %H:%M"))
        F.save(pod, st)
        r = F.PodRunner(pod); other = F.load("p2" if pod == "72" else "72")
        for sym in d:
            print("[%s] step %s %s" % (time.strftime("%H:%M:%S"), pod, sym), flush=True)
            F.step(pod, sym, r, st, other=other)
            F.save(pod, st)
        F.report()
        try:
            import prop; prop.main()
        except Exception as e: print("prop err", e, flush=True)
    finally:
        try: os.rmdir(lock)
        except OSError: pass

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
