# Comparaison 512×512 et 256×256

Date : 2026-12-15. Dix coupes thoraciques pleine dose, déjà sur le disque. Aucun téléchargement, aucun réentraînement, aucun débruitage.

Les sources 512 existent. Ce sont les DICOM natifs de `data/raw`. Il n’y a pas de volume 512 précalculé : `data/processed/{patient}.npy` est déjà en 256×256. Le 512 utilisé ici est relu depuis le DICOM, fenêtré comme le projet, et arrêté avant le redimensionnement. Le contrôle d’appariement est chiffré : sur les dix coupes, ce 512 redescendu en 256 avec le même bilinéaire coïncide avec le NPY stocké, écart maximal 0.

## Réponses

1. **Le passage 512→256 retire de l’information spatiale.** Le 256 stocké est le résultat exact du bilinéaire Pillow appliqué au 512 fenêtré. Remonter ce 256 en 512 ne restitue pas l’image de départ. L’écart moyen absolu sur les dix coupes est **0,0223** dans l’échelle [0, 1], soit **44,6 HU de la fenêtre**.

2. **Les forts gradients sont les plus touchés.** Bords osseux, plèvre, parois bronchiques et vaisseaux périphériques portent l’écart. Sur les pixels hors air dont le gradient est dans le quartile le plus élevé, le MAE moyen est **0,0443** (89 HU de fenêtre). Sur le reste de ces pixels, il est **0,0200** (40 HU de fenêtre). Les plages homogènes — air hors du patient, gros vaisseaux, organe abdominal lisse — restent plus proches. Dans le poumon texturé, la carte montre aussi un mouchetis : le bilinéaire lisse le bruit de reconstruction en même temps que les fins marquages. Ces deux parts ne sont pas séparées par un estimateur supplémentaire.

3. **Les grands contours restent visibles à 256.** Paroi thoracique, médiastin, cœur, trachée, bronches principales, côtes et rachis se reconnaissent sur les dix coupes. Ils sont plus flous, et le zoom du 256 natif montre la grille de pixels. Les branches périphériques fines perdent du contraste ; certaines se confondent avec le fond.

4. **L’écart numérique est modéré au pixel médian et grand sur les bords.** Médiane moyenne de l’écart absolu : **0,0140** (28 HU de fenêtre). RMSE moyen : **0,0350** (70 HU de fenêtre). PSNR moyen des dix coupes : **29,43 dB**. PSNR calculé sur la MSE moyenne : **28,85 dB**. SSIM moyenne : **0,756**, de **0,536** (C280) à **0,905** (C180). Le maximum absolu atteint **0,83** sur un pixel de fort contraste : c’est un pire pixel, pas l’erreur typique. En moyenne, **57,4 %** des pixels dépassent 0,01 (20 HU de fenêtre), **29,3 %** dépassent 0,025 (50 HU) et **11,6 %** dépassent 0,05 (100 HU).

5. **Le 256 est la résolution de travail déjà figée de ce projet, et l’écart mesuré est assez grand pour interdire de le traiter comme la matrice native.** Les organes et les contours principaux restent exploitables pour un débruitage défini sur cette grille. Les scores obtenus plus tard contre la cible 256 ne voient pas l’information retirée ici, en amont de la simulation de dose et de l’entraînement.

6. **Les petites structures sont sous-représentées.** Le pixel dans le plan passe d’environ **0,66–0,78 mm** à **1,32–1,55 mm**. Une structure d’un à deux pixels natifs est moyennée avec ses voisins. Les zooms de C180, C098 et C280 montrent des marquages périphériques adoucis. Cette comparaison ne compte pas les vaisseaux disparus et ne donne pas une sensibilité de détection.

Ces chiffres mesurent le résidu du redimensionnement dans la fenêtre du projet. Ils ne sont pas un score diagnostique et ne sont pas un score de débruitage.

## Sources

| Rôle | Emplacement | Forme |
| --- | --- | --- |
| Original | `data/raw/{patient}/**/*.dcm` | 512×512, DICOM CT axiale pleine dose |
| Image de travail | `data/processed/{patient}.npy` | `(N, 256, 256)` float32, valeurs dans [0, 1] |
| Appariement | `outputs/rapports/index_coupes.csv` et `data/processed/{patient}.meta.json` | même patient, même `index_dans_npy`, même SOP |

La recette lue dans `medrestore/donnees_partition.py` (`hu_par_formule`, `fenetrer_hu`, `normaliser_fenetre`, `redimensionner_256`) est :

- HU = valeur stockée × RescaleSlope + RescaleIntercept
- fenêtre fixe [-1000, 1000] HU
- x = (HU fenêtré + 1000) / 2000
- Pillow, mode `F`, `Image.Resampling.BILINEAR`, puis clip [0, 1] pour le fichier 256

Les dix métadonnées `perte_resolution`, quand le champ est présent, disent déjà que ce bilinéaire 512→256 perd de l’information spatiale. Les mesures ci-dessous quantifient ce résidu.

Le 256 comparé est celui du NPY, pas une nouvelle réduction. La remontée vers 512 utilise le même appel Pillow, taille 512, sans clip supplémentaire. Sur ces dix coupes, la remontée est restée dans [0, 1]. Ce n’est pas l’inverse mathématique du sous-échantillonnage : un filtre bilinéaire de facteur 2 supprime des fréquences que la remontée ne recrée pas.

Contrôles satisfaits sur chaque coupe : `Rows` et `Columns` à 512, SOP Instance UID, `InstanceNumber`, position z à 0,05 mm, pente, intercept, `PixelSpacing`. Puis écart maximal 0 entre le 256 recalculé et le 256 stocké.

## Coupes

Sept patients d’entraînement et trois de validation. Aucun patient du test scellé. La position dans la pile est une fraction fixe de l’index (0 = premier index, z le plus bas de la série). Une recherche de ±20 coupes était prévue si la cible contenait trop peu de tissu ; les dix cibles ont été gardées telles quelles.

L’ordre des index suit z croissant. Les images vont des bases (foie et diaphragme, C219, C001) au thorax moyen (C180, C145, C002, C246, C280, C218) puis au thorax supérieur (trachée et sommets, C098, C295).

| # | Patient | Part | Index | z (mm) | Noyau | Pixel natif (mm) | MAE | RMSE | PSNR (dB) | SSIM |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 01 | C219 | train | 69/343 | -297,85 | B50f | 0,703 | 0,0309 | 0,0424 | 27,44 | 0,5993 |
| 02 | C180 | train | 121/346 | -226,50 | STANDARD | 0,775 | 0,0123 | 0,0232 | 32,69 | 0,9054 |
| 03 | C145 | train | 158/315 | -179,75 | STANDARD | 0,662 | 0,0143 | 0,0267 | 31,46 | 0,8921 |
| 04 | C002 | train | 181/279 | -143,85 | B50f | 0,742 | 0,0249 | 0,0383 | 28,34 | 0,7061 |
| 05 | C098 | train | 238/298 | -88,50 | CHST | 0,775 | 0,0136 | 0,0255 | 31,87 | 0,8828 |
| 06 | C246 | train | 152/362 | -249,85 | B50f | 0,742 | 0,0284 | 0,0426 | 27,42 | 0,6715 |
| 07 | C280 | train | 213/368 | -183,85 | B50f | 0,742 | 0,0379 | 0,0508 | 25,88 | 0,5358 |
| 08 | C001 | validation | 94/313 | -217,25 | STANDARD | 0,736 | 0,0125 | 0,0240 | 32,38 | 0,9011 |
| 09 | C218 | validation | 196/356 | -223,85 | B50f | 0,742 | 0,0240 | 0,0387 | 28,24 | 0,7317 |
| 10 | C295 | validation | 217/302 | -103,85 | B50f | 0,664 | 0,0242 | 0,0373 | 28,57 | 0,7366 |
| | **moyenne** | | | | | | **0,0223** | **0,0350** | **29,43** | **0,7563** |

Le pixel après resize est le double du pixel natif (1,32–1,55 mm). L’épaisseur de coupe, 1,25 ou 1,50 mm selon le patient, n’est pas modifiée : la comparaison est dans le plan.

Les quatre SSIM les plus basses sont des coupes Siemens B50f, noyau net. Les trois coupes GE STANDARD sont les trois SSIM les plus hautes. L’anatomie change en même temps que le noyau : ce n’est pas une comparaison de noyaux à anatomie fixée. C’est cohérent avec le fait qu’un noyau net contient plus de hautes fréquences, bruit compris, pour le bilinéaire à moyenner.

## Définition des chiffres

Tout est calculé entre le 512 fenêtré et le 256 stocké remonté en 512. `data_range` = 1 pour le PSNR et le SSIM, l’échelle [0, 1] de la fenêtre, pas le min–max de la coupe.

- MAE, RMSE : moyenne sur les 512×512 pixels
- PSNR : `skimage.metrics.peak_signal_noise_ratio`, `data_range=1`
- SSIM : `skimage.metrics.structural_similarity`, `data_range=1`, `win_size=7`, `gaussian_weights=False` (skimage 0.26.0)
- HU de fenêtre : écart normalisé × 2000. Cette conversion vaut à l’intérieur de [-1000, 1000]. Le contraste déjà écrêté en dehors de la fenêtre est absent des deux images.
- Hors air : pixels du 512 dont la valeur dépasse 0,02, soit un HU fenêtré supérieur à -960. Le MAE hors air moyen est 0,0261, un peu au-dessus du MAE global 0,0223. L’air autour du patient, où les deux images sont proches de 0, abaisse donc un peu la moyenne globale.
- Gradient : module du gradient NumPy. Le seuil est le percentile 75 de ce module sur les pixels hors air.
- Zoom : MAE dans la fenêtre 128×128 dessinée sur la figure. Moyenne 0,0314, au-dessus du MAE de la coupe entière.

La SSIM et le MAE portent sur toute la matrice, y compris le fond noir. Une SSIM de 0,90 (C180, C001) coexiste avec des vaisseaux fins visiblement adoucis dans le zoom. Une coupe dont le poumon est très texturé descend à 0,54 (C280). La ressemblance d’ensemble ne veut pas dire que les images sont interchangeables.

Les cartes colorées sont bornées au percentile 99 groupé des dix écarts absolus, **0,1363**. Au-dessus, la couleur sature. Les maxima réels sont dans le CSV (0,33 à 0,83).

## Lecture des figures

`comparaison_01.png` à `comparaison_10.png` : 512 d’origine, 256 stocké affiché en plus proche voisin, 256 remonté, carte d’écart, puis le même zoom. L’affichage gris est figé sur [0, 1]. La barre de 50 mm vient du `PixelSpacing` DICOM.

`planche_comparative.png` : les dix coupes dans le même ordre. `carte_erreur.png` : les dix cartes sur l’échelle commune, et l’histogramme groupé en échelle logarithmique. L’histogramme est dominé par les petits écarts et a une queue longue jusqu’au plafond d’affichage.

Ce que les images montrent :

- C219 (bases, coupole et rachis) : le 256 rend les bords osseux et la coupole en marches. L’intérieur plus homogène du corps vertébral reste proche. SSIM 0,60.
- C180 et C001 (STANDARD, SSIM 0,90) : le dessin général du cœur, des bronches et des côtes est conservé. Le zoom de C180, dans le poumon près du médiastin, montre des vaisseaux fins encore présents et moins nets. La carte s’allume sur ces bords, peu dans l’air extérieur.
- C098 (sommets, trachée) : la trachée et la paroi restent lisibles. Le zoom du sommet montre des marquages ponctuels moins séparés à 256.
- C280 (pire coupe, B50f, SSIM 0,54, MAE 0,0379) : le poumon est couvert de branches fines. Le zoom 512 les sépare ; le 256 les élargit et en fond plusieurs dans le fond. La carte est lumineuse dans presque tout le poumon, pas seulement sur la peau.

## Limites

- Échantillon de 10 coupes et 10 patients sur 99. Choix déterministe le long de z, pas un tirage aléatoire, pas la cohorte entière.
- Test scellé non utilisé.
- Pas de NPY 512. Le 512 est recalculé depuis le DICOM avec la fenêtre du projet. Le contrôle est la redescente exacte vers le NPY.
- La version Pillow utilisée lors de la création des NPY n’a pas été retrouvée dans les journaux. Pillow 12.3.0, sur cette machine, reproduit les dix coupes stockées avec un écart maximal de 0.
- C295 n’a pas de chemin DICOM dans `meta.json` (`lignes` sans `fichier_dicom`). Le fichier a été retrouvé par SOP Instance UID : `data/raw/C295/dicom/00000144.dcm`.
- Le zoom du 256 natif prend le bloc `coordonnée // 2`. Ce cadrage montre la même région ; la phase exacte des échantillons Pillow peut différer d’une fraction de pixel. Les métriques, elles, portent sur les matrices complètes.
- L’épaisseur selon z n’entre pas dans la comparaison.
- Le clip [-1000, 1000] est antérieur au resize. Cette étude ne mesure pas le contraste perdu par la fenêtre.
- Bruit de reconstruction et détail anatomique restent mélangés dans l’écart. Les lignes cohérentes des cartes suivent les bords ; le mouchetis du poumon suit aussi le lissage du bruit, surtout sur les noyaux B50f.
- Aucune conclusion sur la qualité d’un débruiteur : aucun modèle n’a été exécuté.

## Reproductibilité

```
C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe F:\MedRestore_Gen\outputs\comparaison_resolution\generer_comparaison.py
```

Le script ne lit que `data/raw`, `data/processed`, `data/splits` et `outputs/rapports/index_coupes.csv`. Il n’écrit que dans `outputs/comparaison_resolution`. `TEMP`, `TMP` et `MPLCONFIGDIR` pointent vers `F:\MedRestore_Gen\temp`.

Versions de cette exécution : Python 3.11.9, NumPy 2.4.6, Pillow 12.3.0, pydicom 3.0.2, scikit-image 0.26.0, SciPy 1.17.1.

Les nombres à huit décimales sont dans `metriques_comparaison.csv`. Le même contenu, avec les chemins DICOM et les coordonnées de zoom, est dans `mesures_comparaison.json`.
