#!/usr/bin/env python3
"""f57_sweep — famille F57 = F55 avec le slot H1 (look) au lieu de H4.

Thesis (PATTERNS_WORK2.md) : les meilleurs lift vers l'oracle forward good2R_H96 sont H1
(H1_fvgBigL 1.51/1.57, h1_vol_ratio@HI 1.54/1.38, H1_dispS 1.43, H1_dblBot 1.44) — or F55
n'a que H4 x M30 x M5. F57 met le 1er filtre sur H1 (memes 64 conditions).

Batch 24 tags = 18 genomes DEMO/DEMO_PROV existants passes en F57 (memes genes, look sur H1)
+ 6 variantes du cadre (look H1 in {3,6,11,22,40,42}, look2=3, X0).
Symboles = les 6 FX du book (USDCHF GBPJPY NZDUSD NZDJPY USDJPY GBPUSD) ; 2019.01.01-2026.09.30.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of

RES = F.RES
LOCK = "C:/EAFarm/funnel_p2.lock"
FRAME = "F55_L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144"
LOOKS = [3, 6, 11, 22, 40, 42]
SYMS = ("USDCHF", "GBPJPY", "NZDUSD", "NZDJPY", "USDJPY", "GBPUSD")


def acquire_lock(timeout=1800):
    for _ in range(timeout // 10):
        try:
            os.mkdir(LOCK)
            return True
        except FileExistsError:
            time.sleep(10)
    return False


def release_lock():
    try:
        os.rmdir(LOCK)
    except OSError:
        pass


def build():
    tags = {}
    for f in ("results/funnel_state_72.json", "results/funnel_state_p2.json"):
        c = json.load(open(os.path.join(RES, os.path.basename(f))))["cands"]
        for v in c.values():
            if v.get("stage") in ("DEMO", "DEMO_PROV"):
                g = canon(parse_tag(v["tag"]))
                j = dict(g, fam=57)
                try:
                    tags[tag_of(canon(j))] = "d_" + v["sym"] + "_L%d" % g["look"]
                except Exception:
                    pass
    g0 = canon(parse_tag(FRAME))
    for lk in LOOKS:
        g = canon(dict(g0, fam=57, look=lk))
        tags[tag_of(g)] = "fr57_L%d" % lk
    return tags


def main():
    os.environ["FUNNEL_PARALLEL"] = "1"
    if not acquire_lock():
        print("lock %s deja pris — abandon" % LOCK, flush=True)
        return
    try:
        d1, d2 = ("2019.01.01", "2026.09.30")
        tags = build()
        lst = list(tags)
        print("== %d tags" % len(lst), flush=True)
        r = F.PodRunner("p2")
        pj = os.path.join(RES, "f57_sweep.json")
        try:
            prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception:
            prev = {}
        out = {}
        for sym in SYMS:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True)
                out[sym] = prev[sym]
                continue
            try:
                d = {}; n = None; long_panne = 0
                for att in range(4):
                    per = r.run(sym, lst, [(d1, d2)], tdir="f57")
                    d = per.get(0) or {}
                    if d:
                        break
                    n = r.collected(F.INST["p2"][0])
                    if n is not None and n > 0:
                        print("   [%s] aucun trade (collector=%d) — retry inutile" % (sym, n), flush=True)
                        break
                    if n is None and att == 0:
                        print("   [%s] terminal mort (collector absent) — abandon" % sym, flush=True)
                        break
                    if n == 0:
                        long_panne += 1
                    if long_panne >= 2:
                        print("   [%s] terminal en panne confirmee — abandon" % sym, flush=True)
                        break
                    print("   [%s] parse vide (att %d/4) : %s" % (sym, att + 1,
                          "terminal en panne" if n == 0 else "collector muet"), flush=True)
                    time.sleep(20 + 20 * att)
                rows = sorted([(v["R"], v["n"], tags.get(t, "other"), v.get("dd", 0)) for t, v in d.items()], reverse=True)
                print("== %s" % sym, flush=True)
                for R, n, lab, dd in rows[:8]:
                    print("   %-14s R=%7.1f n=%5d dd=%5.1f" % (lab, R, n, dd), flush=True)
                out[sym] = [dict(lab=l, R=round(a, 1), n=n, dd=round(dd or 0, 2)) for a, n, l, dd in rows]
                json.dump(out, open(pj, "w"), indent=1)
            except Exception as e:
                print("ERREUR", sym, str(e)[-120:], flush=True)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
