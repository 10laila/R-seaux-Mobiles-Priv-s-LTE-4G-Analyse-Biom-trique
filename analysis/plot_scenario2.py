import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

src = Path("results/scenario2_lte_valide.csv")
out = Path("results/scenario2_figures")
out.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(src)
df = df[df["rep"] != 0].copy()

fixed = df[
    (df["mode"] == "template") |
    (
        (df["mode"] == "image") &
        (df["quality"] == 75) &
        (df["width"] == 250)
    )
].copy()

profiles = ["normal", "latence", "pertes", "debit"]
labels = ["Normal", "Latence", "Pertes", "Débit limité"]

# 1. Temps total moyen selon le profil et le mode
fig, ax = plt.subplots(figsize=(9, 5))
for mode, label in [("template", "Template"), ("image", "Image JPEG (q=75, w=250)")]:
    values = [
        fixed[(fixed["profile"] == p) & (fixed["mode"] == mode)]["t_total_ms"]
        for p in profiles
    ]
    means = [v.mean() for v in values]
    errors = [v.std() for v in values]
    x = [i + (-0.18 if mode == "template" else 0.18) for i in range(4)]
    ax.bar(x, means, yerr=errors, width=0.35, label=label, capsize=4)

ax.set_xticks(range(4))
ax.set_xticklabels(labels)
ax.set_ylabel("Temps total d'authentification (ms)")
ax.set_title("Temps total moyen selon le profil réseau et le mode")
ax.legend()
ax.grid(axis="y", linestyle="--", alpha=0.5)
fig.tight_layout()
fig.savefig(out / "01_temps_total_profils.png", dpi=200)
plt.close(fig)

# 2. Influence de la qualité JPEG (largeur fixe = 250)
fig, ax = plt.subplots(figsize=(9, 5))
for p, lbl in zip(profiles, labels):
    sub = df[(df["profile"] == p) & (df["mode"] == "image") & (df["width"] == 250)]
    grouped = sub.groupby("quality")["t_total_ms"].mean().sort_index()
    ax.plot(grouped.index, grouped.values, marker="o", label=lbl)

ax.set_xlabel("Qualité JPEG")
ax.set_ylabel("Temps total moyen (ms)")
ax.set_title("Impact de la qualité JPEG sur le temps d'authentification (width=250)")
ax.legend()
ax.grid(True, linestyle="--", alpha=0.5)
fig.tight_layout()
fig.savefig(out / "02_impact_qualite_jpeg.png", dpi=200)
plt.close(fig)

# 3. Influence de la largeur d'image (qualité fixe = 75)
fig, ax = plt.subplots(figsize=(9, 5))
for p, lbl in zip(profiles, labels):
    sub = df[(df["profile"] == p) & (df["mode"] == "image") & (df["quality"] == 75)]
    grouped = sub.groupby("width")["t_total_ms"].mean().sort_index()
    ax.plot(grouped.index, grouped.values, marker="s", label=lbl)

ax.set_xlabel("Largeur de l'image (pixels)")
ax.set_ylabel("Temps total moyen (ms)")
ax.set_title("Impact de la résolution sur le temps d'authentification (quality=75)")
ax.legend()
ax.grid(True, linestyle="--", alpha=0.5)
fig.tight_layout()
fig.savefig(out / "03_impact_largeur_image.png", dpi=200)
plt.close(fig)

print("Figures générées :")
for f in sorted(out.glob("*.png")):
    print(" -", f)
