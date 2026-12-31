# PANNE FRAIDXEUR (et XAUUSD) — "aucun trade" = panne d'infra, pas un résultat

## 0. Correction de l'énoncé

Les 15 candidats `stage == "PANNE"` / `why` contient `"aucun trade sur"` dans
`results/funnel_state_72.json` ne sont **pas** tous FRAIDXEUR en B. Il y a :

- **5 × FRAIDXEUR, stage B** → `PANNE B : aucun trade sur [('2018.03.01','2019.01.01'), ('2021.01.01','2023.01.01')]`
- **10 × XAUUSD, stage A** → `PANNE A : aucun trade sur [('2019.01.01','2021.01.01'), ('2023.01.01','2025.01.01'), ('2025.01.01','2026.09.30')]`

La suite porte sur les 5 FRAIDXEUR (périodes B), mais la cause est la même pour
les 10 XAUUSD (périodes SEL, toutes vides).

## 1. (a) Les runs B ont échoué — ils n'ont pas produit « vraiment 0 trades »

**Preuve 1 — FRAIDXEUR trade bien sur les périodes B.**
Douze candidats FRAIDXEUR ont déjà reçu un verdict B avec des trades
(`funnel_72.log` lignes 410-413 et 1693-1701) : n = 25, 65, 82, 174, puis
130, 218, **151**, 102, 210, 141, 106, 238. L'un d'eux (n=151, t=1.09) est
même passé en C (ligne 1701). Le marché et les données B sont donc valides.

**Preuve 2 — régression d'un run à l'autre sur les mêmes tags.**
Les 5 candidats ont été promus A→B dans la passe de 11:33 le 2026-12-31
(lignes 3260-3262, 3265, 3267). Leurs 3 runs B consécutifs :

| passe (report) | `PANNE FRAIDXEUR` | périodes vides |
|---|---|---|
| 11:33 | ligne 3269 | **seulement 2021-2022** (2018 avait des trades) |
| 11:45 | ligne 3385 | **les deux** périodes |
| 12:10 | ligne 3502 | **les deux** périodes → `fail`=3 → PANNE |

Mêmes tags, même symbole, mêmes périodes, ~12 min d'écart : une période qui
trade à 11:33 (2018) ne peut pas devenir « 0 trade, même pas le CONTROL » à
11:45 sur des données identiques. Seule explication : les runs 2 et 3 n'ont pas
réellement exécuté l'optimisation.

**Preuve 3 — contention pod, cause directe.**
`FUNNEL_PARALLEL=1` est posé dans `funnel_batch.sh` (ligne 4) : le funnel
**saute** sa boucle d'attente de la factory (`runner.run()` ne fait le
`pgrep stagger_run|opt_pod2` que si `FUNNEL_PARALLEL != "1"`). Or la factory
(`opt_loop_idx_72b.sh` → `opt_factory4_idx_72.log`) tournait en continu sur
FRAIDXEUR pendant exactement ces passes :

```
[11:16:12] LOOPB R=700531 ... SYM=FRAIDXEUR   (round 11:17:59, cellules 11:32:26 / 11:36:54 / 11:40:34)
[11:40:57] LOOPB R=700532 ... SYM=FRAIDXEUR   (round 11:42:46, cellules 11:57:40 / 12:02:10 / 12:05:55)
```

Le funnel (même instance MT5 `i1503`, même `AXIS_V5_OPT.ex5`) lance son
`opt_pod2.sh` en concurrence avec le `stagger_run.sh` de la factory → dossier
`traces_funnel` vide → `parse()` renvoie des dicts vides → `go()` lit
`not any(d.values())` → « aucun trade ». C'est une panne d'infra, pas un verdict.

## 2. (b) Faut-il passer « aucun trade » en REJET ? **Non.**

Le code distingue déjà les deux situations, et la vraie « 0 trade du candidat »
est déjà gérée ailleurs :

- **Le candidat ne trade pas mais le CONTROL trade** → `merge(per, c["tag"])`
  renvoie `None` → `merge(...) or void` → `R=0` → `REJET_B`. Ça, c'est le vrai
  « aucun trade » et il est déjà en REJET.
- **Aucun tag (y compris le CONTROL fixe) ne trade** → c'est ce que `go()`
  appelle `"aucun trade sur ..."`. Le CONTROL est déterministe et FRAIDXEUR trade
  sur ces périodes : un dossier de traces vide n'est donc **pas un résultat**,
  c'est une **panne d'exécution**.

Conséquence : passer « aucun trade » en REJET jetterait à la poubelle 5
candidats FRAIDXEUR solides (A : R = 106.9 / 74.6 / 53.5 / 72.2 / 28.8) sans
leur avoir donné un seul test B équitable. Le bon correctif est de traiter
« aucun trade » comme `"manche en cours"` : une panne d'infra **réessayable**
qui **ne consomme pas** le compteur `fail` (donc n'amène jamais à PANNE).

### Patch proposé (funnel.py, `def go`, ~ligne 184)

```diff
         print("PANNE %s : %s" % (sym, err), flush=True)
-        if "manche en cours" not in err:
+        if "manche en cours" not in err and "aucun trade" not in err:
             for c in cs:
                 c["fail"] += 1; c["why"] = err
                 if c["fail"] >= MAX_FAIL: c["why"] = "PANNE " + c["stage"] + " : " + err; c["stage"] = "PANNE"
```

**Limite connue** : ce patch fait réessayer « aucun trade » indéfiniment. Si une
période est *réellement* sans données (gap d'historique), on boucle. Version plus
robuste (à faire plus tard, hors scope ici) : faire remonter par `runner.run()`
l'échec du `opt_pod2.sh` lui-même (code retour / absence du `.done`, comme la
factory le fait avec `/root/opt_pod_*.done`) et lever une exception dédiée —
`go()` la traiterait déjà comme une panne sans `fail++`. « aucun trade » ne
resterait alors que pour un run *propre* qui sort vraiment 0 trace, et là le
REJET (ou l'exclusion du symbole/période) redeviendrait discutable.

## 3. Fichiers / lignes clés

- `results/funnel_state_72.json` — 15 PANNE (5 FRAIDXEUR B + 10 XAUUSD A), `fail`=3, `res` vide ou A seulement.
- `funnel_72.log` — 3269 / 3385 / 3502 (3 PANNE B successives) ; 410-413, 1693-1701 (B FRAIDXEUR avec trades).
- `opt_factory4_idx_72.log` — 3343-3369 : factory FRAIDXEUR 10:53 → 12:05, chevauchant les 3 runs.
- `scripts/funnel.py` — `go()` lignes ~173-188 ; `periods_of()` ; `runner.run()` (attente désactivée si `FUNNEL_PARALLEL=1`).
- `funnel_batch.sh` ligne 4 — `FUNNEL_PARALLEL=1`.
