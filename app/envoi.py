#!/usr/bin/env python3
"""
Côté terminal (exécuté dans le namespace réseau de l'UE) : lit une photo sur l'entrée
standard, répond au défi SIM, envoie l'image ou le gabarit à travers le réseau LTE et
affiche la décision en JSON. La photo reste en mémoire : rien n'est écrit sur le disque.

  envoi.py --imsi 001010123456780 --mode image|template < photo.jpg
"""
import argparse
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

import cv2
import httpx
import numpy as np

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
import commun  # noqa: E402


def preparer(octets, largeur):
    image = cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Image illisible")
    h, w = image.shape[:2]
    if w > largeur:
        image = cv2.resize(image, (largeur, int(h * largeur / w)), interpolation=cv2.INTER_AREA)
    return image


def gabarit(image):
    """128 float32 du plus grand visage, ou None."""
    import face_recognition
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    boites = face_recognition.face_locations(rgb)
    if not boites:
        return None
    grande = max(boites, key=lambda b: (b[2] - b[0]) * (b[1] - b[3]))
    return face_recognition.face_encodings(rgb, [grande])[0].astype(np.float32).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--imsi", required=True)
    ap.add_argument("--mode", choices=["image", "template"], default="image")
    a = ap.parse_args()
    p = commun.parametres()
    ki = json.loads((KIT / "auth/users.json").read_text())[a.imsi]["ki"]  # joue le rôle de l'USIM
    image = preparer(sys.stdin.buffer.read(), int(p["APP_LARGEUR"]))

    t0 = time.perf_counter()
    if a.mode == "image":
        _, tampon = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, int(p["APP_QUALITE"])])
        corps = tampon.tobytes()
    else:
        corps = gabarit(image)
        if corps is None:
            print(json.dumps({"mode": a.mode, "sim_ok": None, "face_ok": False, "accepted": False,
                              "distance": None, "payload_bytes": 0}))
            return
    transport = httpx.HTTPTransport(retries=3)  # la 1re connexion à travers la radio peut expirer
    with httpx.Client(base_url=f"http://{p['PASSERELLE']}:8000", timeout=30, transport=transport,
                      trust_env=False) as client:
        defi = client.get(f"/challenge/{a.imsi}")
        defi.raise_for_status()
        reponse = hmac.new(bytes.fromhex(ki), bytes.fromhex(defi.json()["rand"]),
                           hashlib.sha256).digest()[:8].hex()
        r = client.post(f"/auth/{a.mode}", content=corps, headers={
            "x-imsi": a.imsi, "x-res": reponse, "content-type": "application/octet-stream"})
        r.raise_for_status()
    resultat = r.json()
    resultat["t_total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    print(json.dumps(resultat))


if __name__ == "__main__":
    main()
