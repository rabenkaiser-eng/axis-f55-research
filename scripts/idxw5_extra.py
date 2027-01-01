# W5 - extras : profil horaire de-moyenne, stabilite annuelle des conds, gaps/overnight,
# rollover/DST, correlation intra-session, stats des 24 combos candidats
import numpy as np, json, glob
from scipy.signal import lfilter

OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
ROOT = "C:/EAFarm/duka_m5"
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]


def load_sym(s):
    fs = sorted(glob.glob(f"{ROOT}/{s}/*.csv"))
    d = np.vstack([np.loadtxt(f, delimiter=",", skiprows=1) for f in fs])
    t = d[:, 0].astype(np.int64)
    o = np.argsort(t, kind="mergesort"); d = d[o]; t = t[o]
    keep = np.ones(len(t), bool); keep[1:] = t[1:] != t[:-1]
    d = d[keep]; t = t[keep]
    keep = d[:, 2] > d[:, 3]
    return t[keep], d[keep, 1], d[keep, 2], d[keep, 3], d[keep, 4], d[keep, 5]


def ema(x, n):
    a = 2.0 / (n + 1.0)
    return lfilter([a], [1.0, -(1.0 - a)], x, zi=[x[0] * (1 - a)])[0]


def wavg(x, k):
    """moyenne glissante CAUSALE : out[i] = mean(x[i-k+1..i]) (les k dernieres valeurs)"""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    cs = np.cumsum(np.r_[0.0, x])
    out[k - 1:] = (cs[k:] - cs[:-k]) / k
    return out


def year_of(day):
    return np.where(day < 15706, 2012, np.where(day < 16071, 2013, np.where(day < 16436, 2014,
            np.where(day < 16801, 2015, np.where(day < 17167, 2016, np.where(day < 17532, 2017, 2018))))))


# ---------- 1. profil horaire de-moyenne + stabilite annuelle des conds ----------
print("== 1. PROFIL HORAIRE DE-MOYENNE PAR SYMBOLE (mean_f1(h) - mean_f1(sym)) ==")
hsum = np.zeros(24); hw = np.zeros(24)
for s in SYMS:
    t, o, h, l, c, v = load_sym(s)
    n = len(t)
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    atr = wavg(tr, 14); atr = np.where(atr > 0, atr, np.nan)
    f1 = np.full(n, np.nan)
    ok = (t[12:] - t[:n - 12]) <= 12 * 300 + 600
    f1[:n - 12] = np.where(ok, (c[12:] - c[:n - 12]) / atr[:n - 12], np.nan)
    f1 = np.clip(f1, -10, 10)
    hour = ((t // 3600) % 24)
    good = np.isfinite(f1)
    m = f1[good].mean()
    prof = np.full(24, np.nan)
    for hh in range(24):
        mm = good & (hour == hh)
        if mm.sum() > 500:
            prof[hh] = f1[mm].mean() - m
    print(f"{s:15s} " + " ".join(f"{p:+.2f}" if np.isfinite(p) else "  .  " for p in prof))
    hsum += np.nan_to_num(prof); hw += np.isfinite(prof)
print("MOYENNE 14 sym " + " ".join(f"{(hsum[i]/hw[i]):+.2f}" if hw[i] > 0 else "  .  " for i in range(24)))
print("  heures          " + " ".join(f"{hh:5d}" for hh in range(24)))

print("\n== 2. STABILITE : cond RSI>65 (id5) M5/M30/H4 et bande 2sig (54) par annee et par symbole ==")
def conds_sym(s):
    t, o, h, l, c, v = load_sym(s)
    n = len(t)
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    atr = wavg(tr, 14); atr = np.where(atr > 0, atr, np.nan)
    f1 = np.full(n, np.nan)
    ok = (t[12:] - t[:n - 12]) <= 12 * 300 + 600
    f1[:n - 12] = np.where(ok, (c[12:] - c[:n - 12]) / atr[:n - 12], np.nan)
    f1 = np.clip(f1, -10, 10)
    dd = np.diff(c, prepend=c[0])
    up = np.where(dd > 0, dd, 0.0); dn = np.where(dd < 0, -dd, 0.0)
    mu = wavg(up, 14); md = wavg(dn, 14)
    rsi = 100 - 100 / (1 + mu / np.maximum(md, 1e-12))
    e34 = ema(c, 34); m34 = wavg(c, 34); s34 = np.sqrt(np.maximum(wavg(c * c, 34) - m34 * m34, 1e-12))
    c2 = np.concatenate([[c[0]], c[:-1]])
    e34_2 = np.concatenate([[e34[0]], e34[:-1]]); s34_2 = np.concatenate([[s34[0]], s34[:-1]])
    b5 = rsi > 65
    b54 = (c2 < e34_2 - 2 * s34_2) & (c > e34 - 2 * s34)
    day = t // 86400
    return t, f1, ok, b5, b54, year_of(day), ((t // 3600) % 24)


print("-- mean_f1 | RSI>65 (M5) par annee --")
acc = {y: [0, 0.0] for y in range(2013, 2018)}
acc54 = {y: [0, 0.0] for y in range(2013, 2018)}
accB = {y: [0, 0.0] for y in range(2013, 2018)}
per_sym = {s: [0, 0.0] for s in SYMS}
for s in SYMS:
    t, f1, ok, b5, b54, yr, hour = conds_sym(s)
    g = np.isfinite(f1)
    for y in range(2013, 2018):
        m = g & b5 & (yr == y); acc[y][0] += int(m.sum()); acc[y][1] += float(f1[m].sum())
        m2 = g & b54 & (yr == y); acc54[y][0] += int(m2.sum()); acc54[y][1] += float(f1[m2].sum())
        m3 = g & (yr == y); accB[y][0] += int(m3.sum()); accB[y][1] += float(f1[m3].sum())
    m = g & b5; per_sym[s] = [int(m.sum()), float(f1[m].sum())]
    print(f"{s:15s} n={m.sum():6d} mean_f1|rsi>65={f1[m].mean():+.3f}  (freq {100*m.sum()/g.sum():4.1f}%)")
print("par annee : annee  n  mean_f1|rsi>65  mean_f1_base  ratio | n54 mean_f1|54")
for y in range(2013, 2018):
    n5, s5 = acc[y]; n0, s0 = accB[y]; n54, s54 = acc54[y]
    print(f"{y}  n5={n5:7d} f1={s5/max(n5,1):+.3f}  base={s0/n0:+.3f}  ratio={(s5/n5)/(s0/n0):.1f} | n54={n54:6d} f1={s54/max(n54,1):+.3f}")

# ---------- 3. GAPS / overnight ----------
print("\n== 3. GAPS DE SESSION (barre i -> i+1 avec trou > 15 min) ==")
G = np.load(f"{OUT}/gaps.npz")
gs = G["sym"]; gh0 = G["h0"]; gh1 = G["h1"]; gl = G["lenmin"]; gr = G["gret"]
print(f"n gaps={len(gr)}  mean gret={np.nanmean(gr):+.4f} ATR  median={np.nanmedian(gr):+.4f}  |mean|={np.nanmean(np.abs(gr)):.3f}")
print("par symbol : h_fermeture(h0) le plus frequent, n, mean_gret, |gret|, duree med (min)")
for i, s in enumerate(SYMS):
    m = gs == i
    if m.sum() == 0: continue
    vals, cnt = np.unique(gh0[m], return_counts=True)
    top = vals[np.argmax(cnt)]
    print(f"{s:15s} n={m.sum():5d} h0_top={top:2d} ({cnt.max():4d})  mean={np.nanmean(gr[m]):+.3f}  |g|={np.nanmean(np.abs(gr[m])):.2f}  medlen={np.median(gl[m]):5.0f}min")
print("\n-- mean gret par heure de fermeture (h0) : --")
for hh in range(24):
    m = gh0 == hh
    if m.sum() > 100:
        print(f"h0={hh:2d} n={m.sum():5d} mean={np.nanmean(gr[m]):+.3f} |g|={np.nanmean(np.abs(gr[m])):.2f} medlen={np.median(gl[m]):4.0f}")
print("\n-- mean gret par heure d'ouverture (h1) : --")
for hh in range(24):
    m = gh1 == hh
    if m.sum() > 100:
        print(f"h1={hh:2d} n={m.sum():5d} mean={np.nanmean(gr[m]):+.3f} |g|={np.nanmean(np.abs(gr[m])):.2f}")

# ---------- 4. ROLLOVER / DST : barres presentes par heure, par mois ----------
print("\n== 4. HEURES PRESENTES PAR MOIS (USA500 2014-2017, barres M5) : h avec le plus de barres manquantes ==")
import datetime
for s in ["USA500IDXUSD", "DEUIDXEUR"]:
    t, o, h, l, c, v = load_sym(s)
    t0 = t
    month = np.array([datetime.datetime.utcfromtimestamp(x).month for x in t0[::1]]) if False else None
    days = t0 // 86400
    mon = ((days - 15706) % 365 // 31 + 1)  # approximatif non utilise
    hh = (t0 // 3600) % 24
    yr = year_of(days)
    # compter barres par (an, h) et regarder h=20..23
    print(f"-- {s} : barres par heure 19..23 et par annee --")
    for y in range(2013, 2018):
        row = []
        for h2 in range(19, 24):
            row.append(int(((yr == y) & (hh == h2)).sum()))
        tot = ((yr == y) & (hh >= 6) & (hh <= 19)).sum()
        print(f"  {y} h19..23={row}  (bars h6-19={int(tot)})")
    # DST : jours de juin vs janvier, heure de fermeture
    m6 = (((days) % 365 >= 151) & ((days) % 365 <= 180))
    m1 = (((days) % 365 >= 0) & ((days) % 365 <= 30))
    print(f"  juinet~ h19..23={[int(((hh==h2)&m6).sum()) for h2 in range(19,24)]} ; janvier~ h19..23={[int(((hh==h2)&m1).sum()) for h2 in range(19,24)]}")

# ---------- 5. CORRELATION intra-session ----------
print("\n== 5. CORRELATION : intra-journaliere par plage horaire (H1 returns) ==")
# reconstruire H1 returns par sym et par plage
h1 = {}
for s in SYMS:
    t, o, h, l, c, v = load_sym(s)
    b = t // 3600
    first = np.concatenate([[0], np.where(b[1:] != b[:-1])[0] + 1])
    last = np.concatenate([first[1:] - 1, [len(b) - 1]])
    h1[s] = (b[first], c[last])
for lo, hi, name in [(0, 24, "toutes"), (13, 21, "13-20 US"), (7, 16, "7-15 EU"), (0, 8, "0-7 ASIA"), (16, 24, "16-23")]:
    keys = None; R = {}
    for s in SYMS:
        b, cl = h1[s]
        hh = b % 24
        ok = (hh >= lo) & (hh < hi)
        b2 = b[ok]; c2 = cl[ok]
        r = np.full(len(b2), np.nan); r[1:] = c2[1:] / c2[:-1] - 1.0
        R[s] = dict(zip(b2.tolist(), r.tolist()))
        ks = set(b2.tolist()); keys = ks if keys is None else keys & ks
    keys = sorted(keys)
    M = np.array([[R[s].get(k, np.nan) for k in keys] for s in SYMS])
    ok = np.isfinite(M[1:]).all(axis=0)
    C = np.corrcoef(M[:, ok])
    off = C[~np.eye(len(SYMS), dtype=bool)]
    print(f"-- plage {name} n_keys={ok.sum()} mean pairwise={off.mean():.3f} ; paires US/EU, US/HKG, EU/XAU, US/XAU :")
    ii = {s: i for i, s in enumerate(SYMS)}
    for a, b_ in [("USA500IDXUSD", "USATECHIDXUSD"), ("USA500IDXUSD", "DEUIDXEUR"), ("USA500IDXUSD", "HKGIDXHKD"),
                  ("USA500IDXUSD", "JPNIDXJPY"), ("USA500IDXUSD", "XAUUSD"), ("DEUIDXEUR", "XAUUSD"),
                  ("DEUIDXEUR", "FRAIDXEUR"), ("USA500IDXUSD", "AUSIDXAUD"), ("DEUIDXEUR", "JPNIDXJPY")]:
        print(f"    {a[:6]}-{b_[:6]}: {C[ii[a], ii[b_]]:.2f}")
