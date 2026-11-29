#!/bin/bash
set -e

cd "$(dirname "$0")/.."
mkdir -p results

PRB=${PRB:-50}
OUT=${OUT:-results/scenario1_reseau_corrige.csv}
GW=10.45.0.1

UE_IP=$(ip netns exec ue1 ip -4 addr show tun_srsue |
        awk '/inet /{print $2}' | cut -d/ -f1)

if [ -z "$UE_IP" ]; then
    echo "Erreur : UE non connecté."
    exit 1
fi

echo "UE = $UE_IP"
echo "PRB = $PRB"
echo "Fichier = $OUT"

echo "prb,mesure,rep,valeur,unite" > "$OUT"

echo "===== RTT : 100 pings ====="
ip netns exec ue1 ping -c 100 -i 0.2 "$GW" |
awk -v p="$PRB" -F'time=' \
'/time=/{split($2,a," "); print p",rtt_ms,"++n","a[1]",ms"}'

ip netns exec ue1 ping -c 100 -i 0.2 "$GW" |
tail -2

echo "===== DEBITS : 5 répétitions ====="

for r in 1 2 3 4 5; do
    echo "--- Essai $r : UL ---"

    sudo pkill -x iperf3 2>/dev/null || true
    iperf3 -s -B "$GW" -D
    sleep 2

    UL=$(ip netns exec ue1 iperf3 -c "$GW" -t 5 -J |
         python3 -c "import json,sys; d=json.load(sys.stdin); print(d['end']['sum_received']['bits_per_second']/1e6)")

    sudo pkill -x iperf3 2>/dev/null || true
    sleep 1

    echo "--- Essai $r : DL ---"
    iperf3 -s -B "$GW" -D
    sleep 2

    DL=$(ip netns exec ue1 iperf3 -c "$GW" -t 5 -R -J |
         python3 -c "import json,sys; d=json.load(sys.stdin); print(d['end']['sum_received']['bits_per_second']/1e6)")

    sudo pkill -x iperf3 2>/dev/null || true

    echo "$PRB,debit_ul,$r,$UL,Mbps" >> "$OUT"
    echo "$PRB,debit_dl,$r,$DL,Mbps" >> "$OUT"

    echo "Essai $r : UL=$UL Mbps | DL=$DL Mbps"
done

echo "===== CAMPAGNE TERMINEE ====="
echo "Résultats enregistrés dans $OUT"
