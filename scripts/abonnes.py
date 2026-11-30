#!/usr/bin/env python3
"""
Vérification SIM côté base d'abonnés : l'IMSI est-il enregistré dans Open5GS (MongoDB) ?

Lecture seule ; les clés ne sont jamais lues. Cette recherche ne prouve pas que la
personne détient la SIM : la preuve vient de l'authentification AKA à l'attachement.

Usage : python3 scripts/abonnes.py 001010123456780
"""
import re
import subprocess
import sys


class BaseInaccessible(Exception):
    pass


def imsi_valide(imsi):
    return isinstance(imsi, str) and re.fullmatch(r"[0-9]{15}", imsi) is not None


def abonne_existe(imsi, executer=subprocess.run):
    if not imsi_valide(imsi):
        raise ValueError("Un IMSI comporte exactement 15 chiffres.")
    # imsi ne contient que des chiffres : pas d'injection possible dans la requête
    requete = f'print(db.subscribers.countDocuments({{imsi: "{imsi}"}}))'
    try:
        r = executer(["mongosh", "--quiet", "open5gs", "--eval", requete],
                     capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise BaseInaccessible(str(e)) from e
    sortie = r.stdout.strip()
    if r.returncode or not sortie.isdigit():
        raise BaseInaccessible(r.stderr.strip() or sortie or "réponse vide")
    return int(sortie) > 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        trouve = abonne_existe(sys.argv[1])
    except (ValueError, BaseInaccessible) as e:
        sys.exit(f"Erreur : {e}")
    print("Abonné enregistré dans Open5GS" if trouve else "IMSI inconnu d'Open5GS")
    sys.exit(0 if trouve else 1)
