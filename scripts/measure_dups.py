#!/usr/bin/env python3
"""Doublons de strategies dans les tops F55. Usage : python scripts/measure_dups.py > results/measure_dups.log"""
import csv, json, os, random, collections
from evolve_gen_72 import canon, canon_tag, tag_of, rand_gene, parse_tag

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
rows = [r for r in csv.DictReader(open(os.path.join(RES, "tops_f55_by_symbol.csv"))) if int(r["n"]) > 0]
stats = lambda r: tuple(r[k] for k in ("n", "rtot", "p25", "minrdd", "t", "mfe", "mae"))

# 1. validation : meme forme canonique => memes stats MT5
grp = collections.defaultdict(list)
for r in rows: grp[(r["sym"], canon_tag(r["tag"]))].append(r)
multi = [g for g in grp.values() if len(g) > 1]
bad = [g for g in multi if len({stats(r) for r in g}) > 1]
print("groupes canoniques >1 tag : %d (%d tags) ; stats differentes : %d" % (len(multi), sum(map(len, multi)), len(bad)))
for g in bad:
    for r in g: print("   DIFF", r["sym"], r["tag"], stats(r))

# 2. tops CSV et top20
print("tops CSV avec trades : %d tags, %d canoniques, %d jeux de stats distincts" % (
    len(rows), len(grp), len({(r["sym"],) + stats(r) for r in rows})))
top = json.load(open(os.path.join(RES, "top20_72.json")))
csvt = collections.defaultdict(set)
for r in rows: csvt[r["sym"]].add(canon_tag(r["tag"]))
for s, l in top.items():
    tri = {(g["look"], g["look2"], g["rev"]) for g in map(parse_tag, l)}
    ct = {canon_tag(t) for t in l}
    print("%-15s top20: %2d canoniques, %2d triplets ; communs avec top10 CSV (3 cellules): %d" % (s, len(ct), len(tri), len(ct & csvt[s])))

# 3. part de tirages sans effet, a triplet/exits/session donnes
random.seed(1)
N = 200000
G = [rand_gene() for _ in range(N)]
print("genes aleatoires dont thr est neutre : %.1f%% ; thr2 neutre : %.1f%%" % (
    100 * sum(g["look"] > 3 and g["rev"] > 3 for g in G) / N, 100 * sum(g["look2"] > 3 for g in G) / N))
