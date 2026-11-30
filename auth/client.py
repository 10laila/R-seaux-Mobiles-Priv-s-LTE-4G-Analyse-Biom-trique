#!/usr/bin/env python3
"""
Client d'authentification (s'exécute côté UE, p.ex. dans le namespace "ue1" de srsUE).

Mesure pour chaque tentative :
  t_chal_ms   : aller-retour du défi SIM (GET /challenge)
  t_prep_ms   : préparation locale (compression JPEG, ou calcul de l'empreinte pour le mode template)
  t_req_ms    : envoi + traitement serveur + réponse (POST /auth/...)
  t_total_ms  : délai de bout en bout ressenti par l'utilisateur
Sortie CSV (append) : --out resultats.csv

Exemples :
  python3 client.py --server http://10.45.0.1:8000 --imsi 001010123456780 --probe photo.jpg --mode image --quality 75 --width 250 -n 30
  python3 client.py ... --mode template -n 30
"""
import argparse, csv, hashlib, hmac, json, os, time
from pathlib import Path

import cv2, httpx, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--server", default="http://10.45.0.1:8000")
ap.add_argument("--imsi", required=True)
ap.add_argument("--ki", help="clé USIM (hex) ; par défaut lue dans users.json")
ap.add_argument("--probe", required=True, help="photo de l'utilisateur au moment de l'authentification")
ap.add_argument("--mode", choices=["image", "template"], default="image")
ap.add_argument("--quality", type=int, default=75)
ap.add_argument("--width", type=int, default=250, help="largeur de l'image envoyée (px)")
ap.add_argument("-n", type=int, default=30)
ap.add_argument("--profile", default="normal", help="étiquette du profil réseau (pour le CSV)")
ap.add_argument("--user-label", default="")
ap.add_argument("--timeout", type=float, default=30)
ap.add_argument("--out", default="resultats_auth.csv")
ap.add_argument("--campaign", default=os.environ.get("CAMPAGNE", ""), help="identifiant de campagne (CSV)")
a = ap.parse_args()

ki = a.ki or json.loads(Path(__file__).with_name("users.json").read_text())[a.imsi]["ki"]
src = cv2.imread(a.probe)
h, w = src.shape[:2]
img = cv2.resize(src, (a.width, int(h * a.width / w)), interpolation=cv2.INTER_AREA) if a.width != w else src

FIELDS = ["profile", "user", "imsi", "mode", "quality", "width", "rep", "payload_bytes", "t_chal_ms", "t_prep_ms",
          "t_req_ms", "t_total_ms", "server_ms", "sim_ok", "face_ok", "accepted", "distance", "error", "campagne"]
new = not os.path.exists(a.out)
if not new:  # ancien fichier : garder son en-tête pour ne pas décaler les colonnes
    with open(a.out, newline="") as ancien:
        FIELDS = next(csv.reader(ancien), None) or FIELDS
f = open(a.out, "a", newline=""); wr = csv.DictWriter(f, FIELDS, extrasaction="ignore")
if new: wr.writeheader()

with httpx.Client(base_url=a.server, timeout=a.timeout) as c:
    for rep in range(a.n):
        row = dict(profile=a.profile, user=a.user_label, imsi=a.imsi, mode=a.mode, quality=a.quality,
                   width=a.width, rep=rep, error="", campagne=a.campaign)
        try:
            t0 = time.perf_counter()
            rand = bytes.fromhex(c.get(f"/challenge/{a.imsi}").json()["rand"])
            res = hmac.new(bytes.fromhex(ki), rand, hashlib.sha256).digest()[:8].hex()
            t1 = time.perf_counter()
            if a.mode == "image":
                ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, a.quality])
                body, path = buf.tobytes(), "/auth/image"
            else:
                import face_recognition
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                locs = face_recognition.face_locations(rgb)
                big = max(locs, key=lambda l: (l[2] - l[0]) * (l[1] - l[3]))
                body = face_recognition.face_encodings(rgb, [big])[0].astype(np.float32).tobytes()
                path = "/auth/template"
            t2 = time.perf_counter()
            r = c.post(path, content=body, headers={"x-imsi": a.imsi, "x-res": res,
                                                     "content-type": "application/octet-stream"}).json()
            t3 = time.perf_counter()
            row.update(payload_bytes=len(body), t_chal_ms=round((t1 - t0) * 1e3, 3), t_prep_ms=round((t2 - t1) * 1e3, 3),
                       t_req_ms=round((t3 - t2) * 1e3, 3), t_total_ms=round((t3 - t0) * 1e3, 3),
                       server_ms=r["server_ms"], sim_ok=r["sim_ok"], face_ok=r["face_ok"],
                       accepted=r["accepted"], distance=r["distance"])
        except Exception as e:
            row["error"] = type(e).__name__
        wr.writerow(row); f.flush()
f.close()
