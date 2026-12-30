# AXIS F55 research — état au 30/12/2026 00:45

Snapshot du farm d'évolution (2 pods Vast.ai, MT5 tester) — lecture seule, aucun fichier de config.

## Contenu
- `docs/` — notes de recherche : clean book, upcomers, tops F55, état, V150, etc.
- `scripts/` — `evolve_gen_*` (génération/selection), `score_v2_*` (scoring), `opt_factory4_idx_*` (boucle),
  `opt_loop_idx_*` (rotation), + scripts de mesure (`measure_pool.py`, `measure_corr.py`, `cmp_deep3*.py`, `cmpd_parse.py`).
- `mql5/AXIS_V5_OPT_TEMPLATE.mq5` — template EA (F55 = V150G : H4 cond x M30 cond x M5 cond ; 64 ids de conditions).
- `results/tops_f55_by_symbol.csv` — top 10 F55 par symbole (cells=3, fitness robuste).
- `results/mp_72.json` / `mp_p2.json` — mesures du pool de parents par symbole.
- `results/top20_72.json` — top 20 par symbole (72) utilises par measure_corr.
- `results/measure_corr.log` — corrélations des rendements du top 20 (en cours).

## Scoring (evolve_gen + score_v2)
- Cellules : 2019-2021 | 2023-2025 | 2025-01-01 -> 2026-09-30 (3 cellules, MT5, M5).
- fitness = median(R/DD par cellule) x (0.5+0.5*pos) x min(1, n/300) x freq_pen
            x (0.5+0.5*min(1,minrdd/med)) x sqrt(max(0,minrdd)/med)
- Parent : pool = tous les tags scorés pour le symbole (n>=100, cells>=1), poids = fitness*cap*tgate,
  decroissance 1/(1+0.02*rang) ; elaboration : 150 elites re-testes + 60% mutation + 15% crossover + 25% random.
- F55 = 100% des genes depuis le 29/12 23:57 ; PYEVAL = 161 tops globaux injectes sur chaque symbole (one-shot).

## Etat des pods
- 72 : round ~700463 USATECH/GBPUSD... (11 symboles, 3 rounds/symbole)
- p2 : round ~500523 AUDUSD (20 symboles)
- Aucun fichier de configuration n'est modifie par ce depot (copie uniquement).
