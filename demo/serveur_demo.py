#!/usr/bin/env python3
"""
Page web de la démonstration de contrôle d'accès (voir moteur.py).

Usage (depuis le dossier kit/, après avoir arrêté 02_run_lte.sh) :
  sudo .venv-biometrie/bin/python demo/serveur_demo.py
puis ouvrir http://127.0.0.1:8080 dans le navigateur.

Le serveur tourne en administrateur : il n'écoute que sur 127.0.0.1, n'accepte que
les noms de cas prévus et refuse les requêtes venant d'autres sites.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import moteur

PORT = 8080
PAGE = Path(__file__).with_name("index.html")


class Demo:
    def __init__(self, banc, cle):
        self.banc, self.cle = banc, cle
        self.verrou = threading.Lock()
        self.occupe = False
        self.file = []        # cas restant à jouer
        self.journal = {}     # cas -> liste d'événements
        self.erreur = ""
        self.sortie = moteur.fichier_resultats()

    def lancer(self, noms):
        with self.verrou:
            if self.occupe:
                return False
            self.occupe, self.file, self.erreur = True, list(noms), ""
            for n in noms:
                self.journal.pop(n, None)
        threading.Thread(target=self._jouer, daemon=True).start()
        return True

    def _jouer(self):
        try:
            self.banc.verifier()
            self.banc.demarrer_serveur()
            while self.file:
                nom = self.file[0]
                with self.verrou:
                    self.journal[nom] = []

                def emettre(etape, statut, message, **details):
                    with self.verrou:
                        self.journal[nom].append(dict(etape=etape, statut=statut, message=message, **details))

                resultat = moteur.jouer_cas(nom, self.banc, emettre, self.cle)
                moteur.enregistrer([resultat], self.sortie)
                self.banc.attendre(2)
                with self.verrou:
                    self.file.pop(0)
        except moteur.ErreurDemo as e:
            self.erreur = str(e)
        except KeyboardInterrupt:
            self.erreur = "Interrompu."
        except Exception as e:  # afficher la panne dans la page
            self.erreur = f"{type(e).__name__} : {e}"
        finally:
            self.banc.arreter_radio()
            with self.verrou:
                self.occupe, self.file = False, []

    def etat(self):
        with self.verrou:
            return json.loads(json.dumps({
                "occupe": self.occupe, "en_cours": self.file[0] if self.file else None,
                "journal": self.journal, "erreur": self.erreur}))


def fabriquer_gestionnaire(demo, port):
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

        def hote_valide(self):
            if self.headers.get("Host") in hotes:
                return True
            self.repondre(403, {"erreur": "hôte refusé"})
            return False

        def do_GET(self):
            if not self.hote_valide():
                return
            if self.path == "/":
                self.repondre(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/cas":
                self.repondre(200, [{"nom": n, **{c: v[c] for c in ("titre", "description", "imsi", "attendu")},
                                     "libelle_attendu": moteur.LIBELLES[v["attendu"]]}
                                    for n, v in moteur.CAS.items()])
            elif self.path == "/api/etat":
                self.repondre(200, demo.etat())
            elif self.path.startswith("/photo/") and self.path[7:] in moteur.CAS:
                photo = moteur.PHOTOS / moteur.CAS[self.path[7:]]["photo"]
                if photo.exists():
                    self.repondre(200, photo.read_bytes(), "image/jpeg")
                else:
                    self.repondre(404, {"erreur": "photo absente"})
            else:
                self.repondre(404, {"erreur": "introuvable"})

        def do_POST(self):
            if not self.hote_valide():
                return
            # En-tête personnalisé : un autre site web ne peut pas l'envoyer sans autorisation.
            if self.path != "/api/lancer" or self.headers.get("X-Demo") != "1":
                return self.repondre(403, {"erreur": "requête refusée"})
            try:
                taille = min(int(self.headers.get("Content-Length", 0)), 1000)
                nom = json.loads(self.rfile.read(taille))["cas"]
                noms = list(moteur.CAS) if nom == "tous" else [nom] if nom in moteur.CAS else None
            except (ValueError, KeyError, TypeError):
                noms = None
            if not noms:
                return self.repondre(400, {"erreur": "cas inconnu"})
            if not demo.lancer(noms):
                return self.repondre(409, {"erreur": "un test est déjà en cours"})
            self.repondre(202, {"lance": noms})

    return Gestionnaire


def main():
    moteur.interrompre_proprement()
    banc = moteur.Banc()
    try:
        banc.verifier()
        cle = moteur.lire_cle(moteur.CONFIG / "ue.conf")
    except moteur.ErreurDemo as e:
        raise SystemExit(f"Erreur : {e}")
    demo = Demo(banc, cle)
    serveur = ThreadingHTTPServer(("127.0.0.1", PORT), fabriquer_gestionnaire(demo, PORT))
    print(f"Démonstration prête : http://127.0.0.1:{PORT}   (Ctrl+C pour arrêter)")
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
