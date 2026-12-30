#!/bin/bash
# Relance automatique des boucles apres reboot (Contabo CVE-2026-137688)
cd /c/EAFarm
sleep 20
nohup bash /c/EAFarm/opt_loop_idx_72b.sh >> /c/EAFarm/boot_loops.log 2>&1 &
nohup bash /c/EAFarm/opt_loop_idx_p2b.sh >> /c/EAFarm/boot_loops.log 2>&1 &
sleep 2
nohup python /c/EAFarm/monitor_long.py >> /c/EAFarm/boot_loops.log 2>&1 &
nohup python /c/EAFarm/pylo_loop.py USA500IDXUSD 39 60 30 >> /c/EAFarm/boot_loops.log 2>&1 &
nohup python /c/EAFarm/pylo_capture.py USA500IDXUSD 33 50 25 >> /c/EAFarm/boot_loops.log 2>&1 &
nohup bash /c/EAFarm/watch_loop.sh >> /c/EAFarm/boot_loops.log 2>&1 &
nohup bash /c/EAFarm/tunnel_watch.sh >> /c/EAFarm/boot_loops.log 2>&1 &
nohup bash /c/EAFarm/compile_watcher.sh >> /c/EAFarm/boot_loops.log 2>&1 &
nohup bash /c/EAFarm/audit_deep_loop.sh >> /c/EAFarm/boot_loops.log 2>&1 &
nohup bash -c 'cd "/c/EAFarm/HISTORY - Copy" && python dashboard/server.py' >> /c/EAFarm/boot_loops.log 2>&1 &
echo "boot_after_reboot $(date) done" >> /c/EAFarm/boot_loops.log
