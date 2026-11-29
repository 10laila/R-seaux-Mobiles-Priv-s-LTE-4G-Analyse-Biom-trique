# Kit de simulation : authentification SIM + biométrie sur un réseau LTE privé

Groupe A4, ISIC3, module Systèmes Mobiles Avancés 4G/5G (2026/2027)

## Contenu

| Dossier | Rôle | Scénario |
|---|---|---|
| `lte/` | Installation et lancement d'Open5GS + srsRAN 4G/ZeroMQ, mesures RTT et débit | 1 (réseau) |
| `biometrie/lfw_eval.py` | FAR, FRR, EER, ROC, DET sur LFW, plus l'effet de la qualité JPEG et de la résolution | 1 (biométrie) |
| `auth/` | Serveur FastAPI (SIM + visage), client, enrôlement | 2 et 3 |
| `scenario2/` | Image ou template, 3 profils réseau (tc-netem, ou `nfq_netem.py` si netem est absent) | 2 |
| `scenario3/` | 4 utilisateurs successifs ou simultanés, balayage NS-3 LENA (5, 10, 20 MHz ; 1 à 32 UE) | 3 |
| `analysis/analyse.py` | Moyennes, IC 95 % (Student), tableaux de synthèse, figures | 5 |
| `results/` | Résultats déjà obtenus (voir `results/RESULTATS.md`) | |

## Ordre d'exécution (Ubuntu 22.04 natif ou WSL2, en root)

```bash
cd lte
sudo ./00_install.sh                 # une seule fois (≈ 20-30 min, compile srsRAN)
sudo ./01_configure_open5gs.sh       # PLMN 001/01, TAC 7, 4 abonnés, NAT
sudo PRB=50 ./02_run_lte.sh          # terminal 1 : eNB + UE (laisser tourner)
sudo PRB=50 ./03_scenario1_network.sh   # terminal 2 : RTT + iperf3 → results/scenario1_reseau.csv
#   refaire 02 + 03 avec PRB=25 (5 MHz) et PRB=100 (20 MHz)

cd ../biometrie && python3 lfw_eval.py          # télécharge LFW automatiquement (≈ 30-60 min)

cd ../auth
#   photos/<prenom>.jpg : 1 photo d'enrôlement par membre (khadija.jpg, laila.jpg, aya.jpg…)
#   probes/<prenom>.jpg : une AUTRE photo de chaque membre (prise le jour du test)
python3 enroll.py photos/

cd ..
sudo MODE=lte PROBE=probes/khadija.jpg IMSI=001010123456780 N=31 ./scenario2/run_scenario2.sh
sudo MODE=lte N=21 ./scenario3/run_multi_users.sh
./scenario3/run_ns3_sweep.sh
python3 analysis/analyse.py results
```

Si `tc qdisc add … netem` répond « Specified qdisc kind is unknown » (cas de certains noyaux WSL2), ajoutez `EMU=nfq` à la commande du scénario 2.

## Points méthodologiques à reprendre dans le rapport

- **Facteur SIM.** Dans la chaîne LTE, l'attachement de l'UE prouve déjà l'AKA 3GPP (USIM, Milenage, HSS Open5GS). Le serveur ajoute une couche applicative de type défi-réponse : `RES = HMAC-SHA256(Ki, RAND)`. Elle lie l'identité IMSI à la requête biométrique.
- **Mode template.** Le client envoie 128 valeurs float32, soit 512 octets. Le mode image envoie un JPEG de 5 à 50 Ko.
- **Un seul UE radio.** srsRAN 4G avec ZeroMQ ne gère qu'un UE. Les 4 utilisateurs du test applicatif partagent donc le tunnel `ue1`. La montée en charge radio vient de NS-3, qui simule sa propre cellule. Les deux résultats se complètent mais ne se mélangent pas.
- **Chauffe.** La 1re tentative de chaque série est écartée, car elle ouvre la connexion TCP et charge le modèle. D'où `N=31`, qui donne 30 mesures utiles.
- **Profils réseau.** Ils s'appliquent dans chaque sens :
  - normal : 10 ± 2 ms ;
  - latence : 100 ± 20 ms ;
  - pertes : 10 ± 2 ms et 5 % de pertes ;
  - tous les profils sont limités à 20 Mb/s.
