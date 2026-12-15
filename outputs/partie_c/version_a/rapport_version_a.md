# Version A — DDPM conditionnel avec U-Net

Référence expérimentale de la partie C. Le modèle prédit le bruit de diffusion. La formulation résiduelle et la préservation des contours ne sont pas commencées. Aucun entraînement complet n'a été lancé.

## Environnement

| Élément | Mesure |
|---|---|
| Python | 3.11.9 |
| PyTorch | 2.13.0+cpu |
| CUDA | absent |
| GPU | aucun GPU NVIDIA exposé (`nvidia-smi` introuvable) |
| RAM | 15,65 Go, dont environ 0,79 Go libres au moment de l'audit (94,9 % occupés) |
| Disque F: | 39,64 Go libres sur 237,85 Go |

Les lectures d'en-têtes et de manifestes n'ont pas produit d'erreur d'entrée-sortie. Le détail est dans `outputs/partie_c/audit_environnement.md`.

## Dataset et partitions

L'index reconstruit à partir du bilan et des manifestes, sans les modifier, contient 17 411 coupes : 34 volumes complets (11 011 coupes, tous en train) et 64 patients échantillonnés (6 400 coupes). C158 est absent de cet index.

| Split | Patients | Coupes | Usage dans cette version |
|---|---:|---:|---|
| Train | 68 | 14 411 | apprentissage |
| Validation | 15 | 1 500 | perte, figures, choix du checkpoint |
| Test | 15 | 1 500 | non chargé |

Le chargeur refuse le test. Un appel explicite sans autorisation a bien levé une erreur pendant le protocole de fumée. Les patients des trois splits sont disjoints.

Pour un volume complet, CLEAN, DOSE25 et DOSE10 partagent l'indice. Pour un patient échantillonné, la dose à la position k du fichier de 100 coupes correspond à l'indice original enregistré à cette position, et CLEAN est lu à cet indice dans `data/processed`. Chaque coupe est lue seule : le volume n'est pas mis en mémoire.

Les deux doses alternent : l'élément pair est DOSE25, l'élément impair est DOSE10, pour la même coupe. Une époque complète compte donc 28 822 paires d'apprentissage, également réparties entre les deux doses.

Le premier lot réellement lu était C002, volume complet, train, indice 0, en patch central 128 × 128, une fois en DOSE25 et une fois en DOSE10.

## Architecture U-Net

Le réseau reçoit la concaténation de `x_t` et de `y` (2 canaux) et l'indice de pas `t`. Il renvoie un canal : le bruit prédit.

- Quatre niveaux, 32, 64, 128 puis 128 canaux.
- Deux blocs résiduels par niveau, avec normalisation par groupes et SiLU.
- Descente par convolution de pas 2, montée par interpolation au plus proche, convolution, et concaténation des sauts.
- Embedding sinusoïdal du pas, de dimension 128, projeté puis ajouté dans chaque bloc résiduel.
- Auto-attention au goulot.
- Initialisation aléatoire de Kaiming pour les convolutions et de Xavier pour les couches linéaires. Aucun poids préentraîné n'est chargé.

Nombre de paramètres mesuré : **5 908 321**.

Une passe avant et arrière sur un lot de taille 1 en 128 × 128 a pris 1,92 s sur ce CPU. Une passe avant seule en 256 × 256 a produit une sortie `(1, 1, 256, 256)` finie. La rétropropagation en 256 × 256 n'a pas été mesurée. Avec la RAM libre observée, le réglage retenu pour l'apprentissage est le patch de 128 pixels extrait de la coupe 256, et non un redimensionnement : CLEAN et la dose subissent le même cadre.

## Équations

`x0` est la coupe CLEAN dans l'échelle stockée, `[0, 1]`. `y` est la coupe DOSE25 ou DOSE10 dans la même échelle. `epsilon` est un bruit gaussien standard.

Processus direct, contrôlé numériquement pour `T = 1000`, calendrier linéaire de `beta` entre `1e-4` et `0,02` :

`x_t = sqrt(alpha_bar_t) * x0 + sqrt(1 - alpha_bar_t) * epsilon`

avec `alpha_t = 1 - beta_t` et `alpha_bar_t` le produit cumulé des `alpha`. Mesures du calendrier : `beta` initial `9,99999975e-5`, `beta` final `0,020`, `alpha_bar` initial `0,9999`, `alpha_bar` final `4,036e-5`. `alpha_bar` est strictement décroissant.

Le U-Net prédit `epsilon`. La perte est l'écart quadratique moyen entre cette prédiction et le bruit tiré. Ce n'est pas une prédiction de `x - y`.

Le processus inverse de référence est celui de Ho et al. : à partir de `epsilon` prédit, on reconstruit une estimation de `x0`, puis la moyenne postérieure, et l'on ajoute le bruit de la variance postérieure tant que `t > 0`. Pendant l'échantillonnage, `x0` prédit est ramené dans `[0, 1]`. Cette borne ne modifie pas la perte d'apprentissage.

DDIM est implémenté pour des figures plus rapides. Il ne remplace pas le DDPM comme processus de référence. Un calendrier cosinus est disponible dans le code ; la référence reste le calendrier linéaire.

## Hyperparamètres proposés

Fichier `configs/version_a.yaml`, adapté à ce poste :

- patch 128, lot 1, 0 worker ;
- AdamW, taux `1e-4`, weight decay `0,01`, gradient tronqué à 1 ;
- 1 000 pas, calendrier linéaire, espace image `[0, 1]` ;
- 20 époques maximum, arrêt si la perte de validation ne s'améliore pas pendant 8 époques ;
- pas de précision mixte, CUDA étant absent ;
- checkpoint au plus toutes les heures, plus un `dernier.pt` en fin d'époque ;
- le meilleur n'est remplacé qu'après copie vers `meilleur_precedent.pt` ;
- le critère de ce remplacement est la perte de bruit sur la validation, jamais une métrique du test.

Extrapolation, et non une époque mesurée : à 1,92 s par pas, les 28 822 pas d'une époque représenteraient environ 15 heures. Vingt époques représenteraient environ treize jours si l'arrêt précoce ne coupe pas plus tôt. Les figures DDIM ajoutent peu à côté de cette durée.

## Tests réellement exécutés

Le protocole `--smoke` s'est terminé sans erreur en 33 s. Le fichier `outputs/partie_c/version_a/smoke_test.json` contient les valeurs ci-dessous. L'entraînement complet est resté à `false`.

1. Équations du calendrier, du processus direct, de la reconstruction de `x0`, d'un DDPM court et d'un DDIM : réussies. La perte d'un réseau qui prédit un bruit nul, sur un lot nul, valait 1,0144, ordre de grandeur de la variance d'un bruit standard.
2. Index : 17 411, 14 411 et 1 500 coupes. Le test est bloqué.
3. Deux éléments consécutifs : même patient, même indice, doses 25 puis 10, forme `(1, 128, 128)`, valeurs finies.
4. Trois pas d'AdamW. Pertes : 1,6217, puis 1,4157, puis 1,2650. Le troisième pas réutilisait le premier lot. Ces trois nombres montrent que la rétropropagation tourne. Ils ne constituent pas une courbe d'apprentissage.
5. Perte de bruit sur deux coupes de validation, une par dose : DOSE25 1,1863, DOSE10 1,1992. Patient de la planche : C001, validation, indice 0, DOSE25.
6. Échantillonnage conditionnel. Le DDPM complet à 1 000 pas n'a pas été exécuté : un aller-retour du réseau prend déjà près de deux secondes. Le même code inverse a été exécuté avec un calendrier de 8 pas (2,86 s) et le DDIM a été exécuté avec 4 pas du calendrier à 1 000 (1,56 s). Les deux sorties sont finies, de forme `(1, 1, 128, 128)`.
7. Planche `outputs/partie_c/version_a/figures/fumee_clean_bruitee_restauree.png` : CLEAN, dose, image restaurée. L'image restaurée est un champ de bruit. PSNR 7,20, SSIM 0,0058, RMSE 0,436 pour le passage DDPM à 8 pas. Ces chiffres décrivent un réseau presque non entraîné. Ils ne servent pas à choisir un hyperparamètre et ne décrivent pas la qualité d'une restauration.
8. Checkpoints écrits : `dernier.pt` au pas 3, puis promotion. Après une perturbation volontaire des poids, le rechargement de `dernier.pt` a restauré les poids. `meilleur_precedent.pt` existe (pas 3) et `meilleur.pt` n'a pas été écrasé sans cette copie (pas 4). Ce sont des artefacts du test de reprise, pas un modèle sélectionné.
9. La règle « sauvegarder si 3600 s se sont écoulées » a été vérifiée sur des horloges simulées. Aucune heure réelle ne s'est écoulée, donc aucun checkpoint horaire n'a été produit par le temps réel.
10. La règle d'arrêt après 8 époques sans progrès a été vérifiée sur un compteur. Elle n'a pas été observée sur un entraînement.

## Configuration recommandée pour la suite

Lancer, seulement lorsque la machine peut rester occupée longtemps et que la RAM libre n'est plus saturée :

```text
python -m src.partie_c.version_a.train --config configs/version_a.yaml --entrainement-complet
```

La reprise utilise le même appel avec `--reprise`. Sans `--entrainement-complet`, le programme s'arrête.

Pendant une époque, le code prévu enregistre la perte de bruit sur 32 lots de validation, par dose, et le PSNR, le SSIM et le RMSE moyens de 4 coupes par dose, obtenues par DDIM à 50 pas. Une planche CLEAN / dégradée / restaurée est écrite pour la première de ces coupes. Cette boucle d'époque n'a pas été exécutée : aucune de ces moyennes n'existe encore. Le choix du checkpoint s'appuie sur la perte de bruit, pas sur le PSNR de ces quatre coupes, et jamais sur le test.

Le passage DDPM à 1 000 pas reste le processus de référence pour une vérification qualitative ultérieure, sur quelques coupes de validation. Il est trop lent pour être répété sur les 1 500 coupes à chaque époque avec ce CPU.

## Limites

- Pas de GPU. La précision mixte n'est pas utilisable.
- La mémoire libre était inférieure à 1 Go pendant l'audit. Un lot supérieur à 1, ou un apprentissage systématique en 256 × 256, n'a pas été tenté.
- Trois pas ne produisent pas une restauration. La planche le montre.
- Les métriques d'image du test de fumée et celles prévues dans la boucle longue ne couvrent pas toute la validation.
- Les checkpoints présents dans `outputs/partie_c/version_a/checkpoints/` sont ceux du test de sauvegarde.

## Préparation GPU externe — 12 décembre 2026

Reprise au point laissé le 11 décembre vers 23 h 57 : scripts dans `scripts/cloud/`, `configs/version_a_cloud.yaml` et `requirements-cloud.txt` déjà écrits, guide `docs/CLOUD_GPU_SETUP.md` encore absent, manifeste non produit. L'audit de la partie B n'a pas été refait. Aucun volume, manifeste historique ou split n'a été modifié.

Contrôles mesurés avant tout envoi :

| Contrôle | Mesure |
|---|---|
| Volumes train + validation | 249 fichiers, 83 patients, 15 392 078 976 octets |
| Fichiers listés avec empreinte | 256, dont 7 métadonnées |
| SHA-256 relus au hasard | 3 fichiers, identiques au manifeste |
| Patients de test dans cette liste | 0 |
| C158 dans les volumes listés | non |
| Volumes de test, paquet séparé | 45 fichiers, 15 patients, 2 048 923 264 octets, empreintes dans `manifeste_test_scelle.csv` |
| Espace libre sur F: après ces lectures | 42 209 800 192 octets |

Le contrôle technique `scripts/cloud/test_technique.py` a écrit `outputs/cloud_preparation/test_technique.json` avec `entrainement_complet` à faux. Une seule perte, 1,9030694961547852, a été mesurée sur un patch train de C002. Ce n'est pas une époque, pas une courbe, et le checkpoint `outputs/cloud_preparation/essai_technique/dernier.pt` est refusé comme modèle. La précision mixte est restée inactive : CUDA est absent. Les checkpoints de fumée dans `outputs/partie_c/version_a/checkpoints/` n'ont pas été repris.

Aucun entraînement GPU n'a tourné. Aucun PSNR, SSIM ou RMSE de modèle entraîné n'a été calculé. Rien n'a été envoyé : Kaggle affiche une page de connexion, Colab demande aussi une connexion et met en avant des offres payantes qui n'ont pas été ouvertes. Il n'y a pas de clé API, pas de clé SSH, pas de jeton Hugging Face. Le script `scripts/cloud/envoyer_kaggle.py` s'arrête avant tout transfert tant que `F:\MedRestore_Gen\secrets\kaggle.json` est absent. Il ne demande pas de GPU payant.

La commande distante, une fois la clé en place, est `scripts/cloud/lancer_version_a.sh` : entraînement `configs/version_a_cloud.yaml`, puis évaluation du test seulement après `meilleur.pt`. Le choix du checkpoint reste la perte de bruit sur la validation.
