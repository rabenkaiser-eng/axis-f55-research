import json, math, collections, re, os, sys

PATH = sys.argv[1] if len(sys.argv) > 1 else '/root/mt5/scores.jsonl'
SYMS = sys.argv[2].split(',') if len(sys.argv) > 2 else None

def wfit(o):
    cap = o.get('capture', 0.0) or 0.0
    _capb = 0.5 + 0.5 * min(1.0, cap / 0.05)
    _tw = 1.0
    if 't' in o:
        tv = o.get('t') or 0.0
        _tw = 1.0 if tv >= 2.0 else (0.6 if tv >= 1.0 else 0.3)
        mf = o.get('mfe') or 0.0; ma = o.get('mae') or 0.0
        if ma > 0 and mf > 0 and mf < ma: _tw *= 0.5
    return o['fitness'] * _capb * _tw

TAGRE = re.compile(r'^F(\d+)_L(\d+)_l(\d+)_.*?_S(\d+)_D(\d+)_.*?_O([\d.]+)_X(\d+)_P([\d.]+)_Q([\d.]+)_TR(\d+)_H(\d+)')
def parse_sl_hold(tag):
    m = TAGRE.match(tag)
    if not m: return None
    try: return (int(m.group(4)), round(float(m.group(8)) * 2), int(m.group(11)), int(m.group(3)), float(m.group(6)), int(m.group(7)))
    except Exception: return None

best = {}
for line in open(PATH, errors='ignore'):
    try: o = json.loads(line)
    except Exception: continue
    t = o.get('tag')
    if not t or 'fitness' not in o: continue
    if t.startswith('F31_'): continue
    if o.get('cells', 0) < 1: continue
    if o.get('n', 0) < 100: continue
    if 'minrdd' not in o: continue
    k = (o.get('sym'), t)
    if k not in best or o['fitness'] > best[k]['fitness']: best[k] = o

bysym = collections.defaultdict(list)
for (s, t), o in best.items():
    bysym[s].append((wfit(o), t, o.get('cells', 0), o.get('p25', 0), o.get('pos', 0), o.get('n', 0), o.get('capture', 0.0)))
for s in bysym: bysym[s].sort(reverse=True)

# global (mixpar)
allrows = []
for s, L in bysym.items(): allrows += L
allrows.sort(reverse=True)
g80 = [r[1] for r in allrows if r[5] > 0][:80]

out = {}
syms = SYMS or sorted(bysym.keys())
for s in syms:
    ranked = bysym.get(s, [])
    if not ranked: continue
    alive = [r for r in ranked if r[5] > 0]
    pool = alive if len(alive) >= 8 else ranked
    NT = 600
    top = pool[:max(4, min(len(pool) // 4, NT))]
    pt = [t for (f, t, k, p25, pos, n, cap) in top[:max(2, min(len(top) // 2, NT // 2))]]
    bycap = sorted([r for r in pool if r[6] > 0], key=lambda r: -r[6])[:max(2, min(len(pt) // 2, 150))]
    for r in bycap:
        if r[1] not in pt: pt.append(r[1])
    # deep
    try:
        deep = {}
        for line in open("/root/mt5/tier_scores.jsonl"):
            try: o = json.loads(line)
            except Exception: continue
            if o.get("tier") != "deep": continue
            t = o.get("tag"); sc = o.get("score", 0) or 0
            if t and (t not in deep or sc > deep[t]): deep[t] = sc
        for t, rr in sorted(deep.items(), key=lambda kv: -kv[1])[:50]:
            if rr > 0 and t not in pt: pt.append(t)
    except Exception: pass
    for t in g80:
        if t not in pt: pt.append(t)
    try:
        for l in open("/root/mt5/python_seeds_%s.txt" % s):
            t = l.strip()
            if t and t not in pt: pt.append(t)
    except Exception: pass
    f55 = [t for t in pt if t.startswith('F55_')]
    if len(f55) >= 2: pt = f55
    # archive
    bins = {}
    for r in pool[:5000]:
        p = parse_sl_hold(r[1])
        if not p: continue
        if p not in bins: bins[p] = r[1]
    for t in bins.values():
        if t not in pt and t.startswith('F55_'): pt.append(t)
    # weights
    sc = {r[1]: r[0] for r in ranked}
    w = []
    for i, t in enumerate(pt):
        sv = sc.get(t)
        w.append(1e-4 if sv is None else max(1e-4, float(sv)) / (1.0 + 0.02 * i))
    tot = sum(w) or 1.0
    pw = [x / tot for x in w]
    rank = {r[1]: i for i, r in enumerate(ranked)}
    m150 = m2000 = mrest = 0.0
    unknown = 0.0
    for p, t in zip(pw, pt):
        rk = rank.get(t)
        if rk is None: unknown += p
        elif rk < 150: m150 += p
        elif rk < 2000: m2000 += p
        else: mrest += p
    # families in top 100
    fam = collections.Counter(t.split('_')[0] for (f, t, *_ ) in ranked[:100])
    out[s] = dict(ranked=len(ranked), alive=len(alive), pool=len(pool), top_n=len(top), parents=len(pt),
                  m150=round(100*m150,1), m2000=round(100*m2000,1), mrest=round(100*mrest,1), munk=round(100*unknown,1),
                  fam_n=len(fam), fam_top=round(100*max(fam.values())/max(1,sum(fam.values())),1),
                  fam_top_name=fam.most_common(1)[0][0] if fam else '',
                  top_fam_detail=dict(fam))
print(json.dumps(out, ensure_ascii=False))
