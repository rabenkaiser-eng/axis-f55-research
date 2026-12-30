# Monitoring nuit 2026-12-29 (00:40 -> 03:00)

## Runs
- pod 72 : rotation 11 symboles (USA500, USATECH, EURJPY, USA30, GBPUSD, USDJPY, XAU, DEU, GBR, FRA, USSC2000)
  rounds 700340 -> 700353
- pod p2 : rotation 20 symboles hors-72 (EURUSD, XAG, LIGHT, BRENT, COPPER, AUSIDXAUD, ESP, ITA, NLD, EUS, CHE, JPN, HKG, AUDUSD, USDCAD, USDCHF, NZDUSD, EURGBP, GBPJPY, NZDJPY)
  rounds 500475 -> 500484
- patch evolutif actif : rank-weight + ARCHIVE (MAP-Elites light) + DIVERSITY log
- **cellule 2025 ajoutee** a 02:55 (p2 round 500484 = 3 cellules)

## Tops F55 par symbole (00:40 -> 03:00)
| sym | fit | n | R | mfe/mae |
|---|---|---|---|---|
| GBPJPY | **8.11** | 297 | +57.6 | 0.73/0.32 |
| USA500 | 6.72 | 318 | +58.7 | 0.91/0.71 |
| FRAIDXEUR | 5.67 | 215 | +126.9 | 1.22/1.12 |
| EURUSD | 4.60 | 545 | +169.2 | 1.31/1.13 |
| USSC2000 | 4.52 | 305 | +74.4 | 1.12/0.75 |
| NZDJPY | 4.24 | 233 | +51.8 | 0.98/0.25 |
| EURGBP | 2.20 | 383 | +72.0 | 0.84/0.60 |

## Etat systeme (03:00)
- RAM dispo ~3.3 GB / disque 143 GB libres
- 2 pods Vast : $0.264/h total -> arret du pod 72 prevu vers 00:35 le 30/12 (voir PLAN_24H.md)
- oos_fill : toujours bloque (0 trace sur la plupart des symboles sauf DEU/USA500/USSC2000/XAG)
- monitor_03h.py en fond (log monitor_03h.log)
