#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""idxm3_report.py -- tableau final M3 : 24 regles, stats C/post, par symbole, tags canon."""
import json, os, sys, itertools
import numpy as np

ROOT = "C:/EAFarm"
OUT = ROOT + "/repo_agent/work_idxm3"
RES = ROOT + "/repo_agent/results"
HS = (12, 48, 96)
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "GBRIDXGBP",
        "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR", "ITAIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD", "XAGUSD"]

# 24 regles retenues (nom combo -> (dir, h_primary, gcond_id, kind, description MQL5))
RULES = [
    ("I_bbw_lo&C_dow_fri",                        +1, 12, 81, "NEW", "bbw(20)<0.00143 & dow==4 (Ven)"),
    ("R_above_e200_0.5atr&I_bbw_lo&C_dow_fri",    +1, 12, 82, "NEW", "c>EMA200+0.5ATR & bbw<0.00143 & dow==4"),
    ("I_bbw_lo&C_dow_fri&I_atr_ratio_lo0.8",      +1, 12, 83, "NEW", "bbw<0.00143 & ATR/mean50(ATR)<0.8 & dow==4"),
    ("R_above_e200_0.5atr&I_mom_dn&C_dow_fri",    +1, 12, 84, "NEW", "c>EMA200+0.5ATR & c<c[-3] & c<o & dow==4"),
    ("R_above_e200_1atr&C_dow_mon&C_open_eu_7_8", -1, 12, 85, "NEW", "c>EMA200+1ATR & dow==1 & hour in {7,8}"),
    ("C_dow_mon&I_bbw_hi&C_open_eu_7_8",          -1, 12, 86, "NEW", "bbw>0.0028 & dow==1 & hour in {7,8}"),
    ("C_dow_mon&R_below_e200_0.5atr",             +1, 12, 87, "NEW", "c<EMA200-0.5ATR & dow==1"),
    ("C_dow_mon&R_below_e200_1atr",               +1, 12, 88, "NEW", "c<EMA200-1ATR & dow==1"),
    ("C_dow_mon&I_atr_ratio_hi1.2&R_below_e200_1atr", +1, 12, 89, "NEW", "c<EMA200-1ATR & ATR/mean50>1.2 & dow==1"),
    ("I_bbw_lo",                                  +1, 12, 72, "EXIST", "id72: 4*sd20/mean20 < 0.00143"),
    ("R_above_e200_0.5atr&I_bbw_lo",              +1, 12, 90, "NEW", "c>EMA200+0.5ATR & bbw<0.00143"),
    ("B_close_bot20&R_above_e200_0.5atr",         +1, 12, 91, "NEW", "cp<0.20 & c>EMA200+0.5ATR"),
    ("B_close_bot10",                             +1, 12, 92, "NEW", "cp<0.10 (cloture dans le bas 10% de la bougie)"),
    ("B_pin_bear_60",                             +1, 12, 33, "EXIST", "id33: meche haute >= 60% du range"),
    ("B_pin_bear_50cp",                           +1, 12, 93, "NEW", "uw/range>=0.50 & cp<0.50"),
    ("B_uw_0.5atr_bear",                          +1, 12, 94, "NEW", "uw>0.5*ATR & cp<0.50"),
    ("B_bear_0.5",                                +1, 12, 95, "NEW", "c-o < -0.5*ATR"),
    ("B_marubozu_bear",                           +1, 12, 96, "NEW", "c<o & |body|/range > 0.8"),
    ("B_big_bear_1.0",                            +1, 12, 97, "NEW", "c-o < -1.0*ATR"),
    ("I_bbw_lo&C_hour_0",                         +1, 12, 98, "NEW", "bbw<0.00143 & hour==0 UTC"),
    ("R_above_e200_0.5atr&I_atr_ratio_lo0.8&C_hour_17", +1, 12, 99, "NEW", "c>EMA200+0.5ATR & ATR/mean50<0.8 & hour==17"),
    ("I_daypos_high&I_atr_ratio_lo0.8&C_hour_4_5", +1, 12, 100, "NEW", "daypos>0.85 & ATR/mean50<0.8 & hour in {4,5}"),
    ("I_daypos_high",                             +1, 12, 69, "EXIST", "id69: position dans le jour > 0.85"),
    ("I_mom_dn",                                  +1, 12, 41, "EXIST", "id41: c<c[-3] & c<o"),
]
NEUTRAL_ID = 80  # gCond id 80 = return(true) : porte neutre pour look/look2


def stats_for_sid(AN, ASR, ASR2, BN, BSR, BSR2, sid, w, hi):
    N = AN[w, :, hi, sid]; SR = ASR[w, :, hi, sid]; SR2 = ASR2[w, :, hi, sid]
    n = N.sum()
    if n <= 0:
        return None
    sr = SR.sum(); sr2 = SR2.sum(); mean = sr / n
    var = max(sr2 / n - mean * mean, 1e-12); sd = var ** 0.5
    b = np.where(BN[w, :, hi] > 0, BSR[w, :, hi] / np.maximum(BN[w, :, hi], 1), 0.0)
    mb = BN[w, :, hi] > 0
    ex = (SR[mb] - N[mb] * b[mb]).sum() / n
    ex2 = max((SR2[mb] - 2 * b[mb] * SR[mb] + b[mb] ** 2 * N[mb]).sum() / n - ex * ex, 1e-12)
    h = HS[hi]
    yrs = N >= 30
    pct = float(((SR[yrs] / N[yrs]) > 0).mean()) if yrs.any() else float("nan")
    return dict(n=int(n), mean=float(mean), ex=float(ex),
                t_adj=float(mean / (sd / np.sqrt(n)) / np.sqrt(h)),
                t_ex=float(ex / (ex2 ** 0.5 / np.sqrt(n)) / np.sqrt(h)),
                pct=float(pct), years=[float(x) for x in (SR / np.maximum(N, 1))],
                N_year=[int(x) for x in N])


def main():
    Z = np.load(OUT + "/combo_results.npz")
    AN, ASR, ASR2 = Z["N"], Z["SR"], Z["SR2"]
    zb = np.load(OUT + "/baselines.npz")
    BN, BSR, BSR2 = zb["BN"], zb["BSR"], zb["BSR2"]
    names = [str(x) for x in np.load(OUT + "/combo_names.npy", allow_pickle=True)]
    sel_names = json.load(open(OUT + "/sel_names.json"))
    KP = 30
    pair_id = {}; triple_id = {}
    idx = KP
    for i in range(KP):
        for j in range(i + 1, KP):
            pair_id[(i, j)] = idx; idx += 1
    for c in itertools.combinations(range(KP), 3):
        triple_id[c] = idx; idx += 1

    # evaluer chaque regle
    rows = []
    for nm, dr, hp, gid, kind, desc in RULES:
        parts = nm.split("&")
        pos = sorted(sel_names.index(x) for x in parts)
        canon_nm = "&".join(sel_names[i] for i in pos)
        if canon_nm not in names:
            print("MISSING", nm, canon_nm); continue
        sid = names.index(canon_nm)
        rec = dict(name=nm, dir=dr, h=hp, gcond_id=gid, kind=kind, desc=desc, sid=sid)
        for h in HS:
            hi = HS.index(h)
            sc = stats_for_sid(AN, ASR, ASR2, BN, BSR, BSR2, sid, 0, hi)
            sp = stats_for_sid(AN, ASR, ASR2, BN, BSR, BSR2, sid, 1, hi)
            rec["C_h%d" % h] = sc; rec["post_h%d" % h] = sp
        # hold : H48 si l'edge tient a h=48 dans les DEUX fenetres, sinon H24
        c48 = rec["C_h48"]; p48 = rec["post_h48"]
        hold = 48 if (c48 and p48 and dr * c48["mean"] >= 0.01 and dr * p48["mean"] >= 0.01) else 24
        rec["hold"] = hold
        rec["tag"] = ("F55_L%d_l%d_T25_t25_R0_V0_S0_D%d_A14_O0.50_X%d_P2.50_Q8.00_TR0_H%d"
                      % (NEUTRAL_ID, NEUTRAL_ID, 1 if dr > 0 else 2, gid, hold))
        rows.append(rec)

    # ---- Per-symbol (recalcul rapide depuis les masques) ----
    # positions dans les 30 selectionnes
    parts_pos = []
    for r in rows:
        combos = r["name"].split("&")
        r["pos"] = sorted(sel_names.index(p) for p in combos)

    sym_stats = {r["name"]: {"C": [], "post": []} for r in rows}
    # (plus simple: evaluer par symbole avec pattern_names directement)
    pat_names = json.load(open(OUT + "/pattern_names.json"))
    sel_idx = [pat_names.index(s) for s in sel_names]
    for sym in SYMS:
        for wi, win in enumerate(("C", "post")):
            p = OUT + "/%s_%s.npz" % (sym, win)
            if not os.path.exists(p):
                continue
            z = np.load(p)
            lo, hi = z["lo"], z["hi"]
            for r in rows:
                m = np.ones(len(lo), dtype=bool)
                for pos in r["pos"]:
                    k = sel_idx[pos]
                    if k < 64:
                        m &= ((lo >> np.uint64(k)) & np.uint64(1)).astype(bool)
                    else:
                        m &= ((hi >> np.uint64(k - 64)) & np.uint64(1)).astype(bool)
                R = z["R12"] if r["h"] == 12 else (z["R48"] if r["h"] == 48 else z["R96"])
                Rv = R[m].astype(np.float64)
                Rv = Rv[np.isfinite(Rv)]
                if Rv.size > 0:
                    sym_stats[r["name"]][win].append((sym, int(Rv.size), float(Rv.mean())))
            del z

    # ---- affichage / sauvegarde ----
    hdr = ("#   regle                                       dir h  id  C: n / R / t_adj / t_ex / %an | "
           "post: n / R / t_adj / t_ex / %an | sym+ C/P")
    print(hdr)
    out_rules = []
    for i, r in enumerate(rows, 1):
        dr = r["dir"]
        c = r[f"C_h{r['h']}"]; p = r[f"post_h{r['h']}"]
        cc = sym_stats[r["name"]]["C"]; pp = sym_stats[r["name"]]["post"]
        sym_c = sum(1 for _, n, m in cc if m * dr > 0)
        sym_p = sum(1 for _, n, m in pp if m * dr > 0)
        def pf(s):
            return ("n=%d R=%+.3f t=%+.2f tex=%+.2f an=%.0f%%" %
                    (s["n"], dr * s["mean"], dr * s["t_adj"], dr * s["t_ex"],
                     100 * (s["pct"] if dr > 0 else 1 - s["pct"])))
        print("%2d  %-42s %s  %2d  %3d  %s | %s | %d/%d" %
              (i, r["name"], "L" if dr > 0 else "S", r["h"], r["gcond_id"], pf(c), pf(p), sym_c, sym_p))
        rr = dict(rank=i, name=r["name"], dir=dr, h=r["h"], gcond_id=r["gcond_id"],
                  kind=r["kind"], desc=r["desc"], tag=r["tag"],
                  C=r[f"C_h{r['h']}"], post=r[f"post_h{r['h']}"],
                  C48=r["C_h48"], post48=r["post_h48"],
                  sym_pos_C="%d/%d" % (sym_c, len(cc)),
                  sym_pos_post="%d/%d" % (sym_p, len(pp)),
                  per_year_C=r[f"C_h{r['h']}"]["years"],
                  per_year_post=r[f"post_h{r['h']}"]["years"])
        out_rules.append(rr)

    print("\n=== DETAIL h=48 des 24 (controle de la tenue a 4h) ===")
    for i, r in enumerate(rows, 1):
        dr = r["dir"]
        c = r["C_h48"]; p = r["post_h48"]
        print("%2d %-42s %s | C48 n=%d R=%+.3f t=%+.2f tex=%+.2f an=%.0f%% | P48 n=%d R=%+.3f t=%+.2f tex=%+.2f an=%.0f%%" % (
            i, r["name"], "L" if dr > 0 else "S",
            c["n"], dr * c["mean"], dr * c["t_adj"], dr * c["t_ex"], 100 * (c["pct"] if dr > 0 else 1 - c["pct"]),
            p["n"], dr * p["mean"], dr * p["t_adj"], dr * p["t_ex"], 100 * (p["pct"] if dr > 0 else 1 - p["pct"])))

    print("\n=== ANNEES (R moyen, h principal) ===")
    print("annees C:", list(range(2013, 2018)), "| post:", list(range(2018, 2027)))
    for i, r in enumerate(rows, 1):
        dr = r["dir"]
        yc = [dr * x for x in r[f"C_h{r['h']}"]["years"]]
        yp = [dr * x for x in r[f"post_h{r['h']}"]["years"]]
        print("%2d %-42s C: %s" % (i, r["name"], " ".join("%+.2f" % x for x in yc)))
        print("   %-42s P: %s" % ("", " ".join("%+.2f" % x for x in yp)))

    print("\n=== TAGS CANON (24) ===")
    for r in out_rules:
        print(r["tag"])

    # ---- tags check canon ----
    sys.path.insert(0, ROOT + "/repo_agent/scripts")
    try:
        import evolve_gen_72 as EG
        ok = 0
        for r in out_rules:
            t = r["tag"]
            if EG.canon_tag(t) == t and EG.parse_tag(t) is not None:
                ok += 1
        print("canon check: %d/%d stables" % (ok, len(out_rules)))
        print("uniques:", len(set(r["tag"] for r in out_rules)))
    except Exception as e:
        print("canon check err", e)

    json.dump(out_rules, open(RES + "/idxm3_rules24.json", "w"), indent=1)
    print("saved results/idxm3_rules24.json")


if __name__ == "__main__":
    main()
