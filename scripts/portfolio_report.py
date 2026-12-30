#!/usr/bin/env python3
"""Rapport portefeuille prop consolide : book, resilience annuelle, distribution, regles."""
import json, os, sys, collections, datetime as dt, statistics as st, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel as F

RES = F.RES


def load_states():
    out = []
    for pod in ("72", "p2"):
        d = json.load(open(F.path(pod)))
        for c in d["cands"].values():
            if c["stage"] in ("DEMO", "DEMO_PROV", "VEILLE"):
                out.append((pod, c))
    return out


def tradestats(tr):
    r = [x[3] for x in tr]; n = len(r)
    if not n: return None
    mu = sum(r) / n; sd = (sum((q - mu) ** 2 for q in r) / max(1, n - 1)) ** 0.5
    eq = pk = dd = 0.0
    for q in r: eq += q; pk = max(pk, eq); dd = max(dd, pk - eq)
    ls = cs = 0
    for q in r: cs = cs + 1 if q < 0 else 0; ls = max(ls, cs)
    rs = sorted(r, reverse=True)
    return dict(n=n, mean=mu, t=mu / sd * n ** 0.5 if sd > 0 else 0, win=sum(q > 0 for q in r) / n,
                R=sum(r), dd=dd, rdd=sum(r) / dd if dd > 0 else 0, streak=ls,
                top5=sum(rs[:max(1, n // 20)]) / max(1e-9, sum(rs)), worst=min(r),
                tail=sum(1 for q in r if q < -2))


def main():
    cs = load_states()
    pb = json.load(open(os.path.join(RES, "prop_book.json")))
    by = json.load(open(os.path.join(RES, "book_years.json"))) if os.path.exists(os.path.join(RES, "book_years.json")) else {}
    L = ["# PORTEFEUILLE PROP — AXIS F55", time.strftime("%Y-%m-%d %H:%M"), ""]

    # 1. book
    for nm, j in (("Book demontre (DEMO + DEMO_PROV)", pb.get("prouve")), ("Book elargi (DEMO + VEILLE)", pb.get("elargi"))):
        L += ["## " + nm, ""]
        if not j: L += ["aucun book viable"]; continue
        L += ["| | |", "|---|---|", "| strategies | %d |" % len(j["strats"]),
              "| risque/trade | %.2f %% |" % j["risk"],
              "| P(+8 %% en 250 j) | %.0f %% |" % (100 * j["p_pass"]),
              "| P(casse) | %.1f %% |" % (100 * j["p_breach"]), ""]
        L += ["- %s `%s` (%s)" % (s["sym"], s["tag"], s["stage"]) for s in j["strats"]] + [""]

    # 2. resilience par annee (MT5)
    L += ["## Resilience annee par annee (MT5, R net)", ""]
    for sym in sorted(set(k.split("|")[1] for k in by)):
        rows = sorted((k, x) for k, x in by.items() if "|" + sym + "|" in k)
        L += ["### " + sym, "", "| an | " + " | ".join(k.split("|")[2] for k, _ in rows) + " |",
              "|---" * (len(rows) + 1) + "|"]
        for tag in list(rows[0][1].keys())[:2]:
            L.append("| R (n, t) | " + " | ".join(
                "%.1f (%d, t%.2f)" % (x[tag]["R"], x[tag]["n"], x[tag]["t"] or 0) if tag in x else "-"
                for _, x in rows) + " |")
        L.append("")
    # 3. distribution
    L += ["## Distribution des trades (fenetres OOS 2018 + 2021-22)", "",
          "| sym | stage | n | meanR | t | win% | R | DD | R/DD | serie | top5% | pire | < -2R |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    allr = []
    for pod, c in sorted(cs, key=lambda x: x[1]["sym"]):
        tr = c.get("tr") or []
        if not tr: continue
        s = tradestats(tr); allr += [x[3] for x in tr]
        L.append("| %s | %s | %d | %.3f | %.1f | %.0f | %.1f | %.1f | %.1f | %d | %.0f%% | %.2f | %d |" % (
            c["sym"], c["stage"], s["n"], s["mean"], s["t"], 100 * s["win"], s["R"], s["dd"], s["rdd"],
            s["streak"], 100 * s["top5"], s["worst"], s["tail"]))
    s = tradestats([(0, 0, 0, x) for x in allr])
    L += ["", "**POOL** : n=%d, mean=%.3f R, t=%.1f, win=%.0f%%, R=%.0f, DD=%.1f R, R/DD=%.1f, pire trade %.2f R, < -2R : %d" % (
        s["n"], s["mean"], s["t"], 100 * s["win"], s["R"], s["dd"], s["rdd"], s["worst"], s["tail"]), ""]
    # 4. regles
    pr = json.load(open(os.path.join(RES, "prop_rules.json")))
    L += ["## Regles de gestion (prop)", "",
          "- objectif %.1f %%, perte jour %.1f %%, DD %.1f %% (%s), %d trades/jour max" % (
              pr["target_pct"], pr["daily_loss_pct"], pr["max_dd_pct"], "suiveur" if pr.get("trailing") else "fixe", pr["max_trades_day"]),
          "- **cap de perte par trade : %.2f R** (le pire trade observe est -10.1 R)" % pr.get("loss_cap_R", 0),
          "- **hedging : interdit** (aucune position opposee sur un meme symbole)",
          "- **spread** : cout = spread Upcomers de l'heure x 1.40 ; refuser si le spread live depasse",
          "- gain moyen reduit de %.0f %% dans la simu (prudence)" % (100 * pr.get("edge_kept", 0.5)), ""]
    out = os.path.join(RES, "PORTFOLIO_PROP.md")
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("ecrit", out, len(L), "lignes")


if __name__ == "__main__":
    main()
