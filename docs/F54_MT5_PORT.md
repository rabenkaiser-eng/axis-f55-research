# F54 = V150 en MT5 (port + focus pods) — 2026-12-28 21:20

## Principe
Famille `InpFam==54` ajoutée au template `AXIS_V5_OPT_TEMPLATE.mq5` (backup `.bak_f54`) :
- **H4 atrHi** : `ATR(14, H4) / moy50(ATR(14,H4)) > 1 + InpThr/100`
- **M30** : atrHi (`InpTrend != 2`) ou volHi (`InpTrend == 2`, volume ratio M30 > 1 + InpThr2/100)
- **Gâchette M5** par `InpLook` :
  0 = RSI(14) < 35 ; 1 = FVG any ; 2 = FVG mid (gap > 0.25 ATR) ;
  3 = atrHi M5 (ratio > 1 + InpOffset) ; 4 = CHoCH (casse swing look2) ;
  5 = emaUp/emaDn (|c - ema200| > 1 ATR)
- Direction via `InpDir` (1=long, 2=short) ; SL/TP = `InpSLMult`/`InpTPMult` ; `InpMaxBars`=H ; `InpTrail`=TR.
- Nouveaux handles : `hATR4`, `hATR30`.
- Test compilé : `AXIS_V5_OPT_TEST54.mq5` → **0 errors**.

## Focus des pods
`evolve_gen.py` (les 2 pods, backup `.bak_f54`) :
- `SPACE54` (look 0-5, thr 10-20, thr2 15-50, trend {0,2}, dirn {1,2}, sl, tp, trail, hold…)
- `fam` list : **54 × 120** (dominant)
- `rand_gene()` / `mutate()` utilisent `SPACE54` quand fam==54
- **F54 ONLY** : si ≥2 parents F54 → parents = uniquement F54
- `python_seeds_<SYM>.txt` : +125 seeds F54 (USA500) / +108 (EURUSD) générés depuis les
  combos V150 (v150_up_*.json) et poussés sur les 2 pods.
- `python_eval_<SYM>.txt` : 15 génomes F54 de test (f54_tags.txt) sur les 2 pods.

## Vérification
- p2 round 500466 (wide_EURUSD, 21:16) : **28 808 / 30 000 jobs = InpFam=54** (96 %), "F54 ONLY" dans factory.log.
- pod 72 round 700336 (démarré 21:04, avant le patch) : 30 jobs F54 (injectés par python_eval).
  Le round suivant (700337) sera F54-only.
- Équivalence Python ↔ MT5 (F31 TR×session, round 700331) : Spearman **0.945**.

## Commandes utiles
- `grep -c 'InpFam=54' /root/mt5/jobs_opt.txt`
- `grep 'F54' /root/mt5/scores_v2.jsonl`
