#!/usr/bin/env python3
"""
Animation NetAnim ILLUSTRANT les 4 cas d'accès, à partir d'un essai réel de la démonstration.
NS-3 n'authentifie rien : il rejoue les verdicts de results/demo/*.csv.

Usage (sans sudo), depuis kit/ :
  python3 scripts/netanim_acces.py                          # dernier essai complet et conforme
  python3 scripts/netanim_acces.py results/demo/demo_X.csv  # essai choisi
Sortie : results/netanim_acces.xml
"""
import csv
import shutil
import subprocess
import sys
from pathlib import Path

import commun

CAS = ["autorise", "imposteur", "mauvaise_cle", "imsi_inconnu"]
SOURCE = commun.KIT / "demo/netanim/lte-netanim-acces.cc"
SORTIE = commun.RESULTATS / "netanim_acces.xml"


def lire(fichier):
    """{cas: ligne} si l'essai contient les 4 cas, tous conformes, sinon None."""
    with open(fichier, newline="") as f:
        lignes = {x["cas"]: x for x in csv.DictReader(f)}
    complet = all(c in lignes and lignes[c]["conforme"] == "True" for c in CAS)
    return lignes if complet else None


def arguments(lignes, campagne):
    args = [f"--source={campagne}", f"--sortie={SORTIE}"]
    for c in CAS:
        distance = lignes[c]["distance"]
        args.append(f"--verdict_{c}={lignes[c]['verdict']}")
        args.append(f"--distance_{c}={float(distance):.3f}" if distance else f"--distance_{c}=-")
    return args


def main():
    if len(sys.argv) > 1:
        candidats = [Path(sys.argv[1])]
    else:
        candidats = sorted((commun.RESULTATS / "demo").glob("demo_*.csv"), reverse=True)
    for fichier in candidats:
        lignes = lire(fichier)
        if lignes:
            break
    else:
        sys.exit("Aucun essai complet et conforme : relancez la démonstration (4 cas).")

    ns3 = Path(commun.parametres()["NS3_DIR"]).expanduser()
    shutil.copy(SOURCE, ns3 / "scratch" / SOURCE.name)
    r = subprocess.run(["./ns3", "build"], cwd=ns3, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Compilation NS-3 échouée :\n{r.stdout}\n{r.stderr}")
    binaires = sorted((ns3 / "build/scratch").glob(f"ns3*-{SOURCE.stem}-*"))
    if not binaires:
        sys.exit("Binaire NS-3 introuvable après compilation.")
    r = subprocess.run([str(binaires[-1]), *arguments(lignes, fichier.stem)],
                       capture_output=True, text=True, timeout=600)
    if r.returncode:
        sys.exit(f"Simulation échouée :\n{r.stderr[-2000:]}")
    print(r.stdout, end="")
    print(f"Essai rejoué : {fichier.name}\nAnimation    : {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
