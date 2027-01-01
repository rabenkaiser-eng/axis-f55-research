#!/usr/bin/env python3
"""idxw7_run — driver de la grille W7 (famille TREND / expansion ATR H4 sur indices).

usage: python idxw7_run.py s1|s2|s3
  s1 : 5 indices coeur, grille seuil ATR H4 x regime EMA x direction (sorties fixes)
  s2 : finalistes s1, grille hold x SL x TP x declencheurs/session
  s3 : finalistes sur 13 marches (per-year, R/dd, t, n, par symbole)
"""
import os, json, sys, time
import numpy as np
import idxw7_engine as E

OUT = "C:/EAFarm/repo_agent/results"


def cfg_key(cfg):
    return (f"T{cfg['thr']}_R{cfg.get('reg',0)}_D{cfg.get('dir',1)}"
            f"_L{cfg.get('trig',0)}_l{cfg.get('g30',0)}_t{cfg.get('trig2',25)}"
            f"_S{cfg.get('sess',0)}_P{cfg.get('sl',2.0)}_Q{cfg.get('tp',8.0)}_H{cfg.get('hold',96)}")


def year_of_epoch(ts):
    return (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)


def port_stats(rows):
    """rows = list of (ts_entry, rr, sym) ; trie par temps d'entree."""
    if not rows:
        return dict(n=0, R=0.0, mean=0.0, t=0.0, dd=0.0, rdd=0.0, years={}, nsym=0, nsympos=0)
    rows.sort(key=lambda z: (z[0], z[1]))
    ts = np.array([r[0] for r in rows], dtype=np.int64)
    rr = np.array([r[1] for r in rows], dtype=np.float64)
    yrs = year_of_epoch(ts)
    n = len(rr); tot = float(rr.sum()); mean = tot / n
    sd = float(rr.std(ddof=1)) if n > 1 else 0.0
    tstat = (mean / (sd / np.sqrt(n))) if sd > 0 else 0.0
    eq = np.cumsum(rr)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    dd = float(np.max(peak - eq)); dd = max(dd, 0.0)
    years = {}
    for y in (2012, 2013, 2014, 2015, 2016, 2017):
        m = yrs == y
        if m.sum() > 0:
            years[str(y)] = dict(n=int(m.sum()), R=round(float(rr[m].sum()), 2),
                                 mean=round(float(rr[m].mean()), 4))
    syms = set(r[2] for r in rows)
    # symboles positifs
    sp = {}
    for r in rows:
        sp.setdefault(r[2], []).append(r[1])
    npos = sum(1 for k, v in sp.items() if sum(v) > 0)
    per_sym_R = {k: round(float(sum(v)), 2) for k, v in sp.items()}
    return dict(n=int(n), R=round(tot, 2), mean=round(mean, 4), t=round(tstat, 3),
                dd=round(dd, 3), rdd=round(tot / dd, 2) if dd > 1e-9 else 0.0,
                years=years, nsym=len(syms), nsympos=npos, per_sym_R=per_sym_R)


def run(syms, cfgs, tag, outfile, verbose=True):
    acc = {cfg_key(c): dict(cfg=c, rows=[], per_sym={}) for c in cfgs}
    t0 = time.time()
    for sym in syms:
        d = E.build_sym(sym)
        for cfg in cfgs:
            key = cfg_key(cfg)
            sig = E.build_signal(d, cfg)
            side = -1 if cfg.get("dir", 1) == 2 else 1
            rr, s, x = E.simulate(d, sig, cfg["sl"], cfg["tp"], cfg["hold"], side)
            if len(s) == 0:
                acc[key]["per_sym"][sym] = dict(n=0)
                continue
            te = d["t"][s]
            a = acc[key]
            msk = te >= 1356998400          # fenetre 2013-01-01..2017-12-31
            rr = rr[msk]; te = te[msk]
            if len(rr) == 0:
                acc[key]["per_sym"][sym] = dict(n=0)
                continue
            for k in range(len(rr)):
                a["rows"].append((int(te[k]), float(rr[k]), sym))
            yrs = year_of_epoch(te)
            ys = {}
            for y in np.unique(yrs):
                m = yrs == y
                ys[str(int(y))] = dict(n=int(m.sum()), R=round(float(rr[m].sum()), 2),
                                       mean=round(float(rr[m].mean()), 4))
            a["per_sym"][sym] = dict(n=int(len(rr)), R=round(float(rr.sum()), 2),
                                     mean=round(float(rr.mean()), 4), years=ys)
        if verbose:
            print(f"[{tag}] {sym} n={d['n']} ({time.time()-t0:.1f}s)", flush=True)
        del d
    out = {}
    for key, a in acc.items():
        ps = port_stats(a["rows"])
        d = dict(cfg=a["cfg"], port=ps, per_sym=a["per_sym"])
        if any(r[2] == "XAUUSD" for r in a["rows"]) and len(syms) > 5:
            d["port_ex_xau"] = port_stats([r for r in a["rows"] if r[2] != "XAUUSD"])
        out[key] = d
    json.dump(out, open(outfile, "w"), indent=1)
    if verbose:
        print(f"[{tag}] wrote {outfile} ({len(out)} configs, {time.time()-t0:.1f}s)", flush=True)
    return out


def show(rows, keyfn=lambda k, v: True, sortkey="R", n=25, excess=True, ctrl=None):
    items = []
    for k, v in rows.items():
        if not keyfn(k, v): continue
        p = v["port"]
        items.append((k, p))
    items.sort(key=lambda kv: -kv[1][sortkey])
    for k, p in items[:n]:
        ex = ""
        if excess and ctrl is not None:
            c = ctrl
            ys = p.get("years", {}); yc = c.get("years", {})
            diffs = [ys[y]["mean"] - yc[y]["mean"] for y in ys if y in yc]
            pos = sum(1 for x in diffs if x > 0)
            ex = f" exY%={pos}/{len(diffs)} exMean={np.mean(diffs):+.3f}" if diffs else ""
        print(f"{k:48s} n={p['n']:6d} R={p['R']:+9.1f} m={p['mean']:+.3f} t={p['t']:+6.2f} "
              f"dd={p['dd']:6.1f} rdd={p['rdd']:+6.2f} sym={p.get('nsympos',0)}/{p.get('nsym',0)}{ex}")


def show2(out, filt, ctrl_key=None, n=30, sortkey="R"):
    items = []
    for k, v in out.items():
        if not filt(v["cfg"]): continue
        items.append((k, v["port"]))
    items.sort(key=lambda kv: -kv[1][sortkey])
    for k, p in items[:n]:
        ys = p.get("years", {})
        ym = " ".join(f"{y}:{ys[y]['mean']:+.3f}/{ys[y]['n']}" for y in sorted(ys))
        print(f"{k:58s} n={p['n']:6d} R={p['R']:+8.1f} m={p['mean']:+.3f} t={p['t']:+6.2f} "
              f"dd={p['dd']:6.1f} rdd={p['rdd']:+6.2f} sym={p['nsympos']}/{p['nsym']} | {ym}")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "s1"
    if stage == "s1":
        cfgs = []
        for thr in (-100, 0, 5, 10, 15, 20, 30):
            for reg in (0, 2, 3, 4, 5, 6, 7):
                for dirn in (1, 2):
                    cfgs.append(dict(thr=thr, reg=reg, dir=dirn, trig=0, g30=0, trig2=25,
                                     sess=0, sl=2.0, tp=8.0, hold=96))
        out = run(E.SYMS_CORE, cfgs, "s1", f"{OUT}/idxw7_s1.json")
        print("\n== TOP LONG (R) ==")
        show(out, lambda k, v: v["cfg"]["dir"] == 1, n=15,
             ctrl=out.get("T-100_R0_D1_L0_l0_t25_S0_P2.0_Q8.0_H96", {}).get("port"))
        print("\n== TOP SHORT (R) ==")
        show(out, lambda k, v: v["cfg"]["dir"] == 2, n=15,
             ctrl=out.get("T-100_R0_D2_L0_l0_t25_S0_P2.0_Q8.0_H96", {}).get("port"))
        print("\n== CONTROLS ==")
        for k, v in out.items():
            if v["cfg"]["thr"] <= -100:
                print(k, v["port"])
    elif stage == "s2":
        # grille exits pour la branche LONG trend (ATR H4 haut), reg 0 et 3
        cfgs = []
        for thr in (15, 20, 30, 40):
            for reg in (0, 3):
                for sl in (1.5, 2.0, 2.5):
                    for tp in (4.0, 8.0, 10.0):
                        for hold in (48, 96, 288, 576):
                            cfgs.append(dict(thr=thr, reg=reg, dir=1, trig=0, g30=0, trig2=25,
                                             sess=0, sl=sl, tp=tp, hold=hold))
        out = run(E.SYMS_CORE, cfgs, "s2", f"{OUT}/idxw7_s2.json")
        print("\n== S2 top R ==")
        show2(out, lambda c: True, n=25)
        print("\n== S2 top R/DD ==")
        show2(out, lambda c: c["hold"] == 96, n=15, sortkey="rdd")
    elif stage == "s4":
        # grille de seuils + controles (thr=-100) + declencheurs M5 + regime, 13 marches
        exits = [dict(sl=1.5, tp=10.0, hold=48), dict(sl=1.5, tp=8.0, hold=96), dict(sl=2.0, tp=10.0, hold=96)]
        cfgs = []
        for ex in exits:
            for thr in (-100, 5, 10, 15, 20, 25, 30, 40):
                for trig in (0, 8, 66):
                    for reg in (0, 3):
                        if reg == 3 and thr not in (15, 30): continue
                        if reg == 3 and trig == 66: continue
                        c = dict(thr=thr, reg=reg, dir=1, trig=trig, g30=0, trig2=25, sess=0)
                        c.update(ex); cfgs.append(c)
            # gates M30 sur la meilleure base
            for g30 in (1, 8, 65, 9):
                c = dict(thr=30, reg=0, dir=1, trig=8, g30=g30, trig2=25, sess=0)
                c.update(ex); cfgs.append(c)
                c = dict(thr=15, reg=3, dir=1, trig=8, g30=g30, trig2=25, sess=0)
                c.update(ex); cfgs.append(c)
        # shorts (miroir) sur 2 bases
        for ex in exits[:2]:
            for thr in (15, 30):
                for reg in (0, 3):
                    c = dict(thr=thr, reg=reg, dir=2, trig=8, g30=0, trig2=25, sess=0)
                    c.update(ex); cfgs.append(c)
        out = run(E.SYMS_ALL, cfgs, "s4", f"{OUT}/idxw7_s4.json")
        print("\n== S4 grille de seuils (ex-XAU 12 indices) ==")
        for ex in exits:
            print(f"\n-- exit P{ex['sl']} Q{ex['tp']} H{ex['hold']} --")
            items = [(k, v) for k, v in out.items() if v["cfg"]["dir"] == 1 and v["cfg"]["reg"] == 0
                     and v["cfg"]["g30"] == 0 and v["cfg"]["sl"] == ex["sl"] and v["cfg"]["tp"] == ex["tp"]
                     and v["cfg"]["hold"] == ex["hold"]]
            items.sort(key=lambda kv: (kv[1]["cfg"]["trig"], -kv[1]["cfg"]["thr"]))
            for k, v in items:
                p12 = v.get("port_ex_xau", v["port"])
                ys = p12.get("years", {})
                ym = " ".join(f"{y}:{ys[y]['mean']:+.3f}" for y in sorted(ys))
                print(f"{k:56s} n={p12['n']:6d} R={p12['R']:+8.1f} m={p12['mean']:+.3f} t={p12['t']:+6.2f} dd={p12['dd']:6.1f} rdd={p12['rdd']:+5.2f} sym={p12['nsympos']:2d}/{p12['nsym']} | {ym}")
        print("\n== S4 regime R3 + gates M30 (ex-XAU) ==")
        for k, v in out.items():
            c = v["cfg"]
            if c["reg"] != 3 and c["g30"] == 0: continue
            if c["dir"] != 1: continue
            p12 = v.get("port_ex_xau", v["port"])
            ys = p12.get("years", {})
            ym = " ".join(f"{y}:{ys[y]['mean']:+.3f}" for y in sorted(ys))
            print(f"{k:56s} n={p12['n']:6d} R={p12['R']:+8.1f} m={p12['mean']:+.3f} t={p12['t']:+6.2f} dd={p12['dd']:6.1f} rdd={p12['rdd']:+5.2f} sym={p12['nsympos']:2d}/{p12['nsym']} | {ym}")
        print("\n== S4 SHORTS (ex-XAU) ==")
        for k, v in out.items():
            c = v["cfg"]
            if c["dir"] != 2: continue
            p12 = v.get("port_ex_xau", v["port"])
            print(f"{k:56s} n={p12['n']:6d} R={p12['R']:+8.1f} m={p12['mean']:+.3f} t={p12['t']:+6.2f} dd={p12['dd']:6.1f} rdd={p12['rdd']:+5.2f} sym={p12['nsympos']:2d}/{p12['nsym']}")
    elif stage == "s3":
        # triggers M5 / M30 / sessions sur les 2-3 meilleures bases (parametre via json)
        import itertools
        bases = json.load(open(f"{OUT}/idxw7_s3_bases.json"))
        cfgs = []
        for b in bases:
            for trig in (0, 5, 8, 12, 66):
                for sess in (0, 1, 2, 15, 16):
                    c = dict(b); c.update(trig=trig, g30=b.get("g30", 0), sess=sess)
                    cfgs.append(c)
        out = run(E.SYMS_ALL, cfgs, "s3", f"{OUT}/idxw7_s3.json")
        print("\n== S3 top R (13 sym, trig=0) ==")
        show2(out, lambda c: c["trig"] == 0, n=15)
        print("\n== S3 top R ex-XAU (12 indices, trig=0) ==")
        for k, v in sorted(out.items(), key=lambda kv: -kv[1].get("port_ex_xau", {}).get("R", -1e9)):
            if v["cfg"]["trig"] != 0: continue
            p12 = v.get("port_ex_xau")
            if not p12: continue
            ys = p12.get("years", {})
            ym = " ".join(f"{y}:{ys[y]['mean']:+.3f}" for y in sorted(ys))
            print(f"{k:58s} n={p12['n']:6d} R={p12['R']:+8.1f} m={p12['mean']:+.3f} t={p12['t']:+6.2f} dd={p12['dd']:6.1f} rdd={p12['rdd']:+6.2f} sym={p12['nsympos']}/{p12['nsym']} | {ym}")
        print("\n== S3 top R ex-XAU (triggers!=0) ==")
        items=[(k,v) for k,v in out.items() if v["cfg"]["trig"]!=0 and v.get("port_ex_xau")]
        items.sort(key=lambda kv: -kv[1]["port_ex_xau"]["R"])
        for k,v in items[:20]:
            p12=v["port_ex_xau"]; ys=p12.get("years",{})
            ym=" ".join(f"{y}:{ys[y]['mean']:+.3f}" for y in sorted(ys))
            print(f"{k:58s} n={p12['n']:6d} R={p12['R']:+8.1f} m={p12['mean']:+.3f} t={p12['t']:+6.2f} dd={p12['dd']:6.1f} rdd={p12['rdd']:+6.2f} sym={p12['nsympos']}/{p12['nsym']} | {ym}")
