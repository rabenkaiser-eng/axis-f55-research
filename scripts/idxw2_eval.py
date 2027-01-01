"""W2 reverse-from-oracle: final evaluation of selected rules (per year / per symbol),
1-condition baselines, 3rd-condition refinement of the top-2 long rules, and oracle
precision rules.  Outputs eval.json + readable tables.
"""
import os, json
import numpy as np

OUT = "C:/EAFarm/repo_agent/work_idxw2"
d = np.load(os.path.join(OUT, "dataset.npz"))
meta = json.load(open(os.path.join(OUT, "meta.json")))
SYMS = meta["syms"]; FN = meta["feat_names"]
X = d["F"]; year = d["year"]; sym = d["sym"]
oraL = d["oraL"]; oraS = d["oraS"]; RL = d["RL"]; RS = d["RS"]
N = len(year)
tr = year <= 2015; te = ~tr
FI = {n: i for i, n in enumerate(FN)}


def col(n):
    return X[:, FI[n]]


def rule_mask(conds):
    m = np.ones(N, dtype=bool)
    for f, op, t in conds:
        v = col(f)
        m &= (v < t) if op == "<" else (v > t)
    return m


def stats(conds):
    m = rule_mask(conds)
    out = {"conds": conds, "n": int(m.sum()), "share": float(m.mean())}
    for side, sm in (("tr", m & tr), ("te", m & te)):
        n = int(sm.sum())
        out[side] = dict(
            n=n,
            pL=float(oraL[sm].mean()) if n else None,
            ora_capture=float(oraL[sm].sum() / max(oraL[(tr if side == "tr" else te)].sum(), 1)),
            RL0=float(RL[sm, 0].mean()), RL1=float(RL[sm, 1].mean()), RL2=float(RL[sm, 2].mean()),
            totR1=float(RL[sm, 1].sum()), totR2=float(RL[sm, 2].sum()),
            win1=float((RL[sm, 1] > 0.5).mean()),
            RS1=float(RS[sm, 1].mean()),
        )
    out["by_year"] = {}
    for y in [2013, 2014, 2015, 2016, 2017]:
        sm = m & (year == y)
        n = int(sm.sum())
        out["by_year"][str(y)] = dict(
            n=n, RL1=float(RL[sm, 1].mean()) if n else None,
            RL2=float(RL[sm, 2].mean()) if n else None,
            RL0=float(RL[sm, 0].mean()) if n else None,
            totR1=float(RL[sm, 1].sum()) if n else None,
            pL=float(oraL[sm].mean()) if n else None)
    out["by_sym"] = {}
    for si, s in enumerate(SYMS):
        sm = m & (sym == si)
        n = int(sm.sum())
        if n == 0:
            continue
        out["by_sym"][s] = dict(
            n=n, RL1=float(RL[sm, 1].mean()), RL2=float(RL[sm, 2].mean()),
            RL1_tr=float(RL[sm & tr, 1].mean()) if (sm & tr).sum() else None,
            RL1_te=float(RL[sm & te, 1].mean()) if (sm & te).sum() else None,
            n_tr=int((sm & tr).sum()), n_te=int((sm & te).sum()))
    # positive symbol counts (train & test both > 0)
    pos_both = sum(1 for s, v in out["by_sym"].items()
                   if v["RL1_tr"] is not None and v["RL1_te"] is not None
                   and v["RL1_tr"] > 0 and v["RL1_te"] > 0 and v["n_tr"] >= 30 and v["n_te"] >= 30)
    out["pos_sym_both"] = pos_both
    out["n_sym"] = len(out["by_sym"])
    return out


# ---- baselines ----
base = {"all bars": []}
print("BASELINE all bars: n %d tr %d te %d | RL1 tr %.4f te %.4f | RL2 tr %.4f te %.4f | oraL %.4f" % (
    N, tr.sum(), te.sum(), RL[tr, 1].mean(), RL[te, 1].mean(), RL[tr, 2].mean(), RL[te, 2].mean(), oraL.mean()))

RULES = [
    ("R1 hour>18 AND m30_d_e200<-5.958", [("hour", ">", 18.0), ("m30_d_e200", "<", -5.95822)]),
    ("R2 pos50<0.115 AND m30_ema50_200>5.84", [("pos50", "<", 0.114897), ("m30_ema50_200", ">", 5.8405)]),
    ("R3 pos50<0.115 AND m30_d_e200>5.787", [("pos50", "<", 0.114897), ("m30_d_e200", ">", 5.78729)]),
    ("R4 d_ema50<-1.811 AND m30_ema50_200>5.84", [("d_ema50", "<", -1.81114), ("m30_ema50_200", ">", 5.8405)]),
    ("R5 atr_ratio<0.663 AND h4_atr_ratio>1.236", [("atr_ratio", "<", 0.66255), ("h4_atr_ratio", ">", 1.23553)]),
    ("R6 hour>20 AND h4_d_e200<-2.579", [("hour", ">", 20.0), ("h4_d_e200", "<", -2.57923)]),
    ("R7 d_ema50<-2.890 AND hour>18", [("d_ema50", "<", -2.89026), ("hour", ">", 18.0)]),
    ("R8 hour>20 AND m30_d_e200<-5.958", [("hour", ">", 20.0), ("m30_d_e200", "<", -5.95822)]),
    # single-condition baselines
    ("B1 pos50<0.115 (1 cond)", [("pos50", "<", 0.114897)]),
    ("B2 hour>18 (1 cond)", [("hour", ">", 18.0)]),
    ("B3 rsi<35 (1 cond)", [("rsi", "<", 35.0)]),
    ("B4 m30_d_e200<-5.958 (1 cond)", [("m30_d_e200", "<", -5.95822)]),
    ("B5 d_ema50<-1.811 (1 cond)", [("d_ema50", "<", -1.81114)]),
    # oracle-precision rules (to show they carry NO R edge)
    ("O1 atr_ratio>1.467 AND m30_atr_ratio>0.980 (oracle prec)",
     [("atr_ratio", ">", 1.46746), ("m30_atr_ratio", ">", 0.980438)]),
    ("O2 bbwidth>9.928 AND m30_atr_ratio>1.094 (oracle prec)",
     [("bbwidth", ">", 9.92837), ("m30_atr_ratio", ">", 1.09443)]),
    ("O3 atr_ratio>1.253 AND m30_atr_ratio>1.033 (oracle prec)",
     [("atr_ratio", ">", 1.25289), ("m30_atr_ratio", ">", 1.03342)]),
    # short-side rule (best RS1)
    ("S1 ret6>1.32 AND hour>20 (short R)", [("ret6", ">", 1.3212), ("hour", ">", 20.0)]),
]
res = {}
for name, conds in RULES:
    st = stats(conds)
    res[name] = st
    print("\n%s" % name)
    print("  n %d (%.1f%%) | tr n %d pL %.3f RL0 %.4f RL1 %.4f RL2 %.4f win %.2f | te n %d pL %.3f RL0 %.4f RL1 %.4f RL2 %.4f win %.2f | sym+ %d/%d" % (
        st["n"], 100 * st["share"], st["tr"]["n"], st["tr"]["pL"], st["tr"]["RL0"], st["tr"]["RL1"],
        st["tr"]["RL2"], st["tr"]["win1"], st["te"]["n"], st["te"]["pL"], st["te"]["RL0"],
        st["te"]["RL1"], st["te"]["RL2"], st["te"]["win1"], st["pos_sym_both"], st["n_sym"]))
    print("  by year RL1: " + " ".join("%s:%.3f(n%d)" % (y, v["RL1"], v["n"]) for y, v in st["by_year"].items()))
    print("  by year RL2: " + " ".join("%s:%.3f" % (y, v["RL2"]) for y, v in st["by_year"].items()))

# ---------------- 3rd-condition refinement on R1, R2, R4 ----------------
print("\n\n=== 3rd condition refinements ===")
refine = {}
for base_name, base_conds in [("R1", RULES[0][1]), ("R2", RULES[1][1]), ("R4", RULES[3][1]),
                              ("B1", [("pos50", "<", 0.114897)]), ("B4", [("m30_d_e200", "<", -5.95822)])]:
    bm = rule_mask(base_conds)
    out = []
    for f in FN:
        if any(c[0] == f for c in base_conds):
            continue
        v = col(f)
        vtr = v[tr & bm]
        if len(vtr) < 300:
            continue
        ths = np.unique(np.percentile(vtr, [10, 20, 30, 40, 50, 60, 70, 80, 90]))
        for t in ths:
            for op in ("<", ">"):
                m2 = bm & ((v < t) if op == "<" else (v > t))
                ntr = int((m2 & tr).sum()); nte = int((m2 & te).sum())
                if ntr < 2000 or nte < 1200:
                    continue
                r_tr = float(RL[m2 & tr, 1].mean()); r_te = float(RL[m2 & te, 1].mean())
                out.append((min(r_tr, r_te), r_tr, r_te, ntr, nte,
                            float(oraL[m2 & tr].mean()), float(oraL[m2 & te].mean()),
                            f, op, float(t)))
    out.sort(reverse=True)
    refine[base_name] = out[:6]
    print("\n-- %s refinements (top 6 by min(RL1 tr,te)) --" % base_name)
    for o in out[:6]:
        print("  + %s %s %.4g | n %d/%d RL1 %.4f/%.4f pL %.3f/%.3f" % (o[7], o[8], o[9], o[3], o[4], o[1], o[2], o[5], o[6]))

# full stats for top refinement of R1, R2, B1
print("\n=== full stats for selected refinements ===")
sel_ref = {}
for bn, bconds in [("R1_3", RULES[0][1]), ("R2_3", RULES[1][1]), ("B1_3", [("pos50", "<", 0.114897)])]:
    o = refine[bn.split("_")[0]][0]
    conds = bconds + [[o[7], o[8], o[9]]]
    conds = [tuple(c) for c in conds]
    st = stats(conds)
    sel_ref[bn] = st
    print("\n%s = %s" % (bn, conds))
    print("  n %d (%.1f%%) | tr n %d pL %.3f RL1 %.4f RL2 %.4f | te n %d pL %.3f RL1 %.4f RL2 %.4f | sym+ %d/%d" % (
        st["n"], 100 * st["share"], st["tr"]["n"], st["tr"]["pL"], st["tr"]["RL1"], st["tr"]["RL2"],
        st["te"]["n"], st["te"]["pL"], st["te"]["RL1"], st["te"]["RL2"], st["pos_sym_both"], st["n_sym"]))
    print("  by year RL1: " + " ".join("%s:%.3f(n%d)" % (y, v["RL1"], v["n"]) for y, v in st["by_year"].items()))

with open(os.path.join(OUT, "eval.json"), "w") as f:
    json.dump(dict(rules=res, refine=refine, refine_full=sel_ref), f, indent=1)
print("\nwritten eval.json")
