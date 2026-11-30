#!/bin/bash
# Archive complète du projet (code, CSV, figures, historique git, sources NS-3).
# Contient des données personnelles (photos, gabarits, clés de test) : ne pas la publier.
# Usage (sans sudo) : scripts/sauvegarde.sh [dossier de destination]
set -e -o pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$KIT/scripts/charger_config.sh"
DEST=${1:-$HOME/sauvegardes}
NS3=${NS3_DIR/#\~/$HOME}
mkdir -p "$DEST"
ARCHIVE="$DEST/kit_lte_$(date +%Y%m%d_%H%M%S).tar.gz"
umask 077
tar -czf "$ARCHIVE" \
    --exclude=.venv-biometrie --exclude=__pycache__ --exclude=.ctxt \
    -C "$(dirname "$KIT")" "$(basename "$KIT")" \
    -C "$NS3" $(cd "$NS3" && ls scratch/lte-netanim*.cc scratch/lena-auth-load.cc 2>/dev/null)
tar -tzf "$ARCHIVE" > /dev/null
echo "Sauvegarde vérifiée : $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"
