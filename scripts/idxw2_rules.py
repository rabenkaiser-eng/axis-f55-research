"""W2 reverse-from-oracle: rule mining (1D + 2-condition scan) + decision trees.

Data: work_idxw2/dataset.npz (every 4th M5 bar, 14 indices, 2013-2017).
Train = 2013-2015, Test = 2016-2017.
Oracle label = MFE >= 2 ATR and MAE >= -1 ATR over next H=48 bars (entry next open).
R = TP {2,3,4} ATR / SL 2.5 ATR, H=48, SL-first when both touched.
"""
import os, json, time, heapq
import numpy as np
from sklearn.tree import DecisionTreeClassifier, export_text

OUT = "C:/EAFarm/repo_agent/work_idxw2"
d = np.load(os.path.join(OUT, "dataset.npz"))
meta = json.load(open(os.path.join(OUT, "meta.json")))
SYMS = meta["syms"]; FN = meta["feat_names"]
X = d["F"]; year = d["year"]; sym = d["sym"]
oraL = d["oraL"]; oraS = d["oraS"]
RL = d["RL"]; RS = d["RS"]
N, NF = X.shape
tr = year <= 2015
te = ~tr
print("rows", N, "train", tr.sum(), "test", te.sum(), "features", NF, flush=True)

# ---------- bin edges (from train quantiles) ----------
PCT = [10, 20, 30, 40, 50, 60, 70, 80, 90]
EDGES = []
for j in range(NF):
    name = FN[j]
    if name == "hour":
        e = np.array([6, 8, 10, 12, 14, 16, 18, 20, 22], dtype=np.float64)
    elif name == "dow":
        e = np.array([1, 2, 3, 4, 5], dtype=np.float64)
    else:
        e = np.unique(np.percentile(X[tr, j], PCT)).astype(np.float64)
    EDGES.append(e)
BN = [len(e) + 1 for e in EDGES]   # bins per feature

# digitized bin index per feature (0 = below first edge)
DIG = []
for j in range(NF):
    e = EDGES[j]
    b = np.digitize(X[:, j], e, right=False).astype(np.int16)
    DIG.append(b)
print("digested", flush=True)

TGT_NAMES = ["one", "oraL", "oraS", "RL0", "RL1", "RL2", "RS1"]
TGT = [np.ones(N, dtype=np.float32), oraL, oraS, RL[:, 0], RL[:, 1], RL[:, 2], RS[:, 1]]

base = {}
for ti, tn in enumerate(TGT_NAMES):
    base[("tr", tn)] = float(TGT[ti][tr].sum())
    base[("te", tn)] = float(TGT[ti][te].sum())
baseP_tr = base[("tr", "oraL")] / base[("tr", "one")]
baseP_te = base[("te", "oraL")] / base[("te", "one")]
basePS_tr = base[("tr", "oraS")] / base[("tr", "one")]
basePS_te = base[("te", "oraS")] / base[("te", "one")]
print("baseP oraL tr/te %.4f %.4f  oraS %.4f %.4f" % (baseP_tr, baseP_te, basePS_tr, basePS_te), flush=True)

TOPK = 60


def metrics_from_sums(sums_tr, sums_te):
    """sums_*: dict name->value for one candidate rule. Returns dict or None."""
    ntr = sums_tr["one"]; nte = sums_te["one"]
    if ntr < 4000 or nte < 1500:
        return None
    pL_tr = sums_tr["oraL"] / ntr; pL_te = sums_te["oraL"] / nte
    rL_tr = sums_tr["oraL"] / base[("tr", "oraL")]; rL_te = sums_te["oraL"] / base[("te", "oraL")]
    pS_tr = sums_tr["oraS"] / ntr; pS_te = sums_te["oraS"] / nte
    rS_tr = sums_tr["oraS"] / base[("tr", "oraS")]; rS_te = sums_te["oraS"] / base[("te", "oraS")]
    mL_tr = sums_tr["RL1"] / ntr; mL_te = sums_te["RL1"] / nte
    return dict(
        n_tr=int(ntr), n_te=int(nte),
        pL_tr=pL_tr, pL_te=pL_te, rL_tr=rL_tr, rL_te=rL_te,
        pS_tr=pS_tr, pS_te=pS_te, rS_tr=rS_tr, rS_te=rS_te,
        RL0_tr=sums_tr["RL0"] / ntr, RL0_te=sums_te["RL0"] / nte,
        RL1_tr=mL_tr, RL1_te=mL_te,
        RL2_tr=sums_tr["RL2"] / ntr, RL2_te=sums_te["RL2"] / nte,
        RS1_tr=sums_tr["RS1"] / ntr, RS1_te=sums_te["RS1"] / nte,
    )


def fscore(p, r):
    return 2 * p * r / max(p + r, 1e-12)


def push(heap, score, item, k=TOPK):
    if len(heap) < k:
        heapq.heappush(heap, (round(float(score), 8), json.dumps(item)))
    elif score > heap[0][0]:
        heapq.heapreplace(heap, (round(float(score), 8), json.dumps(item)))


def summarize(label, heap):
    out = []
    for sc, js in sorted(heap, reverse=True):
        o = json.loads(js); o["score"] = sc; out.append(o)
    return out


def offer(m):
    """route a candidate rule to the 4 top lists."""
    # oracle-precision lists: non-trivial subset, recall floor 5% each side
    if 0.05 <= m["rL_tr"] and 0.05 <= m["rL_te"] and m["n_tr"] <= 0.35 * base[("tr", "one")] \
            and m["n_te"] <= 0.35 * base[("te", "one")]:
        push(heaps["L_prec"], min(m["pL_tr"], m["pL_te"]), m)
    if 0.05 <= m["rS_tr"] and 0.05 <= m["rS_te"] and m["n_tr"] <= 0.35 * base[("tr", "one")] \
            and m["n_te"] <= 0.35 * base[("te", "one")]:
        push(heaps["S_prec"], min(m["pS_tr"], m["pS_te"]), m)
    if m["RL1_tr"] > 0.02 and m["RL1_te"] > 0.01:
        push(heaps["L_R"], min(m["RL1_tr"], m["RL1_te"]), m)
    if m["RS1_tr"] > 0.02 and m["RS1_te"] > 0.01:
        push(heaps["S_R"], min(m["RS1_tr"], m["RS1_te"]), m)


t0 = time.time()
heaps = {k: [] for k in ["L_prec", "L_R", "S_prec", "S_R"]}

# ---------- 1-condition scan ----------
for j in range(NF):
    b = DIG[j]; nb = BN[j]
    for side, mask in (("tr", tr), ("te", te)):
        pass
    h_tr = []; h_te = []
    bt = b[tr]; be = b[te]
    for ti in range(len(TGT)):
        h_tr.append(np.bincount(bt, weights=TGT[ti][tr], minlength=nb))
        h_te.append(np.bincount(be, weights=TGT[ti][te], minlength=nb))
    # prefix sums
    for k in range(nb - 1):
        for op in ("<", ">"):
            if op == "<":
                sl = slice(0, k + 1)
            else:
                sl = slice(k + 1, nb)
            st = {TGT_NAMES[ti]: float(h_tr[ti][sl].sum()) for ti in range(len(TGT))}
            se = {TGT_NAMES[ti]: float(h_te[ti][sl].sum()) for ti in range(len(TGT))}
            m = metrics_from_sums(st, se)
            if m is None:
                continue
            m["rule"] = "%s %s %.6g" % (FN[j], op, EDGES[j][k])
            m["ncond"] = 1
            m["conds"] = [[j, op, float(EDGES[j][k])]]
            offer(m)
print("1D done %.1fs" % (time.time() - t0), flush=True)

# ---------- 2-condition scan ----------
for j1 in range(NF):
    b1 = DIG[j1]; nb1 = BN[j1]
    e1 = EDGES[j1]
    for j2 in range(j1 + 1, NF):
        b2 = DIG[j2]; nb2 = BN[j2]
        e2 = EDGES[j2]
        code = b1.astype(np.int32) * nb2 + b2
        ctr = code[tr]; cte = code[te]
        cells = nb1 * nb2
        P_tr = []; P_te = []
        for ti in range(len(TGT)):
            h1 = np.bincount(ctr, weights=TGT[ti][tr], minlength=cells).reshape(nb1, nb2)
            h2 = np.bincount(cte, weights=TGT[ti][te], minlength=cells).reshape(nb1, nb2)
            P_tr.append(h1.cumsum(0).cumsum(1))
            P_te.append(h2.cumsum(0).cumsum(1))
        for op1 in ("<", ">"):
            for op2 in ("<", ">"):
                for k1 in range(nb1 - 1):
                    for k2 in range(nb2 - 1):
                        st = {}; se = {}
                        for ti, tn in enumerate(TGT_NAMES):
                            a = P_tr[ti]; b = P_te[ti]
                            if op1 == "<" and op2 == "<":
                                v = a[k1, k2]; w = b[k1, k2]
                            elif op1 == "<" and op2 == ">":
                                v = a[k1, nb2 - 1] - a[k1, k2]; w = b[k1, nb2 - 1] - b[k1, k2]
                            elif op1 == ">" and op2 == "<":
                                v = a[nb1 - 1, k2] - a[k1, k2]; w = b[nb1 - 1, k2] - b[k1, k2]
                            else:
                                v = a[nb1 - 1, nb2 - 1] - a[k1, nb2 - 1] - a[nb1 - 1, k2] + a[k1, k2]
                                w = b[nb1 - 1, nb2 - 1] - b[k1, nb2 - 1] - b[nb1 - 1, k2] + b[k1, k2]
                            st[tn] = float(v); se[tn] = float(w)
                        m = metrics_from_sums(st, se)
                        if m is None:
                            continue
                        m["rule"] = "%s %s %.6g AND %s %s %.6g" % (
                            FN[j1], op1, e1[k1], FN[j2], op2, e2[k2])
                        m["ncond"] = 2
                        m["conds"] = [[j1, op1, float(e1[k1])], [j2, op2, float(e2[k2])]]
                        offer(m)
        if (j1 * NF + j2) % 100 == 0:
            print("  pair %d,%d %.1fs" % (j1, j2, time.time() - t0), flush=True)

res = {k: summarize(k, heaps[k]) for k in heaps}
with open(os.path.join(OUT, "scan_results.json"), "w") as f:
    json.dump(dict(meta=dict(feat_names=FN, edges=[e.tolist() for e in EDGES]), results=res), f, indent=1)
print("SCAN DONE %.1fs" % (time.time() - t0), flush=True)

for k in ["L_prec", "L_R", "S_prec", "S_R"]:
    print("\n=== TOP %s ===" % k)
    for m in res[k][:15]:
        print("%s | n %d/%d | pL %.3f/%.3f rL %.2f/%.2f pS %.3f/%.3f rS %.2f/%.2f | RL1 %.4f/%.4f RL2 %.4f/%.4f | RS1 %.4f/%.4f" % (
            m["rule"], m["n_tr"], m["n_te"], m["pL_tr"], m["pL_te"], m["rL_tr"], m["rL_te"],
            m["pS_tr"], m["pS_te"], m["rS_tr"], m["rS_te"],
            m["RL1_tr"], m["RL1_te"], m["RL2_tr"], m["RL2_te"], m["RS1_tr"], m["RS1_te"]))

# ---------- decision trees ----------
print("\n=== TREES ===", flush=True)
rng = np.random.default_rng(7)
idx_tr = np.where(tr)[0]
sub = rng.choice(idx_tr, size=min(300000, len(idx_tr)), replace=False)
tree_out = []
for depth in (2, 3, 4):
    for tgt, tname in ((oraL, "oraL"), (oraS, "oraS")):
        for bal in (None, "balanced"):
            clf = DecisionTreeClassifier(max_depth=depth, min_samples_leaf=2000,
                                         class_weight=bal, random_state=7)
            clf.fit(X[sub], tgt[sub])
            txt = export_text(clf, feature_names=FN, decimals=4)
            leaf_tr = clf.apply(X[tr]); leaf_te = clf.apply(X[te])
            rec = dict(depth=depth, target=tname, balanced=bal, text=txt, leaves=[])
            for lf in np.unique(leaf_tr):
                mtr = leaf_tr == lf
                mte = leaf_te == lf
                # map leaf to test leaf ids may differ (test has unseen paths); use clf.apply on test
                if mte.sum() == 0:
                    continue
                rec["leaves"].append(dict(
                    leaf=int(lf),
                    n_tr=int(mtr.sum()), n_te=int(mte.sum()),
                    p_tr=float(tgt[tr][mtr].mean()), p_te=float(tgt[te][mte].mean()),
                    r_tr=float(tgt[tr][mtr].sum() / max(tgt[tr].sum(), 1)),
                    r_te=float(tgt[te][mte].sum() / max(tgt[te].sum(), 1)),
                    RL1_tr=float(RL[tr, 1][mtr].mean()), RL1_te=float(RL[te, 1][mte].mean()),
                    RL2_tr=float(RL[tr, 2][mtr].mean()), RL2_te=float(RL[te, 2][mte].mean()),
                    RS1_tr=float(RS[tr, 1][mtr].mean()), RS1_te=float(RS[te, 1][mte].mean()),
                ))
            tree_out.append(rec)
            print("\n-- depth %d target %s bal %s --" % (depth, tname, bal))
            print(txt)
            for l in rec["leaves"]:
                print("   leaf %d n %d/%d p %.3f/%.3f r %.2f/%.2f RL1 %.4f/%.4f RL2 %.4f/%.4f RS1 %.4f/%.4f" % (
                    l["leaf"], l["n_tr"], l["n_te"], l["p_tr"], l["p_te"], l["r_tr"], l["r_te"],
                    l["RL1_tr"], l["RL1_te"], l["RL2_tr"], l["RL2_te"], l["RS1_tr"], l["RS1_te"]))
with open(os.path.join(OUT, "trees.json"), "w") as f:
    json.dump(tree_out, f, indent=1)
print("\nALL DONE %.1fs" % (time.time() - t0))
