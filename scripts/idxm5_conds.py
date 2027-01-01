# M5 conditions: contexte croise multi-indices + calendrier, par indice x fenetre (C / post-C)
import os, json, time
import numpy as np

ROOT = "C:/EAFarm"; OUT = os.path.join(ROOT, "work_idxm5")
SYMS = ["USA500IDXUSD","USATECHIDXUSD","USA30IDXUSD","DEUIDXEUR","FRAIDXEUR",
        "GBRIDXGBP","JPNIDXJPY","AUSIDXAUD","XAUUSD","ESPIDXEUR","EUSIDXEUR",
        "HKGIDXHKD","CHEIDXCHF","ITAIDXEUR","USSC2000IDXUSD"]
WANT = ["basket_ret_1h","basket_ret_4h","basket_ret_1d","breadth_1h","breadth_4h","breadth_1d",
        "basket_disp_1h","basket_disp_4h","basket_vol_1h","rs_1h","rs_4h","rs_1d",
        "us_agree_1h","us_diff_1h","us_agree_4h","us_diff_4h",
        "xau_us500_1h","xau_us500_agree_1h","usa500_ret_1h","usatech_ret_1h","xau_ret_1h",
        "usa500_ret_4h","xau_ret_4h","deu_ret_1h",
        "ret1_atr","ret3_atr","ret12_atr","ret24_atr","ret48_atr","ret288_atr",
        "rsi14","pos21","pos51","bbpos20","atr_ratio50","atr_pct","h4_bull","h4_pos21",
        "h4_atrr","h4_rsi","h4_e50_200","h4_d_e200","m30_pos21","m30_rsi","m30_ret1_atr",
        "volr20","volr50","cp","dll20","dhh20","dll50","dhh50","body_atr","range_atr",
        "bbw20_bp","e20_atr","e50_atr","e200_atr","e50_200_atr","h4_ret1_atr"]

def load():
    z0 = np.load(os.path.join(OUT, f"ds_{SYMS[0]}.npz"), allow_pickle=True)
    names = [str(x) for x in z0["feature_names"]]; z0.close()
    fi = [names.index(w) for w in WANT]
    Fs, Rs, yrs, hrs, dows, doms, mflags, ushols, sids, lids = [], [], [], [], [], [], [], [], [], []
    per_sym_rows = []
    for si, s in enumerate(SYMS):
        z = np.load(os.path.join(OUT, f"ds_{s}.npz"), allow_pickle=True)
        X = z["X"]; Fs.append(X[:, fi])
        Rs.append(np.vstack([z["R12"], z["R48"], z["R96"]]).T.astype(np.float32))
        yrs.append(z["year"]); hrs.append(z["hour"]); dows.append(z["dow"])
        doms.append(z["dom"]); mflags.append(z["mflag"]); ushols.append(z["ushol"])
        sids.append(np.full(len(z["year"]), si, np.int8))
        lids.append(np.arange(len(z["year"]), dtype=np.int32))
        z.close()
    d = {
        "F": np.vstack(Fs), "R": np.vstack(Rs), "year": np.concatenate(yrs),
        "hour": np.concatenate(hrs), "dow": np.concatenate(dows),
        "dom": np.concatenate(doms), "mflag": np.concatenate(mflags),
        "ushol": np.concatenate(ushols), "sid": np.concatenate(sids),
        "lid": np.concatenate(lids),
    }
    d["R"] = np.clip(d["R"], -50, 50)
    d["feat"] = {w: i for i, w in enumerate(WANT)}
    return d

def build_conditions(d):
    f = lambda n: d["F"][:, d["feat"][n]]
    h = d["hour"]
    C = {}
    c1 = f("basket_ret_1h"); c4 = f("basket_ret_4h"); cd = f("basket_ret_1d")
    b1 = f("breadth_1h"); b4 = f("breadth_4h"); bd = f("breadth_1d")
    dp = f("basket_disp_1h"); bv = f("basket_vol_1h")
    rs1 = f("rs_1h"); rs4 = f("rs_4h"); rsd = f("rs_1d")
    uag = f("us_agree_1h"); udf = f("us_diff_1h")
    uag4 = f("us_agree_4h"); udf4 = f("us_diff_4h")
    xu = f("xau_us500_agree_1h"); u5 = f("usa500_ret_1h"); xa = f("xau_ret_1h")
    r1 = f("ret1_atr"); r3 = f("ret3_atr"); r12 = f("ret12_atr"); r24 = f("ret24_atr")
    rsi = f("rsi14"); pos21 = f("pos21"); bb = f("bbpos20"); atrr = f("atr_ratio50")
    bull = f("h4_bull"); h4p = f("h4_pos21"); m30p = f("m30_pos21"); m30r = f("m30_rsi")
    cp = f("cp"); dll = f("dll20"); volr = f("volr20")
    # --- conditions contexte croise
    C["C_BASK_UP1H"] = c1 > 0
    C["C_BASK_UP1H_STR"] = c1 > 20
    C["C_BASK_DN1H"] = c1 < 0
    C["C_BASK_DN1H_STR"] = c1 < -20
    C["C_BASK_UP4H"] = c4 > 20
    C["C_BASK_DN4H"] = c4 < -20
    C["C_BASK_UP1D"] = cd > 50
    C["C_BASK_DN1D"] = cd < -50
    C["C_BREADTH_UP"] = b1 >= 0.75
    C["C_BREADTH_DN"] = b1 <= -0.75
    C["C_BREADTH_UP4H"] = b4 >= 0.75
    C["C_BREADTH_DN4H"] = b4 <= -0.75
    C["C_BREADTH_UP1D"] = bd >= 0.75
    C["C_BREADTH_DN1D"] = bd <= -0.75
    C["C_DISP_HIGH"] = dp > 12.7
    C["C_DISP_LOW"] = dp < 5.5
    C["C_BVOL_HIGH"] = bv > 17.5
    C["C_BVOL_LOW"] = bv < 6.0
    C["C_US_AGREE_UP"] = (uag == 1) & (u5 > 0)
    C["C_US_AGREE_DN"] = (uag == 1) & (u5 < 0)
    C["C_US_AGREE_UPSTR"] = (uag == 1) & (u5 > 20)
    C["C_US_AGREE_DNSTR"] = (uag == 1) & (u5 < -20)
    C["C_US_DISAGREE"] = uag == -1
    C["C_US_DISAGREE4H"] = uag4 == -1
    C["C_TECH_LEADS"] = udf > 10
    C["C_SPX_LEADS"] = udf < -10
    C["C_TECH_LEADS4H"] = udf4 > 30
    C["C_XAU_US_RISKON"] = (u5 > 10) & (xa < 0)
    C["C_XAU_US_RISKOFF"] = (u5 < -10) & (xa > 0)
    C["C_XAU_US_AGREE"] = xu == 1
    C["C_XAU_US_DIVERGE"] = xu == -1
    C["C_RS_LAGGARD"] = rs1 < -15
    C["C_RS_LEADER"] = rs1 > 15
    C["C_RS4_LAGGARD"] = rs4 < -32
    C["C_RS4_LEADER"] = rs4 > 32
    C["C_RS1D_LAGGARD"] = rsd < -70
    C["C_RS1D_LEADER"] = rsd > 70
    # --- own refs
    C["O_MR1H"] = r1 < -0.4
    C["O_MR12"] = r12 < -1.44
    C["O_RSI_LO"] = rsi < 35
    C["O_POS21_LO"] = pos21 < 0.25
    C["O_BB_LO"] = bb < -0.49
    C["O_CP_LO"] = cp < 0.21
    C["O_DLL20"] = dll > 3.63
    C["O_ATR_LOW"] = atrr < 0.8
    C["O_ATR_HIGH"] = atrr > 1.25
    C["O_H4BULL"] = bull == 1
    C["O_H4BEAR"] = bull == 0
    C["O_MR_H4BULL"] = (bull == 1) & (r1 < -0.4)
    C["O_MR_H4BEAR"] = (bull == 0) & (r1 < -0.4)
    C["O_MR_ATRLOW"] = (atrr < 0.8) & (r1 < -0.4)
    C["O_MR_ATRHIGH"] = (atrr > 1.25) & (r1 < -0.4)
    C["O_MR_M30OVERSOLD"] = (m30r < 35) & (r1 < -0.4)
    C["O_MR_M30POS"] = (m30p < 0.25) & (r1 < -0.4)
    C["O_MR_H4POS"] = (h4p > 0.75) & (r1 < -0.4)
    C["O_MR_VOLHI"] = (volr > 1.6) & (r1 < -0.4)
    # --- combos context x own
    C["X_BASKUP_MR1H"] = (c1 > 0) & (r1 < -0.4)
    C["X_BASKUP_MR12"] = (c1 > 0) & (r12 < -1.44)
    C["X_BASKUP_RSI"] = (c1 > 0) & (rsi < 39)
    C["X_BASKUP_POS"] = (c1 > 0) & (pos21 < 0.26)
    C["X_BASKUP_BB"] = (c1 > 0) & (bb < -0.49)
    C["X_BASKUP_CP"] = (c1 > 0) & (cp < 0.21)
    C["X_BASKUP_DLL"] = (c1 > 0) & (dll > 3.63)
    C["X_BASKUPSTR_MR1H"] = (c1 > 20) & (r1 < -0.4)
    C["X_BASKUP4H_MR1H"] = (c4 > 20) & (r1 < -0.4)
    C["X_BASKUP1D_MR1H"] = (cd > 50) & (r1 < -0.4)
    C["X_BASKDN_MR1H"] = (c1 < 0) & (r1 < -0.4)
    C["X_BASKDNSTR_MR1H"] = (c1 < -20) & (r1 < -0.4)
    C["X_BASKDN_MOM1H"] = (c1 < -20) & (r1 > 0.4)
    C["X_BREADTHUP_MR1H"] = (b1 >= 0.75) & (r1 < -0.4)
    C["X_BREADTHUP_MR12"] = (b1 >= 0.75) & (r12 < -1.44)
    C["X_BREADTHDN_MR1H"] = (b1 <= -0.75) & (r1 < -0.4)
    C["X_BREADTHUP4H_MR1H"] = (b4 >= 0.75) & (r1 < -0.4)
    C["X_BREADTHUP1D_MR1H"] = (bd >= 0.75) & (r1 < -0.4)
    C["X_RSLAG_BASKUP"] = (rs1 < -15) & (c1 > 0)
    C["X_RSLAG_BASKUP_MR"] = (rs1 < -15) & (c1 > 0) & (r1 < -0.4)
    C["X_RSLEAD_BASKUP"] = (rs1 > 15) & (c1 > 0)
    C["X_RS4LAG_BASKUP"] = (rs4 < -32) & (c1 > 0)
    C["X_RS1DLAG_BASKUP1D"] = (rsd < -70) & (cd > 50)
    C["X_USAGREEUP_MR"] = (uag == 1) & (u5 > 10) & (r1 < -0.4)
    C["X_USAGREEDN_MR"] = (uag == 1) & (u5 < -10) & (r1 < -0.4)
    C["X_USAGREEUP"] = (uag == 1) & (u5 > 10)
    C["X_USAGREEDN"] = (uag == 1) & (u5 < -10)
    C["X_USDISAGREE_MR"] = (uag == -1) & (r1 < -0.4)
    C["X_USDISAGREE4H_MR"] = (uag4 == -1) & (r1 < -0.4)
    C["X_TECHLEAD_MR"] = (udf > 10) & (r1 < -0.4)
    C["X_SPXLEAD_MR"] = (udf < -10) & (r1 < -0.4)
    C["X_RISKON_XAU_DN"] = (u5 > 10) & (xa < 0)
    C["X_RISKOFF_XAU_UP"] = (u5 < -10) & (xa > 0)
    C["X_XAUDIV_MR"] = (xu == -1) & (r1 < -0.4)
    C["X_LOWVOL_MR"] = (bv < 6) & (r1 < -0.4)
    C["X_HIGHVOL_MR"] = (bv > 17.5) & (r1 < -0.4)
    C["X_DISPHI_MR"] = (dp > 12.7) & (r1 < -0.4)
    C["X_DISPLO_MR"] = (dp < 5.5) & (r1 < -0.4)
    C["X_BASKUP_ATRLOW_MR"] = (c1 > 0) & (atrr < 0.8) & (r1 < -0.4)
    C["X_BASKUP_H4BULL_MR"] = (c1 > 0) & (bull == 1) & (r1 < -0.4)
    C["X_BASKUP_NIGHT_MR"] = (c1 > 0) & ((h >= 0) & (h <= 7)) & (r1 < -0.4)
    C["X_BASKUP_US_MR"] = (c1 > 0) & ((h >= 13) & (h <= 20)) & (r1 < -0.4)
    # --- calendrier
    for hh in range(24):
        C[f"K_H{hh:02d}"] = h == hh
    for dw in range(5):
        C[f"K_DOW{dw}"] = d["dow"] == dw
    mf = d["mflag"]
    C["K_MONTH_START"] = mf == 1
    C["K_MONTH_END"] = mf == -1
    C["K_USHOL"] = d["ushol"] == 1
    C["K_ROLLOVER_20_22"] = (h >= 20) & (h <= 22)
    C["K_ROLLOVER_21"] = h == 21
    C["K_EVENING_19_23"] = (h >= 19) & (h <= 23)
    C["K_NIGHT_00_07"] = (h >= 0) & (h <= 7)
    C["K_US_13_20"] = (h >= 13) & (h <= 20)
    C["K_MR_MONTH_START"] = (mf == 1) & (r1 < -0.4)
    C["K_MR_MONTH_END"] = (mf == -1) & (r1 < -0.4)
    C["K_MR_USHOL"] = (d["ushol"] == 1) & (r1 < -0.4)
    C["K_MR_ROLLOVER"] = ((h >= 20) & (h <= 22)) & (r1 < -0.4)
    C["K_MR_NIGHT"] = ((h >= 0) & (h <= 7)) & (r1 < -0.4)
    C["K_MR_US"] = ((h >= 13) & (h <= 20)) & (r1 < -0.4)
    C["K_MR_H04"] = (h == 4) & (r1 < -0.4)
    C["K_MR_H05"] = (h == 5) & (r1 < -0.4)
    C["K_MR_H17"] = (h == 17) & (r1 < -0.4)
    return C

def eval_all(d):
    C = build_conditions(d)
    yr = d["year"]; sid = d["sid"]; R = d["R"]
    wins = {"C_2013_2017": (yr >= 2013) & (yr <= 2017),
            "postC_2018_2026": (yr >= 2018) & (yr <= 2026)}
    # structures compactes par (fenetre, symbole)
    PW = {}
    for wname, wm in wins.items():
        ylist = np.array(range(2013, 2018) if wname.startswith("C_") else range(2018, 2027))
        # pooled
        rows = np.where(wm)[0]
        ysub = yr[rows]
        ycode = np.searchsorted(ylist, ysub)
        Rsub = R[rows].astype(np.float64)
        byear = np.array([Rsub[ycode == k].mean(axis=0) for k in range(len(ylist))])
        per_sym = {}
        for si in range(len(SYMS)):
            r2 = rows[sid[rows] == si]
            y2 = yr[r2]
            yc = np.searchsorted(ylist, y2)
            Rs = R[r2].astype(np.float64)
            by = np.array([Rs[yc == k].mean(axis=0) if (yc == k).any() else np.zeros(3)
                           for k in range(len(ylist))])
            per_sym[si] = {"rows": r2, "yc": yc, "R": Rs, "base": Rs.mean(axis=0),
                           "byear": by, "Y": len(ylist)}
        PW[wname] = {"rows": rows, "yc": ycode, "R": Rsub, "base": Rsub.mean(axis=0),
                     "byear": byear, "Y": len(ylist), "sym": per_sym,
                     "ylist": ylist}
    out = {}
    for cname, cmask in C.items():
        res = {}
        for wname in wins:
            W = PW[wname]
            n = int(cmask[W["rows"]].sum())
            entry = {"pooled": {"n": n}}
            m0 = cmask[W["rows"]]
            if n > 1:
                Rv = W["R"][m0]
                yc0 = W["yc"][m0]
                for hi, hn in enumerate(["h12", "h48", "h96"]):
                    v = Rv[:, hi]
                    mu = float(v.mean()); sd = float(v.std())
                    t = mu / (sd / np.sqrt(n)) if sd > 0 else 0.0
                    hval = int(hn[1:])
                    # annees ou la moyenne conditionnelle depasse la baseline de l'annee
                    sums = np.bincount(yc0, weights=v, minlength=W["Y"])
                    cnts = np.bincount(yc0, minlength=W["Y"])
                    ok = cnts >= 30
                    py = float(np.mean(sums[ok] / cnts[ok] > W["byear"][ok, hi])) if ok.any() else 0.0
                    entry["pooled"][hn] = {"mean": mu, "t_adj": float(t / np.sqrt(hval)),
                        "base": float(W["base"][hi]), "py_excess": py}
            entry["sym"] = {}
            for si, sname in enumerate(SYMS):
                S = W["sym"][si]
                m = cmask[S["rows"]]
                ns = int(m.sum())
                e = {"n": ns}
                if ns > 1:
                    Rv = S["R"][m]
                    yc = S["yc"][m]
                    for hi, hn in enumerate(["h12", "h48", "h96"]):
                        v = Rv[:, hi]
                        mu = float(v.mean()); sd = float(v.std())
                        t = mu / (sd / np.sqrt(ns)) if sd > 0 else 0.0
                        hval = int(hn[1:])
                        sums = np.bincount(yc, weights=v, minlength=S["Y"])
                        cnts = np.bincount(yc, minlength=S["Y"])
                        ok = cnts >= 15
                        py = float(np.mean(sums[ok] / cnts[ok] > 0)) if ok.any() else 0.0
                        e[hn] = {"mean": mu, "t_adj": float(t / np.sqrt(hval)),
                                 "excess": mu - float(S["base"][hi]), "py_pos": py}
                entry["sym"][sname] = e
            res[wname] = entry
        out[cname] = res
    print("conditions eval done", len(C), flush=True)
    return out

if __name__ == "__main__":
    d = load()
    print("loaded", d["F"].shape, flush=True)
    out = eval_all(d)
    with open(os.path.join(OUT, "conds_results.json"), "w") as f:
        json.dump(out, f)
    print("SAVED")
