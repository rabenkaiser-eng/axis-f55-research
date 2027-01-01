#!/usr/bin/env python3
"""idxw9_study — W9 exit/risk sweep sur indices M5 (fenetre C : fills 2012-2017).

Sorties : repo_agent/results/idxw9_*.json
Etapes (1 process, numpy, RAM ~<= 700 Mo) :
  1. A ESPIDXEUR : screen de tous les codes InpTrail portes (1..47 + 1000+c + W9 48..52)
     sur 3 bases sl/tp/hold.
  2. sorties alternatives : session switch, sortie horaire, retour EMA, hold.
  3. pool A13 (L10+X62 sur 13 indices) et B13 (porte H4 look=10 transition sur 13 indices) :
     baseline + shortlist trail + exits + sizing.
  4. sizing par volatilite (ATR / moyenne 288) et frein de serie de pertes.
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idxw9_engine as S

RES = os.path.join(S.BASE, "repo_agent", "results")


def trail_label(t):
    t = int(t)
    if 1 <= t <= 47:
        return "id%d" % t
    if 48 <= t <= 52:
        return {48: "W9_ATR3.0", 49: "W9_ATR2.5", 50: "W9_ATR1.2", 51: "W9_ATR1.5", 52: "W9_ATR2.2"}[t]
    if 53 <= t <= 57:
        return {53: "W9_BE8+ATR2.0", 54: "W9_BE8+ATR1.0", 55: "W9_BE8+ATR2.5",
                56: "W9_BE8+slD1.0", 57: "W9_BE8+ATR3.0"}[t]
    c = t - 1000
    kind = c // 100; ai = (c // 10) % 10; pi = c % 10
    A_ = S.AV[ai] if ai < 6 else 0.5
    Pv = S.PV[pi] if pi < 8 else 0.5
    kk = {1: "slD-trail", 2: "ATR-trail", 3: "%peak", 4: "EMA10", 5: "EMA200", 6: "SMA10",
          7: "BBup", 8: "EMA10-P*ATR", 12: "HH20-P*ATR", 13: "LL-N", 14: "BE", 15: "entry+q*slD",
          16: "timeBE"}.get(kind, "k%d" % kind)
    return "k%d_%s_A%.2f_P%.2f" % (kind, kk, A_, Pv)


def code_list():
    out = []
    out += [t for t in range(1, 48) if t not in (33, 34, 35, 39, 40, 41, 42, 43, 44)]
    for a in (0, 2, 3):
        for q in range(8):
            out.append(1000 + 200 + a * 10 + q)
    for a in (1, 4, 5):
        for q in (3, 5, 6, 7):
            out.append(1000 + 200 + a * 10 + q)
    for a in (0, 2):
        for q in (3, 5, 6, 7):
            out.append(1000 + 100 + a * 10 + q)
    for a in (3,):
        for q in range(8):
            out.append(1000 + 100 + a * 10 + q)
    for a in range(6):
        out.append(1000 + 1400 + a * 10 + 0)          # BE apres A
    for a in (0, 2):
        for q in (2, 4, 6):
            out.append(1000 + 1500 + a * 10 + q)      # entry + q*0.25*slD apres A
            out.append(1000 + 800 + a * 10 + q)       # EMA10 - P*ATR
            out.append(1000 + 1200 + a * 10 + q)      # HH20 - P*ATR
            out.append(1000 + 300 + a * 10 + q)       # %peak
    for q in (1, 3, 5):
        out.append(1000 + 1300 + 0 * 10 + q)          # LL -(q+1)*5
    for kind in (4, 5, 6, 7):
        for a in range(6):
            out.append(1000 + kind * 100 + a * 10 + 0)
    for q in (1, 2, 3, 4):
        out.append(1000 + 1600 + 0 * 10 + q)          # time BE
    out += [48, 49, 50, 51, 52, 53, 54, 55, 56, 57]   # W9 nouveaux codes
    return sorted(set(out))


def ev_cfg(P, sl, tp, hold, trail=0, session="template", ema_exit=None,
           hour_exit=None, size_fn=None, with_keep=False):
    res = S.sim_config(P, sl, tp, hold, trail=trail, session=session,
                       ema_exit=ema_exit, hour_exit=hour_exit)
    keep = S.sequential(P["ev"], res["exit_j"])
    r = res["rr"][keep]
    y = S.yr_of(P["t_ev"][keep])
    if size_fn is not None:
        r = r * size_fn(P, keep, r)
    st = S.stats(r, y)
    # pire journee (approx : date du signal), en % a 0.30%/R
    day = (P["t_ev"][keep].astype(np.int64) // 86400)
    if len(day):
        ud, inv = np.unique(day, return_inverse=True)
        dsum = np.bincount(inv, weights=r)
        st["worst_day_pct03"] = round(float(dsum.min()) * 0.30, 3)
    else:
        st["worst_day_pct03"] = 0.0
    if with_keep:
        return st, keep, res
    return st


def z(P, sl, tp, hold, trail=0, session="template", ema_exit=None, hour_exit=None):
    return ev_cfg(P, sl, tp, hold, trail=trail, session=session, ema_exit=ema_exit, hour_exit=hour_exit)


def z_multi(Ps, sl, tp, hold, trail=0, session="template", ema_exit=None, hour_exit=None, size_fn=None):
    """1 position a la fois PAR SYMBOLE (comme le EA), puis trades pooled par date de signal."""
    rs = []; ts = []
    for P in Ps:
        res = S.sim_config(P, sl, tp, hold, trail=trail, session=session,
                           ema_exit=ema_exit, hour_exit=hour_exit)
        keep = S.sequential(P["ev"], res["exit_j"])
        r = res["rr"][keep]
        if size_fn is not None:
            r = r * size_fn(P, keep, r)
        rs.append(r); ts.append(P["t_ev"][keep])
    r = np.concatenate(rs) if rs else np.array([])
    t = np.concatenate(ts) if ts else np.array([])
    if len(r) == 0:
        return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, dd_pct03=0.0,
                    years={}, y13_17=dict(n=0, R=0.0, dd=0.0, rdd=0.0), worst_day_pct03=0.0)
    o = np.argsort(t, kind="mergesort")
    r = r[o]; t = t[o]
    y = S.yr_of(t)
    st = S.stats(r, y)
    day = (t.astype(np.int64) // 86400)
    ud, inv = np.unique(day, return_inverse=True)
    st["worst_day_pct03"] = round(float(np.bincount(inv, weights=r).min()) * 0.30, 3)
    return st


# ------------------------------------------------------------------ main
def main():
    t00 = time.time()
    outp = {}
    # ---------- 1. ESPIDXEUR A : screen trails
    feat, evA, evB = S.build_symbol("ESPIDXEUR")
    PA = S.build_paths(feat, evA, maxk=576)
    PB_esp = S.build_paths(feat, evB, maxk=576)
    del feat
    bases = {"B0_sl2.5_tp8_h96": (2.5, 8.0, 96),
             "B1_sl1.5_tp12_h48": (1.5, 12.0, 48),
             "B2_sl2.0_tp12_h144": (2.0, 12.0, 144)}
    codes = code_list()
    print("== scan trails set A ESPIDXEUR : %d codes x %d bases" % (len(codes), len(bases)), flush=True)
    scanA = {}
    for bn, (sl, tp, hd) in bases.items():
        base = z(PA, sl, tp, hd, trail=0)
        rows = []
        for c in codes:
            st = z(PA, sl, tp, hd, trail=c)
            rows.append(dict(code=int(c), label=trail_label(c), **st))
        rows.sort(key=lambda r: (-(r["rdd"] if r["rdd"] < 900 else 999)))
        scanA[bn] = dict(base=base, top_rdd=rows[:20],
                         top_y13=[r for r in sorted(rows, key=lambda r: -r["y13_17"]["R"])[:12]],
                         rows=rows)
        print("  %s base n=%d R=%.2f dd=%.2f rdd=%.2f | best rdd: %s n=%d R=%.2f rdd=%.2f" % (
            bn, base["n"], base["R"], base["dd"], base["rdd"],
            rows[0]["label"], rows[0]["n"], rows[0]["R"], rows[0]["rdd"]), flush=True)
    outp["scanA"] = scanA
    json.dump(outp, open(os.path.join(RES, "idxw9_trailA.json"), "w"))

    # ---------- 2. exits/session/hold sur A ESPIDXEUR (baseline sl2.5 tp8 h96 et sl1.5 tp12 h48)
    print("== exits set A", flush=True)
    exh = {}
    for bn, (sl, tp, hd) in (("sl2.5_tp8_h96", (2.5, 8.0, 96)), ("sl1.5_tp12_h48", (1.5, 12.0, 48))):
        d = {}
        d["template"] = z(PA, sl, tp, hd, session="template")
        d["none_overnight"] = z(PA, sl, tp, hd, session="none")
        d["crossed_only"] = z(PA, sl, tp, hd, session="crossed")
        d["sameday_only"] = z(PA, sl, tp, hd, session="sameday")
        for H in (18, 19, 20, 21, 22, 23):
            d["hour%d" % H] = z(PA, sl, tp, hd, session="none", hour_exit=H)
        for e in ("ema10", "ema20", "ema50", "ema200"):
            d["ret_" + e] = z(PA, sl, tp, hd, session="template", ema_exit=e)
        for H in (24, 48, 96, 144, 288, 576):
            d["hold%d" % H] = ev_cfg(PA, sl, tp, H, session="none")
            d["hold%d_ses" % H] = ev_cfg(PA, sl, tp, H, session="template")
        exh[bn] = d
    outp["exitsA"] = exh
    json.dump(outp, open(os.path.join(RES, "idxw9_trailA.json"), "w"))

    # ---------- 3. sizing sur A ESPIDXEUR (baseline + meilleur trail 1207)
    print("== sizing set A", flush=True)
    szA = {}
    for bn, (sl, tp, hd, tr) in (("base_tr0", (2.5, 8.0, 96, 0)), ("trail1207", (2.5, 8.0, 96, 1207))):
        d = {"none": ev_cfg(PA, sl, tp, hd, trail=tr)}
        for p, fl in ((0.5, 0.5), (1.0, 0.5), (0.5, 0.3), (1.0, 0.3)):
            d["invvol_p%.1f_f%.1f" % (p, fl)] = ev_cfg(
                PA, sl, tp, hd, trail=tr,
                size_fn=lambda P, keep, r, p=p, fl=fl: S.sizing_vec(P, keep, r, None, kind="invvol", p=p, floor=fl, cap=1.0))
        d["vol_shock_1.25_fl0.5"] = ev_cfg(
            PA, sl, tp, hd, trail=tr,
            size_fn=lambda P, keep, r: S.sizing_vec(P, keep, r, None, kind="vol_shock", floor=0.5, cap=1.25))
        d["dd_brake_fl0.5"] = ev_cfg(
            PA, sl, tp, hd, trail=tr,
            size_fn=lambda P, keep, r: S.sizing_vec(P, keep, r, None, kind="dd_brake", floor=0.5))
        szA[bn] = d
    outp["sizingA"] = szA
    json.dump(outp, open(os.path.join(RES, "idxw9_trailA.json"), "w"))
    print("  A stage %.0fs" % (time.time() - t00), flush=True)

    # ---------- 4. pool A13 + B13 (13 indices, 1 position par symbole puis trades pooled)
    print("== build pools 13 indices", flush=True)
    PAs = []; PBs = []
    for sym in S.SYMS:
        feat, eA, eB = S.build_symbol(sym)
        PAs.append(S.build_paths(feat, eA, maxk=288))
        PBs.append(S.build_paths(feat, eB, maxk=576))
        del feat
        print("  built", sym, len(eA), len(eB), "%.0fs" % (time.time() - t00), flush=True)
    nA = sum(p["m"] for p in PAs); nB = sum(p["m"] for p in PBs)
    print("  pooled A13 events=%d B13 events=%d" % (nA, nB), flush=True)

    short = []
    for r in scanA["B0_sl2.5_tp8_h96"]["top_rdd"][:12]:
        short.append(r["code"])
    for r in scanA["B0_sl2.5_tp8_h96"]["top_y13"][:8]:
        short.append(r["code"])
    short += [0, 1205, 1207, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 47, 45, 16, 20, 21, 22, 23, 2603, 2604, 1106, 1227]
    short = sorted(set(int(x) for x in short))
    print("  shortlist %d codes: %s" % (len(short), short), flush=True)

    # per-symbol baseline breakdown
    persym = {}
    for nm, Ps in (("A13", PAs), ("B13", PBs)):
        d = {}
        for sym, P in zip(S.SYMS, Ps):
            d[sym] = dict(events=int(P["m"]), **z_multi([P], 2.5, 8.0, 96, trail=0))
        persym[nm] = d
        print("  per-sym %s base R:" % nm, {k: round(v["R"], 1) for k, v in d.items()}, flush=True)
    outp["persym"] = persym

    pool = {}
    for nm, Ps in (("A13", PAs), ("B13", PBs)):
        base = z_multi(Ps, 2.5, 8.0, 96, trail=0)
        print("  %s base n=%d R=%.2f dd=%.2f rdd=%.2f t=%.2f" % (
            nm, base["n"], base["R"], base["dd"], base["rdd"], base["t"]), flush=True)
        tr_rows = {}
        for bn, (sl, tp, hd) in (("sl2.5_tp8_h96", (2.5, 8.0, 96)),
                                 ("sl1.5_tp12_h48", (1.5, 12.0, 48)),
                                 ("sl2.0_tp12_h96", (2.0, 12.0, 96))):
            base_b = z_multi(Ps, sl, tp, hd, trail=0)
            rows = []
            for c in short:
                st = z_multi(Ps, sl, tp, hd, trail=c)
                rows.append(dict(code=int(c), label=trail_label(c), **st))
            rows.sort(key=lambda r: -(r["rdd"] if r["rdd"] < 900 else 999))
            tr_rows[bn] = dict(base=base_b, rows=rows)
            print("    %s %s base R=%.2f rdd=%.2f | top %s R=%.2f rdd=%.2f n=%d" % (
                nm, bn, base_b["R"], base_b["rdd"], rows[0]["label"], rows[0]["R"], rows[0]["rdd"], rows[0]["n"]),
                flush=True)
        ex = {}
        sl, tp, hd = 2.5, 8.0, 96
        ex["template"] = z_multi(Ps, sl, tp, hd, session="template")
        ex["none_overnight"] = z_multi(Ps, sl, tp, hd, session="none")
        ex["crossed_only"] = z_multi(Ps, sl, tp, hd, session="crossed")
        ex["sameday_only"] = z_multi(Ps, sl, tp, hd, session="sameday")
        for H in (19, 20, 21, 22):
            ex["hour%d" % H] = z_multi(Ps, sl, tp, hd, session="none", hour_exit=H)
        for e in ("ema10", "ema20", "ema50", "ema200"):
            ex["ret_" + e] = z_multi(Ps, sl, tp, hd, session="template", ema_exit=e)
        for H in (48, 96, 144, 288):
            ex["hold%d_ses" % H] = z_multi(Ps, sl, tp, H, session="template")
        ex["hold288_nosess"] = z_multi(Ps, sl, tp, 288, session="none")
        for tr in (1207, 48, 1227, 2603, 53):
            for H in (48, 96, 144, 288):
                ex["tr%d_hold%d" % (tr, H)] = z_multi(Ps, sl, tp, H, trail=tr, session="template")
        # no-TP (tp_mult < 0) tests
        for tr in (0, 1205, 1227, 2603, 53):
            ex["noTP_tr%d" % tr] = z_multi(Ps, sl, -1.0, hd, trail=tr, session="template")
        # sl1.5 tp12 h48 + best trails (funnel cross-check)
        for tr in (0, 1106, 1205, 1227, 2603, 53, 48):
            ex["sl1.5_tp12_h48_tr%d" % tr] = z_multi(Ps, 1.5, 12.0, 48, trail=tr, session="template")
        sz = {}
        for tr in (0, 1207, 48):
            d = {"none": z_multi(Ps, sl, tp, hd, trail=tr)}
            for p, fl in ((0.5, 0.5), (1.0, 0.5), (0.5, 0.3), (1.0, 0.3)):
                d["invvol_p%.1f_f%.1f" % (p, fl)] = z_multi(
                    Ps, sl, tp, hd, trail=tr,
                    size_fn=lambda P, keep, r, p=p, fl=fl: S.sizing_vec(P, keep, r, None, kind="invvol", p=p, floor=fl, cap=1.0))
            d["vol_shock_1.25_fl0.5"] = z_multi(
                Ps, sl, tp, hd, trail=tr,
                size_fn=lambda P, keep, r: S.sizing_vec(P, keep, r, None, kind="vol_shock", floor=0.5, cap=1.25))
            d["dd_brake_fl0.5"] = z_multi(
                Ps, sl, tp, hd, trail=tr,
                size_fn=lambda P, keep, r: S.sizing_vec(P, keep, r, None, kind="dd_brake", floor=0.5))
            sz["tr%d" % tr] = d
        pool[nm] = dict(base=base, trails=tr_rows, exits=ex, sizing=sz)
        json.dump({**outp, "pool": pool}, open(os.path.join(RES, "idxw9_pool.json"), "w"))
    outp["pool"] = pool
    json.dump(outp, open(os.path.join(RES, "idxw9_all.json"), "w"))
    print("TOTAL %.0fs" % (time.time() - t00), flush=True)


if __name__ == "__main__":
    main()
