#!/bin/bash
# Installation de la chaîne LTE virtualisée + outils Python
# Testé pour Ubuntu 22.04 (natif ou WSL2). À lancer une seule fois : sudo ./00_install.sh
set -e
export DEBIAN_FRONTEND=noninteractive

echo "== 1. Dépendances système"
apt-get update
apt-get install -y gnupg curl git build-essential cmake software-properties-common \
  libfftw3-dev libmbedtls-dev libboost-program-options-dev libconfig++-dev libsctp-dev libzmq3-dev \
  iproute2 iptables iperf3 iputils-ping python3-pip python3-venv

echo "== 2. MongoDB 8.0 (base d'abonnés Open5GS)"
curl -fsSL https://pgp.mongodb.com/server-8.0.asc | gpg -o /usr/share/keyrings/mongodb-server-8.0.gpg --dearmor --yes
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/8.0 multiverse" \
  > /etc/apt/sources.list.d/mongodb-org-8.0.list
apt-get update && apt-get install -y mongodb-org
systemctl enable --now mongod || (mkdir -p /data/db && mongod --fork --logpath /var/log/mongod.log)  # WSL2 sans systemd

echo "== 3. Open5GS (cœur EPC : MME, HSS, SGW, PGW)"
add-apt-repository -y ppa:open5gs/latest
apt-get update && apt-get install -y open5gs
curl -fsSL https://open5gs.org/open5gs/assets/webui/install | bash -     # WebUI http://localhost:9999 (admin / 1423)

echo "== 4. srsRAN 4G compilé avec ZeroMQ (eNodeB + UE virtuels)"
mkdir -p /opt && cd /opt
[ -d srsRAN_4G ] || git clone --depth 1 https://github.com/srsran/srsRAN_4G.git
cd srsRAN_4G && mkdir -p build && cd build
cmake -DENABLE_ZEROMQ=ON -DCMAKE_BUILD_TYPE=Release .. && make -j2 && make install && ldconfig
srsran_install_configs.sh user --force       # copie enb.conf, ue.conf, rr.conf… dans ~/.config/srsran

echo "== 5. Bibliothèques Python (biométrie, serveur, analyse, NS-3)"
pip3 install dlib-bin face_recognition_models opencv-python-headless scikit-learn scipy numpy pandas matplotlib \
  fastapi uvicorn httpx ns3 NetfilterQueue
pip3 install --no-deps face_recognition

echo "== 6. Vérifications"
which srsenb srsue; systemctl is-active open5gs-mmed || true
modprobe sch_netem 2>/dev/null && echo "tc-netem disponible" || echo "tc-netem absent : utiliser EMU=nfq dans le scénario 2"
echo "Installation terminée. Étape suivante : sudo ./01_configure_open5gs.sh"
