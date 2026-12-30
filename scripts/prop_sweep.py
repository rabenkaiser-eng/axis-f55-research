#!/usr/bin/env python3
"""Balayage du cap de perte par trade (loss_cap_R) sur le book prop."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prop

RES = prop.RES


def run(stages, cap, over=None):
    r = json.load(open(os.path.join(RES, "prop_rules.json")))
    r["loss_cap_R"] = cap
    R = dict(prop.RULES, **r)
    if over: R.update(over)
    cs = prop.strategies(stages)
    L, j = prop.section("x", cs, R)
    return j, (len(L))


def main():
    for stages in (("DEMO", "DEMO_PROV"), ("DEMO", "DEMO_PROV", "VEILLE")):
        print("== stages", stages)
        for cap in (0, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0):
            try:
                j, _ = run(stages, cap)
            except Exception as e:
                print("  cap %-4s ERREUR %s" % (cap, str(e)[-120:])); continue
            if not j: print("  cap %-4s aucun book viable" % cap); continue
            print("  cap %-4s  strats %d  risk %.2f%%  P(pass) %.0f%%  P(cas) %.1f%%  %s" % (
                cap, len(j["strats"]), 100 * j["risk"], 100 * j["p_pass"], 100 * j["p_breach"],
                " ".join(s["sym"] for s in j["strats"])))


if __name__ == "__main__":
    main()
