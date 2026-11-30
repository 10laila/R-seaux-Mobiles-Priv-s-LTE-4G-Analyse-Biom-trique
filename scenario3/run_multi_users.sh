#!/bin/bash
# Scénario 3 (partie applicative) — 4 utilisateurs (membres du groupe) s'authentifient
#   a) successivement  b) simultanément, en mode image et en mode template.
# srsRAN 4G + ZeroMQ ne gère qu'un UE radio : les 4 identités (IMSI/Ki + visage)
# partagent le tunnel de l'UE ue1. La charge radio multi-UE est étudiée avec NS-3 (run_ns3_sweep.sh).
#
# Prérequis : auth/users.json contenant les 4 utilisateurs (enroll.py photos/),
#             photos de test dans probes/<prenom>.jpg (photo DIFFÉRENTE de celle d'enrôlement).
# Usage : sudo MODE=lte N=20 ./run_multi_users.sh       (MODE=local : banc veth, cf. scénario 2)
set -e
cd "$(dirname "$0")/.."; mkdir -p results
MODE=${MODE:-lte}; N=${N:-20}; OUT=${OUT:-results/scenario3_multi.csv}; SERVER_IP=10.45.0.1
PROBES=${PROBES:-probes}

if [ "$MODE" = local ]; then  # même banc que le scénario 2, profil "normal"
  ip netns add ue1 2>/dev/null || true
  ip link add veth-core type veth peer name veth-ue 2>/dev/null && ip link set veth-ue netns ue1 || true
  ip addr add $SERVER_IP/16 dev veth-core 2>/dev/null || true; ip link set veth-core up
  ip netns exec ue1 ip addr add 10.45.0.2/16 dev veth-ue 2>/dev/null || true
  ip netns exec ue1 ip link set veth-ue up
fi

PY="$PWD/.venv-biometrie/bin/python"
( cd auth && "$PY" -m uvicorn server:app --host $SERVER_IP --port 8000 --workers ${WORKERS:-1} --log-level warning ) &
SRV=$!; trap 'kill $SRV' EXIT; sleep 4

mapfile -t USERS < <("$PY" -c "import json;[print(k, v['name']) for k,v in json.load(open('auth/users.json')).items()]")
client() {  # $1 imsi  $2 nom  $3 étiquette  reste: options
  ip netns exec ue1 "$PY" auth/client.py --server http://$SERVER_IP:8000 --imsi $1 --user-label $2 \
     --probe "$PROBES/$2.jpg" --profile "$3" -n $N --out "$OUT" "${@:4}"
}
for mode in template image; do
  echo "== $mode : authentifications successives"
  for u in "${USERS[@]}"; do set -- $u; client $1 $2 "seq_$mode" --mode $mode --quality 75 --width 250; done
  echo "== $mode : authentifications simultanées (${#USERS[@]} utilisateurs)"
  pids=""; for u in "${USERS[@]}"; do set -- $u; client $1 $2 "sim${#USERS[@]}_$mode" --mode $mode --quality 75 --width 250 & pids="$pids $!"; done
  wait $pids
done
echo "Résultats : $OUT"
