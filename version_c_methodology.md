# Version C — DDPM résiduel conditionnel avec contrainte de contours

Document de méthode. Aucun entraînement Version C n'a été lancé. Aucun gain de qualité n'est annoncé. Les chiffres de calibration viennent d'un passage validation du 15 décembre 2026, réseau non entraîné.

## Objectif

Version C reprend l'architecture et le fonctionnement de Version B, puis ajoute une contrainte de préservation des contours anatomiques. Le réseau reste un prédicteur de bruit. La contrainte n'ajoute aucun paramètre.

## Formulation résiduelle, identique à Version B

```text
r0 = x - y
r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon
epsilon_hat = epsilon_theta(r_t, y, t)
r_hat_0 = (r_t - sqrt(1 - alpha_bar_t) * epsilon_hat) / sqrt(alpha_bar_t)
x_hat = y + r_hat_0
```

`x` est la coupe CLEAN. `y` est DOSE25 ou DOSE10. `epsilon` est le bruit gaussien, cible DDPM. `r0` est le résidu observé. Ces deux cibles ne sont pas confondues.

Calendrier lu dans `configs/version_b.yaml` et repris dans `configs/version_c.yaml` : `T = 1000`, linéaire, `beta` de `1e-4` à `0.02`. Patches `128 x 128` extraits de coupes `256 x 256`.

## Perte

Perte de diffusion, MSE entre le bruit réel et le bruit prédit :

```text
L_diff = (1 / N) * sum_i (epsilon_i - epsilon_hat_i)^2
```

Détection des contours : opérateur de Sobel sur l'image reconstruite `x_hat`, jamais sur `epsilon`. Les noyaux 3 x 3 sont

```text
Kx = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
Ky = [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]
```

Magnitude :

```text
S(I) = sqrt( (I * Kx)^2 + (I * Ky)^2 + 1e-12 )
```

Perte de contours, entre l'image reconstruite et la CT de référence :

```text
L_contour = moyenne | S(x_hat) - S(x) |
```

`magnitude_sobel` et `perte_contours` sont calculées en FP32. L'autocast AMP est désactivé autour de ces deux fonctions.

Pendant l'apprentissage, `r_hat_0` est reconstruit sans clip, et `x_hat` n'est pas borné dans `[0, 1]`, pour laisser passer le gradient de `L_contour`. Les métriques d'évaluation calculent PSNR, SSIM, RMSE et l'erreur de contours sur `x_hat` clampé `[0, 1]`.

Perte totale, avec coefficient `lambda_contours` :

```text
L = L_diff + lambda_contours * L_contour
```

## Calibration de lambda_contours

Le critère a été écrit avant les mesures, sans ouvrir le test :

`outputs/cloud/version_c/calibration_lambda/critere_avant_mesures.md`

Calibration : validation seulement, `JeuPairesResidu` `usage=validation`, réseau non entraîné, graine 42, `t` et `epsilon` figés. Grille `0.01, 0.05, 0.1, 0.2`.

Mesures sur 8 patches validation : `L_diff = 1.5954806804656982`, `L_contour = 93.05745697021484`.

Règle : admissible si `0.10 <= (lambda * L_contour) / L_diff <= 1.00` et gradients finis ; parmi les admissibles, minimiser l'écart de ce rapport à `0.50`.

Seul `lambda = 0.01` est admissible, avec un rapport `0.583`. `configs/version_c.yaml` fixe `lambda_contours: 0.01`.

Journal : `outputs/cloud/version_c/calibration_lambda/`.

Limite : cette calibration porte sur un réseau non entraîné. Une recalibration après entraînement, toujours sur validation, n'est pas faite ici.

## Choix de Sobel

Sobel est retenu pour quatre raisons.

1. Il est différentiable : la contrainte peut rétropropager jusqu'à `epsilon_theta`.
2. Il est local et peu coûteux sur des patches `128 x 128`.
3. Il répond aux interfaces d'intensité, donc aux bords anatomiques visibles en CT, sans exiger un détecteur appris.
4. Il ne change pas l'architecture : Version C garde le même U-Net que Version B, donc le même nombre de paramètres.

Canny n'est pas utilisé : le seuillage et le suivi d'hystérésis ne sont pas différentiables de façon simple. Un réseau de contours préentraîné n'est pas utilisé : aucun poids externe n'est chargé.

Limite connue : aux grands `t`, `alpha_bar_t` est petit, donc `r_hat_0` peut être instable. `L_contour` porte alors sur une reconstruction bruitée. C'est une limite de la formulation à un pas, pas une preuve de préservation des contours.

## Architecture et paramètres

Même U-Net que Version B : entrée `concat(r_t, y)`, sortie `epsilon_theta`, 32/64/128/128 canaux, attention au goulot. Nombre de paramètres mesuré : **5 908 321**.

## Données et partitions

Mêmes volumes CLEAN, DOSE25, DOSE10, mêmes splits gelés. Train effectif 68 patients, validation 15, test 15. C158 exclu de l'index. Le test n'entre ni dans l'entraînement, ni dans la sélection, ni dans la calibration de lambda. Graine 42. Lot 4. Résidu calculé à la volée.

## Précision T4

`bf16_materiel` et `choisir_precision` de Version C suivent la règle de Version B, sans importer Version B. `bf16_materiel_seulement: true`. Sur T4, `auto` doit choisir FP16 + `GradScaler`. Le BF16 émulé est refusé. Sur CPU, `choisir_precision` retourne `desactive_cpu`.

## Critère de checkpoint

Le meilleur checkpoint reste choisi sur la **perte totale de validation** `L = L_diff + lambda_contours * L_contour`.

Ce critère est conservé. Il diffère de Version A et de Version B, qui sélectionnent sur la perte de bruit (MSE de `epsilon`). Les deux pertes sont journalisées : `perte_toutes` et `perte_diffusion`, plus `perte_contours`. Le critère n'est pas changé en silence.

## Métriques préparées, non mesurées sur le test

`src/partie_c/version_c/metrics.py` : PSNR, SSIM, RMSE (`data_range=1`), erreur de contours, variance multi-échantillons, temps d'inférence. Le taux de faux contours exige `d`. Sans `d`, la fonction refuse. Aucune valeur de `d` n'est inventée.

## Évaluation finale, non exécutée

`src/partie_c/version_c/evaluer.py` refuse sans `--evaluation-finale`. Le test n'est lu qu'avec `usage="evaluation_finale"`. Écriture prévue sous `outputs/cloud/version_c/evaluation_test/`. Ce module n'a pas été lancé.

## Entraînement prévu, non exécuté

`train.py` prévoit AMP si CUDA est compatible, reprise depuis `dernier.pt`, sauvegarde de `dernier.pt` à chaque époque, `meilleur.pt` sur la perte totale de validation, et un checkpoint horaire si `intervalle_sauvegarde_secondes` est atteint. Rien de cela n'a été lancé.

Commande Colab T4, après accord seulement :

```text
python -u -m src.partie_c.version_c.train --config configs/version_c.yaml --entrainement-complet
```

Reprise :

```text
python -u -m src.partie_c.version_c.train --config configs/version_c.yaml --entrainement-complet --reprise
```

## Limites

- Aucun entraînement Version C.
- Aucune comparaison A/B/C de PSNR, SSIM ou RMSE sur test.
- `d` des faux contours n'est pas fixé.
- AMP T4 non observé sur ce poste, CUDA absent.
- Le notebook Colab n'a pas été exécuté.
- Version A et Version B n'ont pas été modifiées.
