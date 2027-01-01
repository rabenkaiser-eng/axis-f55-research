#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""idxm3_rdd.py -- proxy R/dd par symbole (trades non-chevauchants, forward R, sans SL/TP/spread)."""
import json, os
import numpy as np

ROOT = "C:/EAFarm"
OUT = ROOT + "/repo_agent/work_idxm3"
RES = ROOT + "/repo_agent/results"
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "GBRIDXGBP",
        "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR", "ITAIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD", "XAGUSD"]

rules = json.load(open(RES + "/idxm3_rules24.json"))
for _r in rules:
    _r.pop("rdd", None)
pat_names = json.load(open(OUT + "/pattern_names.json"))
sel_names = json.load(open(OUT + "/sel_names.json"))
sel_idx = [pat_names.index(s) for s in sel_names]

# precharger les bits des 30 patterns selectionnes pour chaque (sym, win) puis appliquer les regles
res = []
for ri, r in enumerate(rules):
    parts = r["name"].split("&")
    pos = sorted(sel_names.index(p) for p in parts)
    h = r["h"]; dr = r["dir"]
    out = {}
    for wi, win in enumerate(("C", "post")):
        rdds = []; rtot = 0.0; ntot = 0; dds = 0.0
        for sym in SYMS:
            p = OUT + "/%s_%s.npz" % (sym, win)
            if not os.path.exists(p):
                continue
            z = np.load(p)
            lo, hi = z["lo"], z["hi"]
            m = np.ones(len(lo), dtype=bool)
            for pp in pos:
                k = sel_idx[pp]
                if k < 64:
                    m &= ((lo >> np.uint64(k)) & np.uint64(1)).astype(bool)
                else:
                    m &= ((hi >> np.uint64(k - 64)) & np.uint64(1)).astype(bool)
            R = z["R12"] if h == 12 else (z["R48"] if h == 48 else z["R96"])
            Rv = R[m].astype(np.float64)
            Rv = Rv[np.isfinite(Rv)]
            if Rv.size < 5:
                continue
            tr = dr * Rv
            cum = np.cumsum(tr)
            peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
            dd = float(np.max(peak - cum))
            tot = float(cum[-1])
            rtot += tot; ntot += len(tr); dds += dd
            if dd > 0 and tot > 0:
                rdds.append(tot / dd)
            elif tot > 0:
                rdds.append(tot)
            del z
        out[win] = dict(n=ntot, totalR=rtot, sumDD=dds,
                        rdd_med=float(np.median(rdds)) if rdds else 0.0,
                        rdd_pool=float(rtot / dds) if dds > 0 else 0.0,
                        nsym_pos=len(rdds), meanR=(rtot / ntot if ntot else 0.0))
    r["rdd"] = out
    print("%2d %-44s %s | C: n=%6d R=%+8.2f dd=%6.2f R/dd med=%5.2f pool=%5.2f | P: n=%6d R=%+8.2f dd=%6.2f med=%5.2f pool=%5.2f" % (
        ri + 1, r["name"], "L" if dr > 0 else "S",
        out["C"]["n"], out["C"]["totalR"], out["C"]["sumDD"], out["C"]["rdd_med"], out["C"]["rdd_pool"],
        out["post"]["n"], out["post"]["totalR"], out["post"]["sumDD"], out["post"]["rdd_med"], out["post"]["rdd_pool"]))

json.dump(rules, open(RES + "/idxm3_rules24.json", "w"), indent=1)
print("saved")
