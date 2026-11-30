"""
Métriques biométriques. Score = distance (plus petit = plus ressemblant) ;
on accepte si distance < seuil.
"""
import numpy as np


def far_frr(distances, authentiques, seuil):
    """FAR : imposteurs acceptés. FRR : authentiques rejetés. Valeurs entre 0 et 1."""
    d = np.asarray(distances, float)
    g = np.asarray(authentiques, bool)
    if not g.any() or g.all():
        raise ValueError("Il faut des paires authentiques ET imposteurs.")
    accepte = d < seuil
    return float(accepte[~g].mean()), float((~accepte[g]).mean())


def courbe(distances, authentiques):
    """Seuils, FAR et FRR pour chaque seuil distinct (de « tout rejeter » à « tout accepter »)."""
    d = np.asarray(distances, float)
    g = np.asarray(authentiques, bool)
    if not g.any() or g.all():
        raise ValueError("Il faut des paires authentiques ET imposteurs.")
    seuils = np.append(np.unique(d), np.inf)
    gen, imp = np.sort(d[g]), np.sort(d[~g])
    far = np.searchsorted(imp, seuils, side="left") / len(imp)
    frr = 1 - np.searchsorted(gen, seuils, side="left") / len(gen)
    return seuils, far, frr


def eer(distances, authentiques):
    """Taux d'égale erreur et seuil correspondant (point où |FAR - FRR| est minimal)."""
    seuils, far, frr = courbe(distances, authentiques)
    i = int(np.argmin(np.abs(far - frr)))
    return float((far[i] + frr[i]) / 2), float(seuils[i])
