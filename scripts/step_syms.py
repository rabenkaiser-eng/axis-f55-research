#!/usr/bin/env python3
"""step_syms.py POD SYM [SYM...] — lance funnel.step pour chaque symbole (sous le lock)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

def acquire(pod, timeout=14400):
    lock = "C:/EAFarm/funnel_%s.lock" % pod
    for _ in range(timeout // 10):
        try: os.mkdir(lock); return lock
        except FileExistsError: time.sleep(10)
    return None

def main(pod, syms):
    lock = acquire(pod)
    if not lock: print("lock timeout", flush=True); return
    try:
        st = F.load(pod); r = F.PodRunner(pod); other = F.load("p2" if pod == "72" else "72")
        for sym in syms:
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
    main(sys.argv[1], sys.argv[2:])
