#!/usr/bin/env python3
"""
Campagne du scénario 1 : pour chaque PRB, lance eNodeB + UE, mesure le RTT (ping) et les
débits montant et descendant (iperf3), et enregistre TOUTES les mesures brutes.

Usage (arrêter d'abord 02_run_lte.sh et la démonstration) :
  sudo .venv-biometrie/bin/python scripts/campagne_reseau.py              # PRB 25, 50, 100
  sudo .venv-biometrie/bin/python scripts/campagne_reseau.py 25           # une seule bande
Sortie : results/campagnes/s1_<date>/scenario1.csv (+ fichier "complet" si tout a réussi).
Durée : environ 2 minutes par bande.
"""
import json
import re
import subprocess
import sys
import time

import commun

sys.path.insert(0, str(commun.KIT / "demo"))
import moteur  # noqa: E402


def lire_ping(sortie):
    """Renvoie ([(icmp_seq, rtt_ms)], pertes_pct)."""
    rtt = [(int(a), float(b)) for a, b in re.findall(r"icmp_seq=(\d+) .*?time=([\d.]+) ms", sortie)]
    m = re.search(r"([\d.]+)% packet loss", sortie)
    if not m:
        raise ValueError(f"Bilan du ping introuvable : {sortie[-200:]}")
    return rtt, float(m.group(1))


def dans_ue(*commande, timeout=120):
    return subprocess.run(["ip", "netns", "exec", moteur.NETNS, *commande],
                          capture_output=True, text=True, timeout=timeout)


def debit(passerelle, duree, descendant):
    serveur = subprocess.Popen(["iperf3", "-s", "-1", "-B", passerelle],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        r = dans_ue("iperf3", "-c", passerelle, "-t", str(duree), "-J", *(["-R"] if descendant else []),
                    timeout=duree + 40)
        donnees = json.loads(r.stdout)
        if "error" in donnees:
            raise RuntimeError(f"iperf3 : {donnees['error']}")
        return donnees["end"]["sum_received"]["bits_per_second"] / 1e6
    finally:
        serveur.terminate()
        serveur.wait(timeout=10)


def main(bandes):
    p = commun.parametres()
    bandes = bandes or p["PRB_LISTE"].split()
    if any(not b.isdigit() or int(b) not in moteur.DEBITS for b in bandes):
        sys.exit("PRB possibles : 25, 50, 100")
    banc = moteur.Banc()
    moteur.interrompre_proprement()
    campagne = f"s1_{commun.horodatage()}"
    lignes = []
    try:
        banc.verifier(photos=False)
        k = moteur.lire_cle(moteur.CONFIG / "ue.conf")
        dossier = commun.creer_dossier(commun.RESULTATS / "campagnes" / campagne)
        commun.journal_de_lancement("reseau", campagne=campagne, bandes=bandes)

        def noter(prb, mesure, rep, valeur, unite):
            lignes.append(dict(campagne=campagne, prb=prb, mesure=mesure, rep=rep, valeur=valeur, unite=unite))

        for prb in bandes:
            print(f"== PRB {prb}", flush=True)
            banc.demarrer_radio(p["IMSI"], k, int(prb))
            adresse, analyse = moteur.attendre_attache(banc)
            if not adresse:
                raise moteur.ErreurDemo(f"PRB {prb} : pas d'attachement ({analyse['motif'] or 'voir ' + str(banc.dossier)})")
            dans_ue("ip", "route", "replace", "default", "dev", "tun_srsue")
            dans_ue("ping", "-c", "5", "-W", "3", p["PASSERELLE"])  # chauffe, non enregistrée
            rtt, pertes = lire_ping(dans_ue("ping", "-c", p["PING_NOMBRE"], "-i", "0.2", p["PASSERELLE"]).stdout)
            for seq, valeur in rtt:
                noter(prb, "rtt_ms", seq, valeur, "ms")
            noter(prb, "pertes_pct", 1, pertes, "%")
            print(f"   RTT : {len(rtt)} réponses, pertes {pertes} %", flush=True)
            for rep in range(1, int(p["IPERF_REPETITIONS"]) + 1):
                for sens, descendant in (("debit_ul", False), ("debit_dl", True)):
                    valeur = debit(p["PASSERELLE"], int(p["IPERF_DUREE"]), descendant)
                    noter(prb, sens, rep, round(valeur, 6), "Mbps")
                    print(f"   {sens} essai {rep} : {valeur:.2f} Mb/s", flush=True)
            commun.ecrire_csv(dossier / "scenario1.csv", lignes)
            banc.arreter_radio()
            banc.supprimer_journaux()
            time.sleep(2)
        (dossier / "complet").touch()
        commun.rendre_a_l_utilisateur(dossier / "complet")
        commun.journaliser("reseau", "fin", campagne=campagne, mesures=len(lignes))
        print(f"Terminé : {dossier / 'scenario1.csv'}")
        return 0
    except KeyboardInterrupt:
        print("Interrompu.")
        return 130
    except (moteur.ErreurDemo, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
        commun.journaliser("reseau", "echec", campagne=campagne, erreur=str(e))
        print(f"Erreur : {e}")
        return 1
    finally:
        banc.arreter()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
