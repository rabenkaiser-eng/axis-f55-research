#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
idxm3_combos.py -- M3 PATTERN MINING (stage B)
1) Resume des patterns simples (singles) -> filtre robuste C + post-C.
2) Selection top 30 patterns -> combinaisons ET de taille 1/2/3 (30 + 435 + 4060 = 4525)
   calculees a partir des masques bit-packes de stage A.
3) Ecrit work_idxm3/combo_results.npz + results/idxm3_m3.json + affiche les tops.
"""
import os, sys, json, time as _time, itertools
import numpy as np

ROOT = "C:/EAFarm"
OUT = ROOT + "/repo_agent/work_idxm3"
RES = ROOT + "/repo_agent/results"
os.makedirs(RES, exist_ok=True)
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "GBRIDXGBP",
        "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR", "ITAIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD", "XAGUSD"]
HS = (12, 48, 96)
NY = 14
WINS = ("C", "post")


def stats_from_arrays(N, SR, SR2, base_n, base_sr, base_sr2, h, min_yr=30):
    """N,SR,SR2 shape [NY] pour 1 fenetre / 1 h / 1 subset. Retourne stats LONG
    (brut + exces vs baseline inconditionnelle de la meme annee)."""
    n = float(N.sum())
    if n <= 0:
        return None
    sr = float(SR.sum()); sr2 = float(SR2.sum())
    mean = sr / n
    var = sr2 / n - mean * mean
    sd = np.sqrt(max(var, 1e-12))
    t_naive = mean / (sd / np.sqrt(n))
    yrs = N >= min_yr
    if yrs.sum() > 0:
        ym = SR[yrs] / N[yrs]
        pct = float((ym > 0).mean())
        nyears = int(yrs.sum())
    else:
        pct = float("nan"); nyears = 0
    # exces vs baseline annuelle
    mb = base_n > 0
    b = np.zeros_like(base_n, dtype=np.float64)
    b[mb] = base_sr[mb] / base_n[mb]
    ex_sr = float((SR[mb] - N[mb] * b[mb]).sum())
    ex_sr2 = float((SR2[mb] - 2.0 * b[mb] * SR[mb] + b[mb] * b[mb] * N[mb]).sum())
    ex_mean = ex_sr / n
    ex_var = ex_sr2 / n - ex_mean * ex_mean
    ex_sd = np.sqrt(max(ex_var, 1e-12))
    t_ex = ex_mean / (ex_sd / np.sqrt(n))
    yv = yrs & mb
    if yv.sum() > 0:
        ex_ym = SR[yv] / N[yv] - b[yv]
        pct_ex = float((ex_ym > 0).mean())
    else:
        pct_ex = float("nan")
    return dict(n=int(n), mean=float(mean), sd=float(sd), t=float(t_naive),
                t_adj=float(t_naive / np.sqrt(h)), pct_pos=pct, nyears=nyears,
                ex_mean=float(ex_mean), t_ex=float(t_ex),
                t_ex_adj=float(t_ex / np.sqrt(h)), pct_pos_ex=pct_ex)


def summarize(N, SR, SR2, BN, BSR, BSR2, h_idx):
    out = {}
    for wi, wn in enumerate(WINS):
        for hi_, h in enumerate(HS):
            s = stats_from_arrays(N[wi, :, hi_], SR[wi, :, hi_], SR2[wi, :, hi_],
                                  BN[wi, :, hi_], BSR[wi, :, hi_], BSR2[wi, :, hi_], h)
            if s is not None:
                out["%s_h%d" % (wn, h)] = s
    return out


def fmt_row(name, st, direction):
    def g(win, h):
        s = st.get("%s_h%d" % (win, h))
        if s is None:
            return "n=0"
        sgn = direction
        p_cell = s["pct_pos_ex"] if sgn > 0 else 1 - s["pct_pos_ex"]
        return "n=%d R=%+.3f ex=%+.3f t_ex=%+.2f y=%.0f%%" % (
            s["n"], sgn * s["mean"], sgn * s["ex_mean"], sgn * s["t_ex_adj"], 100 * p_cell)
    return "%-40s %s | C48 %s | P48 %s | C12 %s | P12 %s | C96 %s | P96 %s" % (
        name, "L" if direction > 0 else "S", g("C", 48), g("post", 48),
        g("C", 12), g("post", 12), g("C", 96), g("post", 96))


def robust_score(st, min_n_c, min_n_p, min_t=0.8):
    """Robustesse EXCES: pour chaque horizon, meme signe dans C et post-C,
    |t_ex_adj| >= min_t dans les DEUX fenetres, n suffisant. Retourne le meilleur h."""
    best = None
    for h in HS:
        sc = st.get("C_h%d" % h); sp = st.get("post_h%d" % h)
        if sc is None or sp is None:
            continue
        if sc["n"] < min_n_c or sp["n"] < min_n_p:
            continue
        mc, mp = sc["ex_mean"], sp["ex_mean"]
        if mc == 0 or mp == 0 or (mc > 0) != (mp > 0):
            continue
        sgn = 1.0 if mc > 0 else -1.0
        # edge BRUT economiquement non nul et de meme signe dans les 2 fenetres
        if sc["mean"] * sgn < 0.03 or sp["mean"] * sgn < 0.03:
            continue
        tc, tp = sc["t_ex_adj"] * sgn, sp["t_ex_adj"] * sgn
        if tc < min_t or tp < min_t:
            continue
        coh = 0
        for h2 in HS:
            if h2 == h:
                continue
            s2c = st.get("C_h%d" % h2); s2p = st.get("post_h%d" % h2)
            if s2c and s2p and s2c["ex_mean"] * sgn > 0 and s2p["ex_mean"] * sgn > 0:
                coh += 1
        score = min(tc, tp) + 0.15 * coh
        cand = dict(score=float(score), dir=int(sgn), h=int(h),
                    tc=float(tc), tp=float(tp), coh=int(coh))
        if best is None or cand["score"] > best["score"]:
            best = cand
    return best


def main():
    t0 = _time.time()
    names = json.load(open(OUT + "/pattern_names.json"))
    K = len(names)
    d = np.load(OUT + "/singles.npz")
    N, SR, SR2 = d["N"], d["SR"], d["SR2"]

    # checkpoint: combos deja accumules ?
    if os.path.exists(OUT + "/combo_results.npz"):
        z = np.load(OUT + "/combo_results.npz")
        AN, ASR, ASR2 = z["N"], z["SR"], z["SR2"]
        sub_names = list(np.load(OUT + "/combo_names.npy", allow_pickle=True))
        zb = np.load(OUT + "/baselines.npz")
        BN, BSR, BSR2 = zb["BN"], zb["BSR"], zb["BSR2"]
        sel_names = json.load(open(OUT + "/sel_names.json"))
        KP = 30
        pair_id = {}; triple_id = {}
        idx = KP
        for i in range(KP):
            for j in range(i + 1, KP):
                pair_id[(i, j)] = idx; idx += 1
        for c in itertools.combinations(range(KP), 3):
            triple_id[c] = idx; idx += 1
        NS = idx
        eval_and_write(names, K, N, SR, SR2, BN, BSR, BSR2,
                       AN, ASR, ASR2, sub_names, sel_names, KP, NS,
                       pair_id, triple_id, t0)
        return

    # --- pass 0 : baselines inconditionnelles ---
    BN = np.zeros((2, NY, 3), dtype=np.float64)
    BSR = np.zeros_like(BN); BSR2 = np.zeros_like(BN)
    if os.path.exists(OUT + "/baselines.npz"):
        zb = np.load(OUT + "/baselines.npz")
        BN, BSR, BSR2 = zb["BN"], zb["BSR"], zb["BSR2"]
    else:
        for sym in SYMS:
            for wi, win in enumerate(WINS):
                pz = OUT + "/%s_%s.npz" % (sym, win)
                if not os.path.exists(pz):
                    continue
                z = np.load(pz)
                yri = z["yr"]
                for hi_, kn in enumerate(("R12", "R48", "R96")):
                    R = z[kn].astype(np.float64)
                    v = np.isfinite(R)
                    for y in range(NY):
                        m = v & (yri == y)
                        if m.any():
                            rv = R[m]
                            BN[wi, y, hi_] += float(rv.size)
                            BSR[wi, y, hi_] += float(rv.sum())
                            BSR2[wi, y, hi_] += float((rv * rv).sum())
                del z
        np.savez(OUT + "/baselines.npz", BN=BN, BSR=BSR, BSR2=BSR2)
        print("baselines calculees %.1fs" % (_time.time() - t0), flush=True)

    # baseline annuelle (R moyen brut, long) pour la note
    print("=== BASELINE (R long brut, pool 15 indices) ===")
    for wi, wn in enumerate(WINS):
        for hi_, h in enumerate(HS):
            ex = []
            for y in range(NY):
                if BN[wi, y, hi_] > 0:
                    mn = BSR[wi, y, hi_] / BN[wi, y, hi_]
                    ex.append("y%d R=%+.3f" % (y, mn))
            print(" ", wn, "h=%d" % h, " ".join(ex), flush=True)

    # ---------- 1) singles ----------
    singles = []
    for k in range(K):
        st = summarize(N[:, :, :, k], SR[:, :, :, k], SR2[:, :, :, k], BN, BSR, BSR2, 0)
        rb = robust_score(st, 500, 1000, min_t=0.8)
        singles.append(dict(id=k, name=names[k], stats=st, robust=rb))
    rob = [s for s in singles if s["robust"] is not None]
    rob.sort(key=lambda s: -s["robust"]["score"])
    print("=== SINGLES robustes (exces, meilleur h, nC>=500, nP>=1000, |t_ex|>=0.8) ===")
    for s in rob[:45]:
        print(fmt_row(s["name"], s["stats"], s["robust"]["dir"]))
    print("nb robustes singles: %d / %d" % (len(rob), K), flush=True)

    sel = [s for s in singles if s["robust"] is not None][:30]
    if len(sel) < 30:
        rest = sorted([s for s in singles if s["robust"] is None],
                      key=lambda s: -max([abs(s["stats"].get(k, {}).get("t_ex_adj", 0))
                                          for k in ("C_h48", "post_h48")]))
        sel = sel + rest[:30 - len(sel)]
    sel_idx = [s["id"] for s in sel]
    sel_names = [s["name"] for s in sel]
    json.dump(sel_names, open(OUT + "/sel_names.json", "w"))
    print("TOP30:", ", ".join(sel_names), flush=True)

    # ---------- 2) combos ----------
    KP = 30
    pair_id = {}; triple_id = {}
    idx = KP
    for i in range(KP):
        for j in range(i + 1, KP):
            pair_id[(i, j)] = idx; idx += 1
    for c in itertools.combinations(range(KP), 3):
        triple_id[c] = idx; idx += 1
    NS = idx  # 4525
    sub_names = list(sel_names)
    for i in range(KP):
        for j in range(i + 1, KP):
            sub_names.append(sel_names[i] + "&" + sel_names[j])
    for c in itertools.combinations(range(KP), 3):
        sub_names.append("&".join(sel_names[x] for x in c))
    assert len(sub_names) == NS

    cache = {}
    def ids_for_key(key):
        v = cache.get(key)
        if v is not None:
            return v
        act = []
        kk = key
        while kk:
            b = (kk & -kk).bit_length() - 1
            act.append(b)
            kk &= kk - 1
        ids = list(act)
        for p in itertools.combinations(act, 2):
            ids.append(pair_id[p])
        for q in itertools.combinations(act, 3):
            ids.append(triple_id[q])
        v = np.array(ids, dtype=np.int32)
        cache[key] = v
        return v

    AN = np.zeros((2, NY, 3, NS), dtype=np.float64)
    ASR = np.zeros_like(AN)
    ASR2 = np.zeros_like(AN)

    for sym in SYMS:
        for wi, win in enumerate(WINS):
            p = OUT + "/%s_%s.npz" % (sym, win)
            if not os.path.exists(p):
                continue
            z = np.load(p)
            lo, hi, yri = z["lo"], z["hi"], z["yr"]
            Rs = [z["R12"], z["R48"], z["R96"]]
            n = len(lo)
            key = np.zeros(n, dtype=np.int64)
            for j, k in enumerate(sel_idx):
                if k < 64:
                    key += ((lo >> np.uint64(k)) & np.uint64(1)).astype(np.int64) << np.int64(j)
                else:
                    key += ((hi >> np.uint64(k - 64)) & np.uint64(1)).astype(np.int64) << np.int64(j)
            for y in range(NY):
                rows = np.where(yri == y)[0]
                if len(rows) < 50:
                    continue
                ky = key[rows]
                uk, inv = np.unique(ky, return_inverse=True)
                ng = len(uk)
                pc = np.zeros(ng, dtype=np.int16)
                for j in range(KP):
                    pc += ((uk >> j) & 1).astype(np.int16)
                m2 = pc >= 2
                if not m2.any():
                    continue
                u2 = uk[m2]
                lists = [ids_for_key(int(kk)) for kk in u2]
                lens = np.array([len(x) for x in lists], dtype=np.int32)
                flat = np.concatenate(lists) if len(lists) > 0 else np.zeros(0, np.int32)
                for hi_, R in enumerate(Rs):
                    Rv = R[rows].astype(np.float64)
                    v = np.isfinite(Rv)
                    n_g = np.bincount(inv[v], minlength=ng).astype(np.float64)[m2]
                    sr_g = np.bincount(inv[v], weights=Rv[v], minlength=ng)[m2]
                    sr2_g = np.bincount(inv[v], weights=Rv[v] * Rv[v], minlength=ng)[m2]
                    AN[wi, y, hi_] += np.bincount(flat, weights=np.repeat(n_g, lens), minlength=NS)
                    ASR[wi, y, hi_] += np.bincount(flat, weights=np.repeat(sr_g, lens), minlength=NS)
                    ASR2[wi, y, hi_] += np.bincount(flat, weights=np.repeat(sr2_g, lens), minlength=NS)
            print("%s %-4s done %.1fs  cache=%d" % (sym, win, _time.time() - t0, len(cache)), flush=True)
            del z, lo, hi, yri, Rs, key

    np.savez(OUT + "/combo_results.npz", N=AN, SR=ASR, SR2=ASR2)
    np.save(OUT + "/combo_names.npy", np.array(sub_names, dtype=object), allow_pickle=True)
    eval_and_write(names, K, N, SR, SR2, BN, BSR, BSR2,
                   AN, ASR, ASR2, sub_names, sel_names, KP, NS,
                   pair_id, triple_id, t0)


def eval_and_write(names, K, N, SR, SR2, BN, BSR, BSR2,
                   AN, ASR, ASR2, sub_names, sel_names, KP, NS,
                   pair_id, triple_id, t0):
    # stats singles (recalculees pour le JSON)
    singles = []
    for k in range(K):
        st = summarize(N[:, :, :, k], SR[:, :, :, k], SR2[:, :, :, k], BN, BSR, BSR2, 0)
        rb = robust_score(st, 500, 1000, min_t=0.8)
        singles.append(dict(id=k, name=names[k], stats=st, robust=rb))
    rob = [s for s in singles if s["robust"] is not None]
    rob.sort(key=lambda s: -s["robust"]["score"])

    def eval_subset(sid, kind, min_n_c, min_n_p, min_t):
        st = summarize(AN[:, :, :, sid], ASR[:, :, :, sid], ASR2[:, :, :, sid], BN, BSR, BSR2, 0)
        rb = robust_score(st, min_n_c, min_n_p, min_t=min_t)
        if rb is None:
            return None
        return dict(id=int(sid), kind=kind, name=sub_names[sid], stats=st,
                    robust=rb, dir=rb["dir"], score=rb["score"])

    rows = []
    for sid in range(KP):
        r = eval_subset(sid, "single", 500, 1000, 0.8)
        if r: rows.append(r)
    for (i, j), sid in pair_id.items():
        r = eval_subset(sid, "pair", 300, 600, 0.6)
        if r: rows.append(r)
    for c, sid in triple_id.items():
        r = eval_subset(sid, "triple", 200, 400, 0.6)
        if r: rows.append(r)

    rows.sort(key=lambda r: -r["score"])
    print("\n=== TOP 40 COMBINAISONS robustes (exces, trie par min(t_ex C,t_ex P) h=48) ===")
    for r in rows[:40]:
        print("[%s %.2f] %s" % (r["kind"], r["score"], fmt_row(r["name"], r["stats"], r["dir"])))
    print("\n=== TOP 15 PAIRES ===")
    for r in [x for x in rows if x["kind"] == "pair"][:15]:
        print("[%.2f] %s" % (r["score"], fmt_row(r["name"], r["stats"], r["dir"])))
    print("\n=== TOP 15 TRIPLES ===")
    for r in [x for x in rows if x["kind"] == "triple"][:15]:
        print("[%.2f] %s" % (r["score"], fmt_row(r["name"], r["stats"], r["dir"])))

    out = dict(
        n_patterns=K, n_sel=KP, sel_names=sel_names,
        baselines=dict(BN=BN.tolist(), BSR=BSR.tolist(), BSR2=BSR2.tolist()),
        singles=[dict(id=s["id"], name=s["name"], stats=s["stats"], robust=s["robust"]) for s in singles],
        singles_robust=[dict(id=s["id"], name=s["name"], stats=s["stats"], robust=s["robust"]) for s in rob],
        combos_top=[dict(kind=r["kind"], name=r["name"], dir=r["dir"], score=r["score"],
                         stats=r["stats"]) for r in rows[:300]],
        n_robust_singles=len(rob),
        n_robust_combos=len(rows),
        n_tested_subsets=NS,
    )
    json.dump(out, open(RES + "/idxm3_m3.json", "w"), indent=1)
    print("\nDONE stage B %.1fs  robust combos=%d" % (_time.time() - t0, len(rows)), flush=True)


if __name__ == "__main__":
    main()
