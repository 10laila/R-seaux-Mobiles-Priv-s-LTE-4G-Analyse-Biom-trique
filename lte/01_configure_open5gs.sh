#!/bin/bash
# Configure Open5GS pour srsRAN 4G : PLMN 001/01, TAC 7, abonné(s) de test, NAT ogstun.
# Usage : sudo ./01_configure_open5gs.sh
set -e
MME=/etc/open5gs/mme.yaml
cp -n $MME $MME.orig
# PLMN de test 001/01 et TAC 7 (valeurs par défaut de srsenb : mcc=001, mnc=01, tac=0x0007)
sed -i -E 's/mcc: [0-9]+/mcc: 001/g; s/mnc: [0-9]+/mnc: 01/g; s/tac: [0-9]+/tac: 7/g' $MME
grep -nE "mcc|mnc|tac|address: 127.0.0.2" $MME | head

# Abonnés : IMSI / Ki / OPc identiques à ue.conf et à auth/enroll.py
OPC=63BFA50EE6523365FF14C1F45F88737D
add() { if command -v open5gs-dbctl >/dev/null; then open5gs-dbctl add "$1" "$2" $OPC || true
        else echo "  -> ajouter $1 (K=$2, OPc=$OPC) via la WebUI http://localhost:9999"; fi; }
add 001010123456780 00112233445566778899aabbccddeeff
add 001010123456781 00112233445566778899aabbccddeef0
add 001010123456782 00112233445566778899aabbccddeef1
add 001010123456783 00112233445566778899aabbccddeef2

# Routage/NAT de la PDN 10.45.0.0/16 (interface ogstun créée par open5gs-upfd)
sysctl -w net.ipv4.ip_forward=1
iptables -t nat -C POSTROUTING -s 10.45.0.0/16 ! -o ogstun -j MASQUERADE 2>/dev/null || \
  iptables -t nat -A POSTROUTING -s 10.45.0.0/16 ! -o ogstun -j MASQUERADE

systemctl restart open5gs-mmed open5gs-sgwcd open5gs-sgwud open5gs-smfd open5gs-upfd open5gs-hssd open5gs-pcrfd
sleep 2; ip addr show ogstun | grep inet
echo "Open5GS prêt. Étape suivante : sudo ./02_run_lte.sh"
