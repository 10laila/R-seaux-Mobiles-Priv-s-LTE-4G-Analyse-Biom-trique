#!/bin/bash
# Scénario 3 (partie applicative) : 4 abonnés, avec traçabilité de campagne.
#
# Ce script n'ajoute aucune logique de mesure : il vérifie les prérequis, crée un dossier de
# campagne identifié, puis appelle scenario3/run_multi_users.sh (inchangé).
#
# Configuration testée : 4 identités (IMSI + clé K + visage) qui partagent UN SEUL srsUE
# (tunnel tun_srsue dans l'espace de noms ue1). La note officielle srsRAN 4G / ZeroMQ indique :
# « We currently only support a single eNB and a single UE ». Ce test n'est donc PAS
# 4 terminaux radio simultanés ; il le dira dans meta.txt.
#
# Prérequis (à faire une fois) :
#   1. auth/users.json contient les 4 IMSI (python auth/enroll.py <photo> --imsi <IMSI> --ki <K>)
#   2. probes/<nom>.jpg : une photo de test DIFFÉRENTE de la photo d'enrôlement, pour chaque nom
#   3. la chaîne LTE tourne et l'UE est attaché :   sudo lte/02_run_lte.sh   (autre terminal)
#
# Usage (depuis la racine du projet) :  sudo N=20 scenario3/run_multi_users_campagne.sh
set -euo pipefail
cd "$(dirname "$0")/.."

N=${N:-20}
PROBES=${PROBES:-probes}
PY="$PWD/.venv-biometrie/bin/python"
ATTENDUS=${ATTENDUS:-4}

[ "$(id -u)" -eq 0 ] || { echo "Erreur : lancer avec sudo (ip netns)."; exit 1; }
[ -x "$PY" ] || { echo "Erreur : $PY introuvable (créer .venv-biometrie)."; exit 1; }
[ -f auth/users.json ] || { echo "Erreur : auth/users.json absent (enrôler les 4 utilisateurs)."; exit 1; }

# 1. Les 4 utilisateurs sont enrôlés
NB=$("$PY" -c "import json;print(len(json.load(open('auth/users.json'))))")
if [ "$NB" -ne "$ATTENDUS" ]; then
  echo "Erreur : auth/users.json contient $NB utilisateur(s), $ATTENDUS attendus."
  exit 1
fi

# 2. Une photo de test par utilisateur
MANQUE=0
for NOM in $("$PY" -c "import json;[print(v['name']) for v in json.load(open('auth/users.json')).values()]"); do
  [ -f "$PROBES/$NOM.jpg" ] || { echo "Photo manquante : $PROBES/$NOM.jpg"; MANQUE=1; }
done
[ "$MANQUE" -eq 0 ] || exit 1

# 3. L'UE est attaché (IP sur tun_srsue) et le port 8000 est libre
IP=$(ip netns exec ue1 ip -4 addr show tun_srsue 2>/dev/null | awk '/inet /{print $2; exit}')
[ -n "$IP" ] || { echo "Erreur : UE non attaché (pas d'IP sur tun_srsue). Lancer lte/02_run_lte.sh."; exit 1; }
if ss -ltn 2>/dev/null | grep -q ':8000 '; then
  echo "Erreur : un serveur écoute déjà sur le port 8000 (l'arrêter d'abord)."; exit 1
fi

# 4. Dossier de campagne
export CAMPAGNE="s3app_$(date +%Y%m%d_%H%M%S)"
DIR="results/campagnes/$CAMPAGNE"; mkdir -p "$DIR"
{
  echo "campagne: $CAMPAGNE"
  echo "date: $(date -Is)"
  echo "configuration: $NB identités, 1 srsUE radio partagé (UE $IP)"
  echo "essais par utilisateur et par mode (N): $N"
  echo "utilisateurs (noms, sans clé): $("$PY" -c "import json;print(', '.join(v['name'] for v in json.load(open('auth/users.json')).values()))")"
  echo "commit: $(git rev-parse --short HEAD 2>/dev/null || echo inconnu)"
  echo "bande (PRB): ${PRB:-voir config/parametres.env}"
} > "$DIR/meta.txt"

# 5. Mesure (script existant, inchangé)
OUT="$DIR/scenario3_multi.csv" N="$N" MODE=lte PROBES="$PROBES" \
  bash scenario3/run_multi_users.sh | tee "$DIR/console.log"

echo
echo "Campagne : $CAMPAGNE"
echo "Résultats : $DIR/scenario3_multi.csv  (colonne campagne = $CAMPAGNE)"
echo "Vérifier que sim4_* contient bien 4 utilisateurs distincts :"
echo "  cut -d, -f1,2 $DIR/scenario3_multi.csv | sort | uniq -c"
