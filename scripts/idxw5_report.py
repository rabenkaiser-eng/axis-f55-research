# W5 - rapports : heure UTC / dow / session / rollover / regime / annee / correlation
import numpy as np, json, sys

OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
Z = np.load(f"{OUT}/table.npz")
meta = json.load(open(f"{OUT}/meta.json"))
SYMS = meta["syms"]
hour = Z["hour"]; dow = Z["dow"]; year = Z["year"]; sym = Z["sym"]; n = Z["n"]
f1 = Z["f1"]; f4 = Z["f4"]; f8 = Z["f8"]; absf = Z["absf"]; atr = Z["atr"]
atrr = Z["atrr"]; bull = Z["bull"]; brk = Z["brk"]

SESS = {0: None, 1: (7, 16), 2: (13, 21), 3: (0, 8), 4: (4, 22), 5: (7, 20),
        6: (8, 20), 7: (12, 22), 8: (13, 23), 9: (0, 12), 10: (6, 14),
        11: (14, 20), 12: (8, 18), 13: (0, 9), 14: "16-2", 15: (6, 21), 16: "!=21"}


def sess_mask(s):
    v = SESS[s]
    if v is None:
        return np.ones(len(hour), bool)
    if v == "!=21":
        return hour != 21
    if v == "16-2":
        return (hour >= 16) | (hour < 2)
    return (hour >= v[0]) & (hour < v[1])


def stat(mask, val=f1, minn=30):
    x = val[mask]
    x = x[np.isfinite(x)]
    if len(x) < minn:
        return (np.nan, np.nan, np.nan, len(x))
    m = x.mean(); sd = x.std(ddof=1)
    t = m / (sd / np.sqrt(len(x))) if sd > 0 else np.nan
    return (m, t, (x > 0).mean(), len(x))


print("== COUVERTURE ==")
for i, s in enumerate(SYMS):
    m = sym == i
    ys = sorted(set(year[m].tolist()))
    print(f"{s:15s} bars={int(n[m].sum()):7d} groups={int(m.sum()):6d} years={ys[0]}-{ys[-1]} nbars/yr={[int(n[m & (year==y)].sum()) for y in ys]}")

print("\n== HEURE UTC (long, fwd 1h en ATR ; 1 obs = sym x jour x heure) ==")
print("hour  n_obs   mean_f1   t_f1   hit%   mean|f1|  atr%   f4    f8   mean_f1_EW(14 sym)")
for h in range(24):
    m = hour == h
    mm, tt, hit, nn = stat(m)
    aabs = np.nanmean(absf[m]); aatr = 100 * np.nanmean(atr[m])
    a4 = np.nanmean(f4[m]); a8 = np.nanmean(f8[m])
    ew = []
    for i in range(len(SYMS)):
        mm2 = m & (sym == i)
        x = f1[mm2]; x = x[np.isfinite(x)]
        if len(x) > 20:
            ew.append(x.mean())
    print(f"{h:4d} {nn:7d} {mm:+8.4f} {tt:+6.2f} {100*hit:5.1f} {aabs:8.4f} {aatr:5.3f} {a4:+7.3f} {a8:+7.3f}   {np.mean(ew):+8.4f} (k={len(ew)})")

print("\n== HEURE UTC par symbole : mean_f1 (lignes sym, colonnes 0..23) ==")
print("sym            " + " ".join(f"{h:5d}" for h in range(24)))
for i, s in enumerate(SYMS):
    vals = []
    for h in range(24):
        m = (sym == i) & (hour == h)
        x = f1[m]; x = x[np.isfinite(x)]
        vals.append(f"{x.mean():+5.2f}" if len(x) > 20 else "   . ")
    print(f"{s:15s}" + " ".join(vals))

print("\n== HEURE UTC par symbole : n obs par heure (presence) ==")
for i, s in enumerate(SYMS):
    cnts = [int(((sym == i) & (hour == h)).sum()) for h in range(24)]
    print(f"{s:15s}" + " ".join(f"{c:5d}" for c in cnts))

print("\n== JOUR DE LA SEMAINE (0=Mon) ==")
for d in range(7):
    m = dow == d
    mm, tt, hit, nn = stat(m)
    if nn:
        print(f"dow={d} n_obs={nn:7d} mean_f1={mm:+.4f} t={tt:+.2f} hit={100*hit:.1f}% absf={np.nanmean(absf[m]):.4f}")

print("\n== SESSIONS InpSess 0..16 (fwd 1h ATR) ==")
print("sess  fenetre        n_obs  share%  mean_f1   t    hit%   absf   f4     f8")
for s_ in range(17):
    m = sess_mask(s_)
    mm, tt, hit, nn = stat(m)
    sh = 100 * m.mean()
    print(f"{s_:4d}  {str(SESS[s_]):12s} {nn:7d} {sh:6.1f} {mm:+8.4f} {tt:+6.2f} {100*hit:5.1f} {np.nanmean(absf[m]):6.4f} {np.nanmean(f4[m]):+6.3f} {np.nanmean(f8[m]):+6.3f}")

print("\n== ROLLOVER 19..23 UTC par annee : mean_f1 / n_obs ==")
for y in sorted(set(year.tolist())):
    line = []
    for h in range(18, 24):
        m = (year == y) & (hour == h)
        x = f1[m]; x = x[np.isfinite(x)]
        line.append(f"h{h}:{x.mean():+.3f}/{(hour[(year==y)]==h).sum()}")
    print(y, " ".join(line))
print("\n== ROLLOVER : nb de barres par heure 20-23 et par mois (verif DST) ==")
# mois via day
for y in [2014, 2016]:
    print("year", y)
    for mo in range(1, 13):
        pass
print("\n== ROLLOVER 19..23 UTC par symbole : mean_f1 ==")
print("sym            " + " ".join(f"h{h:2d}   " for h in range(18, 24)))
for i, s in enumerate(SYMS):
    row = []
    for h in range(18, 24):
        m = (sym == i) & (hour == h)
        x = f1[m]; x = x[np.isfinite(x)]
        row.append(f"{x.mean():+.3f}" if len(x) > 20 else "  .  ")
    print(f"{s:15s}" + " ".join(f"{r:8s}" for r in row))

print("\n== REGIME H4 (bull = EMA50>EMA200 H4) ==")
for b in [0, 1]:
    for lo, hi in [(0, 0.8), (0.8, 1.2), (1.2, 99)]:
        m = (bull > 0.5 if b else bull < 0.5) & (atrr >= lo) & (atrr < hi)
        mm, tt, hit, nn = stat(m)
        if nn:
            print(f"bull={b} atrr[{lo},{hi}) n={nn:7d} mean_f1={mm:+.4f} t={tt:+.2f} hit={100*hit:.1f}% absf={np.nanmean(absf[m]):.4f} share={100*m.mean():.1f}%")
print("\n== REGIME bull/bear x session (mean_f1) ==")
print("sess  bull=1 mean/t  | bull=0 mean/t")
for s_ in range(17):
    m1 = sess_mask(s_) & (bull > 0.5); m0 = sess_mask(s_) & (bull < 0.5)
    a = stat(m1); b = stat(m0)
    print(f"{s_:3d}  {a[0]:+.4f} t={a[1]:+5.2f} n={a[3]:6d} | {b[0]:+.4f} t={b[1]:+5.2f} n={b[3]:6d}")

print("\n== BULL share + mean_f1 par annee ==")
for y in sorted(set(year.tolist())):
    m = year == y
    print(f"{y} n_obs={int(m.sum()):7d} bull_share={np.nanmean(bull[m]):.2f} mean_f1={np.nanmean(f1[m]):+.4f} absf={np.nanmean(absf[m]):.4f} atr%={100*np.nanmean(atr[m]):.3f}")

print("\n== HEURE UTC x ANNEE (mean_f1) ==")
print("year   " + " ".join(f"{h:5d}" for h in range(24)))
for y in sorted(set(year.tolist())):
    row = []
    for h in range(24):
        m = (year == y) & (hour == h)
        x = f1[m]; x = x[np.isfinite(x)]
        row.append(f"{x.mean():+5.2f}" if len(x) > 20 else "   . ")
    print(f"{y}  " + " ".join(row))

print("\n== HEURE par annee : absf (vol) ==")
print("year   " + " ".join(f"{h:5d}" for h in range(24)))
for y in sorted(set(year.tolist())):
    row = []
    for h in range(24):
        m = (year == y) & (hour == h)
        x = absf[m]; x = x[np.isfinite(x)]
        row.append(f"{x.mean():5.2f}" if len(x) > 20 else "   . ")
    print(f"{y}  " + " ".join(row))

print("\n== CORRELATION daily returns (2013-2017 commun) ==")
Cd = np.load(f"{OUT}/corr_daily.npy")
Ch = np.load(f"{OUT}/corr_h1.npy")
short = [s.replace("IDXUSD", "").replace("IDXEUR", "").replace("IDX", "")[:6] for s in SYMS]
for name, C in (("DAILY", Cd), ("H1", Ch)):
    print("--", name)
    print("        " + " ".join(f"{s[:5]:>6s}" for s in short))
    for i, s in enumerate(short):
        print(f"{s[:7]:7s} " + " ".join(f"{C[i,j]:6.2f}" for j in range(len(SYMS))))
    off = C[~np.eye(len(SYMS), dtype=bool)]
    print(f"mean pairwise={off.mean():.3f} min={off.min():.2f} max={off.max():.2f}")
    pairs = sorted([(C[i, j], SYMS[i], SYMS[j]) for i in range(len(SYMS)) for j in range(i + 1, len(SYMS))])
    print("lowest pairs:", [(round(a, 2), b, c) for a, b, c in pairs[:8]])
    print("highest pairs:", [(round(a, 2), b, c) for a, b, c in pairs[-6:]])
