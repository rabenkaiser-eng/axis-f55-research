# PLAN 24H — pods (ecrit 2026-12-29 00:35)

## Decision utilisateur
- Garder les 2 pods en route pendant 24h (jusqu'a ~2026-12-30 00:35).
- Ensuite : n'en garder qu'UN SEUL.

## Cout
- pod 72 (instance 66977886) : $0.142/h
- pod p2 (instance 67618571) : $0.122/h
- total 2 pods : $0.264/h = $6.3/j
- 1 pod (p2 le moins cher) : $0.122/h = $2.9/j
- 24h a 2 pods ~ $6.3

## A faire a l'echeance (~00:35 le 30/12)
1. Sauver l'etat : snapshots (evolve_gen.py + scores.jsonl + scores_v2.jsonl des 2 pods).
2. Stopper le pod 72 (le plus cher) : loop locale `opt_loop_idx_72b.sh` (bash) + l'instance Vast.
   - garder p2 (EURUSD, $0.122/h) qui continue F55.
3. Verifier que le loop p2 tourne toujours (opt_loop_idx_p2.sh).
4. Mettre a jour BEST_PORTFOLIO_CLEAN.md avec les derniers tops F55.

## Etat au moment du plan
- pod 72 : round 700348 wide_USSC2000IDXUSD (rotation 11 symboles depuis opt_loop_idx_72b.sh)
- pod p2 : round 500474 wide_EURUSD
- tops F55 : USA500 6.720 (volHi x adxLo x adxHi) ; FRAIDXEUR 5.670 (emaUp x engS x momS)
  ; EURUSD 4.223 (turtleS_N20 x volHi x posHi)
- patch evolutif actif : rank-weight + ARCHIVE + DIVERSITY
- oos_fill : echec sur la plupart des symboles (MT5 "cannot select symbol in market watch")
