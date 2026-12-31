#!/usr/bin/env python3
"""funnel_inject_step.py POD SYM [SYM...]

Injecte les candidats F57 (top 4) + newids (rev 64/65/67/69/71) dans funnel_state_<POD>
PUIS lance funnel.step pour chaque symbole — le tout SOUS le lock (mkdir) du pod.
Evite la course load/save : un step en cours ecrase une injection faite entre son load et son save.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, canon_tag, tag_of, parse_tag

F57_TOP = [
    "F57_L3_l3_T20_t50_R0_V0_S2_D2_A14_O0.50_X9_P2.00_Q8.00_TR1302_H48",
    "F57_L3_l3_T20_t40_R0_V0_S7_D2_A21_O0.50_X5_P3.00_Q8.00_TR2255_H144",
    "F57_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96",
    "F57_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144",
]
BASE = canon(parse_tag("F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"))
TAGS = [canon_tag(t) for t in F57_TOP] + [canon_tag(tag_of(canon(dict(BASE, rev=r)))) for r in (64, 65, 67, 69, 71)]


def acquire(pod, timeout=3600):
    lock = "C:/EAFarm/funnel_%s.lock" % pod
    for _ in range(timeout // 10):
        try:
            os.mkdir(lock); return lock
        except FileExistsError:
            time.sleep(10)
    return None


def main(pod, syms):
    lock = acquire(pod)
    if not lock:
        print("lock timeout %s" % pod, flush=True); return
    try:
        st = F.load(pod)
        for sym in syms:
            for t in TAGS:
                key = sym + "|" + t
                if key in st["cands"]: continue
                st["cands"][key] = dict(sym=sym, tag=t, tri=F.triplet(t), fit=9.6, stage="A", seen=False, res={},
                                        why="", fail=0, since=time.strftime("%Y-%m-%d %H:%M"))
        F.save(pod, st)
        r = F.PodRunner(pod)
        other = F.load("p2" if pod == "72" else "72")
        for sym in syms:
            print("[%s] step %s %s" % (time.strftime("%H:%M:%S"), pod, sym), flush=True)
            F.step(pod, sym, r, st, other=other)
            F.save(pod, st)
        F.report()
        try:
            import prop; prop.main()
        except Exception as e:
            print("prop err", e, flush=True)
    finally:
        try: os.rmdir(lock)
        except OSError: pass


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
