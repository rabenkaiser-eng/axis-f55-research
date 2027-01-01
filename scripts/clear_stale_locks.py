#!/usr/bin/env python3
"""Watchdog des locks funnel : purge un lock sans processus vivant (stale).

Regle d'audit : ne jamais laisser un lock funnel bloque sans processus.
Un funnel step / holdout / sweep legitime detient TOUJOURS un processeur python
vivant (funnel.py step <pod>, frame_holdout_fx, thr2_sweep, pattern_ab). Un lock
laisse apres un kill -9 / OOM / ssh mort bloque le funnel pour toujours car le
`mkdir` de la boucle echoue silencieusement.

Seuil de securite : on ne purge que si le lock a plus de STALE_MINUTES (30) ET
qu'aucun processeur detenteur n'est visible via wmic. Les deux conditions
doivent etre vraies -> pas de purge d'un lock frais (fenetre mkdir->spawn).

Usage:
  python scripts/clear_stale_locks.py            # purge + rapport
  python scripts/clear_stale_locks.py --dry-run  # rapport seulement
"""
import json, os, subprocess, sys, time

_EXTRA = ["funnel_loop.py", "idx_wlist_sweep.py", "idx_batch_sweep.py", "idx_breakthrough_sweep.py",
          "idx_f56_sweep.py", "idx_bt_refine_sweep.py", "inject_tags_step.py", "requeue_a.py",
          "frame_holdout_fx", "thr2_sweep", "pattern_ab"]
LOCKS = {
    "72": ("C:/EAFarm/funnel_72.lock", ["funnel.py step 72", "funnel_loop.py 72", " 72 W", " 72 A", " 72 B", " 72 C", " 72 C2", "requeue_a.py 72"] + _EXTRA),
    "p2": ("C:/EAFarm/funnel_p2.lock", ["funnel.py step p2", "funnel_loop.py p2", " p2 W", " p2 A", " p2 B", " p2 C", "requeue_a.py p2"] + _EXTRA),
}
STALE_MINUTES = 30


def live_commandlines():
    """Liste des commandlines python vivants (wmic). Vide si wmic indisponible -> on ne purge rien."""
    try:
        p = subprocess.run(
            ["wmic", "process", "where", "name like '%python%'", "get", "commandline"],
            capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    return p.stdout.splitlines()


def holder_alive(clines, patterns):
    if clines is None:
        return None  # wmic indisponible -> on ne tranche pas
    for line in clines:
        if any(pat in line for pat in patterns):
            return True
    return False


def main():
    dry = "--dry-run" in sys.argv
    clines = live_commandlines()
    if clines is None:
        print("wmic indisponible : aucune purge (conservateur)")
        return 1
    now = time.time()
    purged = []
    for pod, (path, holders) in LOCKS.items():
        if not os.path.isdir(path):
            continue
        age_min = (now - os.path.getmtime(path)) / 60.0
        held = holder_alive(clines, holders)
        stale = held is False and age_min > STALE_MINUTES
        status = "STALE (%.0f min, aucun detenteur) -> purge" % age_min if stale else \
                 ("vivant (detenteur)" if held else ("frais (%.0f min, indet." % age_min))
        print("funnel_%s.lock : %s" % (pod, status))
        if stale:
            if not dry:
                try:
                    os.rmdir(path)
                    purged.append(path)
                except OSError as e:
                    print("  echec rmdir %s : %s" % (path, e))
    print("purge : %s" % (purged or "aucune"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
