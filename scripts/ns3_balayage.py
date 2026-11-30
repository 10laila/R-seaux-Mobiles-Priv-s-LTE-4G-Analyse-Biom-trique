#!/usr/bin/env python3
"""
Balayage NS-3 : type de requête x bande (PRB) x nombre d'UE x répétitions.
Usage (sans sudo) : python3 scripts/ns3_balayage.py [--jobs 3]
Sortie : results/campagnes/ns3_<date>/ns3.csv (+ fichier "complet" si tout a réussi).
"""
import argparse
import itertools
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import commun

COLONNES = ["trafic", "taille_octets", "prb", "n_ue", "run", "graine", "flux_recus", "delai_moyen_ms",
            "delai_max_ms", "delai_paquet_ms", "gigue_ms", "pertes_pct", "debit_rafale_mbps", "succes_pct"]
BANDES = {"25": 5, "50": 10, "100": 20}


def preparer():
    """Copie la source dans scratch/, compile, et renvoie le chemin du binaire."""
    ns3 = Path(commun.parametres()["NS3_DIR"]).expanduser()
    shutil.copy(commun.KIT / "scenario3/lena-auth-load.cc", ns3 / "scratch/lena-auth-load.cc")
    r = subprocess.run(["./ns3", "build"], cwd=ns3, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Compilation NS-3 échouée :\n{r.stdout}\n{r.stderr}")
    binaires = sorted((ns3 / "build/scratch").glob("ns3*-lena-auth-load-*"))
    if not binaires:
        sys.exit("Binaire NS-3 introuvable après compilation.")
    return binaires[-1]


def simuler(binaire, trafic, taille, prb, ues, run):
    p = commun.parametres()
    r = subprocess.run([str(binaire), f"--trafic={trafic}", f"--taille={taille}", f"--rb={prb}",
                        f"--ues={ues}", f"--run={run}", f"--graine={p['NS3_GRAINE']}",
                        f"--delaiMax={p['NS3_DELAI_MAX_MS']}"], capture_output=True, text=True, timeout=1800)
    lignes = [x for x in r.stdout.splitlines() if x.startswith(trafic + ",")]
    if r.returncode or len(lignes) != 1:
        raise RuntimeError(f"{trafic} prb={prb} ue={ues} run={run} : {r.stderr[-400:]}")
    return dict(zip(COLONNES, lignes[0].split(",")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    p = commun.parametres()
    binaire = preparer()
    trafics = [("template", p["NS3_TAILLE_TEMPLATE"]), ("image", p["NS3_TAILLE_IMAGE"]),
               ("image_640", p["NS3_TAILLE_IMAGE_640"])]
    plan = [(t, s, prb, n, run) for (t, s), prb, n, run in itertools.product(
        trafics, p["PRB_LISTE"].split(), p["NS3_UES"].split(), range(1, int(p["NS3_REPETITIONS"]) + 1))]
    campagne = f"ns3_{commun.horodatage()}"
    dossier = commun.creer_dossier(commun.RESULTATS / "campagnes" / campagne)
    commun.journal_de_lancement("ns3", campagne=campagne, simulations=len(plan))
    lignes, erreurs = [], []
    with ThreadPoolExecutor(a.jobs) as pool:
        taches = [pool.submit(simuler, binaire, *point) for point in plan]
        for i, tache in enumerate(taches, 1):
            try:
                r = tache.result()
                lignes.append({"campagne": campagne, "bw_mhz": BANDES[r["prb"]], **r})
                commun.ecrire_csv(dossier / "ns3.csv", lignes)
            except Exception as e:
                erreurs.append(str(e))
            print(f"{i}/{len(plan)} (erreurs : {len(erreurs)})", flush=True)
    if erreurs:
        print("\n".join(erreurs[:10]))
    else:
        (dossier / "complet").touch()
    commun.journaliser("ns3", "fin", campagne=campagne, reussies=len(lignes), erreurs=len(erreurs))
    print(f"{len(lignes)} simulations -> {dossier / 'ns3.csv'}")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
