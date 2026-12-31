#!/usr/bin/env python3
"""f55_ctl_sweep — controle F55 des 24 tags exacts testes en F57 (f57_sweep).

Meme liste de tags que f57_sweep (18 genomes DEMO/DEMO_PROV + 6 cadres), mais fam=55
(look H4) -> comparaison directe F57 (H1) vs F55 (H4) sur la meme periode 2019-2026,
memes 6 FX, meme run. Sans ce controle les R F57 ne sont pas interpretables.
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F
from evolve_gen_72 import canon, parse_tag, tag_of
import f57_sweep as Z

RES = F.RES
LOCK = "C:/EAFarm/funnel_p2.lock"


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
    for t, lab in Z.build().items():
        g = canon(parse_tag(t))
        g55 = dict(g, fam=55)
        tags[tag_of(canon(g55))] = "ctl_" + lab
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
        pj = os.path.join(RES, "f55_ctl_sweep.json")
        try:
            prev = json.load(open(pj)) if os.path.exists(pj) else {}
        except Exception:
            prev = {}
        out = {}
        for sym in Z.SYMS:
            if sym in prev and prev[sym]:
                print("== %s (resume, skip)" % sym, flush=True)
                out[sym] = prev[sym]
                continue
            try:
                d = {}; n = None; long_panne = 0
                for att in range(4):
                    per = r.run(sym, lst, [(d1, d2)], tdir="f55ctl")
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
