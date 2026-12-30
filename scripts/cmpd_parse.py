#!/usr/bin/env python3
import glob, os, re, json, statistics, collections, sys

UPCOST = {}
try: UPCOST = json.load(open("upcomers_costs.json"))
except Exception: pass
SPREAD_PX = {
 "EURUSD": 0.00004, "GBPUSD": 0.00006, "USDCAD": 0.00008, "USDCHF": 0.00008,
 "AUDUSD": 0.00006, "NZDUSD": 0.00009, "USDJPY": 0.008, "EURJPY": 0.012,
 "GBPJPY": 0.018, "EURGBP": 0.00006, "EURCHF": 0.00008, "GBPCHF": 0.00012,
 "AUDJPY": 0.010, "CADJPY": 0.012, "NZDJPY": 0.013, "CHFJPY": 0.015,
 "AUSIDXAUD": 0.71, "DEUIDXEUR": 1.5, "GBRIDXGBP": 0.78,
 "USA30IDXUSD": 3.4, "USA500IDXUSD": 0.42, "USSC2000IDXUSD": 0.21,
 "XAUUSD": 0.30, "XAGUSD": 0.03,
 "USATECHIDXUSD": 0.8, "FRAIDXEUR": 0.6, "LIGHTCMDUSD": 0.03, "COPPERCMDUSD": 0.002,
}
HMULT = {0:1.3,1:1.3,2:1.3,3:1.3,4:1.3,5:1.3,6:1.3,20:1.3,21:4.5,22:2.0,23:1.4}
TAG = re.compile(r"_P([\d.]+)_Q([\d.]+)")
import datetime

def parse(dirs):
    # returns {(tag,sym): {cell: [rtot, dd, n]}}
    out = collections.defaultdict(dict)
    for d in dirs:
        for f in glob.glob(os.path.join(d, "*.txt")):
            tag = sym = cell = None
            rs = []
            for line in open(f, errors="ignore"):
                if line[:1] == "#":
                    if line.startswith("###RUN "):
                        p = line.split()
                        if len(p) >= 6:
                            tag = p[1]; sf = p[3]
                            sym = sf[5:] if sf.startswith("AXBM5") else sf
                            cell = p[4][:4] if "." in p[4] else p[4]
                    continue
                if not line.startswith("V5TRADE "): continue
                p = line.split()
                if len(p) < 9: continue
                tg = p[1]
                m = TAG.search(tg); sl = float(m.group(1)) if m else 1.5
                atr_pips = float(p[6]) or 3.0
                try: h = datetime.datetime.utcfromtimestamp(int(p[7][1:])).hour
                except Exception: h = 12
                atr_px = atr_pips * 0.0001
                sh = UPCOST.get(sym, {}).get(str(h))
                if sh: cost = float(sh)*1.40/max(1e-6, sl*atr_px)
                else: cost = SPREAD_PX.get(sym, 0.00008)*HMULT.get(h,1.0)*1.40/max(1e-6, sl*atr_px)
                rs.append(float(p[4]) - cost)
            if tag is None or cell is None: continue
            eq = pk = dd = 0.0
            for r in rs:
                eq += r; pk = max(pk, eq); dd = max(dd, pk-eq)
            out[(tag, sym)][cell] = [eq, dd, len(rs)]
    return out

def score(parsed):
    rows = []
    for (tag, sym), cl in parsed.items():
        rdds=[]; ns=[]; rtot=0.0
        for cell, v in cl.items():
            r, dd, n = v
            rtot += r; ns.append(n)
            rdds.append(r/dd if (n >= 10 and dd > 0) else 0.0)
        med = statistics.median(rdds)
        pos = sum(1 for x in rdds if x > 0)/len(rdds)
        n = sum(ns)
        freq = 1.0 if n <= 600 else min(1.0, (600.0/n)**0.5)
        base = med*(0.5+0.5*pos)*min(1.0, n/300.0)
        fit = base*freq
        if rtot <= 0 or n < 150: fit = 0.0
        else:
            mn = min(rdds); bal = (0.5+0.5*min(1.0, mn/med)) if med > 0 else 0.0
            fit *= bal
        rows.append(dict(tag=tag, sym=sym, rdds=rdds, med=med, min=min(rdds), pos=pos,
                         n=n, rtot=rtot, fit=fit, cells=len(rdds)))
    rows.sort(key=lambda x: -x['fit'])
    return rows

if __name__ == "__main__":
    dirs = sys.argv[1:] or ["cmpd_c0","cmpd_c1","cmpd_c2"]
    dirs = [d for d in dirs if os.path.isdir(d)]
    print("dirs:", dirs)
    p = parse(dirs)
    rows = score(p)
    for x in rows[:20]:
        print("fit %6.2f | med %5.2f min %5.2f | cells %s | n %4d R %6.1f | %s %s" % (
            x['fit'], x['med'], x['min'], ["%.2f"%r for r in x['rdds']], x['n'], x['rtot'], x['sym'], x['tag'][:55]))
