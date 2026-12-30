#!/usr/bin/env python3
"""Controle des M5 2012-2017 avant import dans MT5, puis comparaison avec les barres 2018 deja sur les pods.
  python scripts/check_old_data.py DOSSIER_DUKA DOSSIER_REF
DOSSIER_DUKA/<SYM>/<annee>.csv (time,open,high,low,close,volume), 2018.csv compris : il sert de raccord.
DOSSIER_REF/<SYM>.csv : export M5 du symbole custom AXBM5<SYM> sur janvier-mars 2018, memes colonnes.
Ecrit results/history_start_ok.json : {symbole: premiere annee bonne}. Le funnel lit history_start.json :
y recopier un symbole seulement apres son import et un test sur le pod.
"""
import csv, datetime as dt, json, math, os, sys
from statistics import median

def ts(x):
    x = x.strip()
    if x.replace(".", "", 1).isdigit() and len(x) >= 9: v = float(x); return int(v / 1000 if v > 1e11 else v)
    x = x.replace("Z", "").replace("T", " ").split("+")[0]
    for f in ("%Y-%m-%d %H:%M:%S", "%Y.%m.%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y.%m.%d %H:%M"):
        try: return int(dt.datetime.strptime(x, f).replace(tzinfo=dt.timezone.utc).timestamp())
        except ValueError: pass
    raise ValueError("date illisible : " + x)

def load(p):
    out = []
    for r in csv.reader(open(p)):
        try: out.append((ts(r[0]),) + tuple(float(v) for v in r[1:6]))
        except (ValueError, IndexError):
            if out: raise
    return out

def ratio(b):
    """volume / moyenne des 20 barres precedentes : c'est ce que lisent volHi et volLo."""
    out, w = {}, []
    for x in b:
        if len(w) == 20 and sum(w) > 0: out[x[0]] = x[5] / (sum(w) / 20)
        w = (w + [x[5]])[-20:]
    return out

def corr(x, y):
    n = len(x); mx, my = sum(x) / n, sum(y) / n
    a, b = sum((v - mx) ** 2 for v in x), sum((v - my) ** 2 for v in y)
    return sum((p - mx) * (q - my) for p, q in zip(x, y)) / math.sqrt(a * b) if a > 0 and b > 0 else 0.0

def check(sym, duka, ref):
    """(premiere annee utilisable ou None, problemes). Toutes les annees de cette date a 2017 doivent etre bonnes."""
    start, msg = None, []
    for y in range(2017, 2011, -1):
        b = year(duka, sym, y)
        if b: msg += b; break
        start = y
    if start is None or start > 2015: return None, msg + ["moins de 3 annees bonnes"]
    b = join(sym, duka, ref)
    return (None if b else start), msg + b

def year(duka, sym, y):
        bad = []; p = os.path.join(duka, sym, "%d.csv" % y)
        if not os.path.exists(p): return ["%d absent" % y]
        b = load(p); t = [x[0] for x in b]; days = len({x // 86400 for x in t})
        if any(q <= p_ for p_, q in zip(t, t[1:])): bad.append("%d : dates en double ou desordonnees" % y)
        if any(x[2] < max(x[1], x[4]) or x[3] > min(x[1], x[4]) or x[3] <= 0 for x in b): bad.append("%d : OHLC incoherent" % y)
        if days < 240: bad.append("%d : %d jours seulement" % (y, days))
        if sum(x[5] <= 0 for x in b) > 0.05 * len(b): bad.append("%d : plus de 5 %% de volumes nuls" % y)
        flat = sum(x[2] == x[3] for x in b) / max(1, len(b))
        if flat > 0.15: bad.append("%d : %.0f %% de barres plates" % (y, 100 * flat))
        return bad

def join(sym, duka, ref):
    bad = []
    p, q = os.path.join(duka, sym, "2018.csv"), os.path.join(ref, sym + ".csv")
    if not os.path.exists(p) or not os.path.exists(q): return bad + ["raccord 2018 impossible (fichier absent)"]
    a, r = load(p), load(q); C = {x[0]: x for x in a}; R = {x[0]: x for x in r}
    best = max(range(-12, 13), key=lambda h: sum((k + h * 3600) in C and abs(C[k + h * 3600][4] / v[4] - 1) < 2e-4 for k, v in R.items()))
    if best: bad.append("decalage horaire de %+d h avec 2018" % best)
    com = [k for k in R if k in C]
    if len(com) < 0.9 * len(R): bad.append("%.0f %% des barres 2018 retrouvees" % (100 * len(com) / max(1, len(R))))
    if com:
        rg = median(R[k][2] - R[k][3] for k in com) or 1e-9
        e = median(abs(C[k][4] - R[k][4]) for k in com) / rg
        if e > 0.10: bad.append("prix differents (ecart median %.0f %% du range d'une barre : bid/ask ou echelle ?)" % (100 * e))
        va, vr = ratio(a), ratio(r); k2 = [k for k in com if k in va and k in vr]
        c = corr([va[k] for k in k2], [vr[k] for k in k2]) if len(k2) > 100 else 0
        if c < 0.95: bad.append("volumes differents (corr %.2f) : volHi / volLo ne veulent plus dire la meme chose" % c)
    return bad

def main(duka, ref):
    ok = {}
    for s in sorted(os.listdir(duka)):
        if not os.path.isdir(os.path.join(duka, s)): continue
        try: y, b = check(s, duka, ref)
        except Exception as e: y, b = None, ["erreur : %s" % e]
        print("%-15s %s %s" % (s, "OK depuis %d" % y if y else "NON", " | ".join(b)), flush=True)
        if y: ok[s] = y
    json.dump(ok, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "history_start_ok.json"), "w"), indent=1)
    print("%d symboles bons" % len(ok))

if __name__ == "__main__":
    main(*sys.argv[1:3]) if len(sys.argv) == 3 else print(__doc__)
