#!/usr/bin/env python3
"""idxw3_batches — construit et VALIDE (canon) les 3 batches W3 (<=24 tags chacun).

Usage : python scripts/idxw3_batches.py            -> imprime les tags + validation
        python scripts/idxw3_batches.py --json 72  -> {sym: [tags]} pour inject_tags_step.py
Prend en compte canon() de evolve_gen_72 : les tags F55/F57 sont normalises (off, thr, thr2,
dirn 0->1, look 52/53->50/51, trail q). Les tags F56 ne sont PAS normalises par canon()
(canon ne traite que 55/57) -> un tag F56 doit rester sur les genes neutres l10/T25/t25.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from evolve_gen_72 import canon, parse_tag, tag_of

SYMS = {"72": ("USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD", "GBRIDXGBP"),
        "p2": ("USA30IDXUSD", "ESPIDXEUR", "EUSIDXEUR", "HKGIDXHKD", "JPNIDXJPY", "AUSIDXAUD")}


def mk(**kw):
    """tag depuis un dict de genes (valeurs par defaut = cadre standard indices)."""
    g = dict(fam=55, look=14, look2=0, thr=25, thr2=25, trend=0, volf=0, sess=0, dirn=1,
             atrp=14, off=0.5, rev=0, sl=2.5, tp=8.0, trail=0, hold=96)
    g.update(kw)
    return tag_of(canon(parse_tag(tag_of(g))))


# ---------------------------------------------------------------- BATCH A : F56 D1 x biais HTF 2..5
# F56 : look 0=54/55 (bande 2sigma KC), 1=56/57 (Z-HMA qui tourne), 2=60/61 (croisement 0),
#       3=62/63 (ALMA), 4=58/59 (Z-score extreme), 5=56|54 (combine)
# trend 0=aucun, 1=EMA200 M5 (refute), 2=EMA200 H4, 3=EMA200 M30, 4=EMA50>EMA200 H4, 5=EMA50>EMA200 M30
# Genes morts en F56 : look2, thr, thr2 -> a laisser a l10 / T25 / t25 (sinon doublons de comportement).
def batch_a():
    out = []
    for lk in (0, 1, 3):
        for tr in (0, 2, 4, 5):
            for d in (0, 1):
                out.append(mk(fam=56, look=lk, look2=10, trend=tr, dirn=d))
    return out


# ---------------------------------------------------------------- BATCH B : F57 (slot H1) x controle F55
# 12 genomes x 2 familles (H1 vs H4) = 24 tags, meme genome par ailleurs.
# look 10/14/20/26 = portes "H4-like" (survente EMA200, pullback EMA50, retracement 21-38%, bougie blow-off)
# look 54/56/60/62 = triggers MR dans le slot H1 (jamais demandes a H1)
# rev 0 = ATR-exp M5 (lit thr=25) ; rev 60 = croisement 0 du Z-HMA M5
def batch_b():
    genomes = []
    for lk in (10, 14, 20, 26):
        for rv in (0, 60):
            genomes.append((lk, rv))
    for lk in (54, 56, 60, 62):
        genomes.append((lk, 0))
    out = []
    for (lk, rv) in genomes:
        for fam in (57, 55):
            out.append(mk(fam=fam, look=lk, look2=0, rev=rv))
    return out


# ---------------------------------------------------------------- BATCH C : F55 axes jamais explores
# 2 bases (meilleures cellules indices) x look2 {0,1,2} x volf {0,1} x sess {0,16} = 24 tags
# look2 0/1/2 lisent tous thr2 (=25) -> thr2 reellement actif (contrairement a look2=3)
# volf=1 : filtre volume M5 > 1.5x moy50 (jamais sweepe sur indices, 6 candidats au funnel)
# sess=16 : toutes heures sauf 21 UTC (jamais vu sur indices, 0 candidat)
def batch_c():
    bases = ((14, 0), (10, 62))     # (look, rev)
    out = []
    for (lk, rv) in bases:
        for l2 in (0, 1, 2):
            for vf in (0, 1):
                for ss in (0, 16):
                    out.append(mk(fam=55, look=lk, look2=l2, rev=rv, volf=vf, sess=ss))
    return out


def check(name, tags):
    ok = True
    uniq = len(set(tags)) == len(tags)
    stable = []
    for t in tags:
        g = parse_tag(t)
        if g is None:
            print("  PARSE FAIL", t); ok = False; continue
        if tag_of(canon(g)) != t:
            stable.append((t, tag_of(canon(g)))); ok = False
    print("== %s : %d tags, uniques=%s, canon-stables=%d/%d, valide=%s" % (
        name, len(tags), uniq, len(tags) - len(stable), len(tags), ok and uniq and len(tags) <= 24))
    for a, b in stable:
        print("   NON CANON:", a, "->", b)
    # genes distincts
    keys = ["fam", "look", "look2", "rev", "thr", "thr2", "trend", "volf", "sess", "dirn",
            "atrp", "off", "sl", "tp", "trail", "hold"]
    sigs = set(tuple(parse_tag(t)[k] for k in keys) for t in tags)
    print("   signatures de genes distinctes : %d" % len(sigs))
    return tags


def main():
    A, B, C = batch_a(), batch_b(), batch_c()
    check("W3-A F56 D1 x biais HTF", A)
    check("W3-B F57 vs F55 (H1 vs H4)", B)
    check("W3-C F55 volf/sess16/thr2 actif", C)
    if len(sys.argv) > 2 and sys.argv[1] == "--json":
        pod = sys.argv[2]
        which = sys.argv[3] if len(sys.argv) > 3 else "A"
        tags = {"A": A, "B": B, "C": C}[which]
        print(json.dumps({s: tags for s in SYMS[pod]}))
        return
    for nm, tags in (("A", A), ("B", B), ("C", C)):
        print("\n### batch %s" % nm)
        for t in tags:
            print(t)


if __name__ == "__main__":
    main()
