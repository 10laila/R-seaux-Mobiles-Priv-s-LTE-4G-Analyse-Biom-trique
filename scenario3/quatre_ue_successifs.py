#!/usr/bin/env python3
"""
Scénario 3, partie réseau : les 4 abonnés s'attachent UN APRÈS L'AUTRE à la chaîne LTE réelle
(Open5GS + srsRAN), chacun avec sa propre IMSI et sa propre clé (lues dans la base Open5GS),
puis passent l'authentification applicative (preuve SIM + visage).

Ce que ça démontre : 4 abonnés différents font l'EPS-AKA réel avec le cœur Open5GS, puis le
contrôle du visage. Ce que ça ne démontre pas : 4 terminaux radio EN MÊME TEMPS (srsRAN 4G +
ZeroMQ n'en gère qu'un) ; la charge multi-terminaux reste étudiée avec NS-3.

Pour chaque abonné : eNodeB + UE relancés, attente de l'adresse IP (preuve : « Network
authentication successful » dans les journaux de srsUE), N authentifications en mode image
et en mode gabarit, puis un essai croisé (photo d'un autre abonné, qui doit être refusée).

Depuis kit/, après avoir arrêté 02_run_lte.sh, l'interface et tout serveur sur le port 8000 :
  sudo .venv-biometrie/bin/python scenario3/quatre_ue_successifs.py          # 4 abonnés, N=20
  sudo .venv-biometrie/bin/python scenario3/quatre_ue_successifs.py -n 5 --utilisateurs 2
Sortie : results/campagnes/s3ue_<date>/ (attachements.csv, mesures.csv, reseau_<imsi>.log).
Les clés ne sont ni affichées ni écrites dans les résultats.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KIT / "scripts"), str(KIT / "demo")]
import commun  # noqa: E402
import moteur  # noqa: E402

PHOTOS = KIT / "auth/photos"
USERS = KIT / "auth/users.json"


def photo(nom):
    """auth/photos/<nom> en .jpg, .jpeg ou .png, sinon None."""
    return next((f for f in (PHOTOS / f"{nom}{e}" for e in (".jpg", ".jpeg", ".png")) if f.exists()), None)


def cles_open5gs(imsi):
    """(K, OPc) de l'abonné dans la base Open5GS. Lecture locale, jamais affichée."""
    requete = f'JSON.stringify(db.subscribers.findOne({{imsi: "{imsi}"}}, {{"security.k": 1, "security.opc": 1}}))'
    r = subprocess.run(["mongosh", "--quiet", "open5gs", "--eval", requete],
                       capture_output=True, text=True, timeout=30)
    try:
        s = json.loads(r.stdout.strip())["security"]
        k, opc = s["k"].lower(), s["opc"].lower()
    except (ValueError, TypeError, KeyError):
        raise moteur.ErreurDemo(f"Abonné {imsi} introuvable dans Open5GS (ou base inaccessible).")
    if not (re.fullmatch(r"[0-9a-f]{32}", k) and re.fullmatch(r"[0-9a-f]{32}", opc)):
        raise moteur.ErreurDemo(f"Clés de l'abonné {imsi} illisibles dans Open5GS.")
    return k, opc


def enroler_si_besoin(imsi, k, enrolement):
    """La clé applicative doit être celle de la SIM : on (ré)enrôle l'abonné au besoin."""
    base = json.loads(USERS.read_text()) if USERS.exists() else {}
    if imsi in base and base[imsi].get("ki") == k:
        return False
    r = subprocess.run([str(moteur.PYTHON), str(KIT / "auth/enroll.py"), str(enrolement),
                        "--imsi", imsi, "--ki", k], capture_output=True, text=True)
    if r.returncode:
        raise moteur.ErreurDemo(f"Enrôlement de {imsi} impossible : {r.stdout.strip()} {r.stderr.strip()}")
    return True


def lire_csv(fichier):
    import csv
    with open(fichier, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-n", type=int, default=20, help="authentifications par abonné et par mode")
    ap.add_argument("--utilisateurs", type=int, default=4, choices=[1, 2, 3, 4])
    ap.add_argument("--prb", type=int, default=moteur.PRB, choices=[25, 50, 100])
    a = ap.parse_args()

    banc = moteur.Banc()
    moteur.interrompre_proprement()
    campagne = f"s3ue_{commun.horodatage()}"
    attachements, mesures = [], []
    try:
        banc.verifier(photos=False)
        if banc._titre_serveur():
            raise moteur.ErreurDemo(f"Un serveur répond déjà sur {moteur.SERVEUR} : arrêtez-le puis relancez.")
        imsi1 = moteur.IMSI_ABONNE
        membres = []
        for n in range(1, a.utilisateurs + 1):
            imsi = str(int(imsi1) + n - 1).zfill(15)
            test, enrole = photo(f"user{n}_test"), photo(f"user{n}")
            if not (test and enrole):
                raise moteur.ErreurDemo(f"Photos auth/photos/user{n}.* et user{n}_test.* nécessaires.")
            k, opc = cles_open5gs(imsi)
            if enroler_si_besoin(imsi, k, enrole):
                print(f"Abonné {n} ({imsi}) enrôlé avec la clé de sa SIM.", flush=True)
            membres.append(dict(membre=n, imsi=imsi, k=k, opc=opc, test=test))
        dossier = commun.creer_dossier(commun.RESULTATS / "campagnes" / campagne)
        commun.journal_de_lancement("quatre_ue", campagne=campagne, utilisateurs=a.utilisateurs, n=a.n)
        print("Serveur :", banc.demarrer_serveur(), flush=True)

        def authentifier(m, mode, n, fichier_photo, essai):
            sortie = banc.dossier / f"client_{m['membre']}_{mode}_{essai}.csv"
            r = banc._cmd("ip", "netns", "exec", moteur.NETNS, str(moteur.PYTHON), str(KIT / "auth/client.py"),
                          "--server", moteur.SERVEUR, "--imsi", m["imsi"], "--probe", str(fichier_photo),
                          "--mode", mode, "--quality", "75", "--width", "250", "-n", str(n),
                          "--user-label", f"membre{m['membre']}", "--out", str(sortie), "--campaign", campagne,
                          timeout=600)
            if not sortie.exists():
                raise moteur.ErreurDemo(f"Client en échec : {(r.stderr.strip().splitlines() or ['?'])[-1]}")
            return [{"membre": m["membre"], "essai": essai, **ligne} for ligne in lire_csv(sortie)]

        for m in membres:
            n = m["membre"]
            print(f"== Abonné {n} · IMSI {m['imsi']} : attachement à la chaîne LTE réelle", flush=True)
            depart = time.time()
            banc.demarrer_radio(m["imsi"], m["k"], a.prb, opc=m["opc"])
            adresse, analyse = moteur.attendre_attache(banc)
            duree = round(time.time() - depart, 1)  # mesurée avant l'attente de la preuve
            if adresse:  # le journal de srsUE est écrit avec un léger retard : on attend la preuve de l'AKA
                limite = time.time() + 10
                while not analyse["aka_reussie"] and time.time() < limite:
                    banc.attendre(0.5)
                    analyse = moteur.analyser_ue(banc.journaux_ue())
                (dossier / f"ue_{m['imsi']}.log").write_text("\n".join(analyse["preuves"]) + "\n")
                commun.rendre_a_l_utilisateur(dossier / f"ue_{m['imsi']}.log")
            journal = banc.journal_reseau(depart, m["imsi"])
            (dossier / f"reseau_{m['imsi']}.log").write_text("\n".join(journal) + "\n")
            commun.rendre_a_l_utilisateur(dossier / f"reseau_{m['imsi']}.log")
            attachements.append(dict(membre=n, imsi=m["imsi"], attache=bool(adresse), adresse_ip=adresse or "",
                                     aka_reussie=analyse["aka_reussie"], duree_attache_s=duree,
                                     motif_refus=analyse["motif"] or ""))
            if not adresse:
                raise moteur.ErreurDemo(f"Abonné {n} : pas d'attachement ({analyse['motif'] or 'voir ' + str(banc.dossier)})")
            print(f"   attaché : IP {adresse}, EPS-AKA réussie : {analyse['aka_reussie']}, {duree} s", flush=True)
            banc._cmd("ip", "netns", "exec", moteur.NETNS, "ip", "route", "replace", "default", "dev", "tun_srsue")
            banc._cmd("ip", "netns", "exec", moteur.NETNS, "ping", "-c", "3", "-W", "3", moteur.PASSERELLE)
            for mode in ("image", "template"):
                print(f"   authentification SIM + visage, mode {mode}, {a.n} essais", flush=True)
                mesures += authentifier(m, mode, a.n + 1, m["test"], "legitime")  # le 1er essai (rep 0) est écarté à l'analyse
            autre = membres[n % len(membres)]
            if autre is not m:
                mesures += authentifier(m, "image", 1, autre["test"], "croise")
            commun.ecrire_csv(dossier / "attachements.csv", attachements)
            commun.ecrire_csv(dossier / "mesures.csv", mesures)
            banc.arreter_radio()
            banc.supprimer_journaux()
            time.sleep(3)
        (dossier / "complet").touch()
        commun.rendre_a_l_utilisateur(dossier / "complet")
        commun.journaliser("quatre_ue", "fin", campagne=campagne, mesures=len(mesures))
        print(f"\nTerminé : {dossier}")
        print("Résumé :", sum(x["aka_reussie"] for x in attachements), "abonné(s) sur", len(membres), "avec EPS-AKA réussie.")
        return 0
    except KeyboardInterrupt:
        print("Interrompu.")
        return 130
    except (moteur.ErreurDemo, subprocess.TimeoutExpired, OSError) as e:
        commun.journaliser("quatre_ue", "echec", campagne=campagne, erreur=str(e))
        print(f"Erreur : {e}")
        return 1
    finally:
        if attachements:  # garder la trace même en cas d'échec en cours de route
            try:
                d = commun.RESULTATS / "campagnes" / campagne
                if d.exists():
                    commun.ecrire_csv(d / "attachements.csv", attachements)
            except OSError:
                pass
        banc.arreter()


if __name__ == "__main__":
    sys.exit(main())
