#!/usr/bin/env python3
"""
Serveur d'authentification à deux facteurs : SIM + biométrie faciale.

Facteur 1 (SIM) : défi-réponse inspiré de l'AKA LTE.
    Le serveur envoie un RAND (nonce 128 bits) ; le client répond
    RES = HMAC-SHA256(Ki, RAND)[:8]. Ki est la clé secrète de la USIM
    (la même que dans la base d'abonnés Open5GS/srsEPC).
Facteur 2 (biométrie) : deux modes de transmission
    - /auth/image    : le client envoie un JPEG ; le serveur détecte le visage,
                       calcule l'empreinte 128-D (dlib/face_recognition) et compare.
    - /auth/template : le client calcule l'empreinte localement et n'envoie que
                       128 x float32 = 512 octets.
Décision : accepté si RES valide ET distance euclidienne < SEUIL.

Lancement : uvicorn server:app --host 0.0.0.0 --port 8000
Base des utilisateurs : users.json (créé par enroll.py)
"""
import base64, hashlib, hmac, json, os, secrets, time
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

SEUIL = float(os.environ.get("FACE_THRESHOLD", "0.6"))
DB = Path(os.environ.get("USERS_DB", Path(__file__).with_name("users.json")))
NONCE_TTL = 30.0

app = FastAPI(title="Auth SIM + Biométrie (LTE privé)")
users = json.loads(DB.read_text()) if DB.exists() else {}
nonces = {}  # imsi -> (rand, t)


def sim_ok(imsi: str, res_hex: str) -> bool:
    u = users.get(imsi)
    entry = nonces.pop(imsi, None)
    if not u or not entry or time.time() - entry[1] > NONCE_TTL:
        return False
    exp = hmac.new(bytes.fromhex(u["ki"]), entry[0], hashlib.sha256).digest()[:8]
    return hmac.compare_digest(exp.hex(), res_hex)


def decide(imsi, res, emb, t0, mode, nbytes):
    u = users[imsi] if imsi in users else None
    s_ok = sim_ok(imsi, res)
    dist = float("nan")
    if emb is not None and u is not None:
        dist = float(np.linalg.norm(np.asarray(u["template"], dtype=np.float32) - emb))
    b_ok = bool(dist < SEUIL) if dist == dist else False
    return JSONResponse({
        "imsi": imsi, "mode": mode, "sim_ok": s_ok, "face_ok": b_ok,
        "distance": None if dist != dist else round(dist, 4),
        "accepted": bool(s_ok and b_ok), "payload_bytes": nbytes,
        "server_ms": round((time.perf_counter() - t0) * 1000, 3),
    })


@app.get("/challenge/{imsi}")
def challenge(imsi: str):
    if imsi not in users:
        raise HTTPException(404, "IMSI inconnu")
    rand = secrets.token_bytes(16)
    nonces[imsi] = (rand, time.time())
    return {"rand": rand.hex()}


@app.post("/auth/template")
async def auth_template(request: Request):
    imsi, res = request.headers["x-imsi"], request.headers["x-res"]
    body = await request.body()
    t0 = time.perf_counter()  # après réception complète : server_ms = traitement seul
    emb = np.frombuffer(body, dtype=np.float32) if len(body) == 512 else None
    return decide(imsi, res, emb, t0, "template", len(body))


@app.post("/auth/image")
async def auth_image(request: Request):
    import cv2, face_recognition
    imsi, res = request.headers["x-imsi"], request.headers["x-res"]
    body = await request.body()
    t0 = time.perf_counter()  # après réception complète : server_ms = traitement seul
    img = cv2.imdecode(np.frombuffer(body, np.uint8), cv2.IMREAD_COLOR)
    emb = None
    if img is not None:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        locs = face_recognition.face_locations(rgb)
        if locs:
            big = max(locs, key=lambda l: (l[2] - l[0]) * (l[1] - l[3]))
            emb = face_recognition.face_encodings(rgb, [big])[0].astype(np.float32)
    return decide(imsi, res, emb, t0, "image", len(body))
