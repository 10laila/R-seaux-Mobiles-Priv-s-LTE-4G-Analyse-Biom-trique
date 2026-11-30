#!/bin/bash
# Scénario 2 — Image complète vs template biométrique sous 4 profils réseau (tc-netem)
#
#  MODE=lte   (défaut) : chaîne réelle Open5GS + srsRAN/ZMQ déjà lancée (voir lte/run_lte.sh).
#                         Client dans le namespace "ue1" (interface tun_srsue),
#                         serveur sur l'hôte (interface ogstun, 10.45.0.1).
#  MODE=local          : sans LTE ; crée un namespace ue1 relié à l'hôte par une paire veth
#                         (utile pour valider le banc de mesure).
#
#  Usage : sudo MODE=lte PROBE=photos/khadija.jpg IMSI=001010123456780 N=30 ./run_scenario2.sh
set -e
cd "$(dirname "$0")/.."
ROOT=$PWD
. scripts/charger_config.sh
MODE=${MODE:-lte}; N=${N:-30}; PROBE=${PROBE:?photo requise}
CAMPAGNE=${CAMPAGNE:-s2_${MODE}_$(date +%Y%m%d_%H%M%S)}
OUT=${OUT:-results/campagnes/$CAMPAGNE/scenario2.csv}; mkdir -p "$(dirname "$OUT")"
SERVER_IP=$PASSERELLE

if [ "$MODE" = local ]; then
  ip netns add ue1 2>/dev/null || true
  ip link add veth-core type veth peer name veth-ue 2>/dev/null || true
  ip link set veth-ue netns ue1 2>/dev/null || true
  ip addr add $SERVER_IP/16 dev veth-core 2>/dev/null || true; ip link set veth-core up
  ip netns exec ue1 ip addr add 10.45.0.2/16 dev veth-ue 2>/dev/null || true
  ip netns exec ue1 ip link set veth-ue up; ip netns exec ue1 ip link set lo up
  UL_IF=veth-ue; DL_IF=veth-core
else
  UL_IF=tun_srsue; DL_IF=ogstun
fi

# Profils réseau (appliqués dans chaque sens : RTT ajouté ≈ 2 x délai)
#              délai(ms) gigue(ms) pertes(%) débit
declare -A PROFILES=(
  [normal]="$PROFIL_normal"
  [latence]="$PROFIL_latence"
  [pertes]="$PROFIL_pertes"
  [debit]="$PROFIL_debit"
)
# EMU=tc  : tc-netem (noyau avec sch_netem — cas normal sous Ubuntu)
# EMU=nfq : émulateur NFQUEUE en espace utilisateur + tbf (si "qdisc kind is unknown")
EMU=${EMU:-tc}
NFQ_PIDS=""
netem() {  # $1 = nom du profil, ou "off"
  ip netns exec ue1 tc qdisc del dev $UL_IF root 2>/dev/null || true
  tc qdisc del dev $DL_IF root 2>/dev/null || true
  ip netns exec ue1 iptables -F OUTPUT 2>/dev/null || true
  iptables -D OUTPUT -o $DL_IF -j NFQUEUE --queue-num 2 2>/dev/null || true
  [ -n "$NFQ_PIDS" ] && kill $NFQ_PIDS 2>/dev/null; NFQ_PIDS=""
  [ "$1" = off ] && return
  read D J L R <<< "${PROFILES[$1]}"
  if [ "$EMU" = tc ]; then
    P=""
    if [ "$D" -gt 0 ]; then P+="delay ${D}ms ${J}ms "; fi
    if [ "$L" -gt 0 ]; then P+="loss ${L}% "; fi
    if [ "$R" != "-" ]; then P+="rate $R "; fi
    if [ -n "$P" ]; then
      ip netns exec ue1 tc qdisc add dev "$UL_IF" root netem $P
      tc qdisc add dev "$DL_IF" root netem $P
    fi
  else
    if [ "$R" != "-" ]; then
      ip netns exec ue1 tc qdisc add dev $UL_IF root tbf rate $R burst 32kbit latency 2s
      tc qdisc add dev $DL_IF root tbf rate $R burst 32kbit latency 2s
    fi
    ip netns exec ue1 python3 scenario2/nfq_netem.py --queue 1 --delay $D --jitter $J --loss $L --seed 1 & NFQ_PIDS="$!"
    python3 scenario2/nfq_netem.py --queue 2 --delay $D --jitter $J --loss $L --seed 2 & NFQ_PIDS="$NFQ_PIDS $!"
    sleep 1
    ip netns exec ue1 iptables -A OUTPUT -o $UL_IF -j NFQUEUE --queue-num 1
    iptables -A OUTPUT -o $DL_IF -j NFQUEUE --queue-num 2
  fi
}

# Serveur d'authentification (réutilisé s'il répond déjà)
SRV=""
trap '[ -n "$SRV" ] && kill $SRV; netem off' EXIT
if ! curl -s --noproxy '*' --max-time 3 "http://$SERVER_IP:8000/openapi.json" | grep -q 'Auth SIM'; then
  ( cd auth && exec "$ROOT/.venv-biometrie/bin/uvicorn" server:app --host $SERVER_IP --port 8000 --log-level warning ) &
  SRV=$!; sleep 4
fi

run() {  # $1 profil, reste = options client
  ip netns exec ue1 "$ROOT/.venv-biometrie/bin/python" auth/client.py --server http://$SERVER_IP:8000 --imsi $IMSI \
     --probe "$PROBE" --profile "$1" -n $N --out "$OUT" --campaign "$CAMPAGNE" "${@:2}"
}
# paramètres des profils conservés avec la campagne (lus par l'interface)
for prof in normal latence pertes debit; do v=PROFIL_$prof; echo "$prof=${!v}"; done > "$(dirname "$OUT")/profils.env"
for prof in normal latence pertes debit; do
  echo "== Profil $prof : ${PROFILES[$prof]} ($EMU)"; netem $prof
  ip netns exec ue1 ping -c 20 -i 0.2 -q $SERVER_IP | tail -2
  run $prof --mode template
  for q in 30 50 75 95; do run $prof --mode image --quality $q --width 250; done
  for w in 120 480 640; do run $prof --mode image --quality 75 --width $w; done
done
touch "$(dirname "$OUT")/complet"
if [ -n "$SUDO_UID" ]; then chown -R "$SUDO_UID:$SUDO_GID" "$(dirname "$OUT")"; fi
echo "Résultats : $OUT"
