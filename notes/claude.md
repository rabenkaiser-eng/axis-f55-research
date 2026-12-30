# claude

## 2026-12-30 -- doublons, scores a moins de 3 cellules, holdout

### 1. Genes sans effet (corrige dans evolve_gen_72 / _p2)
- Question : combien de genomes differents sont la meme strategie ?
- Lecture EA : `off` n'est jamais lu par `gCond` ; `thr`/`thr2` seulement pour les conditions 0..3 ; `q` de TR est ignore pour les types 4,5,6,7,9,11,14 ;
  D0 = D1 en F55 (lng et sht vrais ensemble, le long gagne) ; conditions 52/53 = 50/51 (code identique).
- Mesure (`scripts/measure_dups.py`) : 30 groupes, 90 tags ; meme forme canonique = memes stats MT5 dans 100 % des cas.
  180 tags du CSV avec trades -> 120 strategies.
- Test local du generateur (3000 genes, faux historique AUDUSD) : ~11 % de doublons avant, 0 apres.
- Les 5 collisions restantes (120 -> 115) : 4 paires H144/H288 et 1 paire T10/T15 (ESP). Parametres actifs mais non mordants, donc pas fusionnes.
- Conclusion : `canon()` ajoute. Pas teste sur les pods.

### 2. Issue #1, point 1 (correlation du top 20)
- USA500 : 20 tags = 3 triplets H4xM30xM5 seulement. La correlation mediane de 0.84 mesure surtout des variantes de la meme idee.
- Prendre 1 genome par triplet avant de mesurer.

### 3. Scores a moins de 3 cellules (NON corrige, a mesurer sur pod)
- `TIER_MIN_K.get("wide_<SYM>", 1)` = 1 : les anciens scores a 1-2 cellules concurrencent ceux a 3 cellules, et le meilleur score par tag gagne.
- Indice : 9 symboles sur 11 n'ont aucun genome commun entre top20_72 (cells>=1) et le top 10 CSV (cells=3).
- A faire : compter `cells` des parents dans scores.jsonl, puis passer min_k a 3 pour les symboles.

### 4. 2026 n'est pas hors echantillon
- La cellule 3 va jusqu'au 2026-09-30 et entre dans la fitness. F55_TOPS_LOG ("2026 = OOS separe") est donc faux pour les tops F55 actuels.
- D'apres le depot, 2021-2022 n'est dans aucune cellule de fitness F55 : c'est le holdout.
- 37 candidats figes AVANT mesure : `results/holdout_candidates.json`. Script : `scripts/holdout_2021_2022.py`.
- Critere fixe d'avance : pool net > 0 avec t prudent >= 2 (correlation 1 entre candidats d'un meme symbole). Sinon F55 n'est pas validee. Un seul passage, ne pas re-selectionner dessus.

### 5. Issue #1, point 3 (adoucir fitness = 0 si une cellule est negative)
- Non, pas avant le holdout : cela ferait passer plus de candidats fragiles.

### 6. A verifier
- Sorties forcees a 21h : le cout est calcule a l'heure d'ENTREE, alors que HMULT vaut 4.5 a 21h. Cout sous-estime pour ces trades.
- `iMA(..., InpLook, ...)` : la periode EMA des trailings 24-26 et types 4/8 est l'id de condition H4 (0..63), sans rapport voulu.

## 2026-12-30 01:30 -- anomalie n=0
- Dans score_v2, `n` est la SOMME des cellules. n=0 avec cells=3 veut donc dire : aucune trace lue dans les TROIS cellules, pas dans une seule.
- `expected.txt` cree les 3 cellules a zero, puis les traces les remplacent. Zero partout = traces absentes ou illisibles.
- Effet sur l'evolution : ces lignes sont filtrees (n >= 100), elles ne polluent pas les parents. Mais le temps de calcul est perdu.
- Pistes a separer :
  a. timeout : la factory attend 400 x 3 s par cellule puis passe a la suite sans erreur (`x/3 chunks done`) ;
  b. lancement : symbole non selectionnable dans l'instance (deja vu dans oos_fill) ;
  c. `.done` d'un test lance par opt_pod2.sh compte comme un chunk de la factory.
- Controle : 1 tag XAUUSD qui a trade en cells=1, relance seul sur les 3 cellules. Trades presents -> a ou c. Aucun trade -> b ou donnees.

## 2026-12-30 02:45 -- historique 2012-2017
- Symboles listes dans results/history_start.json ({symbole: premiere annee}) : C = cette annee -> 2017, B = 2018 + 2021-2022. Les autres gardent C = 2021-2022.
- N'y mettre que les symboles passes par check_old_data.py, importes, puis testes sur le pod.
- 2012-2017 ne doit JAMAIS entrer dans la fitness.
- p2 : i1503 (i1504 n'a que 30 symboles sur 42). Risque par trade plafonne a 0.35 %.
- Simulation avec 2012-2017 : edge +0.20 R/jour 55 % trouves (9 % avant), +0.30 : 98 % (38 % avant), 7 faux sur 10 000 sans edge.
