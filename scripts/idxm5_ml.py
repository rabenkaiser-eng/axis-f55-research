# M5 ML: HistGradientBoostingRegressor sur forward R (h=12,48,96), importance + seuils
# split train 2013-2019 / test 2020-2026 et inverse. 1 process.
import os, json, time, sys
import numpy as np

ROOT = "C:/EAFarm"
OUT = os.path.join(ROOT, "work_idxm5")
SYMS = ["USA500IDXUSD","USATECHIDXUSD","USA30IDXUSD","DEUIDXEUR","FRAIDXEUR",
        "GBRIDXGBP","JPNIDXJPY","AUSIDXAUD","XAUUSD","ESPIDXEUR","EUSIDXEUR",
        "HKGIDXHKD","CHEIDXCHF","ITAIDXEUR","USSC2000IDXUSD"]
ML_STRIDE = 4  # 1/4 des lignes deja echantillonnees 1/6 -> ~1/24 des barres

def load_pool(syms, stride=ML_STRIDE):
    Xs, Ys, yrs, hrs, symids = [], [], [], [], []
    names = None
    for si, sym in enumerate(syms):
        z = np.load(os.path.join(OUT, f"ds_{sym}.npz"), allow_pickle=True)
        if names is None:
            names = [str(x) for x in z["feature_names"]]
        sl = slice(None, None, stride)
        Xs.append(z["X"][sl])
        Ys.append(np.vstack([z["R12"][sl], z["R48"][sl], z["R96"][sl]]).T)
        yrs.append(z["year"][sl].astype(np.int16))
        hrs.append(z["hour"][sl].astype(np.int8))
        symids.append(np.full(len(z["R12"][sl]), si, np.int8))
        z.close()
    return (np.vstack(Xs), np.vstack(Ys), np.concatenate(yrs),
            np.concatenate(hrs), np.concatenate(symids), names)

def main():
    t0 = time.time()
    X, Y, yr, hh, sid, names = load_pool(SYMS)
    print("ML pool", X.shape, "t", time.time()-t0, flush=True)
    # on retire minute deja retiree; rien a retirer
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(42)
    # echantillon d'entrainement plafonne ~180k lignes par fit
    res = {}
    models = {}
    for split_name, tr_mask, te_mask in [
            ("train_13_19__test_20_26", (yr >= 2013) & (yr <= 2019), (yr >= 2020) & (yr <= 2026)),
            ("train_20_26__test_13_19", (yr >= 2020) & (yr <= 2026), (yr >= 2013) & (yr <= 2019))]:
        res[split_name] = {}
        for hi, hname in enumerate(["h12","h48","h96"]):
            t1 = time.time()
            y = Y[:, hi]
            tr_idx = np.where(tr_mask)[0]
            if len(tr_idx) > 120000:
                tr_idx = rng.choice(tr_idx, 120000, replace=False)
            te_idx = np.where(te_mask & np.isfinite(y))[0]
            m = HistGradientBoostingRegressor(max_iter=60, learning_rate=0.08,
                    max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
                    early_stopping=False, random_state=42)
            m.fit(X[tr_idx], y[tr_idx])
            pred_te = m.predict(X[te_idx])
            yte = y[te_idx]
            # correlations
            from scipy.stats import spearmanr
            sp = spearmanr(pred_te, yte).statistic
            pe = np.corrcoef(pred_te, yte)[0, 1]
            # deciles
            q = np.quantile(pred_te, np.linspace(0, 1, 11))
            bins = np.clip(np.searchsorted(q, pred_te, side="right") - 1, 0, 9)
            dec_mean = np.array([yte[bins == b].mean() for b in range(10)])
            dec_n = np.array([(bins == b).sum() for b in range(10)])
            base = yte.mean()
            top_ex = dec_mean[9] - base
            bot_ex = dec_mean[0] - base
            # t ajuste du top decile vs baseline (approx, h)
            hval = int(hname[1:])
            t_top = dec_mean[9] / (yte[bins == 9].std() / np.sqrt(dec_n[9])) / np.sqrt(hval) if dec_n[9] > 1 else 0.0
            # permutation importance (1 repeat, 30k sample)
            pidx = rng.choice(te_idx, min(12000, len(te_idx)), replace=False)
            Xp = X[pidx].copy(); yp = y[pidx]
            base_pred = m.predict(Xp)
            base_mse = np.mean((base_pred - yp) ** 2)
            imp = np.zeros(X.shape[1])
            for fi in range(X.shape[1]):
                Xtmp = Xp.copy()
                Xtmp[:, fi] = rng.permutation(Xtmp[:, fi])
                pm = m.predict(Xtmp)
                imp[fi] = np.mean((pm - yp) ** 2) - base_mse
            order = np.argsort(-imp)
            top_feats = [{"feature": names[i], "imp_mse": float(imp[i])} for i in order[:25]]
            res[split_name][hname] = {
                "n_train": int(len(tr_idx)), "n_test": int(len(te_idx)),
                "spearman": float(sp), "pearson": float(pe),
                "decile_mean": dec_mean.tolist(), "decile_n": dec_n.tolist(),
                "baseline_test": float(base), "top_excess": float(top_ex),
                "bot_excess": float(bot_ex), "t_top_adj": float(t_top),
                "importance": top_feats,
                "sec": float(time.time()-t1),
            }
            models[(split_name, hname)] = m
            print(split_name, hname, f"sp={sp:.3f} top={dec_mean[9]:+.3f} bot={dec_mean[0]:+.3f} "
                  f"base={base:+.3f} t={t_top:.2f} {time.time()-t1:.1f}s", flush=True)
    # partial dependence grossiere + relations univaries par fenetre sur TOUTES les lignes (1/6)
    # on recharge les colonnes et les fenetres
    print("univariate relations...", flush=True)
    # top features union from all models
    top_union = []
    for sp_ in res:
        for hn in res[sp_]:
            for it in res[sp_][hn]["importance"][:12]:
                if it["feature"] not in top_union: top_union.append(it["feature"])
    # charger full dataset colonnes pour top features + cible h12/h48/h96
    fi_map = {n: i for i, n in enumerate(names)}
    cols = {n: [] for n in top_union}
    r12s, r48s, r96s, yrs = [], [], [], []
    for sym in SYMS:
        z = np.load(os.path.join(OUT, f"ds_{sym}.npz"), allow_pickle=True)
        Xf = z["X"]
        for n in top_union: cols[n].append(Xf[:, fi_map[n]])
        r12s.append(z["R12"]); r48s.append(z["R48"]); r96s.append(z["R96"])
        yrs.append(z["year"].astype(np.int16))
        z.close()
    Yall = np.vstack([np.concatenate(r12s), np.concatenate(r48s), np.concatenate(r96s)]).T
    yrall = np.concatenate(yrs)
    winA = (yrall >= 2013) & (yrall <= 2019)
    winB = (yrall >= 2020) & (yrall <= 2026)
    rel = {}
    for n in top_union:
        v = np.concatenate(cols[n])
        rel[n] = {}
        for hi, hname in enumerate(["h12","h48","h96"]):
            y = Yall[:, hi]
            d = {}
            for wname, wm in (("A_2013_2019", winA), ("B_2020_2026", winB)):
                ok = wm & np.isfinite(v) & np.isfinite(y)
                vv, yy = v[ok], y[ok]
                base = yy.mean()
                # correlation + relation par tercile (seuil = quantile 1/3 et 2/3 calcules sur la fenetre)
                qs = np.quantile(vv, [1/3, 2/3])
                lo = yy[vv <= qs[0]]; hi_ = yy[vv >= qs[1]]
                # seuil du split median (utile pour EA)
                d[wname] = {
                    "corr": float(np.corrcoef(vv, yy)[0, 1]) if len(vv) > 10 else 0.0,
                    "q33": float(qs[0]), "q67": float(qs[1]),
                    "mean_lo": float(lo.mean()), "mean_hi": float(hi_.mean()),
                    "ex_lo": float(lo.mean() - base), "ex_hi": float(hi_.mean() - base),
                    "n": int(len(vv)),
                }
            d["stable_sign"] = bool(np.sign(d["A_2013_2019"]["corr"]) == np.sign(d["B_2020_2026"]["corr"]))
            d["sign_curv"] = bool(np.sign(d["A_2013_2019"]["ex_lo"] - d["A_2013_2019"]["ex_hi"]) ==
                                  np.sign(d["B_2020_2026"]["ex_lo"] - d["B_2020_2026"]["ex_hi"]))
            rel[n][hname] = d
    # partial dependence du modele train_13_19 sur test 20_26 pour top 8 features h12 & h48
    pdp = {}
    for hname in ("h12", "h48"):
        m = models[("train_13_19__test_20_26", hname)]
        te = np.where((yr >= 2020) & (yr <= 2026))[0][::40][:12000]
        Xte = X[te].copy()
        pd_ = {}
        for n in [it["feature"] for it in res["train_13_19__test_20_26"][hname]["importance"][:8]]:
            fi = fi_map[n]
            v = Xte[:, fi]
            qs = np.quantile(v, np.linspace(0.05, 0.95, 10))
            vals = []
            for qv in qs:
                Xt = Xte.copy(); Xt[:, fi] = qv
                vals.append(float(m.predict(Xt).mean()))
            pd_[n] = {"grid_q": [float(x) for x in qs], "pred": vals}
        pdp[hname] = pd_
    out = {"splits": res, "univariate": rel, "pdp": pdp,
           "n_rows_full_sampled": int(len(yrall)), "top_union": top_union}
    with open(os.path.join(OUT, "ml_results.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("ML DONE", time.time()-t0, flush=True)

if __name__ == "__main__":
    main()
