#!/usr/bin/env python3
"""idx_mirror_search.py -- recherche massive de tags F55 indices avec le miroir exact MT5.

Principe
--------
* Charge les barres UNE fois par symbole/fenetre (Mirror).
* Cache les masques gCond par (tf, id, thr, off) ; seul l'index des signaux est balaye.
* Precalcule, pour chaque (P, Q, TR, cote), la sortie exacte de TOUS les trades
  possibles (SL avant TP, crossed, sameDayClose, trail, hold H=24/48/96/144)
  par une simulation vectorisee sur les barres d'entree -> une combinaison F55
  se resume a un balayage glouton (1 position a la fois) des signaux candidats.
* Cout net = funnel_pod.parse (score_v2.UPCOST/SPREAD_PX/HMULT, x1.40, /(P*atr)).
* Fenetre C : plateau_filter=True ; fenetre post : plateau_filter=False (trace 100 %).

Le chemin exact reste Mirror.run ; `--mode validate` rejoue les meilleurs via
Mirror.stats (donc Mirror.run) sur C, post et 2021-2022.

Usage
-----
  python scripts/idx_mirror_search.py --mode search --n 4500
  python scripts/idx_mirror_search.py --mode validate --top 20
  python scripts/idx_mirror_search.py --mode mutate --n-mut 2000
"""
import os, sys, json, math, time, argparse, random, gc
from collections import defaultdict, OrderedDict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import mirror_engine as M
import score_v2 as S

SYMBOLS = ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "XAUUSD",
           "GBRIDXGBP", "USA30IDXUSD", "ESPIDXEUR", "EUSIDXEUR", "HKGIDXHKD",
           "JPNIDXJPY", "AUSIDXAUD"]
C_D1, C_D2 = "2012.03.01", "2018.01.01"
P_D1, P_D2 = "2019.01.01", "2026.09.30"
V_D1, V_D2 = "2021.01.01", "2022.12.31"

# ids gCond portes par mirror_engine.py
VALID_IDS = (list(range(0, 46)) + list(range(50, 54)) + list(range(64, 80)) +
             list(range(80, 88)) + [89] + list(range(100, 106)) +
             list(range(110, 113)) + list(range(120, 124)) + list(range(130, 151)))
THR_IDS = {0, 1, 2, 3, 64, 65}
THRESH_VALS = [10.0, 15.0, 20.0, 25.0, 30.0, 50.0]

PROMISING_X = [135, 139, 69, 76, 11, 142, 131, 149, 150, 140, 141, 143, 144,
               145, 146, 147, 148, 72, 73, 74, 77, 78, 79, 66, 67, 68, 120,
               121, 122, 123, 130, 136, 137, 138, 1, 28, 29, 30, 31, 44, 45,
               64, 65, 80, 81, 82, 83, 84, 86, 87, 100, 101, 102, 103, 104,
               105, 4, 5, 8, 9, 10, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23,
               24, 25, 26, 27, 40, 41, 50, 51, 52, 53, 110, 111, 112, 2, 3,
               6, 7, 14, 15, 32, 33, 34, 35, 36, 37, 38, 39, 42, 43, 89, 85]
GOOD_HTF = [0, 1, 7, 9, 10, 26, 65, 75, 80, 81, 82, 83, 86, 87, 89, 100,
            101, 102, 103, 104, 105, 130, 74, 76, 72, 73, 68, 69, 66, 67,
            28, 29, 30, 31, 40, 41, 44, 45, 12, 13, 16, 17, 20, 21, 25,
            27, 64, 85, 20, 21, 22, 23, 24, 50, 51, 52, 53, 11, 6, 4, 5,
            8, 9, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150]

QUARTER_SEEDS = [
    # (L, l, X, T, t) -- quartiers deja positifs / courtlist
    (7, 5, 69, 25, 25), (7, 1, 11, 25, 20), (7, 73, 69, 25, 25),
    (10, 7, 3, 20, 25), (65, 1, 1, 20, 10), (1, 80, 1, 10, 25),
    (1, 82, 1, 10, 25), (1, 1, 1, 10, 10),
    (130, 130, 131, 25, 25), (130, 130, 142, 25, 25),
    (130, 130, 149, 25, 25), (130, 130, 135, 25, 25),
    (130, 130, 139, 25, 25), (130, 130, 69, 25, 25),
    (130, 130, 76, 25, 25), (130, 130, 11, 25, 25),
    (104, 110, 89, 25, 25), (104, 111, 89, 25, 25),
    (89, 89, 112, 25, 25), (89, 89, 122, 25, 25),
    (9, 4, 29, 25, 25), (9, 4, 66, 25, 25), (9, 4, 72, 25, 25),
    (75, 4, 72, 25, 25), (75, 4, 29, 25, 25),
    (26, 0, 41, 25, 25), (26, 11, 41, 25, 25), (26, 39, 40, 25, 25),
    (10, 0, 1, 25, 25), (10, 0, 1, 25, 25),  # X62 non porte -> remplace par X1
    (7, 26, 69, 25, 25), (7, 11, 69, 25, 25),
]
SEED_EXITS = [(P, Q, TR, H) for P in (2.5, 1.5) for Q in (8.0, 4.0)
              for TR in (0, 1227) for H in (48, 96)]
SEED_EXITS_SPARSE = [(2.5, 8.0, TR, H) for TR in (0, 1227)
                     for H in (24, 48, 96, 144)]

SPREAD_TAB = {}


def sp_tab(sym):
    if sym not in SPREAD_TAB:
        arr = np.empty(24, dtype=np.float64)
        for h in range(24):
            u = S.UPCOST.get(sym, {}).get(str(h))
            if u:
                arr[h] = float(u)
            else:
                arr[h] = float(S.SPREAD_PX.get(sym, 0.00008)) * float(S.HMULT.get(h, 1.0))
        SPREAD_TAB[sym] = arr
    return SPREAD_TAB[sym]


# ============================================================ outcomes vectorises
def precompute_outcomes(mir, i0, i1, side, P, Q, tr, volf=0, Hs=(24, 48, 96, 144)):
    """Sortie exacte, pour chaque barre d'entree k (signal s=k-1) de la fenetre,
    d'un trade ouvert au tick k avec (P,Q,TR), pour chaque H de Hs.
    Retourne {H: {'rr': net_R (float64), 'exit_p': int32 (index signal relatif
    de la prochaine entree autorisee, -1 = non clos dans la fenetre)}}.
    Le tableau est aligne sur les signaux s = slo..shi (p = s-slo)."""
    t = mir.m5raw["t"]; o = mir.m5raw["o"]; h = mir.m5raw["h"]
    l = mir.m5raw["l"]; c = mir.m5raw["c"]
    A = mir.atr_m5; hour = mir.hour; year = mir.year; doy = mir.doy
    slo = max(0, i0 - 1)
    shi = i1 - 2
    if shi < slo:
        return {H: None for H in Hs}
    Nw = shi - slo + 1
    K = np.arange(slo + 1, slo + 1 + Nw, dtype=np.int64)
    s_idx = K - 1
    E = o[K] + (M.SPREAD if side > 0 else 0.0)
    atr_sig = A[s_idx]
    slD = P * atr_sig
    valid0 = np.isfinite(slD) & (slD > 0)
    sl_arr = E - side * slD
    mfe_arr = np.zeros(Nw, dtype=np.float64)
    sp_tab = sp_tab_fn(mir.sym)
    hr1 = ((t[s_idx] % 86400) // 3600).astype(np.int64)
    t0y = year[s_idx]; t0d = doy[s_idx]; t0h = hour[s_idx]
    d_nat = np.zeros(Nw, dtype=np.int32)
    rr_nat = np.zeros(Nw, dtype=np.float64)
    exit_nat = np.zeros(Nw, dtype=np.int64)
    p_act = np.flatnonzero(valid0)
    maxH = max(Hs)
    for d in range(1, maxH + 1):
        if len(p_act) == 0:
            break
        b = K[p_act] + d - 1
        okb = b <= (i1 - 1)
        if not okb.all():
            p_act = p_act[okb]; b = b[okb]
            if len(p_act) == 0:
                break
        Ea = E[p_act]; slDa = slD[p_act]
        sla = sl_arr[p_act]; mfea = mfe_arr[p_act]
        hi = h[b]; lo = l[b]; cl = c[b]; op1 = o[b]
        if side > 0:
            fav = hi - Ea; adv = Ea - lo
        else:
            fav = Ea - lo; adv = hi - Ea
        mfe_arr[p_act] = np.maximum(mfea, fav / slDa)
        tp_px = (Q / P) * slDa
        if side > 0:
            hit_sl = lo <= sla
            fill = np.where(sla > op1, op1, sla)
            rr_sl = (fill - Ea) / slDa
            hit_tp = hi >= Ea + tp_px
        else:
            hit_sl = hi >= sla
            fill = np.where(sla < op1, op1, sla)
            rr_sl = (Ea - fill) / slDa
            hit_tp = lo <= Ea - tp_px
        done_st = hit_sl | ((~hit_sl) & hit_tp)
        rr_done = np.where(hit_sl, rr_sl, Q / P).astype(np.float64)
        done_nat = done_st.copy()
        if done_st.any():
            p_d = p_act[done_st]
            d_nat[p_d] = d
            rr_nat[p_d] = rr_done[done_st]
            exit_nat[p_d] = b[done_st]
        nd = ~done_nat
        if nd.any():
            ya = t0y[p_act[nd]]; da = t0d[p_act[nd]]; ha = t0h[p_act[nd]]
            bb = b[nd]
            crossed = (doy[bb] > da) | (year[bb] > ya)
            same = (year[bb] == ya) & (doy[bb] == da) & (hour[bb] >= 21) & (ha < 21)
            if volf == 2:
                sessX = np.zeros_like(crossed)
            elif volf == 3:
                sessX = crossed
            else:
                sessX = crossed | same
            if sessX.any():
                idx_nd = np.flatnonzero(nd)
                sel = idx_nd[sessX]
                p_s = p_act[sel]
                cl_nd = cl[nd]
                d_nat[p_s] = d
                rr_nat[p_s] = side * (cl_nd[sessX] - E[p_s]) / slD[p_s]
                exit_nat[p_s] = bb[sessX]
                done_nat[sel] = True
                nd[sel] = False
        rem = ~done_nat
        if rem.any():
            if tr == 1227:
                p_r = p_act[rem]
                arm = mfe_arr[p_r] >= 0.5
                if arm.any():
                    p_a = p_r[arm]
                    br = b[rem][arm]
                    peak = E[p_a] + side * mfe_arr[p_a] * slD[p_a]
                    atr1 = A[br]
                    cand = peak - side * 2.0 * atr1
                    if side > 0:
                        upd = cand > sl_arr[p_a]
                    else:
                        upd = cand < sl_arr[p_a]
                    sl_arr[p_a] = np.where(upd, cand, sl_arr[p_a])
            p_act = p_act[rem]
        else:
            p_act = np.empty(0, dtype=np.int64)
    out = {}
    for H in Hs:
        rr_net = np.zeros(Nw, dtype=np.float64)
        exit_p = np.full(Nw, -1, dtype=np.int32)
        nat = (d_nat > 0) & (d_nat <= H)
        bars = np.zeros(Nw, dtype=np.int32)
        rrg = np.zeros(Nw, dtype=np.float64)
        eb = np.zeros(Nw, dtype=np.int64)
        if nat.any():
            pn = np.flatnonzero(nat)
            bars[pn] = d_nat[pn]; rrg[pn] = rr_nat[pn]; eb[pn] = exit_nat[pn]
        bH = K + H - 1
        rem = (~nat) & valid0 & (bH <= (i1 - 1))
        if rem.any():
            pr = np.flatnonzero(rem)
            bars[pr] = H
            rrg[pr] = side * (c[bH[pr]] - E[pr]) / slD[pr]
            eb[pr] = bH[pr]
        good = nat | rem
        if good.any():
            pg = np.flatnonzero(good)
            ts0 = t[s_idx[pg]]
            ts1 = ts0 + 300 * bars[pg]
            h1 = ((ts0 % 86400) // 3600).astype(np.int64)
            h2 = ((ts1 % 86400) // 3600).astype(np.int64)
            px = 0.5 * (sp_tab[h1] + sp_tab[h2]) * 1.40
            rr_net[pg] = rrg[pg] - px / slD[pg]
            exit_p[pg] = eb[pg] - slo
        out[H] = dict(rr=rr_net, exit_p=exit_p)
    return out


def sp_tab_fn(sym):
    return sp_tab(sym)


# ============================================================ fenetre rapide
class FastWindow:
    def __init__(self, mir, d1, d2):
        self.mir = mir
        self.d1 = d1; self.d2 = d2
        t = mir.m5raw["t"]; n = len(t)
        self.i0, self.i1 = mir.window(d1, d2, n)
        self.slo = max(0, self.i0 - 1)
        self.shi = self.i1 - 2
        self.Nw = max(0, self.shi - self.slo + 1)
        self.s_idx = np.arange(self.slo, self.shi + 1, dtype=np.int64) if self.Nw > 0 else np.zeros(0, dtype=np.int64)
        self.idx_tf = {}
        for tf in ("H4", "M30"):
            self.idx_tf[tf] = mir.hidx(tf)[self.slo:self.shi + 1] if self.Nw > 0 else np.zeros(0, dtype=np.int64)
        m5 = mir.tfs["M5"]
        self.c1 = m5.c1[self.s_idx]
        self.e200 = mir.ema200_m5[self.s_idx]
        self.atr_sig = mir.atr_m5[self.s_idx]
        self.atr_ok = np.isfinite(self.atr_sig) & (self.atr_sig > 0)
        self._grid = {}
        self._aligned = {}
        self._sess = {}
        self._cand_cache = OrderedDict()

    def grid(self, tf, cid, thr, off):
        key = (tf, cid, thr, off)
        if key not in self._grid:
            self._grid[key] = M.gcond(self.mir.tf(tf), cid, thr, off)
        return self._grid[key]

    def amask(self, tf, cid, thr, off):
        if tf == "M5":
            g = self.grid(tf, cid, thr, off)
            return g[self.slo:self.shi + 1]
        key = (tf, cid, thr, off)
        if key not in self._aligned:
            self._aligned[key] = self.grid(tf, cid, thr, off)[self.idx_tf[tf]]
        return self._aligned[key]

    def sessmask(self, se):
        if se not in self._sess:
            self._sess[se] = M.session_ok(self.mir.hour[self.s_idx], se)
        return self._sess[se]

    def candidate(self, g):
        key = (g["look"], g["look2"], g["rev"], g["thr"], g["thr2"],
               g["trend"], g["sess"], g["dirn"], g["volf"])
        if key in self._cand_cache:
            self._cand_cache.move_to_end(key)
            return self._cand_cache[key]
        common = (self.amask("H4", g["look"], g["thr"], g["off"]) &
                  self.amask("M30", g["look2"], g["thr2"], g["off"]) &
                  self.amask("M5", g["rev"], g["thr"], g["off"]))
        dirn = g["dirn"]; trend = g["trend"]
        pos_e = self.e200 > 0
        below = self.c1 < self.e200
        above = self.c1 > self.e200
        mixed = False
        side_arr = None
        fixed_side = 1
        if dirn == 1:
            allowed = ~(pos_e & below) if trend else True
            fixed_side = 1
        elif dirn == 2:
            allowed = ~(pos_e & above) if trend else True
            fixed_side = -1
        else:
            if trend:
                allowed = True
                mixed = True
                side_arr = np.where(pos_e & below, -1, 1).astype(np.int8)
            else:
                allowed = True
                fixed_side = 1
        if isinstance(allowed, bool):
            cand = common & self.atr_ok & self.sessmask(g["sess"])
        else:
            cand = common & allowed & self.atr_ok & self.sessmask(g["sess"])
        if mixed:
            # restreint side_arr aux positions candidates par securite (lecture p)
            sig = (cand, -1, side_arr, True)
        else:
            sig = (cand, fixed_side, None, False)
        self._cand_cache[key] = sig
        if len(self._cand_cache) > 96:
            self._cand_cache.popitem(last=False)
        return sig

    def clear(self):
        self._grid.clear(); self._aligned.clear(); self._sess.clear(); self._cand_cache.clear()


# ============================================================ evaluation gloutonne
MAX_TRADES = 50000


def greedy_stats(cand, fixed_side, side_arr, mixed, outs, H):
    cpos = np.flatnonzero(cand)
    m = len(cpos)
    if m == 0:
        return dict(n=0, R_net=0.0, dd=0.0, rdd=0.0, t=0.0, ok=True)
    oL = outs.get(1, {}).get(H)
    oS = outs.get(-1, {}).get(H)
    rrs = []
    i = 0
    while i < m:
        p = int(cpos[i])
        sd = int(side_arr[p]) if mixed else fixed_side
        o = oL if sd > 0 else oS
        if o is None:
            break
        ep = int(o["exit_p"][p])
        if ep < 0:
            break
        rrs.append(float(o["rr"][p]))
        if len(rrs) > MAX_TRADES:
            return dict(n=-1, R_net=0.0, dd=0.0, rdd=0.0, t=0.0, ok=False, capped=True)
        i = int(np.searchsorted(cpos, ep, side="left"))
    n = len(rrs)
    if n == 0:
        return dict(n=0, R_net=0.0, dd=0.0, rdd=0.0, t=0.0, ok=True)
    rr = np.asarray(rrs, dtype=np.float64)
    eq = np.cumsum(rr)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    peak = np.maximum(peak, 0.0)
    dd = float(np.max(peak - eq))
    tot = float(rr.sum())
    mean = tot / n
    sd = float(rr.std(ddof=1)) if n > 1 else 0.0
    tstat = mean / (sd / math.sqrt(n)) if sd > 0 else 0.0
    rdd = tot / dd if dd > 0 else (999.0 if tot > 0 else 0.0)
    return dict(n=n, R_net=round(tot, 4), dd=round(dd, 4), rdd=round(rdd, 3),
                t=round(tstat, 3), ok=True)


def sides_needed(g):
    if g["dirn"] == 2:
        return {-1}
    if g["dirn"] == 1:
        return {1}
    if g["trend"] == 1:
        return {1, -1}
    return {1}


def evaluate_window(sym, pf, d1, d2, genomes, res, wkey, log_every=0):
    """Evalue genomes sur une fenetre ; remplit res[g['gid']][wkey]."""
    mir = M.Mirror(sym, plateau_filter=pf)
    fw = FastWindow(mir, d1, d2)
    if fw.Nw <= 0:
        return
    groups = defaultdict(list)
    for g in genomes:
        groups[(g["sl"], g["tp"], g["trail"])].append(g)
    t0 = time.time()
    for ci, (cfg, glist) in enumerate(sorted(groups.items())):
        P, Q, TR = cfg
        Hs = tuple(sorted(set(g["hold"] for g in glist)))
        sides = set()
        for g in glist:
            sides |= sides_needed(g)
        outs = {}
        for sd in sorted(sides):
            outs[sd] = precompute_outcomes(mir, fw.i0, fw.i1, sd, P, Q, TR,
                                           volf=0, Hs=Hs)
        for g in glist:
            cand, fixed_side, side_arr, mixed = fw.candidate(g)
            st = greedy_stats(cand, fixed_side, side_arr, mixed, outs, g["hold"])
            res[g["gid"]][wkey] = st
        del outs
    if log_every:
        print("    [%s %s] %d genomes en %.1fs" % (
            sym, wkey, len(genomes), time.time() - t0), flush=True)
    fw.clear()
    del fw, mir
    gc.collect()


def eval_genomes(sym_list, genomes, log=True):
    """Genomes tous symboles : evalue C puis post, retourne dict gid -> stats."""
    res = {}
    for g in genomes:
        res[g["gid"]] = {}
    for sym in sym_list:
        gl = [g for g in genomes if g["sym"] == sym]
        if not gl:
            continue
        t0 = time.time()
        evaluate_window(sym, True, C_D1, C_D2, gl, res, "C")
        if log:
            print("  %s C ok (%d) %.1fs" % (sym, len(gl), time.time() - t0), flush=True)
        t0 = time.time()
        evaluate_window(sym, False, P_D1, P_D2, gl, res, "P")
        if log:
            print("  %s post ok (%d) %.1fs" % (sym, len(gl), time.time() - t0), flush=True)
    return res


# ============================================================ genomes / tags
def tag_of(g):
    def ft(x):
        return ("%g" % float(x))
    return ("F55_L%d_l%d_T%s_t%s_R0_V0_S%d_D%d_A14_O%.2f_X%d_"
            "P%.2f_Q%.2f_TR%d_H%d" % (
                g["look"], g["look2"], ft(g["thr"]), ft(g["thr2"]),
                g["sess"], g["dirn"], g["off"], g["rev"],
                g["sl"], g["tp"], g["trail"], g["hold"]))


def make_genome(gid, sym, L, l, X, T, t, trend, sess, dirn, P, Q, TR, H):
    return dict(gid=gid, sym=sym, look=int(L), look2=int(l), rev=int(X),
                thr=float(T), thr2=float(t), trend=int(trend), sess=int(sess),
                dirn=int(dirn), volf=0, off=0.50, sl=float(P), tp=float(Q),
                trail=int(TR), hold=int(H))


def gen_genomes(sym, N, seed=1, include_seeds=True):
    rng = random.Random(seed)
    out = []
    gid = 0
    def add(L, l, X, T, t, trend, sess, dirn, P, Q, TR, H):
        nonlocal gid
        g = make_genome("%s#%d" % (sym, gid), sym, L, l, X, T, t,
                        trend, sess, dirn, P, Q, TR, H)
        gid += 1
        out.append(g)

    if include_seeds:
        for (L, l, X, T, t) in QUARTER_SEEDS:
            if L not in VALID_IDS or l not in VALID_IDS or X not in VALID_IDS:
                continue
            for (P, Q, TR, H) in SEED_EXITS:
                add(L, l, X, T, t, rng.choice([0, 1]), 0, 1, P, Q, TR, H)
            for (P, Q, TR, H) in SEED_EXITS_SPARSE:
                add(L, l, X, T, t, 0, 0, 1, P, Q, TR, H)
        # M4 / sessions 17, trail 1227
        for (L, l, X, T, t) in [(1, 80, 1, 10, 25), (1, 82, 1, 10, 25),
                                 (1, 1, 1, 10, 10), (65, 1, 1, 20, 10),
                                 (10, 0, 1, 25, 25), (7, 5, 69, 25, 25)]:
            for sess in (16, 17):
                for H in (48, 96, 144):
                    add(L, l, X, T, t, rng.choice([0, 1]), sess, 1,
                        2.5, 8.0, 1227, H)
        # M3 short lundi / M2 heures / autres sessions
        for X in (135, 139, 131, 142, 149, 150):
            for sess in (0, 6, 12, 17):
                for H in (24, 48):
                    add(130, 130, X, 25, 25, 0, sess, 2, 2.5, 8.0, 0, H)
                    add(130, 130, X, 25, 25, 0, sess, 1, 2.5, 8.0, 0, H)
        # W3-B F55_L26 USA30 / L26 sur les autres
        for (l, X) in [(0, 41), (11, 41), (39, 40), (9, 41), (6, 41)]:
            for H in (24, 48, 96):
                add(26, l, X, 25, 25, 0, 0, 1, 2.5, 8.0, 0, H)
        # W4 ESP L10 l0 X62 H288 : X62 non porte -> X1 + H 144
        for X in (1, 62, 10, 11):
            if X not in VALID_IDS:
                continue
            for H in (96, 144):
                add(10, 0, X, 25, 25, 0, 0, 1, 2.5, 8.0, 0, H)
        # M5 USA30 L75 l4 X72/X29
        for l in (4, 0, 1, 10):
            for X in (72, 29, 66, 69, 11, 76):
                for H in (48, 96, 144):
                    add(75, l, X, 25, 25, 0, 0, 1, 2.5, 8.0, 0, H)

    def rand_exit():
        P = rng.choice([1.5, 2.5])
        Q = rng.choice([4.0, 8.0])
        TR = rng.choice([0, 1227])
        H = rng.choice([24, 48, 96, 144])
        return P, Q, TR, H

    def rand_signal_ids():
        # melange uniforme / biaise prometteur
        r = rng.random()
        if r < 0.55:
            X = rng.choice(PROMISING_X)
        else:
            X = rng.choice(VALID_IDS)
        if rng.random() < 0.65:
            L = rng.choice(GOOD_HTF)
            l = rng.choice(GOOD_HTF)
        else:
            L = rng.choice(VALID_IDS)
            l = rng.choice(VALID_IDS)
        return L, l, X

    def rand_flags():
        trend = 1 if rng.random() < 0.35 else 0
        # evite doublon dir 0/trend 0 == dir 1/trend 0
        if trend == 0:
            dirn = 2 if rng.random() < 0.20 else 1
        else:
            r = rng.random()
            dirn = 2 if r < 0.18 else (0 if r < 0.50 else 1)
        if rng.random() < 0.45:
            sess = rng.choice([0, 16, 17, 6, 12, 15])
        else:
            sess = rng.randrange(19)
        return trend, sess, dirn

    def rand_thr(cid):
        if cid in THR_IDS:
            return rng.choice(THRESH_VALS)
        return 25.0

    while len(out) < N:
        r = rng.random()
        if r < 0.45:
            L, l, X = rand_signal_ids()
        elif r < 0.65:
            # X prometteur fort, HTF biaise
            L = rng.choice(GOOD_HTF)
            l = rng.choice(GOOD_HTF)
            X = rng.choice(PROMISING_X)
        elif r < 0.80:
            # quartiers M3/ids 130-150 : X dans 130..150, HTF large
            L = rng.choice(GOOD_HTF + [rng.choice(VALID_IDS)])
            l = rng.choice(GOOD_HTF + [rng.choice(VALID_IDS)])
            X = rng.randrange(130, 151)
        else:
            L = rng.choice(VALID_IDS)
            l = rng.choice(VALID_IDS)
            X = rng.choice(VALID_IDS)
        T = rand_thr(L)
        t = rand_thr(l)
        # X uses thr T (F55 InpRev partage thr) : si X sensible, T doit exister
        if X in THR_IDS and L not in THR_IDS:
            T = rng.choice(THRESH_VALS)
        trend, sess, dirn = rand_flags()
        P, Q, TR, H = rand_exit()
        add(L, l, X, T, t, trend, sess, dirn, P, Q, TR, H)
    return out[:N]


# ============================================================ stats / filtre
def passes(stC, stP, nmin=80, tmin=1.0):
    if not stC or not stP:
        return False
    if stC.get("n", 0) < nmin or stP.get("n", 0) < nmin:
        return False
    if stC.get("n", 0) < 0 or stP.get("n", 0) < 0:
        return False
    if stC["R_net"] <= 0 or stP["R_net"] <= 0:
        return False
    if stC["t"] <= tmin or stP["t"] <= tmin:
        return False
    return True


def score_row(g, stC, stP):
    rdd_min = min(stC["rdd"], stP["rdd"])
    rdd_sum = (stC["R_net"] + stP["R_net"]) / max(1e-9, stC["dd"] + stP["dd"])
    return dict(
        gid=g["gid"], tag=tag_of(g), sym=g["sym"],
        nC=stC["n"], R_C=stC["R_net"], ddC=stC["dd"], rddC=stC["rdd"], tC=stC["t"],
        nP=stP["n"], R_P=stP["R_net"], ddP=stP["dd"], rddP=stP["rdd"], tP=stP["t"],
        min_rdd=round(rdd_min, 3), pool_rdd=round(rdd_sum, 3),
        n_tot=stC["n"] + stP["n"], R_tot=round(stC["R_net"] + stP["R_net"], 3),
        genome={k: g[k] for k in ("look", "look2", "rev", "thr", "thr2",
                                   "trend", "sess", "dirn", "volf", "off",
                                   "sl", "tp", "trail", "hold")})


# ============================================================ validation exacte
def validate_rows(rows, out_json, top=20):
    """Rejoue les meilleurs via Mirror.stats (chemin exact Mirror.run)."""
    val = []
    by_sym = defaultdict(list)
    for r in rows[:max(top * 3, 60)]:
        by_sym[r["sym"]].append(r)
    # on garde les top demandes par score (rows deja tries)
    keep_by_sym = defaultdict(list)
    cnt = 0
    for r in rows:
        if cnt >= top:
            break
        keep_by_sym[r["sym"]].append(r)
        cnt += 1
    for sym, rs in keep_by_sym.items():
        t0 = time.time()
        mirC = M.Mirror(sym, plateau_filter=True)
        mirP = M.Mirror(sym, plateau_filter=False)
        for r in rs:
            tag = r["tag"]
            stC = mirC.stats(tag, C_D1, C_D2)
            # stats attend net_stats -> utilise methode
            stP = mirP.stats(tag, P_D1, P_D2)
            stV = mirP.stats(tag, V_D1, V_D2)
            row = dict(r)
            row["exact_C"] = stC
            row["exact_P"] = stP
            row["exact_2021_2022"] = stV
            val.append(row)
            print("  EXACT %s %s | C n=%d R=%.2f dd=%.2f rdd=%.2f t=%.2f | P n=%d R=%.2f dd=%.2f rdd=%.2f t=%.2f | 21-22 n=%d R=%.2f t=%.2f" % (
                sym, tag[:48], stC["n"], stC["R_net"], stC["dd"], stC["rdd"], stC["t"],
                stP["n"], stP["R_net"], stP["dd"], stP["rdd"], stP["t"],
                stV["n"], stV["R_net"], stV["t"]), flush=True)
        del mirC, mirP
        gc.collect()
        print("  valide %s (%d tags) en %.1fs" % (sym, len(rs), time.time() - t0), flush=True)
    val.sort(key=lambda x: -min(x["exact_C"]["rdd"], x["exact_P"]["rdd"]))
    with open(out_json, "w") as f:
        json.dump(val, f, indent=1)
    return val


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["search", "validate", "mutate"], default="search")
    ap.add_argument("--n", type=int, default=4500, help="genomes par symbole")
    ap.add_argument("--symbols", default="all")
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "idx_mirror_search_raw.json"))
    ap.add_argument("--valid-out", default=os.path.join(ROOT, "results", "idx_mirror_search_validated.json"))
    ap.add_argument("--load", default=None, help="json genomes/resultats precedent (mutate)")
    ap.add_argument("--n-mut", type=int, default=2000)
    args = ap.parse_args()

    if args.mode == "validate":
        raw = json.load(open(args.load or args.out))
        rows = raw["top"] if isinstance(raw, dict) and "top" in raw else raw
        validate_rows(rows, args.valid_out, top=args.top)
        return

    syms = SYMBOLS if args.symbols == "all" else [s.strip() for s in args.symbols.split(",") if s.strip()]
    if args.mode == "mutate":
        raw = json.load(open(args.load or args.out))
        rows = raw["top"] if isinstance(raw, dict) and "top" in raw else raw
        # top par symbole pour mutations
        per_sym = defaultdict(list)
        for r in rows:
            per_sym[r["sym"]].append(r)
        genomes = []
        gid = 0
        rng = random.Random(args.seed)
        for sym in syms:
            cand = per_sym.get(sym, [])[:8]
            if not cand:
                continue
            for k in range(args.n_mut // max(1, len(syms))):
                base = rng.choice(cand)["genome"]
                g = dict(base)
                # mutation d'un a deux genes
                for _ in range(1 if rng.random() < 0.7 else 2):
                    ax = rng.choice(["L", "l", "X", "trend", "sess", "dirn", "P", "Q", "TR", "H", "thr", "thr2"])
                    if ax == "L": g["look"] = rng.choice(PROMISING_X if rng.random() < 0.5 else VALID_IDS)
                    elif ax == "l": g["look2"] = rng.choice(GOOD_HTF if rng.random() < 0.6 else VALID_IDS)
                    elif ax == "X": g["rev"] = rng.choice(PROMISING_X if rng.random() < 0.7 else VALID_IDS)
                    elif ax == "trend": g["trend"] = 1 - g["trend"]
                    elif ax == "sess": g["sess"] = rng.randrange(19)
                    elif ax == "dirn": g["dirn"] = rng.choice([1, 2, 0])
                    elif ax == "P": g["sl"] = rng.choice([1.5, 2.5])
                    elif ax == "Q": g["tp"] = rng.choice([4.0, 8.0])
                    elif ax == "TR": g["trail"] = rng.choice([0, 1227])
                    elif ax == "H": g["hold"] = rng.choice([24, 48, 96, 144])
                    elif ax == "thr": g["thr"] = rng.choice(THRESH_VALS)
                    elif ax == "thr2": g["thr2"] = rng.choice(THRESH_VALS)
                if g["trend"] == 0 and g["dirn"] == 0:
                    g["dirn"] = 1
                g = make_genome("%s#m%d" % (sym, gid), sym, g["look"], g["look2"],
                                g["rev"], g["thr"], g["thr2"], g["trend"], g["sess"],
                                g["dirn"], g["sl"], g["tp"], g["trail"], g["hold"])
                gid += 1
                genomes.append(g)
        # ajoute aussi un peu de random frais
        for sym in syms:
            fres = gen_genomes(sym, max(0, args.n_mut // (3 * max(1, len(syms)))),
                               seed=args.seed + 77, include_seeds=False)
            genomes.extend(fres)
        res = eval_genomes(syms, genomes, log=True)
        rows_new = []
        for g in genomes:
            r = res[g["gid"]]
            stC, stP = r.get("C"), r.get("P")
            if passes(stC, stP):
                rows_new.append(score_row(g, stC, stP))
        # merge avec ancien top
        old_rows = []
        if isinstance(raw, dict) and "top" in raw:
            old_rows = raw["top"]
        all_rows = old_rows + rows_new
        all_rows.sort(key=lambda x: (-x["min_rdd"], -x["tC"] - x["tP"]))
        out = dict(n_eval=len(genomes), rows=all_rows[:2000], top=all_rows[:200])
        with open(args.out, "w") as f:
            json.dump(out, f, indent=1)
        print("mutate: %d genomes, %d passent, top min_rdd=%.2f" % (
            len(genomes), len(rows_new), all_rows[0]["min_rdd"] if all_rows else 0))
        return

    # ---- search
    all_genomes = []
    gid = 0
    for sym in syms:
        gs = gen_genomes(sym, args.n, seed=args.seed + abs(hash(sym)) % 100000,
                         include_seeds=True)
        for g in gs:
            g["gid"] = "%s#%d" % (sym, gid)
            all_genomes.append(g)
            gid += 1
    print("search: %d genomes sur %d symboles (C+post)" % (len(all_genomes), len(syms)), flush=True)
    res = eval_genomes(syms, all_genomes, log=True)
    rows = []
    for g in all_genomes:
        r = res[g["gid"]]
        stC, stP = r.get("C"), r.get("P")
        if passes(stC, stP):
            rows.append(score_row(g, stC, stP))
    rows.sort(key=lambda x: (-x["min_rdd"], -min(x["tC"], x["tP"])))
    out = dict(n_eval=len(all_genomes), symbols=syms, rows=rows[:3000], top=rows[:200])
    with open(args.out, "w") as f:
        json.dump(out, f, indent=1)
    print("search termine: %d genomes evalues, %d passent filtre, top min_rdd=%.2f" % (
        len(all_genomes), len(rows), rows[0]["min_rdd"] if rows else 0), flush=True)
    for r in rows[:20]:
        print("  %-14s minRDD=%6.2f C n=%4d R=%7.2f dd=%6.2f t=%5.2f | P n=%4d R=%7.2f dd=%6.2f t=%5.2f | %s" % (
            r["sym"], r["min_rdd"], r["nC"], r["R_C"], r["ddC"], r["tC"],
            r["nP"], r["R_P"], r["ddP"], r["tP"], r["tag"]), flush=True)


if __name__ == "__main__":
    main()
