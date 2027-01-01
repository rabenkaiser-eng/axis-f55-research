#!/usr/bin/env python3
"""idxw7_finalists — tables finales W7 (par annee, par symbole) + 24 tags canon-valides.

Lit results/idxw7_s3.json, idxw7_s4.json, idxw7_trail.json (aucun recalcul de trades).
"""
import json, sys
import numpy as np
sys.path.insert(0, "C:/EAFarm/repo_agent/scripts")
from evolve_gen_72 import parse_tag, canon_tag, tag_of

OUT = "C:/EAFarm/repo_agent/results"
S = {}
for f in ("idxw7_s3.json", "idxw7_s4.json", "idxw7_trail.json"):
    try:
        d = json.load(open(f"{OUT}/{f}"))
        for k, v in d.items():
            S.setdefault(k, v)
            S[k].setdefault("src", f)
    except Exception as e:
        print("skip", f, e)

SEL = [
    # (tag-gene-dict, label)
    (dict(thr=15, reg=3, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=1, trail=0), "A base L8+EMA H4"),
    (dict(thr=15, reg=3, trig=8, g30=65, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=1, trail=0), "B +M30 rng<0.75"),
    (dict(thr=15, reg=3, trig=8, g30=1, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=1, trail=0), "C +M30 atr<0.75"),
    (dict(thr=30, reg=0, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "D thr30 L8"),
    (dict(thr=30, reg=0, trig=8, g30=0, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "E thr30 L8 P2Q10"),
    (dict(thr=15, reg=3, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=1, trail=5), "F A + trail5"),
    (dict(thr=15, reg=3, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=1, trail=1), "G A + trail1"),
    (dict(thr=30, reg=0, trig=0, g30=0, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "H thr30 sans trigger"),
    (dict(thr=40, reg=0, trig=0, g30=0, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "I thr40 sans trigger"),
    (dict(thr=15, reg=3, trig=8, g30=9, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "J +M30 pos21>0.75"),
    (dict(thr=20, reg=0, trig=8, g30=0, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "K thr20 L8 (12/12)"),
    (dict(thr=15, reg=3, trig=8, g30=1, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "L C Q8"),
    (dict(thr=30, reg=0, trig=8, g30=65, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "M thr30 +M30 rng"),
    (dict(thr=15, reg=3, trig=8, g30=65, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "N B Q8H96"),
    (dict(thr=40, reg=0, trig=66, g30=0, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=1, trail=0), "O thr40 L66"),
    (dict(thr=30, reg=0, trig=66, g30=0, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "P thr30 L66"),
    (dict(thr=20, reg=0, trig=66, g30=0, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "Q thr20 L66"),
    (dict(thr=25, reg=0, trig=8, g30=0, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "R thr25 L8 P2Q10"),
    (dict(thr=30, reg=0, trig=8, g30=8, trig2=25, sess=0, sl=2.0, tp=10.0, hold=96, dir=1, trail=0), "S +M30 pos21<0.25"),
    (dict(thr=15, reg=3, trig=8, g30=0, trig2=25, sess=15, sl=1.5, tp=10.0, hold=48, dir=1, trail=0), "T A S15"),
    (dict(thr=30, reg=0, trig=8, g30=0, trig2=25, sess=1, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "U D S1 London"),
    (dict(thr=30, reg=0, trig=8, g30=0, trig2=25, sess=16, sl=1.5, tp=8.0, hold=96, dir=1, trail=0), "V D S16 !=21h"),
    (dict(thr=30, reg=0, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96, dir=2, trail=0), "W miroir SHORT (refute)"),
    (dict(thr=15, reg=3, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48, dir=2, trail=0), "X miroir SHORT R3"),
]


def key_of(c):
    return (f"T{c['thr']}_R{c.get('reg',0)}_D{c.get('dir',1)}_L{c.get('trig',0)}_l{c.get('g30',0)}"
            f"_t{c.get('trig2',25)}_S{c.get('sess',0)}_P{c.get('sl',2.0)}_Q{c.get('tp',8.0)}"
            f"_H{c.get('hold',96)}" + (f"_TR{c['trail']}" if c.get("trail", 0) else ""))


print("== FINALISTES (12 indices hors XAU ; entre parentheses : 13 avec XAU) ==")
for c, lab in SEL:
    k = key_of(c)
    v = S.get(k)
    if v is None:
        print(f"!! missing {k}")
        continue
    p = v.get("port_ex_xau", v["port"])
    p13 = v["port"]
    ys = p.get("years", {})
    ym = " ".join(f"{y}:{ys[y]['mean']:+.3f}({ys[y]['n']})" for y in sorted(ys))
    print(f"\n[{lab}] {k}")
    print(f"  n={p['n']} R={p['R']:+.1f} mean={p['mean']:+.4f} t={p['t']:+.2f} dd={p['dd']:.1f} R/dd={p['rdd']:.2f} "
          f"sym+={p['nsympos']}/{p['nsym']} | 13sym R={p13['R']:+.1f} mean={p13['mean']:+.4f} t={p13['t']:+.2f} dd={p13['dd']:.1f} R/dd={p13['rdd']:.2f}")
    print(f"  per-year mean/n: {ym}")
    ps = v.get("per_sym", {})
    cells = []
    for sym in ("USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR", "EUSIDXEUR",
                "ESPIDXEUR", "GBRIDXGBP", "CHEIDXCHF", "AUSIDXAUD", "JPNIDXJPY", "HKGIDXHKD", "XAUUSD"):
        if sym in ps and ps[sym].get("n", 0) > 0:
            cells.append(f"{sym}:{ps[sym]['mean']:+.3f}/{ps[sym]['n']}")
    print("  per-sym mean/n: " + " ".join(cells))

# ---------------- 24 tags
tags = []
for c, lab in SEL:
    g = dict(fam=59, look=c["trig"], look2=c["g30"], thr=c["thr"], thr2=c["trig2"],
             trend=c["reg"], volf=0, sess=c["sess"], dirn=c["dir"], atrp=14, off=0.5,
             rev=0, sl=c["sl"], tp=c["tp"], trail=c.get("trail", 0), hold=c["hold"])
    tag = tag_of(g)
    assert parse_tag(tag) is not None, tag
    assert canon_tag(tag) == tag, (tag, canon_tag(tag))
    tags.append(dict(tag=tag, label=lab, key=key_of(c)))
assert len(tags) == 24 and len(set(t["tag"] for t in tags)) == 24
json.dump(tags, open(f"{OUT}/idxw7_tags.json", "w"), indent=1)
print("\n== 24 TAGS (parse_tag OK, canon_tag == tag) ==")
for i, t in enumerate(tags, 1):
    print(f"{i:2d} {t['tag']}  # {t['label']}")
