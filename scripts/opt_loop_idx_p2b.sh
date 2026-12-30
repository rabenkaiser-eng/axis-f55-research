#!/bin/bash
cd /c/EAFarm
R=500512
CNT=400231
SPECS=(EURUSD XAGUSD LIGHTCMDUSD BRENTCMDUSD COPPERCMDUSD AUSIDXAUD ESPIDXEUR ITAIDXEUR NLDIDXEUR EUSIDXEUR CHEIDXCHF JPNIDXJPY HKGIDXHKD AUDUSD USDCAD USDCHF NZDUSD EURGBP GBPJPY NZDJPY)
while true; do
  B=$(( (CNT-1) / 3 ))
  SYM=${SPECS[$(( B % ${#SPECS[@]} ))]}
  MODE="wide_${SYM}"
  echo "[$(date '+%F %T')] LOOPB2 R=$R CNT=$CNT SYM=$SYM" >> opt_factory4_idx_p2.log
  python opt_factory4_idx_p2.py $R 15000 $MODE 1 >> opt_factory4_idx_p2.log 2>&1
  R=$((R+1)); CNT=$((CNT+1))
  sleep 2
done
