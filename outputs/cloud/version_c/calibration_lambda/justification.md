# Justification du choix de lambda_contours

Le critère a été écrit dans `critere_avant_mesures.md` avant les mesures.
Le test n'a pas été ouvert. Le réseau n'a pas été entraîné.

## Mesures validation, tirages figés

- Split : validation, patient C001, 8 patches (4 coupes x 2 doses), indices 0
  à 7 du jeu validation. Petit nombre fixe, pas le test.
- Graine 42. `t` figés : 542, 67, 876, 414, 26, 335, 620, 924.
- `L_diff = 1.5954806804656982`
- `L_contour = 93.05745697021484`

`L_contour` de validation est plus grand que le chiffre train déjà connu
(20.58). Le réseau non entraîné reconstruit mal, surtout aux grands `t`.
Le critère n'utilise pas le chiffre train pour choisir.

## Grille

| lambda | L | lambda * L_contour | r = lambda L_contour / L_diff | gradients | admissible |
|---|---|---|---|---|---|
| 0.01 | 2.526055335998535 | 0.9305745697021485 | 0.5832565577857871 | finis | oui |
| 0.05 | 6.248353958129883 | 4.652872848510742 | 2.9162827889289353 | finis | non, r > 1 |
| 0.1 | 10.901226997375488 | 9.305745697021484 | 5.832565577857871 | finis | non, r > 1 |
| 0.2 | 20.206972122192383 | 18.611491394042968 | 11.665131155715741 | finis | non, r > 1 |

Normes de gradient non clipées, réseau non entraîné : 10.61, 14.92, 20.97, 33.76.

## Contrôle DDIM, réseau non entraîné

4 patches validation, DDIM 50, graine 42. Ces chiffres ne dépendent pas de
lambda. Ils ne servent pas à classer les candidats.

- RMSE moyen : 0.38684090971946716
- PSNR moyen : 8.25114111175974

Ce n'est pas une qualité de restauration. Le réseau n'est pas entraîné.

## Choix

Règle : parmi les candidats avec `0.10 <= r <= 1.00` et gradients finis,
minimiser `|r - 0.50|`. Un seul candidat est admissible : `lambda = 0.01`,
avec `r = 0.583`, écart à 0.50 égal à `0.083`.

`configs/version_c.yaml` est mis à `lambda_contours: 0.01`.

Limite : 0.05, 0.1 et 0.2 sont hors intervalle parce que `L_contour` est
élevé sur un réseau non entraîné. Une recalibration après un vrai
entraînement, toujours sur validation seulement, resterait à accorder.
Aucun entraînement n'est lancé ici.
