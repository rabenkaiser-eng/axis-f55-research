#!/bin/bash
cd /c/EAFarm
R=700453
CNT=400262
SPECS=(USA500IDXUSD USATECHIDXUSD EURJPY USA30IDXUSD GBPUSD USDJPY XAUUSD DEUIDXEUR GBRIDXGBP FRAIDXEUR USSC2000IDXUSD)
while true; do
  B=$(( (CNT-1) / 3 ))
  SYM=${SPECS[$(( B % ${#SPECS[@]} ))]}
  MODE="wide_${SYM}"
  echo "[$(date '+%F %T')] LOOPB R=$R CNT=$CNT SYM=$SYM" >> opt_factory4_idx_72.log
  python opt_factory4_idx_72.py $R 15000 $MODE 1 >> opt_factory4_idx_72.log 2>&1
  R=$((R+1)); CNT=$((CNT+1))
  sleep 2
done
