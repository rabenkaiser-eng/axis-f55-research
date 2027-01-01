#!/usr/bin/env python3
"""idxm1_tags.py - selection finale des 24 meilleurs triples et traduction en tags F55 canon."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idxm1_lib as L
import evolve_gen_72 as E

Z = np.load("C:/EAFarm/work_idxm1/scan_accum.npz")
IDS = list(L.IDS); NID = len(IDS); SYMS = L.SYMS
THR_IDS = {0, 1, 2, 3, 64, 65}

D = json.load(open("C:/EAFarm/work_idxm1/dd_metrics.json"))
cands = D["cands"]; res = D["res"]
key2ci = {}
for ci, c in enumerate(cands):
    key2ci[(c["hz"], c["dir"], c["i"], c["j"], c["k"])] = ci

sel = []
for ci, c in enumerate(cands):
    if not (c["rC"] > 0 and c["rP"] > 0 and c["tC"] >= 1.5 and c["tP"] >= 1.5):
        continue
    if c["posC"] < 4 or c["posP"] < 8:
        continue
    rc = res["C"][ci]; rp = res["P"][ci]
    sel.append((min(rc["rdd"], rp["rdd"]), c, rc, rp, ci))
# dedup par tag canonique (le tag ne porte pas l'horizon scanne : H48 fixe)
by_tag = {}
for item in sel:
    c = item[1]
    # tag construit plus bas ; cle preliminaire = (look,look2,rev,dir)
    key = (c["look"], c["look2"], c["rev"], c["dir"])
    if key not in by_tag or item[0] > by_tag[key][0]:
        by_tag[key] = item
sel_dedup = sorted(by_tag.values(), key=lambda x: x[0], reverse=True)
print("strict=%d unique_tags=%d -> top24" % (len(sel), len(sel_dedup)))
sel = sel_dedup[:24]

# per-symbol means
NsC = Z["C_Ns"]; SsC = Z["C_Ss"]; NsP = Z["P_Ns"]; SsP = Z["P_Ss"]

def tag_of(c):
    look, l2, rev = c["look"], c["look2"], c["rev"]
    thr = 20 if (look in THR_IDS or rev in THR_IDS) else 25
    thr2 = 20 if l2 in THR_IDS else 25
    d = 1 if c["dir"] == "LONG" else 2
    return ("F55_L%d_l%d_T%d_t%d_R0_V0_S0_D%d_A14_O0.50_X%d_P2.50_Q8.00_TR0_H48"
            % (look, l2, thr, thr2, d, rev))

out = []
for rank, (mnrdd, c, rc, rp, ci) in enumerate(sel, 1):
    hz = c["hz"]; hi = 0 if hz == 12 else 1
    i, j, k = c["i"], c["j"], c["k"]
    dsign = 1 if c["dir"] == "LONG" else -1
    tag = tag_of(c)
    g = E.parse_tag(tag)
    assert g is not None and E.canon_tag(tag) == tag, tag
    assert all(g[key] in E.SPACE55[key] for key in E.SPACE55 if key in g), tag
    # symboles
    symrows = []
    for si, s in enumerate(SYMS):
        nC = float(NsC[si, hi, i, j, k]); rC = dsign * float(SsC[si, hi, i, j, k]) / max(nC, 1)
        nP = float(NsP[si, hi, i, j, k]); rP = dsign * float(SsP[si, hi, i, j, k]) / max(nP, 1)
        symrows.append((s, nC, rC, nP, rP))
    pos_both = [s for s, nC, rC, nP, rP in symrows if nC >= 100 and nP >= 100 and rC > 0 and rP > 0]
    posC = [s for s, nC, rC, nP, rP in symrows if nC >= 100 and rC > 0]
    posP = [s for s, nC, rC, nP, rP in symrows if nP >= 100 and rP > 0]
    out.append(dict(rank=rank, tag=tag, hz=hz, dir=c["dir"], look=c["look"], look2=c["look2"], rev=c["rev"],
                    nC=c["nC"], rC=c["rC"], tC=c["tC"], posC=c["posC"], valC=c["valC"],
                    rddC=rc["rdd"], ddC=rc["maxdd"], totC=rc["totalR"],
                    nP=c["nP"], rP=c["rP"], tP=c["tP"], posP=c["posP"], valP=c["valP"],
                    rddP=rp["rdd"], ddP=rp["maxdd"], totP=rp["totalR"],
                    yrC=c["yrC"], yrP=c["yrP"],
                    sym_both=pos_both, sym_C=posC, sym_P=posP,
                    sym_detail=[dict(sym=s, nC=nC, rC=rC, nP=nP, rP=rP) for s, nC, rC, nP, rP in symrows]))

json.dump(out, open("C:/EAFarm/work_idxm1/tags24.json", "w"), indent=2)
print("tags=%d unique=%d" % (len(out), len(set(o["tag"] for o in out))))
for o in out:
    print("#%2d %s" % (o["rank"], o["tag"]))
    print("   h%d %s nC=%d R=%+.3f t=%+.2f pos%d/%d rddC=%.2f | nP=%d R=%+.3f t=%+.2f pos%d/%d rddP=%.2f | sym_both=%s (%d/6)" %
          (o["hz"], o["dir"], o["nC"], o["rC"], o["tC"], o["posC"], o["valC"], o["rddC"],
           o["nP"], o["rP"], o["tP"], o["posP"], o["valP"], o["rddP"],
           ",".join(o["sym_both"]), len(o["sym_both"])))
