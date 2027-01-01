# W5 - rapports conds / combos x session
import numpy as np, json

OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
Z = np.load(f"{OUT}/conds.npz", allow_pickle=True)
mk = list(Z["marg_keys"]); M = Z["marg"]; ck = list(Z["combo_keys"]); C = Z["combo"]; B = Z["base"]
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]
SESS = {0: None, 1: (7, 16), 2: (13, 21), 3: (0, 8), 4: (4, 22), 5: (7, 20),
        6: (8, 20), 7: (12, 22), 8: (13, 23), 9: (0, 12), 10: (6, 14),
        11: (14, 20), 12: (8, 18), 13: (0, 9), 14: "16-2", 15: (6, 21), 16: "!=21"}


def hmask(s):
    v = SESS[s]
    if v is None: return np.ones(24, bool)
    if v == "!=21": return (np.arange(24) != 21)
    if v == "16-2": return (np.arange(24) >= 16) | (np.arange(24) < 2)
    return (np.arange(24) >= v[0]) & (np.arange(24) < v[1])


BASE = B.sum(axis=0)      # (5,24) toutes syms
TB = BASE[0].sum()
print("== BASELINE (long, fwd 1h/4h/8h en ATR, 2013-2017) ==")
print(f"total obs={TB:.0f} mean_f1={BASE[1].sum()/TB:+.4f} mean_f4={BASE[2].sum()/BASE[5].sum():+.4f} mean_f8={BASE[3].sum()/BASE[6].sum():+.4f} mean|f1|={BASE[4].sum()/TB:.3f}")
print("\n-- baseline par session --")
for s in range(17):
    m = hmask(s); n = BASE[0][m].sum()
    print(f"s{s:2d} n={n:8.0f} share={100*n/TB:5.1f}% mean_f1={BASE[1][m].sum()/n:+.4f} f4={BASE[2][m].sum()/max(BASE[5][m].sum(),1):+.3f} f8={BASE[3][m].sum()/max(BASE[6][m].sum(),1):+.3f} abs={BASE[4][m].sum()/n:.3f}")

print("\n== BASELINE PAR SYMBOLE (mean_f1 ; de-moyenne par heure pas faite ici) ==")
for i, s in enumerate(SYMS):
    b = B[i]; n = b[0].sum()
    # profil horaire de-mean : (mean_f1 par heure - moyenne sym)
    prof = np.where(b[0] > 0, b[1] / np.maximum(b[0], 1), np.nan)
    mean_all = b[1].sum() / n if n else np.nan
    dev = prof - mean_all
    top = np.argsort(np.nan_to_num(dev, nan=-9))[::-1][:4]
    bot = np.argsort(np.nan_to_num(dev, nan=9))[:3]
    print(f"{s:15s} n_day_obs={n:6.0f} mean_f1={mean_all:+.3f} abs={b[4].sum()/n:.3f} | meilleures h: " +
          " ".join(f"h{h}({dev[h]:+.2f})" for h in top) + " | pires: " + " ".join(f"h{h}({dev[h]:+.2f})" for h in bot))

print("\n== MARGE : gCond individuels (long, toutes heures) ==")
print(f"{'cond':10s} {'freq%':>6s} {'n':>8s} {'mean_f1':>8s} {'x_base':>7s} {'f4':>7s} {'f8':>7s} {'abs':>6s}")
rows = []
for i, k in enumerate(mk):
    a = M[i]; n = a[0].sum()
    rows.append((k, n, a[1].sum() / n, a[2].sum() / max(a[5].sum(), 1), a[3].sum() / max(a[6].sum(), 1), a[4].sum() / n, 100 * n / TB))
rows.sort(key=lambda r: -r[2])
for r in rows:
    print(f"{r[0]:10s} {r[6]:6.2f} {r[1]:8.0f} {r[2]:+8.4f} {r[2]/(BASE[1].sum()/TB):7.2f} {r[3]:+7.3f} {r[4]:+7.3f} {r[5]:6.3f}")

print("\n== COMBO (look H4, look2 M30, rev M5) : top par mean_f1, n>=15000 ==")
print(f"{'combo':14s} {'freq%':>6s} {'n':>8s} {'mean_f1':>8s} {'f4':>7s} {'f8':>7s} {'abs':>6s}")
cr = []
for i, k in enumerate(ck):
    a = C[i]; n = a[0].sum()
    if n < 1: continue
    cr.append((k, n, a[1].sum() / n, a[2].sum() / max(a[5].sum(), 1), a[3].sum() / max(a[6].sum(), 1), a[4].sum() / n, 100 * n / TB))
cr.sort(key=lambda r: -r[2])
for r in cr[:40]:
    print(f"{r[0]:14s} {r[6]:6.2f} {r[1]:8.0f} {r[2]:+8.4f} {r[3]:+7.3f} {r[4]:+7.3f} {r[5]:6.3f}")
print("-- pires 10 --")
for r in cr[-10:]:
    print(f"{r[0]:14s} {r[6]:6.2f} {r[1]:8.0f} {r[2]:+8.4f} {r[3]:+7.3f} {r[4]:+7.3f} {r[5]:6.3f}")

print("\n== COMBO x SESSION : mean_f1 dans la session (n>=3000) ==")
for s in [0, 2, 6, 7, 8, 11, 14, 16, 1, 5, 3]:
    m = hmask(s)
    ns = BASE[0][m].sum(); bs = BASE[1][m].sum() / ns
    out = []
    for i, k in enumerate(ck):
        a = C[i]; n = a[0][m].sum()
        if n < 3000: continue
        out.append((a[1][m].sum() / n, a[1][m].sum() / n - bs, n, k, a[3][m].sum() / max(a[6][m].sum(), 1), a[2][m].sum() / max(a[5][m].sum(), 1)))
    out.sort(reverse=True)
    print(f"\n-- session {s} {SESS[s]} baseline mean_f1={bs:+.4f} --")
    print(f"{'combo':14s} {'n':>8s} {'mean_f1':>8s} {'delta':>7s} {'f4':>7s} {'f8':>7s}")
    for r in out[:15]:
        print(f"{r[3]:14s} {r[2]:8.0f} {r[0]:+8.4f} {r[1]:+7.4f} {r[5]:+7.3f} {r[4]:+7.3f}")
