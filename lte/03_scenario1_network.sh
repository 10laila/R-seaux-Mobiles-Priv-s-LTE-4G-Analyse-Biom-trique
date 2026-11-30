#!/bin/bash
# Scénario 1 sur une chaîne LTE déjà lancée (02_run_lte.sh) : RTT + débits.
# Usage : sudo PRB=50 ./03_scenario1_network.sh      (PRB = celui utilisé par 02_run_lte.sh)
# Pour enchaîner les trois bandes automatiquement : scripts/campagne_reseau.py
set -e -o pipefail

cd "$(dirname "$0")/.."
. scripts/charger_config.sh
GW=$PASSERELLE
CAMPAGNE=${CAMPAGNE:-s1_$(date +%Y%m%d_%H%M%S)}
OUT=${OUT:-results/campagnes/$CAMPAGNE/scenario1.csv}
mkdir -p "$(dirname "$OUT")"
if [ -e "$OUT" ]; then
    echo "Erreur : $OUT existe déjà (aucun résultat n'est écrasé)."
    exit 1
fi

UE_IP=$(ip netns exec ue1 ip -4 addr show tun_srsue |
        awk '/inet /{print $2}' | cut -d/ -f1)

if [ -z "$UE_IP" ]; then
    echo "Erreur : UE non connecté."
    exit 1
fi

echo "UE = $UE_IP"
echo "PRB = $PRB"
echo "Fichier = $OUT"

echo "campagne,prb,mesure,rep,valeur,unite" > "$OUT"

echo "===== RTT : $PING_NOMBRE pings ====="
PING=$(ip netns exec ue1 ping -c "$PING_NOMBRE" -i 0.2 "$GW")
echo "$PING" | tail -3
echo "$PING" | awk -v c="$CAMPAGNE" -v p="$PRB" '
    /time=/ {
        split($0, a, "icmp_seq="); split(a[2], s, " ")
        split($0, b, "time=");     split(b[2], t, " ")
        print c "," p ",rtt_ms," s[1] "," t[1] ",ms"
    }
    /packet loss/ {
        for (i = 1; i <= NF; i++) if ($i ~ /%$/) { v = $i; sub(/%/, "", v); print c "," p ",pertes_pct,1," v ",%" }
    }' >> "$OUT"

echo "===== DEBITS : $IPERF_REPETITIONS répétitions ====="
mesurer() {  # options supplémentaires d'iperf3 (-R pour le sens descendant)
    iperf3 -s -1 -B "$GW" > /dev/null &
    local serveur=$!
    sleep 2
    ip netns exec ue1 iperf3 -c "$GW" -t "$IPERF_DUREE" -J "$@" |
        python3 -c "import json,sys; print(json.load(sys.stdin)['end']['sum_received']['bits_per_second']/1e6)"
    kill "$serveur" 2>/dev/null || true
    wait "$serveur" 2>/dev/null || true
}

for r in $(seq "$IPERF_REPETITIONS"); do
    UL=$(mesurer)
    DL=$(mesurer -R)
    echo "$CAMPAGNE,$PRB,debit_ul,$r,$UL,Mbps" >> "$OUT"
    echo "$CAMPAGNE,$PRB,debit_dl,$r,$DL,Mbps" >> "$OUT"
    echo "Essai $r : UL=$UL Mbps | DL=$DL Mbps"
done

touch "$(dirname "$OUT")/complet"
if [ -n "$SUDO_UID" ]; then chown -R "$SUDO_UID:$SUDO_GID" "$(dirname "$OUT")"; fi
echo "===== CAMPAGNE TERMINEE ====="
echo "Résultats enregistrés dans $OUT"
