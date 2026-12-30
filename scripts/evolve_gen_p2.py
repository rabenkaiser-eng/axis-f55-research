"""evolve_gen.py — selection, mutation, crossover + paliers wide / semi / deep.

Paliers :
  wide : 50 genomes x 2 cellules   (exploration large)
  semi : 20 genomes (top fitness) x 5 cellules   (elimine le bruit a 2 cellules)
  deep :  4 genomes (top semi)     x 10 cellules (validation finale)

Hasard : 50% mutation / 15% crossover / 35% explorateurs aleatoires,
         mutations 1-3 genes avec 30% de sauts larges.
"""
import json, random, sys, os, collections, ast, re

SCORES  = "/root/mt5/scores.jsonl"
GENOMES = "/root/mt5/genomes.json"

GOOD_INST = ["i%02d" % i for i in range(950)]

WIDE_CELLS = [("AXBM5EURUSD", "2019.01.01", "2021.01.01")]          # 1 cellule, 2 ans

SEMI_CELLS = WIDE_CELLS + [
    ("AXBM5EURUSD", "2018.01.01", "2020.01.01"),
    ("AXBM5EURUSD", "2020.01.01", "2021.01.01"),
    ("AXBM5EURUSD", "2021.01.01", "2023.01.01"),
    ("AXBM5EURUSD", "2022.01.01", "2024.01.01"),
    ("AXBM5EURUSD", "2024.01.01", "2025.06.01")]                       # 6 cellules EURUSD

PAIR_CELLS = SEMI_CELLS + [
    ("AXBM5USDCAD", "2019.01.01", "2021.01.01"),
    ("AXBM5GBPUSD", "2019.01.01", "2021.01.01")]                       # 8 cellules, +2 paires

DEEP_CELLS = PAIR_CELLS + [
    ("AXBM5USDCHF", "2019.01.01", "2021.01.01"),
    ("AXBM5AUDUSD", "2021.01.01", "2023.01.01")]                       # 10 cellules

TIER_MIN_K = {"wide": 1, "semi": 1, "pair": 6, "deep": 8}

SPACE = dict(
    fam=[55]*400,  # NOFAM (sans F13)  # REWEIGHT_PYSCREEN,
    look=[7,10,14,14,14,20,20,25,30,35,40,55],
    look2=[5,7,7,10,14,14,20],
    thr=[25,25,25,30,30,35,35,30,25,20,22,12,15,10,40,45],
    thr2=[60,65,70,85,75,80,60,65],
    trend=[0,0,0,0,1], volf=[0,0,0,1,1], sess=[0,0,0,1,1,2,3],
    dirn=[0,0,0,1,2], atrp=[21,21,21,14],
    off=[0.5,0.5,0.5,0.5,0.25,0.25,0.0], rev=[0,0,0,0,1],
    sl=[1.5,2.0,2.0,2.5,2.5,3.0,3.0,3.5,4.0],
    tp=[8.0,8.0,8.0,5.0,5.0,3.0,1.5],
    trail=[0]*40 + [0] + list(range(1, 48)) + [1000 + k*100 + a*10 + q for k in range(1, 17) for a in range(6) for q in range(8)],
    hold=[96,96,96,96,288,144,64,48],
)

# --- F54 V150 (H4 atrHi x M30 atrHi/volHi x gachette M5) ---
SPACE54 = dict(
    fam=[54],
    look=[0,1,2,3,4,5],                 # 0=rsi 1=fvgAny 2=fvgMid 3=atrHi 4=choch 5=emaUp/Dn
    look2=[7,10,14,20],
    thr=[10,11,12,13,14,15,16,18,20],   # H4 atr ratio = 1 + thr/100
    thr2=[15,18,20,22,25,30,40,45,50],  # M30 (atrHi ou volHi) = 1 + thr2/100
    trend=[0,0,0,2],                    # 0=atrHi M30, 2=volHi M30
    volf=[0], sess=[0,0,1,2,3],
    dirn=[1,2], atrp=[14],
    off=[0.25,0.5,0.75,1.0], rev=[0],
    sl=[1.0,1.5,2.0,2.5,3.0], tp=[4.0,5.0,8.0,10.0],
    trail=[0]*30 + list(range(1, 48)) + [1000 + k*100 + a*10 + q for k in range(1, 17) for a in range(6) for q in range(8)],
    hold=[48,96,144,288],
)

SPACE55 = dict(
    fam=[55],
    look=list(range(0,64)),        # H4 cond id
    look2=list(range(0,64)),       # M30 cond id
    rev=list(range(0,64)),         # M5 cond id
    thr=[10,15,20,25,30,40,50], thr2=[10,15,20,25,30,40,50],
    trend=[0], volf=[0], sess=[0,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15], atrp=[14],
    off=[0.25,0.5,1.0], dirn=[1,2],
    sl=[1.0,1.5,2.0,2.5,3.0], tp=[4.0,5.0,8.0,10.0],
    trail=[0]*20 + [0] + [t for t in range(1,48) if t not in (24,25,26)] + [1000 + k*100 + a*10 + q for k in range(1,17) if k not in (4,8) for a in range(6) for q in range(8)],
    hold=[48,96,144,288],
)

SPACE56 = dict(
    fam=[56],
    look=[0,1,2,3,4,5], look2=[10], thr=[25], thr2=[25],
    trend=[0,1,2,3,4,5], volf=[0], sess=[0,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15],
    atrp=[14], off=[0.25,0.5,1.0], dirn=[1,2], rev=[0,0,0,1],
    sl=[1.0,1.5,2.0,2.5,3.0], tp=[2.0,3.0,4.0,5.0,8.0],
    trail=[0]*10 + [0] + list(range(1,48)) + [1000 + k*100 + a*10 + q for k in range(1,17) for a in range(6) for q in range(8)],
    hold=[12,24,48,96,144],
)
KEYS = list(SPACE)
_CORE = ["look","thr","atrp","off","sl","tp","trail","hold","rev"]
ACTIVE_FAM = {
    31: ["look","thr","atrp","sl","tp","trail","hold","rev"],
    13: ["look","thr","off","sl","tp","trail","hold","rev"],
    38: _CORE, 42: _CORE, 51: _CORE, 48: _CORE, 3: _CORE, 53: _CORE,
    22: _CORE, 15: _CORE, 29: _CORE,
    54: ["look","look2","thr","thr2","trend","sess","dirn","off","sl","tp","trail","hold"],
}


def load_state():
    try:
        return json.load(open(GENOMES))
    except Exception:
        return {}


def parse_tag(tag):
    m = re.match(r"F(\d+)_L(\d+)_l(\d+)_T(\d+)_t(\d+)_R(\d+)_V(\d+)_S(\d+)_D(\d+)_A(\d+)_O([\d.]+)_X(\d+)_P([\d.]+)_Q([\d.]+)(?:_TR(\d+))?(?:_H(\d+))?$", tag)
    if not m:
        return None
    v = m.groups()
    return dict(fam=int(v[0]), look=int(v[1]), look2=int(v[2]), thr=int(v[3]), thr2=int(v[4]),
                trend=int(v[5]), volf=int(v[6]), sess=int(v[7]), dirn=int(v[8]),
                atrp=int(v[9]), off=float(v[10]), rev=int(v[11]), sl=float(v[12]), tp=float(v[13]),
                trail=int(v[14]) if v[14] is not None else 0,
                hold=int(v[15]) if len(v)>15 and v[15] is not None else 96)


def to_spec(g):
    return ("InpFam=%d;InpLook=%d;InpLook2=%d;InpThr=%d;InpThr2=%d;InpTrend=%d;InpVolF=%d;"
            "InpSess=%d;InpSLMult=%.2f;InpTPMult=%.2f;InpDir=%d;InpAtrPer=%d;InpOffset=%.2f;InpRev=%d;InpTrail=%d;InpHold=%d"
            % (g["fam"], g["look"], g["look2"], g["thr"], g["thr2"], g["trend"], g["volf"],
               g["sess"], g["sl"], g["tp"], g["dirn"], g["atrp"], g["off"], g["rev"], g.get("trail", 0), g.get("hold", 96)))


def tag_of(g):
    return ("F%d_L%d_l%d_T%.0f_t%.0f_R%d_V%d_S%d_D%d_A%d_O%.2f_X%d_P%.2f_Q%.2f_TR%d_H%d"
            % (g["fam"], g["look"], g["look2"], g["thr"], g["thr2"], g["trend"], g["volf"],
               g["sess"], g["dirn"], g["atrp"], g["off"], g["rev"], g["sl"], g["tp"], g.get("trail", 0), g.get("hold", 96)))


def canon(g):
    """Forme canonique F55 : neutralise les genes sans effet dans AXIS_V5_OPT_TEMPLATE.mq5.
    - off  : jamais lu par gCond() (parametre passe mais inutilise)
    - thr  : lu seulement si cond H4 (look) ou M5 (rev) est dans 0..3 ; thr2 : idem cond M30 (look2)
    - dirn : F55 met lng=sht=true, donc 0 (both) prend toujours long = 1 (sauf filtre trend=1)
    - conditions 52 et 53 : code identique a 50 et 51
    - trail 1000+k*100+a*10+q : q sans effet pour k = 4,5,6,7,9,11,14
    """
    if g.get("fam") != 55:
        return g
    c = dict(g)
    c["off"] = 0.5
    if c["dirn"] == 0 and c["trend"] != 1: c["dirn"] = 1
    t = c.get("trail", 0)
    _ema_look = 24 <= t <= 26 or (t >= 1000 and (t - 1000) // 100 in (4, 8))   # hMA1 = EMA(look)
    for k in ("look", "look2", "rev"):
        if c[k] in (52, 53) and not (k == "look" and _ema_look): c[k] -= 2
    if c["look"] > 3 and c["rev"] > 3: c["thr"] = 25
    if c["look2"] > 3: c["thr2"] = 25
    if t >= 1000 and (t - 1000) // 100 in (4, 5, 6, 7, 9, 11, 14):
        c["trail"] = t - t % 10
    return c


def canon_tag(tag):
    g = parse_tag(tag)
    return tag_of(canon(g)) if g else tag


def rand_gene():
    f = random.choice(SPACE["fam"])
    if f == 54 or f == 55 or f == 56:
        sp = SPACE54 if f == 54 else (SPACE55 if f == 55 else SPACE56)
        g = {k: random.choice(SPACE[k]) for k in KEYS}
        for k in sp: g[k] = random.choice(sp[k])
        return g
    return {k: random.choice(SPACE[k]) for k in KEYS}


def mutate(g):
    c = dict(g)
    if c["fam"] in (54, 55, 56):
        sp = SPACE54 if c["fam"] == 54 else (SPACE55 if c["fam"] == 55 else SPACE56)
        keys = list(sp.keys())
    else:
        sp = SPACE
        keys = ACTIVE_FAM.get(c["fam"], KEYS)
        if random.random() < 0.25:          # 25% des enfants tradent les deux sens
            c["dirn"] = 0
    for _ in range(random.choice([1, 2, 2, 3, 4])):
        k = random.choice(keys)
        vals = sp[k]
        if random.random() < 0.30:      # saut large
            c[k] = random.choice(vals)
        else:
            i = vals.index(c[k]) if c[k] in vals else 0
            c[k] = vals[max(0, min(len(vals) - 1, i + random.choice([-1, 1])))]
    return c


def crossover(a, b):
    return {k: (a[k] if random.random() < 0.5 else b[k]) for k in KEYS}


def fitness(min_k=2, symf=None):
    """lit scores.jsonl ; garde le meilleur score par genome ; renvoie (f, tag, k, p25, pos, n)."""
    best = {}
    _path = SCORES
    if symf:
        _p2 = "/root/mt5/scores_%s.jsonl" % symf
        if os.path.exists(_p2): _path = _p2
    if not os.path.exists(_path):
        return []
    for line in open(_path):
        try:
            o = json.loads(line)
        except Exception:
            continue
        t = o.get("tag")
        if not t or "fitness" not in o:
            continue
        if t.startswith("F13_"):
            continue                      # NOFAM
        if o.get("cells", 0) < min_k:
            continue                      # on ne garde que les evaluees au niveau demande
        if symf and o.get("sym") != symf:
            continue
        if o.get("n", 0) < 100:
            continue                      # anti-degenerescence : pas de genomes a 14 trades
        if "minrdd" not in o:
            continue                      # BALANCE: seulement les rows du nouveau scoring (penalite asymetrie)
        if t not in best or o["fitness"] > best[t]["fitness"]:
            best[t] = o
    out = []
    for t, o in best.items():
        k = o.get("cells", 0)
        if k < min_k:
            continue
        _capb = 0.5 + 0.5 * min(1.0, (o.get("capture", 0.0) or 0.0) / 0.05)
        # TGATE : t-stat par trade + mfe>mae (qualite)
        _tw = 1.0
        if "t" in o:
            _tv = o.get("t") or 0.0
            _tw = 1.0 if _tv >= 2.0 else (0.6 if _tv >= 1.0 else 0.3)
            _mf = o.get("mfe") or 0.0
            _ma = o.get("mae") or 0.0
            if _ma > 0 and _mf > 0 and _mf < _ma:
                _tw *= 0.5
        out.append((o["fitness"] * _capb * _tw, t, k, o.get("p25", 0), o.get("pos", 0), o.get("n", 0), o.get("capture", 0.0)))
    out.sort(reverse=True)
    # CANON : un seul representant (le mieux classe) par strategie reelle
    _seen, _uniq = set(), []
    for r in out:
        k = canon_tag(r[1])
        if k in _seen: continue
        _seen.add(k); _uniq.append(r)
    return _uniq


def main():
    rnd = int(sys.argv[1])
    ngen = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    mode = sys.argv[3] if len(sys.argv) > 3 else "wide"
    genomes = load_state()

    spec_sym = mode[5:] if mode.startswith("wide_") else None
    min_k = TIER_MIN_K.get(mode, 3 if spec_sym else 1)   # par symbole : seulement les scores a 3 cellules
    ranked = fitness(min_k, spec_sym)
    # INTERDIT : unidirectionnel (D1 long-only / D2 short-only) -> on ne garde que D0 (both)
    # les parents doivent avoir TRADE : un genome sans trade n'apprend rien
    alive = [r for r in ranked if r[5] > 0]
    pool = alive if len(alive) >= 8 else ranked
    # selection ELITE (pool plafonne) : top fitness + top capture + top deep (portefeuille)
    NT = int(os.environ.get("N_PARENTS", "600"))
    top = pool[:max(4, min(len(pool) // 4, NT))]
    parent_tags = [t for (f, t, k, p25, pos, n, cap) in top[:max(2, min(len(top) // 2, NT // 2))]]
    bycap = sorted([r for r in pool if r[6] > 0], key=lambda r: -r[6])[:max(2, min(len(parent_tags) // 2, 150))]
    for r in bycap:
        if r[1] not in parent_tags: parent_tags.append(r[1])
    # deep elite : genomes valides en portefeuille (tier_scores deep, sinon deep_scores)
    try:
        deep = {}
        for line in open("/root/mt5/tier_scores.jsonl"):
            try: o = json.loads(line)
            except Exception: continue
            if o.get("tier") != "deep": continue
            t = o.get("tag"); sc = o.get("score", 0) or 0
            if t and (t not in deep or sc > deep[t]): deep[t] = sc
        if not deep:
            for line in open("/root/mt5/deep_scores.jsonl"):
                try: o = json.loads(line)
                except Exception: continue
                t = o.get("tag"); rr = o.get("port_rdd", 0) or 0
                if t and (t not in deep or rr > deep[t]): deep[t] = rr
        for t, rr in sorted(deep.items(), key=lambda kv: -kv[1])[:int(os.environ.get("N_DEEP", "50"))]:
            if rr > 0 and t not in parent_tags: parent_tags.append(t)
    except Exception:
        pass
    # MIXPAR: ajoute l'elite globale (autres marches) aux parents du per-symbol
    if spec_sym:
        try:
            _g = fitness(min_k, None)
            _gl = [r for r in _g if r[5] > 0][:80]
            for r in _gl:
                if r[1] not in parent_tags: parent_tags.append(r[1])
        except Exception:
            pass
    # PYSEEDS: genomes pre-scrines par le moteur Python (two-tier: Python explore, MT5 raffine)
    try:
        _ps = "/root/mt5/python_seeds_%s.txt" % (spec_sym or "ALL")
        if os.path.exists(_ps):
            _n0 = len(parent_tags)
            for _l in open(_ps):
                _t = _l.strip()
                if not _t: continue
                if parse_tag(_t) and _t not in parent_tags:
                    parent_tags.append(_t)
            print("PYSEEDS %s: +%d parents (%d -> %d)" % (os.path.basename(_ps), len(parent_tags)-_n0, _n0, len(parent_tags)), file=sys.stderr)
    except Exception as _e:
        print("PYSEEDS err %s" % _e, file=sys.stderr)
    dead = sum(1 for r in ranked if r[5] == 0)
    print("mode=%s history=%d vivants=%d morts=%d parents=%d" % (mode, len(ranked), len(alive), dead, len(parent_tags)), file=sys.stderr)
    # F54 ONLY : focus complet sur V150
    _f55p = [t for t in parent_tags if t.startswith("F55_")]
    if len(_f55p) >= 2:
        parent_tags = _f55p
        print("F55 ONLY parents=%d" % len(parent_tags), file=sys.stderr)
    # ARCHIVE (MAP-Elites light) : meilleur par (dirn, sess, sl, hold)
    try:
        _bins = {}
        for _r in pool[:5000]:
            _g = parse_tag(_r[1])
            if not _g: continue
            _k = (_g.get("dirn"), _g.get("sess"), round(float(_g.get("sl", 0)) * 2), _g.get("hold"))
            if _k not in _bins: _bins[_k] = _r[1]
        _add = [t for t in _bins.values() if t not in parent_tags and t.startswith("F55_")]
        if _add:
            parent_tags = parent_tags + _add
            print("ARCHIVE +%d bins" % len(_add), file=sys.stderr)
    except Exception:
        pass
    parents = [g for g in (parse_tag(t) for t in parent_tags) if g]
    # RANKWEIGHT : poids = fitness * decroissance par rang (les seeds sans score piquent bas)
    _sc = {}
    for _r in ranked:
        _sc[_r[1]] = _r[0]
    _w = []
    for _i, _t in enumerate(parent_tags):
        _sv = _sc.get(_t)
        if _sv is None:
            _w.append(1e-4)
        else:
            _w.append(max(1e-4, float(_sv)) / (1.0 + 0.02 * _i))
    _tot = sum(_w) or 1.0
    _pw = [x / _tot for x in _w]

    print("mode=%s history=%d parents=%d" % (mode, len(ranked), len(parents)), file=sys.stderr)

    genes = []
    known = set(canon_tag(r[1]) for r in ranked)               # tags deja evalues -> pas de doublons
    seen_t = set()
    if mode in ("semi", "deep") and parents:
        genes = parents[:ngen]                      # on re-teste les meilleurs, sans mutation
    elif rnd == 1 or not parents:
        genes = [rand_gene() for _ in range(ngen)]
    else:
        # ELITISME: re-teste les top parents inchanges (preserve le meilleur genome du plateau)
        elite_n = max(1, ngen // 100)
        genes = [dict(g) for g in parents[:elite_n]]
        seen_t = set(tag_of(canon(g)) for g in genes)
        tries = 0
        while len(genes) < ngen and tries < ngen * 30:
            tries += 1
            r = random.random()
            if r < 0.60:
                g = mutate(random.choices(parents, weights=_pw, k=1)[0])     # 60% mutation (exploitation, rank-weighted)
            elif r < 0.75 and len(parents) >= 2:
                g = crossover(*random.choices(parents, weights=_pw, k=2))  # 15% crossover (rank-weighted)
            else:
                g = rand_gene()                        # 25% explorateurs
            g = canon(g)
            t = tag_of(g)
            if t in seen_t or t in known:
                continue
            seen_t.add(t)
            genes.append(g)

    # PYEVAL: genomes issus du moteur Python -> evalues DIRECTEMENT par MT5
    try:
        _ev = "/root/mt5/python_eval_%s.txt" % (spec_sym or "ALL")
        if os.path.exists(_ev):
            # PYEVALSTRICT: un tag qui n a qu une eval partielle (cells < nb de cellules
            # de la manche, ex. prune cells=1) n est PAS considere comme deja evalue ->
            # il doit etre re-injecte pour obtenir son eval wide 2 cellules.
            _known_p = known
            if spec_sym:
                try:
                    _known_p = set(canon_tag(r[1]) for r in fitness(2, spec_sym))
                except Exception:
                    _known_p = known
            _inj = []
            for _l in open(_ev):
                _t = _l.strip()
                if not _t: continue
                _g = parse_tag(_t)
                if _g and tag_of(canon(_g)) not in _known_p:
                    _inj.append(_g)
            if _inj and genes:
                _k = min(len(_inj), max(1, ngen // 10), len(genes))
                # PYEVALSPREAD: repartir les injections sur TOUTE la plage d index
                # (avant: genes[0..k-1] -> chunk 0-3749 = i1500, qui ne rend rien).
                _n = len(genes)
                _pos = [int((_j + 0.5) * _n / _k) for _j in range(_k)]
                for _j, _p in enumerate(_pos):
                    if _p < _n:
                        genes[_p] = _inj[_j]
                print("PYEVAL %s: %d genomes injectes (sur %d) idx=%s" % (os.path.basename(_ev), _k, ngen, ",".join(str(x) for x in _pos)), file=sys.stderr)
    except Exception as _e:
        print("PYEVAL err %s" % _e, file=sys.stderr)

    try:
        _u = len(set(tag_of(g) for g in genes))
        _d = len(set((g.get("look"), g.get("look2"), g.get("rev")) for g in genes))
        print("DIVERSITY unique=%d/%d triples=%d" % (_u, len(genes), _d), file=sys.stderr)
    except Exception:
        pass
    if spec_sym:
        cells = [("AXBM5" + spec_sym, "2019.01.01", "2021.01.01"), ("AXBM5" + spec_sym, "2023.01.01", "2025.01.01"), ("AXBM5" + spec_sym, "2025.01.01", "2026.09.30")]
    else:
        cells = {"wide": WIDE_CELLS, "semi": SEMI_CELLS, "pair": PAIR_CELLS, "deep": DEEP_CELLS}[mode]
    idx = 0
    for g in genes:
        tag = "R%d_%05d" % (rnd, idx)
        genomes[tag] = g
        spec = to_spec(g)
        for (s, d1, d2) in cells:
            print("%s|AXIS_V5_PROBE|%s|%s|%s|%s" % (GOOD_INST[idx % len(GOOD_INST)], s, d1, d2, spec))
            idx += 1
    json.dump(genomes, open(GENOMES, "w"))


if __name__ == "__main__":
    main()
