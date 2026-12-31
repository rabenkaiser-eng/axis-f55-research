# Parse vide — USATECHIDXUSD 2012-2018, run 16:42:35 (473 s, 25 tags)

## Cause exacte

Le parse vide n'est **pas** un problème de répertoire (`traces_funnel` vs `traces`).
La chaîne est :

1. Le collector a tourné et a trouvé **0 résultat** :
   `collected i1503 0 res funnel` (ligne juste après `16:42:35 ... duree=473s`
   dans `/root/opt_pod.log`).
2. `opt_collect2.py` écrit bien dans `/root/mt5/traces_funnel` :
   `T = "/root/mt5/traces" + (("_" + TDIR) if TDIR else "")`, et `TDIR=funnel`
   est passé par `opt_pod2.sh` (`"${TDIR:-}"`). Le suffixe `res funnel` du log le
   confirme. Donc l'hypothèse "écrit dans `traces`" est **réfutée**.
3. `funnel_pod.py::parse()` lit `/root/mt5/traces_funnel/*.txt`. Comme le
   collector n'a rien écrit (0 fichier avec au moins une ligne `V5TRADE`),
   `traces_funnel` est vide et `parse()` retourne `{}` — comportement correct.
   (Vérifié : `parse traces_cmpd` sur 45 fichiers retourne bien des stats.)

## Pourquoi 0 res

Le terminal a tourné 473 s mais **n'a lancé aucun passe d'optimisation** : après
le run, il ne reste ni dossier `Tester/Agent-*` ni `res_*.txt` dans `i1503`
(`find ... -name 'res_*.txt'` → 0). Le dispatcher d'agents du tester MT5 ne
démarre pas de façon intermittente sous wine (le log terminal montre
`IPC failed to initialize` / `Terminal IPC dispatcher not started`).

Le même job (25 tags, 2012.03.01–2018.01.01) le prouve par sa dispersion :

| heure | duree | res |
|---|---|---|
| 13:10:23 | 900 s (timeout) | 0 |
| 13:26:28 | 900 s (timeout) | 0 |
| 14:08:26 | 900 s (timeout) | 0 |
| 13:45:57 / 13:51:41 / 16:28:32 / 16:33:35 | 3 s | 0 |
| 16:27:46 | 145 s | **25** |
| 16:42:35 | 473 s | 0 |

C'est la panne intermittente du terminal (dispatcher/wine), pas un bug de
`funnel_pod.py`. `parse()` n'est que le symptôme : il voit un dossier vide.

## Patch minimal

La correction est la boucle de retry dans `funnel.py::run()` : rejouer tout le
run opt tant que le parse est vide. Elle est **déjà appliquée** (fichier actuel,
= `funnel.py.bak_retry` 17:42) ; la version qui a tourné à 16:42
(`funnel.py.bak_panne`, 14:30) n'avait pas de retry — un seul essai → vide.

```diff
--- a/scripts/funnel.py
+++ b/scripts/funnel.py
@@ run()
         out = {}
         for k, (d1, d2) in enumerate(periods):
-            self.sh("rm -rf /root/mt5/traces_funnel && mkdir -p /root/mt5/traces_funnel")
-            self.sh("TDIR=funnel bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -1" % (sym, d1, d2, len(tags) - 1, inst, wpi, disp))
-            out[k] = self.pod_py("parse", "traces_funnel")
+            r = {}
+            for att in range(3):
+                self.sh("rm -rf /root/mt5/traces_funnel && mkdir -p /root/mt5/traces_funnel")
+                self.sh("TDIR=funnel bash /root/mt5/opt_pod2.sh AXBM5%s %s %s 0 %d %s %s %s 2>&1 | tail -1" % (sym, d1, d2, len(tags) - 1, inst, wpi, disp))
+                r = self.pod_py("parse", "traces_funnel")
+                if any(bool(x) for x in r.values()): break
+                time.sleep(15)
+            out[k] = r
         return out
```

## Durcissement recommandé (optionnel)

Le `| tail -1` ne capture rien d'utile : la ligne `collected ... N res` du
collector part dans `/root/opt_pod.log` (via `>>`), pas sur stdout. Faire
remonter ce compteur permettrait de distinguer « terminal en panne (0 res) »
d'un « aucun trade » réel, et de logger/retryer sur 0 res explicitement plutôt
que de s'en remettre au parse vide.

Attention aussi : `run()` utilise un répertoire fixe (`traces_funnel`) et une
instance fixe (`i1503`) ; deux invocations concurrentes de `pattern_ab.py` /
`funnel.py step` sur le même pod s'écrasent mutuellement (`rm -rf` du dossier
partagé + `pkill -9` du terminal partagé), ce qui produit les sorties en 3 s et
peut effacer un bon run avant son parse.
