"""Fonctions partagées : paramètres, journaux horodatés, droits des fichiers."""
import csv
import json
import os
import platform
import re
import subprocess
from datetime import datetime
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
CONFIG = KIT / "config/parametres.env"
RESULTATS = KIT / "results"
JOURNAUX = RESULTATS / "journaux"


def parametres():
    """config/parametres.env, les variables d'environnement étant prioritaires."""
    valeurs = {}
    for ligne in CONFIG.read_text().splitlines():
        m = re.fullmatch(r'([A-Za-z_][A-Za-z0-9_]*)="(.*)"', ligne.strip())
        if m:
            valeurs[m.group(1)] = os.environ.get(m.group(1), m.group(2))
    return valeurs


def horodatage():
    return f"{datetime.now():%Y%m%d_%H%M%S}"


def rendre_a_l_utilisateur(*chemins):
    """Après un lancement avec sudo, les fichiers créés ne doivent pas rester à root."""
    if os.geteuid() == 0 and os.environ.get("SUDO_UID"):
        for c in chemins:
            os.chown(c, int(os.environ["SUDO_UID"]), int(os.environ["SUDO_GID"]))


def creer_dossier(chemin):
    """mkdir -p dont les nouveaux dossiers appartiennent à l'utilisateur."""
    nouveaux = [p for p in (chemin, *chemin.parents) if not p.exists()]
    chemin.mkdir(parents=True, exist_ok=True)
    rendre_a_l_utilisateur(*nouveaux)
    return chemin


def version(*commande):
    try:
        r = subprocess.run(commande, capture_output=True, text=True, timeout=15)
        return (r.stdout.strip() or r.stderr.strip()).splitlines()[0]
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return "inconnue"


def versions():
    return {
        "python": platform.python_version(),
        "systeme": platform.platform(),
        "code_git": version("git", "-c", f"safe.directory={KIT}", "-C", str(KIT),
                            "describe", "--always", "--dirty"),
        "open5gs": version("dpkg-query", "-W", "-f=${Version}", "open5gs"),
        "srsran": version("srsenb", "--version"),
        "iperf3": version("iperf3", "--version"),
    }


def journaliser(nom, evenement, **details):
    """Ajoute une ligne JSON datée à results/journaux/<nom>.jsonl."""
    creer_dossier(JOURNAUX)
    fichier = JOURNAUX / f"{nom}.jsonl"
    with open(fichier, "a") as f:
        f.write(json.dumps({"date": datetime.now().isoformat(timespec="seconds"),
                            "evenement": evenement, **details}, ensure_ascii=False) + "\n")
    rendre_a_l_utilisateur(fichier)


def journal_de_lancement(nom, **details):
    journaliser(nom, "lancement", parametres=parametres(), versions=versions(), **details)


def ecrire_csv(fichier, lignes):
    creer_dossier(fichier.parent)
    with open(fichier, "w", newline="") as f:
        w = csv.DictWriter(f, list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    rendre_a_l_utilisateur(fichier)
