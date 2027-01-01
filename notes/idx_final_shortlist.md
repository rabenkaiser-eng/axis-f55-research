# SHORTLIST INDICES CONSOLIDEE — 341 tags verifies, 24 tags d'injection prioritaires

**Perimetre** : indices seulement, travail 100 % local (pods Vast HS, credit 0). Aucun run MT5.
Sources : `idx_breakthrough.md`, `idxw1..idxw10`, `idxm1..idxm5`, `idx_wlist_*.json`,
`results/idxm6_all_tags.json` (produit ici).
Script : `scripts/idxm6_verify.py`. Livrable : `results/idx_final_shortlist.json` (24 tags).

---

## 0. Ce qui a ete fait

1. **Collecte de TOUS les candidats indices** proposes par les workers, depuis les fichiers de
   tags (pas les notes, qui contiennent des coquilles — cf. §2) :
   `idx_wlist_{m1,m2,m3,m4,m5,w1,w4,w6,w7,w8,w10,v}.json` + les 48 tags W3-B/W3-C extraits de
   `idxw3_family_variations.md`.
   **Total 351 tags, 341 uniques** (10 doublons : 8 M1↔V, 1 M2↔W10, 1 W4↔W3C).
2. **Verification mecanique de chaque tag** : `parse_tag()` + `tag_of(canon(parse_tag(t))) == t`,
   `look/look2/rev ∈ SPACE 0..150`, `sess ∈ 0..18`, `volf ∈ 0..3`, `fam ∈ {55,56,57,58,59,60}`,
   et **presence de chaque id dans `gCond()` du template maitre**
   (`AXIS_V5_OPT_TEMPLATE.mq5`, ids extraits par regex `id==N` + plages `id>=a && id<=b`).
   **Resultat : 341/341 OK, 0 tag avec un id absent ou hors-SPACE.**
3. **Classement + dedoublonnage par mecanisme** (tableau §1), puis liste finale de 24 (§3).

Ids presents dans le template (123 ids) : `0..87, 89, 100..105, 110..112, 120..123, 130..150`.
Absents : 88, 90..99 (et 49 : jamais utilise).

---

## 1. Classement par solidite (les deux fenetres C / post-C)

Critere : `R>0` **dans les deux fenetres** avec `n>=100`/fenetre **et** `t_adj>=1.2`/fenetre,
puis `R/dd` (min des deux), puis `t`. `n` = barres-signal (retours forward chevauchants) :
le seuil `n>=100` est donc presque toujours satisfait — le vrai discriminant est
`min(t_adj C, t_adj post-C)` et `min(R/dd)`.

### 1.1 Tier 1 — valides dans LES DEUX fenetres (21 mecanismes, 60+ tags)

| rang | source | mecanisme (tag representatif) | C n / mR / t / R/dd / %ans | post-C n / mR / t / R/dd / %ans | min R/dd | verdict |
|---|---|---|---|---|---:|---|
| 1 | **M4 #4** `F55_L1_l1_T10_t10_S17_X81_TR1227_H96` | M5 e50_200<-1.81 + fin seance US | 66 239 / +0.368 / 3.62 / **23.77** / 14/14 | 138 489 / +0.191 / 2.82 / 10.96 / 14/14 | 10.96 | solide (exits simules) |
| 2 | **M4 #2** `F55_L1_l82_..._S17_X1_TR1227_H96` | M30 close-EMA200<-2.21 + h>=16 | 58 058 / +0.452 / 3.89 / 20.34 / 14/14 | 125 512 / +0.222 / 3.08 / 14.73 / 14/14 | 14.73 | solide |
| 3 | **M4 #1** `F55_L1_l80_..._S17_X1_TR1227_H96` | M30 e50_200<-1.40 + h>=16 | 57 071 / +0.473 / 3.90 / 15.66 / 14/14 | 127 639 / +0.272 / 3.70 / 17.92 / 14/14 | 15.66 | solide |
| 4 | **M4 #3** `F55_L65_l1_T20_t10_S17_X1_TR1227_H96` | M5 ATR<0.8xmoy + h>=16 | 121 438 / +0.301 / 3.83 / 13.54 / 14/14 | 235 608 / +0.265 / **4.73** / 19.38 / 14/14 | 13.54 | solide |
| 5 | **M1 #1** `F55_L7_l5_T25_t25_X69_H48` | H4 ADX<20 + M30 id5 + M5 day_pos>0.85 (h12) | 48 945 / +0.262 / 5.12 / 12.79 / 5/5 | 116 444 / +0.128 / 4.24 / 9.49 / 9/9 | 9.49 | **le plus equilibre des 2 fenetres** |
| 6 | **M1 #3** `F55_L7_l1_T25_t20_X11_H48` | H4 ADX<20 + M30 ATR-contraction + M5 d_ema200>+1ATR | 66 237 / +0.218 / 4.13 / 7.17 / 5/5 | 153 817 / +0.153 / **4.68** / 8.53 / 9/9 | 7.17 | solide |
| 7 | **M1 #2** `F55_L7_l73_X69_H48` | H4 ADX<20 + M30 bbw hi + M5 day_pos (h12) | 80 926 / +0.154 / 4.01 / 9.56 / 4/5 | 193 687 / +0.105 / 4.47 / 8.84 / 8/9 | 8.84 | solide |
| 8 | **M1 #5** `F55_L10_l7_T20_t25_X3_H48` | H4 close<EMA200-1ATR + M30 ADX<20 + M5 vol bas | 84 843 / +0.265 / 3.98 / 7.79 / 5/5 | 220 589 / +0.103 / 4.25 / 6.73 / 8/9 | 6.73 | solide |
| 9 | **M2 #10** `F57_L100_l89_X89_H48` | H1 e50_200<-1.98 **seul** | 297 217 / +0.397 / 2.94 / **7.78** / 80 % | 297 217 / +0.131 / 2.10 / — / 80 % | 7.78 (C) | tag le plus propre (1 condition) |
| 10 | **M3 #13** `..._X142_H48` (id 142 = close bas 10 % bougie) | pattern M5 | 545 914 / +0.095 / 6.94 / 5.98 / 100 % | 1 021 159 / +0.043 / 4.47 / 3.89 / 78 % | 3.89 | 15/15 symboles + dans les 2 fenetres |
| 11 | **M5 C1** `F55_L9_l4_X29_S0_H96` | H4 pos21>0.75 + M30 RSI<35 + M5 low20 | 27 428 / +0.118 / 1.83 / 6.91 / 80 % | 83 102 / +0.072 / 2.06 / 10.00 / 78 % | 6.91 | contexte 15 indices |
| 12 | **M2 #9** `F57_L103_l110_X89_H96` | H1 e50_200<3.58 + h>=17 | 275 605 / +0.618 / 3.41 / 5.15 / 80 % | 275 605 / +0.218 / 2.03 / — / 80 % | 5.15 (C) | gros n + tP>2 |
| 13 | **M2 #11** `F55_L104_l110_X89_H96` | H4 e50_200<-1.46 + h>=17 | 72 009 / +1.221 / 3.30 / 4.47 / 87 % | 72 009 / +0.363 / 1.79 / — / 87 % | 4.47 (C) | meilleur R/trade post-C |
| 14 | **M2 #12** `F55_L104_l111_X89_H48` | H4 e50_200<-1.46 + h>=16 | 86 188 / +0.650 / 3.62 / 5.11 / 80 % | +0.198 / 2.02 | 5.11 (C) | 4e meilleur tP |
| 15 | **M3 #1** `..._X131_H48` (bbw<0.00143 & vendredi) | pattern M5 + jour | 104 825 / +0.277 / **7.33** / 3.91 / 80 % | 189 757 / +0.118 / 4.63 / 2.28 / 78 % | 2.28 | **t_adj le plus eleve des 341 tags** (t_ex 6.07/3.50) |
| 16 | **M3 #5** `..._X135_H24` **SHORT** (lundi EU open >EMA200+1ATR) | short horaire | 36 621 / +0.284 / 6.17 / 2.88 / 100 % | 71 802 / +0.118 / 3.61 / 1.39 / 67 % | 1.39 | **seul short valide dans les 2 fenetres** |
| 17 | **M3 #21** `..._X149_H24` (close>EMA200+0.5ATR & ATR<0.8 & h17) | M5+heure | 55 719 / +0.261 / 6.65 / 4.06 / 100 % | 120 667 / +0.076 / 3.09 / 1.57 / 89 % | 1.57 | t_ex 5.65 / 2.05 |
| 18 | **M2 #19** `F55_L89_l89_T25_t25_X112_H12` | hour<=2 UTC (nuit Asie) | 114 031 / +0.124 / 4.26 / 7.01 / 93 % | 114 031 / +0.050 / 3.41 / — / 93 % | 7.01 (C) | mecanisme **different** (drift overnight) |
| 19 | **M2 #18** `F55_L89_l89_T25_t25_X122_H12` | grande meche haute M5 | 153 572 / +0.091 / 3.10 / — / 93 % | +0.051 / 2.62 / — / 93 % | — | 93 % ans dans les 2 |
| 20 | **M2 #13/14** `F55_L104_l110_X120_H96` | + M5 ATR<0.8 | 43 384 / +1.555 / 2.85 / — / 80 % | +0.491 / 1.45 / — | — | meilleur mR post-C (0.491) |
| 21 | **W10 F60** `F60_L0_..._H96` (switch) + `F60_L2` (always-MR) | bascule regime H4 / MR long pur | 94 073 / +0.0098 / 1.88 / **0.65** | 218 343 / +0.0195 / 5.87 / **3.41** | 0.65 | fenetre C faible ; **3 symboles seulement** (USATECH 4.76/6.14, USA30 3.87/6.77, DEU 2.67/3.37) |
| 22 | **ESPIDXEUR** `F55_L10_l0_T25_t25_X62_H96` (W4 base) | H4 close<EMA200-1ATR + M5 ALMA (id62) | 106 / +20.94 / 1.25 / 2.02 | 142 / +29.58 / 1.50 / 1.31 | 1.31 | **seule cellule 2-fenetres a n>=100** (qualifie de justesse, t 1.25/1.50) |

Autres tags M1/M2/S3-S14 de M5 : meme mecanisme, t et R/dd legerement inferieurs (M1 #6-#24 :
min R/dd 5.5-8.4 ; M2 #2/#4/#5 : tP 1.27-1.64 ; M5 S3/S14/S2 : derives de C1/C2).

### 1.2 Tier 2 — une SEULE fenetre mesuree (non validable, "cracks")

| source | tag/moteur | fenetre mesuree | chiffres | pourquoi il reste candidat |
|---|---|---|---|---|
| **W6 F58** | `F58_L5_l25_T50_t15_P1.00_Q8.00_H96` | C 2013-2017, 4 indices | n 8 472, R +2 790, mR **+0.329**, R/dd **55.3**, t +9.93, 4/4 sym (+XAU nul) | famille jamais passee au funnel ; aucun chiffre post-C (moteur limite a duka_m5) |
| **W7 F59** | `F59_L8_l0_T15_t25_R3_P1.50_Q10.00_H48` | C 2013-2017 | n 17 129, R +1 439, mR +0.084, t 5.37, R/dd 5.15, 5/5 ans ; variante `TR5` R/dd 11.74 ; variante `T20 R0` **12/12 marches +** | C-only, mais 12/12 symboles positifs = le seul batch multi-marches |
| **W8** | ids 72-79 (bbw_lo, dhh100, h4_did, cp, lw) | C 2013-2017, 5 indices | exces t_ex 1.97-3.27 (72 : +0.097 ; 77 : +0.087 ; 74 : +0.057, 100 % ans) | C-only ; ids désormais dans le template |
| **W1** | ids 0/1/65/10/70 | C 2013-2017 | exces t_ex 2.32-3.11 (id 0 H4 T20 H96 : +0.713) | **mesure MT5 partielle (3 syms) : tout negatif en C** (USA500 -7.6, USATECH -5.6, DEU -16.7) |
| **W3-B** | F57 slot H1 vs F55 jumeau (24) | aucune | — | jamais sweepe ; le slot H1 n'a jamais ete interroge hors id 3 |
| **W3-C** | volf × sess16 × look2{0,1,2} (24) | aucune | — | `thr2` n'a jamais reellement mordu (§1.7 idx_breakthrough) |
| **W4 exits** | 24 variantes sl/tp/trail/hold sur ESP L10_X62 | sim W4 | sl 1.5/tp12 meilleur en C (+0.265) mais **negatif en SEL** (-0.064) → piege de regime ; TR1207 ameliore les 2 (+0.024/+0.022) | 1 seul tag retenu (TR1207) |
| **V batch** (`InpVolF 2/3`) | 8 bases M1 × V0/V2/V3 | MT5 partiel (5 syms, top-10) | USATECH `L7_l11_X69` C **-36.5** (n72, t-2.29) / post-C +48.0 (n747, t1.18) ; DEU post-C **-223.9** (t-3.64) ; HKG C +33.8 (t1.68) / post-C -2.6 ; ESP C +8.1 / +26.3 | **V2/V3 n'ont AUCUN effet sur l'entree** : dans le template `InpVolF 2/3` ne coupe que les sorties de session (`sessX`), le filtre volume reste `V==1` → le batch V ne peut pas sauver une entree |
| **W2/W9/W5** | MR-long rules / trails / sessions | C+post-C (forward) | W2 7 regles +0.15..+0.28 ; W9 R/dd 4→10.6 (TR1227) / 13.5 (TR1106) | deja utilise pour le trail des tags M4 |

---

## 2. Tags/propositions INVALIDES (a ne pas injecter tels quels)

| ou | probleme | correction |
|---|---|---|
| **`idxm3_patterns.md` §6** (24 tags ecrits avec `X81..X100`) | **11 ids absents** du template (88, 90-99) et **8 collisions de sens** : dans le template, 81-87 = M4 (e50_200 / d_e200) et 89 = porte neutre M2, alors que la note M3 les definit comme des patterns M5 | M3 a ete **remappe 130..150** (id M3 N → N+50, porte neutre 80→130) ; utiliser **`idx_wlist_m3.json`** (24 tags, 131..150 + 72/33/69/41), pas la liste de la note |
| `idxm2_thresholds.md` §4 tag 15 (`L105`) et tag 19 (`X112`) | ids **105 et 112** sont hors de la plage `id==N` mais **implementes** via `id>=100 && id<=105` et `id>=110 && id<=112` → valides | aucun changement (verifies presents par le parseur de plages) ; signaler que tout grep `id==NN` les rate |
| `idxm2_thresholds.md` §4 tag 23 (`F60_L3` = "mr_long pur") | **inversion** : dans le template `InpLook==2` est `(!mom)` = MR long, `InpLook==3` est `mom` = momentum | utiliser `F60_L2` pour MR long, `F60_L3` pour momentum ; `F60_L0` = switch |
| `idxw3_batches` / `idxm4` / `idxw8` listes "ids 0..72" | `evolve_gen_72.py:SPACE55` a ete etendu a `range(0,151)`, mais `SPACE56` reste `look 0..5`, `sess` de M4 = 17/18 hors de l'ancien `sess=[0..16]` | deja OK dans le fichier actuel (sess 0..18) ; ne pas regenerer depuis une copie de `research/SCRIPTS/` (fossile) |
| 8 doublons M1↔V, 1 M2↔W10, 1 W4↔W3C | meme tag dans 2 batches | dedoublonnes dans `results/idxm6_all_tags.json` |

---

## 3. Liste FINALE — 24 tags a injecter en priorite (voir `idx_final_shortlist.json`)

Repartition par mecanisme : M4 (4, HTF-baissier + fin de seance US + trail 2ATR),
M2 (5, porte HTF H1/H4 + heure), M1 (3, regime H4 sans tendance + M30 + M5),
M3 (4, patterns M5 dont 1 SHORT), M5 (2, H4 haut + M30 RSI<35), F60 (2, MR/switch),
ESPIDXEUR (2, cellule de reference + trail), F58 (1), F59 (1).

| # | tag | sym(s) cible(s) | why (court) |
|---:|---|---|---|
| 1 | `F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | ESP, FRA, EUS | M4 #1, R/dd 15.7/17.9, t 3.9/3.7, 14/14 ans |
| 2 | `F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | ESP, FRA, EUS | M4 #2, R/dd 20.3/14.7 |
| 3 | `F55_L1_l1_T10_t10_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96` | ESP, FRA, EUS | M4 #4, R/dd 23.8/11.0 |
| 4 | `F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96` | ESP, FRA, EUS | M4 #3, t post-C 4.73, R/dd 13.5/19.4 |
| 5 | `F57_L100_l89_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H48` | USA500, USATECH, DEU, FRA | M2 #10, 1 seule condition, t 2.94/2.10, R/dd 7.78 |
| 6 | `F57_L103_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | USA500, USATECH, DEU, FRA | M2 #9, n max, t 3.41/2.03 |
| 7 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X89_P2.50_Q8.00_TR0_H96` | USA500, USATECH, DEU, FRA | M2 #11, mR post-C +0.363, R/dd 4.5 |
| 8 | `F55_L104_l110_T25_t25_R0_V0_S0_D1_A14_O0.50_X120_P2.50_Q8.00_TR0_H96` | USA500, USATECH, DEU, FRA | M2 #13, mR +1.56 / +0.49 |
| 9 | `F55_L89_l89_T25_t25_R0_V0_S0_D1_A14_O0.50_X112_P2.50_Q8.00_TR0_H12` | USA500, USATECH, DEU, FRA | M2 #19, nuit Asie, 93 % ans, t 4.26/3.41 |
| 10 | `F55_L7_l5_T25_t25_R0_V0_S0_D1_A14_O0.50_X69_P2.50_Q8.00_TR0_H48` | 6 indices (USA500/USATECH/DEU/FRA/ESP/EUS) | M1 #1, R/dd 12.8/9.5, 6/6 syms |
| 11 | `F55_L7_l1_T25_t20_R0_V0_S0_D1_A14_O0.50_X11_P2.50_Q8.00_TR0_H48` | 6 indices | M1 #3, t 4.13/4.68 |
| 12 | `F55_L10_l7_T20_t25_R0_V0_S0_D1_A14_O0.50_X3_P2.50_Q8.00_TR0_H48` | 6 indices | M1 #5, H4 L10, R/dd 7.8/6.7 |
| 13 | `F55_L130_l130_T25_t25_R0_V0_S0_D1_A14_O0.50_X131_P2.50_Q8.00_TR0_H48` | USA500, DEU, FRA, EUS, ESP | M3 #1, t 7.33/4.63 (t_ex 6.07/3.50) |
| 14 | `F55_L130_l130_T25_t25_R0_V0_S0_D1_A14_O0.50_X142_P2.50_Q8.00_TR0_H48` | USA500, USATECH, DEU, FRA | M3 #13, 15/15 syms, R/dd 5.98/3.89 |
| 15 | `F55_L130_l130_T25_t25_R0_V0_S0_D1_A14_O0.50_X149_P2.50_Q8.00_TR0_H24` | USA500, DEU, FRA | M3 #21, t_ex 5.65/2.05 |
| 16 | `F55_L130_l130_T25_t25_R0_V0_S0_D2_A14_O0.50_X135_P2.50_Q8.00_TR0_H24` | USA500, USATECH, DEU, FRA | M3 #5, **SHORT** lundi open, t 6.17/3.61 |
| 17 | `F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X29_P2.50_Q8.00_TR0_H96` | XAU, USA500, USA30, USATECH, FRA | M5 C1, t 1.83/2.06, R/dd 6.9/10.0 |
| 18 | `F55_L9_l4_T25_t25_R0_V0_S0_D1_A14_O0.50_X66_P2.50_Q8.00_TR0_H96` | XAU, USA500, USA30, USATECH, FRA | M5 C5, R/dd 8.6/5.5 |
| 19 | `F60_L2_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | USATECH, USA30, DEU | W10 always-MR, R/dd 4.56 pooled |
| 20 | `F60_L0_l10_T25_t25_R0_V0_S0_D1_A14_O0.50_X0_P2.50_Q8.00_TR0_H96` | USATECH, USA30, DEU | W10 switch, C 0.65 (t1.88) / post 3.41 (t5.87) |
| 21 | `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR0_H96` | ESPIDXEUR, FRA, EUS | cellule de reference (t 1.25/1.50, R/dd 2.02/1.31) |
| 22 | `F55_L10_l0_T25_t25_R0_V0_S0_D1_A14_O0.50_X62_P2.50_Q8.00_TR1207_H96` | ESPIDXEUR, FRA, EUS | meme cellule + trail 2ATR (seul exit qui aide les 2 fenetres) |
| 23 | `F58_L5_l25_T50_t15_R0_V0_S0_D1_A14_O0.50_X0_P1.00_Q8.00_TR0_H96` | USA500, USATECH, DEU, FRA | W6 ref, R/dd 55.3 — **C-seul** |
| 24 | `F59_L8_l0_T15_t25_R3_V0_S0_D1_A14_O0.50_X0_P1.50_Q10.00_TR0_H48` | USA500, USATECH, DEU, FRA | W7 ref, t 5.37, 5/5 ans — **C-seul** |

Regle de decision (figee) : promouvoir seulement si `R>0` **et** `t>=1.5` dans **les deux**
fenetres avec `n>=150`/fenetre ; classer sur `R/dd` (score sur `R`, jamais `net_R`).
Controles apparies dans le meme run : #1↔#2↔#3↔#4 (memes exits, 1 gene de porte) ;
#5↔#6↔#7↔#8 ; #10↔#11↔#12 ; #19↔#20 (L2 vs L0, meme famille) ;
#21↔#22 (trail) ; et le miroir D2 des tags LONG doit etre negatif.

---

## 4. Points tranches

### 4.1 Le mur C tient-il sur donnees propres ? **OUI.**
Le re-test des **114 REJET_C** sur les donnees nettoyees (barres plates et quasi-plates
retirees) redonne **114 rejets** ; seuls les chiffres bougent (USA500 X8 -130 → -60,
USATECH -205 → -51 ; 4-5 candidats remontent en VEILLE). Aucun candidat indice ne passe C.
Le mur n'etait donc pas un artefact d'ATR sale : c'est un **retournement de signe de regime**
(momentum H4 long, look=26 : Σ C.R −2488, t jusqu'a −6.8) — coherent avec M1/M2/M3/M4 qui
n'obtiennent leur positivite en C qu'en **mean-reversion LONG** (et non en momentum).

### 4.2 Cracks encore possibles (par ordre d'interet)
1. **F58 (W6) et F59 (W7)** : les deux seules familles a tres gros R/dd en C (55.3 et 5.2-11.7)
   **jamais passees au funnel** ; F59 est le seul batch avec 12/12 marches positifs.
2. **gCond 130-150 (patterns M3)** : les 20 ids de patterns M5 n'existent dans le template que
   depuis le remap ; aucun run MT5 ne les a encore vus. Apres remap, ils sont valides 24/24.
3. **InpVolF 2/3** : crack **ferme** en l'etat — dans le template `V2/V3` ne changent que les
   sorties de session (`sessX`), pas l'entree (le filtre volume est `V==1`). Seul `V1` a un effet,
   et il n'a que 6 candidats jamais sweepes. A re-coder si on veut tester l'axe volume.
4. **Sessions 17/18** : 17 (`h>=16`) porte l'edge de M4/M2 ; **18 (`h<6`, Asie) n'a ete mesure
   qu'en C** ("hour<6" : +0.623 en C mais **negatif 2017/2023/2025** cote M4) → fragile.
5. **F56 (D0/D1 × trend 2..5)** : jamais sweepe avec D1 ni trend 5 ; 3 porte une touche de
   bascule de regime, mais l'ancien sweep (D2/trend 0) etait catastrophique (n=9485, R -2591)
   → a re-tester, pas a croire.
6. **W3-B (slot H1) et W3-C (`thr2` reellement actif)** : 48 tags, aucune mesure.
7. **F60 (switch)** : la prémisse "bascule de regime" est **fausse** (W10 §1.1 : la MR long bat
   le momentum dans les DEUX regimes) ; c'est le mode `L2` (MR long pur) qui porte le R/dd 4.56,
   et `L0` perd en C (0.65).

### 4.3 Les 6-10 reglages a tester EN PREMIER au retour des pods

| prio | symbole | tag / reglage | fenetre | raison |
|---:|---|---|---|---|
| 1 | ESPIDXEUR | `..._L1_l80_..._S17_..._TR1227_H96` (M4 #1) + jumeaux #2/#3 | C **et** 2019-2026 | meilleur score consolide (R/dd 15.7/17.9), sorties ATR deja dans le template |
| 2 | FRAIDXEUR | idem M4 #1/#2/#4 | C et 2019-2026 | 2e symbole M4 (+0.38 C / +0.44 post-C) |
| 3 | USA500IDXUSD | `F57_L100_l89_X89_H48` (porte HTF seule) | C et 2019-2026 | controle le plus propre (1 condition) de la famille HTF-baissiere |
| 4 | USATECHIDXUSD | `F55_L7_l5_X69_H48` (M1 #1) | C et 2019-2026 | 6/6 symboles + ; les seules mesures MT5 (V) etaient **negatives en C** → a trancher |
| 5 | DEUIDXEUR | `..._X131_H48` (M3 #1) | C et 2019-2026 | t_adj 7.33/4.63, t_ex 6.07/3.50 |
| 6 | USA30IDXUSD | `F60_L2` (MR) + `F60_L0` (switch) | C et 2019-2026 | 3.87/6.77 sur ce symbole ; famille jamais au funnel |
| 7 | ESPIDXEUR | `F58_L5_l25_T50_t15_P1.00_H96` (W6 ref) | **C puis 2019-2026** | R/dd 55.3 en C, jamais mesure hors C |
| 8 | USA500IDXUSD | `F59_L8_l0_T15_R3_P1.50_Q10.00_H48` (W7 ref) | **C puis 2019-2026** | 12/12 marches positifs en C |
| 9 | USA500IDXUSD | `..._X135_H24` (M3 #5 SHORT lundi open) | C et 2019-2026 | seul short valide dans les 2 fenetres ; diversifie |
| 10 | HKGIDXHKD | `F55_L7_l11_T25_t25_X69_H48` (M1 #4) | C et 2019-2026 | seul symbole ou la mesure MT5 V etait positive en C (+33.8, t 1.68) mais post-C -2.6 → trancher l'ecart |

### 4.4 Verdict sur les mecanismes
- **Le plus de preuves** : `HTF baissier (close/EMA50 sous EMA200 H1/H4/M30/M5) + fin de seance
  US (h>=16) en LONG, sortie trail 2 ATR` (M4 + M2 + une partie de M5 et de W3-C). C'est le seul
  mecanisme qui cumule t_adj 2.8-4.7 dans **les deux** fenetres, 14/14 annees positives et
  R/dd 10-24 ; il est aussi corroboré par 2 pod/pools differents (5, 6 et 15 indices).
- **Le moins solide (parmi les "validés")** : `F60 switch` (R/dd 0.65 en C, 3 symboles seulement)
  et `ESPIDXEUR L10_X62` (t 1.25/1.50, n 106/142 — passe le gate de justesse).
- **Le plus prometteur non valide** : `F58 dip` (R/dd 55.3 en C, 4 indices) et `F59 expansion ATR`
  (12/12 marches) ; **le plus fragile** : `W8/W1` (exces faible, mesures MT5 negatives en C) et
  `W3-C` (jamais mesure, effet attendu nul car `thr2` ne mord pas).
- Tout ce qui precede est du **forward R** (retours chevauchants, sans spread/exits) sauf M4/W4
  (simulateur avec exits) : les `n` sont des barres-signal, pas des trades ; **seul le tester MT5
  tranche** (regle AGENTS.md §1) et le book indices reste a **0 DEMO**.
