#!/usr/bin/env python3
"""idxw3_scan — etat des dimensions JAMAIS explorees sur indices (lecture seule).

Sources : results/funnel_state_72.json, funnel_state_p2.json (candidats indices des 2 pods),
results/idx_*.json, script/sweep *.py. Aucun run, aucun fichier existant modifie.
Sortie : tableaux texte sur stdout (utilise par notes/idxw3_family_variations.md).
"""
import json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(HERE), "results")
sys.path.insert(0, HERE)
from evolve_gen_72 import parse_tag

IDX = {"USA500IDXUSD", "USATECHIDXUSD", "USSC2000IDXUSD", "DEUIDXEUR", "GBRIDXGBP",
       "FRAIDXEUR", "XAUUSD", "ESPIDXEUR", "EUSIDXEUR", "CHEIDXCHF", "JPNIDXJPY",
       "HKGIDXHKD", "USA30IDXUSD", "AUSIDXAUD", "ITAIDXEUR"}


def load_idx():
    out = []
    for pod in ("72", "p2"):
        for f in ("funnel_state_%s.json" % pod,):
            p = os.path.join(RES, f)
            if not os.path.exists(p):
                continue
            d = json.load(open(p))
            for k, v in d.get("cands", {}).items():
                sym, tag = k.split("|", 1)
                if sym not in IDX:
                    continue
                g = parse_tag(tag)
                if not g:
                    continue
                g["sym"] = sym; g["pod"] = pod; g["stage"] = v.get("stage")
                g["tag"] = tag; g["res"] = v.get("res") or {}
                out.append(g)
    return out


def stat(rows, name):
    """rows: list of parsed cand dicts that have res.A."""
    A = [g["res"]["A"] for g in rows if "A" in g["res"]]
    B = [g["res"]["B"] for g in rows if "B" in g["res"]]
    def agg(xs, key):
        return (sum(x.get(key, 0) or 0 for x in xs) / len(xs)) if xs else 0.0
    bok = [x for x in B if (x.get("R", 0) or 0) > 0 and (x.get("t", 0) or 0) >= 0.5]
    aok = [x for x in A if (x.get("R", 0) or 0) > 0]
    return dict(name=name, n=len(rows), nA=len(A), nB=len(B),
                meanA_R=agg(A, "R"), meanA_t=agg(A, "t"), meanA_n=agg(A, "n"),
                aok=(len(aok) / len(A) if A else 0.0),
                meanB_R=agg(B, "R"), meanB_t=agg(B, "t"),
                bok=(len(bok) / len(B) if B else 0.0), nbok=len(bok),
                sumB_R=sum(x.get("R", 0) or 0 for x in B))


def main():
    G = load_idx()
    print("total index cands (funnel_state 72+p2) : %d" % len(G))
    print("stage:", dict(collections.Counter(g["stage"] for g in G)))
    print("fam  :", dict(collections.Counter(g["fam"] for g in G)))

    # ---- couverture brute des dimensions
    print("\n=== couverture des dimensions (candidats indices) ===")
    for f in ("trend", "volf", "sess", "dirn", "hold", "atrp", "off", "sl", "tp"):
        c = collections.Counter(g[f] for g in G)
        print(" %-5s %s" % (f, dict(sorted(c.items()))))
    print(" trail==0 : %d / %d   trail!=0 : %d" % (
        sum(1 for g in G if g["trail"] == 0), len(G), sum(1 for g in G if g["trail"] != 0)))
    print(" rev 54..63 :", dict(sorted(collections.Counter(g["rev"] for g in G if 54 <= g["rev"] <= 63).items())))
    print(" look2 0..3 : %d   ; look2 in {0,1,2,3,64,65} : %d" % (
        sum(1 for g in G if g["look2"] <= 3), sum(1 for g in G if g["look2"] in (0, 1, 2, 3, 64, 65))))
    miss = [i for i in range(72) if i not in set(g["look2"] for g in G)]
    print(" look2 jamais vu :", miss)
    missr = [i for i in range(72) if i not in set(g["rev"] for g in G)]
    print(" rev jamais vu :", missr)
    missl = [i for i in range(72) if i not in set(g["look"] for g in G)]
    print(" look jamais vu :", missl)

    # ---- A/B par dimension
    def by(keyfn, label, keep=None, order=None):
        buckets = collections.defaultdict(list)
        for g in G:
            if keep and not keep(g):
                continue
            buckets[str(keyfn(g))].append(g)
        rows = [stat(v, k) for k, v in buckets.items()]
        if order:
            rows.sort(key=lambda r: order(r))
        print("\n--- %s ---" % label)
        print(" %-16s %4s %4s %4s %8s %6s %5s %4s %8s %6s %5s" % (
            "val", "n", "nA", "nB", "meanA_R", "A_t", "Aok%", "nbok", "meanB_R", "B_t", "Bok%"))
        for r in rows:
            print(" %-16s %4d %4d %4d %8.2f %6.2f %5.0f %4d %8.2f %6.2f %5.0f" % (
                r["name"], r["n"], r["nA"], r["nB"], r["meanA_R"], r["meanA_t"],
                100 * r["aok"], r["nbok"], r["meanB_R"], r["meanB_t"], 100 * r["bok"]))
        return rows

    by(lambda g: g["fam"], "fam", order=lambda r: -int(r["name"]))
    by(lambda g: g["trend"], "trend (InpTrend)")
    by(lambda g: g["volf"], "volf")
    by(lambda g: g["sess"], "sess", order=lambda r: -int(r["name"]))
    by(lambda g: g["dirn"], "dirn")
    by(lambda g: g["hold"], "hold")
    by(lambda g: g["sl"], "sl", order=lambda r: float(r["name"]))
    by(lambda g: g["tp"], "tp", order=lambda r: float(r["name"]))
    by(lambda g: ("0" if g["trail"] == 0 else ("1-47" if g["trail"] < 1000 else "%dxxx" % (g["trail"] // 1000 * 1000))), "trail (groupes)")
    by(lambda g: ("rev=0" if g["rev"] == 0 else ("rev 1..53" if g["rev"] < 54 else "rev 54..63")), "rev (groupes)")
    by(lambda g: ("look2 0..3" if g["look2"] <= 3 else "look2>=4"), "look2 (groupes)")
    by(lambda g: g["look"], "look (top par n)", order=lambda r: -int(r["name"]))
    by(lambda g: g["look"], "look", order=lambda r: int(r["name"]))

    # ---- croisements cibles
    print("\n=== croisements ===")
    combos = [
        ("dir=1 & rev>=54", lambda g: g["dirn"] == 1 and g["rev"] >= 54),
        ("dir=1 & rev>=54 & look2<=3", lambda g: g["dirn"] == 1 and g["rev"] >= 54 and g["look2"] <= 3),
        ("dir=1 & rev>=54 & look in 10/14/20", lambda g: g["dirn"] == 1 and g["rev"] >= 54 and g["look"] in (10, 14, 20)),
        ("dir=1 & trend=1", lambda g: g["dirn"] == 1 and g["trend"] == 1),
        ("dir=2 & look=26", lambda g: g["dirn"] == 2 and g["look"] == 26),
        ("fam=57", lambda g: g["fam"] == 57),
        ("volf=1", lambda g: g["volf"] == 1),
        ("sess=16", lambda g: g["sess"] == 16),
        ("trail=0", lambda g: g["trail"] == 0),
        ("trail!=0", lambda g: g["trail"] != 0),
        ("hold=96", lambda g: g["hold"] == 96),
        ("atrp=21", lambda g: g["atrp"] == 21),
        ("sl>=2.5", lambda g: g["sl"] >= 2.5),
        ("A OK (A.R>0)", lambda g: g["res"].get("A", {}).get("R", -1) > 0),
        ("B evalues", lambda g: "B" in g["res"]),
        ("B OK (R>0,t>=0.5)", lambda g: g["res"].get("B", {}).get("R", -1) > 0 and g["res"].get("B", {}).get("t", -1) >= 0.5),
    ]
    for lab, fn in combos:
        sub = [g for g in G if fn(g)]
        if not sub:
            print(" %-36s n=0" % lab); continue
        s = stat(sub, lab)
        print(" %-36s n=%3d nA=%3d meanA_R=%7.2f A_t=%5.2f | nB=%3d Bok=%2d meanB_R=%7.2f B_t=%5.2f" % (
            lab, s["n"], s["nA"], s["meanA_R"], s["meanA_t"], s["nB"], s["nbok"], s["meanB_R"], s["meanB_t"]))

    # ---- liste des survivants B (R>0) : profil
    bok = [g for g in G if g["res"].get("B", {}).get("R", -1) > 0 and g["res"].get("B", {}).get("t", -1) >= 0.5]
    print("\n=== les %d candidats indices B-OK (B.R>0 et B.t>=0.5) ===" % len(bok))
    for g in sorted(bok, key=lambda x: -x["res"]["B"]["R"]):
        b = g["res"]["B"]; a = g["res"].get("A", {})
        print(" %-13s %-4s stage=%-8s L%-2d l%-2d X%-2d T%-3d t%-3d R%d V%d S%-2d D%d A%d P%.2f Q%.2f TR%-4d H%-3d | A R=%7.1f n=%4d t=%5.2f | B R=%7.1f n=%4d t=%5.2f" % (
            g["sym"], g["fam"], g["stage"], g["look"], g["look2"], g["rev"], g["thr"], g["thr2"],
            g["trend"], g["volf"], g["sess"], g["dirn"], g["atrp"], g["sl"], g["tp"], g["trail"], g["hold"],
            a.get("R", 0), a.get("n", 0), a.get("t", 0), b.get("R", 0), b.get("n", 0), b.get("t", 0)))


if __name__ == "__main__":
    main()
