# W5 - rapport shortlist combos
import numpy as np
OUT = "C:/EAFarm/repo_agent/scripts/idxw5_cache"
Z = np.load(f"{OUT}/tags2.npz", allow_pickle=True)
SA = Z["SA"]; SY = Z["SY"]; SH = Z["SH"]; LB = list(Z["labels"]); CNTY = Z["CNTY"]; BASEY = Z["BASEY"]; TOT = float(Z["tot"])
SYMS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "DEUIDXEUR", "FRAIDXEUR",
        "GBRIDXGBP", "ITAIDXEUR", "EUSIDXEUR", "ESPIDXEUR", "CHEIDXCHF",
        "JPNIDXJPY", "HKGIDXHKD", "AUSIDXAUD", "XAUUSD"]
SESSN = {0: "0:toutes", 1: "1:7-16", 2: "2:13-21", 3: "3:0-8", 4: "4:4-22", 5: "5:7-20", 6: "6:8-20",
         7: "7:12-22", 8: "8:13-23", 9: "9:0-12", 10: "10:6-14", 11: "11:14-20", 12: "12:8-18",
         13: "13:0-9", 14: "14:16-2", 15: "15:6-21", 16: "16:!=21"}

print("== SHORTLIST (H4 look, M30 look2, M5 rev) : global 2013-2017 ==")
print(f"{'combo':10s} {'freq%':>6s} {'n/an':>7s} {'mean_f1':>8s} {'hit%':>5s} {'abs':>5s} {'f4':>6s} {'f8':>6s}")
rows = []
for i, k in enumerate(LB):
    a = SA[i, :, 0]
    n = a[0]
    rows.append((a[1] / max(n, 1), n, 100 * n / TOT, n / 5.0, 100 * a[2] / max(n, 1), a[3] / max(n, 1),
                 a[4] / max(a[5], 1), a[6] / max(a[7], 1), k))
rows.sort(reverse=True)
for r in rows:
    print(f"{r[8]:10s} {r[2]:6.2f} {r[3]:7.0f} {r[0]:+8.3f} {r[4]:5.1f} {r[5]:5.2f} {r[6]:+6.2f} {r[7]:+6.2f}")

print("\n== PAR ANNEE (mean_f1 ; n/an) — base = mean_f1 inconditionnel de l'annee ==")
print("annee      " + " ".join(f"{y:>13d}" for y in range(2013, 2018)))
print("baseline   " + " ".join(f"{(BASEY[y-2013,1]/BASEY[y-2013,0]):+13.3f}" for y in range(2013, 2018)))
for i, k in enumerate(LB):
    cells = []
    for y in range(2013, 2018):
        n = CNTY[i, y - 2013]
        cells.append(f"{SY[i, y-2013].sum()/max(n,1):+.3f}/{n/1:5.0f}" if n > 30 else "      .      ")
    print(f"{k:10s} " + " ".join(f"{c:>13s}" for c in cells))

print("\n== PAR SESSION (mean_f1 / n-an / hit%) ==")
print(f"{'combo':10s} " + " ".join(f"{SESSN[s]:>16s}" for s in [0, 1, 2, 6, 7, 8, 11, 12, 14, 16, 10]))
for i, k in enumerate(LB):
    cells = []
    for s in [0, 1, 2, 6, 7, 8, 11, 12, 14, 16, 10]:
        a = SA[i, :, s]; n = a[0]
        cells.append(f"{a[1]/max(n,1):+.2f}/{n/5:4.0f}/{100*a[2]/max(n,1):2.0f}" if n > 200 else "      .       ")
    print(f"{k:10s} " + " ".join(f"{c:>16s}" for c in cells))

print("\n== PAR SYMBOLE (mean_f1 / n-an) ==")
print(f"{'combo':10s} " + " ".join(f"{s[:6]:>10s}" for s in SYMS))
for i, k in enumerate(LB):
    cells = []
    for j in range(len(SYMS)):
        n = SY[i, 5, j]
        cells.append(f"{SY[i,6,j]/n:+.2f}/{n/5:4.0f}" if n > 50 else "     .    ")
    print(f"{k:10s} " + " ".join(f"{c:>10s}" for c in cells))

print("\n== PROFIL HORAIRE (mean_f1 par heure UTC ; n/an) ==")
print("combo      " + " ".join(f"{h:5d}" for h in range(24)))
for i, k in enumerate(LB):
    if LB[i] not in ("9_4_29", "9_4_66", "9_4_8", "9_66_29", "9_66_66", "9_5_5", "28_9_5", "5_4_29"):
        continue
    cells = []
    for h in range(24):
        n = SH[i, 0, h]
        cells.append(f"{SH[i,1,h]/n:+5.2f}" if n > 150 else "  .  ")
    print(f"{k:10s} " + " ".join(cells))
