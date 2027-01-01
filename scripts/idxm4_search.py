"""M4 genetic / beam search maximizing R/dd (selection on t_adj + year penalty) on C 2013-2017.
Rules = AND of k=2..4 conditions among ~60-68 1D quantile conditions + 1 exit option.
Runs beam search per exit + simple GA (pop 200 x 20 gen) on pooled and per-symbol samples
(1 bar in 4).  Selection uses ONLY C (2013-2017)."""
import os, sys, json, time, random
import numpy as np
import idxm4_common as C

WORK = C.WORK
FEAT = C.FEAT_NAMES
FI = {n: i for i, n in enumerate(FEAT)}

COND_FEATS = ["rsi", "bbpos", "bbwidth", "pos20", "pos50", "d_ema50", "d_ema200",
              "ema50_200", "atr_ratio", "volr20", "ret1", "ret3", "ret6",
              "h4_atr_ratio", "m30_d_e200", "m30_ema50_200", "hour"]
EXITS = C.EXITS
NE = len(EXITS)
STEP = 4.0


def load_samp(syms):
    """Load 1-in-4 C samples and build per-exit validity (ATR/price>1e-4, no big gap)."""
    Fs, Rs, ts, ys, sidx, Vs = [], [], [], [], [], []
    for si, s in enumerate(syms):
        d = np.load(os.path.join(WORK, "sampC_%s.npz" % s))
        idx = d["idx"]
        full = np.load(os.path.join(WORK, "fullC_%s.npz" % s))
        tf = full["t"]; atr = full["atr"]; cf = full["c"]
        valid_bar = (atr[idx] / np.maximum(cf[idx], 1e-12) > 1e-4) & (cf[idx] > 0)
        Ns = len(idx)
        V = np.zeros((NE, Ns), dtype=bool)
        for e in range(NE):
            h = EXITS[e][1]
            gap_ok = (tf[idx + h] - tf[idx]) <= h * 900
            V[e] = valid_bar & gap_ok
        Fs.append(d["F"]); Rs.append(d["R"]); ts.append(d["t"])
        ys.append((d["year"] - 2013).astype(np.int8))
        sidx.append(np.full(Ns, si, dtype=np.int8))
        Vs.append(V)
        del full
    F = np.concatenate(Fs, axis=0)
    R = np.concatenate(Rs, axis=1)  # (12,N)
    t = np.concatenate(ts)
    year = np.concatenate(ys)
    symi = np.concatenate(sidx)
    V = np.concatenate(Vs, axis=1)  # (12,N)
    return F, R, t, year, symi, V


def build_conditions(F, qs=(10, 25, 75, 90)):
    conds = []  # (feat_name, op, thr)
    for fn in COND_FEATS:
        v = F[:, FI[fn]]
        vv = v[np.isfinite(v)]
        q = np.quantile(vv, [x / 100.0 for x in qs])
        specs = [("<", q[0]), ("<", q[1]), (">", q[2]), (">", q[3])]
        seen = set()
        for op, thr in specs:
            key = (fn, op, round(float(thr), 9))
            if key in seen:
                continue
            seen.add(key)
            conds.append((fn, op, float(thr)))
    # dedupe masks (discrete features can yield identical thresholds)
    masks = []
    keep = []
    for (fn, op, thr) in conds:
        v = F[:, FI[fn]]
        m = (v < thr) if op == "<" else (v > thr)
        if any(np.array_equal(m, old) for old in masks):
            continue
        masks.append(m)
        keep.append((fn, op, thr))
    return keep, masks


def make_rule_mask(F, conds, cond_meta):
    """conds = list of condition ids -> boolean mask over F rows."""
    m = np.ones(F.shape[0], dtype=bool)
    for c in conds:
        fn, op, thr = cond_meta[c]
        v = F[:, FI[fn]]
        m &= (v < thr) if op == "<" else (v > thr)
    return m


class Evaluator:
    def __init__(self, R, year, masks, valid=None, nmin=2000):
        self.R = R
        self.year = year
        self.masks = masks
        self.valid = valid
        self.nmin = nmin
        self.n_eval = 0
        self.cache = {}

    def fit_exit(self, mask, e):
        self.n_eval += 1
        if self.valid is not None:
            inds = np.flatnonzero(mask & self.valid[e])
        else:
            inds = np.flatnonzero(mask)
        n = inds.size
        if n < self.nmin:
            return -1e9, None
        r = self.R[e][inds]
        mean = float(r.mean()); std = float(r.std())
        if std <= 1e-9:
            return -1e9, None
        tnaive = mean / std * np.sqrt(n)
        hold = EXITS[e][1]
        tadj = tnaive / np.sqrt(hold / STEP)
        ys = self.year[inds]
        sums = np.bincount(ys, weights=r, minlength=5)
        cnts = np.bincount(ys, minlength=5)
        means = np.where(cnts >= 30, sums / np.maximum(cnts, 1), np.nan)
        ok = ~np.isnan(means)
        miny = float(np.nanmin(means)) if ok.any() else 0.0
        score = tadj + 3.0 * min(0.0, miny)
        return score, dict(tadj=float(tadj), mean=mean, n=int(n), miny=miny)

    def fit_rule(self, conds, e):
        key = (tuple(conds), e)
        v = self.cache.get(key)
        if v is not None:
            return v
        if len(conds) < 2 or len(conds) > 4:
            out = (-1e9, None)
            self.cache[key] = out
            return out
        m = self.masks[conds[0]].copy()
        for c in conds[1:]:
            m &= self.masks[c]
        out = self.fit_exit(m, e)
        self.cache[key] = out
        return out


def beam_search(ev, cond_feat, beam=30, maxk=4, nmin=2000, log=True):
    ncond = len(ev.masks)
    # results per exit
    best_rules = []  # (score, tuple conds, exit)
    total_levels = 0
    for e in range(NE):
        t0 = time.time()
        # level 1
        scored = []
        for c in range(ncond):
            sc, st = ev.fit_exit(ev.masks[c], e)
            if sc > -1e8:
                scored.append((sc, (c,)))
        scored.sort(key=lambda x: -x[0])
        beam_items = [(sc, cset) for sc, cset in scored[:beam]]
        all_top = []
        prev_best = -1e9
        stall = 0
        for k in range(2, maxk + 1):
            cand = {}
            for sc_p, cset in beam_items:
                pm = ev.masks[cset[0]].copy()
                for cc in cset[1:]:
                    pm &= ev.masks[cc]
                usedf = {cond_feat[c] for c in cset}
                for c in range(ncond):
                    if cond_feat[c] in usedf:
                        continue
                    ncs = tuple(sorted(cset + (c,)))
                    if ncs in cand:
                        continue
                    nm = pm & ev.masks[c]
                    if nm.sum() < nmin:
                        cand[ncs] = -1e9
                        continue
                    sc, st = ev.fit_exit(nm, e)
                    cand[ncs] = sc
            items = [(sc, cset) for cset, sc in cand.items() if sc > -1e8]
            total_levels += len(cand)
            if not items:
                break
            items.sort(key=lambda x: -x[0])
            beam_items = items[:beam]
            all_top.extend(items[:max(beam, 8)])
            cur_best = beam_items[0][0]
            if cur_best <= prev_best + 0.005 and k >= 3:
                stall += 1
            else:
                stall = 0
            prev_best = max(prev_best, cur_best)
            if stall >= 1:  # stop if no improvement at this level (k>=3)
                break
        all_top.sort(key=lambda x: -x[0])
        seen = set()
        keep = []
        for sc, cset in all_top:
            if cset in seen:
                continue
            seen.add(cset)
            keep.append((float(sc), cset, e))
            if len(keep) >= 12:
                break
        best_rules.extend(keep)
        if log:
            st = ev.fit_rule(keep[0][1], e)[1] if keep else None
            if st:
                print("  exit %-22s ev %d best %.3f n=%d tadj=%.2f mean=%.4f miny=%.3f  %.1fs" % (
                    EXITS[e][0], ev.n_eval, keep[0][0], st["n"], st["tadj"], st["mean"],
                    st["miny"], time.time() - t0), flush=True)
    best_rules.sort(key=lambda x: -x[0])
    return best_rules, total_levels


def ga_search(ev, cond_feat, ncond, pop=200, gens=20, seed_rules=None, seed=42, maxk=4, nmin=2000):
    rng = random.Random(seed)
    feat_ids = [FI[f] for f in COND_FEATS]
    cond_feat_id = np.array([FI[cond_feat[c]] for c in range(ncond)])
    # feature -> list of cond ids
    by_feat = {}
    for c in range(ncond):
        by_feat.setdefault(int(cond_feat_id[c]), []).append(c)
    feats = list(by_feat.keys())

    def rand_cond(exclude=()):
        for _ in range(50):
            f = rng.choice(COND_FEATS)
            fid = FI[f]
            if fid in exclude:
                continue
            if fid in by_feat:
                return rng.choice(by_feat[fid])
        return None

    def clean(cset):
        cset = sorted(set(int(c) for c in cset))
        out = []
        used = set()
        for c in cset:
            if cond_feat_id[c] in used:
                continue
            used.add(cond_feat_id[c]); out.append(c)
        return tuple(out)

    def rand_genome():
        k = rng.choice([2, 2, 3, 3, 4])
        cs = set()
        for _ in range(k * 4):
            if len(cs) >= k:
                break
            c = rand_cond()
            if c is not None:
                cs.add(c)
        cs = clean(cs)
        if len(cs) < 2:
            cs = tuple(sorted(rng.sample(range(ncond), 2)))
        return (cs, rng.randrange(NE))

    pop_list = []
    if seed_rules:
        sr = [r for r in seed_rules if len(r[1]) >= 2][:int(pop * 0.25)]
        for sc, cset, e in sr:
            pop_list.append((tuple(cset), e))
    while len(pop_list) < pop:
        pop_list.append(rand_genome())

    best_overall = None
    for g in range(gens):
        scored = []
        for genome in pop_list:
            cs, e = genome
            sc, st = ev.fit_rule(cs, e)
            scored.append((sc, genome))
        scored.sort(key=lambda x: -x[0])
        if best_overall is None or scored[0][0] > best_overall[0]:
            best_overall = scored[0]
        if g == gens - 1:
            break
        elites = [g for _, g in scored[:int(pop * 0.15)]]
        newpop = list(elites)
        while len(newpop) < pop:
            # tournament
            def pick():
                a = rng.choice(scored); b = rng.choice(scored)
                return (a if a[0] > b[0] else b)[1]
            p1 = pick(); p2 = pick()
            cs1, e1 = p1; cs2, e2 = p2
            # crossover
            if rng.random() < 0.5:
                pool = list(cs1) + list(cs2)
                rng.shuffle(pool)
                k = rng.choice([2, 3, 4])
                cs = clean(pool[:k])
                if len(cs) < 2:
                    cs = cs1
                e = e1 if rng.random() < 0.5 else e2
            else:
                cs, e = cs1, e1
            # mutation: one condition (replace/add/remove) and/or exit
            cs = list(cs)
            if rng.random() < 0.75:
                r = rng.random()
                if r < 0.45 and cs:
                    idx = rng.randrange(len(cs))
                    cs.pop(idx)
                    used = {int(cond_feat_id[c]) for c in cs}
                    c = rand_cond(used)
                    if c is not None:
                        cs.append(c)
                elif r < 0.8 and len(cs) < maxk:
                    used = {int(cond_feat_id[c]) for c in cs}
                    c = rand_cond(used)
                    if c is not None:
                        cs.append(c)
                elif cs:
                    idx = rng.randrange(len(cs))
                    cs[idx] = rand_cond({int(cond_feat_id[c]) for j, c in enumerate(cs) if j != idx})
            if rng.random() < 0.2:
                e = rng.randrange(NE)
            cs = clean(cs)
            if len(cs) < 2:
                cs = tuple(sorted(rng.sample(range(ncond), 2)))
            newpop.append((cs, e))
        pop_list = newpop
    return best_overall, ev.n_eval


def cond_labels(cond_meta):
    return ["%s%s%.6g" % (f, op, t) for (f, op, t) in cond_meta]


def run_dataset(name, syms, do_ga=True):
    t0 = time.time()
    F, R, ts, year, symi, V = load_samp(syms)
    npz = np.load(os.path.join(WORK, "condmeta_pool.npz"), allow_pickle=True)
    cond_meta = [(str(a), str(b), float(c)) for a, b, c in npz["conds"]]
    masks = []
    for (fn, op, thr) in cond_meta:
        v = F[:, FI[fn]]
        masks.append((v < thr) if op == "<" else (v > thr))
    cond_feat = [c[0] for c in cond_meta]
    ev = Evaluator(R, year, masks, valid=V, nmin=2000)
    print("[%s] N=%d ncond=%d exits=%d" % (name, F.shape[0], len(cond_meta), NE), flush=True)
    best_rules, lev = beam_search(ev, cond_feat, beam=30, maxk=4, nmin=2000)
    print("[%s] beam done ev=%d (incl %d candidate sets) %.1fs" % (
        name, ev.n_eval, lev, time.time() - t0), flush=True)
    ga_best = None
    if do_ga:
        ga_best, evn = ga_search(ev, cond_feat, len(cond_meta), pop=200, gens=20,
                                 seed_rules=best_rules, seed=42, maxk=4, nmin=2000)
        print("[%s] GA done ev=%d best %.3f" % (name, ev.n_eval, ga_best[0] if ga_best else -1), flush=True)
    # collect unique top candidates (score, conds, exit)
    cands = {}
    for sc, cset, e in best_rules:
        cands[(cset, e)] = max(cands.get((cset, e), -1e9), sc)
    if ga_best is not None:
        cs, e = ga_best[1]
        cands[(tuple(cs), e)] = max(cands.get((tuple(cs), e), -1e9), ga_best[0])
    # recompute stats for candidates and sort
    out_c = []
    for (cset, e), sc in cands.items():
        sc2, st = ev.fit_rule(tuple(cset), e)
        if st is None:
            continue
        out_c.append(dict(score=float(sc2), cond_ids=[int(c) for c in cset],
                          cond_text=[cond_labels(cond_meta)[c] for c in cset],
                          exit=int(e), exit_name=EXITS[e][0], **st))
    out_c.sort(key=lambda x: -x["score"])
    top = out_c[:60]
    res = dict(dataset=name, syms=syms, n_total=int(F.shape[0]),
               n_conditions=len(cond_meta), conditions=cond_labels(cond_meta),
               n_eval=int(ev.n_eval), elapsed=float(time.time() - t0),
               top=top, ga_best=None if ga_best is None else float(ga_best[0]))
    # save condition meta globally on pool
    path = os.path.join(WORK, "search_%s.json" % name)
    json.dump(res, open(path, "w"), indent=1)
    # save condition definitions (needed by refinement) for this dataset
    np.savez(os.path.join(WORK, "condmeta_%s.npz" % name),
             conds=np.array([[fn, op, repr(thr)] for fn, op, thr in cond_meta], dtype=object))
    print("[%s] saved %s top %.3f (n=%d mean=%.4f tadj=%.2f) ev=%d %.1fs" % (
        name, path, top[0]["score"] if top else -9, top[0]["n"] if top else 0,
        top[0]["mean"] if top else 0, top[0]["tadj"] if top else 0,
        ev.n_eval, time.time() - t0), flush=True)
    return res


if __name__ == "__main__":
    which = sys.argv[1:] if len(sys.argv) > 1 else ["pool"] + C.SYMS
    # ensure pooled condition thresholds are built from pool sample and reused
    pool_meta = None
    if "pool" in which or any(w in C.SYMS for w in which):
        Fp, Rp, tp, yp, sp, Vp = load_samp(C.SYMS)
        pool_meta, pool_masks = build_conditions(Fp)
        cm_path = os.path.join(WORK, "condmeta_pool.npz")
        np.savez(cm_path, conds=np.array([[fn, op, repr(thr)] for fn, op, thr in pool_meta], dtype=object))
        del Fp, Rp, pool_masks, Vp
    for w in which:
        run_dataset(w, C.SYMS if w == "pool" else [w])
