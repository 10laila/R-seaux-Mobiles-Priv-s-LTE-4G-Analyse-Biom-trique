# Méthode et paramètres

Les valeurs réglables sont dans `config/parametres.env`.

## Environnement

Machine virtuelle `lte-lab` : Ubuntu 22.04.5, 4 cœurs, 11 Gio de mémoire, Python 3.10.12.
Open5GS 2.8.0, MongoDB 8.0, srsRAN 4G (ZeroMQ), iperf3 3.9, NS-3.43, NetAnim 3.109.

Chaîne : `srsUE (namespace ue1) ⇄ ZeroMQ ⇄ srsENB → Open5GS → ogstun 10.45.0.1`.

## Campagnes

Chaque mesure porte un identifiant `campagne` (scénario, date). Les nouvelles campagnes sont
écrites dans `results/campagnes/<identifiant>/`, avec un fichier `complet` en cas de succès.
Les fichiers antérieurs n'ont pas cette colonne : leur identifiant, tiré de leur date, est
ajouté dans `results/consolide/` (les fichiers bruts ne sont pas modifiés).

## Scénario 1 : réseau

- Bandes : 25, 50, 100 PRB (5, 10, 20 MHz), échantillonnage 5,76 / 11,52 / 23,04 MHz.
- RTT : `PING_NOMBRE` pings (100) vers 10.45.0.1, intervalle 0,2 s.
- Débits : iperf3 en TCP, `IPERF_REPETITIONS` essais (5) de `IPERF_DUREE` secondes (5), montant
  puis descendant (`-R`) ; valeur retenue : débit reçu.
- `scripts/campagne_reseau.py` relance eNodeB et UE pour chaque bande et envoie 5 pings de
  chauffe non enregistrés.
- Données historiques (25 au 27/11) : prises avec l'ancien script. Le RTT brut n'existe que pour
  50 PRB, sans chauffe écartée.

## Biométrie : LFW

- 6 000 paires officielles en 10 groupes (3 000 authentiques, 3 000 imposteurs), images non
  alignées de scikit-learn.
- Gabarit dlib 128 valeurs (`face_recognition`) ; score = distance euclidienne ; accepté sous le seuil.
- Les paires sans visage détecté sont exclues de FAR, FRR et EER, et comptées à part.
- Précision 10 groupes : seuil choisi sur 9 groupes, mesuré sur le dixième.
- Dégradation : 1 000 paires, seule la seconde photo est dégradée.
- `scripts/metriques.py` recalcule indépendamment FAR, FRR et EER.

## Scénario 2 : image ou gabarit

- Profils appliqués dans chaque sens avec tc-netem : valeurs `PROFIL_*`.
- 30 essais par configuration, le premier écarté. Moyenne et IC à 95 % (Student).
- Le délai total inclut le défi SIM, la préparation sur le terminal, l'envoi et le traitement.
- Client et serveur tournent sur la même machine : ils partagent le processeur.

## Scénario 3 : NS-3 LENA

- Langage : **C++** (`scenario3/lena-auth-load.cc`), les bindings Python étant désactivés.
- 1 eNodeB, UE répartis de 20 à 300 m, ordonnanceur Proportional Fair, propagation de Friis,
  SRS 160 (nécessaire pour 128 UE), tampon RLC UM de 512 Kio, serveur derrière le PGW (1 Gb/s, 2 ms).
- Requêtes UDP en paquets de 1 000 octets au plus, départs étalés sur 10 ms. Tailles : charges
  utiles mesurées au scénario 2 (512, 10 146, 37 954 octets), sans les en-têtes HTTP.
- Graine `NS3_GRAINE`, répétitions numérotées par `RngRun`.
- Délai = dernier paquet reçu - premier émis. Succès = tout reçu en moins de `NS3_DELAI_MAX_MS`.
- Non modélisé : AKA, TCP/HTTP, calcul biométrique.

## Application utilisateur

Information et consentement, IMSI, recherche dans Open5GS, attachement LTE (AKA), photo, envoi
de l'image ou du gabarit, décision. Échecs limités à `APP_MAX_TENTATIVES`, puis blocage de
`APP_BLOCAGE_SECONDES` secondes ; le compteur est en mémoire (remis à zéro au redémarrage) et
n'est pas appliqué par `auth/server.py` lui-même.
