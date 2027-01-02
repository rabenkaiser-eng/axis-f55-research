#!/usr/bin/env python3
"""mirror_engine.py -- miroir Python du tester MT5 pour AXIS_V5_OPT_TEMPLATE.mq5.

BUT
---
Reproduire trade-par-trade ce que fait le tester MT5 (mode "every tick" sur les
barres M5 importees dans les symboles AXBM5*), pour que le Python serve de
pre-filtre fiable a la place des simulations approximatives (W4/W6/W10...).

CE QUI EST MODELISE (verifie contre les traces V5TRADE, cf. notes/mirror_tester.md)
-------------------------------------------------------------------------------
* Donnees : M5 de duka_m5/<SYM>/<year>.csv (2012-2017) + m5_2018/m5_new
  bar_<SYM>_M5.csv, dedoublonnees par timestamp, filtre plaque
  (`high<=low` ou `(high-low)/close < 2e-5` exclus) == contenu du .hcc MT5.
* Boucle : le template ne travaille QUE sur les barres cloturees.
  OnTick() est appele une fois par nouvelle barre M5 (garde `t==gLast`).
  A l'appel de la barre k (iTime(0)=t[k]) : shift 1 == barre k-1.
    - StepVirtuals() consomme la barre k-1 (H/L/C/Open) ;
    - puis SessionOk() + signal sur la barre k-1 ;
    - puis AddVirtual() : entry = prix courant = OPEN de la barre k
      (+ spread pour un achat : AXBM5* a digits=5 et 2 points de spread ;
       les barres CSV sont BID -> entry_long = o[k]+0.00002, entry_short = o[k]) ;
      vT0 = iTime(1) = t[k-1] (la barre SIGNAL, pas la barre d'entree).
* Entree : 1 position virtuelle a la fois. Sortie evaluee sur chaque barre
  suivante, a commencer par la barre d'entree (vBar=1) :
    SL teste AVANT TP, SL = slmult*ATR(entree), TP = tpmult*ATR ;
    gap -> fill a l'open (`fl=(vSL>op1)?op1:vSL`) ;
    `bars >= InpMaxBars` ; `crossed` (jour calendaire > jour de vT0) ;
    `sameDayClose` (meme jour && h>=21 && h(vT0)<21) ;
    InpVolF 2 = aucune sortie de session, 3 = crossed seul ;
    UpdateTrail(InpTrail) sinon (tous les codes 1..47 / 1000+ portes) ;
    MFE/MAE/pull/barPk comptes sur H/L/C de la barre testee.
  rr = side*(prix_sortie - entry)/(slmult*ATR) ; le trade est enregistre au
  moment de la sortie (les positions encore ouvertes a la fin ne sortent pas).
* Indicateurs :
    - gAtrS(tf,14,1) (portes gCond) = SMA(TR,14) ;
    - iATR (hATR) = SMA(TR,14) aussi (verifie sur trace : 6.008714 vs Wilder 5.7460) ;
    - gRsiS = RSI14 a moyenne simple des up/dn ;
    - iMA = EMA (seed close[0]) ; iADX = Wilder classique (RMA14) ;
    - iBands = SMA20 +/- 2*std_pop.
* Mapping HTF : au tick d'ouverture de la barre k (temps T=t[k]), shift 1 d'un
  TF = derniere barre HTF dont le bloc est strictement AVANT le bloc courant
  (floor(T/secs)*secs). Le TF est construit en groupant les barres M5.
* Familles : F55, F57, F58, F59, F60 (les familles utilisees par les traces).
* gCond : ids 0-45, 50-53, 64-79, 80-87, 100-105, 110-112, 120-123, 89, 130-150.
  (56-63 HMA/ALMA et 46-49/54-55 non portes -> erreur explicite.)

USAGE
-----
  python scripts/mirror_engine.py --trace C:/EAFarm/traces_sample/traces_idxwlw10/opt_0_AXBM5GBRIDXGBP_2019.01.01.txt
  python scripts/mirror_engine.py --sym GBRIDXGBP --tags "F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H48" --d1 2019.01.01 --d2 2026.09.30
  python scripts/mirror_engine.py --batch          # les 5 cas de reference (traces locales)
  python scripts/mirror_engine.py --sym GBRIDXGBP --tagfile tags.txt --d1 2019.01.01 --d2 2026.09.30 --stats-only
"""
import os, sys, re, math, argparse, datetime, json

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

BASE = os.environ.get("EAFARM_BASE", "C:/EAFarm")
D_GENERIC = os.path.join(BASE, "m5_2018")     # surchargeable
DIRS_2018 = [os.path.join(BASE, "m5_2018"), os.path.join(BASE, "m5_new")]
DIR_DUKA = os.path.join(BASE, "duka_m5")
DIR_TRACES = os.path.join(BASE, "traces_sample")

SPREAD = 0.00002          # AXBM5* : digits=5, ask = bid + 2 points (verifie sur traces)
VOL_MODE = "trunc"        # "trunc" = int(colonne volume) comme les .hcc AXBM5* (tick_volume)
                          # "csv"   = volume brut ; "zero" = 0 partout
TF_SECS = {"M5": 300, "M30": 1800, "H1": 3600, "H4": 14400}
PIP = 0.0001              # EA pip = 0.0001 pour digits 3/5 (tous les AXBM5*)


# ============================================================ donnees
def _read_csv_float(p):
    a = np.loadtxt(p, delimiter=",", skiprows=1, usecols=(0, 1, 2, 3, 4, 5), dtype=np.float64)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return a


def load_m5(sym, verbose=False, plateau_filter=False, vol_mode=VOL_MODE):
    """Barres M5 = duka(2013-2017) + m5_2018/m5_new, triees, dedoublonnees.

    plateau_filter=False (DEFAUT, verifie sur traces 100% de match) : on garde
    TOUTES les barres, y compris les barres plates high==low (marche ferme /
    pas de tick). Le .hcc MT5 les contient (ex. F60 opt_0 : un trade de 48 barres
    couvre 48 barres brutes dont 12 plates ; les exclure casse 1.5% des trades).
    plateau_filter=True : filtre 'high<=low ou range/close < 2e-5' (NE MATCHE PAS
    les traces -> conserve seulement pour diagnostic).
    """
    parts = []
    dd = os.path.join(DIR_DUKA, sym)
    if os.path.isdir(dd):
        for fn in sorted(os.listdir(dd)):
            if fn.endswith(".csv"):
                parts.append(_read_csv_float(os.path.join(dd, fn)))
    for sub in DIRS_2018:
        p = os.path.join(sub, "bar_%s_M5.csv" % sym)
        if os.path.exists(p):
            parts.append(_read_csv_float(p))
    if not parts:
        raise FileNotFoundError("pas de donnees M5 pour %s" % sym)
    a = np.concatenate(parts, axis=0)
    a = a[np.argsort(a[:, 0], kind="mergesort")]
    keep = np.ones(len(a), dtype=bool)
    keep[1:] = a[1:, 0] != a[:-1, 0]
    a = a[keep]
    h = a[:, 2]; l = a[:, 3]; c = a[:, 4]
    good = np.isfinite(c)
    if plateau_filter:
        good &= (h > l) & ((h - l) / np.maximum(np.abs(c), 1e-12) >= 2e-5)
    a = a[good]
    if verbose:
        print("[data] %s : %d barres M5 %s -> %s" % (
            sym, len(a), _ts(a[0, 0]), _ts(a[-1, 0])))
    v = a[:, 5].copy()
    if vol_mode == "trunc":
        # les .hcc MT5 des AXBM5* stockent tick_volume = int(volume du CSV)
        # (troncature : 1.41 -> 1, 3.03 -> 3, 0.9 -> 0 ; verifie sur IMPLAB
        #  bases/Custom/history/AXBM5GBRIDXGBP/2018.hcc vs bar_GBRIDXGBP_M5.csv)
        v = np.trunc(v)
    elif vol_mode == "zero":
        v[:] = 0.0
    return dict(t=a[:, 0].astype(np.int64), o=a[:, 1], h=a[:, 2], l=a[:, 3],
                c=a[:, 4], v=v)


def _ts(x):
    return datetime.datetime.utcfromtimestamp(int(x)).strftime("%Y-%m-%d %H:%M")


# ============================================================ indicateurs
def _sh(x, k):
    out = np.full(len(x), np.nan)
    if 0 < k < len(x):
        out[k:] = x[:-k]
    return out


def _rmax(x, n):
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = sliding_window_view(x, n).max(axis=1)
    return out


def _rmin(x, n):
    return -_rmax(-x, n)


def _rsum(x, n):
    """Somme glissante (fenetre [j-n+1..j]) calculee par somme directe par fenetre
    (pas de cumsum : sur 900k barres le cumsum perd ~1e-3 en absolu sur x~1e8 et
    ~1e-10 sur les petits x, ce qui flippe des seuils exacts type RSI=50 ou BBW=15).
    NaN si une valeur de la fenetre est NaN."""
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        w = sliding_window_view(x, n)
        s = w.sum(axis=1)
        if np.isnan(x).any():
            bad = np.isnan(w).any(axis=1)
            s = np.where(bad, np.nan, s)
        out[n - 1:] = s
    return out


def _rmean(x, n):
    return _rsum(x, n) / n


def _ema(x, p):
    """iMA MODE_EMA (seed = close[0], a=2/(p+1))."""
    from scipy.signal import lfilter
    a = 2.0 / (p + 1.0)
    y, _ = lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1.0 - a)])
    return y


def _rma(x, p):
    """Wilder / SMA smoothing (seed = moyenne des p premiers)."""
    from scipy.signal import lfilter
    a = 1.0 / p
    y = np.empty(len(x))
    if len(x) < p:
        return np.full(len(x), np.nan)
    seed = x[:p].mean()
    y[:p - 1] = np.nan
    y[p - 1] = seed
    if len(x) > p:
        tail, _ = lfilter([a], [1.0, -(1.0 - a)], x[p:], zi=[seed * (1.0 - a)])
        y[p:] = tail
    return y


class TF:
    """Un timeframe (barres agregees depuis M5 filtre) + indicateurs caches."""

    def __init__(self, name, secs, t, o, h, l, c, v):
        self.name = name; self.secs = secs
        self.t = t.astype(np.int64); self.o = o; self.h = h; self.l = l; self.c = c; self.v = v
        self.n = len(t)
        pc = np.empty(self.n); pc[0] = c[0]; pc[1:] = c[:-1]
        self.tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        self.tr[0] = h[0] - l[0]
        self._cache = {}
        # helpers shifts (index j = derniere barre CLOTUREE, c1=c[j])
        self.c1 = c; self.o1 = o; self.h1 = h; self.l1 = l
        self.c2 = _sh(c, 1); self.o2 = _sh(o, 1)
        self.c3 = _sh(c, 2); self.c4 = _sh(c, 3)
        self.h2 = _sh(h, 1); self.l2 = _sh(l, 1)
        self.h3 = _sh(h, 2); self.l3 = _sh(l, 2)
        self._atr_s = None; self._rsi = None; self._adx = None
        self._day = None; self._box = None

    # -- indicateurs
    def atr_s(self):
        """gAtrS(tf,14,1) = SMA(TR,14) ; index j = shift 1."""
        if self._atr_s is None:
            self._atr_s = _rmean(self.tr, 14)
        return self._atr_s

    def iatr(self):
        """hATR = iATR(14) : verifie == SMA(TR,14) sur ces symboles."""
        return self.atr_s()

    def ema(self, p):
        k = ("ema", p)
        if k not in self._cache:
            self._cache[k] = _ema(self.c, p)
        return self._cache[k]

    def sma(self, p):
        k = ("sma", p)
        if k not in self._cache:
            self._cache[k] = _rmean(self.c, p)
        return self._cache[k]

    def rsi_g(self, p=14):
        """gRsiS(tf,p,1) : moyenne simple des gains/pertes sur p transitions."""
        if self._rsi is None:
            d = np.diff(self.c, prepend=self.c[0])
            up = np.where(d > 0, d, 0.0)
            dn = np.where(d < 0, -d, 0.0)
            us = _rsum(up, p); ds = _rsum(dn, p)
            with np.errstate(divide="ignore", invalid="ignore"):
                r = np.where(ds <= 0, 100.0, 100.0 - 100.0 / (1.0 + us / np.maximum(ds, 1e-300)))
            self._rsi = r
        return self._rsi

    def adx(self, p=14):
        """iADX(14) : algorithme EXACT du built-in MT5 (Indicators/Examples/ADX.mq5)
        +DI/-DI = EMA(alpha=2/(p+1)) de 100*DM/TR par barre (seed 0)."""
        if self._adx is None:
            from scipy.signal import lfilter
            h = self.h; l = self.l
            up = h - _sh(h, 1); dn = _sh(l, 1) - l
            up[0] = 0.0; dn[0] = 0.0
            pos = np.where(up > 0, up, 0.0)
            neg = np.where(dn > 0, dn, 0.0)
            eq = pos == neg
            gt = pos > neg
            pos = np.where(eq, 0.0, np.where(gt, pos, 0.0))
            neg = np.where(eq, 0.0, np.where(gt, 0.0, neg))
            tr = self.tr
            with np.errstate(divide="ignore", invalid="ignore"):
                pd = np.where(tr != 0, 100.0 * pos / np.where(tr != 0, tr, 1.0), 0.0)
                nd = np.where(tr != 0, 100.0 * neg / np.where(tr != 0, tr, 1.0), 0.0)
            a = 2.0 / (p + 1.0)
            pdi, _ = lfilter([a], [1.0, -(1.0 - a)], pd, zi=[0.0])
            ndi, _ = lfilter([a], [1.0, -(1.0 - a)], nd, zi=[0.0])
            sm = pdi + ndi
            with np.errstate(divide="ignore", invalid="ignore"):
                dx = np.where(sm != 0, 100.0 * np.abs((pdi - ndi) / np.where(sm != 0, sm, 1.0)), 0.0)
            adx, _ = lfilter([a], [1.0, -(1.0 - a)], dx, zi=[0.0])
            self._adx = (adx, pdi, ndi)
        return self._adx

    def bb(self, p=20, dev=2.0):
        """iBands(p, dev, CLOSE) : (mid, upper, lower)."""
        k = ("bb", p, dev)
        if k not in self._cache:
            m = _rmean(self.c, p)
            v = _rmean(self.c * self.c, p) - m * m
            sd = np.sqrt(np.maximum(v, 0.0))
            self._cache[k] = (m, m + dev * sd, m - dev * sd, sd)
        return self._cache[k]

    def day_hi_lo(self):
        """Max/min INCLUSIFs depuis le debut du jour (TimeToStruct.day) jusqu'a j."""
        if self._day is None:
            day = (self.t.astype(np.int64) // 86400)
            starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
            ends = np.r_[starts[1:], self.n]
            hi = np.empty(self.n); lo = np.empty(self.n)
            for s, e in zip(starts, ends):
                hi[s:e] = np.maximum.accumulate(self.h[s:e])
                lo[s:e] = np.minimum.accumulate(self.l[s:e])
            self._day = (hi, lo)
        return self._day

    def box_hi_lo(self, secs=21600):
        """Hi/lo des barres du bloc 6h STRICTEMENT avant j (boucle k=2.. de gCond)."""
        if self._box is None:
            blk = (self.t.astype(np.int64) // secs)
            starts = np.flatnonzero(np.r_[True, blk[1:] != blk[:-1]])
            ends = np.r_[starts[1:], self.n]
            bh = np.full(self.n, np.nan); blo = np.full(self.n, np.nan)
            for s, e in zip(starts, ends):
                if e - s < 2:
                    continue
                bh[s + 1:e] = np.maximum.accumulate(self.h[s:e - 1])
                blo[s + 1:e] = np.minimum.accumulate(self.l[s:e - 1])
            self._box = (bh, blo)
        return self._box


def resample_tf(m5, name):
    secs = TF_SECS[name]
    t = m5["t"]
    if secs == 300:
        return TF("M5", 300, t, m5["o"], m5["h"], m5["l"], m5["c"], m5["v"])
    blk = (t.astype(np.int64) // secs)
    starts = np.flatnonzero(np.r_[True, blk[1:] != blk[:-1]])
    ends = np.r_[starts[1:], len(t)] - 1
    tb = t[starts]
    ob = m5["o"][starts]
    hb = np.maximum.reduceat(m5["h"], starts)
    lb = np.minimum.reduceat(m5["l"], starts)
    cb = m5["c"][ends]
    vb = np.add.reduceat(m5["v"], starts)
    return TF(name, secs, tb, ob, hb, lb, cb, vb)


def htf_shift1_index(m5_t, sig_next_idx, tf):
    """Pour chaque barre signal s (tick d'ouverture de la barre s+1, temps T=m5_t[s+1]),
    index de la barre tf 'shift 1' (derniere barre HTF completement cloturee)."""
    T = m5_t[sig_next_idx]
    blockstart = (T.astype(np.int64) // tf.secs) * tf.secs
    return np.searchsorted(tf.t, blockstart, side="left") - 1


# ============================================================ gCond
def gcond(tf, cid, thr, off):
    """gCond(id, tf, ...) du template. Retourne un masque bool aligne sur les barres
    du TF, index j = derniere barre CLOTUREE (equivaut MQL shift 1)."""
    c1 = tf.c1; c2 = tf.c2; c3 = tf.c3; c4 = tf.c4
    o1 = tf.o1; o2 = tf.o2
    h1 = tf.h1; h2 = tf.h2; h3 = tf.h3
    l1 = tf.l1; l2 = tf.l2; l3 = tf.l3
    v = tf.v; t = tf.t
    n = tf.n
    atr = tf.atr_s()
    r_ok = np.isfinite(atr) & (atr > 0)
    atr_safe = np.where(r_ok, atr, 1.0)
    F = np.zeros(n, dtype=bool)

    def done(m):
        return np.asarray(m, dtype=bool) & r_ok

    thr = float(thr); off = float(off)

    if cid == 0:
        s = _rsum(atr, 50) / 50.0
        return done((atr / np.maximum(s, 1e-12)) > (1.0 + thr / 100.0))
    if cid == 1:
        s = _rsum(atr, 50) / 50.0
        return done((atr / np.maximum(s, 1e-12)) < (1.0 - thr / 100.0))
    if cid == 2:
        return done((v / np.maximum(_rmean(v, 20), 1.0)) > (1.0 + thr / 100.0))
    if cid == 3:
        return done((v / np.maximum(_rmean(v, 20), 1.0)) < (1.0 - thr / 100.0))
    if cid == 4:
        return done(tf.rsi_g(14) < 35.0)
    if cid == 5:
        return done(tf.rsi_g(14) > 65.0)
    if cid == 6:
        return done(tf.adx()[0] > 25.0)
    if cid == 7:
        return done(tf.adx()[0] < 20.0)
    if cid in (8, 9):
        hi = _sh(_rmax(h1, 20), 1); lo = _sh(_rmin(l1, 20), 1)
        p = (c1 - lo) / np.maximum(hi - lo, 1e-12)
        return done(p < 0.25) if cid == 8 else done(p > 0.75)
    if cid == 10:
        return done(((c1 - tf.ema(200)) / atr_safe) < -1.0)
    if cid == 11:
        return done(((c1 - tf.ema(200)) / atr_safe) > 1.0)
    if cid == 12:
        e20 = tf.ema(20); e50 = tf.ema(50); e200 = tf.ema(200)
        return done((e50 > e200) & (l1 <= e20) & (c1 > e20))
    if cid == 13:
        e20 = tf.ema(20); e50 = tf.ema(50); e200 = tf.ema(200)
        return done((e50 < e200) & (h1 >= e20) & (c1 < e20))
    if cid == 14:
        e50 = tf.ema(50); e200 = tf.ema(200)
        return done((e50 > e200) & (l1 <= e50) & (c1 > e50))
    if cid == 15:
        e50 = tf.ema(50); e200 = tf.ema(200)
        return done((e50 < e200) & (h1 >= e50) & (c1 < e50))
    if cid in (16, 17, 18, 19):
        N = 50 if cid >= 18 else 20
        hi = _sh(_rmax(h1, N), 1); lo = _sh(_rmin(l1, N), 1)
        if cid in (16, 18):
            return done((l1 < lo) & (c1 > lo))
        return done((h1 > hi) & (c1 < hi))
    if cid in (20, 21):
        hi = _sh(_rmax(h1, 20), 1); lo = _sh(_rmin(l1, 20), 1)
        rng = hi - lo
        base = r_ok & np.isfinite(rng) & (rng >= 2.0 * atr)
        e50 = tf.ema(50); e200 = tf.ema(200)
        if cid == 20:
            return base & (e50 > e200) & (c1 >= lo + 0.21 * rng) & (c1 <= lo + 0.38 * rng)
        return base & (e50 < e200) & (c1 >= lo + 0.62 * rng) & (c1 <= lo + 0.79 * rng)
    if cid in (22, 23, 24, 25, 50, 51, 52, 53):
        m = {22: 0.0, 23: 0.0, 24: 0.25, 25: 0.25, 50: 1.0, 51: 1.0, 52: 1.0, 53: 1.0}[cid]
        k = m * atr_safe
        if cid in (22, 24, 50, 52):
            return done((l1 - h3) > k)
        return done((l3 - h1) > k)
    if cid == 26:
        return done((c1 - o1) > 1.5 * atr)
    if cid == 27:
        return done((c1 - o1) < -1.5 * atr)
    if cid in (28, 30):
        N = 50 if cid == 30 else 20
        hi = _sh(_rmax(h1, N), 1)
        return done(c1 > hi)
    if cid in (29, 31):
        N = 50 if cid == 31 else 20
        lo = _sh(_rmin(l1, N), 1)
        return done(c1 < lo)
    if cid == 32:
        rng = h1 - l1
        return done((rng > 0) & ((np.minimum(o1, c1) - l1) >= 0.60 * rng))
    if cid == 33:
        rng = h1 - l1
        return done((rng > 0) & ((h1 - np.maximum(o1, c1)) >= 0.60 * rng))
    if cid == 34:
        return done((c1 > o1) & (c2 < o2) & (c1 >= h2) & (o1 <= c2))
    if cid == 35:
        return done((c1 < o1) & (c2 > o2) & (c1 <= l2) & (o1 >= c2))
    if cid in (36, 37):
        rng = h1 - l1
        # r = H[shift k]-L[shift k], k=1..7 -> barres j .. j-6
        mn = np.full(n, np.nan)
        for i in range(7):
            rr = _sh(h1 - l1, i)
            mn = rr if i == 0 else np.fmin(mn, rr)
        base = (rng <= mn + 1e-12)
        return done(base & (c1 > o1)) if cid == 36 else done(base & (c1 < o1))
    if cid == 38:
        return done(tf.rsi_g(14) < 30.0)
    if cid == 39:
        return done(tf.rsi_g(14) > 70.0)
    if cid == 40:
        return done((c1 > c4) & (c1 > o1))
    if cid == 41:
        return done((c1 < c4) & (c1 < o1))
    if cid in (42, 43):
        # pivot 5 barres, scan k=2..40 -> b = j-1 .. j-39, on prend le plus proche
        if cid == 42:
            x = h1
            isp = ((x >= _sh(x, 2)) & (x >= _sh(x, 1)) & (x >= _sh(x, -1)) & (x >= _sh(x, -2)))
        else:
            x = l1
            isp = ((x <= _sh(x, 2)) & (x <= _sh(x, 1)) & (x <= _sh(x, -1)) & (x <= _sh(x, -2)))
        isp = np.nan_to_num(isp.astype(float), nan=0.0).astype(bool)
        found = np.zeros(n, dtype=bool); pv = np.full(n, np.nan)
        for k in range(1, 40):          # k=1 -> b=j-1 (MQL k=2), k=39 -> b=j-39 (MQL k=40)
            b = _sh(np.where(isp, x, np.nan), k)
            take = (~found) & np.isfinite(b)
            pv[take] = b[take]; found |= take
        if cid == 42:
            return found & r_ok & (c1 > pv) & (c2 <= pv)
        return found & r_ok & (c1 < pv) & (c2 >= pv)
    if cid in (44, 45):
        hi = _sh(_rmax(h1, 20), 1); lo = _sh(_rmin(l1, 20), 1)
        if cid == 44:
            return done((h1 >= hi - 0.1 * atr) & (c1 < h1 - 0.5 * atr))
        return done((l1 <= lo + 0.1 * atr) & (c1 > l1 + 0.5 * atr))
    if cid in (46, 47, 48, 49, 70, 71):
        bh, blo = tf.box_hi_lo(21600)
        ok = np.isfinite(bh)
        if cid == 46:
            return done(ok & (l1 < blo - 0.25 * atr) & (c1 > blo))
        if cid == 47:
            return done(ok & (h1 > bh + 0.25 * atr) & (c1 < bh))
        if cid == 48:
            return done(ok & (c1 > bh + 0.25 * atr))
        if cid == 49:
            return done(ok & (c1 < blo - 0.25 * atr))
        p = (c1 - blo) / np.maximum(bh - blo, 1e-12)
        return done(ok & (p < 0.20)) if cid == 70 else done(ok & (p > 0.80))
    if cid in (54, 55):
        # gEma34 / gStd34 (EMA34 sur 250 barres seed=close la plus ancienne)
        e = _ema(tf.c, 34)     # approximation : seed identique a la barre 0 (warmup long)
        m1 = e; s1 = _rstd(tf.c, 34)
        m2 = _sh(e, 1); s2 = _sh(_rstd(tf.c, 34), 1)
        lo1 = m1 - 2.0 * s1; hi1 = m1 + 2.0 * s1
        lo2 = m2 - 2.0 * s2; hi2 = m2 + 2.0 * s2
        if cid == 54:
            return done((c2 < lo2) & (c1 > lo1))
        return done((c2 > hi2) & (c1 < hi1))
    if cid == 64:
        return done((h1 - l1) > (1.0 + thr / 100.0) * atr)
    if cid == 65:
        return done((h1 - l1) < (1.0 - thr / 100.0) * atr)
    if cid in (66, 67):
        hi = _sh(_rmax(h1, 50), 1); lo = _sh(_rmin(l1, 50), 1)
        p = (c1 - lo) / np.maximum(hi - lo, 1e-12)
        return done(p < 0.10) if cid == 66 else done(p > 0.90)
    if cid in (68, 69):
        dh, dl = tf.day_hi_lo()
        p = (c1 - dl) / np.maximum(dh - dl, 1e-12)
        return done(p < 0.15) if cid == 68 else done(p > 0.85)
    if cid in (72, 73):
        m = _rmean(c1, 20)
        sd = np.sqrt(np.maximum(_rmean(c1 * c1, 20) - m * m, 1e-18))
        bbw = np.where(m > 0, 4.0 * sd / np.maximum(m, 1e-12), 1.0)
        return done(bbw < 0.00143) if cid == 72 else done(bbw > 0.0028)
    if cid == 74:
        adx, pdi, ndi = tf.adx()
        return done((pdi - ndi) < -12.43)
    if cid in (75, 76):
        e5 = tf.ema(50); e2 = tf.ema(200)
        r = (e5 - e2) / atr_safe
        base = r_ok & (e5 > 0) & (e2 > 0)
        return base & ((r < -3.259) if cid == 75 else (r > 3.0))
    if cid == 77:
        hh = _rmax(h1, 100)           # k=1..100 -> barres j..j-99
        return done(((hh - c1) / atr_safe) > 9.219)
    if cid in (78, 79):
        rng = h1 - l1
        base = r_ok & (rng > 0)
        if cid == 78:
            return base & (((c1 - l1) / rng) < 0.2129)
        return base & (((np.minimum(o1, c1) - l1) / rng) < 0.06803)
    if cid == 89:
        return r_ok.copy()
    if 80 <= cid <= 87:
        e50 = tf.ema(50); e200 = tf.ema(200)
        if cid == 80: return done(((e50 - e200) / atr_safe) < -1.403)
        if cid == 81: return done(((e50 - e200) / atr_safe) < -1.810)
        if cid == 82: return done(((c1 - e200) / atr_safe) < -2.210)
        if cid == 83: return done(((c1 - e200) / atr_safe) < -2.730)
        if cid == 84: return done(((c1 - e200) / atr_safe) > 5.171)
        if cid == 86: return done(((c1 - e50) / atr_safe) < -1.347)
        if cid == 87: return done(((e50 - e200) / atr_safe) > 3.591)
        if cid == 85:
            m = _rmean(c1, 34)
            sd = np.sqrt(np.maximum(_rmean(c1 * c1, 34) - m * m, 1e-18))
            e = tf.ema(34)
            return done((sd > 0) & (((c1 - e) / (2.0 * sd)) < -0.4064))
    if 100 <= cid <= 105:
        e50 = tf.ema(50); e200 = tf.ema(200)
        if cid == 100: return done(((e50 - e200) / atr_safe) < -1.978)
        if cid == 101: return done(((e50 - e200) / atr_safe) < -1.414)
        if cid == 102: return done(((c1 - e200) / atr_safe) < -2.158)
        if cid == 103: return done(((e50 - e200) / atr_safe) < 3.583)
        if cid == 104: return done(((e50 - e200) / atr_safe) < -1.462)
        return done(((c1 - e50) / atr_safe) < -1.073)
    if 110 <= cid <= 112:
        hh = ((t % 86400) // 3600)
        if cid == 110: return done(hh >= 17)
        if cid == 111: return done(hh >= 16)
        return done(hh <= 2)
    if cid == 120:
        s = _rsum(atr, 50) / 50.0
        return done((atr / np.maximum(s, 1e-12)) < 0.80)
    if cid == 121:
        return done(c1 < _rmean(c1, 20))
    if cid == 122:
        rng = h1 - l1
        return done((rng > 0) & ((h1 - np.maximum(o1, c1)) / np.maximum(rng, 1e-12) > 0.5845))
    if cid == 123:
        return done(((c1 - _sh(c1, 8)) / atr_safe) < -1.417)
    if cid in (130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150):
        return _gcond_m3(tf, cid, r_ok, atr_safe)
    raise NotImplementedError("gCond id %s non porte dans mirror_engine.py" % cid)


def _rstd(x, n):
    m = _rmean(x, n)
    return np.sqrt(np.maximum(_rmean(x * x, n) - m * m, 0.0))


def _gcond_m3(tf, cid, r_ok, atr_safe):
    c1 = tf.c1; o1 = tf.o1; h1 = tf.h1; l1 = tf.l1; c4 = tf.c4
    t = tf.t; n = tf.n; atr = tf.atr_s()
    if cid == 130:
        return r_ok.copy()
    hm3 = ((t % 86400) // 3600)
    d64 = t.astype("datetime64[s]")
    dow3 = (d64.astype("datetime64[D]").astype(int) + 3) % 7   # 1970-01-01 = jeudi(3) -> lundi=0
    rng3 = h1 - l1
    cp3 = np.where(rng3 > 0, (c1 - l1) / np.maximum(rng3, 1e-12), 0.5)
    uw3 = np.where(rng3 > 0, (h1 - np.maximum(o1, c1)) / np.maximum(rng3, 1e-12), 0.0)
    uwA3 = h1 - np.maximum(o1, c1)
    m = _rmean(c1, 20)
    sd = np.sqrt(np.maximum(_rmean(c1 * c1, 20) - m * m, 1e-18))
    bbw3 = np.where(m > 0, 4.0 * sd / np.maximum(m, 1e-12), 1.0)
    ar3 = atr / np.maximum(_rsum(atr, 50) / 50.0, 1e-12)
    e200 = tf.ema(200)
    dh, dl = tf.day_hi_lo()
    dp3 = (c1 - dl) / np.maximum(dh - dl, 1e-12)
    if cid == 131: return r_ok & (bbw3 < 0.00143) & (dow3 == 4)
    if cid == 132: return r_ok & (c1 > e200 + 0.5 * atr_safe) & (bbw3 < 0.00143) & (dow3 == 4)
    if cid == 133: return r_ok & (bbw3 < 0.00143) & (ar3 < 0.8) & (dow3 == 4)
    if cid == 134: return r_ok & (c1 > e200 + 0.5 * atr_safe) & (c1 < c4) & (c1 < o1) & (dow3 == 4)
    if cid == 135: return r_ok & (c1 > e200 + 1.0 * atr_safe) & (dow3 == 0) & ((hm3 == 7) | (hm3 == 8))
    if cid == 136: return r_ok & (bbw3 > 0.0028) & (dow3 == 0) & ((hm3 == 7) | (hm3 == 8))
    if cid == 137: return r_ok & (c1 < e200 - 0.5 * atr_safe) & (dow3 == 0)
    if cid == 138: return r_ok & (c1 < e200 - 1.0 * atr_safe) & (dow3 == 0)
    if cid == 139: return r_ok & (c1 < e200 - 1.0 * atr_safe) & (ar3 > 1.2) & (dow3 == 0)
    if cid == 140: return r_ok & (c1 > e200 + 0.5 * atr_safe) & (bbw3 < 0.00143)
    if cid == 141: return r_ok & (cp3 < 0.20) & (c1 > e200 + 0.5 * atr_safe)
    if cid == 142: return r_ok & (cp3 < 0.10)
    if cid == 143: return r_ok & (uw3 >= 0.50) & (cp3 < 0.50)
    if cid == 144: return r_ok & (uwA3 > 0.5 * atr_safe) & (cp3 < 0.50)
    if cid == 145: return r_ok & ((c1 - o1) < -0.5 * atr_safe)
    if cid == 146: return r_ok & (c1 < o1) & (rng3 > 0) & (((o1 - c1) / np.maximum(rng3, 1e-12)) > 0.8)
    if cid == 147: return r_ok & ((c1 - o1) < -1.0 * atr_safe)
    if cid == 148: return r_ok & (bbw3 < 0.00143) & (hm3 == 0)
    if cid == 149: return r_ok & (c1 > e200 + 0.5 * atr_safe) & (ar3 < 0.8) & (hm3 == 17)
    if cid == 150: return r_ok & (dp3 > 0.85) & (ar3 < 0.8) & ((hm3 == 4) | (hm3 == 5))
    return np.zeros(n, dtype=bool)


# ============================================================ tag / familles
TAG_RE = re.compile(r"F(\d+)_L(\d+)_l(\d+)_T([\d.]+)_t([\d.]+)_R(\d+)_V(\d+)_S(\d+)_D(\d+)"
                    r"_A(\d+)_O([\d.]+)_X(\d+)_P([\d.]+)_Q([\d.]+)_TR(\d+)_H(\d+)")


def parse_tag(tag):
    m = TAG_RE.search(tag)
    if not m:
        raise ValueError("tag illisible: %s" % tag)
    g = m.groups()
    return dict(tag=tag, fam=int(g[0]), look=int(g[1]), look2=int(g[2]),
                thr=float(g[3]), thr2=float(g[4]), trend=int(g[5]), volf=int(g[6]),
                sess=int(g[7]), dirn=int(g[8]), atrper=int(g[9]), off=float(g[10]),
                rev=int(g[11]), sl=float(g[12]), tp=float(g[13]),
                trail=int(g[14]), hold=int(g[15]))


def session_ok(hour, sess):
    if sess == 0: return True
    if sess == 1: return 7 <= hour < 16
    if sess == 2: return 13 <= hour < 21
    if sess == 3: return 0 <= hour < 8
    if sess == 4: return 4 <= hour < 22
    if sess == 5: return 7 <= hour < 20
    if sess == 6: return 8 <= hour < 20
    if sess == 7: return 12 <= hour < 22
    if sess == 8: return 13 <= hour < 23
    if sess == 9: return 0 <= hour < 12
    if sess == 10: return 6 <= hour < 14
    if sess == 11: return 14 <= hour < 20
    if sess == 12: return 8 <= hour < 18
    if sess == 13: return 0 <= hour < 9
    if sess == 14: return hour >= 16 or hour < 2
    if sess == 15: return 6 <= hour < 21
    if sess == 16: return hour != 21
    if sess == 17: return hour >= 16
    if sess == 18: return hour < 6
    return 6 <= hour < 21


class Mirror:
    """Charge un symbole une fois, evalue des tags (fenetre d1..d2)."""

    def __init__(self, sym, verbose=False, plateau_filter=False, vol_mode=VOL_MODE):
        self.sym = sym
        self.m5raw = load_m5(sym, verbose=verbose, plateau_filter=plateau_filter,
                             vol_mode=vol_mode)
        self.tfs = {}
        self.tfs["M5"] = resample_tf(self.m5raw, "M5")
        self._htf_idx = {}
        self._gcond_cache = {}
        n = len(self.m5raw["t"])
        self.sig = np.arange(1, n)          # barre k (tick d'ouverture) -> signal s=k-1
        self.s = self.sig - 1
        # temps
        t = self.m5raw["t"]
        self.hour = ((t % 86400) // 3600).astype(np.int64)
        d64 = t.astype("datetime64[s]")
        self.year = d64.astype("datetime64[Y]").astype(int) + 1970
        self.doy = (d64.astype("datetime64[D]") - d64.astype("datetime64[Y]")).astype(int)
        self.volavg50 = _rmean(self.m5raw["v"], 50)
        self.ema200_m5 = self.tfs["M5"].ema(200)
        self.atr_m5 = self.tfs["M5"].atr_s()

    def tf(self, name):
        if name not in self.tfs:
            self.tfs[name] = resample_tf(self.m5raw, name)
        return self.tfs[name]

    def hidx(self, name):
        if name not in self._htf_idx:
            self._htf_idx[name] = htf_shift1_index(self.m5raw["t"], self.sig, self.tf(name))
        return self._htf_idx[name]

    def gmask(self, name, cid, thr, off):
        key = (name, cid, thr, off)
        if key not in self._gcond_cache:
            m = gcond(self.tf(name), cid, thr, off)
            if name == "M5":
                self._gcond_cache[key] = m[self.s]          # aligne sur les barres signal
            else:
                j = self.hidx(name)
                out = np.zeros(len(self.s), dtype=bool)
                ok = j >= 0
                out[ok] = m[j[ok]]
                self._gcond_cache[key] = out
        return self._gcond_cache[key]

    def ema_htf(self, name, p):
        key = ("ematf", name, p)
        if key not in self._gcond_cache:
            j = self.hidx(name)
            arr = self.tf(name).ema(p)
            out = np.zeros(len(self.s))
            ok = j >= 0
            out[ok] = arr[j[ok]]
            self._gcond_cache[key] = out
        return self._gcond_cache[key]

    def adx_htf(self, name):
        key = ("adxtf", name)
        if key not in self._gcond_cache:
            j = self.hidx(name)
            a = self.tf(name).adx()
            out = [np.zeros(len(self.s)) for _ in range(3)]
            ok = j >= 0
            for q in range(3):
                out[q][ok] = a[q][j[ok]]
            self._gcond_cache[key] = out
        return self._gcond_cache[key]

    # ---------------- signal de la famille (sur les barres signal s = k-1)
    def family_signal(self, p):
        fam = p["fam"]; thr = p["thr"]; thr2 = p["thr2"]; off = p["off"]
        m5 = self.tfs["M5"]
        c1 = m5.c1[self.s]
        ns = len(self.s)
        lng = np.zeros(ns, dtype=bool); sht = np.zeros(ns, dtype=bool)
        if fam == 55:
            c4 = self.gmask("H4", p["look"], thr, off)
            c30 = self.gmask("M30", p["look2"], thr2, off)
            c5 = self.gmask("M5", p["rev"], thr, off)
            t = c4 & c30 & c5
            lng = t.copy(); sht = t.copy()
        elif fam == 57:
            c1h = self.gmask("H1", p["look"], thr, off)
            c30 = self.gmask("M30", p["look2"], thr2, off)
            c5 = self.gmask("M5", p["rev"], thr, off)
            t = c1h & c30 & c5
            lng = t.copy(); sht = t.copy()
        elif fam == 58:
            s = self.s
            rsi58 = m5.rsi_g(14)[s]
            ema20v = m5.ema(20)[s]; ema50v = m5.ema(50)[s]; ema200v = m5.ema(200)[s]
            m = _rmean(m5.c1, 20)
            v = np.maximum(_rmean(m5.c1 * m5.c1, 20) - m * m, 0.0)
            bbwbp = 4.0 * np.sqrt(v) / np.maximum(m5.c1, 1e-12) * 10000.0
            rng = m5.h1 - m5.l1
            cp = np.where(rng > 0, (m5.c1 - m5.l1) / np.maximum(rng, 1e-12), 1.0)
            lw = np.where(rng > 0, (np.minimum(m5.c1, m5.o1) - m5.l1) / np.maximum(rng, 1e-12), 0.0)
            bbwbp = bbwbp[s]; cp = cp[s]; lw = lw[s]
            hh = _sh(_rmax(m5.h1, 100), 1)[s]        # k=2..101 -> H[s-1..s-100]
            atr = self.atr_m5[s]
            dhh = np.where(atr > 0, (hh - c1) / np.maximum(atr, 1e-12), 0.0)
            bEma = (c1 < ema20v) & (c1 < ema50v) & (c1 < ema200v)
            bRsi = rsi58 < thr
            bCp = cp < 0.35
            bLw = lw > 0.15
            bBb = bbwbp < thr2
            bHh = dhh > 0.0
            bH4 = c1 < self.ema_htf("H4", 200)
            bH1 = c1 < self.ema_htf("H1", 200)
            L = p["look"]
            if L == 1: dip = bEma & bRsi
            elif L == 2: dip = bEma & bRsi & bCp
            elif L == 3: dip = bEma & bRsi & bCp & bLw
            elif L == 4: dip = bEma & bRsi & bCp & bLw & bBb
            elif L == 5: dip = bEma & bRsi & bBb & bHh
            elif L == 6: dip = bEma & bRsi & bBb & bH4
            elif L == 7: dip = bEma & bRsi & bCp & bLw & bBb & bHh & bH4
            elif L == 8:
                sc = (bEma.astype(int) + bRsi.astype(int) + bCp.astype(int) + bLw.astype(int) +
                      bBb.astype(int) + bHh.astype(int) + bH4.astype(int) + bH1.astype(int))
                dip = sc >= 5
            else: dip = bEma & bRsi & bCp & bLw & bBb
            lng = dip.copy()
            sht[:] = False
        elif fam == 59:
            exp4 = self.gmask("H4", 0, thr, off)
            tr_ = p["trend"]
            regL = np.ones(ns, dtype=bool); regS = np.ones(ns, dtype=bool)
            if tr_ == 2:
                e4 = self.ema_htf("H4", 200); regL = c1 > e4; regS = c1 < e4
            elif tr_ == 3:
                e450 = self.ema_htf("H4", 50); e4200 = self.ema_htf("H4", 200)
                regL = e450 > e4200; regS = e450 < e4200
            elif tr_ == 4:
                e1 = self.ema_htf("H1", 200); regL = c1 > e1; regS = c1 < e1
            elif tr_ == 5:
                e150 = self.ema_htf("H1", 50); e1200 = self.ema_htf("H1", 200)
                regL = e150 > e1200; regS = e150 < e1200
            elif tr_ == 6:
                e4 = self.ema_htf("H4", 200); e450 = self.ema_htf("H4", 50)
                regL = (c1 > e4) & (e450 > e4); regS = (c1 < e4) & (e450 < e4)
            elif tr_ == 7:
                e4 = self.ema_htf("H4", 200); e1 = self.ema_htf("H1", 200)
                regL = (c1 > e4) & (c1 > e1); regS = (c1 < e4) & (c1 < e1)
            elif tr_ == 8:
                adx4 = self.adx_htf("H4")[0]; regL = adx4 > 25.0; regS = regL.copy()
            tg5 = np.ones(ns, dtype=bool) if p["look"] <= 0 else self.gmask("M5", p["look"], thr2, off)
            g30 = np.ones(ns, dtype=bool) if p["look2"] <= 0 else self.gmask("M30", p["look2"], thr2, off)
            ok = exp4 & tg5 & g30
            lng = ok & regL; sht = ok & regS
            if p["rev"] == 1:
                lng, sht = sht.copy(), lng.copy()
        elif fam == 60:
            e450 = self.ema_htf("H4", 50); e4200 = self.ema_htf("H4", 200)
            bull = (e450 > 0) & (e4200 > 0) & (e450 > e4200)
            mom = c1 > m5.c2[self.s]
            L = p["look"]
            if L == 0:
                tl = (bull & mom) | (~bull & ~mom); ts = (bull & ~mom) | (~bull & mom)
            elif L == 1:
                tl = (bull & ~mom) | (~bull & mom); ts = (bull & mom) | (~bull & ~mom)
            elif L == 2:
                tl = ~mom; ts = mom
            else:
                tl = mom; ts = ~mom
            if p["rev"] == 1:
                tl, ts = ts, tl
            lng = tl; sht = ts
        else:
            raise NotImplementedError("famille F%d non portee" % fam)
        # swap F<55 (InpRev==1) - deja fait dans les familles, no-op ici
        # allowL / allowS + filtre EMA200 M5 (InpTrend==1)
        allowL = np.ones(ns, dtype=bool); allowS = np.ones(ns, dtype=bool)
        if p["dirn"] == 1: allowS[:] = False
        if p["dirn"] == 2: allowL[:] = False
        if p["trend"] == 1:
            e200 = self.ema200_m5[self.s]
            pos = e200 > 0
            allowL = allowL & ~(pos & (c1 < e200))
            allowS = allowS & ~(pos & (c1 > e200))
        takeL = lng & allowL; takeS = sht & allowS
        side = np.where(takeL, 1, np.where(takeS, -1, 0)).astype(np.int8)
        return side, (lng & allowL) | (sht & allowS)

    # ---------------- simulation complete d'un tag
    def run(self, tag, d1=None, d2=None):
        p = parse_tag(tag)
        t = self.m5raw["t"]
        n = len(t)
        i0, i1 = self.window(d1, d2, n)
        side_sig, active = self.family_signal(p)
        return self._simulate(p, i0, i1, side_sig, active)

    def stats(self, tag, d1=None, d2=None):
        """Chemin EXACT (run complet) + cout funnel_pod -> dict(n, R_net, dd, rdd, t, years)."""
        p = parse_tag(tag)
        tr = self.run(tag, d1, d2)
        return net_stats(tr, self.sym, p["sl"])

    def window(self, d1, d2, n):
        t = self.m5raw["t"]
        if d1 is None:
            i0 = 1
        else:
            e1 = _date_epoch(d1)
            i0 = int(np.searchsorted(t, e1, side="left"))
            if i0 < 1:
                i0 = 1
        if d2 is None:
            i1 = n - 1
        else:
            e2 = _date_epoch(d2) + 86400
            i1 = int(np.searchsorted(t, e2, side="left")) - 1
            i1 = min(i1, n - 1)
        return i0, i1

    def _simulate(self, p, i0, i1, side_sig, active):
        t = self.m5raw["t"]; o = self.m5raw["o"]; h = self.m5raw["h"]
        l = self.m5raw["l"]; c = self.m5raw["c"]; v = self.m5raw["v"]
        A = self.atr_m5; va = self.volavg50
        hour = self.hour; year = self.year; doy = self.doy
        sl_mult = p["sl"]; tp_mult = p["tp"]; maxbars = p["hold"]
        volf = p["volf"]; sess = p["sess"]; trail_code = p["trail"]
        m5 = self.tfs["M5"]
        trades = []
        pos = None
        tid = 0
        # signal index s = k-1 ; side_sig/active sont indexes par position dans self.s (0..n-2)
        for k in range(i0, i1 + 1):
            s = k - 1
            si = s                                   # index dans self.s == s
            # ---- StepVirtuals (barre shift 1 = barre s)
            if pos is not None:
                pos["bar"] += 1
                hi = h[s]; lo = l[s]; cl = c[s]
                sl = sl_mult * pos["atr"]; tp = tp_mult * pos["atr"]
                if sl > 0:
                    if pos["side"] > 0:
                        fav = hi - pos["entry"]; adv = pos["entry"] - lo
                    else:
                        fav = pos["entry"] - lo; adv = hi - pos["entry"]
                    mfe = fav / sl
                    if mfe > pos["mfe"]:
                        pos["mfe"] = mfe; pos["barpk"] = pos["bar"]
                    mae = adv / sl
                    if mae > pos["mae"]:
                        pos["mae"] = mae
                    curR = pos["side"] * (cl - pos["entry"]) / sl
                    pl = pos["mfe"] - curR
                    if pl > pos["pull"]:
                        pos["pull"] = pl
                op1 = o[s]
                done = False; rr = 0.0
                if pos["side"] > 0:
                    if lo <= pos["sl"]:
                        fl = op1 if pos["sl"] > op1 else pos["sl"]
                        rr = (fl - pos["entry"]) / sl; done = True
                    elif hi >= pos["entry"] + tp:
                        rr = tp_mult / sl_mult; done = True
                else:
                    if hi >= pos["sl"]:
                        fl = op1 if pos["sl"] < op1 else pos["sl"]
                        rr = (pos["entry"] - fl) / sl; done = True
                    elif lo <= pos["entry"] - tp:
                        rr = tp_mult / sl_mult; done = True
                if not done:
                    dt_y, dt_d, dt_h = year[s], doy[s], hour[s]
                    d0_y, d0_d, d0_h = pos["t0y"], pos["t0d"], pos["t0h"]
                    crossed = (dt_d > d0_d) or (dt_y > d0_y)
                    sameDayClose = (dt_y == d0_y) and (dt_d == d0_d) and (dt_h >= 21) and (d0_h < 21)
                    if volf == 2:
                        sessX = False
                    elif volf == 3:
                        sessX = crossed
                    else:
                        sessX = crossed or sameDayClose
                    if pos["bar"] >= maxbars or sessX:
                        rr = pos["side"] * (cl - pos["entry"]) / sl; done = True
                if not done:
                    self._update_trail(pos, p, m5, s, trail_code)
                if done:
                    trades.append(dict(tag=p["tag"], vid=pos["vid"], side=pos["side"],
                                       rr=rr, bars=pos["bar"], atr=pos["atr"],
                                       t0=pos["t0"], mfe=pos["mfe"], mae=pos["mae"],
                                       pull=pos["pull"], barpk=pos["barpk"], entry=pos["entry"]))
                    pos = None
            # ---- OnTick : nouvelle entree (signal sur barre s)
            if pos is not None:          # AddVirtual: une seule position a la fois
                continue
            if not active[si]:
                continue
            if not session_ok(int(hour[s]), sess):
                continue
            atr = A[s]
            if not (atr > 0):
                continue
            if volf == 1 and v[s] < 1.5 * va[s]:
                continue
            sd = int(side_sig[si])
            if sd == 0:
                continue
            entry = o[k] + (SPREAD if sd > 0 else 0.0)
            pos = dict(vid=tid, side=sd, entry=entry, atr=float(atr), bar=0,
                       t0=int(t[s]), t0y=int(year[s]), t0d=int(doy[s]), t0h=int(hour[s]),
                       sl=entry - sd * sl_mult * float(atr),
                       mfe=0.0, mae=0.0, pull=0.0, barpk=0, tag=p["tag"])
            tid += 1
        return trades

    def _update_trail(self, pos, p, m5, s, code):
        if code <= 0:
            return
        slD = p["sl"] * pos["atr"]
        if slD <= 0:
            return
        atr1 = self.atr_m5[s]
        mfe = pos["mfe"]
        side = pos["side"]
        peakPx = pos["entry"] + mfe * slD if side > 0 else pos["entry"] - mfe * slD
        t = code
        cand = pos["sl"]
        if t >= 1000:
            c_ = t - 1000
            kind = c_ // 100; ai2 = (c_ // 10) % 10; pi = c_ % 10
            aV = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
            pV = [0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0]
            A_ = aV[ai2] if 0 <= ai2 < 6 else 0.5
            P_ = pV[pi] if 0 <= pi < 8 else 0.5
            if mfe >= A_:
                if kind == 1:
                    cand = peakPx - P_ * slD if side > 0 else peakPx + P_ * slD
                elif kind == 2:
                    cand = peakPx - P_ * atr1 if side > 0 else peakPx + P_ * atr1
                elif kind == 3:
                    cand = peakPx * (1.0 - P_ / 100.0) if side > 0 else peakPx * (1.0 + P_ / 100.0)
                elif kind == 4:
                    cand = self.ema_look(p, s)
                elif kind == 5:
                    cand = m5.ema(200)[s]
                elif kind == 6:
                    cand = m5.bb(20)[0][s]
                elif kind == 7:
                    cand = m5.bb(20)[1][s] if side > 0 else m5.bb(20)[2][s]
                elif kind == 8:
                    e = self.ema_look(p, s)
                    cand = e - P_ * atr1 if side > 0 else e + P_ * atr1
                elif kind == 9:
                    vw, sdv = self._vwap_band(s, 20)
                    cand = vw
                elif kind == 10:
                    vw, sdv = self._vwap_band(s, 20)
                    cand = vw - P_ * sdv if side > 0 else vw + P_ * sdv
                elif kind == 12:
                    hh = m5.h1[s - 19:s + 1].max(); ll = m5.l1[s - 19:s + 1].min()
                    cand = hh - P_ * atr1 if side > 0 else ll + P_ * atr1
                elif kind == 13:
                    N = (pi + 1) * 5
                    l13 = m5.l1[s - N + 1:s + 1].min(); h13 = m5.h1[s - N + 1:s + 1].max()
                    cand = l13 if side > 0 else h13
                elif kind == 14:
                    cand = pos["entry"]
                elif kind == 15:
                    cand = pos["entry"] + (pi * 0.25) * slD if side > 0 else pos["entry"] - (pi * 0.25) * slD
                elif kind == 16:
                    N = (pi + 1) * 2
                    if pos["bar"] >= N:
                        cand = pos["entry"]
        elif 1 <= t <= 12:
            ai = (t - 1) // 4; gi = (t - 1) % 4
            A_ = [1.0, 0.5, 1.5][ai]; G = [0.25, 0.5, 0.75, 1.0][gi]
            if mfe >= A_:
                cand = pos["entry"] + (mfe - G) * slD if side > 0 else pos["entry"] - (mfe - G) * slD
        elif 13 <= t <= 15:
            A_ = {13: 0.5, 14: 1.0, 15: 1.5}[t]
            if mfe >= A_:
                cand = pos["entry"]
        elif 16 <= t <= 23:
            bi = (t - 16) // 4; ki = (t - 16) % 4
            A_ = 1.0 if bi == 0 else 0.5
            K = [0.5, 1.0, 1.5, 2.0][ki]
            if mfe >= A_:
                cand = peakPx - K * atr1 if side > 0 else peakPx + K * atr1
        elif 24 <= t <= 26:
            A_ = {24: 0.5, 25: 0.75, 26: 1.0}[t]
            if mfe >= A_:
                cand = self.ema_look(p, s)
        elif 27 <= t <= 29:
            A_ = {27: 0.5, 28: 0.75, 29: 1.0}[t]
            if mfe >= A_:
                cand = m5.bb(20)[0][s]
        elif 30 <= t <= 32:
            A_ = {30: 0.5, 31: 0.75, 32: 1.0}[t]
            if mfe >= A_:
                cand = m5.bb(20)[1][s] if side > 0 else m5.bb(20)[2][s]
        elif 33 <= t <= 35:
            A_ = {33: 0.0, 34: 0.5, 35: 1.0}[t]
            if mfe >= A_:
                cand = self._sar(s)   # necessite le handle SAR
        elif 36 <= t <= 38:
            A_ = {36: 0.5, 37: 0.75, 38: 1.0}[t]
            if mfe >= A_:
                cand = m5.ema(200)[s]
        elif 39 <= t <= 44:
            vw, sdv = self._vwap_band(s, 20)
            A_ = 0.5 if t in (39, 42) else (0.75 if t in (40, 43) else 1.0)
            if mfe >= A_:
                cand = vw if t <= 41 else (vw - sdv if side > 0 else vw + sdv)
        elif 45 <= t <= 47:
            A_ = {45: 0.0, 46: 0.5, 47: 1.0}[t]
            if mfe >= A_:
                hh = m5.h1[s - 19:s + 1].max(); ll = m5.l1[s - 19:s + 1].min()
                cand = hh - 2.0 * atr1 if side > 0 else ll + 2.0 * atr1
        if side > 0:
            if cand > pos["sl"]:
                pos["sl"] = cand
        else:
            if cand < pos["sl"]:
                pos["sl"] = cand

    def ema_look(self, p, s):
        look = p["look"]
        if look <= 0:
            return 0.0
        return self.tfs["M5"].ema(look)[s]

    def _vwap_band(self, s, look):
        v = self.m5raw["v"][s - look + 1:s + 1]
        c = self.m5raw["c"][s - look + 1:s + 1]
        sv = v.sum()
        if sv > 0:
            vw = float((v * c).sum() / sv)
            dd = c - vw
            sd = float(math.sqrt(max((v * dd * dd).sum() / sv, 0.0)))
        else:
            vw = float(c[-1]); sd = 0.0
        return vw, sd

    def _sar(self, s):
        raise NotImplementedError("trail SAR (hSAR) non porte")


def _date_epoch(d):
    d = d.replace("-", ".")
    y, m, dd = [int(x) for x in d.split(".")]
    return int(datetime.datetime(y, m, dd, tzinfo=datetime.timezone.utc).timestamp())


# ============================================================ stats / comparaison
def stats(trades, year_split=True):
    if not trades:
        return dict(n=0, R=0.0, mean=0.0, dd=0.0, rdd=0.0, t=0.0, years={})
    rr = np.array([x["rr"] for x in trades], dtype=float)
    eq = np.cumsum(rr)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    peak = np.maximum(peak, 0.0)
    dd = float(np.max(peak - eq))
    n = len(rr); tot = float(rr.sum()); mean = tot / n
    sd = float(rr.std(ddof=1)) if n > 1 else 0.0
    tstat = mean / (sd / math.sqrt(n)) if sd > 0 else 0.0
    out = dict(n=n, R=round(tot, 4), mean=round(mean, 4), dd=round(dd, 4),
               rdd=round(tot / dd, 3) if dd > 0 else (999.0 if tot > 0 else 0.0),
               t=round(tstat, 3))
    if year_split:
        yrs = {}
        for x in trades:
            y = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=int(x["t0"]))).year
            yrs.setdefault(y, []).append(x["rr"])
        out["years"] = {y: dict(n=len(v), R=round(float(np.sum(v)), 2),
                                mean=round(float(np.mean(v)), 3)) for y, v in sorted(yrs.items())}
    return out


# ============================================================ cout funnel_pod (net R)
def _score_v2():
    try:
        import score_v2 as _S
        return _S
    except Exception:
        return None


def spread_px(sym, h):
    """Spread (prix) a l'heure UTC h, comme funnel_pod.parse : score_v2.UPCOST sinon
    SPREAD_PX * HMULT. (Sur ce repo UPCOST est vide : pas de /root/mt5/upcomers_costs.json.)"""
    S = _score_v2()
    h = int(h)
    if S is not None:
        u = S.UPCOST.get(sym, {}).get(str(h))
        if u:
            return float(u)
        return float(S.SPREAD_PX.get(sym, 0.00008)) * float(S.HMULT.get(h, 1.0))
    return 0.00008


def trade_cost(t0, bars, sym, sl_mult, atr):
    """Cout R d'un trade : px = 0.5*(spread(t0)+spread(t0+300*bars))*1.40 ;
    c = px / (sl_mult * atr)."""
    h1 = (int(t0) % 86400) // 3600
    h2 = (int(t0) + 300 * int(bars)) % 86400 // 3600
    px = 0.5 * (spread_px(sym, h1) + spread_px(sym, h2)) * 1.40
    return px / max(1e-12, float(sl_mult) * float(atr))


def net_rr_trades(trades, sym, sl_mult):
    if not trades:
        return np.zeros(0, dtype=float)
    return np.array([float(x["rr"]) - trade_cost(x["t0"], x["bars"], sym, sl_mult, x["atr"])
                     for x in trades], dtype=float)


def net_stats(trades, sym, sl_mult, year_split=True):
    """Stats sur R NET (rr - cout) ; dd = formule EA (peak>=0, cumsum)."""
    if not trades:
        return dict(n=0, R_net=0.0, R_gross=0.0, mean_net=0.0, dd=0.0, rdd=0.0,
                    **{"R/dd": 0.0}, t=0.0, years={})
    rg = np.array([x["rr"] for x in trades], dtype=float)
    rn = net_rr_trades(trades, sym, sl_mult)
    eq = np.cumsum(rn)
    peak = np.maximum.accumulate(np.concatenate(([0.0], eq)))[1:]
    peak = np.maximum(peak, 0.0)
    dd = float(np.max(peak - eq))
    n = len(rn); tot = float(rn.sum()); mean = tot / n
    sd = float(rn.std(ddof=1)) if n > 1 else 0.0
    tstat = mean / (sd / math.sqrt(n)) if sd > 0 else 0.0
    rdd = round(tot / dd, 3) if dd > 0 else (999.0 if tot > 0 else 0.0)
    out = dict(n=n, R_net=round(tot, 4), R_gross=round(float(rg.sum()), 4),
               mean_net=round(mean, 4), dd=round(dd, 4), rdd=rdd,
               **{"R/dd": rdd}, t=round(tstat, 3))
    if year_split:
        yrs = {}
        for x, r in zip(trades, rn):
            y = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=int(x["t0"]))).year
            yrs.setdefault(y, []).append(float(r))
        out["years"] = {y: dict(n=len(v), R_net=round(float(np.sum(v)), 2),
                                mean_net=round(float(np.mean(v)), 3))
                        for y, v in sorted(yrs.items())}
    else:
        out["years"] = {}
    return out


VR = re.compile(r"^V5TRADE (\S+) (\d+) (-?\d+) (-?[\d.]+) (\d+) ([\d.]+) T(\d+) "
                r"([\d.]+) ([\d.]+) ([\d.]+) (\d+)(?: ([\d.]+))?")


def parse_trace(path):
    hdr = None; trades = []
    with open(path) as f:
        for line in f:
            if line.startswith("###RUN"):
                q = line.split()
                hdr = dict(tag=q[1], sym=q[3], d1=q[4], d2=q[5])
            elif line.startswith("V5TRADE"):
                m = VR.match(line)
                if not m:
                    continue
                g = m.groups()
                trades.append(dict(tag=g[0], vid=int(g[1]), side=int(g[2]), rr=float(g[3]),
                                   bars=int(g[4]), atrp=float(g[5]), t0=int(g[6]),
                                   mfe=float(g[7]), mae=float(g[8]), pull=float(g[9]),
                                   barpk=int(g[10]), entry=float(g[11])))
    return hdr, trades


def strip_sym(s):
    return s[5:] if s.startswith("AXBM5") else s


def compare(sim, ref):
    """Appariement par t0 (unique : une position a la fois)."""
    rs = {x["t0"]: x for x in sim}
    rf = {x["t0"]: x for x in ref}
    keys = sorted(set(rs) | set(rf))
    matched = [k for k in keys if k in rs and k in rf]
    missing = [k for k in keys if k in rf and k not in rs]
    extra = [k for k in keys if k in rs and k not in rf]
    drr = np.array([rs[k]["rr"] - rf[k]["rr"] for k in matched]) if matched else np.array([])
    dbars = np.array([rs[k]["bars"] - rf[k]["bars"] for k in matched]) if matched else np.array([])
    dend = np.array([rs[k]["entry"] - rf[k]["entry"] for k in matched]) if matched else np.array([])
    datr = np.array([rs[k]["atr"] - rf[k]["atrp"] * PIP for k in matched]) if matched else np.array([])
    nref = len(ref); nmatch = len(matched)
    return dict(n_sim=len(sim), n_ref=nref, matched=nmatch,
                pct_matched=round(100.0 * nmatch / max(nref, 1), 2),
                missing_ref=len(missing), extra_sim=len(extra),
                jaccard=round(100.0 * nmatch / max(len(keys), 1), 2),
                mean_drr=round(float(drr.mean()), 5) if len(drr) else 0.0,
                mean_abs_drr=round(float(np.abs(drr).mean()), 5) if len(drr) else 0.0,
                max_abs_drr=round(float(np.abs(drr).max()), 5) if len(drr) else 0.0,
                pct_drr_lt_001=round(100.0 * float((np.abs(drr) < 0.01).mean()), 2) if len(drr) else 0.0,
                bars_eq=round(100.0 * float((dbars == 0).mean()), 2) if len(dbars) else 0.0,
                max_abs_dentry=round(float(np.abs(dend).max()), 7) if len(dend) else 0.0,
                max_abs_datr=round(float(np.abs(datr).max()), 7) if len(datr) else 0.0,
                missing_t0=[int(x) for x in missing[:8]],
                extra_t0=[int(x) for x in extra[:8]])


def run_trace(path, verbose=True):
    hdr, ref = parse_trace(path)
    if hdr is None:
        raise ValueError("pas d'entete ###RUN dans %s" % path)
    sym = strip_sym(hdr["sym"])
    mir = Mirror(sym)
    sim = mir.run(hdr["tag"], hdr["d1"], hdr["d2"])
    cmp_ = compare(sim, ref)
    st_sim = stats(sim, year_split=False)
    st_ref = stats(ref, year_split=False)
    res = dict(path=path, sym=sym, tag=hdr["tag"], d1=hdr["d1"], d2=hdr["d2"],
               cmp=cmp_, stats_sim=st_sim, stats_ref=st_ref)
    if verbose:
        print("=" * 100)
        print("%s  %s  %s..%s" % (sym, hdr["tag"], hdr["d1"], hdr["d2"]))
        print("  match %d/%d (%.2f%%)  missing=%d extra=%d  jaccard=%.2f%%" % (
            cmp_["matched"], cmp_["n_ref"], cmp_["pct_matched"], cmp_["missing_ref"],
            cmp_["extra_sim"], cmp_["jaccard"]))
        print("  drr: mean=%+.5f |mean|=%.5f max=%.5f  <0.01: %.1f%%  bars_eq=%.1f%%" % (
            cmp_["mean_drr"], cmp_["mean_abs_drr"], cmp_["max_abs_drr"],
            cmp_["pct_drr_lt_001"], cmp_["bars_eq"]))
        print("  max|dentry|=%.7f  max|datr|=%.7f" % (cmp_["max_abs_dentry"], cmp_["max_abs_datr"]))
        print("  SIM: %s" % st_sim)
        print("  REF: %s" % st_ref)
        if cmp_["missing_t0"]:
            print("  missing t0 (ref non reproduits):", cmp_["missing_t0"])
        if cmp_["extra_t0"]:
            print("  extra t0 (sim en trop):", cmp_["extra_t0"])
    return res


def run_all(verbose=False):
    """Rejoue TOUTES les traces de C:/EAFarm/traces_sample (un Mirror par symbole)."""
    files = []
    for d in sorted(os.listdir(DIR_TRACES)):
        p = os.path.join(DIR_TRACES, d)
        if not os.path.isdir(p):
            continue
        for fn in sorted(os.listdir(p)):
            if fn.endswith(".txt"):
                files.append(os.path.join(p, fn))
    cache = {}
    rows = []
    for p in files:
        hdr, ref = parse_trace(p)
        if hdr is None:
            continue
        sym = strip_sym(hdr["sym"])
        if sym not in cache:
            cache[sym] = Mirror(sym)
        mir = cache[sym]
        sim = mir.run(hdr["tag"], hdr["d1"], hdr["d2"])
        cm = compare(sim, ref)
        rows.append(dict(file=os.path.relpath(p, DIR_TRACES), sym=sym, tag=hdr["tag"],
                         n_ref=cm["n_ref"], n_sim=cm["n_sim"], matched=cm["matched"],
                         pct=cm["pct_matched"], missing=cm["missing_ref"], extra=cm["extra_sim"],
                         mean_abs_drr=cm["mean_abs_drr"], max_abs_drr=cm["max_abs_drr"],
                         bars_eq=cm["bars_eq"]))
        if verbose:
            ok = (cm["missing_ref"] == 0 and cm["extra_sim"] == 0 and cm["max_abs_drr"] < 0.001)
            print("%-4s %-52s %-58s ref=%5d sim=%5d match=%5d (%.2f%%) |drr|=%.5f" % (
                "OK" if ok else "FAIL", os.path.basename(p)[:52], hdr["tag"][:58],
                cm["n_ref"], cm["n_sim"], cm["matched"], cm["pct_matched"], cm["mean_abs_drr"]))
    perfect = sum(1 for r in rows if r["missing"] == 0 and r["extra"] == 0 and r["max_abs_drr"] < 0.001)
    print("-\n%d/%d fichiers en match EXACT (0 missing, 0 extra, |drr|<0.001)" % (perfect, len(rows)))
    return rows


BATCH = [
    # (trace dir, file) -- 5 cas de reference
    ("traces_idxwlw10", "opt_0_AXBM5GBRIDXGBP_2019.01.01.txt"),   # F60 L0 P2.50
    ("traces_idxwlw10", "opt_1_AXBM5GBRIDXGBP_2019.01.01.txt"),   # F60 L0 P2.50 (2e)
    ("traces_idxwlw6", "opt_0_AXBM5GBRIDXGBP_2019.01.01.txt"),    # F58 L4 T50 t18 P1.50
    ("traces_idxwlw6", "opt_11_AXBM5GBRIDXGBP_2019.01.01.txt"),   # F58 L5 S16 P1.00
    ("traces_idxwlw2", "opt_0_AXBM5GBRIDXGBP_2019.01.01.txt"),    # F55 L0 l0 T10 t10 X0
    ("traces_idxwlw2", "opt_8_AXBM5GBRIDXGBP_2019.01.01.txt"),    # F55 L10 l73 X10 S17
    ("traces_idxwlw8", "opt_0_AXBM5GBRIDXGBP_2019.01.01.txt"),    # F55 L0 l65 X72 T20 t50
    ("traces_idxwlw8", "opt_11_AXBM5GBRIDXGBP_2019.01.01.txt"),   # F55 L74 l65 X72 T25 t50
    ("traces_idxwlw7", "opt_0_AXBM5FRAIDXEUR_2019.01.01.txt"),    # F59 L8 T15 R3 ... D1
    ("traces_idxwlw7", "opt_22_AXBM5FRAIDXEUR_2019.01.01.txt"),   # F59 D2 (shorts) S16
    ("traces_idxwlw7", "opt_5_AXBM5FRAIDXEUR_2019.01.01.txt"),    # F59 TR5
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", help="fichier trace V5TRADE (entete ###RUN)")
    ap.add_argument("--batch", action="store_true", help="rejoue les cas de reference")
    ap.add_argument("--all", action="store_true", help="rejoue TOUTES les traces de traces_sample")
    ap.add_argument("--sym", help="symbole (sans AXBM5)")
    ap.add_argument("--tags", help="tags separes par des virgules")
    ap.add_argument("--tagfile", help="fichier avec un tag par ligne")
    ap.add_argument("--d1", default="2019.01.01")
    ap.add_argument("--d2", default="2026.09.30")
    ap.add_argument("--stats-only", action="store_true", help="pas de comparaison trace")
    ap.add_argument("--json", help="ecrit le resultat JSON")
    args = ap.parse_args()

    if args.all:
        rows = run_all(verbose=True)
        if args.json:
            with open(args.json, "w") as f:
                json.dump(rows, f, indent=1)
        return
    if args.batch:
        out = []
        for d, fn in BATCH:
            p = os.path.join(DIR_TRACES, d, fn)
            if not os.path.exists(p):
                print("absent:", p)
                continue
            out.append(run_trace(p))
        if args.json:
            with open(args.json, "w") as f:
                json.dump(out, f, indent=1)
        return
    if args.trace:
        res = run_trace(args.trace)
        if args.json:
            with open(args.json, "w") as f:
                json.dump(res, f, indent=1)
        return
    if args.sym:
        tags = []
        if args.tags:
            tags = [x.strip() for x in args.tags.split(",") if x.strip()]
        if args.tagfile:
            with open(args.tagfile) as f:
                tags += [l.strip() for l in f if l.strip() and not l.startswith("#")]
        mir = Mirror(args.sym)
        out = []
        for tg in tags:
            tr = mir.run(tg, args.d1, args.d2)
            st = stats(tr, year_split=True)
            out.append(dict(tag=tg, stats=st))
            print("%s  n=%d R=%.2f mean=%.4f dd=%.2f R/DD=%.2f t=%.2f" % (
                tg, st["n"], st["R"], st["mean"], st["dd"], st["rdd"], st["t"]))
            if st["years"]:
                print("   years:", {y: (v["n"], v["R"]) for y, v in st["years"].items()})
        if args.json:
            with open(args.json, "w") as f:
                json.dump(out, f, indent=1)
        return
    ap.print_help()


if __name__ == "__main__":
    main()
