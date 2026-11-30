#!/usr/bin/env python3
"""
Scénario 1 (partie biométrique) — Évaluation de la reconnaissance faciale sur LFW.

Protocole : paires officielles LFW "10 folds" (3 000 paires même personne, 3 000 paires
personnes différentes). Empreinte 128-D dlib (bibliothèque face_recognition),
score = distance euclidienne (plus petit = plus ressemblant).

Sorties (dossier --out) :
  lfw_scores.csv        distance de chaque paire + étiquette
  lfw_metrics.csv       EER, seuil EER, FAR/FRR au seuil 0.6, AUC, précision 10-fold (moyenne ± IC95)
  lfw_degradation.csv   EER / FAR / FRR / taux d'échec de détection selon qualité JPEG et résolution de la sonde
  roc.png, det.png, distances.png, degradation.png

Les images sont lues en 250 x 250 px (taille d'origine). fetch_lfw_pairs les recadre par
défaut à 62 x 47 px : on ne l'utilise que pour le téléchargement (≈ 230 Mo, une seule fois).
Usage :
  python3 lfw_eval.py                      # 6 000 paires (≈ 30-60 min CPU)
  python3 lfw_eval.py --max-pairs 1000     # essai rapide
"""
import argparse, os, time
from multiprocessing import Pool
from pathlib import Path

import cv2, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import norm, t as student
from sklearn.datasets import fetch_lfw_pairs, get_data_home
from sklearn.metrics import roc_curve, auc
import face_recognition

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="../results/biometrie")
ap.add_argument("--max-pairs", type=int, default=0, help="0 = toutes les paires")
ap.add_argument("--degrade-pairs", type=int, default=1000, help="paires utilisées pour l'étude qualité/résolution")
ap.add_argument("--threshold", type=float, default=0.6)
ap.add_argument("--data-home", default=None)
ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

print("Chargement LFW (paires 10 folds)…")
RACINE = Path(get_data_home(a.data_home)) / "lfw_home"
if not (RACINE / "pairs.txt").exists() or not (RACINE / "lfw").is_dir():
    fetch_lfw_pairs(subset="10_folds", resize=0.5, funneled=False, data_home=a.data_home)


def chemin(nom, numero):
    return str(RACINE / "lfw" / nom / f"{nom}_{int(numero):04d}.jpg")


pairs, y = [], []
for champs in (ligne.split() for ligne in (RACINE / "pairs.txt").read_text().splitlines()[1:]):
    if len(champs) == 3:            # même personne
        pairs.append((chemin(champs[0], champs[1]), chemin(champs[0], champs[2])))
        y.append(1)
    elif len(champs) == 4:          # personnes différentes
        pairs.append((chemin(champs[0], champs[1]), chemin(champs[2], champs[3])))
        y.append(0)
assert len(pairs) == 6000 and sum(y) == 3000, "pairs.txt inattendu"
y = np.array(y)
fold = np.repeat(np.arange(10), len(y) // 10)
rng = np.random.default_rng(0)
if a.max_pairs and a.max_pairs < len(y):
    idx = np.sort(rng.choice(len(y), a.max_pairs, replace=False))
    pairs, y, fold = [pairs[i] for i in idx], y[idx], fold[idx]
print(f"{len(y)} paires ({y.sum()} authentiques, {(1 - y).sum()} imposteurs)")


def lire(fichier):
    """Image RGB uint8 en pleine résolution."""
    image = cv2.imread(fichier, cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(fichier)
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def embed(img):
    """Empreinte 128-D du plus grand visage ; None si aucun visage détecté."""
    img = np.asarray(img)

    # dlib exige une image RGB uint8, avec des valeurs entre 0 et 255.
    if img.dtype != np.uint8:
        if np.issubdtype(img.dtype, np.floating) and img.max() <= 1.0:
            img = img * 255.0
        img = np.clip(img, 0, 255).astype(np.uint8)

    if img.ndim != 3 or img.shape[2] != 3:
        raise ValueError(f"Image RGB invalide : shape={img.shape}")

    locs = face_recognition.face_locations(img)
    if not locs:
        return None
    big = max(locs, key=lambda l: (l[2] - l[0]) * (l[1] - l[3]))
    encodings = face_recognition.face_encodings(img, [big])
    return encodings[0] if encodings else None


def degrade(img, quality=None, width=None):
    if width:
        h, w = img.shape[:2]
        img = cv2.resize(img, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)
    if quality:
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, quality])
        img = cv2.cvtColor(cv2.imdecode(buf, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    return img


def eer(scores, labels):
    """scores = distances ; on accepte si distance < seuil."""
    fpr, tpr, thr = roc_curve(labels, -scores)
    fnr = 1 - tpr
    i = np.nanargmin(np.abs(fnr - fpr))
    return (fpr[i] + fnr[i]) / 2, -thr[i], fpr, fnr, tpr


def far_frr(scores, labels, th):
    acc = scores < th
    far = acc[labels == 0].mean()
    frr = (~acc[labels == 1]).mean()
    return far, frr


def empreinte(tache):
    """(fichier, qualité, largeur) -> (empreinte ou None, durée en secondes)."""
    fichier, qualite, largeur = tache
    image = degrade(lire(fichier), qualite, largeur)
    t0 = time.perf_counter()
    return embed(image), time.perf_counter() - t0


def empreintes(taches):
    with Pool(a.jobs) as groupe:
        sortie = []
        for k, resultat in enumerate(groupe.imap(empreinte, taches, chunksize=8)):
            sortie.append(resultat)
            if (k + 1) % 1000 == 0:
                print(f"  {k + 1}/{len(taches)}", flush=True)
    return sortie


def distances(references, sondes):
    """Distance de chaque paire (NaN si un visage manque) et taux d'échec de détection."""
    d = np.array([np.nan if r is None or s is None else np.linalg.norm(r - s)
                  for r, s in zip(references, sondes)])
    return d, float(np.isnan(d).mean())


# ---------- 1) Évaluation de référence ----------
print("Calcul des empreintes (images originales)…")
unitaires = empreintes([(f, None, None) for paire in pairs for f in paire])
references = [e for e, _ in unitaires[0::2]]
d, ftd = distances(references, [e for e, _ in unitaires[1::2]])
t_ms = 1000 * float(np.mean([t for _, t in unitaires]))
ok = ~np.isnan(d)
pd.DataFrame({"fold": fold, "genuine": y, "distance": d}).to_csv(out / "lfw_scores.csv", index=False)
dv, yv = d[ok], y[ok]
E, thE, fpr, fnr, tpr = eer(dv, yv)
far, frr = far_frr(dv, yv, a.threshold)
roc_auc = auc(fpr, tpr)

# Précision 10-fold : seuil choisi sur 9 folds, testé sur le 10e
accs = []
for f in np.unique(fold):
    tr, te = ok & (fold != f), ok & (fold == f)
    if te.sum() == 0:
        continue
    cand = np.linspace(0.3, 0.9, 121)
    best = cand[np.argmax([((d[tr] < c) == y[tr]).mean() for c in cand])]
    accs.append(((d[te] < best) == y[te]).mean())
accs = np.array(accs)
ci = student.ppf(0.975, len(accs) - 1) * accs.std(ddof=1) / np.sqrt(len(accs)) if len(accs) > 1 else np.nan

metrics = pd.DataFrame([{
    "paires": len(y), "echec_detection_pct": 100 * ftd, "EER_pct": 100 * E, "seuil_EER": thE,
    "seuil": a.threshold, "FAR_pct": 100 * far, "FRR_pct": 100 * frr, "AUC": roc_auc,
    "precision_10fold_pct": 100 * accs.mean(), "precision_IC95_pct": 100 * ci,
    "temps_empreinte_ms": t_ms}])
metrics.to_csv(out / "lfw_metrics.csv", index=False)
print(metrics.T.to_string())

# Courbes
plt.figure(figsize=(5, 4.5))
plt.plot(fpr, tpr, lw=2, label=f"dlib 128-D (AUC = {roc_auc:.4f})")
plt.plot([0, 1], [0, 1], "--", color="grey", lw=1)
plt.xscale("log"); plt.xlim(1e-3, 1)
plt.xlabel("FAR (taux de fausses acceptations)"); plt.ylabel("1 − FRR (taux de vraies acceptations)")
plt.title("Courbe ROC — LFW"); plt.legend(loc="lower right"); plt.grid(alpha=.3); plt.tight_layout()
plt.savefig(out / "roc.png", dpi=200); plt.close()

plt.figure(figsize=(5, 4.5))
m = (fpr > 0) & (fnr > 0) & (fpr < 1) & (fnr < 1)
plt.plot(norm.ppf(fpr[m]), norm.ppf(fnr[m]), lw=2)
ticks = [0.001, 0.01, 0.05, 0.2, 0.5]
plt.xticks(norm.ppf(ticks), [f"{100 * v:g} %" for v in ticks]); plt.yticks(norm.ppf(ticks), [f"{100 * v:g} %" for v in ticks])
plt.plot(norm.ppf(E), norm.ppf(E), "o", color="crimson", label=f"EER = {100 * E:.2f} %")
plt.xlabel("FAR"); plt.ylabel("FRR"); plt.title("Courbe DET — LFW"); plt.legend(); plt.grid(alpha=.3); plt.tight_layout()
plt.savefig(out / "det.png", dpi=200); plt.close()

plt.figure(figsize=(6, 4))
plt.hist(dv[yv == 1], bins=60, alpha=.65, label="authentiques", density=True)
plt.hist(dv[yv == 0], bins=60, alpha=.65, label="imposteurs", density=True)
plt.axvline(a.threshold, color="k", ls="--", label=f"seuil {a.threshold}")
plt.xlabel("distance euclidienne"); plt.ylabel("densité"); plt.legend(); plt.title("Distribution des scores — LFW")
plt.tight_layout(); plt.savefig(out / "distances.png", dpi=200); plt.close()

# ---------- 2) Effet de la qualité JPEG et de la résolution de la sonde ----------
n = min(a.degrade_pairs, len(y))
sub = np.sort(rng.choice(len(y), n, replace=False))
conds = [("original", None, None)] + [(f"JPEG q={q}", q, None) for q in (10, 30, 50, 75, 95)] + \
        [(f"largeur {w}px", 75, w) for w in (60, 90, 120, 180)]
rows = []
for name, q, w in conds:
    print(f"Dégradation : {name}")
    if q or w:
        sondes = empreintes([(pairs[i][1], q, w) for i in sub])
        dd, f_rate = distances([references[i] for i in sub], [e for e, _ in sondes])
        t_ms = 1000 * float(np.mean([t for _, t in sondes]))
    else:
        dd, f_rate, t_ms = d[sub], np.isnan(d[sub]).mean(), np.nan
    v = ~np.isnan(dd)
    if len(np.unique(y[sub][v])) == 2:
        E2, th2, *_ = eer(dd[v], y[sub][v])
        fa, fr = far_frr(dd[v], y[sub][v], a.threshold)
    else:  # trop peu de visages détectés pour calculer les métriques
        E2 = fa = fr = np.nan
    # un échec de détection = rejet (compté dans le FRR « système » pour les authentiques)
    frr_sys = ((~(dd < a.threshold)) & (y[sub] == 1)).sum() / (y[sub] == 1).sum()
    size = np.mean([len(cv2.imencode(".jpg", cv2.cvtColor(degrade(lire(pairs[i][1]), None, w), cv2.COLOR_RGB2BGR),
                                     [cv2.IMWRITE_JPEG_QUALITY, q or 95])[1]) for i in sub[:200]])
    rows.append(dict(condition=name, quality=q or 95, width=w or 250, taille_moy_octets=round(size),
                     echec_detection_pct=100 * f_rate, EER_pct=100 * E2, FAR_pct=100 * fa,
                     FRR_pct=100 * fr, FRR_systeme_pct=100 * frr_sys, temps_empreinte_ms=t_ms))
deg = pd.DataFrame(rows); deg.to_csv(out / "lfw_degradation.csv", index=False)
print(deg.to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(10, 4))
qd = deg[deg.condition.str.startswith(("original", "JPEG"))].sort_values("quality")
ax[0].plot(qd.taille_moy_octets / 1024, qd.FRR_systeme_pct, "o-", label="FRR système (dont non-détections)")
ax[0].plot(qd.taille_moy_octets / 1024, qd.EER_pct, "s-", label="EER")
for _, r in qd.iterrows(): ax[0].annotate(f"q{r.quality}", (r.taille_moy_octets / 1024, r.FRR_systeme_pct), fontsize=8)
ax[0].set_xlabel("taille de l'image envoyée (Ko)"); ax[0].set_ylabel("%"); ax[0].set_title("Qualité JPEG"); ax[0].legend(); ax[0].grid(alpha=.3)
wd = deg[deg.condition.str.startswith(("original", "largeur"))].sort_values("width")
ax[1].plot(wd.width, wd.FRR_systeme_pct, "o-", label="FRR système"); ax[1].plot(wd.width, wd.echec_detection_pct, "s-", label="échec de détection")
ax[1].set_xlabel("largeur de l'image (px)"); ax[1].set_ylabel("%"); ax[1].set_title("Résolution"); ax[1].legend(); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig(out / "degradation.png", dpi=200); plt.close()
print(f"Résultats dans {out.resolve()}")
