#!/usr/bin/env python3
"""
Scénario 3, partie applicative : 1 à 4 utilisateurs, authentifications successives puis
simultanées, en mode image et en mode gabarit.

Profils : membre 1 = abonné enrôlé (auth/users.json). Membres 2 à 4 : les photos
auth/photos/userN (enrôlement) et userN_test (test), en jpg ou png, si elles existent ; sinon une
identité publique de la base LFW, utilisée comme remplaçant et signalée dans profils.csv.
La base des profils est temporaire : auth/users.json n'est pas modifié.

Depuis kit/ :
  .venv-biometrie/bin/python scenario3/multi_utilisateurs.py           # sans réseau LTE
  sudo .venv-biometrie/bin/python scenario3/multi_utilisateurs.py --lte  # 02_run_lte.sh actif
Les utilisateurs partagent le même UE radio (un seul UE avec ZeroMQ).
"""
import argparse
import csv
import json
import os
import pwd
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import face_recognition
from sklearn.datasets import get_data_home

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
import commun  # noqa: E402

PHOTOS = KIT / "auth/photos"
PYTHON = KIT / ".venv-biometrie/bin/python"


def gabarit(photo):
    image = face_recognition.load_image_file(str(photo))
    boites = face_recognition.face_locations(image)
    return face_recognition.face_encodings(image, boites)[0].tolist() if len(boites) == 1 else None


def remplacants_lfw():
    """Identités LFW dans l'ordre alphabétique ayant deux photos avec un seul visage détecté."""
    # avec sudo, HOME désigne /root : la base LFW est dans le dossier de l'utilisateur
    maison = os.environ.get("SUDO_USER")
    base = Path(pwd.getpwnam(maison).pw_dir) / "scikit_learn_data" if maison else Path(get_data_home())
    racine = base / "lfw_home/lfw"
    if not racine.is_dir():
        raise SystemExit(f"Base LFW introuvable : {racine}")
    for dossier in sorted(racine.iterdir()):
        photos = sorted(dossier.glob("*.jpg"))
        if len(photos) >= 2:
            reference = gabarit(photos[0])
            if reference and gabarit(photos[1]):
                yield dossier.name, reference, photos[1]


def photo(nom):
    """Photo auth/photos/<nom> en .jpg, .jpeg ou .png, sinon None."""
    return next((f for f in (PHOTOS / f"{nom}{e}" for e in (".jpg", ".jpeg", ".png")) if f.exists()), None)


def profils(nombre):
    base = json.loads((KIT / "auth/users.json").read_text())
    imsi1 = commun.parametres()["IMSI"]
    membres = [{"membre": 1, "imsi": imsi1, "origine": "membre du groupe", "ki": base[imsi1]["ki"],
                "template": base[imsi1]["template"], "test": PHOTOS / "user1_test.jpg"}]
    lfw = remplacants_lfw()
    for n in range(2, nombre + 1):
        imsi = str(int(imsi1) + n - 1).zfill(15)
        enrole, test = photo(f"user{n}"), photo(f"user{n}_test")
        if enrole and test:
            origine, reference = "membre du groupe", gabarit(enrole)
            if reference is None:
                raise SystemExit(f"{enrole.name} : un seul visage doit être détecté.")
        else:
            nom, reference, test = next(lfw)
            origine = f"remplaçant LFW ({nom.replace('_', ' ')})"
        membres.append({"membre": n, "imsi": imsi, "origine": origine, "ki": secrets.token_hex(16),
                        "template": reference, "test": test})
    return membres


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lte", action="store_true", help="à travers la chaîne LTE (namespace ue1)")
    ap.add_argument("--utilisateurs", type=int, default=4, choices=[1, 2, 3, 4])
    ap.add_argument("-n", type=int, default=20, help="tentatives par utilisateur et par configuration")
    a = ap.parse_args()
    if a.lte and os.geteuid() != 0:
        raise SystemExit("Avec --lte, lancez la commande avec sudo.")
    hote, port = (commun.parametres()["PASSERELLE"], 8000) if a.lte else ("127.0.0.1", 8099)
    prefixe = ["ip", "netns", "exec", "ue1"] if a.lte else []
    ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def repond():
        try:
            ouvreur.open(f"http://{hote}:{port}/openapi.json", timeout=2).close()
            return True
        except OSError:
            return False

    if repond():
        raise SystemExit(f"Un serveur répond déjà sur {hote}:{port}. Arrêtez-le puis relancez.")
    if a.lte:
        r = subprocess.run([*prefixe, "ip", "-4", "addr", "show", "tun_srsue"], capture_output=True, text=True)
        if "inet " not in r.stdout:
            raise SystemExit("UE non attaché : lancez d'abord sudo lte/02_run_lte.sh dans un autre terminal.")
        subprocess.run([*prefixe, "ip", "route", "replace", "default", "dev", "tun_srsue"], check=True)

    membres = profils(a.utilisateurs)
    campagne = f"s3app_{'lte' if a.lte else 'local'}_{commun.horodatage()}"
    dossier = commun.creer_dossier(commun.RESULTATS / "campagnes" / campagne)
    commun.ecrire_csv(dossier / "profils.csv", [{k: m[k] for k in ("membre", "imsi", "origine")} for m in membres])

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "users.json"
        base.write_text(json.dumps({m["imsi"]: {"name": f"membre{m['membre']}", "ki": m["ki"],
                                                "template": m["template"]} for m in membres}))
        serveur = subprocess.Popen(
            [str(PYTHON), "-m", "uvicorn", "server:app", "--app-dir", str(KIT / "auth"), "--host", hote,
             "--port", str(port), "--log-level", "warning"], env={**os.environ, "USERS_DB": str(base)})
        try:
            for _ in range(60):
                if repond():
                    break
                time.sleep(0.5)
            else:
                raise SystemExit("Le serveur n'a pas démarré.")

            def client(m, sortie, mode, n, photo):
                return subprocess.Popen(
                    [*prefixe, str(PYTHON), str(KIT / "auth/client.py"), "--server", f"http://{hote}:{port}",
                     "--imsi", m["imsi"], "--ki", m["ki"], "--probe", str(photo), "--mode", mode,
                     "--quality", "75", "--width", "250", "-n", str(n), "--user-label", f"membre{m['membre']}",
                     "--out", str(sortie), "--campaign", campagne])

            lignes = []

            def recolter(fichiers, **colonnes):
                for f in fichiers:
                    with open(f, newline="") as flux:
                        lignes.extend({**colonnes, **ligne} for ligne in csv.DictReader(flux))

            for mode in ("image", "template"):
                for nombre in range(1, len(membres) + 1):
                    for ordre in ("successif", "simultane"):
                        print(f"== {mode} · {nombre} utilisateur(s) · {ordre}", flush=True)
                        fichiers = [Path(tmp) / f"{mode}_{nombre}_{ordre}_{m['membre']}.csv" for m in membres[:nombre]]
                        t0 = time.perf_counter()
                        processus = []
                        for m, f in zip(membres, fichiers):
                            p = client(m, f, mode, a.n + 1, m["test"])  # la 1re tentative sera écartée
                            if ordre == "successif":
                                p.wait()
                            processus.append(p)
                        if any(p.wait() for p in processus):
                            raise SystemExit("Un client a échoué.")
                        recolter(fichiers, essai="legitime", ordre=ordre, utilisateurs=nombre,
                                 duree_bloc_s=round(time.perf_counter() - t0, 2))
            print("== essais croisés (photo d'un autre utilisateur)", flush=True)
            for m in membres:
                for autre in membres:
                    if autre is not m:
                        f = Path(tmp) / f"croise_{m['membre']}_{autre['membre']}.csv"
                        client(m, f, "image", 1, autre["test"]).wait()
                        recolter([f], essai="croise", ordre="successif", utilisateurs=1, duree_bloc_s="")
        finally:
            serveur.terminate()
            serveur.wait(timeout=15)
    commun.ecrire_csv(dossier / "mesures.csv", lignes)
    (dossier / "complet").touch()
    commun.rendre_a_l_utilisateur(dossier / "complet")
    commun.journaliser("multi_utilisateurs", "fin", campagne=campagne, mesures=len(lignes))
    print(f"{len(lignes)} mesures -> {dossier / 'mesures.csv'}")


if __name__ == "__main__":
    main()
