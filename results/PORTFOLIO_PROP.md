# PORTEFEUILLE PROP — AXIS F55
2026-12-30 11:35

## Book demontre (DEMO + DEMO_PROV)

| | |
|---|---|
| strategies | 3 |
| risque/trade | 0.30 % |
| P(+8 % en 250 j) | 49 % |
| P(casse) | 2.8 % |

- NZDUSD `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144` (DEMO)
- NZDJPY `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96` (DEMO)
- EURJPY `F55_L40_l3_T25_t50_R0_V0_S15_D2_A14_O0.50_X42_P2.50_Q5.00_TR1302_H48` (DEMO_PROV)

## Book elargi (DEMO + VEILLE)

| | |
|---|---|
| strategies | 4 |
| risque/trade | 0.30 % |
| P(+8 % en 250 j) | 57 % |
| P(casse) | 4.8 % |

- NZDUSD `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144` (DEMO)
- NZDJPY `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96` (DEMO)
- EURJPY `F55_L40_l3_T25_t50_R0_V0_S15_D2_A14_O0.50_X42_P2.50_Q5.00_TR1302_H48` (DEMO_PROV)
- USDCAD `F55_L6_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X28_P2.50_Q5.00_TR2631_H48` (VEILLE)

## Resilience annee par annee (MT5, R net)

### NZDJPY

| an | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| R (n, t) | 12.3 (34, t2.57) | 0.1 (59, t0.01) | 1.9 (76, t0.25) | 34.6 (67, t4.65) | 9.5 (49, t1.51) | 46.5 (57, t6.26) | 39.7 (54, t5.57) | 59.0 (49, t6.75) | 29.4 (38, t4.04) |

### NZDUSD

| an | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| R (n, t) | 6.5 (117, t0.63) | 34.1 (217, t3.11) | 49.8 (226, t4.05) | 45.7 (151, t4.30) | 20.6 (123, t2.27) | 44.6 (165, t3.64) | 39.0 (148, t3.69) | 65.7 (147, t6.09) | 26.2 (96, t2.90) |

### USDCAD

| an | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| R (n, t) | 4.0 (26, t1.08) | 8.0 (30, t1.46) | 6.0 (51, t1.05) | 7.2 (51, t1.23) | 9.4 (38, t2.31) | 26.3 (75, t3.01) | 5.3 (41, t0.73) | 32.1 (60, t4.38) | 21.7 (46, t3.12) |

## Distribution des trades (fenetres OOS 2018 + 2021-22)

| sym | stage | n | meanR | t | win% | R | DD | R/DD | serie | top5% | pire | < -2R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURJPY | DEMO_PROV | 541 | 0.071 | 1.7 | 61 | 38.5 | 13.5 | 2.9 | 6 | 126% | -3.21 | 8 |
| EURJPY | DEMO_PROV | 137 | 0.314 | 2.9 | 56 | 43.0 | 6.0 | 7.2 | 7 | 45% | -1.10 | 0 |
| EURJPY | DEMO_PROV | 163 | 0.207 | 2.5 | 58 | 33.8 | 4.6 | 7.3 | 4 | 47% | -1.15 | 0 |
| EURJPY | DEMO_PROV | 263 | 0.148 | 1.9 | 50 | 38.8 | 17.0 | 2.3 | 8 | 107% | -1.11 | 0 |
| NZDJPY | DEMO | 148 | 0.377 | 4.8 | 67 | 55.7 | 3.3 | 16.7 | 5 | 35% | -1.88 | 0 |
| NZDUSD | DEMO | 388 | 0.190 | 4.0 | 54 | 73.9 | 9.7 | 7.6 | 8 | 72% | -5.00 | 1 |
| USDCAD | VEILLE | 115 | 0.179 | 2.4 | 56 | 20.6 | 6.0 | 3.4 | 5 | 47% | -1.09 | 0 |
| USDJPY | DEMO | 314 | 0.269 | 2.9 | 54 | 84.5 | 16.1 | 5.2 | 9 | 71% | -8.10 | 10 |
| USDJPY | DEMO | 225 | 0.257 | 3.7 | 63 | 57.9 | 6.1 | 9.5 | 4 | 30% | -2.55 | 1 |
| USDJPY | VEILLE | 188 | 0.504 | 3.1 | 52 | 94.8 | 13.9 | 6.8 | 6 | 50% | -10.11 | 6 |

**POOL** : n=2482, mean=0.218 R, t=8.7, win=57%, R=541, DD=18.4 R, R/DD=29.5, pire trade -10.11 R, < -2R : 26

## Regles de gestion (prop)

- objectif 8.0 %, perte jour 3.0 %, DD 5.0 % (suiveur), 3 trades/jour max
- **cap de perte par trade : 1.50 R** (le pire trade observe est -10.1 R)
- **hedging : interdit** (aucune position opposee sur un meme symbole)
- **spread** : cout = spread Upcomers de l'heure x 1.40 ; refuser si le spread live depasse
- gain moyen reduit de 50 % dans la simu (prudence)

