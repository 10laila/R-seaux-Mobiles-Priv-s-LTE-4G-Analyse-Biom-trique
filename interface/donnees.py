"""
Rassemble, en lecture seule, tout ce que l'interface affiche : configuration réelle du
réseau (fichiers srsRAN, Open5GS, base d'abonnés) et mesures (results/consolide).
Les clés K, OPc et les gabarits biométriques ne sont jamais lus vers la sortie.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "scripts"))
import commun  # noqa: E402
import metriques  # noqa: E402

CONF = KIT / "lte/config"
OPEN5GS = Path("/etc/open5gs")
DIAMETER = Path("/etc/freeDiameter")
C = KIT / "results/consolide"
SERVICES = ["mongod", "open5gs-mmed", "open5gs-hssd", "open5gs-sgwcd", "open5gs-sgwud",
            "open5gs-smfd", "open5gs-upfd", "open5gs-pcrfd"]


def _lire(chemin):
    try:
        return Path(chemin).read_text(errors="replace")
    except OSError:
        return ""


def _valeur(texte, cle, defaut="?"):
    """Première affectation 'cle = valeur' d'un fichier de configuration srsRAN."""
    m = re.search(rf"(?m)^\s*{cle}\s*=\s*\"?([^\s\";]+)", texte)
    return m.group(1) if m else defaut


def _adresse(fichier, section):
    """Première 'address:' de la section de niveau 2 d'un fichier Open5GS."""
    m = re.search(rf"(?ms)^  {section}:\s*$(.*?)(?=^  \S|\Z)", _lire(OPEN5GS / fichier))
    a = re.search(r"address:\s*([0-9.]+)", m.group(1)) if m else None
    return a.group(1) if a else "?"


def _diameter(nom):
    m = re.search(r'(?m)^\s*ListenOn\s*=\s*"([^"]+)"', _lire(DIAMETER / f"{nom}.conf"))
    return m.group(1) if m else "?"


def _liste_yaml(fichier, cle):
    m = re.search(rf"{cle}\s*:\s*\[([^\]]+)\]", _lire(OPEN5GS / fichier))
    return [x.strip() for x in m.group(1).split(",")] if m else []


def configuration():
    enb, ue, rr, sib = (_lire(CONF / f) for f in ("enb.conf", "ue.conf", "rr.conf", "sib.conf"))
    earfcn = int(_valeur(rr, "dl_earfcn", "0"))
    bande7 = 2750 <= earfcn <= 3449
    mtu = re.search(r"(?m)^\s*mtu:\s*(\d+)", _lire(OPEN5GS / "smf.yaml"))
    return {
        "radio": {
            "prb": int(commun.parametres()["PRB"]), "earfcn_dl": earfcn,
            "bande": 7 if bande7 else None,
            "f_dl_mhz": round(2620 + 0.1 * (earfcn - 2750), 1) if bande7 else None,
            "f_ul_mhz": round(2500 + 0.1 * (earfcn - 2750), 1) if bande7 else None,
            "pci": int(_valeur(rr, "pci", "0")), "cell_id": _valeur(rr, "cell_id"),
            "tac": _valeur(rr, "tac"), "enb_id": _valeur(enb, "enb_id"),
            "mcc": _valeur(enb, "mcc"), "mnc": _valeur(enb, "mnc"),
            "ul_64qam": _valeur(sib, "enable_64_qam", "false") == "true",
            "algo_usim": _valeur(ue, "algo"), "tx_gain_enb": _valeur(enb, "tx_gain"),
        },
        "adresses": {
            "enb_s1c": _valeur(enb, "s1c_bind_addr"), "enb_s1u": _valeur(enb, "gtp_bind_addr"),
            "mme_s1ap": _adresse("mme.yaml", "s1ap"), "mme_gtpc": _adresse("mme.yaml", "gtpc"),
            "sgwc_gtpc": _adresse("sgwc.yaml", "gtpc"), "sgwc_pfcp": _adresse("sgwc.yaml", "pfcp"),
            "sgwu_pfcp": _adresse("sgwu.yaml", "pfcp"), "sgwu_gtpu": _adresse("sgwu.yaml", "gtpu"),
            "smf_gtpc": _adresse("smf.yaml", "gtpc"), "smf_pfcp": _adresse("smf.yaml", "pfcp"),
            "upf_pfcp": _adresse("upf.yaml", "pfcp"), "upf_gtpu": _adresse("upf.yaml", "gtpu"),
            "hss_s6a": _diameter("hss"), "mme_s6a": _diameter("mme"),
            "smf_gx": _diameter("smf"), "pcrf_gx": _diameter("pcrf"),
            "passerelle": commun.parametres()["PASSERELLE"],
        },
        "securite": {"integrite": _liste_yaml("mme.yaml", "integrity_order"),
                     "chiffrement": _liste_yaml("mme.yaml", "ciphering_order")},
        "mtu": int(mtu.group(1)) if mtu else 1400,
    }


def abonnes():
    """Profils Open5GS sans aucune clé, et présence d'un visage enrôlé."""
    requete = ('print(EJSON.stringify(db.subscribers.find({}, {_id:0, imsi:1, ambr:1, '
               '"security.amf":1, "slice.sst":1, "slice.session.name":1, "slice.session.qos":1}).toArray()))')
    try:
        r = subprocess.run(["mongosh", "--quiet", "open5gs", "--eval", requete],
                           capture_output=True, text=True, timeout=20)
        brut = json.loads(r.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return []
    try:
        enroles = {i for i, u in json.loads(_lire(KIT / "auth/users.json")).items() if u.get("template")}
    except ValueError:
        enroles = set()
    unites = ["bit/s", "kbit/s", "Mbit/s", "Gbit/s", "Tbit/s"]
    debit = lambda d: f"{d['value']} {unites[d['unit']]}"
    sortie = []
    for s in brut:
        session = s["slice"][0]["session"][0]
        sortie.append({"imsi": s["imsi"], "apn": session["name"], "qci": session["qos"]["index"],
                       "arp": session["qos"]["arp"]["priority_level"], "amf": s["security"]["amf"],
                       "ambr_dl": debit(s["ambr"]["downlink"]), "ambr_ul": debit(s["ambr"]["uplink"]),
                       "visage": s["imsi"] in enroles})
    return sortie


def services():
    r = subprocess.run(["systemctl", "is-active", *SERVICES], capture_output=True, text=True)
    return dict(zip(SERVICES, r.stdout.split()))


def _propre(d):
    """DataFrame -> liste de dictionnaires JSON (NaN -> null)."""
    return json.loads(d.to_json(orient="records"))


def scenario1():
    synthese = pd.read_csv(C / "s1_synthese.csv")
    mesures = pd.read_csv(C / "s1_mesures.csv")
    mesures = mesures[mesures.campagne.isin(synthese.campagne.unique())]
    rtt, gigue = {}, {}
    for prb, g in mesures[mesures.mesure == "rtt_ms"].groupby("prb"):
        v = g.sort_values("rep").valeur
        rtt[int(prb)] = [float(x) for x in v]
        gigue[int(prb)] = round(float(v.diff().abs().mean()), 2)
    pertes = {int(r.prb): float(r.valeur) for r in mesures[mesures.mesure == "pertes_pct"].itertuples()}
    return {"campagne": synthese.campagne.iloc[0], "synthese": _propre(synthese.drop(columns="source")),
            "rtt": rtt, "gigue_rtt": gigue, "pertes": pertes}


def profils(campagne):
    """{profil: [délai ms, gigue ms, pertes %, débit]} de la campagne affichée."""
    texte = _lire(KIT / "results/campagnes" / campagne / "profils.env")
    if not texte:  # campagnes antérieures à l'enregistrement des profils
        texte = "normal=0 0 0 -\nlatence=100 20 0 -\npertes=10 2 5 -\ndebit=0 0 0 20mbit"
    return {nom: valeur.split() for nom, valeur in (l.split("=", 1) for l in texte.split("\n") if "=" in l)}


def scenario2():
    d = pd.read_csv(C / "s2_mesures.csv")
    campagne = d.campagne.iloc[0]
    d = d[d.rep > d.rep.min()]  # première tentative écartée, comme dans figures.py
    cles = ["profile", "mode", "quality", "width"]
    g = d.groupby(cles).agg(
        n=("t_total_ms", "size"), total=("t_total_ms", "mean"), mediane=("t_total_ms", "median"),
        p95=("t_total_ms", lambda s: s.quantile(0.95)), ecart=("t_total_ms", "std"),
        defi=("t_chal_ms", "mean"), preparation=("t_prep_ms", "mean"), requete=("t_req_ms", "mean"),
        serveur=("server_ms", "mean"), octets=("payload_bytes", "median"),
        distance=("distance", "mean")).reset_index()
    g["acceptation"] = d.groupby(cles).accepted.apply(
        lambda s: 100 * s.astype(str).eq("True").mean()).values
    g["ic95"] = 1.96 * g.ecart / np.sqrt(g.n)
    return {"campagne": campagne, "profils": profils(campagne),
            "essais": int(len(pd.read_csv(C / "s2_mesures.csv"))),
            "configs": _propre(g.drop(columns="ecart"))}


def scenario3():
    s = pd.read_csv(C / "s3_synthese.csv")
    m = pd.read_csv(C / "s3_mesures.csv")
    extra = m.groupby(["trafic", "bw_mhz", "n_ue"]).agg(
        gigue_ms=("gigue_ms", "mean"), debit_mbps=("debit_rafale_mbps", "mean")).reset_index()
    return {"campagne": s.campagne.iloc[0], "simulations": int(len(m)),
            "synthese": _propre(s.merge(extra, on=["trafic", "bw_mhz", "n_ue"]))}


def biometrie():
    scores = pd.read_csv(C / "lfw_scores.csv").dropna(subset=["distance"])
    seuils = np.round(np.arange(0.2, 1.0001, 0.005), 3)
    courbe = [metriques.far_frr(scores.distance, scores.genuine, float(s)) for s in seuils]
    bords = np.arange(0, 1.2001, 0.025)
    legitimes = np.histogram(scores.distance[scores.genuine == 1], bords)[0]
    imposteurs = np.histogram(scores.distance[scores.genuine == 0], bords)[0]
    return {"metriques": _propre(pd.read_csv(C / "lfw_metriques.csv"))[0],
            "seuils": seuils.tolist(), "far": [100 * float(c[0]) for c in courbe],
            "frr": [100 * float(c[1]) for c in courbe],
            "bords": np.round(bords, 3).tolist(),
            "legitimes": legitimes.tolist(), "imposteurs": imposteurs.tolist(),
            "n_legitimes": int((scores.genuine == 1).sum()),
            "n_imposteurs": int((scores.genuine == 0).sum()),
            "degradation": _propre(pd.read_csv(C / "lfw_degradation.csv"))}


def demonstration():
    d = pd.read_csv(C / "demo.csv", dtype={"imsi": str})
    d = d.sort_values("horodatage").groupby("cas").tail(1)
    d["imsi"] = d.imsi.str.zfill(15)  # les zéros de tête sont perdus dans la synthèse
    return _propre(d)


def tout():
    parties = {"configuration": configuration, "abonnes": abonnes, "s1": scenario1, "s2": scenario2,
               "s3": scenario3, "bio": biometrie, "demo": demonstration}
    sortie, erreurs = {}, {}
    for nom, fonction in parties.items():
        try:
            sortie[nom] = fonction()
        except Exception as e:  # une source absente ne doit pas masquer les autres
            sortie[nom], erreurs[nom] = None, f"{type(e).__name__}: {e}"
    sortie["erreurs"] = erreurs
    sortie["seuil"] = float(commun.parametres()["SEUIL_VISAGE"])
    return sortie


if __name__ == "__main__":
    d = tout()
    print(json.dumps({"erreurs": d["erreurs"], "configuration": d["configuration"],
                      "abonnes": d["abonnes"]}, ensure_ascii=False, indent=1))
