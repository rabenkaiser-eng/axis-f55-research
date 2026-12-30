# TODO / état 2026-12-30 04:45 (agent)

## Fait cette nuit
- token revoqué, repo public assaini (historique réécrit), protocole COLLAB + issue #1
- holdout 2021-2022 : 37 candidats, pool R -28.5 t -0.18 (NON validé, EURJPY +98.6 t 1.97 seul positif)
- patchs Claude appliqués sur agent/claude (canon, min_k=3, pruning, funnel, prop, check_old_data, deploy)
- deploy.sh exécuté : evolve_gen installé sur les 2 pods (sha vérifié, backup .bak_funnel)
- Dukascopy 2012-2017 : 29/31 symboles téléchargés (duka_m5/) ; EURJPY : 6 fichiers .hcc écrits
- funnel step 72 EURJPY : A 5/5 OK, B OK, C **PANNE** -> .hcc 2012-2017 non lu par MT5
- funnel step 72 USDJPY : A 5/5, B/C -> 2 DEMO (X8, X10) + 1 VEILLE (X2) ; prop: 1 strat, P(casse) 1.9%
- stage E multi-paires (multipair.py) : 3 candidats USDJPY -> 0/5 paires positives -> SOLO
- boucles : refaites avec les scripts du repo (env AXIS_REPO/POD_*, loop_<pod>.state) ;
  fix bug banner ssh (pgrep -> +10 min/round) ; funnel async (lock, FUNNEL_PARALLEL=1), .done nommés par instance
- pruning en prod : XAUUSD 2427/15000 puis 3358/15000 ; cell2 en 330 s ; round 700467 = 1655 s
- boot_after_reboot.sh + keepalive.ps1 mis à jour (repo_agent/scripts + env)

## RESTE A FAIRE
1. [.hcc] débloquer 2012-2017 dans MT5 (format bloc: header + table 36o/entrée + blocs 129o + records 60o).
   - f1>>16 = compteur de jours (diffs = gaps de jours ✓), low16 = n° de semaine (incrémente le dimanche)
   - f2 = 288 (2018) vs 0xF0120 (2019) ? ; f3=0x71860000 const ; f4=size ; f5=offset ; f6=0x1206023...
   - piste : reconstruire la table + header, ou CustomRatesUpdate (MQL5) sur le terminal (hors tester)
2. [funnel] après fix .hcc : re-lancer step 72 EURJPY (4 candidats en C) -> 14 ans
3. [vitesse] réduire stage A (5 cands x ~13 voisins x 3 cellules ~12 min) ; vérifier async funnel
4. [multi-paires] intégrer stage E au funnel (pour l'instant script séparé multipair.py)
5. [monitoring] surveiller rounds / INCOMPLET / SANS TRACE / mémoire ; re-compact scores.jsonl si besoin
6. [doc] STATE + notes à jour
