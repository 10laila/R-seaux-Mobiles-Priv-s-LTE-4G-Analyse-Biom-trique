#!/bin/bash

# Lance l'eNodeB et l'UE srsRAN avec Open5GS et ZeroMQ.
# PRB=25 -> 5 MHz
# PRB=50 -> 10 MHz
# PRB=100 -> 20 MHz
# Usage : sudo PRB=50 ./02_run_lte.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_DIR="$SCRIPT_DIR/config"

. "$SCRIPT_DIR/../scripts/charger_config.sh"   # PRB (variable d'environnement prioritaire)

case "$PRB" in
    25) SRATE=5.76e6 ;;
    50) SRATE=11.52e6 ;;
    100) SRATE=23.04e6 ;;
    *)
        echo "Erreur : PRB doit être 25, 50 ou 100."
        exit 1
        ;;
esac

LOG=${LOG:-/tmp/lte_logs}
mkdir -p "$LOG"

cd "$SCRIPT_DIR"

# Vérifier les fichiers nécessaires
for file in enb.conf ue.conf sib.conf rr.conf rb.conf; do
    if [ ! -f "$CONFIG_DIR/$file" ]; then
        echo "Fichier manquant : $CONFIG_DIR/$file"
        exit 1
    fi
done

# Préparer une configuration ENB avec des chemins absolus
sed \
    -e "s|^sib_config = .*|sib_config = $CONFIG_DIR/sib.conf|" \
    -e "s|^rr_config  = .*|rr_config = $CONFIG_DIR/rr.conf|" \
    -e "s|^rb_config = .*|rb_config = $CONFIG_DIR/rb.conf|" \
    "$CONFIG_DIR/enb.conf" > "$LOG/enb.conf"

# Créer le namespace réseau de l'UE si nécessaire
ip netns add ue1 2>/dev/null || true

ENB=""
UE=""

cleanup() {
    trap - EXIT INT TERM

    if [ -n "$UE" ]; then
        kill "$UE" 2>/dev/null || true
        wait "$UE" 2>/dev/null || true
    fi

    if [ -n "$ENB" ]; then
        kill "$ENB" 2>/dev/null || true
        wait "$ENB" 2>/dev/null || true
    fi

    echo "Processus LTE arrêtés."
}

trap cleanup EXIT INT TERM

echo "Démarrage de l'eNodeB (PRB=$PRB)..."

srsenb \
    --enb.n_prb="$PRB" \
    --rf.device_args="fail_on_disconnect=true,tx_port=tcp://*:2000,rx_port=tcp://localhost:2001,id=enb,base_srate=$SRATE" \
    "$LOG/enb.conf" \
    > "$LOG/enb.log" 2>&1 &

ENB=$!

sleep 3

if ! kill -0 "$ENB" 2>/dev/null; then
    echo "Erreur : l'eNodeB n'a pas démarré."
    echo "Consulte : $LOG/enb.log"
    exit 1
fi

echo "Démarrage de l'UE..."

srsue \
    --rf.device_args="tx_port=tcp://*:2001,rx_port=tcp://localhost:2000,id=ue,base_srate=$SRATE" \
    "$CONFIG_DIR/ue.conf" \
    > "$LOG/ue.log" 2>&1 &

UE=$!

echo "Attente de l'attachement LTE..."

IP=""

for i in $(seq 60); do
    IP=$(ip netns exec ue1 ip -4 addr show tun_srsue 2>/dev/null |
         awk '/inet / {print $2; exit}')

    if [ -n "$IP" ]; then
        break
    fi

    if ! kill -0 "$UE" 2>/dev/null; then
        echo "Erreur : le processus UE s'est arrêté."
        break
    fi

    sleep 1
done

if [ -z "$IP" ]; then
    echo "Échec de l'attachement LTE."
    echo "===== Logs UE ====="
    tail -40 "$LOG/ue.log"
    echo "===== Logs ENB ====="
    tail -40 "$LOG/enb.log"
    echo "===== Logs MME ====="
    sudo tail -30 /var/log/open5gs/mme.log
    exit 1
fi

ip netns exec ue1 ip route replace default dev tun_srsue

echo "======================================"
echo "UE attaché : $IP"
echo "PRB : $PRB"
echo "Débit d'échantillonnage : $SRATE"
echo "Réseau LTE actif."
echo "Logs : $LOG"
echo "Dans un autre terminal, lancer le scénario 1."
echo "======================================"

wait "$UE"
