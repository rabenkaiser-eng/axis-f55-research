#!/bin/bash
cd /c/EAFarm
R=700453
CNT=400262
SPECS=(USA500IDXUSD USATECHIDXUSD EURJPY USA30IDXUSD GBPUSD USDJPY XAUUSD DEUIDXEUR GBRIDXGBP FRAIDXEUR USSC2000IDXUSD)
: "${AXIS_REPO:?dossier du clone}" "${POD_HOST:?}" "${POD_KEY:?}" "${PORT_72:?}" "${PORT_P2:?}"
# R et CNT survivent aux redemarrages (les valeurs ci-dessus ne servent qu au tout premier lancement)
[ -f loop_72.state ] && source loop_72.state
while true; do
  B=$(( (CNT-1) / 3 ))
  SYM=${SPECS[$(( B % ${#SPECS[@]} ))]}
  MODE="wide_${SYM}"
  echo "[$(date '+%F %T')] LOOPB R=$R CNT=$CNT SYM=$SYM" >> opt_factory4_idx_72.log
  python "$AXIS_REPO/scripts/opt_factory4_idx_72.py" $R 15000 $MODE 1 >> opt_factory4_idx_72.log 2>&1
  # funnel : apres la 3e et derniere manche du symbole, jamais en parallele. AXIS_REPO = dossier du clone
  if (( CNT % 3 == 0 )) && mkdir /c/EAFarm/funnel_72.lock 2>/dev/null; then
    ( FUNNEL_PARALLEL=1 python "$AXIS_REPO/scripts/funnel.py" step 72 "$SYM" >> funnel_72.log 2>&1; rmdir /c/EAFarm/funnel_72.lock ) &
  fi
  R=$((R+1)); CNT=$((CNT+1))
  echo "R=$R; CNT=$CNT" > loop_72.state
  sleep 2
done
