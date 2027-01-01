#!/usr/bin/env python3
"""Consolidation finale des candidats indices : collecte de tous les tags proposes par les
workers (M1..M5, W1/W3/W4/W6/W7/W8/W10, V) + verification parse/canon/SPACE/ids template."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evolve_gen_72 as EG

RES = "C:/EAFarm/repo_agent/results"
TPL = "C:/EAFarm/MT5/IMPLAB/MQL5/Experts/eepeek/AXIS_V5_OPT_TEMPLATE.mq5"

src = open(TPL).read()
IDS = set(int(x) for x in re.findall(r"id==(\d+)", src))
for a, b in re.findall(r"id>=(\d+) && id<=(\d+)", src):
    IDS.update(range(int(a), int(b) + 1))

WORKERS = ["m1", "m2", "m3", "m4", "m5", "w1", "w4", "w6", "w7", "w8", "w10", "v"]


def w3_tags():
    """Batchs W3-B (F57/F55, 24) et W3-C (volf/sess/thr2, 24) — pas de fichier wlist."""
    out = []
    t = open("C:/EAFarm/repo_agent/notes/idxw3_family_variations.md").read()
    for line in t.splitlines():
        m = re.match(r"(F5[567]_[A-Za-z0-9_.]+)\s*$", line.strip())
        if m:
            out.append(m.group(1))
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x); res.append(x)
    return res


def check(tag):
    g = EG.parse_tag(tag)
    if g is None:
        return g, "PARSE_FAIL", [], None
    canon_ok = EG.tag_of(EG.canon(g)) == tag
    probs = []
    for k in ("look", "look2", "rev"):
        v = g[k]
        if v < 0 or v > 150:
            probs.append("%s=%d hors SPACE" % (k, v))
        elif v not in IDS:
            probs.append("%s=%d ABSENT template" % (k, v))
    if not (0 <= g["sess"] <= 18):
        probs.append("sess=%d hors SPACE" % g["sess"])
    if not (0 <= g["volf"] <= 3):
        probs.append("volf=%d hors SPACE" % g["volf"])
    if g["fam"] not in (55, 56, 57, 58, 59, 60):
        probs.append("fam=%d inconnue" % g["fam"])
    st = "OK" if (canon_ok and not probs) else ("NON_CANON" if not canon_ok else "ID_ABSENT")
    return g, st, probs, canon_ok


def main():
    rows = []
    for w in WORKERS:
        p = os.path.join(RES, "idx_wlist_%s.json" % w)
        if not os.path.exists(p):
            print("MISSING", p); continue
        for t in json.load(open(p)):
            rows.append((w.upper(), t, None))
    for t in w3_tags():
        fam = int(t[1:3])
        lab = "W3B" if fam in (55, 57) else "W3"
        rows.append((("W3B" if fam in (55, 57) and "_V" not in t else "W3C"), t, None))
    out, bad = [], []
    seen = {}
    for w, t, _ in rows:
        g, st, probs, cok = check(t)
        rec = dict(worker=w, tag=t, status=st, probs=probs)
        if g:
            rec["fam"] = g["fam"]; rec["look"] = g["look"]; rec["look2"] = g["look2"]
            rec["rev"] = g["rev"]; rec["sess"] = g["sess"]; rec["dir"] = g["dirn"]
            rec["volf"] = g["volf"]; rec["trend"] = g["trend"]; rec["hold"] = g["hold"]
            rec["sl"] = g["sl"]; rec["tp"] = g["tp"]; rec["trail"] = g["trail"]
        out.append(rec)
        if st != "OK":
            bad.append(rec)
        seen.setdefault(t, []).append(w)
    dups = {t: v for t, v in seen.items() if len(v) > 1}
    print("total tags:", len(out), " uniques:", len(seen), " doublons:", len(dups))
    print("PROBLEMES:", len(bad))
    for r in bad:
        print("  ", r["status"], r["worker"], r["tag"], r["probs"])
    if dups:
        for t, v in dups.items():
            print("  DUP", t, v)
    json.dump(out, open(os.path.join(RES, "idxm6_all_tags.json"), "w"), indent=1)
    byid = {t: v for t, v in seen.items() if len(v) > 1}
    json.dump(byid, open(os.path.join(RES, "idxm6_dups.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
