#!/usr/bin/env python3
"""
Tests de la logique de la démonstration, sans radio ni droits administrateur.
Le banc réel est remplacé par un faux : ces tests ne prouvent PAS que la chaîne LTE
fonctionne, seulement que les verdicts sont déduits correctement.

Usage : python3 demo/test_moteur.py
"""
import threading
import json
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import moteur
import serveur_demo

moteur.commun.journaliser = lambda *a, **k: None  # les tests n'écrivent pas dans les journaux

K = "00112233445566778899aabbccddeeff"
SUCCES = "Network authentication successful\n"


class FauxBanc:
    def __init__(self, journal="", ip=None, reponse=None):
        self.journal, self.ip, self.reponse = journal, ip, reponse
        self.dossier = "/faux"
        self.cles = []
        self.client_appele = False

    def demarrer_radio(self, imsi, k): self.cles.append(k)
    def journaux_ue(self): return self.journal
    def adresse_ue(self): return self.ip
    def ue_en_vie(self): return True
    def arreter_radio(self): pass
    def supprimer_journaux(self): pass
    def journal_reseau(self, depuis, imsi): return []
    def attendre(self, s): pass

    def authentifier(self, imsi, photo, etiquette):
        self.client_appele = True
        return (self.reponse, None) if self.reponse else (None, "ConnectTimeout")


def reponse(sim=True, visage=True):
    return {"sim_ok": str(sim), "face_ok": str(visage), "accepted": str(sim and visage),
            "distance": "0.48", "t_total_ms": "170"}


def jouer(nom, banc):
    evts = []
    r = moteur.jouer_cas(nom, banc, lambda e, s, m, **d: evts.append((e, s)), K, delai=0.05)
    return r, dict(evts)


class Verdicts(unittest.TestCase):
    def test_abonne_legitime(self):
        r, e = jouer("autorise", FauxBanc(SUCCES, "10.45.0.2", reponse()))
        self.assertEqual((r["verdict"], r["conforme"], e["visage"]), ("AUTORISE", True, "ok"))

    def test_imposteur(self):
        r, e = jouer("imposteur", FauxBanc(SUCCES, "10.45.0.2", reponse(visage=False)))
        self.assertEqual((r["verdict"], r["conforme"]), ("REFUSE_BIOMETRIE", True))
        self.assertEqual((e["reseau"], e["visage"]), ("ok", "refus"))

    def test_mauvaise_cle(self):
        banc = FauxBanc("Warning: Network authentication failure\n")
        r, e = jouer("mauvaise_cle", banc)
        self.assertEqual((r["verdict"], r["conforme"]), ("REFUSE_RESEAU", True))
        self.assertEqual((e["reseau"], e["visage"]), ("refus", "non_atteint"))
        self.assertNotEqual(banc.cles, [K])
        self.assertFalse(banc.client_appele)

    def test_imsi_inconnu(self):
        r, _ = jouer("imsi_inconnu", FauxBanc("Received Attach Reject. Cause= 0F\n"))
        self.assertEqual((r["verdict"], r["conforme"]), ("REFUSE_RESEAU", True))
        self.assertIn("0x0F", r["motif_reseau"])

    def test_panne_radio_nest_pas_un_refus(self):
        for nom in moteur.CAS:
            r, e = jouer(nom, FauxBanc(""))
            self.assertEqual((r["verdict"], r["conforme"], e["radio"]), ("INDETERMINE", False, "erreur"))

    def test_delai_sans_refus_explicite(self):
        r, e = jouer("mauvaise_cle", FauxBanc("Received Authentication Request\n"))
        self.assertEqual((r["verdict"], e["reseau"]), ("INDETERMINE", "erreur"))

    def test_serveur_muet(self):
        r, e = jouer("imposteur", FauxBanc(SUCCES, "10.45.0.2", None))
        self.assertEqual((r["verdict"], e["sim"]), ("INDETERMINE", "erreur"))

    def test_acces_obtenu_a_tort_est_signale(self):
        r, _ = jouer("mauvaise_cle", FauxBanc(SUCCES, "10.45.0.2", reponse()))
        self.assertEqual((r["verdict"], r["conforme"]), ("AUTORISE", False))

    def test_sim_applicative_refusee(self):
        self.assertEqual(moteur.rendre_verdict(True, None, reponse(sim=False)), "REFUSE_SIM")

    def test_cles(self):
        self.assertEqual(moteur.cle_alteree(K), K[:-1] + "e")
        self.assertEqual(moteur.lire_cle(moteur.CONFIG / "ue.conf").__len__(), 32)

    def test_resultat_sans_cle(self):
        r, _ = jouer("autorise", FauxBanc(SUCCES, "10.45.0.2", reponse()))
        self.assertNotIn(K, str(r))


class ServeurWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        demo = serveur_demo.Demo(FauxBanc(), K)
        demo.lancer = lambda noms: True
        cls.serveur = ThreadingHTTPServer(("127.0.0.1", 0), None)
        port = cls.serveur.server_address[1]
        cls.serveur.RequestHandlerClass = serveur_demo.fabriquer_gestionnaire(demo, port)
        cls.url = f"http://127.0.0.1:{port}"
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def code(self, chemin, corps=None, entetes=None):
        ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(self.url + chemin, corps, entetes or {})
        try:
            with ouvreur.open(req, timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def test_acces(self):
        bon = json.dumps({"cas": "autorise"}).encode()
        self.assertEqual(self.code("/"), 200)
        self.assertEqual(self.code("/api/cas"), 200)
        self.assertEqual(self.code("/api/etat"), 200)
        self.assertEqual(self.code("/api/lancer", bon, {"X-Demo": "1"}), 202)
        self.assertEqual(self.code("/api/lancer", bon), 403)
        self.assertEqual(self.code("/api/lancer", b'{"cas":"rm"}', {"X-Demo": "1"}), 400)
        self.assertEqual(self.code("/api/etat", entetes={"Host": "site.example"}), 403)
        self.assertEqual(self.code("/photo/../users.json"), 404)


if __name__ == "__main__":
    unittest.main()
