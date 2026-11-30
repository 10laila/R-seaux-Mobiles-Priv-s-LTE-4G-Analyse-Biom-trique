#!/usr/bin/env python3
"""
Application utilisateur : information -> IMSI -> vérification SIM -> visage -> décision.

Usage (arrêter d'abord 02_run_lte.sh et la démonstration), depuis kit/ :
  sudo .venv-biometrie/bin/python app/application.py
puis ouvrir http://127.0.0.1:8081

Vérification SIM : (1) IMSI enregistré dans Open5GS, (2) attachement LTE réel avec la clé
de cet abonné (AKA), (3) défi-réponse avec le serveur d'authentification.
La limite de tentatives est appliquée par cette application, pas par server.py.
"""
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KIT / "scripts"), str(KIT / "demo")]
import abonnes  # noqa: E402
import commun  # noqa: E402
import moteur  # noqa: E402

PAGE = Path(__file__).with_name("index.html")
TAILLE_MAX = 3_000_000


def cle_enrolee(imsi):
    """Clé K de l'abonné enrôlé (ce que contiendrait sa carte SIM), sinon None."""
    utilisateur = json.loads((KIT / "auth/users.json").read_text()).get(imsi)
    return utilisateur["ki"] if utilisateur and utilisateur.get("template") else None


def envoyer(imsi, mode, jpeg):
    r = subprocess.run(["ip", "netns", "exec", moteur.NETNS, str(moteur.PYTHON), str(KIT / "app/envoi.py"),
                        "--imsi", imsi, "--mode", mode], input=jpeg, capture_output=True, timeout=120)
    if r.returncode:
        raise RuntimeError((r.stderr.decode(errors="replace").strip().splitlines() or ["échec de l'envoi"])[-1])
    return json.loads(r.stdout.decode().strip().splitlines()[-1])


class Limiteur:
    """Au-delà de `maximum` échecs, l'IMSI est bloqué pendant `duree` secondes."""

    def __init__(self, maximum, duree, horloge=time.monotonic):
        self.maximum, self.duree, self.horloge = maximum, duree, horloge
        self.echecs, self.bloques = {}, {}

    def attente(self, imsi):
        reste = self.bloques.get(imsi, 0) - self.horloge()
        if reste <= 0:
            self.bloques.pop(imsi, None)
        return max(0, int(reste + 0.999))

    def restantes(self, imsi):
        return 0 if self.attente(imsi) else self.maximum - self.echecs.get(imsi, 0)

    def echec(self, imsi):
        self.echecs[imsi] = self.echecs.get(imsi, 0) + 1
        if self.echecs[imsi] >= self.maximum:
            self.bloques[imsi] = self.horloge() + self.duree
            self.echecs.pop(imsi)

    def reussite(self, imsi):
        self.echecs.pop(imsi, None)


class Application:
    """État d'une session. Phases : accueil, sim, visage, envoi, accepte, refuse."""

    def __init__(self, banc, limiteur, abonne=abonnes.abonne_existe, cle=cle_enrolee, envoi=envoyer):
        self.banc, self.limiteur = banc, limiteur
        self.abonne, self.cle, self.envoi = abonne, cle, envoi
        self.verrou = threading.Lock()
        self.phase, self.message, self.imsi, self.decision = "accueil", "", None, None

    def etat(self):
        with self.verrou:
            return {"phase": self.phase, "message": self.message, "imsi": self.imsi, "decision": self.decision,
                    "restantes": self.limiteur.restantes(self.imsi) if self.imsi else self.limiteur.maximum}

    def _passer(self, phase, message="", decision=None):
        with self.verrou:
            self.phase, self.message, self.decision = phase, message, decision

    def _refuser(self, motif, compter=True):
        if compter:
            self.limiteur.echec(self.imsi)
            attente = self.limiteur.attente(self.imsi)
            if attente:
                motif += f". Trop d'échecs : IMSI bloqué pendant {attente} s"
        commun.journaliser("application", "refus", imsi=self.imsi, motif=motif)
        self.banc.arreter_radio()
        self.banc.supprimer_journaux()
        self._passer("refuse", motif)

    def demarrer(self, imsi, consentement):
        """Réserve la session et lance la vérification SIM. Renvoie un message d'erreur ou None."""
        if consentement is not True:
            return "Vous devez accepter les conditions d'information."
        if not abonnes.imsi_valide(imsi):
            return "Un IMSI comporte exactement 15 chiffres."
        with self.verrou:
            if self.phase in ("sim", "envoi", "visage"):
                return "Une session est déjà en cours."
            attente = self.limiteur.attente(imsi)
            if attente:
                return f"IMSI bloqué après trop d'échecs. Réessayez dans {attente} s."
            self.imsi, self.phase, self.decision = imsi, "sim", None
            self.message = "Recherche de l'abonné dans Open5GS"
        threading.Thread(target=self.verifier_sim, daemon=True).start()
        return None

    def verifier_sim(self):
        try:
            if not self.abonne(self.imsi):
                return self._refuser("IMSI inconnu d'Open5GS")
            cle = self.cle(self.imsi)
            if not cle:
                return self._refuser("Abonné sans visage enrôlé sur le serveur", compter=False)
            self._passer("sim", "Attachement LTE et authentification AKA (environ 20 s)")
            self.banc.verifier(photos=False)
            self.banc.demarrer_serveur()
            self.banc.demarrer_radio(self.imsi, cle)
            adresse, analyse = moteur.attendre_attache(self.banc)
            if adresse:
                commun.journaliser("application", "sim_validee", imsi=self.imsi)
                self._passer("visage", f"SIM authentifiée par le réseau (adresse {adresse})")
            elif analyse["refus"]:
                self._refuser(analyse["motif"])
            else:
                self._refuser("Problème technique : l'UE ne s'est pas attaché", compter=False)
        except Exception as e:
            commun.journaliser("application", "panne", imsi=self.imsi, erreur=f"{type(e).__name__}: {e}")
            self.banc.arreter_radio()
            self._passer("refuse", f"Problème technique : {e}")

    def presenter(self, mode, jpeg):
        """Envoie la photo et applique la décision. Renvoie un message d'erreur ou None."""
        with self.verrou:  # une seule tentative à la fois : la limite ne peut pas être contournée
            if self.phase != "visage":
                return "La SIM n'est pas encore validée."
            self.phase, self.message = "envoi", "Envoi à travers le réseau LTE"
        try:
            r = self.envoi(self.imsi, mode, jpeg)
        except Exception as e:
            commun.journaliser("application", "panne", imsi=self.imsi, erreur=f"{type(e).__name__}: {e}")
            self._passer("visage", f"Problème technique, tentative non comptée : {e}")
            return None
        finally:
            del jpeg  # la photo n'est conservée nulle part après la décision
        decision = {c: r.get(c) for c in ("mode", "sim_ok", "face_ok", "accepted", "distance",
                                          "payload_bytes", "t_total_ms")}
        commun.journaliser("application", "decision", imsi=self.imsi, **decision)
        if r.get("accepted") is True:
            self.limiteur.reussite(self.imsi)
            self.banc.arreter_radio()
            self.banc.supprimer_journaux()
            self._passer("accepte", "Accès autorisé", decision)
            return None
        if r.get("sim_ok") is False:
            motif = "Le serveur a refusé la réponse SIM"
        elif r.get("distance") is None:
            motif = "Aucun visage détecté"
        else:
            motif = "Visage non reconnu"
        self.limiteur.echec(self.imsi)
        if self.limiteur.restantes(self.imsi):
            self._passer("visage", f"{motif}. Vous pouvez réessayer.", decision)
        else:
            self.banc.arreter_radio()
            self.banc.supprimer_journaux()
            self._passer("refuse", f"{motif}. Trop d'échecs : IMSI bloqué pendant "
                                   f"{self.limiteur.attente(self.imsi)} s", decision)
        return None

    def terminer(self):
        with self.verrou:
            if self.phase in ("sim", "envoi"):
                return "Une opération est en cours, patientez."
            self.phase, self.message, self.imsi, self.decision = "accueil", "", None, None
        self.banc.arreter_radio()
        self.banc.supprimer_journaux()
        return None


def fabriquer_gestionnaire(app, port, parametres):
    hotes = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Gestionnaire(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def repondre(self, code, corps, type_mime="application/json; charset=utf-8"):
            if not isinstance(corps, bytes):
                corps = json.dumps(corps).encode()
            self.send_response(code)
            self.send_header("Content-Type", type_mime)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def do_GET(self):
            if self.headers.get("Host") not in hotes:
                return self.repondre(403, {"erreur": "hôte refusé"})
            if self.path == "/":
                self.repondre(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/etat":
                self.repondre(200, app.etat())
            elif self.path == "/api/infos":
                self.repondre(200, {"maximum": app.limiteur.maximum, "blocage": app.limiteur.duree,
                                    "imsi": parametres["IMSI"]})
            else:
                self.repondre(404, {"erreur": "introuvable"})

        def do_POST(self):
            # En-tête personnalisé : un autre site web ne peut pas l'envoyer sans autorisation.
            if self.headers.get("Host") not in hotes or self.headers.get("X-App") != "1":
                return self.repondre(403, {"erreur": "requête refusée"})
            try:
                taille = int(self.headers.get("Content-Length", 0))
            except ValueError:
                taille = -1
            if not 0 <= taille <= TAILLE_MAX:
                return self.repondre(413, {"erreur": "requête trop volumineuse"})
            corps = self.rfile.read(taille)
            if self.path == "/api/sim":
                try:
                    d = json.loads(corps)
                    erreur = app.demarrer(d.get("imsi"), d.get("consentement"))
                except (ValueError, AttributeError):
                    erreur = "Requête illisible"
            elif self.path == "/api/visage":
                mode = self.headers.get("X-Mode")
                if mode not in ("image", "template") or not corps.startswith(b"\xff\xd8"):
                    erreur = "Une photo JPEG et un mode sont nécessaires."
                else:
                    erreur = app.presenter(mode, corps)
            elif self.path == "/api/terminer":
                erreur = app.terminer()
            else:
                return self.repondre(404, {"erreur": "introuvable"})
            self.repondre(409 if erreur else 200, {"erreur": erreur} if erreur else app.etat())

    return Gestionnaire


def main():
    p = commun.parametres()
    moteur.interrompre_proprement()
    banc = moteur.Banc()
    try:
        banc.verifier(photos=False)
    except moteur.ErreurDemo as e:
        raise SystemExit(f"Erreur : {e}")
    app = Application(banc, Limiteur(int(p["APP_MAX_TENTATIVES"]), int(p["APP_BLOCAGE_SECONDES"])))
    port = int(p["APP_PORT"])
    serveur = ThreadingHTTPServer(("127.0.0.1", port), fabriquer_gestionnaire(app, port, p))
    commun.journal_de_lancement("application")
    print(f"Application prête : http://127.0.0.1:{port}   (Ctrl+C pour arrêter)")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")
    finally:
        banc.annule = True
        banc.arreter()
        serveur.server_close()


if __name__ == "__main__":
    main()
