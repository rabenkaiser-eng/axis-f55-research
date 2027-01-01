# M5: evaluation fine des meilleures regles (contexte croise + calendrier + 1D) avec R/dd non chevauchant
import os, json
import numpy as np

ROOT = "C:/EAFarm"; OUT = os.path.join(ROOT, "work_idxm5")
SYMS = ["USA500IDXUSD","USATECHIDXUSD","USA30IDXUSD","DEUIDXEUR","FRAIDXEUR",
        "GBRIDXGBP","JPNIDXJPY","AUSIDXAUD","XAUUSD","ESPIDXEUR","EUSIDXEUR",
        "HKGIDXHKD","CHEIDXCHF","ITAIDXEUR","USSC2000IDXUSD"]
W = ["basket_ret_1h","basket_ret_4h","basket_ret_1d","breadth_1h","breadth_4h","breadth_1d",
     "basket_disp_1h","basket_disp_4h","basket_vol_1h","rs_1h","rs_4h","rs_1d",
     "us_agree_1h","us_diff_1h","us_agree_4h","xau_us500_agree_1h","usa500_ret_1h","xau_ret_1h",
     "ret1_atr","ret3_atr","ret12_atr","ret24_atr","ret48_atr","rsi14","pos21","bbpos20",
     "atr_ratio50","rsi14","h4_bull","h4_pos21","h4_atrr","h4_e50_200","h4_d_e200",
     "m30_pos21","m30_rsi","m30_atrr","cp","dll20","volr20","bbw20_bp","ret24_atr","ret288_atr"]

def load():
    z0 = np.load(os.path.join(OUT, f"ds_{SYMS[0]}.npz"), allow_pickle=True)
    names = [str(x) for x in z0["feature_names"]]; z0.close()
    # unique preserve order
    seen = []
    for w in W:
        if w not in seen: seen.append(w)
    fi = [names.index(w) for w in seen]
    Fs, Rs, ts, yr, hh, dw, dom, mf, uh, sid, lid = [], [], [], [], [], [], [], [], [], [], []
    for si, s in enumerate(SYMS):
        z = np.load(os.path.join(OUT, f"ds_{s}.npz"), allow_pickle=True)
        Fs.append(z["X"][:, fi])
        Rs.append(np.vstack([z["R12"], z["R48"], z["R96"]]).T.astype(np.float32))
        ts.append(z["ts"].astype(np.int64)); yr.append(z["year"]); hh.append(z["hour"])
        dw.append(z["dow"]); dom.append(z["dom"]); mf.append(z["mflag"]); uh.append(z["ushol"])
        sid.append(np.full(len(z["year"]), si, np.int8))
        lid.append(np.arange(len(z["year"]), dtype=np.int32))
        z.close()
    d = {"F": np.vstack(Fs), "R": np.clip(np.vstack(Rs), -50, 50), "ts": np.concatenate(ts),
         "year": np.concatenate(yr), "hour": np.concatenate(hh), "dow": np.concatenate(dw),
         "dom": np.concatenate(dom), "mflag": np.concatenate(mf), "ushol": np.concatenate(uh),
         "sid": np.concatenate(sid), "lid": np.concatenate(lid), "feat": {w: i for i, w in enumerate(seen)}}
    return d

def rules(d):
    f = lambda n: d["F"][:, d["feat"][n]]
    h = d["hour"]; dw = d["dow"]; mf = d["mflag"]
    c1 = f("basket_ret_1h"); c4 = f("basket_ret_4h"); cd = f("basket_ret_1d")
    b1 = f("breadth_1h"); b4 = f("breadth_4h"); bd = f("breadth_1d")
    dp = f("basket_disp_1h"); bv = f("basket_vol_1h"); rs1 = f("rs_1h"); rs4 = f("rs_4h"); rsd = f("rs_1d")
    uag = f("us_agree_1h"); u5 = f("usa500_ret_1h"); xa = f("xau_ret_1h"); xu = f("xau_us500_agree_1h")
    r1 = f("ret1_atr"); r12 = f("ret12_atr"); r24 = f("ret24_atr")
    rsi = f("rsi14"); pos21 = f("pos21"); bb = f("bbpos20"); atrr = f("atr_ratio50")
    bull = f("h4_bull"); h4p = f("h4_pos21"); m30p = f("m30_pos21"); m30r = f("m30_rsi")
    h4e = f("h4_e50_200"); h4d = f("h4_d_e200"); cp = f("cp"); dll = f("dll20")
    R = {}
    R["R01_h4pos_MR1"] = (h4p > 0.75) & (r1 < -0.4)
    R["R02_h4pos_MR12"] = (h4p > 0.75) & (r12 < -1.44)
    R["R03_h4pos_M30rsi_MR1"] = (h4p > 0.75) & (m30r < 35) & (r1 < -0.4)
    R["R04_h4pos_M30pos_MR1"] = (h4p > 0.75) & (m30p < 0.25) & (r1 < -0.4)
    R["R05_h4pos_cp_MR1"] = (h4p > 0.75) & (cp < 0.21) & (r1 < -0.4)
    R["R06_h4pos_dll20"] = (h4p > 0.75) & (dll > 3.63)
    R["R07_h4pos_atrlow_MR1"] = (h4p > 0.75) & (atrr < 0.8) & (r1 < -0.4)
    R["R08_h4bear_MR1"] = (bull == 0) & (r1 < -0.4)
    R["R09_h4e200lo_MR1"] = (h4e < -1.0) & (r1 < -0.4)
    R["R10_h4e200lo_rsi"] = (h4e < -1.0) & (rsi < 35)
    R["R11_displo_MR1"] = (dp < 5.5) & (r1 < -0.4)
    R["R12_lowbvol_MR1"] = (bv < 6.0) & (r1 < -0.4)
    R["R13_highbvol_MR1"] = (bv > 17.5) & (r1 < -0.4)
    R["R14_baskup4h_MR1"] = (c4 > 20) & (r1 < -0.4)
    R["R15_baskup1h_MR12"] = (c1 > 0) & (r12 < -1.44)
    R["R16_baskup1h_rsi"] = (c1 > 0) & (rsi < 35)
    R["R17_breadthup4h_MR1"] = (b4 >= 0.75) & (r1 < -0.4)
    R["R18_breadthup_MR1"] = (b1 >= 0.75) & (r1 < -0.4)
    R["R19_breadthdn_MR1"] = (b1 <= -0.75) & (r1 < -0.4)
    R["R20_rslag_baskup4h_MR1"] = (rs4 < -32) & (c4 > 20) & (r1 < -0.4)
    R["R21_rslag_baskup1h"] = (rs1 < -15) & (c1 > 0)
    R["R22_rs1dlag_baskup1d"] = (rsd < -70) & (cd > 50)
    R["R23_usagreeDN"] = (uag == 1) & (u5 < -10)
    R["R24_usagreeDN_MR1"] = (uag == 1) & (u5 < -10) & (r1 < -0.4)
    R["R25_ushol"] = d["ushol"] == 1
    R["R26_dow0"] = dw == 0
    R["R27_dow0_MR1"] = (dw == 0) & (r1 < -0.4)
    R["R28_dow0_h4pos_MR1"] = (dw == 0) & (h4p > 0.75) & (r1 < -0.4)
    R["R29_dow0_baskup_MR1"] = (dw == 0) & (c1 > 0) & (r1 < -0.4)
    R["R30_dow0_atrlow_MR1"] = (dw == 0) & (atrr < 0.8) & (r1 < -0.4)
    R["R31_night_MR1"] = ((h >= 0) & (h <= 7)) & (r1 < -0.4)
    R["R32_us_13_20_MR1"] = ((h >= 13) & (h <= 20)) & (r1 < -0.4)
    R["R33_rollover2022"] = (h >= 20) & (h <= 22)
    R["R34_h21_MR1"] = (h == 21) & (r1 < -0.4)
    R["R35_monthstart_MR1"] = (mf == 1) & (r1 < -0.4)
    R["R36_monthstart"] = mf == 1
    R["R37_usdiv_MR1"] = (xu == -1) & (r1 < -0.4)
    R["R38_riskonxau"] = (u5 > 10) & (xa < 0)
    R["R39_riskoffxau"] = (u5 < -10) & (xa > 0)
    R["R40_dow0_h4pos"] = (dw == 0) & (h4p > 0.75)
    R["R41_dow0_baskup4h_MR1"] = (dw == 0) & (c4 > 20) & (r1 < -0.4)
    R["R42_night_h4pos_MR1"] = ((h >= 0) & (h <= 7)) & (h4p > 0.75) & (r1 < -0.4)
    R["R43_displo_h4pos_MR1"] = (dp < 5.5) & (h4p > 0.75) & (r1 < -0.4)
    R["R44_h4pos_m30rsi"] = (h4p > 0.75) & (m30r < 35)
    R["R45_baskup1d_MR1"] = (cd > 50) & (r1 < -0.4)
    R["R46_dispatrlo_MR1"] = (dp < 5.5) & (atrr < 0.8) & (r1 < -0.4)
    R["R47_dow4"] = dw == 4
    R["R48_dow2"] = dw == 2
    return R

def stats(d, cmask, rows, hi, hval):
    m = cmask[rows]
    n = int(m.sum())
    if n < 2: return None
    v = d["R"][rows[m], hi].astype(np.float64)
    mu = float(v.mean()); sd = float(v.std())
    t = mu / (sd / np.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": mu, "t_adj": float(t / np.sqrt(hval))}

def rdd(d, cmask, wm, hi, hval):
    # evenements non chevauchants par symbole (greedy sur positions echantillonnees, 1 sample=30min)
    spacing = max(1, int(np.ceil(hval / 6.0)))
    sel_ts, sel_r = [], []
    sid = d["sid"]; lid = d["lid"]; ts = d["ts"]; R = d["R"]
    for si in range(len(SYMS)):
        rows = np.where(wm & (sid == si))[0]
        m = cmask[rows]
        pos = lid[rows[m]]
        if len(pos) == 0: continue
        acc = [0]
        last = pos[0]
        for k in range(1, len(pos)):
            if pos[k] >= last + spacing:
                acc.append(k); last = pos[k]
        rr = rows[m][acc]
        sel_ts.append(ts[rr]); sel_r.append(R[rr, hi])
    if not sel_ts: return None
    st = np.concatenate(sel_ts); sr = np.concatenate(sel_r).astype(np.float64)
    o = np.argsort(st); sr = sr[o]
    eq = np.cumsum(sr)
    dd = float(np.max(np.maximum.accumulate(eq) - eq))
    tot = float(eq[-1])
    return {"n": int(len(sr)), "totalR": tot, "maxDD": dd,
            "R_dd": float(tot / dd) if dd > 0 else float("nan"),
            "mean": float(tot / len(sr))}

if __name__ == "__main__":
    d = load()
    R = rules(d)
    yr = d["year"]; sid = d["sid"]
    wC = (yr >= 2013) & (yr <= 2017); wB = (yr >= 2018) & (yr <= 2026)
    out = {}
    for name, cmask in R.items():
        e = {"C": {}, "postC": {}}
        for wn, wm in (("C", wC), ("postC", wB)):
            rows = np.where(wm)[0]
            for hi, hn in ((0, "h12"), (1, "h48"), (2, "h96")):
                st = stats(d, cmask, rows, hi, int(hn[1:]))
                if st: e[wn][hn] = st
            # baseline
            base = np.array([d["R"][rows, i].mean() for i in range(3)])
            e[wn]["base"] = base.tolist()
            for hi, hn in ((0, "h12"), (1, "h48"), (2, "h96")):
                rd = rdd(d, cmask, wm, hi, int(hn[1:]))
                if rd: e[wn][hn].update(rd)
            # par symbole h12 & h48 (moyenne, excess, n)
            e[wn]["sym"] = {}
            for si, s in enumerate(SYMS):
                r_s = rows[sid[rows] == si]
                ms = cmask[r_s]
                ns = int(ms.sum())
                if ns < 100: continue
                es = {}
                for hi, hn in ((0, "h12"), (1, "h48")):
                    v = d["R"][r_s[ms], hi].astype(np.float64)
                    b = d["R"][r_s, hi].mean()
                    es[hn] = {"n": ns, "mean": float(v.mean()), "excess": float(v.mean() - b)}
                e[wn]["sym"][s] = es
        out[name] = e
    with open(os.path.join(OUT, "rules_results.json"), "w") as f:
        json.dump(out, f)
    # affichage top
    arr = []
    for name, e in out.items():
        for hn in ("h12", "h48", "h96"):
            c = e["C"].get(hn); b = e["postC"].get(hn)
            if not c or not b or "R_dd" not in c or "R_dd" not in b: continue
            eC = c["mean"] - e["C"]["base"][0 if hn=="h12" else (1 if hn=="h48" else 2)]
            eB = b["mean"] - e["postC"]["base"][0 if hn == "h12" else (1 if hn == "h48" else 2)]
            arr.append((name, hn, c["n"], b["n"], eC, eB, c["t_adj"], b["t_adj"],
                        c["R_dd"], b["R_dd"], c["mean"], b["mean"]))
    arr.sort(key=lambda x: min(x[8], x[9]), reverse=True)
    print("TOP rules by min(R/dd C, R/dd postC):")
    for r in arr[:35]:
        print(f"{r[0]:26s} {r[1]} nC{r[2]:6d} nB{r[3]:6d} eC{r[4]:+.3f} eB{r[5]:+.3f} tC{r[6]:+.2f} tB{r[7]:+.2f} RddC{r[8]:5.2f} RddB{r[9]:5.2f} mC{r[10]:+.3f} mB{r[11]:+.3f}")
