#!/bin/bash
cd /c/EAFarm
R=500512
CNT=400231
SPECS=(EURUSD XAGUSD LIGHTCMDUSD BRENTCMDUSD COPPERCMDUSD AUSIDXAUD ESPIDXEUR ITAIDXEUR NLDIDXEUR EUSIDXEUR CHEIDXCHF JPNIDXJPY HKGIDXHKD AUDUSD USDCAD USDCHF NZDUSD EURGBP GBPJPY NZDJPY)
: "${AXIS_REPO:?dossier du clone}" "${POD_HOST:?}" "${POD_KEY:?}" "${PORT_72:?}" "${PORT_P2:?}"
# R et CNT survivent aux redemarrages (les valeurs ci-dessus ne servent qu au tout premier lancement)
[ -f loop_p2.state ] && source loop_p2.state
while true; do
  B=$(( (CNT-1) / 3 ))
  SYM=${SPECS[$(( B % ${#SPECS[@]} ))]}
  MODE="wide_${SYM}"
  echo "[$(date '+%F %T')] LOOPB2 R=$R CNT=$CNT SYM=$SYM" >> opt_factory4_idx_p2.log
  python "$AXIS_REPO/scripts/opt_factory4_idx_p2.py" $R 15000 $MODE 1 >> opt_factory4_idx_p2.log 2>&1
  # funnel : apres la 3e et derniere manche du symbole, jamais en parallele. AXIS_REPO = dossier du clone
  if (( CNT % 3 == 0 )) && mkdir /c/EAFarm/funnel_p2.lock 2>/dev/null; then
    ( FUNNEL_PARALLEL=1 python "$AXIS_REPO/scripts/funnel.py" step p2 "$SYM" >> funnel_p2.log 2>&1; rmdir /c/EAFarm/funnel_p2.lock ) &
  fi
  R=$((R+1)); CNT=$((CNT+1))
  echo "R=$R; CNT=$CNT" > loop_p2.state
  sleep 2
done
