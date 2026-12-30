#!/usr/bin/env python3
"""Test du book annee par annee (MT5, pod) : R, n, t par (symbole, annee).
  python scripts/book_test.py 72|p2
Ecrit results/book_years.json (fusion des pods) + results/book_years.md
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

RES = F.RES
WINDOWS = [("%d.01.01" % y, "%d.01.01" % (y + 1)) for y in range(2018, 2026)]
WINDOWS.append(("2026.01.01", "2026.09.30"))


def book(pod):
    st = json.load(open(F.path(pod)))
    return [(c["sym"], c["tag"], c["stage"]) for c in st["cands"].values()
            if c["stage"] in ("DEMO", "DEMO_PROV", "VEILLE")]


def main(pod):
    F.INST.setdefault(pod, ("i1503", ".wpi33", "97"))
    r = F.PodRunner(pod)
    out = json.load(open(os.path.join(RES, "book_years.json"))) if os.path.exists(os.path.join(RES, "book_years.json")) else {}
    cs = book(pod)
    bysym = {}
    for sym, tag, stage in cs: bysym.setdefault(sym, []).append((tag, stage))
    for sym, tags in bysym.items():
        print("== %s : %d tags" % (sym, len(tags)), flush=True)
        per = r.run(sym, [t for t, _ in tags] + ([F.CONTROL] if len(tags) < 2 else []), WINDOWS)
        for k, (d1, d2) in enumerate(WINDOWS):
            y = d1[:4]
            d = per.get(k) or {}
            for tag, stage in tags:
                x = d.get(tag)
                if not x: continue
                key = "%s|%s|%s" % (pod, sym, y)
                out.setdefault(key, {})[tag] = dict(R=x["R"], n=x["n"], t=None, stage=stage, sym=sym, year=y)
                # t : recalcul depuis day
                day = x.get("day") or {}
                v = list(day.values())
                if len(v) > 1:
                    mu = sum(v) / len(v); sd = (sum((q - mu) ** 2 for q in v) / (len(v) - 1)) ** 0.5
                    out[key][tag]["t"] = round(mu / sd * len(v) ** 0.5, 2) if sd > 0 else 0.0
        json.dump(out, open(os.path.join(RES, "book_years.json"), "w"), indent=1)
        print("  saved", len(out), flush=True)
    # markdown
    L = ["# Book annee par annee (MT5)", ""]
    for sym in sorted(bysym):
        L += ["## " + sym, "", "| tag | stage | " + " | ".join(w[0][:4] for w in WINDOWS) + " |", "|---" * (len(WINDOWS) + 2) + "|"]
        for tag, stage in bysym[sym]:
            row = []
            for d1, d2 in WINDOWS:
                y = d1[:4]
                e = out.get("%s|%s|%s" % (pod, sym, y), {}).get(tag)
                row.append("%.1f (%d, t%.2f)" % (e["R"], e["n"], e["t"] or 0) if e else "-")
            L.append("| `%s` | %s | %s |" % (tag[:40], stage, " | ".join(row)))
        L.append("")
    open(os.path.join(RES, "book_years_%s.md" % pod), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "p2")
