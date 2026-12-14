#!/usr/bin/env python3
"""
Démonstration de contrôle d'accès sur la chaîne réelle Open5GS + srsRAN + server.py.

Pour chaque cas, l'eNodeB et l'UE sont relancés, puis le verdict est établi à partir
des journaux de srsUE (authentification réseau 3GPP AKA) et de la réponse du serveur
d'authentification (SIM applicative + visage). Rien n'est simulé ni écrit à l'avance.

Un refus n'est annoncé que si une preuve explicite existe. Une panne (pas de radio,
délai dépassé, serveur muet) donne le verdict INDETERMINE.

Usage (depuis le dossier kit/, après avoir arrêté 02_run_lte.sh) :
  sudo .venv-biometrie/bin/python demo/moteur.py                 # les 4 cas
  sudo .venv-biometrie/bin/python demo/moteur.py imposteur       # un seul cas
"""
import csv
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
import commun  # noqa: E402

PARAMETRES = commun.parametres()
CONFIG = KIT / "lte/config"
PHOTOS = KIT / "auth/photos"
PYTHON = KIT / ".venv-biometrie/bin/python"
RESULTATS = KIT / "results/demo"

PASSERELLE = PARAMETRES["PASSERELLE"]
SERVEUR = f"http://{PASSERELLE}:8000"
TITRE_SERVEUR = "Auth SIM + Biométrie (LTE privé)"
NETNS = "ue1"
PRB = int(PARAMETRES["PRB"])
DEBITS = {25: "5.76e6", 50: "11.52e6", 100: "23.04e6"}
DELAI_ATTACHE = 60  # secondes

IMSI_ABONNE = PARAMETRES["IMSI"]
IMSI_INCONNU = "001010123456799"  # ne doit PAS exister dans Open5GS

CAS = {
    "autorise": {
        "titre": "Abonné légitime",
        "description": "SIM enregistrée dans Open5GS et visage de l'abonné",
        "imsi": IMSI_ABONNE, "mauvaise_cle": False,
        "photo": "user1_test.jpg", "attendu": "AUTORISE",
    },
    "imposteur": {
        "titre": "Imposteur",
        "description": "SIM de l'abonné utilisée par une autre personne",
        "imsi": IMSI_ABONNE, "mauvaise_cle": False,
        "photo": "impostor.jpg", "attendu": "REFUSE_BIOMETRIE",
    },
    "mauvaise_cle": {
        "titre": "SIM falsifiée",
        "description": "Bon IMSI mais mauvaise clé secrète K",
        "imsi": IMSI_ABONNE, "mauvaise_cle": True,
        "photo": "user1_test.jpg", "attendu": "REFUSE_RESEAU",
    },
    "imsi_inconnu": {
        "titre": "SIM inconnue",
        "description": "IMSI absent de la base d'abonnés Open5GS",
        "imsi": IMSI_INCONNU, "mauvaise_cle": False,
        "photo": "user1_test.jpg", "attendu": "REFUSE_RESEAU",
    },
}

LIBELLES = {
    "AUTORISE": "ACCÈS AUTORISÉ",
    "REFUSE_RESEAU": "ACCÈS REFUSÉ par le réseau",
    "REFUSE_SIM": "ACCÈS REFUSÉ : SIM non valide pour le serveur",
    "REFUSE_BIOMETRIE": "ACCÈS REFUSÉ : visage non reconnu",
    "INDETERMINE": "TEST NON CONCLUANT (problème technique)",
}


class ErreurDemo(Exception):
    """Problème qui empêche de jouer la démonstration."""


# --------------------------------------------------------------------------- logique pure
def analyser_ue(texte):
    """Extrait des journaux srsUE les événements d'authentification."""
    refus = None
    motif = None
    m = re.search(r"Received Attach Reject\. Cause= ([0-9A-Fa-f]{2})", texte)
    if "Network authentication failure" in texte:
        refus = "aka"
        motif = "Échec AKA : l'UE et le réseau n'ont pas la même clé K (MAC invalide)"
    elif "Received Authentication Reject" in texte:
        refus = "authentication_reject"
        motif = "Le réseau a rejeté l'authentification (Authentication Reject)"
    elif m:
        refus = "attach_reject"
        motif = f"Le réseau a rejeté l'attachement (Attach Reject, cause EMM 0x{m.group(1).upper()})"
    marques = ("Network authentication", "Received Attach Reject", "Received Authentication Reject",
               "Received Authentication Request", "Received Attach Accept", "Network attach successful")
    preuves = []
    for ligne in texte.splitlines():
        if any(x in ligne for x in marques) and ligne.strip() not in preuves:
            preuves.append(ligne.strip())
    return {
        "cellule_atteinte": bool(preuves),
        "aka_reussie": "Network authentication successful" in texte,
        "refus": refus,
        "motif": motif,
        "preuves": preuves[:8],
    }


def rendre_verdict(attache, refus, reponse):
    """attache : l'UE a une adresse IP ; refus : code de refus réseau ; reponse : ligne CSV du client."""
    if not attache:
        return "REFUSE_RESEAU" if refus else "INDETERMINE"
    if not reponse:
        return "INDETERMINE"
    vrai = lambda cle: str(reponse.get(cle, "")).strip().lower() == "true"
    if not vrai("sim_ok"):
        return "REFUSE_SIM"
    if not vrai("face_ok"):
        return "REFUSE_BIOMETRIE"
    return "AUTORISE" if vrai("accepted") else "INDETERMINE"


def cle_alteree(k):
    """Même clé avec le dernier chiffre hexadécimal changé."""
    return k[:-1] + format(int(k[-1], 16) ^ 1, "x")


def lire_cle(chemin):
    section = None
    for ligne in Path(chemin).read_text().splitlines():
        ligne = ligne.split("#", 1)[0].strip()
        if ligne.startswith("["):
            section = ligne.strip("[]").lower()
        elif section == "usim" and "=" in ligne:
            nom, valeur = (x.strip() for x in ligne.split("=", 1))
            if nom.lower() == "k" and re.fullmatch(r"[0-9a-fA-F]{32}", valeur):
                return valeur.lower()
    raise ErreurDemo(f"Clé K introuvable dans {chemin}")


# --------------------------------------------------------------------------- accès au système
class Banc:
    """Toutes les actions réelles : processus radio, réseau, serveur, client."""

    def __init__(self):
        self.radio = []
        self.serveur = None
        self.dossier = None
        self.annule = False

    @staticmethod
    def _cmd(*args, timeout=30):
        return subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout)

    def verifier(self, photos=True):
        if os.geteuid() != 0:
            raise ErreurDemo("Il faut les droits administrateur : lancez la commande avec sudo.")
        for outil in ("srsenb", "srsue", "stdbuf", "ip", "pgrep"):
            if not shutil.which(outil):
                raise ErreurDemo(f"Commande introuvable : {outil}")
        fichiers = [PYTHON, KIT / "auth/users.json", KIT / "auth/client.py"]
        fichiers += [CONFIG / f for f in ("enb.conf", "ue.conf", "sib.conf", "rr.conf", "rb.conf")]
        if photos:
            fichiers += [PHOTOS / c["photo"] for c in CAS.values()]
        for f in fichiers:
            if not f.exists():
                raise ErreurDemo(f"Fichier manquant : {f}")
        for nom in ("srsenb", "srsue"):
            if self._cmd("pgrep", "-x", nom).returncode == 0:
                raise ErreurDemo(f"{nom} tourne déjà. Arrêtez 02_run_lte.sh (Ctrl+C dans son terminal) puis relancez.")
        for service in ("open5gs-mmed", "open5gs-hssd", "open5gs-upfd"):
            if self._cmd("systemctl", "is-active", "--quiet", service).returncode != 0:
                raise ErreurDemo(f"Le service {service} n'est pas actif.")
        if PASSERELLE not in self._cmd("ip", "-4", "addr", "show", "ogstun").stdout:
            raise ErreurDemo("Interface ogstun absente : lancez lte/01_configure_open5gs.sh.")
        self._cmd("ip", "netns", "add", NETNS)  # sans effet s'il existe déjà

    # ----- serveur d'authentification
    @staticmethod
    def _titre_serveur():
        ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with ouvreur.open(f"{SERVEUR}/openapi.json", timeout=2) as r:
                return json.load(r)["info"]["title"]
        except Exception:
            return None

    def demarrer_serveur(self):
        titre = self._titre_serveur()
        if titre == TITRE_SERVEUR:
            return "serveur d'authentification déjà actif"
        if titre:
            raise ErreurDemo(f"Un autre service répond sur {SERVEUR}.")
        journal = tempfile.NamedTemporaryFile(prefix="demo_serveur_", suffix=".log", delete=False)
        self.serveur = subprocess.Popen(
            [str(PYTHON), "-m", "uvicorn", "server:app", "--app-dir", str(KIT / "auth"),
             "--host", PASSERELLE, "--port", "8000"],
            stdin=subprocess.DEVNULL, stdout=journal, stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(60):
            if self._titre_serveur() == TITRE_SERVEUR:
                return "serveur d'authentification démarré"
            if self.serveur.poll() is not None:
                break
            time.sleep(0.5)
        raise ErreurDemo(f"Le serveur d'authentification n'a pas démarré (journal : {journal.name})")

    # ----- radio
    def demarrer_radio(self, imsi, k, prb=PRB, opc=None):
        """opc : à fournir quand l'abonné n'a pas l'OPc de ue.conf (autres abonnés d'Open5GS)."""
        # Dossier neuf : srsUE ne trouve aucun fichier .ctxt et refait donc l'AKA complète.
        self.dossier = Path(tempfile.mkdtemp(prefix="demo_lte_"))
        enb = (CONFIG / "enb.conf").read_text()
        for cle, fichier in (("sib_config", "sib.conf"), ("rr_config", "rr.conf"), ("rb_config", "rb.conf")):
            enb = re.sub(rf"(?m)^{cle}\s*=.*$", f"{cle} = {CONFIG / fichier}", enb)
        (self.dossier / "enb.conf").write_text(enb)
        debit = DEBITS[prb]
        self._lancer("enb", [
            "srsenb", f"--enb.n_prb={prb}",
            "--rf.device_args=fail_on_disconnect=true,tx_port=tcp://*:2000,"
            f"rx_port=tcp://localhost:2001,id=enb,base_srate={debit}",
            f"--log.filename={self.dossier / 'enb.log'}", str(self.dossier / "enb.conf")])
        self.attendre(3)
        if self.radio[0].poll() is not None:
            raise ErreurDemo(f"L'eNodeB n'a pas démarré (journal : {self.dossier / 'enb.console'})")
        self._lancer("ue", [
            "srsue",
            "--rf.device_args=tx_port=tcp://*:2001,"
            f"rx_port=tcp://localhost:2000,id=ue,base_srate={debit}",
            f"--usim.imsi={imsi}", f"--usim.k={k}", *([f"--usim.opc={opc}"] if opc else []),
            f"--gw.netns={NETNS}",
            "--log.nas_level=info", f"--log.filename={self.dossier / 'ue.log'}",
            str(CONFIG / "ue.conf")])

    def _lancer(self, nom, commande):
        with open(self.dossier / f"{nom}.console", "wb") as sortie:
            self.radio.append(subprocess.Popen(
                ["stdbuf", "-oL", "-eL", *commande], cwd=self.dossier, stdin=subprocess.DEVNULL,
                stdout=sortie, stderr=subprocess.STDOUT, start_new_session=True))

    def journaux_ue(self):
        texte = ""
        for nom in ("ue.console", "ue.log"):
            f = self.dossier / nom
            if f.exists():
                texte += f.read_text(errors="replace") + "\n"
        return texte

    def ue_en_vie(self):
        return len(self.radio) == 2 and self.radio[1].poll() is None

    def adresse_ue(self):
        r = self._cmd("ip", "netns", "exec", NETNS, "ip", "-4", "addr", "show", "tun_srsue")
        m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", r.stdout)
        return m.group(1) if m else None

    def journal_reseau(self, depuis, imsi):
        r = self._cmd("journalctl", "-u", "open5gs-mmed", "-u", "open5gs-hssd",
                      f"--since=@{int(depuis)}", "--no-pager", "-o", "cat")
        lignes = [re.sub(r"\x1b\[[0-9;]*m", "", x).strip() for x in r.stdout.splitlines()]
        utiles = [x for x in lignes if imsi in x or re.search(r"(?i)reject|authentication|cannot find", x)]
        return [re.sub(r"\s*\(\.\./src/[^)]*\)", "", x) for x in utiles][-8:]

    @staticmethod
    def _arreter_processus(p):
        if p is None or p.poll() is not None:
            return
        for sig, delai in ((signal.SIGINT, 8), (signal.SIGKILL, 5)):
            try:
                os.killpg(p.pid, sig)
                p.wait(timeout=delai)
                return
            except ProcessLookupError:
                return
            except subprocess.TimeoutExpired:
                pass

    def arreter_radio(self):
        for p in reversed(self.radio):  # l'UE d'abord, pour qu'il se détache
            self._arreter_processus(p)
        self.radio = []

    def supprimer_journaux(self):
        if self.dossier:
            shutil.rmtree(self.dossier, ignore_errors=True)
            self.dossier = None

    def arreter(self):
        self.arreter_radio()
        self._arreter_processus(self.serveur)
        self.serveur = None

    # ----- client applicatif, exécuté dans le namespace de l'UE
    def authentifier(self, imsi, photo, etiquette):
        self._cmd("ip", "netns", "exec", NETNS, "ip", "route", "replace", "default", "dev", "tun_srsue")
        self._cmd("ip", "netns", "exec", NETNS, "ping", "-c", "3", "-W", "3", PASSERELLE)
        erreur = "aucune réponse"
        for essai in range(3):
            sortie = self.dossier / f"client_{essai}.csv"
            r = self._cmd("ip", "netns", "exec", NETNS, str(PYTHON), str(KIT / "auth/client.py"),
                          "--server", SERVEUR, "--imsi", imsi, "--probe", str(PHOTOS / photo),
                          "--mode", "image", "-n", "1", "--user-label", etiquette,
                          "--out", str(sortie), timeout=120)
            if sortie.exists():
                with open(sortie, newline="") as f:
                    for ligne in csv.DictReader(f):
                        if not ligne["error"]:
                            return ligne, None
                        erreur = ligne["error"]
            else:
                erreur = (r.stderr.strip().splitlines() or ["erreur du client"])[-1]
        return None, erreur

    def attendre(self, secondes):
        if self.annule:
            raise KeyboardInterrupt
        time.sleep(secondes)


# --------------------------------------------------------------------------- déroulement
def attendre_attache(banc, delai=DELAI_ATTACHE):
    """Attend une adresse IP ou un refus explicite. Renvoie (adresse ou None, analyse).

    Sans adresse IP, la radio est arrêtée : srsUE vide alors ses journaux.
    """
    attache, analyse = None, analyser_ue("")
    fin = time.time() + delai
    while time.time() < fin:
        analyse = analyser_ue(banc.journaux_ue())
        attache = banc.adresse_ue()
        if attache or analyse["refus"] or not banc.ue_en_vie():
            break
        banc.attendre(0.5)
    if not attache:
        banc.arreter_radio()
        finale = analyser_ue(banc.journaux_ue())
        if finale["preuves"]:
            analyse = finale
    return attache, analyse


def jouer_cas(nom, banc, emettre, k, delai=DELAI_ATTACHE):
    """Joue un cas ; emettre(etape, statut, message, **details). Renvoie le résultat."""
    cas = CAS[nom]
    resultat = {"horodatage": datetime.now().isoformat(timespec="seconds"), "cas": nom,
                "imsi": cas["imsi"], "attendu": cas["attendu"], "verdict": "INDETERMINE",
                "conforme": False, "attache": False, "motif_reseau": "", "sim_ok": "",
                "face_ok": "", "distance": "", "t_total_ms": ""}
    attache, analyse, reponse = None, analyser_ue(""), None
    depuis = time.time()
    try:
        emettre("radio", "en_cours", f"Démarrage de l'eNodeB et de l'UE (IMSI {cas['imsi']})")
        banc.demarrer_radio(cas["imsi"], cle_alteree(k) if cas["mauvaise_cle"] else k)
        emettre("reseau", "en_cours", "Attachement LTE et authentification AKA en cours")
        attache, analyse = attendre_attache(banc, delai)

        if attache:
            emettre("radio", "ok", "Cellule LTE trouvée")
            emettre("reseau", "ok", f"SIM authentifiée par Open5GS, adresse IP {attache}")
            emettre("sim", "en_cours", "Envoi du défi SIM et de la photo au serveur")
            reponse, erreur = banc.authentifier(cas["imsi"], cas["photo"], nom)
            if reponse is None:
                emettre("sim", "erreur", f"Pas de réponse du serveur : {erreur}")
    finally:
        banc.arreter_radio()

    analyse_finale = analyser_ue(banc.journaux_ue())
    preuves = analyse_finale["preuves"] or analyse["preuves"]
    if not attache:
        if analyse["refus"]:
            emettre("radio", "ok", "Cellule LTE trouvée")
            emettre("reseau", "refus", analyse["motif"])
        elif analyse["cellule_atteinte"]:
            emettre("radio", "ok", "Cellule LTE trouvée")
            emettre("reseau", "erreur", "Pas d'adresse IP et aucun refus explicite dans les journaux")
        else:
            emettre("radio", "erreur", "L'UE n'a pas pu dialoguer avec le réseau")

    verdict = rendre_verdict(bool(attache), analyse["refus"], reponse)
    if reponse:
        sim = reponse["sim_ok"] == "True"
        visage = reponse["face_ok"] == "True"
        emettre("sim", "ok" if sim else "refus",
                "Réponse au défi correcte" if sim else "Réponse au défi incorrecte")
        distance = reponse["distance"] or "visage non détecté"
        emettre("visage", "ok" if visage else "refus",
                f"{'Visage reconnu' if visage else 'Visage non reconnu'} (distance : {distance}, seuil : 0.6)")
        resultat.update({c: reponse[c] for c in ("sim_ok", "face_ok", "distance", "t_total_ms")})
    else:
        for etape in ("sim", "visage"):
            if not (attache and etape == "sim"):
                emettre(etape, "non_atteint", "Étape jamais atteinte")

    resultat.update(verdict=verdict, conforme=verdict == cas["attendu"], attache=bool(attache),
                    motif_reseau=analyse["motif"] or "")
    journal = banc.journal_reseau(depuis, cas["imsi"])
    if verdict == "INDETERMINE":
        conserve = f" Journaux conservés dans {banc.dossier}"
    else:
        conserve = ""
        banc.supprimer_journaux()
    emettre("verdict", {"AUTORISE": "ok", "INDETERMINE": "erreur"}.get(verdict, "refus"),
            LIBELLES[verdict] + conserve, verdict=verdict, conforme=resultat["conforme"],
            preuves_ue=preuves, preuves_reseau=journal)
    return resultat


def enregistrer(resultats, fichier):
    fichier.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not fichier.exists()
    with open(fichier, "a", newline="") as f:
        w = csv.DictWriter(f, list(resultats[0]))
        if nouveau:
            w.writeheader()
        w.writerows(resultats)
    commun.rendre_a_l_utilisateur(fichier.parent, fichier)
    for r in resultats:
        commun.journaliser("demo", "verdict", cas=r["cas"], imsi=r["imsi"], verdict=r["verdict"],
                           conforme=r["conforme"])


def fichier_resultats():
    return RESULTATS / f"demo_{datetime.now():%Y%m%d_%H%M%S}.csv"


def interrompre_proprement():
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)


def main(noms):
    inconnus = [n for n in noms if n not in CAS]
    if inconnus:
        print(f"Cas inconnu : {', '.join(inconnus)}. Choix : {', '.join(CAS)}")
        return 2
    symboles = {"en_cours": "…", "ok": "\033[32m✔\033[0m", "refus": "\033[31m✘\033[0m",
                "erreur": "\033[33m!\033[0m", "non_atteint": "–"}

    def afficher(etape, statut, message, **details):
        if etape != "verdict":
            print(f"  {symboles[statut]} {etape:<7} {message}", flush=True)
            return
        for titre, cle in (("Journal UE", "preuves_ue"), ("Journal Open5GS", "preuves_reseau")):
            if details[cle]:
                print(f"    {titre} :")
                for ligne in details[cle]:
                    print(f"      {ligne}")
        couleur = {"ok": 42, "refus": 41, "erreur": 43}[statut]
        suite = "conforme à l'attendu" if details["conforme"] else "NON conforme à l'attendu"
        print(f"  \033[{couleur};97m {message} \033[0m ({suite})\n", flush=True)

    interrompre_proprement()
    banc = Banc()
    resultats, sortie = [], fichier_resultats()
    try:
        banc.verifier()
        k = lire_cle(CONFIG / "ue.conf")
        print(banc.demarrer_serveur())
        commun.journal_de_lancement("demo", cas=noms or list(CAS))
        for nom in noms or list(CAS):
            print(f"\n=== {CAS[nom]['titre']} : {CAS[nom]['description']}")
            resultats.append(jouer_cas(nom, banc, afficher, k))
            enregistrer(resultats[-1:], sortie)
            banc.attendre(2)  # libération des ports ZeroMQ
    except ErreurDemo as e:
        print(f"Erreur : {e}")
        return 1
    except KeyboardInterrupt:
        print("\nInterrompu.")
        return 130
    finally:
        banc.arreter()
    print("Bilan :")
    for r in resultats:
        print(f"  {'OK ' if r['conforme'] else 'ÉCHEC'}  {r['cas']:<13} {r['verdict']}")
    print(f"Résultats enregistrés dans {sortie}")
    return 0 if all(r["conforme"] for r in resultats) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
