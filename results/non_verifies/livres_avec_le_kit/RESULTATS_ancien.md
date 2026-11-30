# Résultats obtenus (11/11/2026)

> **Provenance des chiffres.**
> - Les résultats NS-3 viennent d'une vraie simulation : 180 exécutions de LENA (ns-3.44).
> - Les résultats des scénarios 2 et 3 (partie applicative) ont été mesurés sur un banc local. Le client et le serveur réels communiquent par une paire veth, avec émulation des profils réseau, mais **sans la couche radio LTE**. La photo de test est une image d'exemple, pas un membre du groupe.
> - Les mesures sur la chaîne Open5GS/srsRAN et l'évaluation sur LFW restent à faire sur votre PC avec les scripts du kit.

## Scénario 3 : montée en charge radio (NS-3 LENA)

Paramètres de la simulation :
- 1 eNodeB, UE répartis entre 20 et 300 m, ordonnanceur Proportional Fair, perte de propagation de Friis ;
- authentifications simultanées (étalées sur 10 ms) ;
- 5 répétitions par point, IC 95 % (Student).

Délai de transfert uplink moyen d'une requête (ms) :

| UE | template 5 MHz | template 10 MHz | template 20 MHz | image 5 MHz | image 10 MHz | image 20 MHz |
|---|---|---|---|---|---|---|
| 1 | 14,5 | 14,5 | 14,5 | 23,5 | 18,5 | 16,5 |
| 4 | 15,0 | 14,5 | 14,4 | 48,1 | 29,2 | 20,3 |
| 8 | 16,3 | 14,7 | 14,4 | 85,5 | 47,4 | 28,3 |
| 16 | 21,7 | 15,9 | 14,5 | 160,5 | 84,9 | 46,8 |
| 32 | 36,0 | 21,3 | 15,5 | 311,1 | 160,0 | 84,6 |

**Lecture.**
- **Mode image.** Au-delà de 4 UE, le délai suit à peu près la loi « nombre d'UE × taille de l'image ÷ capacité uplink ». Il double quand on divise la bande par deux.
- **Saturation de la voie montante.** Le débit uplink agrégé plafonne vers 16,6 Mb/s à 5 MHz, 31,7 Mb/s à 10 MHz et 58,7 Mb/s à 20 MHz.
- **Mode template.** Il reste sous 16 ms jusqu'à 32 UE à 20 MHz.
- **Ordre de grandeur.** À 32 UE, une cellule de 5 MHz qui reçoit des templates (36 ms) est 2,3 fois plus rapide qu'une cellule de 20 MHz qui reçoit des images (84,6 ms). Envoyer le template vaut donc mieux que quadrupler la bande.
- **Aucune perte**, une fois le tampon RLC UM agrandi.
- **Remarque utile pour la discussion.** Avec le tampon RLC UM par défaut (10 Ko), une image de 20 Ko envoyée en rafale perdait 55 % de ses paquets.

## Scénario 2 : image ou template sous 3 profils réseau (banc local)

Mesures sur 30 essais utiles par configuration. Délai de bout en bout (moyenne ± IC 95 %, en ms) :

| Profil | Template (512 o) | Image q30 (7,4 Ko) | Image q75 (13,7 Ko) | Image q95 (30,4 Ko) | Image q75 640 px (52,8 Ko) |
|---|---|---|---|---|---|
| normal | 162 ± 5 | 176 ± 5 | 189 ± 5 | 224 ± 6 | 392 ± 9 |
| latence | 608 ± 15 | 753 ± 17 | 1 037 ± 53 | 1 695 ± 72 | 2 586 ± 41 |
| pertes | 244 ± 53 | 236 ± 54 | 218 ± 22 | 296 ± 41 | 413 ± 26 |

**Lecture.**
- **Profil normal.** Le template n'est que 26 ms plus rapide que l'image q75. Son coût est dans le calcul de l'empreinte côté terminal (environ 106 ms). Le mode image, lui, paie environ 110 ms de traitement côté serveur.
- **Profil latence élevée.** L'écart se creuse : 608 ms contre 1 037 ms. L'image demande plusieurs allers-retours TCP (démarrage lent), le template tient en un seul paquet.
- **Profil pertes.** Il produit surtout une forte dispersion : le 95e centile atteint 540 à 610 ms à cause des retransmissions TCP. L'écart entre template et image n'y est pas significatif, car les IC se chevauchent.
- **Résolution.** À 120 px de large, le visage n'est plus détecté et le taux d'acceptation tombe à 0 %. Il existe donc une résolution minimale à respecter.

## Scénario 3 : 4 utilisateurs sur le même lien (banc local, sans netem)

| Mode | Successives | 4 simultanées |
|---|---|---|
| template | 109 ± 2 ms | 217 ± 7 ms |
| image | 110 ± 2 ms | 406 ± 22 ms |

**Lecture.** En simultané, le mode image se dégrade presque deux fois plus que le template. Le serveur traite les 4 détections de visage à la suite.

**Limite.** Ici, le client et le serveur tournent sur la même machine à 2 cœurs. La contention processeur gonfle donc ces chiffres.

## Scénario 1 — Performances du réseau LTE

Mesures réalisées avec srsRAN 4G, Open5GS et ZeroMQ.
100 pings par configuration et 5 répétitions pour chaque débit.

| PRB | Bande passante | RTT moyen (ms) | Pertes | UL moyen (Mbps) | DL moyen (Mbps) |
|---:|---:|---:|---:|---:|---:|
| 25 | 5 MHz | 30.349 | 0 % | 8.098 | 15.694 |
| 50 | 10 MHz | 31.499 | 0 % | 18.661 | 31.217 |
| 100 | 20 MHz | 30.992 | 0 % | 37.497 | 46.383 |

Les débits augmentent avec la largeur de bande, tandis que le RTT
moyen reste proche de 31 ms dans les trois configurations.
