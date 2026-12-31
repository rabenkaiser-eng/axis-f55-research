# Verdict F57 (look H1) vs controle F55 (look H4) - 6 FX du book, 2019-2026

Sources : `results/f57_sweep.json` (24 tags F57, 6 symboles) - `results/f55_ctl_sweep.json` (les 24 memes tags en F55, label prefixe `ctl_`) -
`scripts/f57_sweep.py` / `scripts/f55_ctl_sweep.py` (construction des tags, `build()`) - `results/funnel_state_p2.json` (16 candidats F57 en stage `A`).
Aucun run, aucun pod, aucun script touche : note ecrite a partir des JSON existants.

**These testee** : remplacer le 1er filtre H4 de F55 par un filtre H1 (meme genome, `look` sur H1) - les patterns H1 ont le plus fort lift
vers l'oracle forward dans `PATTERNS_WORK2.md`. F57 = F55 avec `fam=57` (slot H1), genes inchanges ; le controle F55 rejoue **exactement**
les memes 24 tags sur les memes 6 FX, meme fenetre `2019.01.01-2026.09.30`.

**Unite** : `R` est deja net d'un spread (`AGENTS.md` §2) - ne rien re-soustraire. `dd` est le dd de la ligne (par run, par symbole).
`delta R` = F57 - F55. `ratio R` = F57 totR / F55 totR. `ratio R/dd` = (F57 R/dd) / (F55 R/dd).

---

## 0. Anomalies de donnees (a lire avant les tableaux)

1. **3 labels dupliques - 2 genomes distincts partagent le meme label**, donc les lignes agregees de ces 3 labels melangent 2 tags
   (le JSON ne permet pas de savoir quelle ligne appartient a quel genome) :
   - `d_GBPJPY_L3` = `F57_L3_l3_T15_t25_R0_V0_S7_D1_A14_O0.50_X51_P2.00_Q10.00_TR2604_H96` **et**
     `F57_L3_l3_T15_t30_R0_V0_S2_D2_A14_O0.50_X42_P3.00_Q10.00_TR1302_H96` (2 lignes par symbole, 12 lignes au total au lieu de 6).
   - `d_USDCHF_L40` = `F57_L40_l3_T25_t50_R0_V0_S7_D2_A14_O0.50_X5_P3.00_Q8.00_TR11_H144` **et**
     `F57_L40_l3_T25_t70_R0_V0_S2_D2_A21_O0.50_X11_P3.00_Q8.00_TR2556_H144`.
   - `d_USDJPY_L3` = `F57_L3_l3_T50_t25_R0_V0_S4_D1_A14_O0.50_X8_P2.00_Q8.00_TR2057_H144` **et**
     `F57_L3_l3_T50_t25_R0_V0_S4_D1_A14_O0.50_X10_P2.50_Q4.00_TR0_H144` (ce dernier = le champion USDJPY DEMO du book live).
   Les totaux ci-dessous **somment les 2 genomes** pour ces 3 labels (a lire avec un ⚠). Les 18 autres labels = 1 genome = 1 ligne/symbole.
2. **Controle F55 incomplet sur 2 symboles** : `f55_ctl_sweep.json` a 23 lignes (et non 24) sur USDCHF et GBPJPY - `ctl_fr57_L42` est absent.
   Le ratio de `fr57_L42` est donc partiel (et porte sur n=21 au total, dont 2 symboles a `dd=0` -> R/dd infini/non defini).
3. **`dd = 0`** sur `fr57_L42` (GBPJPY, NZDJPY : n=3, R=4.3 et 5.0, dd=0) -> R/dd non calculable. Ces lignes sont **exclues** du classement §2
   (filtre `dd>0` et `n>=100`).
4. **`dd` agrege = somme des dd par symbole, pas un dd portefeuille** (borne haute : suppose des drawdowns parfaitement correles).
   Utilise seulement comme proxy comparable entre F57 et F55 (le meme biais s'applique aux deux).

---

## 1. Tableau par label - F57 (look H1) vs F55 (look H4), agrege sur les 6 FX

21 labels uniques (24 tags, 3 dupliques). Tri par F57 totR decroissant. ⚠ = label duplique (2 genomes sommes).

| label | F57 totR | F57 n | F55 totR | F55 n | delta R | ratio R | F57 meanR | F55 meanR | F55 dd* | F57 dd* | F57 R/dd | F55 R/dd | ratio R/dd |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| d_GBPUSD_L3 | 3932.6 | 11737 | 2455.0 | 3283 | +1477.6 | 1.60 | 0.335 | 0.748 | 78.71 | 208.32 | 18.88 | 31.19 | 0.61 |
| d_GBPJPY_L3 ⚠ | 3724.1 | 16265 | 2644.3 | 6093 | +1079.8 | 1.41 | 0.229 | 0.434 | 155.06 | 410.90 | 9.06 | 17.05 | 0.53 |
| d_USDCHF_L40 ⚠ | 3322.9 | 9665 | 3068.1 | 7324 | +254.8 | 1.08 | 0.344 | 0.419 | 117.74 | 155.45 | 21.38 | 26.06 | 0.82 |
| d_USDCHF_L3 | 3139.8 | 12347 | 1577.5 | 3588 | +1562.3 | 1.99 | 0.254 | 0.440 | 57.50 | 132.79 | 23.64 | 27.43 | 0.86 |
| d_NZDUSD_L3 | 2355.3 | 26784 | 1412.6 | 6947 | +942.7 | 1.67 | 0.088 | 0.203 | 84.47 | 266.38 | 8.84 | 16.72 | 0.53 |
| d_USDCHF_L11 | 1958.5 | 5307 | 1853.3 | 5391 | +105.2 | 1.06 | 0.369 | 0.344 | 89.57 | 94.52 | 20.72 | 20.69 | 1.00 |
| d_NZDJPY_L3 | 1940.0 | 9197 | 959.4 | 2195 | +980.6 | 2.02 | 0.211 | 0.437 | 37.92 | 96.08 | 20.19 | 25.30 | 0.80 |
| d_GBPJPY_L40 | 1794.3 | 4028 | 1529.3 | 3558 | +265.0 | 1.17 | 0.445 | 0.430 | 93.84 | 94.06 | 19.08 | 16.30 | 1.17 |
| d_GBPJPY_L6 | 1582.4 | 5116 | 1490.3 | 5204 | +92.1 | 1.06 | 0.309 | 0.286 | 92.25 | 114.27 | 13.85 | 16.16 | 0.86 |
| d_USDCHF_L9 | 1178.2 | 3071 | 1114.4 | 2815 | +63.8 | 1.06 | 0.384 | 0.396 | 59.07 | 67.08 | 17.56 | 18.87 | 0.93 |
| d_EURJPY_L40 | 1107.1 | 4086 | 971.5 | 3610 | +135.6 | 1.14 | 0.271 | 0.269 | 81.03 | 79.02 | 14.01 | 11.99 | 1.17 |
| d_EURJPY_L6 | 1106.3 | 9901 | 1245.7 | 10233 | -139.4 | 0.89 | 0.112 | 0.122 | 170.65 | 238.72 | 4.63 | 7.30 | 0.63 |
| d_EURJPY_L22 | 545.1 | 2781 | 756.3 | 2774 | -211.2 | 0.72 | 0.196 | 0.273 | 90.84 | 112.39 | 4.85 | 8.33 | 0.58 |
| fr57_L3 | 73.9 | 344 | 36.7 | 214 | +37.2 | 2.01 | 0.215 | 0.171 | 25.67 | 31.62 | 2.34 | 1.43 | 1.63 |
| fr57_L6 | 48.3 | 255 | 57.2 | 249 | -8.9 | 0.84 | 0.189 | 0.230 | 24.13 | 24.39 | 1.98 | 2.37 | 0.84 |
| fr57_L11 | 47.8 | 205 | 51.9 | 186 | -4.1 | 0.92 | 0.233 | 0.279 | 21.95 | 25.93 | 1.84 | 2.36 | 0.78 |
| fr57_L40 | 36.1 | 154 | 56.3 | 139 | -20.2 | 0.64 | 0.234 | 0.405 | 14.35 | 21.23 | 1.70 | 3.92 | 0.43 |
| d_EURJPY_L2 | 10.4 | 289 | 1293.3 | 6219 | -1282.9 | 0.01 | 0.036 | 0.208 | 144.76 | 42.50 | 0.24 | 8.93 | 0.03 |
| fr57_L42 | 9.9 | 21 | 1.3 | 12 | +8.6 | 7.62 | 0.471 | 0.108 | 3.80 | 4.29 | 2.31 | 0.34 | 6.75 |
| fr57_L22 | 7.3 | 41 | 25.3 | 62 | -18.0 | 0.29 | 0.178 | 0.408 | 7.65 | 9.41 | 0.78 | 3.31 | 0.23 |
| d_USDJPY_L3 ⚠ | -2663.4 | 40331 | 1195.7 | 9643 | -3859.1 | -2.23 | -0.066 | 0.124 | 381.49 | 3410.33 | -0.78 | 3.13 | -0.25 |

**Total des 21 labels** : F57 `R = +25256.9`, `n = 161925`, mean `0.156 R/trade` - F55 `R = 23795.4`, `n = 79739`, mean `0.298 R/trade` -
**ratio n = 2.03** - ratio R = 1.06 - **ratio mean R/trade = 0.52**.

Lecture : F57 **double le nombre de fills** (x2.03) mais **divise le R par trade par 2** (0.298 -> 0.156). Le total R ne progresse que de
+6.1 % (+1461.5 R) et **uniquement par le volume** ; le R/dd agrege se degrade sur **16/21 labels**.
Seuls 5 labels gagnent en R/dd : `d_GBPJPY_L40` (x1.17), `d_EURJPY_L40` (x1.17), `d_USDCHF_L11` (x1.00 = flat), `fr57_L3` (x1.63, n=344) et
`fr57_L42` (x6.75 sur 21 trades, non exploitable). **Aucun genome `L3` injecte ne gagne en R/dd** (0.53 a 0.86).
Seul `d_USDCHF_L11` (look 11) garde son R/trade (0.369 vs 0.344) avec un n identique (5307 vs 5391) - c'est le seul label "propre".

### 1bis. Detail par symbole des 4 genomes F57 **deja injectes** au funnel (`funnel_state_p2.json`, stage `A`, 4 genomes x 4 symboles = 16 entrees)

| genome | symbole | F57 R | F57 n | F57 dd | F57 R/dd | F55 R | F55 n | F55 dd | F55 R/dd | delta R | ratio R/dd |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `d_USDCHF_L3` | USDCHF | 755.2 | 1978 | 10.75 | 70.25 | 379.2 | 520 | 5.19 | 73.06 | +376.0 | 0.96 |
|  | GBPJPY | 480.9 | 1971 | 19.12 | 25.15 | 232.9 | 533 | 12.59 | 18.50 | +248.0 | 1.36 |
|  | NZDUSD | 564.4 | 2143 | 19.85 | 28.43 | 301.6 | 659 | 7.83 | 38.52 | +262.8 | 0.74 |
|  | NZDJPY | 631.9 | 2073 | 50.50 | 12.51 | 293.1 | 621 | 16.34 | 17.94 | +338.8 | 0.70 |
|  | USDJPY | 397.5 | 2303 | 19.35 | 20.54 | 232.0 | 751 | 9.85 | 23.55 | +165.5 | 0.87 |
|  | GBPUSD | 309.9 | 1879 | 13.22 | 23.44 | 138.7 | 504 | 5.70 | 24.33 | +171.2 | 0.96 |
| `d_GBPUSD_L3` | USDCHF | 826.9 | 2066 | 29.27 | 28.25 | 499.6 | 548 | 7.17 | 69.68 | +327.3 | 0.41 |
|  | GBPJPY | 733.3 | 1824 | 24.06 | 30.48 | 461.1 | 525 | 6.37 | 72.39 | +272.2 | 0.42 |
|  | NZDUSD | 826.0 | 2031 | 26.77 | 30.86 | 475.3 | 572 | 19.18 | 24.78 | +350.7 | 1.25 |
|  | NZDJPY | 700.0 | 1949 | 72.66 | 9.63 | 442.9 | 568 | 19.36 | 22.88 | +257.1 | 0.42 |
|  | USDJPY | 445.1 | 2114 | 35.92 | 12.39 | 356.0 | 668 | 18.28 | 19.47 | +89.1 | 0.64 |
|  | GBPUSD | 401.3 | 1753 | 19.64 | 20.43 | 220.1 | 402 | 8.35 | 26.36 | +181.2 | 0.78 |
| `d_NZDJPY_L3` | USDCHF | 491.3 | 1477 | 6.62 | 74.21 | 206.3 | 331 | 4.91 | 42.02 | +285.0 | 1.77 |
|  | GBPJPY | 320.9 | 1450 | 10.37 | 30.95 | 109.2 | 295 | 5.25 | 20.80 | +211.7 | 1.49 |
|  | NZDUSD | 378.5 | 1635 | 10.32 | 36.68 | 181.5 | 399 | 5.82 | 31.19 | +197.0 | 1.18 |
|  | NZDJPY | 378.5 | 1673 | 29.21 | 12.96 | 220.7 | 449 | 7.42 | 29.74 | +157.8 | 0.44 |
|  | USDJPY | 216.2 | 1665 | 28.06 | 7.70 | 153.5 | 446 | 10.11 | 15.18 | +62.7 | 0.51 |
|  | GBPUSD | 154.6 | 1297 | 11.50 | 13.44 | 88.2 | 275 | 4.41 | 20.00 | +66.4 | 0.67 |
| `d_NZDUSD_L3` | USDCHF | 637.5 | 4231 | 10.55 | 60.43 | 315.4 | 1034 | 10.32 | 30.56 | +322.1 | 1.98 |
|  | GBPJPY | 452.8 | 4324 | 26.38 | 17.16 | 236.8 | 1050 | 5.99 | 39.53 | +216.0 | 0.43 |
|  | NZDUSD | 582.3 | 4725 | 13.71 | 42.47 | 325.8 | 1273 | 7.73 | 42.15 | +256.5 | 1.01 |
|  | NZDJPY | 197.9 | 4891 | 134.70 | 1.47 | 181.2 | 1367 | 41.79 | 4.34 | +16.7 | 0.34 |
|  | USDJPY | 259.6 | 4794 | 57.02 | 4.55 | 239.1 | 1381 | 11.02 | 21.70 | +20.5 | 0.21 |
|  | GBPUSD | 225.2 | 3819 | 24.02 | 9.38 | 114.3 | 842 | 7.62 | 15.00 | +110.9 | 0.63 |

**Synthese par genome (6 FX)** - `d_USDCHF_L3` : R/dd 23.64 vs 27.43 (x0.86), n x3.44 - `d_GBPUSD_L3` : 18.88 vs 31.19 (x0.61), n x3.58 -
`d_NZDJPY_L3` : 20.19 vs 25.30 (x0.80), n x4.19 - `d_NZDUSD_L3` : 8.84 vs 16.72 (x0.53), n x3.86.
Compte par genome des symboles ou F57 bat F55 en R/dd : `d_USDCHF_L3` 1/6 (GBPJPY seul) - `d_GBPUSD_L3` 1/6 (NZDUSD) -
`d_NZDJPY_L3` **3/6** (USDCHF x1.77, GBPJPY x1.49, NZDUSD x1.18) - `d_NZDUSD_L3` 2/6 (USDCHF x1.98, NZDUSD x1.01 flat).

---

## 2. Classement des genomes F57 par `R/dd` de la ligne, par symbole (top 5)

Filtre : `dd > 0` et `n >= 100` (exclut les cadres `fr57_*` L22/L40/L42/L11/L6/L3 et `d_EURJPY_L2`, tous a n=2..78, et les lignes `dd=0`).
`R/dd = R de la ligne / dd de la ligne` ; `meanR = R/n`.

| # | label | totR | n | dd | R/dd | meanR |
|---|---|---:|---:|---:|---:|---:|
| | **USDCHF** | | | | | |
| 1 | d_NZDJPY_L3 | 491.3 | 1477 | 6.62 | 74.21 | 0.333 |
| 2 | d_USDCHF_L3 | 755.2 | 1978 | 10.75 | 70.25 | 0.382 |
| 3 | d_NZDUSD_L3 | 637.5 | 4231 | 10.55 | 60.43 | 0.151 |
| 4 | d_USDCHF_L9 | 281.8 | 494 | 4.77 | 59.08 | 0.570 |
| 5 | d_USDCHF_L40 | 240.4 | 419 | 4.18 | 57.51 | 0.574 |
| | **GBPJPY** | | | | | |
| 1 | d_USDCHF_L40 | 182.2 | 264 | 3.33 | 54.71 | 0.690 |
| 2 | d_GBPJPY_L6 | 327.9 | 759 | 7.60 | 43.14 | 0.432 |
| 3 | d_GBPJPY_L40 | 388.9 | 656 | 9.24 | 42.09 | 0.593 |
| 4 | d_EURJPY_L40 | 267.3 | 646 | 6.89 | 38.80 | 0.414 |
| 5 | d_GBPJPY_L3 | 530.8 | 1607 | 16.49 | 32.19 | 0.330 |
| | **NZDUSD** | | | | | |
| 1 | d_NZDUSD_L3 | 582.3 | 4725 | 13.71 | 42.47 | 0.123 |
| 2 | d_GBPJPY_L40 | 356.7 | 645 | 8.77 | 40.67 | 0.553 |
| 3 | d_USDCHF_L40 | 421.4 | 1246 | 11.36 | 37.10 | 0.338 |
| 4 | d_NZDJPY_L3 | 378.5 | 1635 | 10.32 | 36.68 | 0.231 |
| 5 | d_USDCHF_L11 | 329.5 | 844 | 9.38 | 35.13 | 0.390 |
| | **NZDJPY** | | | | | |
| 1 | d_USDCHF_L11 | 434.9 | 937 | 19.07 | 22.81 | 0.464 |
| 2 | d_GBPJPY_L40 | 389.2 | 648 | 19.96 | 19.50 | 0.601 |
| 3 | d_USDCHF_L9 | 236.2 | 531 | 13.55 | 17.43 | 0.445 |
| 4 | d_USDCHF_L40 | 168.9 | 312 | 10.94 | 15.44 | 0.541 |
| 5 | d_EURJPY_L40 | 194.7 | 657 | 13.96 | 13.95 | 0.296 |
| | **USDJPY** | | | | | |
| 1 | d_USDCHF_L3 | 397.5 | 2303 | 19.35 | 20.54 | 0.173 |
| 2 | d_USDCHF_L40 | 168.0 | 439 | 8.47 | 19.83 | 0.383 |
| 3 | d_GBPUSD_L3 | 445.1 | 2114 | 35.92 | 12.39 | 0.211 |
| 4 | d_USDCHF_L40 | 272.6 | 1405 | 26.01 | 10.48 | 0.194 |
| 5 | d_USDCHF_L9 | 149.5 | 578 | 14.97 | 9.99 | 0.259 |
| | **GBPUSD** | | | | | |
| 1 | d_USDCHF_L40 | 121.2 | 336 | 4.39 | 27.61 | 0.361 |
| 2 | d_USDCHF_L3 | 309.9 | 1879 | 13.22 | 23.44 | 0.165 |
| 3 | d_GBPJPY_L3 | 293.1 | 1486 | 12.74 | 23.01 | 0.197 |
| 4 | d_GBPUSD_L3 | 401.3 | 1753 | 19.64 | 20.43 | 0.229 |
| 5 | d_USDCHF_L40 | 187.8 | 1163 | 12.63 | 14.87 | 0.161 |

**Lectures** :
- Les tetes de classement sont **instables d'un symbole a l'autre** : 5 labels differents en tete sur 6 symboles ; un seul genome est top-1 deux fois,
  `d_USDCHF_L40` (⚠ duplique, 2 genomes) sur GBPJPY et GBPUSD. Il apparait 3 fois dans les tops (GBPJPY #1, NZDJPY #4, GBPUSD #1) — les 3 lignes
  concernees sont les petites-n (264 / 312 / 336), probablement le meme genome, mais le JSON ne permet pas de l'affirmer puisque le label melange
  `F57_L40_l3_T25_t50_..._X5_..._TR11_H144` et `F57_L40_l3_T25_t70_..._X11_..._TR2556_H144`.
- Les `fr57_*` (cadres purs, X0) sont **hors classement** a cause du filtre n>=100 : leur seul point notable est `fr57_L3` (H1 look=3, X0),
  R/dd 2.34 (n=344, 73.9 R) contre 1.43 en F55 - un signal de cadre, pas un candidat book (2 ordres de grandeur sous les genomes).
- `d_USDJPY_L3` (⚠ 2 genomes : X8_P2.00_Q8.00_TR2057_H144 et le champion live X10_P2.50_Q4.00_TR0_H144) est **negatif sur 11/12 lignes**
  (de -30.7 a -761.6 R ; dd jusqu'a 772.7) -> **F57 detruit la famille TR0/H144** ; l'unique ligne positive (GBPUSD +65.3) a un dd de 100.5.
- `d_EURJPY_L2` (look H1 = 2) s'effondre : n 289 vs 6219 en F55, R 10.4 vs 1293.3. **Le look H1=2 ne produit quasi rien sur H1**.

---

## 3. Recommandation

### 3.1 Verdict global

**F57 (look H1) n'est pas une amelioration du book : c'est un multiplicateur de frequence qui degrade la qualite par trade.**
Sur les 6 FX 2019-2026 : fills x2.03, R/trade divise par 2 (0.298 -> 0.156), total R +6 %, R/dd degrade sur 16/21 labels. Le mecanisme est net :
un look H1 (1 h) declenche ~2-4x plus de setups que H4, mais chaque setup est plus faible (bruit intraday), et le dd par trade monte.
Le seul axe qui a un gain marginal positif est `look` **>= 6 sur H1** (`d_GBPJPY_L40` x1.17 R/dd, `d_EURJPY_L40` x1.17, `d_USDCHF_L11` x1.00)
- et encore avec un n x1.1 seulement : ce sont des labels "H4-like" qui n'exploitent pas la these H1.

### 3.2 Les 4 genomes F57 deja injectes : que valider au funnel ?

Les 16 candidats F57 de `funnel_state_p2.json` (stage `A`, res vide, pas encore de t) sont les 4 genomes ci-dessous x 4 symboles
(USDCHF, GBPJPY, NZDUSD, NZDJPY). Recommandation, dans l'ordre :

| priorite | genome F57 (rappel du tag) | instruction funnel | pourquoi |
|---|---|---|---|
| **P1 - valider** | `d_NZDJPY_L3` = `F57_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X28_P3.00_Q10.00_TR6_H96` | garder les 3 candidats USDCHF, GBPJPY, NZDUSD ; **fermer NZDJPY** (0.44) | seul genome injecte qui bat F55 en R/dd sur 3/6 symboles (x1.77 / x1.49 / x1.18) ; dd maitrise (6.6-10.4 R) |
| **P1 - valider** | `d_USDCHF_L3` = `F57_L3_l3_T20_t40_R0_V0_S7_D2_A21_O0.50_X5_P3.00_Q8.00_TR2255_H144` | garder USDCHF (x0.96 flat) + GBPJPY (x1.36) ; garder NZDUSD, USDJPY, GBPUSD en **surveillance** ; **fermer NZDJPY** (x0.70, dd 50.5) | meilleur R/dd agrege des 4 (23.64), R/trade 0.254, n x3.44 ; "meme qualite, 2x plus de capacite" sur son symbole d'origine |
| **P2 - probe seulement** | `d_GBPUSD_L3` = `F57_L3_l3_T20_t50_R0_V0_S2_D2_A14_O0.50_X9_P2.00_Q8.00_TR1302_H48` (meilleur totR F57) | ne pas promouvoir en book ; garder comme **base de la campagne de variantes §3.3** ; seul NZDUSD (x1.25) est defendable | R/dd x0.61 ; dd x3-4 sur USDCHF (29.3 vs 7.2), GBPJPY (24.1 vs 6.4), NZDJPY (72.7 vs 19.4) -> incompatible 5 % de DD prop a risque/trade constant |
| **P3 - rejeter** | `d_NZDUSD_L3` = `F57_L3_l3_T25_t40_R0_V0_S7_D2_A14_O0.50_X9_P2.50_Q8.00_TR1113_H144` | fermer (sauf USDCHF x1.98, a reprendre dans une passe dediee) | R/dd x0.53, meanR 0.088, dd agrege 266 R (NZDJPY 134.7 a lui seul) |

Trois filtres avant tout passage en DEMO de ces candidats, que le JSON ne permet pas de trancher :
1) **le test C (2012-2017)** du funnel - c'est le seul OOS disponible ;
2) **le t** : avec un meanR divise par 2 et un n x2-4, `t ~ (meanR/sigma)*sqrt(n)` **baisse** d'environ 25 % a sigma constant
   (0.523 x sqrt(2.03) = 0.75) ; un candidat F57 qui passait juste en F55 echouera en F57. Attendre le t avant de promouvoir ;
3) **la correlation** : les 4 genomes partagent `look=3 H1`, `look2=3 M30`, `A14 O0.50` et ne different que par thr/thr2/X/H/S - leurs fills sont
   tres probablement superposes (a verifier par le controle `corr max` du funnel, deja utilise dans `funnel_report.md`).

### 3.3 Variantes a tester ensuite, autour du meilleur genome F57

Base = **`F57_L3_l3_T20_t50_R0_V0_S2_D2_A14_O0.50_X9_P2.00_Q8.00_TR1302_H48`** (meilleur totR F57, 3932.6 R / 11 737 fills, 6 FX).
Regle : **un seul axe a la fois** (le funnel A/B/C compare a un controle appaire), sur les 6 FX, 2019-2026, + controle F55 du meme tag.

| # | axe | status quo | a tester | attendu / justification |
|---|---|---|---|---|
| 1 | `H` (hold) | H48 | H96, H144, H288 | **axe le plus porteur** : les 4 genomes injectes different par H (48/96/144) et H48 est le champion F55 GBPJPY ; H144 est le hold des cadres qui tiennent en F57 |
| 2 | `P` (SL) / `Q` (TP) | P2.00, Q8.00 | P1.50, P2.50, P3.00 (P2.00 fixe) ; puis Q5.00, Q10.00 (P fixe au gagnant) | les genomes F57 qui tiennent ont P3.00 ; ceux qui s'effondrent (d_USDJPY_L3) ont P2.50/Q4.00 -> **Q4.00 = suspect n°1**, P3.00 = candidat. Attendu : le SL/TP est le levier de dd, donc de R/dd |
| 3 | `thr2` (`t`) | t50 | t25, t40, t70 | levier #2 de `gene_stats.md`, mais **`thr2_sweep.json` montre n ET R identiques pour t25/t40/t50/t70** sur 5 indices -> le levier ne mord pas quand la condition de base est deja restrictive. A faire une fois pour clore l'axe (cout faible) |
| 4 | `X` (rev M5) | X9 | X0, X28, X42 | `fr57_L3` (X0) est le seul cadre F57 positif (R/dd 2.34 vs 1.43) ; X28/X42 sont les rev des genomes qui tiennent. X0 = ATR-exp, non directionnel |
| 5 | `thr` (T) | T20 | T25, T15 | les genomes qui tiennent en F57 sont T25/T20 ; T50 = famille qui s'effondre (`d_USDJPY_L3`) |
| 6 | `look` (H1) | 3 | **aucun nouveau look** | `fr57` montre que H1 look>=22 ne produit plus de setups (n 3-41) et look=2 non plus (`d_EURJPY_L2` n 289 vs 6219). La these "H1" est deja tranchee : seule la valeur 3 existe |

**Batch propose (~10-12 tags, 6 FX)** : `F57_L3_l3_T20_t50_..._X9_P2.00_Q8.00_TR1302_H{96,144,288}` (3) -
`..._P{1.50,2.50,3.00}_Q8.00_H48` (3) - `..._P{winnersl}_Q{5.00,10.00}` (2) - `..._t{25,40,70}_H48` (3) -
`..._X0_H48` (1) - `..._T25_H48` (1). Controle appaire : le tag F55 exact de chaque variante.
Ne pas melanger : un batch F57 "toutes variantes" sans controle F55 ne serait pas interpretable (c'est la raison d'etre de `f55_ctl_sweep`).

---

## 4. Pieges et limites

1. **In-sample 2019-2026** : les genomes ont ete selectionnes par le funnel sur `res.A` (2019-2021). La fenetre 2019-2026 du sweep contient
   donc la periode de selection ; il n'y a **pas de holdout** ici. La seule quasi-OOS est 2022-2026 (non separee dans le JSON) et le futur test C
   du funnel (2012-2017). Tout ecart F57/F55 peut donc etre du au hasard d'une fenetre deja vue.
2. **Pas de t-stat, pas de p-value, pas de split par annee, pas d'equity curve** dans les JSON : le schema est `{lab, R, n, dd}` seulement.
   Impossible de juger la significativite depuis ces fichiers ; `dd` est un dd de run isole par symbole, **pas un dd portefeuille**.
   Le §1 somme les dd par symbole -> c'est une **borne haute** (pire cas correlation 1) ; le ratio R/dd F57/F55 reste comparable entre colonnes
   mais n'est pas un R/dd portefeuille exploitable pour la regle 5 %.
3. **3 labels dupliques** (`d_GBPJPY_L3`, `d_USDCHF_L40`, `d_USDJPY_L3`) : 2 genomes par label, 12 lignes par symbole, non separables dans le JSON.
   Les agregeats de ces 3 labels sont des **melanges** - ne jamais cloner/valider un de ces labels tel quel ; il faut repasser par le tag.
4. **Controle F55 incomplet** : `ctl_fr57_L42` absent sur USDCHF et GBPJPY (23 lignes vs 24) ; `fr57_L42` a `dd=0` sur 2 symboles et n=21 au total.
   Ne pas lire son x6.75 comme un signal.
5. **`R` est deja net du spread** (`AGENTS.md` §2, `rNet` de l'EA) : ne pas re-soustraire `cost_R`, ne pas raisonner en `net_R`.
6. **`n` x2 a x4** : sur un compte prop (20 trades/jour max, 3 %/jour, 5 % de DD), 4x plus de fills sur 6 FX correles au meme look = entrees
   groupees et DD en R multiplie par 2-4 ; a risque par trade constant le 5 % est franchi (ex. `d_NZDUSD_L3` NZDJPY dd 134.7 R). Il faudrait
   reduire le risque par trade ou plafonner les positions simultanees - ce que ces runs ne simulent pas.
7. **Pas de liste de trades** : impossible de calculer hit-rate, per-year, la correlation entre labels, ni la superposition des fills F57/F55.
8. **`f57_sweep.py` et `f55_ctl_sweep.py` ne filtrent pas les labels dupliques** (`build()` ecrase/agrege par label) : la prochaine
   version devrait suffixer le tag court (`d_SYM_Lx_<hash>`) pour eviter les collisions.

---

*Note ecrite le 2026-12-31 a partir des 4 JSON existants. Aucun run MT5, aucun pod, aucun script modifie.*
