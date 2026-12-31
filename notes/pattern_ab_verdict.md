# Verdict A/B patterns directionnels M5 — pattern_ab.py

Date : 2026-12-31 18:56 → 19:10. `scripts/pattern_ab.py`, résumé dans `results/pattern_ab.json`.

## Question posée

Le cadre F55 gagnant (`L3_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X0_P2.50_Q8.00_TR0_H144`,
c.-à-d. look2=3 M30 volLo + X0 ATR-exp M5 + dir=2 short) perd-il son signe en rendant le
trigger M5 **directionnel** ? Test : swap de `X` (InpRev) vers les patterns {17,19,23,25,33,35,43,55,57,59,61},
`InpDir=2` calé sur le côté short de chaque pattern. Période pleine **2019.01.01–2026.09.30**.

## Résultat — RÉFUTÉ

| sym | base(X0) | meilleur pattern | n(base) |
|---|---|---|---|
| USATECHIDXUSD | −325.2 | stochZ59 −22.8 | 3651 |
| USA500IDXUSD | −321.6 | stochZ59 −34.5 | — |
| FRAIDXEUR | −321.6 | stochZ59 −133.0 | 2568 |
| GBRIDXGBP | −148.0 | stochZ59 −104.0 | 2768 |
| ITAIDXEUR | −372.4 | stochZ59 −183.0 | 1689 |

- **Tous négatifs**, 5/5 symboles, base ET tous les patterns.
- Les patterns directionnels **réduisent les fills** (n ↓ 2–8×) mais **ne retournent jamais le signe**.
- `stochZ59` est le "moins pire" partout (filtre le plus restrictif), mais reste négatif.

## Le vrai signal (plus important que le pattern)

**Le cadre "gagnant" lui-même (`base X0`) perd sur les 5 symboles faibles en période pleine.**
Or `gene_stats.md` le ranke sur `res.A.R / res.A.dd`, où `res.A` = **2019-2021 (sélection)**.
→ Le cadre est un gagnant **in-sample** (2019-2021) qui ne tient pas **out-of-sample**
(2019-2026). Le book DEMO réel est d'ailleurs FX (USDCHF, GBPJPY, NZDUSD, NZDJPY, USDJPY, GBPUSD),
pas les indices faibles-C.

**Conséquence** : ne plus chercher à "réparer" les indices faibles-C (USATECH, USA500, FRAIDXEUR,
GBRIDXGBP, ITAIDXEUR) avec le cadre gagnant. Priorité : valider le cadre sur les symboles FX du book
DEMO, ou accepter que les indices ne font pas partie du book.

## Suite lancée

`scripts/thr2_sweep.py` (thr2 ∈ {25,40,50,70} sur bottom-5 p2 : ESPIDXEUR, EUSIDXEUR, CHEIDXCHF,
JPNIDXJPY, BRENTCMDUSD) — teste le levier #2 de gene_stats.md, pas encore couvert par pattern_ab.
