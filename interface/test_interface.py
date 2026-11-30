#!/usr/bin/env python3
"""
Tests de l'interface avec un faux réseau (ni radio ni sudo) : logique de session,
accès web et absence de clés dans les données servies. La chaîne LTE n'est pas testée.
Usage : .venv-biometrie/bin/python interface/test_interface.py
"""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import serveur as S

S.application.commun.journaliser = lambda *a, **k: None
IMSI = "001010123456780"
JPEG = b"\xff\xd8photo"


class FauxBanc(S.BancInterface):
    """Remplace tous les accès au système ; conserve la logique « maintenir »."""

    def __init__(self, ip="10.45.0.2"):
        super().__init__()
        self.ip, self.actif, self.effacements = ip, False, 0

    def verifier(self, photos=True): pass
    def demarrer_serveur(self): pass
    def demarrer_radio(self, imsi, k): self.actif = True
    def journaux_ue(self): return "Network attach successful. IP: 10.45.0.2"
    def adresse_ue(self): return self.ip
    def ue_en_vie(self): return self.actif
    def attendre(self, s): pass
    def journal_reseau(self, depuis, imsi): return ["ligne du coeur"]

    def arreter_radio(self):
        if not self.maintenir:
            self.actif = False

    def supprimer_journaux(self):
        if not self.maintenir:
            self.effacements += 1


def reponse(accepte):
    return {"mode": "image", "sim_ok": True, "face_ok": accepte, "accepted": accepte,
            "distance": 0.4 if accepte else 0.7, "payload_bytes": 1000, "t_total_ms": 100.0, "server_ms": 50.0}


def session(accepte=True, abonne=True, maximum=3):
    s = S.Session(FauxBanc(), S.application.Limiteur(maximum, 300))
    s.abonne, s.cle = lambda i: abonne, lambda i: "00" * 16
    original = S.application.envoyer
    S.application.envoyer = lambda *a: reponse(accepte)
    s.restaurer = lambda: setattr(S.application, "envoyer", original)
    s.mesurer = lambda genre: None
    return s


def attacher(s):
    s.imsi, s.phase = IMSI, "sim"
    s.verifier_sim()


class Parcours(unittest.TestCase):
    def test_radio_maintenue_apres_acces_puis_arretee(self):
        s = session()
        self.addCleanup(s.restaurer)
        attacher(s)
        self.assertEqual(s.phase, "visage")
        s.presenter("image", JPEG)
        self.assertEqual(s.phase, "accepte")
        self.assertTrue(s.banc.actif, "la radio doit rester active pour les mesures")
        self.assertEqual(s.banc.effacements, 0)
        self.assertEqual(len(s.historique), 1)
        self.assertIsNone(s.terminer())
        self.assertFalse(s.banc.actif)

    def test_radio_arretee_apres_trois_echecs(self):
        s = session(accepte=False)
        self.addCleanup(s.restaurer)
        attacher(s)
        for _ in range(3):
            s.presenter("image", JPEG)
        self.assertEqual(s.phase, "refuse")
        self.assertFalse(s.banc.actif)
        self.assertGreater(s.limiteur.attente(IMSI), 0)

    def test_imsi_inconnu(self):
        s = session(abonne=False)
        self.addCleanup(s.restaurer)
        attacher(s)
        self.assertEqual(s.phase, "refuse")
        self.assertFalse(s.banc.actif)
        self.assertTrue(s.chronologie)

    def test_mesure_refusee_sans_ue(self):
        s = S.Session(FauxBanc(), S.application.Limiteur(3, 300))
        self.assertIsNotNone(s.mesurer("ping"))
        self.assertIsNotNone(s.mesurer("autre"))


class Web(unittest.TestCase):
    def servir(self, s, raison=""):
        serveur = ThreadingHTTPServer(("127.0.0.1", 0), None)
        port = serveur.server_address[1]
        serveur.RequestHandlerClass = S.fabriquer_gestionnaire(s, raison, port)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        return f"http://127.0.0.1:{port}"

    def appeler(self, url, corps=None, entetes=None):
        ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with ouvreur.open(urllib.request.Request(url, corps, entetes or {}), timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_protections(self):
        base = self.servir(None, "consultation")
        self.assertEqual(self.appeler(base + "/", entetes={"Host": "ailleurs.test"})[0], 403)
        self.assertEqual(self.appeler(base + "/api/sim", b"{}")[0], 403)  # en-tête X-App absent
        self.assertEqual(self.appeler(base + "/api/sim", b"{}", {"X-App": "1"})[0], 409)
        for chemin in ("/serveur.py", "/../auth/users.json", "/auth/users.json"):
            self.assertEqual(self.appeler(base + chemin)[0], 404)

    def test_aucune_cle_dans_les_donnees(self):
        base = self.servir(None, "consultation")
        code, corps = self.appeler(base + "/api/donnees")
        self.assertEqual(code, 200)
        texte = corps.decode().lower()
        utilisateurs = json.loads((S.KIT / "auth/users.json").read_text())
        for u in utilisateurs.values():
            self.assertNotIn(u["ki"].lower(), texte)
        for mot in ('"ki"', '"opc"', '"k":'):
            self.assertNotIn(mot, texte)
        self.assertEqual(json.loads(corps)["erreurs"], {})


if __name__ == "__main__":
    unittest.main()
