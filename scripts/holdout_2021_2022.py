#!/usr/bin/env python3
"""Holdout F55 sur 2021-01-01 -> 2023-01-01 : seule periode hors des 3 cellules de fitness.

1) python scripts/holdout_2021_2022.py freeze          -> results/holdout_candidates.json (liste figee)
2) python scripts/holdout_2021_2022.py run 72          -> pod 72 (attendre la fin de measure_corr : meme instance i1503)
   python scripts/holdout_2021_2022.py run p2 INST WPI DISP
3) python scripts/holdout_2021_2022.py report

Couts : _parse_files de score_v2.py (memes couts que la fitness). N'ecrit ni scores.jsonl ni scores_v2.jsonl.
"""
import csv, json, math, os, re, subprocess, sys
from evolve_gen_72 import canon, parse_tag

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CAND = os.path.join(ROOT, "results", "holdout_candidates.json")
D1, D2 = "2021.01.01", "2023.01.01"
PODS = ("72", "p2")     # acces par variables d'environnement : POD_HOST, POD_KEY, PORT_72, PORT_P2
IMPLAB = "C:/EAFarm/MT5/IMPLAB"
EXP = IMPLAB + "/MQL5/Experts/eepeek/"
SYMS72 = "USA500IDXUSD USATECHIDXUSD EURJPY USA30IDXUSD GBPUSD USDJPY XAUUSD DEUIDXEUR GBRIDXGBP FRAIDXEUR USSC2000IDXUSD".split()


def freeze():
    """meilleur genome de chaque triplet H4xM30xM5, 3 max par symbole, fitness > 0."""
    if os.path.exists(CAND): sys.exit("deja fige : " + CAND)
    out, seen = {}, {}
    for r in csv.DictReader(open(os.path.join(ROOT, "results", "tops_f55_by_symbol.csv"))):
        if float(r["fitness"]) <= 0: continue
        g = parse_tag(r["tag"])
        if not g or g["fam"] != 55: continue
        g = canon(g); s = r["sym"]; k = (g["look"], g["look2"], g["rev"])
        if k in seen.setdefault(s, set()) or len(out.get(s, [])) >= 3: continue
        seen[s].add(k); out.setdefault(s, []).append(r["tag"])
    json.dump(out, open(CAND, "w"), indent=1)
    print("%d candidats, %d symboles" % (sum(map(len, out.values())), len(out)))


def run(pod, inst="i1503", wpi=".wpi33", disp="97"):
    try: HOST, KEY, port = "root@" + os.environ["POD_HOST"], os.path.expanduser(os.environ["POD_KEY"]), os.environ["PORT_" + pod.upper()]
    except KeyError as e: sys.exit("variable d'environnement manquante : %s" % e)
    ssh = ["ssh", "-i", KEY, "-p", port, "-o", "StrictHostKeyChecking=no", HOST]
    def sh(c, t=1800):
        r = subprocess.run(ssh + [c], capture_output=True, text=True, timeout=t)
        if r.returncode: raise RuntimeError(r.stderr[-400:])
        return r.stdout
    # opt_pod2.sh peut ecrire un opt_pod_*.done que la factory compterait comme un de ses 3 chunks
    if sh("pgrep -f '[s]tagger_run' || true").strip(): sys.exit("manche en cours sur le pod : mettre la boucle en pause d'abord")
    cand = {s: t for s, t in json.load(open(CAND)).items() if (s in SYMS72) == (pod == "72")}
    tpl = open(EXP + "AXIS_V5_OPT_TEMPLATE.mq5", encoding="utf-8", errors="ignore").read()
    i = tpl.index("string GENES[]={"); j = tpl.index("};", i)
    mq5 = EXP + "AXIS_V5_HOLDOUT.mq5"; ex5 = mq5[:-4] + ".ex5"
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]      # relance de symboles en panne
    dst = os.path.join(ROOT, "results", "holdout_%s.json" % pod)
    res = json.load(open(dst)) if only else {}
    if only: cand = {s: t for s, t in cand.items() if s in only}
    filler = next(t for l in json.load(open(CAND)).values() if len(l) > 1 for t in l)
    for sym, tags in cand.items():
        genes = tags if len(tags) > 1 else tags + [filler]   # plage 0..0 = pas une optimisation MT5 ; resultat du filler ignore
        open(mq5, "w", encoding="utf-8").write(tpl[:i] + "string GENES[]={" + ",".join('"%s"' % t for t in genes) + "}" + tpl[j+1:])
        if os.path.exists(ex5): os.remove(ex5)
        subprocess.run(["cmd", "/c", (IMPLAB + "/MetaEditor64.exe").replace("/", "\\") + " /compile:" + mq5.replace("/", "\\") + " /log"], capture_output=True, timeout=180)
        if not os.path.exists(ex5): raise RuntimeError("compile fail " + sym)
        subprocess.run(["scp", "-q", "-i", KEY, "-P", port, "-o", "StrictHostKeyChecking=no", ex5,
                        "%s:/root/mt5/inst/%s/MQL5/Experts/eepeek/AXIS_V5_OPT.ex5" % (HOST, inst)], check=True)
        sh("rm -rf /root/mt5/traces_holdout && mkdir -p /root/mt5/traces_holdout")
        sh("TDIR=holdout bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -1" % (sym, D1, D2, len(genes) - 1, inst, wpi, disp))
        o = sh("cd /root/mt5 && python3 -c \"import score_v2 as s,glob,json; "
               "print(json.dumps({k[0]:v for k,v in s._parse_files(glob.glob('traces_holdout/*.txt')).items()}))\"")
        got = json.loads(o.strip().splitlines()[-1])
        # [R net, maxDD, n, mfe, mae, t] ; None = aucune trace (panne ou zero trade, a distinguer a la main)
        res[sym] = {t: got.get(t) for t in tags}
        print(sym, res[sym], flush=True)
        json.dump(res, open(dst, "w"), indent=1)


def report():
    tot = n = pos = k = miss = 0
    sym_R, sym_sd = {}, {}
    for pod in PODS:
        p = os.path.join(ROOT, "results", "holdout_%s.json" % pod)
        if not os.path.exists(p): print("INCOMPLET, manque :", p); continue
        for sym, d in json.load(open(p)).items():
            for tag, v in d.items():
                if not v or v[2] < 2: miss += 1; print("%-15s SANS DONNEE %s" % (sym, tag)); continue
                R, dd, m, t = v[0], v[1], v[2], v[5]
                print("%-15s R=%+7.1f n=%4d R/DD=%+5.2f t=%+5.2f %s" % (sym, R, m, R / dd if dd else 0, t, tag))
                tot += R; n += m; pos += R > 0; k += 1
                sym_R[sym] = sym_R.get(sym, 0) + R
                sym_sd[sym] = sym_sd.get(sym, 0) + (abs(R / t) if abs(t) >= 0.05 else 1.25 * math.sqrt(m))   # ecarts-types additionnes = correlation 1 dans le symbole
    if not k: return
    print("\nPAR SYMBOLE")
    for s in sorted(sym_R, key=sym_R.get, reverse=True): print("%-15s R=%+7.1f t=%+5.2f" % (s, sym_R[s], sym_R[s] / sym_sd[s]))
    t = tot / math.sqrt(sum(x * x for x in sym_sd.values()))
    print("\nPOOL : %d strategies (%d sans donnee), %d positives ; symboles positifs %d/%d ; R=%+.1f n=%d meanR=%+.4f"
          % (k, miss, pos, sum(x > 0 for x in sym_R.values()), len(sym_R), tot, n, tot / n))
    print("t prudent = %.2f (correlation 1 dans un symbole, 0 entre symboles) -> critere R>0 et t>=2 : %s" % (t, "OUI" if tot > 0 and t >= 2 else "NON"))


if __name__ == "__main__":
    a = sys.argv[1:] or ["help"]
    if a[0] == "freeze": freeze()
    elif a[0] == "run" and (a[1:] == ["72"] or (len(a) == 5 and a[1] in PODS)): run(*a[1:])
    elif a[0] == "report": report()
    else: print(__doc__)
