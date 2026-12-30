
## 2026-12-29 01:24
- pod 72: USA500 6.72 (volHi×adxLo×adxHi, L) · FRAIDXEUR 5.67 (emaUp×engS×momS, S)
  · USSC2000 4.14 (posHi×atrLo×brkL_N50, L) — F55 150393 uniques
- pod p2: **GBPJPY 5.53** (adxHi×emaUp×fvgBigS, S7 session 12-22, D1, P2.00 Q8.00, n=297, R=37.3,
  mfe 0.57/mae 0.23) · EURUSD 4.60 (n=545, R=169.2) · EURGBP 2.20 — F55 124889 uniques

## 2026-12-29 01:33 — RECORD
- pod p2: **GBPJPY 8.11** (n=297, R=57.6, mfe 0.73 / mae 0.32) — `F55_L6_l11_T50_t30_R0_V0_S7_D1_A14_O1.00_X51_P1.50_Q8.00`
  = H4 adxHi × M30 emaUp × M5 fvgBigS, session S7 (12-22), long, P1.50 Q8.00
  → nouveau record (dépasse USA500 6.72)
- autres GBPJPY: 5.70 (S8), 5.65 (S7, T50_t50/O0.50/P2.00)
- EURUSD 4.60 · EURGBP 2.20

## 2026-12-29 02:00
- pod 72: USA500 6.72 · FRAIDXEUR 5.67 · USSC2000 4.52 (L10_l16_X32, n=305, R=74.4, mfe 1.12/mae 0.75)
- pod p2: GBPJPY 8.11 · EURUSD 4.60 · EURGBP 2.20 · NZDJPY 1.38 (nouveau)

## 2026-12-29 02:58 — cellule 2025 ajoutee
- `evolve_gen.py` (2 pods) : cells = 2019-2021, 2023-2025, **2025-2026** (3 cellules). Backup `.bak_cell2025`.
- p2 round 500484 wide_EURUSD : **15000 genes, 3 cellules** (premier round a 3 cellules).
- fitness = mediane des R/DD sur 3 cellules (les tops 2026 = OOS separe).
