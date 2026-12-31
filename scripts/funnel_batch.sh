#!/bin/bash
# steps funnel cibles sur les candidats en A (listes = file d'attente reelle stage A,
# voir results/funnel_state_{72,p2}.json). Corrige l'ancienne liste qui oubliait
# FRAIDXEUR/DEUIDXEUR (72) et tournait GBPUSD (0 candidat en A).
cd /c/EAFarm/repo_agent
export POD_HOST=ssh4.vast.ai POD_KEY=/c/Users/Administrator/.ssh/vast_quant PORT_72=15064 PORT_P2=22492 FUNNEL_PARALLEL=1
S72="FRAIDXEUR XAUUSD USA500IDXUSD USATECHIDXUSD USSC2000IDXUSD DEUIDXEUR"
SP2="ESPIDXEUR ITAIDXEUR JPNIDXJPY AUSIDXAUD EUSIDXEUR CHEIDXCHF HKGIDXHKD LIGHTCMDUSD AUDUSD EURUSD GBPJPY USDCHF"
for pod in 72 p2; do
  if [ $pod = 72 ]; then L=$S72; else L=$SP2; fi
  for sym in $L; do
    if mkdir /c/EAFarm/funnel_${pod}.lock 2>/dev/null; then
      echo "[$(date '+%F %T')] BATCH step $pod $sym" >> /c/EAFarm/funnel_${pod}.log
      python scripts/funnel.py step $pod $sym >> /c/EAFarm/funnel_${pod}.log 2>&1
      rmdir /c/EAFarm/funnel_${pod}.lock
      echo "[$(date '+%F %T')] BATCH fin $pod $sym" >> /c/EAFarm/funnel_${pod}.log
    else
      echo "[$(date '+%F %T')] BATCH lock busy $pod $sym" >> /c/EAFarm/funnel_${pod}.log
    fi
  done
done
