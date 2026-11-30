# Authentification SIM + biométrie sur un réseau LTE privé

Groupe A4, ISIC3, module Systèmes Mobiles Avancés 4G/5G (2026/2027)

## Contenu

| Dossier | Rôle |
|---|---|
| `lte/` | Installation, configuration d'Open5GS, lancement eNB/UE |
| `auth/` | Serveur FastAPI (SIM + visage), client, enrôlement |
| `app/` | Application utilisateur (web, locale) |
| `demo/` | Démonstration des 4 cas d'accès |
| `biometrie/` | Évaluation LFW |
| `scenario2/`, `scenario3/` | Image ou gabarit ; multi-utilisateurs et NS-3 |
| `scripts/` | Campagnes, métriques, vérification SIM, figures, vérification, sauvegarde |
| `config/` | Paramètres communs |
| `results/` | Mesures ; `consolide/` (générés), `non_verifies/` (à ne pas citer) |
| `figures/` | Figures du rapport (générées) |
| `docs/METHODE.md` | Méthode et paramètres de chaque scénario |

## Installation (une fois)

```bash
cd lte && sudo ./00_install.sh && sudo ./01_configure_open5gs.sh && cd ..
python3 -m venv .venv-biometrie && .venv-biometrie/bin/pip install -r requirements.txt
.venv-biometrie/bin/python auth/enroll.py auth/photos/user1.jpg
```

## Interface unique

```bash
sudo .venv-biometrie/bin/python interface/serveur.py       # http://127.0.0.1:8090
.venv-biometrie/bin/python interface/serveur.py            # consultation seule, sans radio
.venv-biometrie/bin/python interface/test_interface.py     # tests sans radio
```

Réseau, procédures, authentification en direct, mesures, calculs, comparaisons et figures
exportables en PNG. Les mesures affichées viennent de `results/consolide/` (relancer
`scripts/figures.py` après une nouvelle campagne puis recharger la page). Un seul programme
peut piloter la radio à la fois.

## Utilisation (depuis ce dossier)

La démonstration, l'application et la campagne réseau lancent elles-mêmes la radio : n'en
exécuter qu'une à la fois, sans `02_run_lte.sh`.

```bash
sudo .venv-biometrie/bin/python app/application.py          # http://127.0.0.1:8081
sudo .venv-biometrie/bin/python demo/serveur_demo.py        # http://127.0.0.1:8080
sudo .venv-biometrie/bin/python scripts/campagne_reseau.py  # scénario 1, 25/50/100 PRB
```

Scénario 2 (deux terminaux) :

```bash
sudo lte/02_run_lte.sh
sudo PROBE=auth/photos/user1_test.jpg N=30 scenario2/run_scenario2.sh
```

Sans `sudo` :

```bash
python3 scripts/ns3_balayage.py                    # scénario 3
.venv-biometrie/bin/python scripts/figures.py      # figures + results/RESULTATS.md
.venv-biometrie/bin/python scripts/verifier.py     # contrôles de cohérence
scripts/sauvegarde.sh                              # archive dans ~/sauvegardes
```

## Tests de la logique (sans radio)

```bash
python3 demo/test_moteur.py
.venv-biometrie/bin/python scripts/test_scripts.py
.venv-biometrie/bin/python app/test_application.py
```

## Points à reprendre dans le rapport

- **Facteur SIM.** L'attachement LTE prouve l'AKA 3GPP (Milenage, HSS Open5GS). Le serveur ajoute
  un défi-réponse `HMAC-SHA256(Ki, RAND)` qui lie l'IMSI à la requête biométrique.
- **Un seul UE radio** avec cette configuration ZeroMQ. La montée en charge vient de NS-3, qui
  simule sa propre cellule : les deux résultats ne se mélangent pas.
- **Limites.** Pas de détection du vivant ; en mode gabarit, le serveur fait confiance au
  terminal ; échanges HTTP non chiffrés par l'application.
- **Données personnelles.** `auth/photos/` et `auth/users.json` restent hors de git.
