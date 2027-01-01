#!/usr/bin/env python3
"""idxw9_report — extrait les chiffres du JSON idxw9_all.json pour la note W9."""
import json, os
RES = "C:/EAFarm/repo_agent/results"
D = json.load(open(os.path.join(RES, "idxw9_all.json")))
PFX = "F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_"


def m(r):
    return dict(n=r["n"], R=r["R"], mean=r["mean"], dd=r["dd"], rdd=r["rdd"], t=r["t"],
                y=r.get("y13_17", {}), years=r.get("years", {}), wd=r.get("worst_day_pct03", 0.0))


def lookup_pool(nm, base, code):
    pl = D["pool"][nm]
    if base in pl["trails"]:
        for r in pl["trails"][base]["rows"]:
            if r["code"] == code:
                return m(r)
    return None


# 24 tags (genes existants uniquement)
TAGS = [
    (1, "P2.50_Q8.00_TR0_H96", "control config gagnant ESPIDXEUR L10_X62_R0 (sl2.5 tp8 h96)"),
    (2, "P2.50_Q8.00_TR1227_H96", "ATR-trail 2.0xATR apres MFE>=0.5R (= id23)"),
    (3, "P1.50_Q12.00_TR1227_H48", "idem sur base sl1.5 tp12 h48"),
    (4, "P2.00_Q12.00_TR1227_H96", "idem sur base sl2.0 tp12 h96"),
    (5, "P2.50_Q8.00_TR1205_H96", "ATR-trail 1.0xATR (arme 1er tick)"),
    (6, "P1.50_Q12.00_TR1205_H48", "idem sl1.5 tp12 h48"),
    (7, "P2.00_Q12.00_TR1205_H96", "idem sl2.0 tp12 h96"),
    (8, "P2.50_Q8.00_TR7_H96", "trail 0.75R apres MFE>=0.5R (id7)"),
    (9, "P1.50_Q12.00_TR7_H48", "idem sl1.5 tp12 h48"),
    (10, "P2.00_Q12.00_TR7_H96", "idem sl2.0 tp12 h96"),
    (11, "P2.50_Q8.00_TR1106_H96", "trail 1.5x slD (kind1 P=1.5) = 1.5R"),
    (12, "P1.50_Q12.00_TR1106_H48", "idem sl1.5 tp12 h48"),
    (13, "P2.00_Q12.00_TR1106_H96", "idem sl2.0 tp12 h96"),
    (14, "P2.50_Q8.00_TR1207_H96", "ATR-trail 2.0xATR (W4 TR1207)"),
    (15, "P1.50_Q12.00_TR1207_H48", "idem sl1.5 tp12 h48"),
    (16, "P2.00_Q12.00_TR1207_H96", "idem sl2.0 tp12 h96"),
    (17, "P2.50_Q8.00_TR2603_H96", "BE-temps : SL=entree apres 8 barres (kind16 q=3)"),
    (18, "P2.50_Q8.00_TR2604_H96", "BE-temps apres 10 barres (q=4)"),
    (19, "P2.00_Q12.00_TR47_H96", "HH20 - 2xATR apres MFE>=1R (id47)"),
    (20, "P1.50_Q12.00_TR47_H48", "idem sl1.5 tp12 h48"),
    (21, "P2.00_Q12.00_TR20_H96", "ATR-trail 0.5xATR apres MFE>=0.5R (id20)"),
    (22, "P2.00_Q12.00_TR21_H96", "ATR-trail 1.0xATR apres MFE>=0.5R (id21)"),
    (23, "P2.50_Q8.00_TR1227_H48", "trail 1227 + hold48"),
    (24, "P2.50_Q8.00_TR0_H48", "hold48 seul (sans trail)"),
]

# map tag -> (A13, B13) rows
BMAP = {"P2.50_Q8.00_TR0_H96": ("sl2.5_tp8_h96", 0),
        "P2.50_Q8.00_TR1227_H96": ("sl2.5_tp8_h96", 1227),
        "P1.50_Q12.00_TR1227_H48": ("sl1.5_tp12_h48", 1227),
        "P2.00_Q12.00_TR1227_H96": ("sl2.0_tp12_h96", 1227),
        "P2.50_Q8.00_TR1205_H96": ("sl2.5_tp8_h96", 1205),
        "P1.50_Q12.00_TR1205_H48": ("sl1.5_tp12_h48", 1205),
        "P2.00_Q12.00_TR1205_H96": ("sl2.0_tp12_h96", 1205),
        "P2.50_Q8.00_TR7_H96": ("sl2.5_tp8_h96", 7),
        "P1.50_Q12.00_TR7_H48": ("sl1.5_tp12_h48", 7),
        "P2.00_Q12.00_TR7_H96": ("sl2.0_tp12_h96", 7),
        "P2.50_Q8.00_TR1106_H96": ("sl2.5_tp8_h96", 1106),
        "P1.50_Q12.00_TR1106_H48": ("sl1.5_tp12_h48", 1106),
        "P2.00_Q12.00_TR1106_H96": ("sl2.0_tp12_h96", 1106),
        "P2.50_Q8.00_TR1207_H96": ("sl2.5_tp8_h96", 1207),
        "P1.50_Q12.00_TR1207_H48": ("sl1.5_tp12_h48", 1207),
        "P2.00_Q12.00_TR1207_H96": ("sl2.0_tp12_h96", 1207),
        "P2.50_Q8.00_TR2603_H96": ("sl2.5_tp8_h96", 2603),
        "P2.50_Q8.00_TR2604_H96": ("sl2.5_tp8_h96", 2604),
        "P2.00_Q12.00_TR47_H96": ("sl2.0_tp12_h96", 47),
        "P1.50_Q12.00_TR47_H48": ("sl1.5_tp12_h48", 47),
        "P2.00_Q12.00_TR20_H96": ("sl2.0_tp12_h96", 20),
        "P2.00_Q12.00_TR21_H96": ("sl2.0_tp12_h96", 21),
        "P2.50_Q8.00_TR1227_H48": None,
        "P2.50_Q8.00_TR0_H48": None}

print("| # | tag (prefixe F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_) | description | A13 n/R/dd/rdd/t | B13 n/R/dd/rdd/t |")
print("|---:|---|---|---|---|")
for i, sfx, desc in TAGS:
    a = b = None
    if BMAP.get(sfx) is not None:
        bn, code = BMAP[sfx]
        a = lookup_pool("A13", bn, code)
        b = lookup_pool("B13", bn, code)
    else:
        ex = "hold48_ses" if sfx == "P2.50_Q8.00_TR0_H48" else "tr1227_hold48"
        a = m(D["pool"]["A13"]["exits"][ex])
        b = m(D["pool"]["B13"]["exits"][ex])
    fmt = lambda r: "%d / %+.1f / %.1f / %.2f / %+.2f" % (r["n"], r["R"], r["dd"], r["rdd"], r["t"]) if r else "-"
    print("| %d | `%s` | %s | %s | %s |" % (i, sfx, desc, fmt(a), fmt(b)))

print("\n## per-year (R) configs cles")
keys = [
    ("A13 base sl2.5 tp8 h96", "A13", "sl2.5_tp8_h96", 0),
    ("A13 tr1227", "A13", "sl2.5_tp8_h96", 1227),
    ("A13 tr1205", "A13", "sl2.5_tp8_h96", 1205),
    ("A13 tr1106 sl1.5 tp12 h48", "A13", "sl1.5_tp12_h48", 1106),
    ("A13 tr1207 sl1.5 tp12 h48", "A13", "sl1.5_tp12_h48", 1207),
    ("B13 base sl2.5 tp8 h96", "B13", "sl2.5_tp8_h96", 0),
    ("B13 tr54 sl1.5 tp12 h48", "B13", "sl1.5_tp12_h48", 54),
    ("B13 tr1205 sl1.5 tp12 h48", "B13", "sl1.5_tp12_h48", 1205),
    ("B13 tr54 sl2.5 tp8 h96", "B13", "sl2.5_tp8_h96", 54),
    ("B13 id20 sl2.0 tp12 h96", "B13", "sl2.0_tp12_h96", 20),
]
for lab, nm, bn, code in keys:
    r = lookup_pool(nm, bn, code)
    yrs = r["years"]
    print("%-28s total n=%d R=%+.1f dd=%.1f rdd=%.2f | %s" % (
        lab, r["n"], r["R"], r["dd"], r["rdd"],
        " ".join("%d:%+.1f(n%d)" % (int(y), yrs[y]["R"], yrs[y]["n"]) for y in sorted(yrs, key=lambda x:int(x)))))

print("\n## W9 nouveaux codes 48..57 (pools)")
for nm in ("A13", "B13"):
    for bn in ("sl2.5_tp8_h96", "sl1.5_tp12_h48", "sl2.0_tp12_h96"):
        pl = D["pool"][nm]["trails"][bn]
        rows = {r["code"]: r for r in pl["rows"]}
        base = m(pl["base"])
        print("%s %-16s base R=%+.1f rdd=%.2f | " % (nm, bn, base["R"], base["rdd"]), end="")
        for c in (48, 49, 50, 51, 52, 53, 54, 55, 56, 57):
            r = rows.get(c)
            if r:
                print("tr%d: R%+.0f/%.2f " % (c, r["R"], r["rdd"]), end="")
        print()
EOF = None
