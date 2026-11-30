#!/usr/bin/env python3
"""
Tests des métriques, de la vérification SIM et de la lecture des mesures réseau.
Usage : .venv-biometrie/bin/python scripts/test_scripts.py
"""
import subprocess
import unittest

import abonnes
import campagne_reseau
import commun
import metriques


class Metriques(unittest.TestCase):
    # authentiques : 0.1 0.2 0.3 0.7 ; imposteurs : 0.4 0.8 0.9 1.0
    D = [0.1, 0.2, 0.3, 0.7, 0.4, 0.8, 0.9, 1.0]
    G = [1, 1, 1, 1, 0, 0, 0, 0]

    def test_far_frr_connus(self):
        self.assertEqual(metriques.far_frr(self.D, self.G, 0.5), (0.25, 0.25))
        self.assertEqual(metriques.far_frr(self.D, self.G, 0.35), (0.0, 0.25))
        self.assertEqual(metriques.far_frr(self.D, self.G, 2.0), (1.0, 0.0))

    def test_eer_connu(self):
        taux, seuil = metriques.eer(self.D, self.G)
        self.assertAlmostEqual(taux, 0.25)
        self.assertTrue(0.4 < seuil <= 0.7)

    def test_separation_parfaite(self):
        self.assertEqual(metriques.eer([0.1, 0.2, 0.8, 0.9], [1, 1, 0, 0])[0], 0.0)

    def test_une_seule_classe_refusee(self):
        with self.assertRaises(ValueError):
            metriques.eer([0.1, 0.2], [1, 1])


class Sim(unittest.TestCase):
    @staticmethod
    def faux(sortie, code=0):
        return lambda *a, **k: subprocess.CompletedProcess(a, code, sortie, "")

    def test_trouve_ou_non(self):
        self.assertTrue(abonnes.abonne_existe("001010123456780", self.faux("1\n")))
        self.assertFalse(abonnes.abonne_existe("001010123456799", self.faux("0\n")))

    def test_imsi_invalide(self):
        for mauvais in ("", "123", "00101012345678a", '"}); db.dropDatabase(); ("', "0" * 16, None):
            with self.assertRaises(ValueError):
                abonnes.abonne_existe(mauvais, self.faux("1"))

    def test_base_en_panne(self):
        with self.assertRaises(abonnes.BaseInaccessible):
            abonnes.abonne_existe("001010123456780", self.faux("", 1))


class Reseau(unittest.TestCase):
    PING = ("64 bytes from 10.45.0.1: icmp_seq=1 ttl=64 time=31.5 ms\n"
            "64 bytes from 10.45.0.1: icmp_seq=3 ttl=64 time=29 ms\n"
            "3 packets transmitted, 2 received, 33.3333% packet loss, time 400ms\n")

    def test_ping(self):
        rtt, pertes = campagne_reseau.lire_ping(self.PING)
        self.assertEqual(rtt, [(1, 31.5), (3, 29.0)])
        self.assertAlmostEqual(pertes, 33.3333)

    def test_ping_sans_bilan(self):
        with self.assertRaises(ValueError):
            campagne_reseau.lire_ping("connect: Network is unreachable")


class Parametres(unittest.TestCase):
    def test_lecture(self):
        p = commun.parametres()
        self.assertEqual(p["PRB_LISTE"].split(), ["25", "50", "100"])
        self.assertEqual(p["PROFIL_latence"].split(), ["100", "20", "0", "-"])


if __name__ == "__main__":
    unittest.main()
