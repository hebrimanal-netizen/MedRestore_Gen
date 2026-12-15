# Analyse visuelle de la Partie B

## Sélection déjà établie

Le tirage visuel utilise `random_state = 42`, avec un `numpy.random.Generator` construit sur PCG64. Deux patients sont tirés dans chaque split, puis deux indices par patient. Les volumes complets restent dans train. Les figures déjà écrites ne sont pas régénérées par l'ajout des cartes absolues :

- `outputs/partie_b/figures/01_comparaison_doses.png` : CLEAN, DOSE25 et DOSE10 ;
- `outputs/partie_b/figures/02_histogrammes_intensites.png` : histogrammes de ces coupes seulement ;
- `outputs/partie_b/figures/03_cartes_erreurs.png` : cartes signées `dose − CLEAN`, colormap divergente centrée sur zéro, échelle symétrique commune aux deux doses d'une même coupe.

| Patient | Groupe | Split | Indice original | Position de la dose |
|---|---|---|---|---|
| C030 | complet | train | 60 | 60 |
| C030 | complet | train | 28 | 28 |
| C190 | échantillon | train | 293 | 96 |
| C190 | échantillon | train | 223 | 73 |
| C189 | échantillon | validation | 219 | 71 |
| C189 | échantillon | validation | 241 | 78 |
| C249 | échantillon | validation | 293 | 83 |
| C249 | échantillon | validation | 42 | 12 |
| C245 | échantillon | test | 117 | 37 |
| C245 | échantillon | test | 154 | 49 |
| C012 | échantillon | test | 322 | 91 |
| C012 | échantillon | test | 276 | 78 |

Pour un volume complet, CLEAN, DOSE25 et DOSE10 sont lus au même indice. Pour un patient échantillonné, CLEAN est lu à l'indice original et les doses à la position du manifeste. Les moyennes des 17 411 paires restent dans `metriques_par_coupe.csv` et `rapport_metriques.json`.

## Cartes de différences absolues

La carte signée conserve le sens de l'écart : `D_signed = dose − CLEAN`. La carte absolue en retire le signe : `D_abs = |dose − CLEAN|`. Les deux doses d'une même coupe partagent le maximum de leurs cartes absolues. Aucune carte n'est normalisée sur son seul maximum. CLEAN et DOSE25 restent sur l'échelle fixe [0, 1].

Une zone forte peut venir du bruit de Poisson, mais aussi de la reconstruction par rétroprojection filtrée. Ces cartes ne démontrent pas, à elles seules, la conservation ou la perte d'une structure anatomique.

Figures ajoutées, sans remplacement des figures 01 à 03 :

- `outputs/partie_b/figures/analyse_visuelle/04_absolute_difference_maps.png`
- `outputs/partie_b/figures/analyse_visuelle/05_comparaison_complete_differences.png`

La figure 04 montre `|DOSE25 − CLEAN|` et `|DOSE10 − CLEAN|`. La figure 05 montre CLEAN, DOSE25, puis ces deux cartes absolues. La colormap des amplitudes est séquentielle (`magma`), avec une barre de couleur. L'échelle part de zéro.

Les nombres portent sur les 12 coupes du tirage, dans l'échelle normalisée, pas en unités Hounsfield. L'écart-type est celui de l'échantillon des différences absolues, avec le diviseur n − 1. La moyenne des 12 MAE n'est pas la moyenne des 17 411 paires.

| Patient | Groupe | Split | Indice | MAE DOSE25 | MAE DOSE10 | Max DOSE25 | Max DOSE10 | Écart-type DOSE25 | Écart-type DOSE10 |
|---|---|---|---|---|---|---|---|---|---|
| C030 | complet | train | 60 | 0,103730 | 0,109067 | 0,786163 | 0,854359 | 0,099644 | 0,104886 |
| C030 | complet | train | 28 | 0,104636 | 0,103712 | 0,620517 | 0,802713 | 0,101336 | 0,098984 |
| C190 | échantillon | train | 293 | 0,056068 | 0,082486 | 0,688601 | 0,644579 | 0,062907 | 0,091450 |
| C190 | échantillon | train | 223 | 0,032652 | 0,048606 | 0,287291 | 0,405166 | 0,029192 | 0,045210 |
| C189 | échantillon | validation | 219 | 0,033902 | 0,052722 | 0,283741 | 0,466312 | 0,033079 | 0,052950 |
| C189 | échantillon | validation | 241 | 0,037954 | 0,057810 | 0,350771 | 0,515594 | 0,038883 | 0,059590 |
| C249 | échantillon | validation | 293 | 0,040965 | 0,060466 | 0,422032 | 0,527812 | 0,042021 | 0,063511 |
| C249 | échantillon | validation | 42 | 0,062781 | 0,101593 | 0,508091 | 0,610945 | 0,060079 | 0,100461 |
| C245 | échantillon | test | 117 | 0,033751 | 0,051223 | 0,286278 | 0,481856 | 0,032883 | 0,050888 |
| C245 | échantillon | test | 154 | 0,029129 | 0,044113 | 0,231571 | 0,384824 | 0,028206 | 0,043118 |
| C012 | échantillon | test | 322 | 0,055183 | 0,069732 | 0,525406 | 0,564633 | 0,066340 | 0,078557 |
| C012 | échantillon | test | 276 | 0,039150 | 0,059549 | 0,375236 | 0,517658 | 0,039865 | 0,062076 |

Moyenne des 12 MAE visuelles : DOSE25 = 0,052492 ; DOSE10 = 0,070090.

Coupes où la MAE de DOSE10 est supérieure : 11 sur 12. Coupes où elle est inférieure : 1 sur 12. Égalités : 0.

Sur ces 12 coupes, la MAE de DOSE10 dépasse celle de DOSE25 pour 11 coupes, et reste en dessous pour 1 coupe. L'erreur absolue est donc généralement plus élevée pour DOSE10 dans ce tirage. Ce n'est pas une loi imposée à chaque coupe, et ce n'est pas un résultat recalculé sur les 17 411 paires.
