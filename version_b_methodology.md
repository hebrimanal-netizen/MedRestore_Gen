# Version B — diffusion résiduelle conditionnelle

Document de méthode. Aucun entraînement Version B n'a été lancé. Aucun gain de qualité n'est annoncé. Les chiffres cités ici sont ceux des tests CPU du 14 décembre 2026, pas des métriques d'un modèle entraîné.

## Différence entre Version A et Version B

Version A est un DDPM conditionnel qui diffuse la coupe CLEAN. L'état bruité est `x_t`. Le réseau prédit le bruit `epsilon_theta(x_t, y, t)`. La restauration est l'image elle-même, reconstruite à partir de ce bruit.

Version B diffuse le résidu. Les grandeurs sont distinctes :

- `x` : coupe CLEAN ;
- `y` : coupe dégradée DOSE25 ou DOSE10 ;
- `r0 = x - y` : résidu observé, cible résiduelle, **pas** la cible de la perte DDPM ;
- `epsilon` : bruit gaussien standard, **cible** de la perte DDPM ;
- `r_t` : résidu bruité au pas `t` ;
- `epsilon_theta(r_t, y, t)` : sortie du réseau ;
- `r_hat_0` : résidu reconstruit à partir du bruit prédit ;
- `x_hat = y + r_hat_0` : coupe restaurée.

Le réseau de Version B ne prédit pas `r0`. Il prédit `epsilon`. Confondre `epsilon` et `r0` dans le code ou dans l'interprétation de la perte serait une erreur de formulation.

## Équations réellement codées

Résidu observé, calculé à la volée, sans fichier de résidu stocké :

```text
r0 = x - y
```

Calendrier identique à Version A, pour une comparaison équitable. Lecture des configurations Version A : `pas_diffusion = 1000`, calendrier linéaire, `beta` de `1e-4` à `0.02`. Mesures du calendrier Version B, identiques à celles déjà publiées pour Version A :

- `T = 1000`
- `beta_0 = 9.999999747378752e-05`
- `beta_dernier = 0.019999999552965164`
- `alpha_bar_0 = 0.9998999834060669`
- `alpha_bar_dernier = 4.0358307160204276e-05`

avec `alpha_t = 1 - beta_t` et `alpha_bar_t` le produit cumulé des `alpha`.

Processus direct sur le résidu :

```text
r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon
```

Le U-Net reçoit `r_t` et `y`. Il ne reçoit pas `x`.

```text
epsilon_pred = epsilon_theta(r_t, y, t)
```

Perte d'apprentissage, écart quadratique moyen entre le bruit tiré et le bruit prédit :

```text
L = MSE(epsilon_theta(r_t, y, t), epsilon)
```

Cette perte n'est pas `MSE(r_hat, r0)`. Un contrôle CPU a mesuré une perte de `1.5852149724960327` sur un lot de 4. La MSE entre la prédiction et `r0`, calculée seulement comme témoin, valait `0.6163443326950073`. Les deux nombres diffèrent : la cible entraînée est bien `epsilon`.

Reconstruction du résidu à partir du bruit prédit, uniquement pendant l'échantillonnage :

```text
r_hat_0 = (r_t - sqrt(1 - alpha_bar_t) * epsilon_theta) / sqrt(alpha_bar_t)
```

Si `clip_r0` est vrai, `r_hat_0` est ramené dans `[-borne_r0, borne_r0]` avec `borne_r0 = 1`. Cette borne ne s'applique pas à la perte. Elle n'est pas un clip dans `[0, 1]`, parce que le résidu est signé.

Reconstruction de l'image :

```text
x_hat = y + r_hat_0
```

Un contrôle identité `y + r0` a donné une erreur maximale de `5.960464477539063e-08` sur le lot CPU de 4. Pendant l'échantillonnage, `x_hat` est ensuite ramené dans `[0, 1]` pour rester dans l'échelle des images stockées.

Le processus inverse DDPM suit la même moyenne postérieure que Version A, appliquée à `r` au lieu de `x`. DDIM est disponible pour des figures plus rapides. Il ne remplace pas le DDPM de référence.

## Conditionnement

Le conditionnement est explicite. L'entrée du U-Net est la concaténation de deux canaux : `concat(r_t, y)`. `y` n'est pas ajouté seulement à la sortie. Le pas `t` entre par un embedding sinusoïdal de dimension 128, projeté et ajouté dans chaque bloc résiduel.

Canaux, résolution, normalisation :

- images stockées en `float32`, coupes `256 x 256`, échelle Version A `[0, 1]` (`espace: image`) ;
- Version A entraîne un patch `128 x 128` extrait du centre, ou d'une fenêtre aléatoire en train, sans redimensionnement ;
- le brief mentionne `128 x 128`. Version A utilise déjà `128`. Version B reprend `128`. Aucun écart de taille avec Version A. L'écart éventuel serait seulement vis-à-vis d'un brief qui aurait exigé une autre taille : ce n'est pas le cas ici, et Version A n'a pas été modifiée ;
- `y` reste dans l'échelle stockée ;
- `r0 = x - y` n'est pas recentré par `2r - 1` : il est déjà signé.

Sur l'échantillon CPU C002, train, indice 0, DOSE25, patch central `128 x 128` :

| Tenseur | Forme | min | max | moyenne |
|---|---|---:|---:|---:|
| CLEAN `x` | `(1, 128, 128)` | 0.013523437082767487 | 0.9987578392028809 | 0.4949980080127716 |
| DOSE25 `y` | `(1, 128, 128)` | 0.0 | 1.0 | 0.49897658824920654 |
| résidu `r0` | `(1, 128, 128)` | -0.539994478225708 | 0.5300650596618652 | -0.003978578373789787 |

Lot de 4, résidu : forme `(4, 1, 128, 128)`, min `-0.6959609389305115`, max `0.7251095175743103`, moyenne `-0.005214418284595013`. Le volume n'a pas été chargé en mémoire : une coupe est lue seule.

## Architecture et paramètres

U-Net conditionnel, même capacité que Version A pour que la comparaison ne change pas le nombre de paramètres :

- 4 niveaux, canaux de base 32, multiplicateurs `(1, 2, 4, 4)` donc 32, 64, 128, 128 ;
- 2 blocs résiduels par niveau, GroupNorm et SiLU ;
- descente par convolution de pas 2, montée par interpolation au plus proche puis convolution, concaténation des sauts ;
- auto-attention au goulot ;
- entrée `Conv2d(2, 32)` ;
- sortie un canal : `epsilon`, pas `r0` ;
- initialisation Kaiming / Xavier, aucun poids de Version A chargé.

Nombre de paramètres mesuré : **5 908 321**. C'est le même compte que Version A, parce que l'architecture interne est la même. Seules les grandeurs d'entrée et la cible changent : `r_t` au lieu de `x_t`.

## Données, partitions, sélection

Les volumes CLEAN, DOSE25 et DOSE10 sont réutilisés sans modification. L'index reconstruit en lecture seule contient 17 411 coupes. C158 est absent du bilan retenu : train effectif 68 patients, validation 15, test 15. `train.txt` contient encore C158 ; l'index de Version B, comme celui de Version A, refuse C158. Le test n'est pas lu pour l'entraînement ni pour la sélection.

Graine 42. Lot 4. Résidu calculé à la volée. Meilleur checkpoint uniquement sur la perte de validation de prédiction d'`epsilon`. Le test n'entre pas dans ce choix.

## Similitudes conservées avec Version A

- même dataset, mêmes splits, même exclusion de C158 ;
- même patch 128, même source 256, même alternance DOSE25 / DOSE10 ;
- même calendrier DDPM `T = 1000` linéaire ;
- même famille U-Net, mêmes hyperparamètres scientifiques : AdamW `1e-4`, weight decay `0.01`, gradient tronqué à 1, 20 époques maximum, patience 8 ;
- validation à chaque époque ;
- `dernier.pt` et `meilleur.pt` ;
- historique CSV ;
- reprise possible, états RNG CPU et, si CUDA est présent, GPU ;
- précision mixte seulement si CUDA est compatible.

## Protocole d'entraînement prévu, non exécuté

`src/partie_c/version_b/train.py` n'entraîne que si `--entrainement-complet` est fourni. Cette option n'a pas été utilisée. Les tests CPU n'ont fait qu'un forward, une perte, un backward et une restauration de checkpoint temporaire.

Commande Colab prévue, une fois le code Version B et le paquet train+validation en place :

```text
python -u -m src.partie_c.version_b.train --config configs/version_b.yaml --entrainement-complet
```

Reprise :

```text
python -u -m src.partie_c.version_b.train --config configs/version_b.yaml --entrainement-complet --reprise
```

Le notebook `notebooks/MedRestore_Version_B_Colab.ipynb` est prêt. Il n'a pas été lancé sur GPU.

## Limites

- Aucun entraînement Version B. Aucune courbe d'époque. Aucun `meilleur.pt` d'entraînement.
- Aucune comparaison de PSNR, SSIM ou RMSE entre A et B. Aucun gain n'est revendiqué.
- Les tests CPU portent sur un petit lot, pas sur tout le dataset.
- L'AMP n'a pas été observé : ce poste n'a pas de GPU CUDA. Le code le désactive alors, au lieu de simuler un GPU.
- Le paquet Kaggle existant contient le code Version A et les volumes train+validation. Le code Version B doit être déposé à part, prévu sous `/content/drive/MyDrive/MedRestore_Gen/code_version_b`.
- L'évaluation finale du test n'est pas ouverte dans le notebook tant que `CONFIRMER_EVALUATION_TEST` reste faux. Un module d'évaluation test distinct n'a pas été ajouté dans cette préparation.
- Version A est en cours sur Colab. Ses fichiers, configs, notebooks, checkpoints et données n'ont pas été modifiés.
- `clip_r0` dans `[-1, 1]` est une borne d'échantillonnage. Sur le lot CPU mesuré, le résidu observé restait dans cet intervalle. Cela ne décrit pas toutes les coupes.
- Trois pas, ou un seul backward, ne produisent pas une restauration. La perte mesurée décrit un réseau non entraîné.
