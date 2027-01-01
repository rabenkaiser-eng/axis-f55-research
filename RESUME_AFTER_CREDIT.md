# Reprise apres credit Vast (etat au 2027-01-01 22:40)

Credit Vast = 0 -> instances 72 (port 15064) et p2 (port 22492) DETRUITES.
Tout le travail local est dans C:/EAFarm (+ repo_agent pousse sur agent/claude, commit 292325b).

## 1. Recreer les 2 instances Vast
- 72 : 72 cores (instance 66977886-like), p2 : 78 Go. Recuperer les nouveaux ports SSH et mettre a jour
  PORT_72 / PORT_P2 (env des scripts).
- Setup MT5 portable : /root/mt5/inst/i1500..i1503 (+i1504), .wpi30..33, Xvfb :96 (xvfb_watch.sh),
  pristine terminal64 6230 + metatester, blocage liveupdate (voir opt_pod2.sh + WINE_MT5_TECH_LOG.md).

## 2. Re-remplir l'historique (CLEAN — pas les .hcc bruts)
- 2012-2017 (indices + FX) : `python fill_history_clean.py <SYMS>` (p2) / `fill_history_clean_72.py` (72)
  -> filtre les barres plates (high<=low, (high-low)/close < 2e-5). IMPORTANT : supprimer d'abord
  les .hcc 2012-2017 des symboles concernes (CustomRatesUpdate n'efface pas les vieilles barres).
- 2018-2026 : m5_2018 / m5_new (bar_<SYM>_M5.csv) via le meme pipeline (AXIS_RATES_FILL2).
- Verifier : ls inst/i1503/Bases/Custom/history/AXBM5<SYM>/2013.hcc..2017.hcc.

## 3. Relancer
- `start_loops2.sh` (factory 72+p2) ; `funnel_loop.sh 72` / `funnel_loop.sh p2` (priorite C).
- File de sweeps : `run_q2_72.sh` / `run_q2_p2.sh` (V -> M1 -> M5 -> M3 -> M4 -> W7 -> W6 -> W3-B -> W4 -> W8 -> W2 -> W1 -> W10)
  -> ATTENTION : 1 seul runner a la fois par pod (lock funnel_<pod>.lock), funnel_loop et sweep se disputent le lock.
- watchdogs : lock_watch.sh, xvfb_watch.sh, wine_watch.sh.

## 4. Ou on en est (verdicts)
- Mur C (2012-2017) des indices : reel meme sur donnees propres — 114 REJET_C retestes -> tous rejetes
  (chiffres changes : USA500 X8 -130->-60, USATECH -205->-51 ; 4-5 VEILLE en +).
- Meilleur candidat indices: ESPIDXEUR L10 X62 R0 (2 fenetres positives, R/dd ~2) ; V batch (InpVolF 2/3)
  sur donnees propres a finir. M1/M2/M3/M4/M5 : tags prets, sweeps a (re)faire sur donnees propres.
- Book DEMO : 29/29 (25 DEMO + 4 DEMO_PROV) — 0 indice.
- Template maitre : fam 55/56/57/58/59/60, gCond 0..150 (dont 72-79, 80-87, 89, 100-112, 120-123, 130-150),
  sessions 0..18, InpVolF 2/3 (pas de sortie de session). Compile 0 erreur.
