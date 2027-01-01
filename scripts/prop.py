#!/usr/bin/env python3
"""Book sous contraintes prop, a partir des strategies sorties du funnel.
Regles dans results/prop_rules.json (cree au premier lancement, a adapter a ta prop).
Trades utilises : 2012-2017 (si tout le book a cet historique), 2018 et 2021-2022. Jamais les periodes de fitness.
  python scripts/prop.py            -> results/prop_report.md
"""
import datetime as dt, json, math, os, random

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
RULES = dict(target_pct=8.0, daily_loss_pct=3.0, max_dd_pct=5.0, trailing=True, max_trades_day=3, max_strats=18,
             edge_kept=1.0, max_risk_pct=0.35, max_breach=0.05, horizon_days=250, sims=2000, loss_cap_R=0.0)
WINDOWS = [("2018-03-01", "2019-01-01"), ("2021-01-01", "2023-01-01")]
GRID = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.75, 1.0]


def rules():
    p = os.path.join(RES, "prop_rules.json")
    if not os.path.exists(p): json.dump(RULES, open(p, "w"), indent=1)
    return dict(RULES, **json.load(open(p)))

def strategies(stages):
    out = []
    for pod in ("72", "p2"):
        p = os.path.join(RES, "funnel_state_%s.json" % pod)
        if os.path.exists(p): out += [c for c in json.load(open(p))["cands"].values() if c["stage"] in stages and c.get("tr")]
    return sorted(out, key=lambda c: -((c["res"].get("C") or c["res"].get("B") or {}).get("t", 0.0)))

def days(cs=()):
    out = []; st = [c.get("start") for c in cs]
    old = [("%d-03-01" % max(st), "2018-01-01")] if st and all(st) else []
    for a, b in old + WINDOWS:
        d, e = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
        while d < e:
            if d.weekday() < 5: out.append((d - dt.date(1970, 1, 1)).days)
            d += dt.timedelta(1)
    return out

def merge(cs, R):
    """trades du book : premier arrive premier servi, pas de positions opposees sur un symbole, max N par jour."""
    tr = sorted((t0, t1, s, r, i) for i, c in enumerate(cs) for t0, t1, s, r in c["tr"])
    keep = []; live = {}; cnt = {}
    for t0, t1, s, r, i in tr:
        d = t0 // 86400; sym = cs[i]["sym"]
        op = [x for x in live.get(sym, []) if x[0] > t0]; live[sym] = op
        if cnt.get(d, 0) >= R["max_trades_day"] or any(x[1] != s for x in op): continue
        if R.get("loss_cap_R"): r = max(r, -R["loss_cap_R"])
        op.append((t1, s)); cnt[d] = cnt.get(d, 0) + 1; keep.append((d, r))
    return keep

def series(cs, R):
    """par jour ouvre : (R net avec edge reduit, somme des pertes du jour)."""
    D = days(cs); ds = set(D); k = [x for x in merge(cs, R) if x[0] in ds]
    if not k: return []
    cut = (1 - R["edge_kept"]) * max(0.0, sum(r for _, r in k) / len(k))     # on retire une partie du gain moyen
    net, bad = {}, {}
    for d, r in k: net[d] = net.get(d, 0) + r - cut; bad[d] = bad.get(d, 0) + min(0.0, r - cut)
    return [(net.get(d, 0.0), bad.get(d, 0.0)) for d in D]

def simulate(s, risk, R, seed=7):
    """bootstrap par blocs de 10 jours. La perte du jour compte les perdants avant les gagnants (prudent)."""
    rs = random.Random(seed); ok = br = 0; T = []; L = len(s)
    for _ in range(R["sims"]):
        eq = pk = 0.0; q = 0; res = None
        while q < R["horizon_days"] and res is None:
            a = rs.randrange(L)
            for z in range(10):
                n, b = s[(a + z) % L]; q += 1
                if -b * risk >= R["daily_loss_pct"] or (pk if R["trailing"] else 0.0) - (eq + b * risk) >= R["max_dd_pct"]: res = "ko"; break
                eq += n * risk; pk = max(pk, eq)
                if eq >= R["target_pct"]: res = "ok"; T.append(q); break
        ok += res == "ok"; br += res == "ko"
    return ok / R["sims"], br / R["sims"], (sorted(T)[len(T) // 2] if T else None)

def best(s, R):
    """risque par trade qui maximise P(reussite) avec P(casse) sous la limite."""
    b = None
    for g in GRID:
        if g > R["max_risk_pct"]: break
        p, k, t = simulate(s, g, R)
        if k > R["max_breach"]: break
        if b is None or p > b[1] + 1e-9 or (abs(p - b[1]) <= 1e-9 and g > b[0]): b = (g, p, k, t)
    return b

def build(cs, R):
    book, cur = [], None
    for c in cs:
        if len(book) >= R["max_strats"]: break
        s = series(book + [c], R); x = best(s, R) if s else None
        if x and (cur is None or (x[1] >= cur[1] - 0.005 and x[2] <= R["max_breach"])): book.append(c); cur = x
    return book, cur

def section(title, cs, R):
    L = ["## " + title, ""]
    if not cs: return L + ["Aucune strategie pour l'instant.", ""], None
    book, x = build(cs, R)
    if not book: return L + ["%d strategies, mais aucun book ne tient sous %.0f %% de risque de casse." % (len(cs), 100 * R["max_breach"]), ""], None
    s = series(book, R); g, p, k, t = x
    mon = [sum(a for a, _ in s[i:i + 21]) * g for i in range(0, len(s) - 20, 21)]
    L += ["| | |", "|---|---|", "| strategies retenues | %d sur %d |" % (len(book), len(cs)), "| risque par trade | %.2f %% |" % g,
          "| P(objectif +%.0f %% en %d jours) | %.0f %% |" % (R["target_pct"], R["horizon_days"], 100 * p), "| P(casse) | %.1f %% |" % (100 * k),
          "| duree mediane si reussite | %s jours ouvres |" % t, "| rendement moyen | %.2f %% par mois |" % (sum(mon) / len(mon)),
          "| mois positifs | %.0f %% |" % (100 * sum(m > 0 for m in mon) / len(mon)), "| pire mois | %.2f %% |" % min(mon), ""]
    L += ["", "| risque/trade | P(+8 %) | P(casse) | med j | %/mo |", "|---|---|---|---|---|"]
    for g in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35):
        if g > R["max_risk_pct"]: break
        pg, kg, tg = simulate(s, g, R)
        mg = [sum(a for a, _ in s[i:i + 21]) * g for i in range(0, len(s) - 20, 21)]
        L += ["| %.2f %% | %.0f %% | %.1f %% | %s | %.2f %% |" % (g, 100 * pg, 100 * kg, tg, sum(mg) / len(mg))]
    L += [""]
    L += ["- %s `%s`" % (c["sym"], c["tag"]) for c in book] + [""]
    return L, dict(risk=g, p_pass=p, p_breach=k, strats=[dict(sym=c["sym"], tag=c["tag"], stage=c["stage"]) for c in book])

def main():
    R = rules()
    a, ja = section("Book prouve (DEMO)", strategies(("DEMO", "DEMO_PROV")), R)
    b, jb = section("Book elargi (DEMO + VEILLE), demo seulement", strategies(("DEMO", "DEMO_PROV", "VEILLE")), R)
    L = ["# Book prop", "", "Regles : objectif %.1f %%, perte jour %.1f %%, DD %.1f %% (%s), %d trades/jour max. Aucun haircut (edge_kept=%.0f%%). Pertes latentes non simulees." % (
        R["target_pct"], R["daily_loss_pct"], R["max_dd_pct"], "suiveur" if R["trailing"] else "fixe", R["max_trades_day"], 100 * R["edge_kept"]), ""] + a + b
    open(os.path.join(RES, "prop_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump(dict(prouve=ja, elargi=jb), open(os.path.join(RES, "prop_book.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__": main()
