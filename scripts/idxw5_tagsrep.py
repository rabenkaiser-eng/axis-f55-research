# W5 - rapport des combos candidats
import numpy as np

OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
Z = np.load(f"{OUT}/tags.npz", allow_pickle=True)
S = Z["sess"]; Y = Z["sym"]; H = Z["hour"]; LB = list(Z["labels"]); DS = list(Z["desc"])
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]
SESSN = {0: "toutes", 1: "7-16", 2: "13-21", 3: "0-8", 4: "4-22", 5: "7-20", 6: "8-20",
         7: "12-22", 8: "13-23", 9: "0-12", 10: "6-14", 11: "14-20", 12: "8-18",
         13: "0-9", 14: "16-2", 15: "6-21", 16: "!=21"}
TB = 2956200.0  # total obs (bars good) 2013-2017, 14 syms

print("== 24 COMBOS CANDIDATS : global (toutes heures, 2013-2017) ==")
print(f"{'combo':12s} {'desc':42s} {'freq%':>6s} {'fills/an*':>9s} {'mean_f1':>8s} {'abs':>6s} {'f4':>7s}")
rows = []
for i in range(len(LB)):
    n = S[i, 0, 0]; sf1 = S[i, 1, 0]; sabs = S[i, 4, 0]
    f4 = S[i, 2, 0] / max(S[i, 5, 0], 1)
    rows.append((sf1 / max(n, 1), n, 100 * n / TB, n / 5.0, sabs / max(n, 1), f4, LB[i], DS[i]))
for r in rows:
    print(f"{r[6]:12s} {r[7]:42s} {r[2]:6.2f} {r[3]:9.0f} {r[0]:+8.3f} {r[4]:6.2f} {r[5]:+7.2f}")
print("* fills/an = barres-conditions par an (14 symboles cumules) ; le EA n'en prend qu'un sous-ensemble (1 position a la fois).")

print("\n== PAR SESSION (mean_f1 / n) ==")
print(f"{'combo':12s} " + " ".join(f"{SESSN[s]:>13s}" for s in [0, 2, 11, 14, 7, 8, 6, 12, 10]))
for i in range(len(LB)):
    cells = []
    for s in [0, 2, 11, 14, 7, 8, 6, 12, 10]:
        n = S[i, 0, s]
        cells.append(f"{S[i,1,s]/max(n,1):+.2f}/{n/5.0:5.0f}")
    print(f"{LB[i]:12s} " + " ".join(f"{c:>13s}" for c in cells))

print("\n== PAR SYMBOLE (mean_f1 ; n/an) ==")
print(f"{'combo':12s} " + " ".join(f"{s[:6]:>11s}" for s in SYMS))
for i in range(len(LB)):
    cells = []
    for j in range(len(SYMS)):
        n = Y[i, j, 0]
        cells.append(f"{Y[i,j,1]/n:+.2f}/{n/5.0:4.0f}" if n > 50 else "      .    ")
    print(f"{LB[i]:12s} " + " ".join(f"{c:>11s}" for c in cells))

print("\n== PROFIL HORAIRE (mean_f1 par heure UTC) des combos momentum et MR ==")
print("combo        " + " ".join(f"{h:5d}" for h in range(24)))
for i in range(len(LB)):
    cells = []
    for h in range(24):
        n = H[i, 0, h]
        cells.append(f"{H[i,1,h]/n:+5.2f}" if n > 200 else "   . ")
    print(f"{LB[i]:12s} " + " ".join(cells))
