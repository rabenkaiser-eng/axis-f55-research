import json, collections, sys, re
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
best = {}
for line in open('/root/mt5/scores.jsonl', errors='ignore'):
    try: o = json.loads(line)
    except Exception: continue
    t = o.get('tag')
    if not t or 'fitness' not in o: continue
    if t.startswith('F31_'): continue
    if o.get('cells', 0) < 1 or o.get('n', 0) < 100 or 'minrdd' not in o: continue
    k = (o.get('sym'), t)
    if k not in best or o['fitness'] > best[k]['fitness']: best[k] = o
by = collections.defaultdict(list)
for (s, t), o in best.items(): by[s].append((wfit(o), t))
out = {}
for s in sys.argv[1].split(','):
    L = sorted(by.get(s, []), reverse=True)
    out[s] = [t for f, t in L[:20]]
print(json.dumps(out))
