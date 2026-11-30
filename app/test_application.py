#!/usr/bin/env python3
"""
Tests de l'application avec un faux réseau (ni radio ni sudo) : ils vérifient la logique
(SIM, consentement, limite de tentatives, accès web), pas la chaîne LTE.
Usage : .venv-biometrie/bin/python app/test_application.py
"""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import application as A

A.commun.journaliser = lambda *a, **k: None
IMSI = "001010123456780"
JPEG = b"\xff\xd8photo"


class FauxBanc:
    def __init__(self, ip="10.45.0.2", journal=""):
        self.ip, self.journal, self.radios = ip, journal, 0
    def verifier(self, photos=True): pass
    def demarrer_serveur(self): pass
    def demarrer_radio(self, imsi, k): self.radios += 1
    def journaux_ue(self): return self.journal
    def adresse_ue(self): return self.ip
    def ue_en_vie(self): return self.ip is not None or bool(self.journal)
    def arreter_radio(self): pass
    def supprimer_journaux(self): pass
    def attendre(self, s): pass


def reponse(accepte, distance=0.4, sim=True):
    return {"mode": "image", "sim_ok": sim, "face_ok": accepte, "accepted": accepte, "distance": distance}


def fabriquer(banc=None, envoi=None, abonne=True, cle="00" * 16, maximum=3, horloge=None):
    temps = horloge or [0.0]
    app = A.Application(banc or FauxBanc(), A.Limiteur(maximum, 300, lambda: temps[0]),
                        abonne=lambda i: abonne, cle=lambda i: cle,
                        envoi=envoi or (lambda *a: reponse(True)))
    return app


def sim(app):
    """Vérification SIM sans le fil d'exécution."""
    app.imsi, app.phase = IMSI, "sim"
    app.verifier_sim()
    return app.etat()


class Parcours(unittest.TestCase):
    def test_consentement_et_imsi_obligatoires(self):
        app = fabriquer()
        self.assertIsNotNone(app.demarrer(IMSI, False))
        self.assertIsNotNone(app.demarrer("123", True))
        self.assertEqual(app.etat()["phase"], "accueil")

    def test_acces_autorise(self):
        app = fabriquer()
        self.assertEqual(sim(app)["phase"], "visage")
        self.assertIsNone(app.presenter("image", JPEG))
        self.assertEqual(app.etat()["phase"], "accepte")

    def test_imsi_inconnu_sans_radio(self):
        banc = FauxBanc()
        self.assertEqual(sim(fabriquer(banc, abonne=False))["phase"], "refuse")
        self.assertEqual(banc.radios, 0)

    def test_non_enrole_non_compte(self):
        app = fabriquer(cle=None)
        e = sim(app)
        self.assertEqual((e["phase"], e["restantes"]), ("refuse", 3))

    def test_refus_aka(self):
        app = fabriquer(FauxBanc(None, "Warning: Network authentication failure\n"))
        e = sim(app)
        self.assertEqual((e["phase"], e["restantes"]), ("refuse", 2))

    def test_blocage_apres_trois_echecs_puis_deblocage(self):
        temps, appels = [0.0], []
        def refuse(*a):
            appels.append(a)
            return reponse(False, 0.7)
        app = fabriquer(envoi=refuse, horloge=temps)
        sim(app)
        for attendu in (2, 1, 0):
            app.presenter("image", JPEG)
            self.assertEqual(app.etat()["restantes"], attendu)
        self.assertEqual(app.etat()["phase"], "refuse")
        self.assertIsNotNone(app.presenter("image", JPEG))
        self.assertEqual(len(appels), 3)
        app.terminer()
        self.assertIn("bloqué", app.demarrer(IMSI, True))
        temps[0] = 301.0
        self.assertEqual(app.limiteur.restantes(IMSI), 3)

    def test_panne_non_comptee(self):
        def panne(*a):
            raise RuntimeError("ConnectTimeout")
        app = fabriquer(envoi=panne)
        sim(app)
        app.presenter("image", JPEG)
        e = app.etat()
        self.assertEqual((e["phase"], e["restantes"]), ("visage", 3))

    def test_pas_de_visage_avant_la_sim(self):
        self.assertIsNotNone(fabriquer().presenter("image", JPEG))


class Web(unittest.TestCase):
    def test_acces(self):
        app = fabriquer()
        serveur = ThreadingHTTPServer(("127.0.0.1", 0), None)
        port = serveur.server_address[1]
        serveur.RequestHandlerClass = A.fabriquer_gestionnaire(app, port, {"IMSI": IMSI})
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def code(chemin, corps=None, entetes=None):
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{port}{chemin}", corps, entetes or {})
                with ouvreur.open(req, timeout=5) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                return e.code

        try:
            self.assertEqual(code("/"), 200)
            self.assertEqual(code("/api/etat"), 200)
            self.assertEqual(code("/api/etat", entetes={"Host": "site.example"}), 403)
            self.assertEqual(code("/api/terminer", b""), 403)
            self.assertEqual(code("/api/terminer", b"", {"X-App": "1"}), 200)
            self.assertEqual(code("/api/sim", b"[1]", {"X-App": "1"}), 409)
            self.assertEqual(code("/api/visage", b"pas une image", {"X-App": "1", "X-Mode": "image"}), 409)
            self.assertEqual(code("/api/visage", JPEG, {"X-App": "1", "X-Mode": "image"}), 409)
        finally:
            serveur.shutdown()
            serveur.server_close()


if __name__ == "__main__":
    unittest.main()
