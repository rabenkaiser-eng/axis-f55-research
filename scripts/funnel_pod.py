#!/usr/bin/env python3
"""Partie pod du funnel (copiee dans /root/mt5 par funnel.py). Lecture seule sur scores.jsonl.
  funnel_pod.py intake SYM        -> meilleures lignes F55 a 3 cellules, une par triplet H4 x M30 x M5
  funnel_pod.py alive DOSSIER     -> alive.txt : tags positifs dans chaque cellule jouee (pruning de la factory)
  funnel_pod.py parse DOSSIER     -> stats nettes par tag, cout x1 et x2, R par jour
"""
import sys, json, glob, re, math, datetime as dt, collections
import score_v2 as S

TRI = re.compile(r"^F55_L(\d+)_l(\d+)_.*_X(\d+)_P([\d.]+)_")


def intake(sym, path="/root/mt5/scores.jsonl", top=300):
    best = {}
    needle = '"sym": "%s"' % sym
    for line in open(path, errors="ignore"):
        if needle not in line or "F55_" not in line: continue
        try: o = json.loads(line)
        except Exception: continue
        m = TRI.match(o.get("tag") or "")
        if not m or o.get("sym") != sym or o.get("cells", 0) != 3 or "minrdd" not in o: continue
        if o.get("n", 0) < 150 or o.get("fitness", 0) <= 0: continue
        k = m.groups()[:3]
        if k not in best or o["fitness"] > best[k]["fitness"]: best[k] = o
    r = sorted(best.values(), key=lambda o: -o["fitness"])[:top]
    return [[o["tag"], o["fitness"], o["n"]] for o in r]


def alive(d):
    import multiprocessing as mp
    fs = sorted(glob.glob("/root/mt5/%s/*.txt" % d)); parts = [fs[i::4] for i in range(4)]
    ok, seen = {}, set()
    with mp.Pool(4) as pool:
        for part in pool.map(S._parse_files, parts):
            for (tag, cell), v in part.items():
                seen.add((tag, cell)); ok.setdefault(tag, {})[cell] = v[0] > 0 and v[2] >= 10
    cells = {c for _, c in seen}
    good = [t for t, c in ok.items() if len(c) == len(cells) and all(c.values())]
    open("/root/mt5/alive.txt", "w").write("\n".join(good) + "\n")
    print("ALIVE %d %d" % (len(good), len(seen)))


def spread(sym, h):
    u = S.UPCOST.get(sym, {}).get(str(h))
    return float(u) if u else S.SPREAD_PX.get(sym, 0.00008) * S.HMULT.get(h, 1.0)


def parse(d):
    tr, runs = collections.defaultdict(list), set()
    for f in glob.glob("/root/mt5/%s/*.txt" % d):
        sym = None
        for line in open(f, errors="ignore"):
            p = line.split()
            if line.startswith("###RUN ") and len(p) >= 6:
                sym = p[3][5:] if p[3].startswith("AXBM5") else p[3]; runs.add(p[1])
            elif line.startswith("V5TRADE ") and len(p) >= 8 and sym:
                m = S.TAG.search(p[1]); sl = float(m.group(1)) if m else 1.5
                t0 = int(p[7][1:]); hour = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).hour
                # cout : moyenne des spreads a l'heure d'entree et a l'heure de sortie
                px = 0.5 * (spread(sym, hour(t0)) + spread(sym, hour(t0 + 300 * int(p[5])))) * 1.40
                tr[p[1]].append((t0, float(p[4]), t0 + 300 * int(p[5]), int(p[3]), px / max(1e-6, sl * (float(p[6]) or 3.0) * 0.0001)))
    out = {t: None for t in runs}
    for tag, l in tr.items():
        l = sorted(set(l)); eq = pk = dd = 0.0; day = collections.defaultdict(float)
        for t0, r, _, _, c in l:
            eq += r - c; pk = max(pk, eq); dd = max(dd, pk - eq); day[t0 // 86400] += r - c
        v = list(day.values()); k = len(v); mu = sum(v) / k
        sd = math.sqrt(sum((x - mu) ** 2 for x in v) / (k - 1)) if k > 1 else 0
        out[tag] = dict(R=round(eq, 2), R2=round(sum(r - 2 * c for _, r, _, _, c in l), 2), dd=round(dd, 2), n=len(l),
                        t=round(mu / sd * math.sqrt(k), 3) if sd > 0 else 0.0, day={str(a): round(b, 3) for a, b in day.items()},
                        tr=[[t0, t1, sd_, round(r - c, 3)] for t0, r, t1, sd_, c in l])
    return out


if __name__ == "__main__":
    if sys.argv[1] == "alive": alive(sys.argv[2])
    else: print(json.dumps(intake(sys.argv[2]) if sys.argv[1] == "intake" else parse(sys.argv[2])))
