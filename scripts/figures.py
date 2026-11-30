#!/usr/bin/env python3
"""
Produit, à partir des seules mesures vérifiées :
  results/consolide/*.csv  (avec une colonne "campagne"),
  figures/*.png,
  results/RESULTATS.md.
Les fichiers de results/non_verifies/ ne sont jamais lus.

Pour chaque scénario, la campagne complète la plus récente de results/campagnes/ est
utilisée ; à défaut, les fichiers historiques listés ci-dessous.

Usage : .venv-biometrie/bin/python scripts/figures.py [--sortie dossier]
"""
import argparse
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t as student

import commun

R = commun.RESULTATS
# Fichiers mesurés avant l'ajout de la colonne "campagne" : identifiant = date du fichier.
S1_HISTORIQUE = {
    "scenario1_reseau.csv": "s1_20261125_prb50",
    "scenario1_reseau_test.csv": "s1_20261127_prb50_rtt",
    "scenario1_reseau_corrige.csv": "s1_20261127_prb50",
    "scenario1_reseau_25prb.csv": "s1_20261127_prb25",
    "scenario1_reseau_100prb.csv": "s1_20261127_prb100",
}
# (PRB, mesure) -> campagne historique retenue pour les tableaux et figures
S1_RETENU = {(25, "debit"): "s1_20261127_prb25", (50, "debit"): "s1_20261127_prb50",
             (100, "debit"): "s1_20261127_prb100", (50, "rtt_ms"): "s1_20261127_prb50_rtt"}
BW = {25: 5, 50: 10, 100: 20}
COULEURS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
MARQUES = ["o", "s", "^", "D"]
PROFILS = ["normal", "latence", "pertes", "debit"]
NOM_PROFIL = {"debit": "débit limité"}

plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
                     "axes.grid": True, "grid.alpha": .25, "lines.linewidth": 2, "lines.markersize": 7,
                     "font.size": 9, "axes.titlesize": 10, "legend.frameon": False,
                     "savefig.dpi": 200})


def relatif(chemin):
    return str(chemin.relative_to(commun.KIT))


def campagnes(motif, fichier):
    """Fichiers des campagnes complètes, de la plus ancienne à la plus récente."""
    return [d / fichier for d in sorted((R / "campagnes").glob(motif), key=lambda d: d.name[-15:])
            if (d / "complet").exists() and (d / fichier).exists()]


def ic95(x):
    x = np.asarray(x, float)
    return float(student.ppf(.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else np.nan


def resume(df, cles, colonne):
    return df.groupby(cles)[colonne].agg(
        n="count", moyenne="mean", ic95=ic95, mediane="median",
        p95=lambda v: np.percentile(v, 95)).reset_index()


def tableau(entetes, lignes):
    sortie = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    sortie += ["| " + " | ".join(str(c) for c in ligne) + " |" for ligne in lignes]
    return "\n".join(sortie)


def fr(x, decimales=1):
    return "–" if pd.isna(x) else f"{x:.{decimales}f}".replace(".", ",")


def enregistrer(fig, chemin):
    fig.tight_layout()
    fig.savefig(chemin, metadata={"Software": None})
    plt.close(fig)


# --------------------------------------------------------------------------- scénario 1
def scenario1(consolide, figures):
    mesures, retenu, sources = [], {}, {}
    for nom, campagne in S1_HISTORIQUE.items():
        if (R / nom).exists():
            d = pd.read_csv(R / nom)
            d.insert(0, "campagne", campagne)
            d["source"] = relatif(R / nom)
            mesures.append(d)
    retenu.update(S1_RETENU)
    for f in campagnes("s1_*", "scenario1.csv"):  # les plus récentes remplacent les précédentes
        d = pd.read_csv(f)
        d["source"] = relatif(f)
        mesures.append(d)
        for prb, g in d.groupby("prb"):
            campagne = g.campagne.iloc[0]
            if g.mesure.str.startswith("debit").any():
                retenu[(prb, "debit")] = campagne
            if (g.mesure == "rtt_ms").any():
                retenu[(prb, "rtt_ms")] = campagne
    if not mesures:
        return []
    tout = pd.concat(mesures, ignore_index=True)
    tout.to_csv(consolide / "s1_mesures.csv", index=False)

    def choisir(prb, mesure):
        cle = (prb, "debit" if mesure.startswith("debit") else mesure)
        return tout[(tout.prb == prb) & (tout.mesure == mesure) & (tout.campagne == retenu.get(cle))]

    lignes = []
    for prb in BW:
        for mesure in ("rtt_ms", "debit_ul", "debit_dl"):
            g = choisir(prb, mesure)
            if len(g):
                v = g.valeur.astype(float)
                lignes.append(dict(campagne=g.campagne.iloc[0], prb=prb, bw_mhz=BW[prb], mesure=mesure,
                                   n=len(v), moyenne=v.mean(), ic95=ic95(v), mediane=v.median(),
                                   source=g.source.iloc[0]))
                sources[g.source.iloc[0]] = None
    s = pd.DataFrame(lignes)
    s.round(3).to_csv(consolide / "s1_synthese.csv", index=False)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    x = np.arange(len(BW))
    for k, (mesure, nom) in enumerate([("debit_ul", "montant"), ("debit_dl", "descendant")]):
        r = s[s.mesure == mesure].set_index("prb").reindex(list(BW))
        barres = ax.bar(x + (k - .5) * .38, r.moyenne, .36, yerr=r.ic95, capsize=3, color=COULEURS[k],
                        edgecolor="white", label=nom)
        ax.bar_label(barres, labels=[fr(v) for v in r.moyenne], padding=2, fontsize=8)
    ax.set_xticks(x, [f"{b} MHz ({p} PRB)" for p, b in BW.items()])
    ax.set_ylabel("débit (Mb/s)")
    ax.set_title("Débit iperf3 selon la bande (moyenne ± IC 95 %)")
    ax.legend()
    enregistrer(fig, figures / "s1_debit.png")

    bandes = [p for p in BW if len(choisir(p, "rtt_ms"))]
    if bandes:
        fig, ax = plt.subplots(figsize=(6, 3.6))
        for i, prb in enumerate(bandes):
            v = np.sort(choisir(prb, "rtt_ms").valeur.astype(float))
            ax.step(v, 100 * np.arange(1, len(v) + 1) / len(v), where="post",
                    color=COULEURS[i], label=f"{BW[prb]} MHz ({prb} PRB), n = {len(v)}")
        ax.set_xscale("log")
        graduations = [20, 30, 50, 100, 200, 300]
        ax.set_xticks(graduations, [str(g) for g in graduations])
        ax.minorticks_off()
        ax.set_xlabel("RTT (ms, échelle logarithmique)")
        ax.set_ylabel("pings sous cette valeur (%)")
        ax.set_title("Distribution cumulée du RTT")
        ax.legend()
        enregistrer(fig, figures / "s1_rtt.png")

    manquants = [str(p) for p in BW if p not in bandes]
    texte = ["## Scénario 1 : réseau LTE", "",
             tableau(["PRB", "Bande", "Mesure", "n", "Moyenne", "IC 95 %", "Médiane", "Campagne"],
                     [[r.prb, f"{r.bw_mhz} MHz", {"rtt_ms": "RTT (ms)", "debit_ul": "montant (Mb/s)",
                       "debit_dl": "descendant (Mb/s)"}[r.mesure], r.n, fr(r.moyenne, 2), fr(r.ic95, 2),
                       fr(r.mediane, 2), r.campagne] for r in s.itertuples()]), ""]
    if manquants:
        texte += [f"**RTT manquant pour PRB {', '.join(manquants)}** : aucune mesure brute enregistrée. "
                  "À refaire avec `scripts/campagne_reseau.py`.", ""]
    texte += ["Le RTT inclut les premiers pings, plus lents : comparer la moyenne à la médiane.", "",
              "Figures : `figures/s1_debit.png`, `figures/s1_rtt.png`.",
              "Sources : " + ", ".join(f"`{x}`" for x in sources) + ".", ""]
    return texte


# --------------------------------------------------------------------------- biométrie
def biometrie(consolide, figures):
    """Valeurs de lfw_eval.py (mêmes que sur les courbes) ; verifier.py les recalcule."""
    dossier = R / "biometrie_250px"
    scores = pd.read_csv(dossier / "lfw_scores.csv")
    scores.insert(0, "campagne", "lfw_20261129_250px")
    scores.to_csv(consolide / "lfw_scores.csv", index=False)
    m = pd.read_csv(dossier / "lfw_metrics.csv")
    m.insert(0, "campagne", "lfw_20261129_250px")
    m.to_csv(consolide / "lfw_metriques.csv", index=False)
    m = m.iloc[0]
    deg = pd.read_csv(dossier / "lfw_degradation.csv")
    deg.insert(0, "campagne", "lfw_20261129_250px")
    deg.to_csv(consolide / "lfw_degradation.csv", index=False)
    for nom in ("roc", "det", "distances", "degradation"):
        shutil.copyfile(dossier / f"{nom}.png", figures / f"lfw_{nom}.png")
    return ["## Biométrie : LFW", "",
            tableau(["Paires", "Non détectées", "EER", "Seuil EER", f"FAR (seuil {fr(m.seuil)})",
                     f"FRR (seuil {fr(m.seuil)})", "Précision 10-fold"],
                    [[int(m.paires), f"{fr(m.echec_detection_pct, 2)} %", f"{fr(m.EER_pct, 2)} %",
                      fr(m.seuil_EER, 3), f"{fr(m.FAR_pct, 2)} %", f"{fr(m.FRR_pct, 2)} %",
                      f"{fr(m.precision_10fold_pct, 2)} ± {fr(m.precision_IC95_pct, 2)} %"]]), "",
            "FAR, FRR et EER portent sur les paires où un visage a été détecté.", "",
            "Effet de la dégradation de la photo présentée (1 000 paires) :", "",
            tableau(["Condition", "Octets", "Non détectées (%)", "EER (%)", "FRR système (%)"],
                    [[r.condition, r.taille_moy_octets, fr(r.echec_detection_pct), fr(r.EER_pct, 2),
                      fr(r.FRR_systeme_pct)] for r in deg.itertuples()]), "",
            "Figures : `figures/lfw_*.png`. Sources : `results/biometrie_250px/` (images 250 x 250 px).", ""]


# --------------------------------------------------------------------------- scénario 2
def scenario2(consolide, figures):
    recentes = campagnes("s2_lte_*", "scenario2.csv")
    source = recentes[-1] if recentes else R / "scenario2_lte_valide.csv"
    d = pd.read_csv(source)
    if "campagne" not in d:
        d["campagne"] = "s2_lte_20261128"
    d = d[["campagne"] + [c for c in d.columns if c != "campagne"]]
    d.to_csv(consolide / "s2_mesures.csv", index=False)
    d = d[d.rep > 0]  # 1re tentative écartée : connexion et chargement du modèle
    ok = d[d.error.isna()]
    cles = ["campagne", "profile", "mode", "quality", "width"]
    s = resume(ok, cles, "t_total_ms")
    extra = ok.assign(acc=ok.accepted.astype(str).eq("True")).groupby(cles).agg(
        octets=("payload_bytes", "mean"), preparation_ms=("t_prep_ms", "mean"),
        serveur_ms=("server_ms", "mean"), acceptation_pct=("acc", lambda v: 100 * v.mean())).reset_index()
    echecs = d.groupby(cles).error.apply(lambda v: 100 * v.notna().mean()).rename("echecs_pct").reset_index()
    s = s.merge(extra).merge(echecs)
    s.round(2).to_csv(consolide / "s2_synthese.csv", index=False)
    profils = [p for p in PROFILS if p in set(s.profile)]
    reference = s[(s["mode"] == "template") | ((s.quality == 75) & (s.width == 250))]

    fig, ax = plt.subplots(figsize=(7, 3.8))
    x = np.arange(len(profils))
    for k, (mode, nom) in enumerate([("template", "gabarit"), ("image", "image JPEG q75, 250 px")]):
        r = reference[reference["mode"] == mode].set_index("profile").reindex(profils)
        barres = ax.bar(x + (k - .5) * .38, r.moyenne, .36, yerr=r.ic95, capsize=3, color=COULEURS[k],
                        edgecolor="white", label=nom)
        ax.bar_label(barres, labels=[f"{v:.0f}" for v in r.moyenne], padding=2, fontsize=8)
    ax.set_xticks(x, [NOM_PROFIL.get(pr, pr) for pr in profils])
    ax.set_ylabel("délai de bout en bout (ms)")
    ax.set_title("Délai d'authentification par profil réseau (moyenne ± IC 95 %)")
    ax.legend()
    enregistrer(fig, figures / "s2_gabarit_image.png")

    images = s[s["mode"] == "image"]
    for variable, fixe, valeur, nom, xlabel in [
            ("quality", "width", 250, "s2_qualite", "qualité JPEG (largeur 250 px)"),
            ("width", "quality", 75, "s2_largeur", "largeur de l'image en px (qualité 75)")]:
        fig, ax = plt.subplots(figsize=(7, 3.8))
        for i, profil in enumerate(profils):
            r = images[(images.profile == profil) & (images[fixe] == valeur)].sort_values(variable)
            ax.errorbar(r[variable], r.moyenne, yerr=r.ic95, marker=MARQUES[i], color=COULEURS[i],
                        capsize=3, label=NOM_PROFIL.get(profil, profil))
        ax.set_ylim(bottom=0)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("délai de bout en bout (ms)")
        ax.set_title("Mode image : délai moyen ± IC 95 %")
        ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(.5, -.2))
        enregistrer(fig, figures / f"{nom}.png")

    return ["## Scénario 2 : image ou gabarit sur la chaîne LTE", "",
            tableau(["Profil", "Mode", "Qualité", "Largeur", "Octets", "n", "Moyenne (ms)", "IC 95 %",
                     "95e centile", "Acceptation (%)"],
                    [[r.profile, r.mode, "–" if r.mode == "template" else r.quality, r.width,
                      f"{r.octets:.0f}", r.n, fr(r.moyenne), fr(r.ic95), fr(r.p95), fr(r.acceptation_pct, 0)]
                     for r in s.itertuples()]), "",
            "La première tentative de chaque série est écartée. Une seule photo est répétée : "
            "l'acceptation ne mesure pas un taux biométrique.", "",
            "Figures : `figures/s2_*.png`. Source : `" + relatif(source) + "`.", ""]


# --------------------------------------------------------------------------- scénario 3
def scenario3(consolide, figures):
    recentes = campagnes("ns3_*", "ns3.csv")
    if not recentes:
        return ["## Scénario 3 : NS-3", "", "Aucune campagne complète.", ""]
    d = pd.read_csv(recentes[-1])
    d.to_csv(consolide / "s3_mesures.csv", index=False)
    lignes = []
    for (trafic, taille, bw, n), g in d.groupby(["trafic", "taille_octets", "bw_mhz", "n_ue"], sort=True):
        lignes.append(dict(campagne=g.campagne.iloc[0], trafic=trafic, taille_octets=taille, bw_mhz=bw,
                           n_ue=n, repetitions=len(g), delai_ms=g.delai_moyen_ms.mean(),
                           ic95=ic95(g.delai_moyen_ms), delai_max_ms=g.delai_max_ms.mean(),
                           pertes_pct=g.pertes_pct.mean(), succes_pct=g.succes_pct.mean()))
    s = pd.DataFrame(lignes).sort_values(["taille_octets", "bw_mhz", "n_ue"])
    s.round(3).to_csv(consolide / "s3_synthese.csv", index=False)
    trafics = list(s.trafic.unique())
    noms = {"template": "gabarit", "image": "image 250 px", "image_640": "image 640 px"}
    fig, axes = plt.subplots(1, len(trafics), figsize=(10, 3.6), sharey=True, squeeze=False)
    for ax, trafic in zip(axes[0], trafics):
        for i, bw in enumerate(sorted(s.bw_mhz.unique())):
            r = s[(s.trafic == trafic) & (s.bw_mhz == bw)]
            ax.errorbar(r.n_ue, r.delai_ms, yerr=r.ic95, marker=MARQUES[i], color=COULEURS[i],
                        capsize=3, label=f"{bw} MHz")
        ax.set_xscale("log", base=2)
        ues = sorted(s.n_ue.unique())
        ax.set_xticks(ues, [str(u) for u in ues])
        ax.set_title(f"{noms.get(trafic, trafic)} ({r.taille_octets.iloc[0]} octets)")
        ax.set_xlabel("UE simultanés")
    axes[0][0].set_ylabel("délai de transfert montant (ms)")
    axes[0][0].legend()
    axes[0][0].set_ylim(0, 1.08 * (s.delai_ms + s.ic95.fillna(0)).max())  # axe commun aux panneaux
    enregistrer(fig, figures / "s3_delai.png")
    return ["## Scénario 3 : montée en charge (simulation NS-3 LENA)", "",
            "Transfert montant en UDP uniquement : ni AKA, ni calcul biométrique. Succès = tous les "
            f"paquets reçus en moins de {commun.parametres()['NS3_DELAI_MAX_MS']} ms.", "",
            tableau(["Requête", "Octets", "Bande", "UE", "Délai moyen (ms)", "IC 95 %",
                     "Pertes (%)", "Succès (%)"],
                    [[noms.get(r.trafic, r.trafic), r.taille_octets, f"{r.bw_mhz} MHz", r.n_ue,
                      fr(r.delai_ms), fr(r.ic95), fr(r.pertes_pct), fr(r.succes_pct, 0)]
                     for r in s.itertuples()]), "",
            "Figure : `figures/s3_delai.png`. Source : `" + relatif(recentes[-1]) + "`.", ""]


def demonstration(consolide):
    fichiers = sorted((R / "demo").glob("demo_*.csv"))
    if not fichiers:
        return []
    d = pd.concat([pd.read_csv(f).assign(campagne=f.stem) for f in fichiers], ignore_index=True)
    d = d[["campagne"] + [c for c in d.columns if c != "campagne"]]
    d.to_csv(consolide / "demo.csv", index=False)
    dernier = d.drop_duplicates("cas", keep="last")
    return ["## Contrôle d'accès (démonstration sur la chaîne réelle)", "",
            "Dernier essai de chaque cas.", "",
            tableau(["Cas", "IMSI", "Verdict", "Attendu", "Distance", "Campagne"],
                    [[r.cas, r.imsi, r.verdict, r.attendu, fr(r.distance, 4), r.campagne]
                     for r in dernier.itertuples()]), "",
            "Sources : `results/demo/`.", ""]


def produire(base):
    consolide = base / "results/consolide"
    figures = base / "figures"
    consolide.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    texte = ["# Résultats", "",
             "> Fichier généré par `scripts/figures.py` : ne pas le modifier à la main.",
             "> `results/non_verifies/` n'est pas utilisé.", ""]
    texte += scenario1(consolide, figures) + biometrie(consolide, figures)
    texte += scenario2(consolide, figures) + scenario3(consolide, figures) + demonstration(consolide)
    (base / "results/RESULTATS.md").write_text("\n".join(texte))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sortie", type=Path, default=commun.KIT, help="dossier de sortie")
    a = ap.parse_args()
    produire(a.sortie)
    print(f"Figures, synthèses et RESULTATS.md écrits dans {a.sortie}")
