#!/bin/bash
# Verifie puis installe evolve_gen sur les deux pods (avec sauvegarde). Boucles arretees.
#   POD_HOST, POD_KEY, PORT_72, PORT_P2 definis, puis : bash scripts/deploy.sh
set -euo pipefail
: "${POD_HOST:?}" "${POD_KEY:?}" "${PORT_72:?}" "${PORT_P2:?}"
cd "$(dirname "$0")"
KEYF="${POD_KEY/#\~/$HOME}"
python funnel.py selftest
for X in "72 $PORT_72" "p2 $PORT_P2"; do
  set -- $X
  S="ssh -n -i $KEYF -p $2 -o StrictHostKeyChecking=no root@$POD_HOST"
  if [ -n "$($S "pgrep -f '[s]tagger_run|[o]pt_pod2' || true")" ]; then echo "pod $1 : une manche tourne, rien fait"; exit 1; fi
  # le fichier du pod doit etre celui du snapshot, sinon une modif locale serait ecrasee
  BASE=$(git show "$(git rev-list --max-parents=0 HEAD | tail -1):scripts/evolve_gen_$1.py" | tr -d '\r' | sha256sum | cut -d' ' -f1)
  MINE=$(tr -d '\r' < evolve_gen_$1.py | sha256sum | cut -d' ' -f1)
  POD=$($S "tr -d '\r' < /root/mt5/evolve_gen.py | sha256sum" | cut -d' ' -f1)
  if [ "$POD" = "$MINE" ]; then echo "pod $1 : deja a jour"; continue; fi
  if [ "$POD" != "$BASE" ]; then echo "pod $1 : evolve_gen.py a change depuis le snapshot, a fusionner a la main"; exit 1; fi
  $S "cp /root/mt5/evolve_gen.py /root/mt5/evolve_gen.py.bak_funnel"
  scp -q -i "$KEYF" -P "$2" -o StrictHostKeyChecking=no evolve_gen_$1.py "root@$POD_HOST:/root/mt5/evolve_gen.py"
  $S "python3 -m py_compile /root/mt5/evolve_gen.py" && echo "pod $1 : installe"
done
