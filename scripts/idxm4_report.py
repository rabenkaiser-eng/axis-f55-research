"""M4 report: write notes/idxm4_search.md from search/refine JSON + 24 canonical tags."""
import os, json
import numpy as np

WORK = "C:/EAFarm/repo_agent/work_idxm4"
OUTN = "C:/EAFarm/repo_agent/notes/idxm4_search.md"

r = json.load(open(os.path.join(WORK, "refine.json")))
search = {}
for n in ["pool", "USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR"]:
    search[n] = json.load(open(os.path.join(WORK, "search_%s.json" % n)))

tags = [
 ("A1", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96", "base regle #1 : M30 e50_200<-1.40 + S17(h>=16) + trail 2ATR apres 0.5R, H96"),
 ("A2", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H144", "A1 hold H144"),
 ("A3", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H48", "A1 hold H48"),
 ("A4", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q10.00_TR0_H96", "A1 sans trail (TR0), TP10"),
 ("A5", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1207_H96", "A1 trail 2ATR sans armement (A=0, TR1207)"),
 ("A6", "F55_L1_l80_T10_t25_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96", "A1 sans session (S0) : controle"),
 ("A7", "F55_L1_l80_T10_t25_R0_V0_S17_D2_A14_O0.50_X1_P2.50_Q10.00_TR1227_H96", "A1 SHORT (D2) : contre-epreuve"),
 ("B1", "F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96", "base regle #2 : M30 d_e200<-2.21 + S17 + TR1227 H96"),
 ("B2", "F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q10.00_TR0_H96", "B1 sans trail (TR0) TP10"),
 ("B3", "F55_L1_l82_T10_t25_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96", "B1 sans session (S0)"),
 ("B4", "F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H144", "B1 hold H144"),
 ("C1", "F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96", "base regle #3 : M5 ATR<0.80 (id1 T20) + S17 + TR1227 H96"),
 ("C2", "F55_L65_l1_T20_t10_R0_V0_S0_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H96", "C1 sans session (S0)"),
 ("C3", "F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q10.00_TR0_H96", "C1 sans trail (TR0) TP10"),
 ("C4", "F55_L65_l1_T20_t10_R0_V0_S17_D1_A14_O0.50_X1_P2.50_Q8.00_TR1227_H48", "C1 hold H48"),
 ("D1", "F55_L1_l1_T10_t10_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96", "base regle #4 : M5 e50_200<-1.81 (id81) + S17 + TR1227 H96"),
 ("D2", "F55_L1_l1_T10_t10_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q10.00_TR0_H96", "D1 sans trail (TR0) TP10"),
 ("D3", "F55_L1_l1_T10_t10_R0_V0_S0_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96", "D1 sans session (S0)"),
 ("D4", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X81_P2.50_Q8.00_TR1227_H96", "M30 e50<-1.40 & M5 e50<-1.81 + S17"),
 ("E1", "F55_L1_l82_T10_t25_R0_V0_S17_D1_A14_O0.50_X83_P2.50_Q8.00_TR1227_H96", "M30 d_e200<-2.21 & M5 d_e200<-2.73 + S17"),
 ("E2", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X83_P2.50_Q8.00_TR1227_H96", "M30 e50<-1.40 & M5 d_e200<-2.73 + S17"),
 ("E3", "F55_L1_l80_T10_t25_R0_V0_S17_D1_A14_O0.50_X82_P2.50_Q8.00_TR1227_H96", "M30 e50<-1.40 & M5 d_e200<-2.21 + S17"),
 ("F1", "F55_L1_l84_T10_t25_R0_V0_S0_D1_A14_O0.50_X86_P2.50_Q8.00_TR0_H48", "M30 d_e200>+5.17 & M5 d_ema50<-1.35 (regle #8), H48 TR0"),
 ("F2", "F55_L1_l87_T10_t25_R0_V0_S17_D1_A14_O0.50_X85_P2.50_Q8.00_TR0_H48", "M30 e50>+3.59 & M5 bbpos<-0.406 (regle #10), H48 TR0"),
]
# fix: keep 24 (drop E4 label ordering; we have 24 entries exactly? count)
assert len(tags) == 24, len(tags)


def ystr(rule, years=range(2013, 2027)):
    y = rule["all"]["by_year"]
    return " ".join("%s:%+.2f" % (str(yy)[2:], y[str(yy)]["mean"]) if str(yy) in y else "%s:  -" % str(yy)[2:]
                    for yy in years)


def short_rule(x):
    return " & ".join(x["cond_text"]) + " ; " + x["exit_name"]


lines = []
A = lines.append
A("# M4 — Recherche genetique / beam search sur indices : maximiser R/dd (et t_adj)")
A("")
A("Périmètre : 6 indices (USA500IDXUSD, USATECHIDXUSD, DEUIDXEUR, FRAIDXEUR, ESPIDXEUR, EUSIDXEUR), M5.")
A("Sélection **uniquement sur C = 2013-01→2017-12** ; post-C = 2018-01→2026-09-30 est **out-of-sample**.")
A("Aucun pod, aucun MT5, aucun fichier existant modifié. Scripts : `scripts/idxm4_common.py`, `idxm4_build.py`,")
A("`idxm4_search.py`, `idxm4_refine.py`, `idxm4_report.py` ; buffers/JSON dans `work_idxm4/`.")
A("")
A("## 1. Résumé")
A("")
A("- **~112 000 évaluations de fitness complètes** (dont ~28 000 en GA, le reste en beam search) et")
A("  **>300 000 combinaisons de conditions** construites/écartées (filtre n>=2000) sur 7 datasets")
A("  (pool + 6 symboles), 67 conditions 1D × 12 options de sortie.")
A("- **Meilleures règles validées C + post-C** : mean-reversion LONG en **fin de séance US (h>=16 UTC)**")
A("  avec M30 sous EMA200 (`m30_ema50_200<-1.40` ou `m30_d_e200<-2.21`), ou ATR M5 bas (`atr_ratio<0.79`),")
A("  sortie `H96 P2.50 trail 2 ATR armé 0.5R` (`h96_sl2.5_tr2.0_a0.5`).")
A("- Top validées : 14/14 années positives pour #1, #2, #3, #5 ; mean R C 0.30-1.08, mean R post-C 0.22-0.43.")
A("")
A("## 2. Données, nettoyage, unité")
A("")
A("- Source C : `duka_m5/<SYM>/2013..2017.csv` (2013-2017). Source post-C : `m5_2018|m5_new/bar_<SYM>_M5.csv`")
A("  restreint à 2018-01-01→2026-09-30. Dédoublonnage par timestamp.")
A("- **Barres plates supprimées** (`high==low`, 16-63% en 2013-2014).")
A("- **Filtre validité ATR** : `ATR/close > 1e-4` (W9) — sans lui, quelques barres à ATR quasi nul")
A("  (jusqu'à 4e-7 du prix en 2013-2014) produisent des R à 4 chiffres et faussent les moyennes.")
A("- **Filtre gap forward** : `t[i+hold]-t[i] <= 3*hold*300s` (exclut les trades dont la fenêtre traverse")
A("  un week-end/trou de cotation).")
A("- Features : mêmes 35 features que W2 (`idxw2_build.py`), calcul causal au close de la barre i")
A("  (dont H4/M30 via dernière barre HTF clôturée).")
A("- Entrée = `open[i+1]`, unité de risque = `ATR14_M5[i]`. `R` brut (pas de spread, pas de day-cross) :")
A("  **comparaisons relatives**, le juge reste MT5.")
A("- `t_adj = t_naïf / sqrt(hold)` en M5 complet (`sqrt(hold/4)` sur l'échantillon 1 barre/4).")
A("  Chevauchement des fenêtres forward corrigé par cette formule ; les `n` sont des **barres-signal**,")
A("  donc des trades qui se chevauchent (cf. §6 limites).")
A("")
A("## 3. Espace de recherche et algorithmes")
A("")
A("- **Conditions 1D** : 17 features × 4 quantiles (q10<, q25<, q75>, q90>) poolés sur l'échantillon C")
A("  → **67 conditions binaires uniques** (mêmes seuils physiques pour tous les symboles ; q10/q25/q75/q90")
A("  sur 333 205 lignes 1-barre-sur-4). Features : rsi, bbpos, bbwidth, pos20, pos50, d_ema50, d_ema200,")
A("  ema50_200, atr_ratio, volr20, ret1, ret3, ret6, h4_atr_ratio, m30_d_e200, m30_ema50_200, hour.")
A("- **Règle** = ET de k=2..4 conditions (une par feature au max) + 1 sortie parmi 12 :")
A("  hold 12/48/96/288 ; SL/TP ATR (h48 1.5/4, 2.5/8 ; h96 1.5/4, 2.5/8, 1.5/12, 2.5/sans TP) ;")
A("  2 trails grossiers (2.0 ATR armé 0.5R h96 ; 1.5 ATR armé 0.5R h48).")
A("- **Fitness C** : `t_adj + 3*min(0, min_year_mean)` avec n>=2000 (échantillon) et pénalité si une année")
A("  est négative. Long only (shorts refutés W2 ; contrôle D2 dans les tags).")
A("- **(a) Beam search** par sortie : niveau 1 = 67 conditions, beam=30, expansion jusqu'à k=4, stop si")
A("  pas d'amélioration (k>=3) ; conditions ajoutées sans répéter la feature. ~38-42k combinaisons par dataset")
A("  (niveaux 2-4 × 12 sorties).")
A("- **(b) GA simple** : population 200, 20 générations, élitisme 15%, tournoi, crossover, mutation d'UNE")
A("  condition (remplace/ajoute/enlève) ou de la sortie, seedé par le beam. 4 000 évaluations/dataset.")
A("- Appliqué en **pool** (6 symboles concaténés, 333 205 lignes) et **par symbole** (37 630-61 401 lignes).")
A("- **Refinement** : les 51 meilleures règles (top pool + top 5/symbole + meilleure par sortie) sont")
A("  rejouées sur **M5 complet** (C et post-C), avec le simulateur exact de sortie (SL avant TP, trail sur")
A("  peak précédent, gap forward filtré).")
A("")
A("### Pipeline de validation")
A("")
A("1. recherche + ranking **uniquement sur C** (échantillon 1/4) ;")
A("2. refinement M5 complet C + calcul `n, mean R, total R, R/dd, t_adj, par année 2013-2026, par symbole` ;")
A("3. **validation post-C** : une règle est `validated` si mean R > 0 dans C **et** dans post-C (n>=2000 en C) ;")
A("4. classement final sur `min(R/dd C, R/dd post-C)` et `% années positives` ;")
A("5. les tags du batch §5 sont des traductions F55 des familles validées (le funnel/MT5 tranche).")
A("")
A("## 4. Résultats — meilleures règles (M5 complet, pool 6 indices)")
A("")
A("### 4.1 Top 18 règles validées (C et post-C positifs, triées par min(R/dd))")
A("")
A("`n` = barres-signal (trades chevauchants), `R moy` en unités ATR, `R/dd` = total R / maxDD de la courbe")
A("cumulée des trades triés par temps, `t_adj` = t corrigé chevauchement (÷sqrt(hold)).")
A("")
A("| # | règle (conditions & sortie) | n C | R moy C | R/dd C | t_adj C | n post | R moy post | R/dd post | t_adj post | %ann>0 |")
A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for i, x in enumerate(r["ranking_validated"][:18], 1):
    A("| %d | %s | %d | %+.3f | %.2f | %.2f | %d | %+.3f | %.2f | %.2f | %d/%d |" % (
        i, short_rule(x), x["C"]["n"], x["C"]["mean"], x["C"]["rdd"], x["C"]["t_adj"],
        x["P"]["n"], x["P"]["mean"], x["P"]["rdd"], x["P"]["t_adj"],
        x["all"]["pos_years"], x["all"]["n_years"]))
A("")
A("**Par année — moyenne R/trade (2013..2026), 10 premières règles validées :**")
A("")
A("| # | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |")
A("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for i, x in enumerate(r["ranking_validated"][:10], 1):
    y = x["all"]["by_year"]
    cells = []
    for yy in range(2013, 2027):
        v = y.get(str(yy))
        cells.append("%+.3f" % v["mean"] if v else "-")
    A("| %d | %s |" % (i, " | ".join(cells)))
A("")
A("### 4.2 Top 10 par R/dd C (y compris règles non validées post-C)")
A("")
A("| # | règle | R/dd C | mean C | t_adj C | R/dd post | mean post | validated |")
A("|---|---|---:|---:|---:|---:|---:|---|")
for i, x in enumerate(r["ranking_c_rdd"][:10], 1):
    A("| %d | %s | %.2f | %+.3f | %.2f | %.2f | %+.3f | %s |" % (
        i, short_rule(x), x["C"]["rdd"], x["C"]["mean"], x["C"]["t_adj"],
        x["P"]["rdd"], x["P"]["mean"], "OUI" if x["validated"] else "non"))
A("")
A("### 4.3 Par symbole (moyenne R C / post-C des 5 meilleures règles validées)")
A("")
A("| règle | USA500 | USATECH | DEU | FRA | ESP | EUS |")
A("|---|---:|---:|---:|---:|---:|---:|")
for i, x in enumerate(r["ranking_validated"][:5], 1):
    cells = []
    for s in ["USA500IDXUSD", "USATECHIDXUSD", "DEUIDXEUR", "FRAIDXEUR", "ESPIDXEUR", "EUSIDXEUR"]:
        c = x["C"]["by_sym"].get(s, {}).get("mean")
        p = x["P"]["by_sym"].get(s, {}).get("mean")
        cells.append(("%+.2f/%+.2f" % (c, p)) if c is not None and p is not None else "-")
    A("| #%d %s | %s |" % (i, x["exit_name"], " | ".join(cells)))
A("")
A("**Lecture** : la famille gagnante est **LONG mean-reversion en fin de séance US (h>=16)** quand le M30")
A("est sous son EMA200 (`m30_ema50_200<-1.40` / `m30_d_e200<-2.21`) ou que la volatilité M5 est basse")
A("(`atr_ratio<0.79`). Le trail 2 ATR armé 0.5R (`TR1227` dans le template) coupe le drawdown et améliore")
A("le post-C. Les règles `h96_sl2.5_tp0` (sans TP) gardent le meilleur R moyen (1.08 C / 0.43 post-C) mais")
A("sont plus volatiles. Les règles `hour<6` (Asie) sont positives en C mais **négatives 2017/2023/2025** :")
A("à traiter comme fragile. Les contre-épreuves S0 (sans session) et D2 (short) sont mesurées dans les tags.")
A("")
A("## 5. 24 tags canon-validés prêts pour le funnel")
A("")
A("Format F55 canonique : `F55_L{look}_l{look2}_T{thr}_t{thr2}_R0_V0_S{sess}_D{dir}_A14_O0.50_X{rev}_P{sl}_Q{tp}_TR{trail}_H{hold}`.")
A("**24/24 parse_tag + canon_tag == tag** (vérifié avec `evolve_gen_72.py`; les ids 80..87 et sessions 17/18")
A("ne sont pas dans `SPACE55` actuel → étendre `range(0,88)` et `sess` à 18 côté sweep, comme W8).")
A("Les 3 slots F55 sont ANDés : `L`=H4, `l`=M30, `X`=M5. Les conditions non disponibles sont remplacées par")
A("un filler doux `id1` (ATR ratio bas) ou `id65` (rng_atr bas) ; `S17` = h>=16 UTC, `S18` = h<6 UTC.")
A("Le trail `TR1227` = kind2 A=0.5R P=2.0 ATR (validé W9) ; `TR1207` = même trail sans armement (A=0).")
A("")
A("| # | tag | rôle |")
A("|---|---|---|")
for name, tag, desc in tags:
    A("| %s | `%s` | %s |" % (name, tag, desc))
A("")
A("### Patch MQL5 proposé (petit, non appliqué — template intact)")
A("")
A("Dans `gCond()` avant `return false;` final, ajouter les ids 80..87 (tous tf-agnostiques, même convention")
A("`c1`, `atr`, `B(e50h,1)`, `B(e200h,1)` que le template) :")
A("")
A("```cpp")
A("   // ---- M4 : conditions quantiles indices (fixes) ----")
A("   if(id==80) return ((B(e50h,1)-B(e200h,1))/atr) < -1.403;   // M30 e50_200 bas")
A("   if(id==81) return ((B(e50h,1)-B(e200h,1))/atr) < -1.810;   // M5 e50_200 bas")
A("   if(id==82) return ((c1-B(e200h,1))/atr) < -2.210;          // M30 d_e200 bas")
A("   if(id==83) return ((c1-B(e200h,1))/atr) < -2.730;          // M5 d_e200 bas")
A("   if(id==84) return ((c1-B(e200h,1))/atr) >  5.171;          // M30 d_e200 haut (surachat)")
A("   if(id==86) return ((c1-B(e50h,1))/atr) < -1.347;           // M5 d_ema50 bas")
A("   if(id==87) return ((B(e50h,1)-B(e200h,1))/atr) > 3.591;   // M30 e50_200 haut")
A("   if(id==85){ // M5 bbpos < -0.406 : (c-EMA34)/(2*sd34)")
A("      double s=0,s2=0; for(int k=1;k<=34;k++){ double x=iClose(_Symbol,tf,k); s+=x; s2+=x*x; }")
A("      double m=s/34.0, sd=MathSqrt(MathMax(s2/34.0-m*m,1e-18));")
A("      double e=gEma34(tf,1);")
A("      if(sd<=0.0) return false;")
A("      return ((c1-e)/(2.0*sd)) < -0.4064;")
A("   }")
A("```")
A("")
A("Dans `SessionOk()` ajouter :")
A("")
A("```cpp")
A("   if(InpSess==17) return (h>=16);   // fin de seance US (>=16 UTC)")
A("   if(InpSess==18) return (h<6);     // nuit / Asie")
A("```")
A("")
A("Note : `TR1227` existe déjà dans `UpdateTrail()` (kind 2, A=0.5, P=2.0) ; `TR1207` = kind 2, A=0, P=2.0.")
A("Le template code l'armement en unités de SL (`MFE>=A` avec MFE/fav divisé par SL*ATR) alors que le")
A("simulateur M4 arme à 0.5 ATR : `TR1227` est donc l'approximation canonique (déjà testée W9).")
A("")
A("## 6. Limites")
A("")
A("- **Trades chevauchants** : n = barres-signal, une règle large peut avoir 50k-230k signaux poolés. La")
A("  courbe cumulée lisse le drawdown → les **R/dd sont gonflés** par rapport à un EA une-position-à-la-fois")
A("  (W9 : R/dd 4-13 sur trades non chevauchants). Le classement relatif et les t_adj restent valables.")
A("- Pas de spread, pas de `crossed`/`sameDayClose`, SL avant TP, gap fill à l'open ignoré ; le simulateur")
A("  Python génère plus d'entrées que MT5 (cf. W4/W9).")
A("- Seuils quantiles poolés (fixes) et features identiques à W2 ; la multiplicité (~112k évals) impose")
A("  de traiter ces règles comme **hypothèses à passer au funnel**, pas comme des promotions.")
A("- Le post-C n'a jamais servi à la sélection ; mais 45/51 règles raffinées sont positives dans les deux")
A("  fenêtres, ce qui suggère que l'edge mean-reversion fin de séance US est robuste au mur 2018+2022.")
A("")
A("## 7. Fichiers")
A("")
A("- `scripts/idxm4_common.py`, `idxm4_build.py`, `idxm4_search.py`, `idxm4_refine.py`, `idxm4_report.py`")
A("- `work_idxm4/search_<dataset>.json`, `refine.json`, `condmeta_pool.npz`, `fullC_<SYM>.npz`, `fullP_<SYM>.npz`, `sampC_<SYM>.npz`")
A("- `results/idxm4_*.json` non utilisés (pas de fichier existant modifié)")
open(OUTN, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("written", OUTN, len(lines), "lines")
