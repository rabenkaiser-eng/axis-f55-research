"""score_v2.py — lit les V5TRADE de la sonde, score par cellule, mediane inter-cellules.

Cout : cost_R = (spread + slippage) / (SL * atr_pips)
Sortie : scores_v2.jsonl (une ligne par tag). argv[1] = sous-dossier de traces (optionnel).
Parsing multi-process (4 workers) ; les workers renvoient des stats compactes par (tag,cellule).
"""
import json, glob, re, collections, statistics, sys as _sys, datetime as _dt

_TDIR = _sys.argv[1] if len(_sys.argv) > 1 else ""
FILES = sorted(glob.glob("/root/mt5/traces" + (("_" + _TDIR) if _TDIR else "") + "/*.txt"))
TAG = re.compile(r"_P([\d.]+)_Q([\d.]+)")
SPREAD_PX = {
 "EURUSD": 0.00004, "GBPUSD": 0.00006, "USDCAD": 0.00008, "USDCHF": 0.00008,
 "AUDUSD": 0.00006, "NZDUSD": 0.00009, "USDJPY": 0.008, "EURJPY": 0.012,
 "GBPJPY": 0.018, "EURGBP": 0.00006, "EURCHF": 0.00008, "GBPCHF": 0.00012,
 "AUDJPY": 0.010, "CADJPY": 0.012, "NZDJPY": 0.013, "CHFJPY": 0.015,
 "AUSIDXAUD": 0.71, "DEUIDXEUR": 1.5, "GBRIDXGBP": 0.78,
 "USA30IDXUSD": 3.4, "USA500IDXUSD": 0.42, "USSC2000IDXUSD": 0.21,
 "XAUUSD": 0.30, "XAGUSD": 0.03,
 "USATECHIDXUSD": 0.8, "FRAIDXEUR": 0.6, "JPNIDXJPY": 7.0, "HKGIDXHKD": 5.0,
 "CHEIDXCHF": 3.0, "ESPIDXEUR": 2.5, "ITAIDXEUR": 4.0, "NLDIDXEUR": 0.5,
 "EUSIDXEUR": 0.8, "BRENTCMDUSD": 0.03, "LIGHTCMDUSD": 0.03, "COPPERCMDUSD": 0.002
}
SLIP = 0.15
# multiplicateur de spread par heure UTC (mesure ticks Dukascopy 2026-03-10: rollover 21h ~4.5x)
HMULT = {0:1.3,1:1.3,2:1.3,3:1.3,4:1.3,5:1.3,6:1.3,20:1.3,21:4.5,22:2.0,23:1.4}
# Upcomers 2026 spreads (prix) par symbole x heure -- si upcomers_costs.json present
UPCOST = {}
try:
    import json as _j0
    UPCOST = _j0.load(open("/root/mt5/upcomers_costs.json"))
except Exception:
    UPCOST = {}


def load_expected(path="/root/mt5/expected.txt"):
    exp = []
    try:
        for line in open(path):
            if "|" in line:
                t, c = line.strip().split("|", 1)
                exp.append((t, c))
    except Exception:
        pass
    return exp


def load_oracle(path="/root/mt5/oracle_cells.json"):
    try:
        return json.load(open(path))
    except Exception:
        return {}


def _parse_files(files):
    """retourne {(tag, cell): [rtot, dd, n]}"""
    out = {}
    slc = {}
    for f in files:
        tag = cell = None
        sym = None
        rs = []
        mfs = []; mas = []
        try:
            for line in open(f, errors="ignore"):
                if line[:1] == "#":
                    if line.startswith("###RUN "):
                        p = line.split()
                        if len(p) >= 6:
                            tag = p[1]
                            sf = p[3]
                            sym = sf[5:] if sf.startswith("AXBM5") else sf
                            cell = "%s_%s" % (sym, p[4][:4])
                    continue
                if not line.startswith("V5TRADE "):
                    continue
                p = line.split()
                if len(p) >= 8 and cell is not None:
                    tg = p[1]
                    if tag is None:
                        tag = tg
                    sl = slc.get(tg)
                    if sl is None:
                        m = TAG.search(tg)
                        sl = float(m.group(1)) if m else 1.5
                        slc[tg] = sl
                    atr_pips = float(p[6]) or 3.0
                    try: _h = _dt.datetime.utcfromtimestamp(int(p[7][1:])).hour
                    except Exception: _h = 12
                    atr_px = atr_pips * 0.0001
                    _sh = UPCOST.get(sym, {}).get(str(_h))
                    if _sh:
                        cost = float(_sh) * 1.40 / max(1e-6, sl * atr_px)
                    else:
                        cost = SPREAD_PX.get(sym, 0.00008) * HMULT.get(_h, 1.0) * 1.40 / max(1e-6, sl * atr_px)
                    rs.append(float(p[4]) - cost)
                    try:
                        mfs.append(float(p[8])); mas.append(float(p[9]))
                    except Exception: pass
        except Exception:
            continue
        if tag is None or cell is None:
            continue
        eq = pk = dd = 0.0
        for r in rs:
            eq += r; pk = max(pk, eq); dd = max(dd, pk - eq)
        _tt = 0.0
        if len(rs) > 1:
            _m = sum(rs) / len(rs)
            _v = sum((x - _m) ** 2 for x in rs) / (len(rs) - 1)
            if _v > 0:
                _tt = _m / ((_v ** 0.5) / (len(rs) ** 0.5))
        key = (tag, cell)
        if key not in out:
            out[key] = [eq, dd, len(rs), statistics.median(mfs) if mfs else 0.0, statistics.median(mas) if mas else 0.0, round(_tt, 3)]
    return out


def main():
    ORACLE = load_oracle()
    parsed = {}
    try:
        import multiprocessing as mp
        nw = min(4, max(1, len(FILES) // 500))
    except Exception:
        nw = 1
    if nw > 1:
        chunks = [FILES[i::nw] for i in range(nw)]
        with mp.Pool(nw) as pool:
            parts = pool.map(_parse_files, chunks)
        for part in parts:
            parsed.update(part)
    else:
        parsed = _parse_files(FILES)

    bytag = collections.defaultdict(dict)   # tag -> cell -> [rtot, dd, n]
    for (t, c) in load_expected():
        bytag[t][c] = [0.0, 0.0, 0]
    for (t, c), v in parsed.items():
        bytag[t][c] = v

    out = []
    _emp = {}
    for tag, cl in bytag.items():
        rdds, ns = [], []
        rtot = 0.0; ortot = 0.0
        for cell, v in cl.items():
            r_c, dd_c, n_c = v[0], v[1], v[2]
            rtot += r_c
            ortot += ORACLE.get(cell, 0) or 0
            if n_c < 10 or dd_c <= 0:
                rdds.append(0.0); ns.append(n_c); continue
            rdds.append(r_c / dd_c)
            ns.append(n_c)
        if not rdds:
            continue
        med = statistics.median(rdds)
        pos = sum(1 for x in rdds if x > 0) / len(rdds)
        n = sum(ns)
        freq_pen = 1.0
        if n > 600:
            freq_pen = min(1.0, (600.0 / n) ** 0.5)
        base = med * (0.5 + 0.5 * pos) * min(1.0, n / 300.0)
        fitness = base * freq_pen
        if rtot <= 0 or n < 150:
            fitness = 0.0
        else:
            _mn = min(rdds) if rdds else 0.0
            _bal = (0.5 + 0.5 * min(1.0, _mn / med)) if med > 0 else 0.0
            fitness = fitness * _bal
            # ROBUST (anti-overfit): sqrt(med*min)/med = sqrt(min/med)
            if med > 0:
                fitness = fitness * ((max(0.0, _mn) / med) ** 0.5)
        _sk = next(iter(cl.keys())) if cl else ""
        _sym = _sk.split("_")[0] if _sk else None
        out.append(dict(tag=tag, sym=_sym, cells=len(rdds), p25=med, pos=round(pos, 3),
                        n=n, fitness=round(fitness, 4), raw=round(base, 4),
                        freq=round(freq_pen, 3), rtot=round(rtot, 1),
                        minrdd=round(min(rdds), 4) if rdds else 0.0,
                        capture=round((rtot / ortot), 5) if ortot > 0 else 0.0,
                        mfe=round(statistics.median([v[3] for v in cl.values() if len(v) > 4]), 2) if any(len(v) > 4 for v in cl.values()) else 0.0,
                        mae=round(statistics.median([v[4] for v in cl.values() if len(v) > 4]), 2) if any(len(v) > 4 for v in cl.values()) else 0.0,
                        t=round(statistics.median([v[5] for v in cl.values() if len(v) > 5]), 2) if any(len(v) > 5 for v in cl.values()) else 0.0))
        if len(cl) == 1:
            _cn = next(iter(cl.keys()))
            if rtot > _emp.get(_cn, 0): _emp[_cn] = rtot

    try:
        _o = json.load(open("/root/mt5/oracle_cells.json"))
        _ch = False
        for _k, _v in _emp.items():
            if _v > (_o.get(_k, 0) or 0):
                _o[_k] = round(_v, 1); _ch = True
        if _ch: json.dump(_o, open("/root/mt5/oracle_cells.json", "w"))
    except Exception:
        pass
    out.sort(key=lambda x: -x["fitness"])
    with open("/root/mt5/scores_v2.jsonl", "w") as fh:
        for o in out:
            fh.write(json.dumps(o) + "\n")
    print("scores_v2: %d genomes, %d positifs" % (len(out), sum(1 for o in out if o["fitness"] > 0)))
    for o in out[:5]:
        print(o)


if __name__ == "__main__":
    main()
