#!/usr/bin/env python3
"""inject_f57_funnel — met les meilleurs genomes F57 (f57_sweep) en stage A du funnel.

Bypass add() : le dedup par triplet (look-look2-rev) refuse un triplet deja juge en F55,
or F57 est une autre famille (look sur H1).
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, canon_tag, parse_tag, tag_of

TOP = [
    "F57_L3_l3_T20_t40_R0_V0_S7_D2_A21_O0.50_X5_P3.00_Q8.00_TR2255_H144",
    "F57_L3_l3_T20_t50_R0_V0_S2_D2_A14_O0.50_X9_P2.00_Q8.00_TR1302_H48",
    "F57_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96",
    "F57_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144",
]
MAP = {"p2": ["USDCHF", "GBPJPY", "NZDUSD", "NZDJPY"], "72": ["USDJPY", "GBPUSD"]}

for pod, syms in MAP.items():
    st = F.load(pod)
    added = 0
    for sym in syms:
        for tag in TOP:
            tag = canon_tag(tag)
            key = sym + "|" + tag
            if key in st["cands"]:
                continue
            st["cands"][key] = dict(sym=sym, tag=tag, tri=F.triplet(tag), fit=9.9, stage="A",
                                    seen=False, res={}, why="", fail=0,
                                    since=time.strftime("%Y-%m-%d %H:%M"))
            added += 1
    F.save(pod, st)
    print(pod, "ajoutes:", added, "total cands:", len(st["cands"]))
