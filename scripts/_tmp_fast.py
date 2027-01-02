import sys, time, math, datetime
sys.path.insert(0, "scripts")
import numpy as np
import mirror_engine as M
import score_v2 as S

SPREAD = M.SPREAD
SLIP = 1.40

def spread_h(sym, h):
    u = S.UPCOST.get(sym, {}).get(str(int(h)))
    if u:
        return float(u)
    return float(S.SPREAD_PX.get(sym, 0.00008)) * float(S.HMULT.get(int(h), 1.0))

def hourly_spread(sym):
    return np.array([spread_h(sym, h) for h in range(24)], dtype=np.float64)

def precompute_outcomes(mir, i0, i1, side, P, Q, tr, volf=0, Hs=(24,48,96,144)):
    t=mir.m5raw["t"]; o=mir.m5raw["o"]; h=mir.m5raw["h"]; l=mir.m5raw["l"]; c=mir.m5raw["c"]
    A=mir.atr_m5; hour=mir.hour; year=mir.year; doy=mir.doy
    n=len(t)
    slo = max(0, i0-1)
    shi = i1-2
    if shi < slo:
        return {H: None for H in Hs}
    Nw = shi - slo + 1
    K = np.arange(slo+1, slo+1+Nw, dtype=np.int64)
    s_idx = K - 1
    E = o[K] + (SPREAD if side>0 else 0.0)
    atr_sig = A[s_idx]
    slD = P * atr_sig
    valid0 = np.isfinite(slD) & (slD > 0)
    sl = E - side * slD
    mfe = np.zeros(Nw, dtype=np.float64)
    sp_tab = hourly_spread(mir.sym)
    hr1 = ((t[s_idx] % 86400) // 3600).astype(np.int64)
    t0y = year[s_idx]; t0d = doy[s_idx]; t0h = hour[s_idx]
    d_nat = np.zeros(Nw, dtype=np.int32)
    rr_nat = np.zeros(Nw, dtype=np.float64)
    exit_nat = np.zeros(Nw, dtype=np.int64)
    p_act = np.flatnonzero(valid0)
    # local state indexed full arrays
    sl_arr = sl; mfe_arr = mfe
    maxH = max(Hs)
    for d in range(1, maxH+1):
        if len(p_act)==0:
            break
        b = K[p_act] + d - 1
        okb = b <= (i1-1)
        if not okb.all():
            p_act = p_act[okb]; b = b[okb]
            if len(p_act)==0:
                break
        Ea = E[p_act]; slDa = slD[p_act]; sla = sl_arr[p_act]; mfea = mfe_arr[p_act]
        hi = h[b]; lo = l[b]; cl = c[b]; op1 = o[b]
        if side > 0:
            fav = hi - Ea; adv = Ea - lo
        else:
            fav = Ea - lo; adv = hi - Ea
        mfen = np.maximum(mfea, fav / slDa)
        mfe_arr[p_act] = mfen
        tp_px = Q * slDa  # /P? tp = Q*atr = Q*slD/P; careful!
        # BUG: tp = Q * atr, atr = slD/P. fix:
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
        done_sl = hit_sl
        done_tp = (~hit_sl) & hit_tp
        done_st = done_sl | done_tp
        rr_done = np.where(done_sl, rr_sl, Q / P).astype(np.float64)
        done_nat = done_st.copy()
        # record natural SL/TP done
        if done_st.any():
            p_d = p_act[done_st]
            d_nat[p_d] = d
            rr_nat[p_d] = rr_done[done_st]
            exit_nat[p_d] = b[done_st]
        # service exits for not done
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
                # record service exit
                p_s = p_act[sel]
                cl_nd = cl[nd]
                d_nat[p_s] = d
                rr_nat[p_s] = side * (cl_nd[sessX] - E[p_s]) / slD[p_s]
                exit_nat[p_s] = bb[sessX]
                done_nat[sel] = True
                nd[sel] = False
        # update trail for still active
        rem = ~done_nat
        if rem.any():
            if tr == 1227:
                p_r = p_act[rem]
                mf = mfe_arr[p_r]
                arm = mf >= 0.5
                if arm.any():
                    p_a = p_r[arm]
                    br = b[rem][arm]
                    peak = E[p_a] + side * mfe_arr[p_a] * slD[p_a]
                    atr1 = A[br]
                    cand = peak - side * 2.0 * atr1
                    if side > 0:
                        upd = cand > sl_arr[p_a]
                        sl_arr[p_a] = np.where(upd, cand, sl_arr[p_a])
                    else:
                        upd = cand < sl_arr[p_a]
                        sl_arr[p_a] = np.where(upd, cand, sl_arr[p_a])
            p_act = p_act[rem]
        else:
            p_act = np.empty(0, dtype=np.int64)
    # build outputs per H
    out = {}
    for H in Hs:
        rr_net = np.zeros(Nw, dtype=np.float64)
        exit_p = np.full(Nw, -1, dtype=np.int32)
        # mask natural <= H
        nat = (d_nat > 0) & (d_nat <= H)
        bars = np.zeros(Nw, dtype=np.int32)
        rrg = np.zeros(Nw, dtype=np.float64)
        eb = np.zeros(Nw, dtype=np.int64)
        if nat.any():
            pn = np.flatnonzero(nat)
            bars[pn] = d_nat[pn]
            rrg[pn] = rr_nat[pn]
            eb[pn] = exit_nat[pn]
        # remaining: H close exit
        bH = K + H - 1
        rem = (~nat) & valid0 & (bH <= (i1-1))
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
            px = 0.5 * (sp_tab[h1] + sp_tab[h2]) * SLIP
            rr_net[pg] = rrg[pg] - px / slD[pg]
            exit_p[pg] = eb[pg] - slo
        out[H] = dict(rr=rr_net, exit_p=exit_p)
    return out

# fast mask helper

def get_masks(mir, i0, i1):
    t=mir.m5raw["t"]; n=len(t)
    slo=max(0,i0-1); shi=i1-2
    Nw=shi-slo+1
    cache={}
    idxs={}
    for tf in ("H4","M30"):
        idxs[tf]=mir.hidx(tf)[slo:shi+1]
    def grid(tf,cid,thr,off):
        k=(tf,cid,thr,off)
        if k not in cache:
            cache[k]=M.gcond(mir.tf(tf),cid,thr,off)
        return cache[k]
    def amask(tf,cid,thr,off):
        g=grid(tf,cid,thr,off)
        if tf=="M5":
            return g[slo:shi+1]
        return g[idxs[tf]]
    s=np.arange(slo,shi+1)
    m5=mir.tfs["M5"]
    c1=m5.c1[s]; e200=mir.ema200_m5[s]
    sess_cache={}
    def sessmask(se):
        if se not in sess_cache:
            sess_cache[se]=M.session_ok(mir.hour[s],se)
        return sess_cache[se]
    return dict(slo=slo,shi=shi,Nw=Nw,amask=amask,s=s,c1=c1,e200=e200,sessmask=sessmask)

def fast_eval(mir, tag, d1, d2, outl=None, outS=None):
    p=M.parse_tag(tag)
    t=mir.m5raw["t"]; n=len(t)
    i0,i1=mir.window(d1,d2,n)
    fw=get_masks(mir,i0,i1)
    slo=fw["slo"]; Nw=fw["Nw"]
    common = fw["amask"]("H4",p["look"],p["thr"],p["off"]) & fw["amask"]("M30",p["look2"],p["thr2"],p["off"]) & fw["amask"]("M5",p["rev"],p["thr"],p["off"])
    dirn=p["dirn"]; trend=p["trend"]
    pos_e=fw["e200"]>0; below=fw["c1"]<fw["e200"]; above=fw["c1"]>fw["e200"]
    if dirn==1:
        allowed = ~(trend and (pos_e & below)) if trend else np.ones(Nw,bool)
        side_arr=np.ones(Nw,dtype=np.int8)
    elif dirn==2:
        allowed = ~(trend and (pos_e & above)) if trend else np.ones(Nw,bool)
        side_arr=-np.ones(Nw,dtype=np.int8)
    else:
        if trend:
            allowed=np.ones(Nw,bool)
            side_arr=np.where(pos_e & below, -1, 1).astype(np.int8)
        else:
            allowed=np.ones(Nw,bool)
            side_arr=np.ones(Nw,dtype=np.int8)
    atr_ok = np.isfinite(mir.atr_m5[fw["s"]]) & (mir.atr_m5[fw["s"]]>0)
    cand = common & allowed & atr_ok & fw["sessmask"](p["sess"])
    return fw, cand, side_arr, p, i0, i1

def greedy_stats(cand, side_arr, rrL, epL, rrS, epS, years=None):
    cpos=np.flatnonzero(cand)
    rrs=[]; ps=[]
    i=0; m=len(cpos); sr=rrS; epr=epS
    while i<m:
        p=int(cpos[i])
        sd=int(side_arr[p])
        if sd>0:
            e=int(epL[p]);
            if e<0:
                break
            rrs.append(rrL[p])
        else:
            e=int(epS[p])
            if e<0:
                break
            rrs.append(rrS[p])
        ps.append(p)
        i=int(np.searchsorted(cpos, e, side='left'))
    if not rrs:
        return dict(n=0,R_net=0.0,dd=0.0,rdd=0.0,t=0.0,rr=np.array([]),ps=np.array([],dtype=int))
    rr=np.array(rrs)
    eq=np.cumsum(rr)
    pk=np.maximum.accumulate(np.concatenate(([0.0],eq)))[1:]
    pk=np.maximum(pk,0.0)
    dd=float(np.max(pk-eq))
    n=len(rr); tot=float(rr.sum()); mean=tot/n
    sd=float(rr.std(ddof=1)) if n>1 else 0.0
    tstat=mean/(sd/math.sqrt(n)) if sd>0 else 0.0
    return dict(n=n,R_net=round(tot,4),dd=round(dd,4),rdd=round(tot/dd,3) if dd>0 else 999.0,t=round(tstat,3),rr=rr,ps=np.array(ps,dtype=int))
