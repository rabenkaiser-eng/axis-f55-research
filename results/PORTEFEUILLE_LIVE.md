# PORTEFEUILLE PROP — A PASSER EN LIVE (2026-12-31)

## Book retenu (DEMO) — 7 strats, risque 0.20 % par trade
| sym | stage | tag |
|---|---|---|
| GBPJPY | DEMO | `F55_L3_l3_T15_t30_R0_V0_S2_D2_A14_O0.50_X42_P3.00_Q10.00_TR1302_H96` |
| GBPJPY | DEMO | `F55_L6_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X42_P3.00_Q10.00_TR1302_H48` |
| NZDUSD | DEMO | `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144` |
| NZDJPY | DEMO | `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96` |
| GBPUSD | DEMO | `F55_L3_l3_T20_t50_R0_V0_S2_D2_A14_O0.50_X9_P2.00_Q8.00_TR1302_H48` |
| EURJPY | DEMO_PROV | `F55_L22_l3_T25_t20_R0_V0_S15_D2_A14_O0.50_X42_P2.50_Q8.00_TR1302_H144` |
| USDJPY | DEMO | `F55_L3_l3_T50_t25_R0_V0_S4_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H144` |

| | |
|---|---|
| rendement attendu | ~4 %/mois |
| P(objectif 8 % en 250 j) | 89 % |
| P(casse) | 3.4 % |
| risque par trade | 0.20 % |

## Book elargi (DEMO + VEILLE) — 10 strats
P(pass) 93 % · P(casse) 4.5 % · ~5 %/mois a 0.20 %

- GBPJPY DEMO `F55_L3_l3_T15_t30_R0_V0_S2_D2_A14_O0.50_X42_P3.00_Q10.00_TR1302_H96`
- GBPJPY DEMO `F55_L6_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X42_P3.00_Q10.00_TR1302_H48`
- NZDUSD DEMO `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144`
- NZDJPY DEMO `F55_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96`
- GBPUSD DEMO `F55_L3_l3_T20_t50_R0_V0_S2_D2_A14_O0.50_X9_P2.00_Q8.00_TR1302_H48`
- EURJPY DEMO_PROV `F55_L22_l3_T25_t20_R0_V0_S15_D2_A14_O0.50_X42_P2.50_Q8.00_TR1302_H144`
- USDJPY DEMO `F55_L3_l3_T50_t25_R0_V0_S4_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H144`
- USDCAD VEILLE `F55_L6_l3_T25_t50_R0_V0_S2_D2_A14_O0.50_X28_P2.50_Q5.00_TR2631_H48`
- USA30IDXUSD VEILLE `F55_L10_l38_T25_t25_R0_V0_S4_D2_A14_O0.50_X25_P2.00_Q8.00_TR1302_H288`
- AUSIDXAUD VEILLE `F55_L7_l10_T25_t25_R0_V0_S15_D1_A14_O0.50_X15_P3.00_Q10.00_TR0_H288`

## Regles de gestion (prop)
- objectif 8 % / perte jour 3 % / DD 5 % (suiveur) / 20 trades par jour max
- cap de perte par trade : 1.50 R
- hedging interdit (une seule position par symbole et par sens)
- spread : cout = spread Upcomers de l'heure x 1.40

## Notes
- EURJPY est en DEMO_PROV (C 2012-2017 pas encore rejoue)
- Les VEILLE (USDCAD, USA30IDXUSD, AUSIDXAUD) sont a suivre en demo, pas a risquer
