#!/usr/bin/env python3
"""
Vérification et cohérence : les chiffres se recalculent à partir des mesures brutes,
les synthèses se régénèrent à l'identique et les paramètres concordent.

Usage : .venv-biometrie/bin/python scripts/verifier.py [--sans-ns3]
À lancer après scripts/figures.py.
"""
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import commun
import figures
import metriques
import ns3_balayage

R = commun.RESULTATS
bilan = []


def controle(nom, ok, detail=""):
    bilan.append(bool(ok))
    print(f"{'OK   ' if ok else 'ÉCHEC'}  {nom}" + (f"  ({detail})" if detail else ""))


def main():
    p = commun.parametres()
    C = R / "consolide"
    if not (C / "s2_synthese.csv").exists():
        sys.exit("Lancez d'abord scripts/figures.py")

    print("-- Recalcul à partir des mesures brutes")
    ancien = pd.read_csv(C / "lfw_metriques.csv").iloc[0]
    d = pd.read_csv(C / "lfw_scores.csv").dropna(subset=["distance"])
    far, frr = metriques.far_frr(d.distance, d.genuine, float(p["SEUIL_VISAGE"]))
    eer = metriques.eer(d.distance, d.genuine)[0]
    # EER : lfw_eval.py (scikit-learn) n'examine pas tous les seuils, d'où un petit écart admis
    for cle, valeur, tolerance in (("FAR_pct", far, 0.005), ("FRR_pct", frr, 0.005), ("EER_pct", eer, 0.1)):
        controle(f"LFW {cle}", abs(ancien[cle] - 100 * valeur) <= tolerance,
                 f"évaluation {ancien[cle]:.4f}, recalcul {100 * valeur:.4f}")

    ref = pd.read_csv(R / "synthese/scenario1_synthese_corrigee.csv")
    s1 = pd.read_csv(C / "s1_synthese.csv")
    s1 = s1[s1.campagne.isin(figures.S1_RETENU.values())]
    m = ref.merge(s1, on=["prb", "mesure"])
    controle("Scénario 1 : débits = synthèse précédente",
             len(m) == 0 or np.allclose(m["mean"], m.moyenne, atol=0.002), f"{len(m)} valeurs comparées")

    ref = pd.read_csv(R / "synthese/scenario2_synthese_corrigee.csv")
    s2 = pd.read_csv(C / "s2_synthese.csv")
    if s2.campagne.iloc[0] == "s2_lte_20261128":
        m = ref.merge(s2, on=["profile", "mode", "quality", "width"], suffixes=("_ref", ""))
        controle("Scénario 2 : moyennes = synthèse précédente",
                 len(m) == len(ref) and np.allclose(m.temps_moyen_ms, m.moyenne, atol=0.02),
                 f"{len(m)}/{len(ref)} configurations")

    print("-- Provenance et reproductibilité")
    textes = [f.read_text() for f in C.glob("*.csv")]
    controle("Aucune synthèse n'utilise results/non_verifies",
             not any("results/non_verifies" in t for t in textes))
    with tempfile.TemporaryDirectory() as tmp:
        figures.produire(Path(tmp))
        attendus = [*Path(tmp).glob("results/consolide/*.csv"), Path(tmp) / "results/RESULTATS.md",
                    *Path(tmp).glob("figures/*.png")]
        differents = [f.name for f in attendus
                      if not (commun.KIT / f.relative_to(tmp)).exists()
                      or (commun.KIT / f.relative_to(tmp)).read_bytes() != f.read_bytes()]
        controle("Synthèses et figures régénérées à l'identique", not differents,
                 ", ".join(differents) or f"{len(attendus)} fichiers")

    print("-- Cohérence des paramètres")
    for fichier, motif in (("auth/server.py", r'"FACE_THRESHOLD", "([\d.]+)"'),
                           ("biometrie/lfw_eval.py", r'"--threshold", type=float, default=([\d.]+)')):
        m = re.search(motif, (commun.KIT / fichier).read_text())
        controle(f"Seuil visage identique dans {fichier}",
                 bool(m) and float(m.group(1)) == float(p["SEUIL_VISAGE"]))
    for nom, filtre in (("TEMPLATE", s2["mode"] == "template"),
                        ("IMAGE", (s2["mode"] == "image") & (s2.quality == 75) & (s2.width == 250)),
                        ("IMAGE_640", (s2["mode"] == "image") & (s2.quality == 75) & (s2.width == 640))):
        mesure = s2[filtre].octets.mean()
        controle(f"Taille NS-3 {nom} = taille mesurée au scénario 2",
                 abs(mesure - int(p[f"NS3_TAILLE_{nom}"])) < 1, f"{mesure:.0f} octets")

    if (C / "s3_mesures.csv").exists():
        d = pd.read_csv(C / "s3_mesures.csv")
        attendu = 3 * len(p["PRB_LISTE"].split()) * len(p["NS3_UES"].split()) * int(p["NS3_REPETITIONS"])
        controle("NS-3 : plan complet", len(d) == attendu, f"{len(d)}/{attendu} simulations")
        controle("NS-3 : graine conforme", set(d.graine) == {int(p["NS3_GRAINE"])})
        if "--sans-ns3" not in sys.argv:
            binaire = ns3_balayage.preparer()
            for trafic, prb, n in (("template", 50, 4), ("image_640", 25, 16)):
                ligne = d[(d.trafic == trafic) & (d.prb == prb) & (d.n_ue == n) & (d.run == 1)].iloc[0]
                r = ns3_balayage.simuler(binaire, trafic, ligne.taille_octets, prb, n, 1)
                controle(f"NS-3 rejoué : {trafic}, {prb} PRB, {n} UE",
                         abs(float(r["delai_moyen_ms"]) - ligne.delai_moyen_ms) < 0.001,
                         f"{r['delai_moyen_ms']} ms")
    else:
        controle("Résultats NS-3 présents", False)

    print(f"\n{sum(bilan)}/{len(bilan)} contrôles réussis")
    commun.journaliser("verification", "bilan", reussis=sum(bilan), total=len(bilan))
    return 0 if all(bilan) else 1


if __name__ == "__main__":
    sys.exit(main())
