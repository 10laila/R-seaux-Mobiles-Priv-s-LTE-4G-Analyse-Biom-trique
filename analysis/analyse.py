#!/usr/bin/env python3
"""
Analyse des résultats : moyennes, intervalles de confiance à 95 % (loi de Student), graphiques.
Lit results/scenario2.csv, results/scenario3_multi.csv, results/scenario3_ns3.csv (ceux qui existent).
Usage : python3 analysis/analyse.py [dossier_results]
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import t as student

R = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
FIG = R / "figures"; FIG.mkdir(parents=True, exist_ok=True)
C = {"template": "#2a78d6", "image": "#eb6834", 3: "#1baf7a"}
BW = {5: "#2a78d6", 10: "#eb6834", 20: "#1baf7a"}
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": .25, "lines.linewidth": 2, "font.size": 9, "axes.titlesize": 10})


def ci95(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 2: return np.nan
    return student.ppf(.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def summarize(df, keys, col):
    g = df.groupby(keys)[col]
    return g.agg(n="count", moyenne="mean", ecart_type="std", ic95=ci95, mediane="median",
                 p95=lambda v: np.percentile(v, 95)).reset_index()


# ---------------- Scénario 2 ----------------
f = R / "scenario2.csv"
if f.exists():
    d = pd.read_csv(f)
    d = d[d.rep > 0]                       # 1re tentative = chauffe (connexion TCP, chargement du modèle)
    ok = d[d.error.isna()]
    s = summarize(ok, ["profile", "mode", "quality", "width"], "t_total_ms")
    extra = ok.groupby(["profile", "mode", "quality", "width"]).agg(
        octets=("payload_bytes", "mean"), t_chal_ms=("t_chal_ms", "mean"), t_prep_ms=("t_prep_ms", "mean"),
        t_req_ms=("t_req_ms", "mean"), serveur_ms=("server_ms", "mean"),
        acceptation_pct=("accepted", lambda v: 100 * v.astype(str).eq("True").mean())).reset_index()
    err = d.groupby(["profile", "mode", "quality", "width"]).error.apply(lambda v: 100 * v.notna().mean()).rename("echecs_pct").reset_index()
    s = s.merge(extra).merge(err).round(2)
    s.to_csv(R / "scenario2_synthese.csv", index=False); print(s.to_string(index=False))

    # (a) template vs image (q75, 250 px) par profil
    profs = [p for p in ["normal", "latence", "pertes"] if p in s.profile.values]
    ref = s[((s["mode"] == "template") | ((s.quality == 75) & (s.width == 250)))]
    fig, ax = plt.subplots(figsize=(6, 3.6)); x = np.arange(len(profs)); w = .36
    for k, m in enumerate(["template", "image"]):
        r = ref[ref["mode"] == m].set_index("profile").reindex(profs)
        ax.bar(x + (k - .5) * w, r.moyenne, w * .92, yerr=r.ic95, capsize=3, color=C[m],
               label=f"{m} ({r.octets.mean() / 1024:.1f} Ko)")
    ax.set_xticks(x, profs); ax.set_ylabel("délai d'authentification (ms)")
    ax.set_title("Délai de bout en bout : image (JPEG q75, 250 px) vs template — moyenne ± IC95")
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / "s2_template_vs_image.png", dpi=200); plt.close(fig)

    # (b) délai (hors préparation) vs taille de l'image envoyée
    fig, ax = plt.subplots(figsize=(6, 3.6))
    for k, p in enumerate(profs):
        r = s[(s.profile == p) & (s["mode"] == "image")].sort_values("octets")
        ax.plot(r.octets / 1024, r.t_req_ms, "o-", ms=5, color=list(BW.values())[k], label=p)
    ax.set_xlabel("taille de la requête (Ko)"); ax.set_ylabel("envoi + traitement serveur (ms)")
    ax.set_title("Mode image : effet de la taille (qualité JPEG / résolution)"); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(FIG / "s2_delai_vs_taille.png", dpi=200); plt.close(fig)

# ---------------- Scénario 3 : applicatif ----------------
f = R / "scenario3_multi.csv"
if f.exists():
    d = pd.read_csv(f); d = d[(d.rep > 0) & d.error.isna()]
    d["type"] = d.profile.str.split("_").str[0]
    s = summarize(d, ["type", "mode"], "t_total_ms").round(2)
    s.to_csv(R / "scenario3_multi_synthese.csv", index=False); print(s.to_string(index=False))
    fig, ax = plt.subplots(figsize=(5.5, 3.5)); types = sorted(d.type.unique(), key=lambda t: t != "seq")
    x = np.arange(len(types)); w = .36
    for k, m in enumerate(["template", "image"]):
        r = s[s["mode"] == m].set_index("type").reindex(types)
        ax.bar(x + (k - .5) * w, r.moyenne, w * .92, yerr=r.ic95, capsize=3, color=C[m], label=m)
    ax.set_xticks(x, ["successives" if t == "seq" else f"simultanées ({t[3:]} util.)" for t in types])
    ax.set_ylabel("délai d'authentification (ms)"); ax.set_title("4 utilisateurs : successives vs simultanées")
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / "s3_multi_utilisateurs.png", dpi=200); plt.close(fig)

# ---------------- Scénario 3 : NS-3 LENA ----------------
f = R / "scenario3_ns3.csv"
if f.exists():
    d = pd.read_csv(f)
    rows = []
    for (m, bw, n), g in d.groupby(["mode", "bw_mhz", "n_ue"]):
        rows.append(dict(mode=m, bw_mhz=bw, n_ue=n, runs=len(g),
                         completion_ms=g.mean_completion_ms.mean(), completion_ic95=ci95(g.mean_completion_ms),
                         completion_max_ms=g.max_completion_ms.mean(), delai_paquet_ms=g.mean_pkt_delay_ms.mean(),
                         gigue_ms=g.mean_jitter_ms.mean(), pertes_pct=g.loss_pct.mean(),
                         debit_rafale_mbps=g.burst_thr_mbps.mean(), debit_ic95=ci95(g.burst_thr_mbps)))
    s = pd.DataFrame(rows).round(3); s.to_csv(R / "scenario3_ns3_synthese.csv", index=False); print(s.to_string(index=False))
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=False)
    for ax, m in zip(axs, ["template", "image"]):
        for bw in [5, 10, 20]:
            r = s[(s["mode"] == m) & (s.bw_mhz == bw)].sort_values("n_ue")
            ax.errorbar(r.n_ue, r.completion_ms, yerr=r.completion_ic95, marker="o", ms=5, capsize=3,
                        color=BW[bw], label=f"{bw} MHz")
        ax.set_xscale("log", base=2); ax.set_xticks([1, 2, 4, 8, 16, 32], ["1", "2", "4", "8", "16", "32"])
        ax.set_xlabel("nombre d'UE s'authentifiant simultanément"); ax.set_ylabel("délai de transfert uplink (ms)")
        ax.set_title(f"Mode {m} ({'≈1,2 Ko' if m == 'template' else '≈20 Ko'}) — moyenne ± IC95")
        ax.legend(frameon=False, title="bande LTE")
    fig.tight_layout(); fig.savefig(FIG / "s3_ns3_delai.png", dpi=200); plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    for bw in [5, 10, 20]:
        r = s[(s["mode"] == "image") & (s.bw_mhz == bw)].sort_values("n_ue")
        ax.errorbar(r.n_ue, r.debit_rafale_mbps, yerr=r.debit_ic95, marker="o", ms=5, capsize=3, color=BW[bw], label=f"{bw} MHz")
    ax.set_xscale("log", base=2); ax.set_xticks([1, 2, 4, 8, 16, 32], ["1", "2", "4", "8", "16", "32"])
    ax.set_xlabel("nombre d'UE"); ax.set_ylabel("débit uplink agrégé (Mb/s)")
    ax.set_title("Mode image : saturation de la voie montante"); ax.legend(frameon=False, title="bande LTE")
    fig.tight_layout(); fig.savefig(FIG / "s3_ns3_debit.png", dpi=200); plt.close(fig)
print(f"Synthèses et figures dans {R.resolve()}")
