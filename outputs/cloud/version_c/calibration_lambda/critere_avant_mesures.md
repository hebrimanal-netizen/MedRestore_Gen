# Critère de choix de lambda_contours — écrit avant les mesures

Ce texte est écrit avant le calcul des pertes de validation et avant toute
mesure de reconstruction DDIM. Le jeu de test n'est pas ouvert.

## Données et réseau

- Split : validation seulement (`JeuPairesResidu`, `usage="validation"`).
- Aucun volume d'un patient test n'est chargé.
- Réseau : U-Net Version C non entraîné, graine 42, initialisation au hasard.
- Aucun pas d'optimiseur, aucun `--entrainement-complet`.
- Tirages `t` et `epsilon` figés pour tous les candidats : graine 42.

## Grille

Candidats : `0.01`, `0.05`, `0.1`, `0.2`.

Justification de la grille, à partir des ordres de grandeur déjà connus sur un
lot train (réseau non entraîné, tests CPU du 14 décembre 2026) :

- `L_diff ≈ 1.59`
- `L_contour ≈ 20.58`

Pour que `lambda * L_contour` soit une fraction de `L_diff`, comparable à
`L_diff`, ou plus grand que `L_diff` :

| lambda | lambda * 20.58 | rapport indicatif à 1.59 |
|---|---|---|
| 0.01 | 0.21 | ~0.13, terme faible |
| 0.05 | 1.03 | ~0.65, terme secondaire |
| 0.1 | 2.06 | ~1.29, terme au moins aussi grand que L_diff |
| 0.2 | 4.12 | ~2.59, terme dominant |

Ces rapports train ne choisissent pas lambda. Ils justifient seulement d'explorer
ces quatre valeurs. Le choix utilisera les pertes mesurées sur validation.

## Journal prévu

Pour le même lot validation, avec `t` et `epsilon` figés :

- `L_diff`, `L_contour`, `L = L_diff + lambda * L_contour` pour chaque candidat
- gradients finis après un backward de `L`
- si le temps CPU le permet : RMSE et PSNR d'une reconstruction DDIM 50 pas
  sur un petit nombre fixe de patches validation

Les métriques DDIM d'un réseau non entraîné ne dépendent pas de lambda. Elles
servent de contrôle d'échelle, pas de classement.

## Règle de choix, appliquée mécaniquement après les mesures

Noter `r(lambda) = (lambda * L_contour) / L_diff` sur le lot validation figé.

1. Éliminer un candidat si un gradient n'est pas fini.
2. Un candidat est admissible si `0.10 <= r(lambda) <= 1.00`.
   En dessous de 0.10, le terme de contours est trop faible pour contraindre
   l'apprentissage. Au-dessus de 1.00, il dépasse la perte de bruit alors que
   le réseau n'est pas encore entraîné.
3. Parmi les candidats admissibles, retenir celui qui minimise `|r(lambda) - 0.50|`.
   En cas d'égalité à `1e-12`, retenir le plus petit lambda.
4. Si aucun candidat n'est admissible, ne pas changer `lambda_contours` dans le
   YAML et déclarer le point BLOQUÉ.
5. Ne jamais consulter le test pour départager.

Ce critère privilégie un terme de contours présent, mais secondaire par rapport
à la MSE de bruit, sur un réseau encore non entraîné.
