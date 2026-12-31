# Verdict zz_pair_sweep — F55 x analyse zigzag/features (PATTERNS_WORK2)

Date : 2026-12-31 20:13 -> 20:52. `scripts/zz_pair_sweep.py`, `results/zz_pair_sweep.json`.

## Question

Le cadre F55 derive de l'analyse zigzag (`h4_volHi` -> look=0 thr=30 ; M30 atr-exp look2=0 thr2=30 ou vol spike look2=2 thr2=50 ; M5 pattern rev in {0,8,16,18,19,22,23,26,27,29,31,32}) tient-il sur les 8 symboles faibles (ESPIDXEUR, GBRIDXGBP, FRAIDXEUR, HKGIDXHKD, USA500, USATECH, EURUSD, ITAIDXEUR) en 2019.01.01-2026.09.30 ?

## Resultat agrege par tag (somme des 8 symboles)

| lab | totR | pos/8 | n |
|---|---|---|---|
| v_L22_r26 | -4.2 | 2 | 196 |
| v_L22_r27 | -5.7 | 1 | 230 |
| v_L22_r18 | -40.0 | 0 | 425 |
| v_L22_r23 | -42.6 | 1 | 782 |
| v_L22_r16 | -44.6 | 0 | 539 |
| v_L22_r19 | -47.3 | 0 | 377 |
| v_L22_r32 | -56.9 | 0 | 763 |
| v_L22_r31 | -68.9 | 0 | 395 |

**Tous les 24 tags sont negatifs en agrege** (meilleur v_L22_r26 = -4.2).

## Positifs individuels (par symbole)

- ESPIDXEUR : a_L20_r0 R=2.5 n=18, a_L20_r26 R=1.1 n=14
- GBRIDXGBP : a_L20_r27 R=8.0 n=48, a_L20_r32 R=3.9 n=163
- HKGIDXHKD : a_L20_r32 R=7.8 n=6, a_L20_r27 R=3.1 n=1, a_L20_r18 R=3.1 n=4, a_L20_r22 R=3.0 n=10
- USA500IDXUSD : v_L22_r27 R=13.5 n=106, v_L22_r23 R=13.4 n=330, a_L20_r18 R=0.9 n=134
- USATECHIDXUSD : a_L20_r16 R=7.5 n=206, a_L20_r29 R=4.2 n=200, a_L20_r8 R=2.3 n=272, v_L22_r26 R=1.5 n=62
- ITAIDXEUR : v_L22_r26 R=2.9 n=8, a_L20_r8 R=0.3 n=51

## Verdict

- **Le cadre 'h4 volHi' (look=0) ne tient pas** en agrege sur les faibles — meme conclusion que pattern_ab pour le cadre 2019-2021 (look=3).
- Seule piste locale : USA500 avec look2=2 (vol spike) + X27 (dispatch S) R=+13.5 n=106 dd=10.8, X23 (FVG S) R=+13.4 n=330 dd=19.2 — trop peu pour conclure (1 symbole sur 8).
- Conclusion : re-tester une piste uniquement si un meme tag est positif sur >= 3 symboles (pas le cas ici).
