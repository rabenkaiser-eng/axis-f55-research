#!/usr/bin/env python3
"""idxw7_trail — test des trails EA ids 1..15 sur les 2 meilleures bases W7, 13 marches."""
import json, time
import numpy as np
import idxw7_engine as E
from idxw7_run import port_stats, year_of_epoch, cfg_key

OUT = "C:/EAFarm/repo_agent/results"
BASES = [
    dict(thr=15, reg=3, dir=1, trig=8, g30=65, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48),
    dict(thr=30, reg=0, dir=1, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=8.0, hold=96),
    dict(thr=15, reg=3, dir=1, trig=8, g30=0, trig2=25, sess=0, sl=1.5, tp=10.0, hold=48),
]
TRAILS = [0, 1, 5, 13, 14]
res = {}
t0 = time.time()
for sym in E.SYMS_ALL:
    d = E.build_sym(sym)
    for b in BASES:
        sig = E.build_signal(d, b)
        for tr in TRAILS:
            if tr == 0:
                rr, s, x = E.simulate(d, sig, b["sl"], b["tp"], b["hold"], 1)
            else:
                rr, s, x = E.simulate_trail(d, sig, b["sl"], b["tp"], b["hold"], 1, tr)
            if len(s) == 0: continue
            te = d["t"][s]
            msk = te >= 1356998400
            rr = rr[msk]; te = te[msk]; s = s[msk]; x = x[msk]
            key = f"{cfg_key(b)}_TR{tr}"
            a = res.setdefault(key, dict(cfg=dict(b, trail=tr), rows=[], per_sym={}))
            for k in range(len(rr)):
                a["rows"].append((int(te[k]), float(rr[k]), sym))
            yrs = year_of_epoch(te)
            a["per_sym"][sym] = dict(n=int(len(rr)), R=round(float(rr.sum()), 2),
                                     mean=round(float(rr.mean()), 4),
                                     years={str(int(y)): dict(n=int((yrs == y).sum()),
                                                              R=round(float(rr[yrs == y].sum()), 2),
                                                              mean=round(float(rr[yrs == y].mean()), 4))
                                            for y in np.unique(yrs)})
    print(f"[trail] {sym} ({time.time()-t0:.1f}s)", flush=True)
    del d
out = {}
for k, a in res.items():
    out[k] = dict(cfg=a["cfg"], port=port_stats(a["rows"]),
                  port_ex_xau=port_stats([r for r in a["rows"] if r[2] != "XAUUSD"]),
                  per_sym=a["per_sym"])
json.dump(out, open(f"{OUT}/idxw7_trail.json", "w"), indent=1)
print("\n== TRAIL (ex-XAU 12 indices) ==")
for k, v in out.items():
    p = v["port_ex_xau"]; ys = p.get("years", {})
    ym = " ".join(f"{y}:{ys[y]['mean']:+.3f}" for y in sorted(ys))
    print(f"{k:62s} n={p['n']:6d} R={p['R']:+8.1f} m={p['mean']:+.3f} t={p['t']:+6.2f} dd={p['dd']:6.1f} rdd={p['rdd']:+5.2f} sym={p['nsympos']:2d}/{p['nsym']} | {ym}")
