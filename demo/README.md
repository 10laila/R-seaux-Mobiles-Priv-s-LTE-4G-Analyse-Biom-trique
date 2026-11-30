# Démonstration : qui obtient l'accès ?

Quatre cas joués sur la chaîne réelle Open5GS + srsRAN 4G (ZeroMQ) + `auth/server.py`.

| Cas | SIM | Photo | Résultat attendu |
|---|---|---|---|
| `autorise` | abonné `001010123456780` | `user1_test.jpg` | accès autorisé |
| `imposteur` | abonné `001010123456780` | `impostor.jpg` | refus biométrique |
| `mauvaise_cle` | bon IMSI, clé K modifiée | `user1_test.jpg` | refus réseau (AKA) |
| `imsi_inconnu` | `001010123456799`, non enregistré | `user1_test.jpg` | refus réseau |

## Lancement

Arrêter d'abord `lte/02_run_lte.sh` (Ctrl+C) : la démonstration lance elle-même l'eNodeB et l'UE.
Depuis le dossier `kit/` :

```bash
# Page web, puis ouvrir http://127.0.0.1:8080
sudo .venv-biometrie/bin/python demo/serveur_demo.py

# Ou en terminal
sudo .venv-biometrie/bin/python demo/moteur.py
sudo .venv-biometrie/bin/python demo/moteur.py imposteur
```

Largeur de bande : `sudo PRB=25 …` (25, 50 par défaut, 100).
Résultats : `results/demo/demo_<date>.csv`.

## Comment le verdict est établi

1. **Réseau** : journaux de srsUE. Un refus exige un message explicite
   (échec d'authentification, Authentication Reject ou Attach Reject).
2. **Serveur** : seulement si l'UE a obtenu une adresse IP. `client.py` envoie le défi SIM et la photo.
3. Toute panne (pas de radio, délai dépassé, serveur muet) donne « test non concluant ».

L'UE est lancé dans un dossier temporaire neuf, sans fichier `.ctxt` : l'authentification
AKA complète est refaite à chaque cas. `ue.conf` n'est pas modifié (IMSI et clé sont passés
en ligne de commande).

## Illustration dans NetAnim

```bash
python3 scripts/netanim_acces.py    # sans sudo -> results/netanim_acces.xml
```

Le dernier essai complet et conforme est rejoué avec NS-3. **NS-3 n'authentifie rien** :
les verdicts et distances viennent du CSV, les paquets et leurs instants sont choisis pour
la lisibilité, et le HSS est un nœud dessiné. À présenter comme une illustration.

## Limites

- Un seul UE radio : les cas sont joués l'un après l'autre.
- Chaque cas utilise une seule photo : la démonstration illustre la décision, elle ne mesure
  pas les taux FAR/FRR (voir `biometrie/lfw_eval.py`).
- La détection du vivant n'est pas traitée : une photo de l'abonné serait acceptée.

## Tests de la logique (sans radio ni sudo)

```bash
python3 demo/test_moteur.py
```
