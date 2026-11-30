#!/usr/bin/env python3
"""
Interface unique du projet : réseau LTE, authentification SIM + visage en direct,
mesures, calculs, schémas et comparaisons.

Depuis kit/ :
  sudo .venv-biometrie/bin/python interface/serveur.py     # tout, y compris le direct
  .venv-biometrie/bin/python interface/serveur.py          # consultation seule
puis ouvrir http://127.0.0.1:8090   (arrêter d'abord l'application, la démo et 02_run_lte.sh
pour utiliser le direct : un seul programme peut piloter la radio).
"""
import json
import re
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent
KIT = ICI.parent
sys.path[:0] = [str(ICI), str(KIT / "scripts"), str(KIT / "demo"), str(KIT / "app")]
import application  # noqa: E402
import commun  # noqa: E402
import donnees  # noqa: E402
import moteur  # noqa: E402

PORT = 8090
PORT_IPERF = "5202"
STATIQUES = {"/": ("page.html", "text/html"), "/style.css": ("style.css", "text/css"),
             "/graphiques.js": ("graphiques.js", "text/javascript"),
             "/schemas.js": ("schemas.js", "text/javascript"),
             "/pages.js": ("pages.js", "text/javascript"),
             "/direct.js": ("direct.js", "text/javascript")}
IN_NS = ["ip", "netns", "exec", moteur.NETNS]


class BancInterface(moteur.Banc):
    """Comme le banc de la démonstration, mais la radio peut rester active après la
    décision pour mesurer RTT et débit ; les preuves des journaux sont conservées."""

    maintenir = False
    preuves = ()

    def relever_preuves(self):
        if self.dossier and self.dossier.exists():
            self.preuves = moteur.analyser_ue(self.journaux_ue())["preuves"]
        return list(self.preuves)

    def arreter_radio(self):
        if not self.maintenir:
            self.relever_preuves()
            super().arreter_radio()

    def supprimer_journaux(self):
        if not self.maintenir:
            super().supprimer_journaux()


class Session(application.Application):
    """L'application utilisateur, avec chronologie et mesures en direct."""

    def __init__(self, banc, limiteur):
        super().__init__(banc, limiteur, envoi=self._envoyer)
        self.chronologie, self.debut = [], None
        self.historique, self.mesures, self.mesure_en_cours = [], {}, None
        self.dernier, self.coeur = None, []

    def _envoyer(self, imsi, mode, jpeg):
        r = application.envoyer(imsi, mode, jpeg)
        self.dernier = r
        self.historique.append({"heure": time.strftime("%H:%M:%S"), "imsi": imsi, **{
            c: r.get(c) for c in ("mode", "sim_ok", "face_ok", "accepted", "distance",
                                  "payload_bytes", "t_total_ms", "server_ms")}})
        return r

    def _passer(self, phase, message="", decision=None):
        super()._passer(phase, message, decision)
        if self.debut is not None:
            self.chronologie.append({"t": round(time.monotonic() - self.debut, 2),
                                     "phase": phase, "message": message})

    def demarrer(self, imsi, consentement):
        if self.mesure_en_cours:
            return "Une mesure est en cours, patientez."
        if self.phase in ("accueil", "accepte", "refuse"):
            self._liberer()
        erreur = super().demarrer(imsi, consentement)
        return erreur

    def verifier_sim(self):
        self.chronologie, self.debut = [], time.monotonic()
        self.mesures, self.dernier, self.coeur = {}, None, []
        self.banc.preuves = ()
        depuis = time.time() - 1
        self._passer("sim", "Recherche de l'abonné dans Open5GS (HSS / MongoDB)")
        super().verifier_sim()
        try:
            self.coeur = self.banc.journal_reseau(depuis, self.imsi)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if self.phase == "visage":
            self.mesurer("ping")

    def _refuser(self, motif, compter=True):
        self.banc.maintenir = False
        super()._refuser(motif, compter)

    def presenter(self, mode, jpeg):
        if self.mesure_en_cours:
            return "Une mesure est en cours, patientez."
        self.banc.maintenir = True
        erreur = super().presenter(mode, jpeg)
        if self.phase == "refuse":
            self._liberer()
        return erreur

    def _liberer(self):
        self.banc.maintenir = False
        self.banc.arreter_radio()
        self.banc.supprimer_journaux()

    def terminer(self):
        if self.phase in ("sim", "envoi") or self.mesure_en_cours:
            return "Une opération est en cours, patientez."
        self.banc.maintenir = False
        erreur = super().terminer()
        self.debut = None
        return erreur

    # ----- mesures en direct à travers la radio
    def mesurer(self, genre):
        with self.verrou:
            if genre not in ("ping", "debit"):
                return "Mesure inconnue."
            if self.phase not in ("visage", "accepte") or not self.banc.ue_en_vie():
                return "Il faut d'abord un UE attaché (SIM validée)."
            if self.mesure_en_cours:
                return "Une mesure est déjà en cours."
            self.mesure_en_cours = genre
        threading.Thread(target=self._mesure, args=(genre,), daemon=True).start()
        return None

    def _mesure(self, genre):
        passerelle = moteur.PASSERELLE
        try:
            self.banc._cmd(*IN_NS, "ip", "route", "replace", "default", "dev", "tun_srsue")
            if genre == "ping":
                r = self.banc._cmd(*IN_NS, "ping", "-c", "20", "-i", "0.2", "-W", "3", passerelle)
                temps = [float(x) for x in re.findall(r"time=([0-9.]+)", r.stdout)]
                pertes = re.search(r"([0-9.]+)% packet loss", r.stdout)
                self.mesures["ping"] = {"temps": temps, "pertes": float(pertes.group(1)) if pertes else None}
            else:
                resultat = {"prb": moteur.PRB}
                for sens, option in (("montant", []), ("descendant", ["-R"])):
                    serveur = subprocess.Popen(["iperf3", "-s", "-1", "-B", passerelle, "-p", PORT_IPERF],
                                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    try:
                        time.sleep(0.7)
                        r = self.banc._cmd(*IN_NS, "iperf3", "-c", passerelle, "-p", PORT_IPERF,
                                           "-t", "5", "-J", *option, timeout=40)
                        fin = json.loads(r.stdout)["end"]["sum_received"]
                        resultat[sens] = round(fin["bits_per_second"] / 1e6, 2)
                    finally:
                        if serveur.poll() is None:
                            serveur.terminate()
                        serveur.wait(timeout=10)
                self.mesures["debit"] = resultat
            commun.journaliser("interface", "mesure", genre=genre, resultat=self.mesures[genre])
        except Exception as e:
            self.mesures["erreur"] = f"Mesure {genre} impossible : {type(e).__name__}"
        finally:
            self.mesure_en_cours = None

    def etat_complet(self):
        etat = self.etat()
        etat.update(
            direct=True, chronologie=list(self.chronologie), mesures=dict(self.mesures),
            mesure_en_cours=self.mesure_en_cours, historique=list(self.historique),
            preuves=self.banc.relever_preuves(), coeur=self.coeur,
            adresse=self.banc.adresse_ue() if self.banc.ue_en_vie() else None)
        return etat


def fabriquer_gestionnaire(session, raison, port=PORT):
    hotes = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Gestionnaire(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def repondre(self, code, corps, type_mime="application/json"):
            if not isinstance(corps, bytes):
                corps = json.dumps(corps, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", f"{type_mime}; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def do_GET(self):
            if self.headers.get("Host") not in hotes:
                return self.repondre(403, {"erreur": "hôte refusé"})
            chemin = self.path.split("?")[0]
            if chemin in STATIQUES:
                nom, type_mime = STATIQUES[chemin]
                self.repondre(200, (ICI / nom).read_bytes(), type_mime)
            elif chemin == "/api/donnees":
                self.repondre(200, donnees.tout())
            elif chemin == "/api/services":
                self.repondre(200, donnees.services())
            elif chemin == "/api/etat":
                self.repondre(200, session.etat_complet() if session else
                              {"direct": False, "raison": raison, "phase": "accueil"})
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
            if not 0 <= taille <= application.TAILLE_MAX:
                return self.repondre(413, {"erreur": "requête trop volumineuse"})
            corps = self.rfile.read(taille)
            if session is None:
                return self.repondre(409, {"erreur": raison})
            erreur = "Requête illisible"
            try:
                if self.path == "/api/sim":
                    d = json.loads(corps)
                    erreur = session.demarrer(d.get("imsi"), d.get("consentement"))
                elif self.path == "/api/visage":
                    mode = self.headers.get("X-Mode")
                    if mode not in ("image", "template") or not corps.startswith(b"\xff\xd8"):
                        erreur = "Une photo JPEG et un mode sont nécessaires."
                    else:
                        erreur = session.presenter(mode, corps)
                elif self.path == "/api/mesurer":
                    erreur = session.mesurer(json.loads(corps).get("genre"))
                elif self.path == "/api/terminer":
                    erreur = session.terminer()
                else:
                    return self.repondre(404, {"erreur": "introuvable"})
            except (ValueError, AttributeError):
                pass
            self.repondre(409 if erreur else 200, {"erreur": erreur} if erreur else session.etat_complet())

    return Gestionnaire


def main():
    p = commun.parametres()
    port = int(p.get("INTERFACE_PORT", PORT))
    moteur.interrompre_proprement()
    banc, session, raison = BancInterface(), None, ""
    try:
        banc.verifier(photos=False)
        session = Session(banc, application.Limiteur(int(p["APP_MAX_TENTATIVES"]),
                                                     int(p["APP_BLOCAGE_SECONDES"])))
    except moteur.ErreurDemo as e:
        raison = str(e)
    try:
        serveur = ThreadingHTTPServer(("127.0.0.1", port), fabriquer_gestionnaire(session, raison, port))
    except OSError as e:
        raise SystemExit(f"Erreur : port {port} indisponible ({e.strerror}). Une interface tourne déjà ?")
    commun.journal_de_lancement("interface", direct=session is not None)
    print(f"Interface prête : http://127.0.0.1:{port}   (Ctrl+C pour arrêter)")
    if raison:
        print(f"Mode consultation seule : {raison}")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")
    finally:
        # un second Ctrl+C ne doit pas couper l'arrêt : la radio resterait active
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        print("Arrêt de la radio et du serveur, patientez…", flush=True)
        banc.annule = True
        banc.maintenir = False
        banc.arreter()
        serveur.server_close()


if __name__ == "__main__":
    main()
