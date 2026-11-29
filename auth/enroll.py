#!/usr/bin/env python3
"""Enrôlement d'un utilisateur à partir de l'USIM de test et d'une photo."""

import json
import re
import sys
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
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage : python auth/enroll.py auth/photos/user1.jpg"
        )

    photo = Path(sys.argv[1]).expanduser()
    if not photo.is_absolute():
        photo = ROOT / photo

    if not photo.is_file():
        raise SystemExit(f"Photo introuvable : {photo}")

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
