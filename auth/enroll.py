#!/usr/bin/env python3
"""Enrôlement d'un utilisateur à partir de l'USIM de test et d'une photo."""

import argparse
import json
import re
import os
from pathlib import Path

import face_recognition

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "lte/config/ue.conf"
DB = ROOT / "auth/users.json"


def read_usim_config(path):
    text = path.read_text()
    section = None
    values = {}

    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()

        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue

        if section == "usim" and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip().lower()] = value.strip().strip('"').strip("'")

    imsi = values.get("imsi", "")
    ki = values.get("k", "")

    if not re.fullmatch(r"\d{15}", imsi):
        raise ValueError("IMSI absent ou invalide dans ue.conf")

    if not re.fullmatch(r"[0-9a-fA-F]{32}", ki):
        raise ValueError("Clé Ki absente ou invalide dans ue.conf")

    return imsi, ki.lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("photo", help="par exemple auth/photos/user1.jpg")
    ap.add_argument("--imsi", help="autre abonné (défaut : celui de ue.conf)")
    ap.add_argument("--ki", help="clé K de cet abonné, 32 chiffres hexadécimaux")
    a = ap.parse_args()
    if bool(a.imsi) != bool(a.ki):
        raise SystemExit("--imsi et --ki vont ensemble.")

    photo = Path(a.photo).expanduser()
    if not photo.is_absolute():
        photo = ROOT / photo

    if not photo.is_file():
        raise SystemExit(f"Photo introuvable : {photo}")

    if a.imsi:
        if not re.fullmatch(r"\d{15}", a.imsi) or not re.fullmatch(r"[0-9a-fA-F]{32}", a.ki):
            raise SystemExit("IMSI (15 chiffres) ou clé (32 chiffres hexadécimaux) invalide.")
        imsi, ki = a.imsi, a.ki.lower()
    else:
        imsi, ki = read_usim_config(CONFIG)

    image = face_recognition.load_image_file(str(photo))
    locations = face_recognition.face_locations(image)

    if len(locations) != 1:
        raise SystemExit(
            f"Enrôlement refusé : un seul visage attendu, "
            f"{len(locations)} détecté(s)."
        )

    encodings = face_recognition.face_encodings(image, locations)

    if len(encodings) != 1:
        raise SystemExit("Impossible de générer le modèle facial.")

    users = json.loads(DB.read_text()) if DB.exists() else {}

    users[imsi] = {
        "name": photo.stem,
        "ki": ki,
        "photo": str(photo.relative_to(ROOT)),
        "template": [float(x) for x in encodings[0]]
    }

    DB.write_text(json.dumps(users, indent=2))
    os.chmod(DB, 0o600)

    print("[OK] Enrôlement terminé.")
    print("Nom :", photo.stem)
    print("IMSI :", imsi)
    print("Dimensions du modèle facial :", len(encodings[0]))
    print("Nombre d'utilisateurs :", len(users))
    print("Clé secrète : enregistrée, non affichée.")


if __name__ == "__main__":
    main()
