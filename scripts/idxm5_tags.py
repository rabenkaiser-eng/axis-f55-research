# M5: generation + validation canonique des 24 tags F55 (ids existants 0..79)
import json, os, sys
sys.path.insert(0, "C:/EAFarm/repo_agent/scripts")
import evolve_gen_72 as eg

# 6 combos (look H4, look2 M30, rev M5) x 4 sessions {S0 controle, S3 nuit 0-7, S14 16-01, S2 13-20}
COMBOS = [
    ("C1_h4pos_rsi29",   9, 4, 29),   # H4 pos21>0.75 ; M30 RSI<35 ; M5 close<low20
    ("C2_h4pos_pos50_cp",9, 66, 78),  # H4 pos21>0.75 ; M30 pos50<0.10 ; M5 cp<0.2129
    ("C3_h4pos_atrlow",  9, 1, 1),    # H4 pos21>0.75 ; M30 ATR<0.75 moy ; M5 ATR<0.75 moy
    ("C4_h4e200lo_rsi29",75, 4, 29),  # H4 (EMA50-EMA200)/ATR<-3.259 ; M30 RSI<35 ; M5 close<low20
    ("C5_h4pos_rsi_pos50",9, 4, 66),  # H4 pos21>0.75 ; M30 RSI<35 ; M5 pos50<0.10
    ("C6_h4e200lo_bbwlow",75, 4, 72), # H4 e50_200 bas ; M30 RSI<35 ; M5 BB width bas (<0.00143)
]
SESS = [0, 3, 14, 2]  # S0 controle, S3 0-7, S14 16-01, S2 13-20
tags = []
for name, look, look2, rev in COMBOS:
    for s in SESS:
        tag = (f"F55_L{look}_l{look2}_T25_t25_R0_V0_S{s}_D1_A14_O0.50_"
               f"X{rev}_P2.50_Q8.00_TR0_H96")
        canon = eg.canon_tag(tag)
        gt = eg.parse_tag(tag)
        ok = (gt is not None) and (canon == tag)
        tags.append({"combo": name, "look": look, "look2": look2, "rev": rev,
                     "sess": s, "tag": tag, "canonique": bool(ok)})
print("total", len(tags), "canon ok", sum(t["canonique"] for t in tags))
for t in tags:
    print(("OK  " if t["canonique"] else "BAD "), t["tag"])
os.makedirs("C:/EAFarm/work_idxm5", exist_ok=True)
with open("C:/EAFarm/work_idxm5/tags_results.json", "w") as f:
    json.dump(tags, f, indent=1)
with open("C:/EAFarm/repo_agent/results/idxm5_tags.json", "w") as f:
    json.dump(tags, f, indent=1)
