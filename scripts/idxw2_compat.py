"""W2: test F55-slot-compatible versions of the selected rules (existing gCond ids
approximated on the sampled dataset) so the delivered tags can actually be built."""
import os, json
import numpy as np

OUT = "C:/EAFarm/repo_agent/work_idxw2"
d = np.load(os.path.join(OUT, "dataset.npz"))
meta = json.load(open(os.path.join(OUT, "meta.json")))
SYMS = meta["syms"]; FN = meta["feat_names"]
X = d["F"]; year = d["year"]; sym = d["sym"]
oraL = d["oraL"]; RL = d["RL"]
N = len(year); tr = year <= 2015; te = ~tr
FI = {n: i for i, n in enumerate(FN)}
def col(n): return X[:, FI[n]]
hour = col("hour")

COND = {
    "atr<0.90(id1,T10)": col("atr_ratio") < 0.90,
    "atr<1.137": col("atr_ratio") < 1.1365,
    "atr>1.0": col("atr_ratio") > 1.0,
    "pos50<0.10(id66)": col("pos50") < 0.10,
    "pos50<0.115": col("pos50") < 0.1149,
    "pos20<0.25(id8)": col("pos20") < 0.25,
    "pos20>0.75(id9)": col("pos20") > 0.75,
    "m30_dE200<-6": col("m30_d_e200") < -6.0,
    "m30_dE200<-5.958": col("m30_d_e200") < -5.9582,
    "m30_dE200<-1(id10M30)": col("m30_d_e200") < -1.0,
    "m30_e50>0": col("m30_ema50_200") > 0,
    "m30_e50>5.84": col("m30_ema50_200") > 5.8405,
    "m30_e50>3": col("m30_ema50_200") > 3.0,
    "h4_dE200<-1.6": col("h4_d_e200") < -1.6006,
    "h4_dE200<-1(id10H4)": col("h4_d_e200") < -1.0,
    "h4_dE200>0": col("h4_d_e200") > 0,
    "h4_dE200>1(id11H4)": col("h4_d_e200") > 1.0,
    "h4_e50>0": col("h4_ema50_200") > 0,
    "h4_e50>1": col("h4_ema50_200") > 1.0,
    "d_ema50<-1.811": col("d_ema50") < -1.81114,
    "d_ema50<-2.89": col("d_ema50") < -2.89026,
    "hour>18": hour > 18,
    "hour>20": hour > 20,
    "S14(16-2)": (hour >= 16) | (hour < 2),
    "S11(14-20)": (hour >= 14) & (hour < 20),
    "S2(13-21)": (hour >= 13) & (hour < 21),
    "S8(13-23)": (hour >= 13) & (hour < 23),
    "rsi<35(id4)": col("rsi") < 35,
    "rsi<30(id38)": col("rsi") < 30,
    "z21<-1.5": col("z21") < -1.5,
    "bbpos<-1(id54-ish)": col("bbpos") < -1.0,
}

def ev(names):
    m = np.ones(N, dtype=bool)
    for nm in names:
        m &= COND[nm]
    ntr = int((m & tr).sum()); nte = int((m & te).sum())
    if ntr == 0 or nte == 0:
        return None
    def row(sm):
        return (int(sm.sum()), float(RL[sm, 0].mean()), float(RL[sm, 1].mean()),
                float(RL[sm, 2].mean()), float(oraL[sm].mean()))
    yrs = []
    for y in [2013, 2014, 2015, 2016, 2017]:
        sm = m & (year == y)
        yrs.append((y, int(sm.sum()), float(RL[sm, 1].mean()) if sm.sum() else float("nan")))
    pos = 0; ns = 0
    for si in range(len(SYMS)):
        a = m & (sym == si) & tr; b = m & (sym == si) & te
        if a.sum() >= 30 and b.sum() >= 30:
            ns += 1
            if RL[a, 1].mean() > 0 and RL[b, 1].mean() > 0:
                pos += 1
    return dict(tr=row(m & tr), te=row(m & te), yrs=yrs, pos=pos, ns=ns, conds=names)

TESTS = [
    ("R1_3 exact", ["hour>18", "m30_dE200<-5.958", "h4_dE200<-1.6"]),
    ("R1 + M5 id1(atr<0.90)", ["hour>18", "m30_dE200<-6", "h4_dE200<-1(id10H4)", "atr<0.90(id1,T10)"]),
    ("R1 + S14", ["S14(16-2)", "m30_dE200<-6", "h4_dE200<-1(id10H4)", "atr<0.90(id1,T10)"]),
    ("R1 + S14 + id10M30 (<-1)", ["S14(16-2)", "m30_dE200<-1(id10M30)", "h4_dE200<-1(id10H4)", "atr<0.90(id1,T10)"]),
    ("R1 + S14 + id1 + pos20<0.25", ["S14(16-2)", "m30_dE200<-6", "h4_dE200<-1(id10H4)", "pos20<0.25(id8)"]),
    ("R2_3 exact", ["pos50<0.115", "m30_e50>5.84", "atr<1.137"]),
    ("R2 id66 + e50>5.84 + id1(atr<0.90)", ["pos50<0.10(id66)", "m30_e50>5.84", "atr<0.90(id1,T10)"]),
    ("R2 id66 + e50>5.84 + id1 + h4>0", ["pos50<0.10(id66)", "m30_e50>5.84", "atr<0.90(id1,T10)", "h4_dE200>0"]),
    ("R2 id66 + e50>5.84 + id1 + h4e50>0", ["pos50<0.10(id66)", "m30_e50>5.84", "atr<0.90(id1,T10)", "h4_e50>0"]),
    ("R2 id66 + e50>5.84 + id1 + id11H4", ["pos50<0.10(id66)", "m30_e50>5.84", "atr<0.90(id1,T10)", "h4_dE200>1(id11H4)"]),
    ("R2 id66 + e50>5.84 + id1 + h4e50>1", ["pos50<0.10(id66)", "m30_e50>5.84", "atr<0.90(id1,T10)", "h4_e50>1"]),
    ("R2 id66 + e50>3 + atr<0.90 + h4e50>0", ["pos50<0.10(id66)", "m30_e50>3", "atr<0.90(id1,T10)", "h4_e50>0"]),
    ("R2 pos50<0.10 + m30e50>5.84 + h4e50>0", ["pos50<0.10(id66)", "m30_e50>5.84", "h4_e50>0"]),
    ("R3 id66 + m30_dE200<-1? no: m30_dE200>? skip", ["pos50<0.10(id66)", "m30_e50>3", "h4_dE200>0"]),
    ("R4_3 exact", ["d_ema50<-1.811", "m30_e50>5.84", "atr<0.90(id1,T10)"]),
    ("R4 + S14", ["d_ema50<-1.811", "m30_e50>5.84", "atr<0.90(id1,T10)", "S14(16-2)"]),
    ("R4 + h4e50>0", ["d_ema50<-1.811", "m30_e50>5.84", "atr<0.90(id1,T10)", "h4_e50>0"]),
    ("R4 + h4e50>1", ["d_ema50<-1.811", "m30_e50>5.84", "atr<0.90(id1,T10)", "h4_e50>1"]),
    ("R5 exact (atr<0.663 & h4atr>1.236)", ["atr<0.90(id1,T10)", "h4_e50>0"]),
    ("R7 S14 + dE50<-2.89 + e50>3 + atr<0.90", ["S14(16-2)", "d_ema50<-2.89", "m30_e50>3", "atr<0.90(id1,T10)"]),
    ("id-only: S14 & id10H4 & id1(M5)", ["S14(16-2)", "h4_dE200<-1(id10H4)", "atr<0.90(id1,T10)"]),
    ("id-only: S14 & id10H4 & id1(M5) & id10M30", ["S14(16-2)", "h4_dE200<-1(id10H4)", "atr<0.90(id1,T10)", "m30_dE200<-1(id10M30)"]),
]
print("%-46s %5s %5s | %6s %6s %6s %6s | %6s %6s %6s %6s | sym+ | per-year RL1" % (
    "rule", "n_tr", "n_te", "RL0tr", "RL1tr", "RL2tr", "pLtr", "RL0te", "RL1te", "RL2te", "pLte"))
for name, cl in TESTS:
    r = ev(cl)
    if r is None:
        print(name, "EMPTY"); continue
    t, e = r["tr"], r["te"]
    print("%-46s %5d %5d | %6.3f %6.3f %6.3f %6.3f | %6.3f %6.3f %6.3f %6.3f | %2d/%2d | %s" % (
        name, t[0], e[0], t[1], t[2], t[3], t[4], e[1], e[2], e[3], e[4], r["pos"], r["ns"],
        " ".join("%d:%.3f(%d)" % (y, v, n) for y, n, v in r["yrs"])))
