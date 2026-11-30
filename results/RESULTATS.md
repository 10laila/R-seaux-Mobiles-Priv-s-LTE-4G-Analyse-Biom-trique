# Résultats

> Fichier généré par `scripts/figures.py` : ne pas le modifier à la main.
> `results/non_verifies/` n'est pas utilisé.

## Scénario 1 : réseau LTE

| PRB | Bande | Mesure | n | Moyenne | IC 95 % | Médiane | Campagne |
|---|---|---|---|---|---|---|---|
| 25 | 5 MHz | RTT (ms) | 100 | 31,35 | 1,33 | 31,05 | s1_20261129_163250 |
| 25 | 5 MHz | montant (Mb/s) | 5 | 8,06 | 0,12 | 8,04 | s1_20261129_163250 |
| 25 | 5 MHz | descendant (Mb/s) | 5 | 15,59 | 0,06 | 15,59 | s1_20261129_163250 |
| 50 | 10 MHz | RTT (ms) | 100 | 31,06 | 1,35 | 31,50 | s1_20261129_163250 |
| 50 | 10 MHz | montant (Mb/s) | 5 | 18,57 | 0,35 | 18,71 | s1_20261129_163250 |
| 50 | 10 MHz | descendant (Mb/s) | 5 | 31,22 | 0,52 | 31,41 | s1_20261129_163250 |
| 100 | 20 MHz | RTT (ms) | 100 | 30,35 | 1,32 | 30,55 | s1_20261129_163250 |
| 100 | 20 MHz | montant (Mb/s) | 5 | 39,52 | 0,32 | 39,57 | s1_20261129_163250 |
| 100 | 20 MHz | descendant (Mb/s) | 5 | 50,21 | 4,25 | 50,25 | s1_20261129_163250 |

Le RTT inclut les premiers pings, plus lents : comparer la moyenne à la médiane.

Figures : `figures/s1_debit.png`, `figures/s1_rtt.png`.
Sources : `results/campagnes/s1_20261129_163250/scenario1.csv`.

## Biométrie : LFW

| Paires | Non détectées | EER | Seuil EER | FAR (seuil 0,6) | FRR (seuil 0,6) | Précision 10-fold |
|---|---|---|---|---|---|---|
| 6000 | 0,75 % | 1,38 % | 0,637 | 0,47 % | 2,45 % | 98,69 ± 0,27 % |

FAR, FRR et EER portent sur les paires où un visage a été détecté.

Effet de la dégradation de la photo présentée (1 000 paires) :

| Condition | Octets | Non détectées (%) | EER (%) | FRR système (%) |
|---|---|---|---|---|
| original | 18883 | 0,6 | 1,31 | 2,4 |
| JPEG q=10 | 2994 | 4,2 | 2,51 | 11,3 |
| JPEG q=30 | 4959 | 0,8 | 2,02 | 3,4 |
| JPEG q=50 | 6371 | 0,7 | 1,51 | 3,6 |
| JPEG q=75 | 8716 | 0,9 | 1,71 | 3,2 |
| JPEG q=95 | 18883 | 0,8 | 1,51 | 2,8 |
| largeur 60px | 1659 | 91,5 | 9,27 | 94,2 |
| largeur 90px | 2526 | 1,7 | 1,73 | 5,6 |
| largeur 120px | 3384 | 1,1 | 1,21 | 2,8 |
| largeur 180px | 5725 | 0,8 | 0,71 | 2,4 |

Figures : `figures/lfw_*.png`. Sources : `results/biometrie_250px/` (images 250 x 250 px).

## Scénario 2 : image ou gabarit sur la chaîne LTE

| Profil | Mode | Qualité | Largeur | Octets | n | Moyenne (ms) | IC 95 % | 95e centile | Acceptation (%) |
|---|---|---|---|---|---|---|---|---|---|
| debit | image | 30 | 250 | 5772 | 29 | 173,3 | 3,3 | 186,8 | 100 |
| debit | image | 50 | 250 | 7298 | 29 | 189,4 | 5,0 | 206,3 | 100 |
| debit | image | 75 | 120 | 3989 | 29 | 132,3 | 2,0 | 140,7 | 100 |
| debit | image | 75 | 250 | 10146 | 29 | 197,3 | 4,5 | 215,4 | 100 |
| debit | image | 75 | 480 | 24750 | 29 | 404,1 | 7,4 | 438,0 | 100 |
| debit | image | 75 | 640 | 37954 | 29 | 588,1 | 20,1 | 637,5 | 100 |
| debit | image | 95 | 250 | 22282 | 29 | 248,8 | 4,6 | 265,7 | 100 |
| debit | template | – | 250 | 512 | 29 | 175,4 | 4,4 | 195,5 | 100 |
| latence | image | 30 | 250 | 5772 | 29 | 556,8 | 7,2 | 582,3 | 100 |
| latence | image | 50 | 250 | 7298 | 29 | 556,7 | 8,1 | 577,0 | 100 |
| latence | image | 75 | 120 | 3989 | 29 | 536,2 | 14,5 | 572,0 | 100 |
| latence | image | 75 | 250 | 10146 | 29 | 545,5 | 5,6 | 569,5 | 100 |
| latence | image | 75 | 480 | 24750 | 29 | 821,8 | 31,2 | 954,1 | 100 |
| latence | image | 75 | 640 | 37954 | 29 | 1027,4 | 22,6 | 1099,2 | 100 |
| latence | image | 95 | 250 | 22282 | 29 | 553,5 | 8,5 | 585,0 | 100 |
| latence | template | – | 250 | 512 | 29 | 539,7 | 8,2 | 571,1 | 100 |
| normal | image | 30 | 250 | 5772 | 29 | 152,1 | 5,6 | 171,2 | 100 |
| normal | image | 50 | 250 | 7298 | 29 | 147,6 | 6,3 | 178,7 | 100 |
| normal | image | 75 | 120 | 3989 | 29 | 116,4 | 6,1 | 136,2 | 100 |
| normal | image | 75 | 250 | 10146 | 29 | 157,2 | 4,7 | 178,6 | 100 |
| normal | image | 75 | 480 | 24750 | 29 | 287,6 | 7,3 | 315,2 | 100 |
| normal | image | 75 | 640 | 37954 | 29 | 421,4 | 7,3 | 453,2 | 100 |
| normal | image | 95 | 250 | 22282 | 29 | 160,9 | 7,8 | 189,8 | 100 |
| normal | template | – | 250 | 512 | 29 | 158,9 | 4,6 | 178,7 | 100 |
| pertes | image | 30 | 250 | 5772 | 29 | 284,0 | 60,9 | 569,6 | 100 |
| pertes | image | 50 | 250 | 7298 | 29 | 338,7 | 83,7 | 774,9 | 100 |
| pertes | image | 75 | 120 | 3989 | 29 | 187,9 | 33,8 | 395,3 | 100 |
| pertes | image | 75 | 250 | 10146 | 29 | 330,7 | 55,2 | 588,4 | 100 |
| pertes | image | 75 | 480 | 24750 | 29 | 706,3 | 92,3 | 1083,3 | 100 |
| pertes | image | 75 | 640 | 37954 | 29 | 915,3 | 142,7 | 1480,2 | 100 |
| pertes | image | 95 | 250 | 22282 | 29 | 457,8 | 59,3 | 741,9 | 100 |
| pertes | template | – | 250 | 512 | 29 | 215,5 | 31,0 | 337,8 | 100 |

La première tentative de chaque série est écartée. Une seule photo est répétée : l'acceptation ne mesure pas un taux biométrique.

Figures : `figures/s2_*.png`. Source : `results/campagnes/s2_lte_20261130_001221/scenario2.csv`.

## Scénario 3 : montée en charge (simulation NS-3 LENA)

Transfert montant en UDP uniquement : ni AKA, ni calcul biométrique. Succès = tous les paquets reçus en moins de 1000 ms.

| Requête | Octets | Bande | UE | Délai moyen (ms) | IC 95 % | Pertes (%) | Succès (%) |
|---|---|---|---|---|---|---|---|
| gabarit | 512 | 5 MHz | 1 | 14,5 | 0,4 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 2 | 14,5 | 0,3 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 4 | 14,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 8 | 14,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 16 | 14,6 | 0,2 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 32 | 15,6 | 0,2 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 64 | 21,4 | 0,3 | 0,0 | 100 |
| gabarit | 512 | 5 MHz | 128 | 33,3 | 0,2 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 1 | 14,5 | 0,4 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 2 | 14,5 | 0,3 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 4 | 14,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 8 | 14,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 16 | 14,4 | 0,0 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 32 | 14,5 | 0,0 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 64 | 15,3 | 0,3 | 0,0 | 100 |
| gabarit | 512 | 10 MHz | 128 | 21,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 1 | 14,5 | 0,4 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 2 | 14,5 | 0,3 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 4 | 14,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 8 | 14,4 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 16 | 14,4 | 0,0 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 32 | 14,5 | 0,1 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 64 | 14,5 | 0,0 | 0,0 | 100 |
| gabarit | 512 | 20 MHz | 128 | 15,3 | 0,2 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 1 | 18,5 | 0,4 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 2 | 20,5 | 2,6 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 4 | 29,6 | 2,8 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 8 | 48,2 | 0,9 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 16 | 86,4 | 1,2 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 32 | 163,1 | 0,6 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 64 | 317,4 | 0,3 | 0,0 | 100 |
| image 250 px | 10146 | 5 MHz | 128 | 625,1 | 0,2 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 1 | 16,5 | 0,4 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 2 | 17,0 | 0,9 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 4 | 20,5 | 1,2 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 8 | 28,3 | 1,0 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 16 | 47,8 | 1,2 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 32 | 85,9 | 0,8 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 64 | 163,3 | 0,3 | 0,0 | 100 |
| image 250 px | 10146 | 10 MHz | 128 | 317,4 | 0,2 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 1 | 15,5 | 0,4 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 2 | 15,6 | 0,4 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 4 | 16,4 | 0,6 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 8 | 19,2 | 0,6 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 16 | 28,0 | 1,4 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 32 | 47,5 | 0,5 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 64 | 84,0 | 0,5 | 0,0 | 100 |
| image 250 px | 10146 | 20 MHz | 128 | 158,6 | 0,3 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 1 | 31,5 | 0,4 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 2 | 47,3 | 1,8 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 4 | 82,6 | 2,6 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 8 | 153,1 | 0,7 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 16 | 294,7 | 0,9 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 32 | 579,3 | 0,5 | 0,0 | 100 |
| image 640 px | 37954 | 5 MHz | 64 | 1149,5 | 0,4 | 0,0 | 0 |
| image 640 px | 37954 | 5 MHz | 128 | 2289,1 | 0,2 | 0,0 | 0 |
| image 640 px | 37954 | 10 MHz | 1 | 22,5 | 0,4 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 2 | 29,1 | 2,1 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 4 | 46,4 | 3,0 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 8 | 81,9 | 0,5 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 16 | 152,3 | 1,1 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 32 | 294,5 | 0,5 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 64 | 579,6 | 0,3 | 0,0 | 100 |
| image 640 px | 37954 | 10 MHz | 128 | 1149,6 | 0,3 | 0,0 | 0 |
| image 640 px | 37954 | 20 MHz | 1 | 18,5 | 0,4 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 2 | 20,7 | 1,3 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 4 | 28,3 | 1,9 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 8 | 45,8 | 0,5 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 16 | 81,2 | 1,2 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 32 | 152,1 | 0,7 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 64 | 286,2 | 0,4 | 0,0 | 100 |
| image 640 px | 37954 | 20 MHz | 128 | 562,4 | 0,2 | 0,0 | 100 |

Figure : `figures/s3_delai.png`. Source : `results/campagnes/ns3_20261129_231543/ns3.csv`.

## Contrôle d'accès (démonstration sur la chaîne réelle)

Dernier essai de chaque cas.

| Cas | IMSI | Verdict | Attendu | Distance | Campagne |
|---|---|---|---|---|---|
| autorise | 1010123456780 | AUTORISE | AUTORISE | 0,4847 | demo_20261129_174405 |
| imposteur | 1010123456780 | REFUSE_BIOMETRIE | REFUSE_BIOMETRIE | 0,6333 | demo_20261129_174405 |
| mauvaise_cle | 1010123456780 | REFUSE_RESEAU | REFUSE_RESEAU | – | demo_20261129_174405 |
| imsi_inconnu | 1010123456799 | REFUSE_RESEAU | REFUSE_RESEAU | – | demo_20261129_174405 |

Sources : `results/demo/`.
