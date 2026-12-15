# Audit scientifique — simulation CT, avant génération du dataset

Date de lecture : 2 décembre 2026.  
Périmètre de cet audit : une coupe déjà simulée. Aucune métrique n'a été recalculée. Les chiffres d'image cités sont ceux de `metriques.csv` et de `parametres.json`.

## 1. Objet et périmètre

Cet audit vérifie, avant toute génération de cohorte, que le prototype de bruit est cohérent avec le code qui l'a produit.

Le prototype concerne une seule coupe :

- patient C219, partition train (champ `partition` de `C219.meta.json`, et ligne d'index) ;
- `index_dans_npy` = 172 ;
- volume `C219.npy`, forme enregistrée (344, 256, 256), `float32`, valeurs dans [0, 1] ;
- une simulation numérique d'atténuation, de transformée de Radon, de bruit de Poisson et de rétroprojection filtrée.

Ce n'est pas une acquisition clinique low-dose. Aucun scanner n'a été rejoué, aucun photon n'a été compté sur un détecteur, et `N0` n'est pas une dose en mGy. Le notebook de la Partie B le dit dans les mêmes termes : simulation numérique, fluence non calibrée.

La généralisation aux 32 073 coupes n'est pas lancée par cet audit. Elle reste conditionnée à la validation explicite de l'utilisateur.

## 2. Fichiers examinés, et ce qui n'a pas été modifié

Lectures seules. Aucun de ces fichiers n'a été réécrit.

| Rôle | Chemin absolu |
| --- | --- |
| Formules exécutées | `F:\MedRestore_Gen\medrestore\simuler_bruit.py` |
| Config déjà écrite par le prototype | `F:\MedRestore_Gen\config\bruit.json` |
| Paramètres du run | `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172\parametres.json` |
| Métriques | `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172\metriques.csv` |
| Rapport du prototype | `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172\rapport.md` |
| Reprise, état d'avant la simulation | `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172\audit_reprise.json` |
| Sonde géométrique | `F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172\probe_c219_172.json` |
| Notebook d'affichage | `F:\MedRestore_Gen\notebooks\Partie_B_Simulation_CT.ipynb` |
| Chaîne HU et espacement, Partie A | `F:\MedRestore_Gen\medrestore\donnees_partition.py` (formules d'index, pas les volumes) |
| Méta C219, en-tête et ligne 172 seulement | `F:\MedRestore_Gen\data\processed\C219.meta.json` |
| Présence du second schéma, une ligne | `F:\MedRestore_Gen\data\processed\C009.meta.json` |

Les PNG du prototype n'ont pas été rouverts. Les 99 volumes `.npy` n'ont pas été ouverts. Radon, Poisson, FBP et les métriques n'ont pas été relancés. `config\bruit.json` n'a pas été modifié. Les splits, la Partie A, les DICOM et ce script n'ont pas été modifiés.

Le notebook a été lu par ses cellules source (texte et code court). Les images embarquées, qui portent le fichier à environ 2,5 Mo, n'ont pas été décodées. Ses cellules de code importent `pathlib`, `csv` et l'affichage IPython. Elles montrent les PNG déjà écrits et relisent `metriques.csv`. Le docstring de la cellule des métriques est : « Lit metriques.csv déjà écrit. Ne recalcule ni PSNR, ni SSIM, ni RMSE. »

Écart de forme, pas de chiffre : le notebook répète les angles, `circle=false`, Poisson, les deux doses, la graine et la FBP rampe, et il recopie le CSV. Il ne réécrit pas la chaîne HU → μ. Cette chaîne est dans `simuler_bruit.py`. Les nombres qu'il affiche sont ceux du CSV.

Les deux schémas de méta de la Partie A sont ceux du code de `donnees_partition.py` : écriture `{"stats", "lignes"}`, lecture de `stats`+`lignes` ou, sinon, de `lignes_index`. Une recherche textuelle, sans ouvrir les volumes, trouve 75 fichiers `*.meta.json` qui contiennent `lignes_index` et 24 autres qui contiennent `stats` sans cette clé. C219 est dans le premier groupe. C009, seul fichier du second groupe dont la première ligne a été lue, commence par `{"stats":` (`partition` test, forme enregistrée [281, 256, 256]). Total 99, égal au décompte de volumes déjà noté dans `audit_reprise.json`. `simuler_bruit.py` ne lit que `meta["lignes_index"]`. Sur C219 c'est le bon schéma. Sur un patient du second schéma, ce lecteur lèverait une erreur de clé. C'est un point de blocage pour une cohorte, pas un défaut du prototype d'une coupe.

## 3. Audit des formules, de HU à l'atténuation

### Ce que la Partie A a déjà fixé dans le `.npy`

Le module `donnees_partition.py` documente la recette `v1-hu-fenetre-1000-1000-norm-256` :

```text
HU_fenêtré = min(max(HU, -1000), 1000)
x = (HU_fenêtré + 1000) / 2000
```

L'eau (0 HU) donne x = 0,5. La borne −1000 HU donne x = 0. La borne +1000 HU donne x = 1. Le fenêtrage a lieu avant le redimensionnement bilinéaire vers 256×256, puis un clip flottant ramène l'image dans [0, 1].

Inverser x ne rend que le HU de cette fenêtre, sur la grille 256 :

```text
HU_fenêtré = x * 2000 - 1000
```

Les HU natifs hors fenêtre sont perdus. Pour la coupe 172, la ligne d'index de C219 enregistre `hu_min` = −1024 et `hu_max` = 1372. L'air DICOM à −1024 est donc indistinguishable de −1000, et l'os à 1372 est indistinguishable de +1000, avant même le passage à 256. Sur tout le volume C219, la méta enregistre `fraction_sous_fenetre` = 0,10673726991165516 et `fraction_sur_fenetre` = 0,0010625151700751727. Ce sont des bilans de série déjà écrits, pas un recomptage de cet audit. Le redimensionnement mélange ensuite les pixels saturés avec leurs voisins : sur la coupe stockée, `parametres.json` donne x de 0 à 0,9886327981948853 (moyenne 0,23292488917007836). Le plafond x = 1 n'est pas atteint après resize, alors que le HU natif de la coupe dépassait 1000.

### Formules exactes du prototype

`vers_integrale` dans `simuler_bruit.py` :

```text
HU = x * 2000 - 1000
mu_rel = max(HU / 1000 + 1, 0)
f = mu_rel * mu_eau * pas_cm
```

avec `MU_EAU = 0.20`. Le commentaire du code dit que 0,20 cm⁻¹ est une valeur ronde imposée, pas une calibration, et qu'elle n'est pas estimée sur la coupe. L'hypothèse « environ 60 keV » vient du cadrage de session. Le code ne contient ni énergie, ni spectre, ni mesure de μ.

Lecture de l'échelle, pour x déjà dans [0, 1] :

| Tissu dans la fenêtre | HU fenêtré | x | mu_rel |
| --- | --- | --- | --- |
| Air au plancher | −1000 | 0 | 0 |
| Eau | 0 | 0,5 | 1 |
| Os au plafond | +1000 | 1 | 2 |

Pour x dans [0, 1], `HU/1000 + 1` vaut `2x` et reste positif. Le `max(..., 0)` ne change donc pas l'aller. Il agit au retour, quand la FBP produit une intégrale négative.

Le retour, `integrale_vers_image`, divise par le même facteur puis réapplique la fenêtre :

```text
facteur = mu_eau * pas_cm
mu_rel = max(intégrale / facteur, 0)
HU = mu_rel * 1000 - 1000
HU_fenêtré = clip(HU, -1000, 1000)
x = clip((HU_fenêtré + 1000) / 2000, 0, 1)
```

Conséquence de ces formules, sans nouveau calcul d'image : `mu_eau` et `pas_cm` se simplifient dans l'aller-retour sans bruit, tant que la FBP reste linéaire et qu'aucun clip ne s'active. Ils ne se simplifient pas dans le bruit. Le sinogramme `p` est proportionnel à `mu_eau * pas_cm`, et `lambda = N0 * exp(-p)` en dépend. Changer 0,20 cm⁻¹ changerait le bruit de Poisson et laisserait, hors clips, la reconstruction sans bruit presque inchangée. C'est pourquoi 0,20 est un paramètre de dose simulée, pas un détail d'affichage.

### Espacement : le code ne prend pas le PixelSpacing brut

Le résumé de session disait `pas_cm = PixelSpacing_mm / 10`, avec 1,40625 mm sur les deux axes. Le code et la méta précisent autrement, et ils priment.

Pour l'index 172, la ligne `lignes_index` enregistre :

- origine 512 × 512 ;
- `espacement_ligne_mm` = `espacement_colonne_mm` = 0,703125 (PixelSpacing DICOM, mm) ;
- `espacement_ligne_apres_mm` = `espacement_colonne_apres_mm` = 1,40625 ;
- épaisseur de coupe 1,5 mm, non utilisée par la simulation 2D.

La Partie A calcule l'espacement après resize par

```text
espacement_apres_mm = PixelSpacing_mm * taille_native / 256
```

Ici 0,703125 × 512 / 256 = 1,40625 mm. Le prototype vérifie que la méta et `index_coupes.csv` concordent à 0,0001 mm, refuse si les deux axes diffèrent de plus de 0,0001 mm, puis pose

```text
pas_cm = espacement_ligne_apres_mm / 10 = 0,140625 cm
```

Le pixel simulé est donc celui de la grille 256, pas le pixel DICOM de 0,703125 mm. Utiliser le PixelSpacing natif tel quel réduirait l'intégrale de moitié et changerait le bruit, tout en laissant l'aller-retour sans bruit à peu près invariant, pour la raison d'échelle ci-dessus. Le choix du code est le bon pour cette grille. Le produit `mu_eau * pas_cm` vaut 0,20 × 0,140625 = 0,028125 : c'est le poids d'un pixel d'eau dans l'intégrale, en lecture des deux constantes, pas une métrique d'image.

L'épaisseur 1,5 mm n'entre pas dans `f`. Le modèle est une coupe 2D.

## 4. Audit Poisson et doses

Formules de `simuler_dose` :

```text
lambda = N0 * exp(-p)
counts = rng.poisson(lambda)
p_bruité = -log(max(counts, 1) / N0)
```

Le logarithme est népérien. Les zéros sont comptés avant le plancher. Le plancher remplace un compte nul par 1, donc plafonne la projection à `log(N0)`. Un rayon très atténué qui tombe à zéro est alors reconstruit comme s'il avait encore un photon : son atténuation est sous-estimée.

`N0` de référence = 27000, statut écrit `initial_non_valide`. Les doses sont une division entière :

```text
N0 = 27000 * dose_code // 100
```

Le code contrôle `n0 != N0_REFERENCE * dose_code // 100` et s'arrête si la paire ne tombe pas juste. Les deux paires écrites sont exactes : dose 25 % → N0 = 6750 (`dose_code` 25) ; dose 10 % → N0 = 2700 (`dose_code` 10). Ce sont deux intensités du même modèle, pas deux protocoles scanner.

Graine, littérale dans le prototype :

```text
np.random.default_rng(np.random.SeedSequence([42, 219, 172, dose_code]))
```

`219` est la constante `ENTROPIE_PATIENT`, pas une lecture du texte « C219 ». L'index et le code de dose entrent dans la graine, donc les deux doses sont reproductibles et indépendantes. Numpy enregistré : 2.4.6. scikit-image : 0.26.0. Matplotlib, présent dans `parametres.json` pour les figures : 3.11.2.

Chiffres recopiés de `metriques.csv` (format `.12g` du script) :

| | Dose 25 %, N0 = 6750 | Dose 10 %, N0 = 2700 |
| --- | --- | --- |
| Comptes nuls avant plancher | 1 / 130680 | 18 / 130680 |
| `pct_counts_egal_0` | 0.000765228037955 | 0.0137741046832 |
| lambda min, max | 4.42038219189 , 6750 | 1.76815287675 , 2700 |
| lambda moyenne, médiane | 2241.14895952 , 495.885633144 | 896.459583809 , 198.354253258 |
| Sinogramme bruité min, max | −0.046317975024 , 8.81729778387 | −0.0766180467922 , 7.90100705199 |

Le total 130680 est le produit de la forme de sinogramme enregistrée dans `parametres.json`, [363, 360]. Le maximum de lambda égale N0 : le sinogramme sans bruit atteint 0 (CSV : minimum 0, maximum 7.33107162276), donc certains rayons voient l'intensité incidente entière. Le minimum de lambda, 4,42 puis 1,77, correspond au rayon le plus atténué de cette coupe. Il reste supérieur à 1.

Le régime `lambda ≪ 1` n'est donc pas celui de cette coupe. Un tirage de Poisson peut quand même valoir 0 : c'est arrivé 1 fois à 25 % et 18 fois à 10 %. Le plancher a joué, sur une fraction très petite des rayons. Si une autre coupe avait des trajets os ou métal assez longs pour faire descendre lambda bien en dessous de 1, la plupart de ces rayons seraient remplacés par 1 et leur projection serait bloquée à `log(N0)`, systématiquement trop faible. Ce biais de plancher reste une hypothèse à contrôler sur des coupes extrêmes. Il n'est pas le régime mesuré ici.

Un second biais, plus doux, existe même sans zéro : la fonction −log est convexe, donc l'espérance de −log(counts/N0) dépasse l'atténuation vraie. Il devient faible quand lambda est grand. Ici la médiane de lambda vaut environ 496 à 25 % et 198 à 10 %, et la moyenne est encore plus haute (le champ contient beaucoup d'air). Ce biais d'espérance n'a pas été estimé numériquement dans cet audit.

Le sinogramme bruité devient légèrement négatif (minimums ci-dessus) parce qu'un tirage peut dépasser N0. Ce n'est pas le plancher : le plancher ne produit que des projections égales à `log(N0)`, largement positives.

Ce que ce modèle ne simule pas :

- filtre papillon (bow-tie) et modulation de dose ;
- rayonnement diffusé ;
- bruit électronique, ou tout bruit gaussien ajouté aux comptes ;
- détecteur réel : intégration en énergie, flou, efficacité, heel effect ;
- durcissement de faisceau et spectre polychromatique (un seul μ_eau) ;
- géométrie éventail ou cône : `skimage.transform.radon` est un faisceau parallèle ;
- épaisseur de coupe, volume partiel selon z, mouvement ;
- conversion de N0 en mGy ou en CTDIvol.

## 5. Audit Radon, FBP, angles, pas et `circle=false`

Appel réel :

```text
theta = linspace(0, 180, 360, endpoint=False)   # degrés, 0 puis … puis 179,5
radon(f, theta=theta, circle=False, preserve_range=True)
iradon(p, theta=theta, output_size=256, filter_name="ramp",
       interpolation="linear", circle=False, preserve_range=True)
```

Le script vérifie que le dernier angle vaut 179,5. `parametres.json` confirme `theta_min` = 0, `theta_max` = 179,5, 360 angles. Aucun avertissement numpy ou scikit-image n'a été enregistré.

`circle=false` est une décision mesurée, pas un oubli. Le code n'accepte `circle=true` que si les quatre coins 8×8 ont un maximum de x ≤ 0,05 (soit −900 HU, encore dans l'air de la fenêtre) et si la fraction des pixels hors du disque inscrit au-dessus de 0,05 est ≤ 0,01. Sinon scikit-image traiterait l'extérieur comme nul et un masque effacerait de l'anatomie.

Sur cette coupe (`parametres.json`, mêmes coins que `probe_c219_172.json` et que `config\bruit.json`) :

| Coin 8×8 | max de x |
| --- | --- |
| haut gauche | 0,022437499836087227 |
| haut droit | 0,02107812464237213 |
| bas gauche | 0,6124609708786011 |
| bas droit | 0,6140937209129333 |

14105 pixels sont hors du disque inscrit. Parmi eux, la fraction au-dessus de 0,05 est 0,2604750088621056 (26,05 %). Le maximum hors disque est 0,6462968587875366. Les coins du bas portent du signal (table ou bord du corps). `circle` vaut false, et `masque_circulaire_applique` vaut false. Le notebook dit « 14105 pixels dépassent le fond » : le code compte 14105 pixels géométriquement hors du disque, puis 26,05 % de ceux-là au-dessus du seuil. Le chiffre 14105 et la fraction 0,260 sont les mêmes ; la formulation du notebook est plus lâche que le code.

Le filtre est la rampe seule, sans fenêtre de Hann, de Hamming ou de Shepp-Logan. La rampe laisse passer les hautes fréquences. Le bruit de Poisson n'est donc pas adouci avant la rétroprojection. L'interpolation est linéaire. La sortie est 256×256, la taille de x.

Les figures déjà écrites n'ont pas été réinterprétées pixel à pixel. Leurs titres, le rapport du prototype et les métriques décrivent déjà le comportement :

- la FBP sans bruit reste proche de x sans lui être identique (section 6 : PSNR 35,5557634322 dB, SSIM 0,963883226953, corrélation 0,997460570066) ;
- le bruit visible et l'erreur croissent de la dose 25 % à la dose 10 % ;
- `figure_ecarts.png` est l'écart x reconstruit − x original, échelle commune ;
- `figure_coins_cercle.png` montre les coins et le cercle inscrit, avec du signal dans les coins du bas.

Le CSV précise un artefact de clip, déjà chiffré. Fraction de pixels dont l'intégrale reconstruite est négative avant le plancher à zéro : 0.00189208984375 sans bruit, 0.116714477539 à 25 %, 0.162033081055 à 10 %. Fraction dont le HU dépasse 1000 avant la fenêtre : 0 sans bruit, 0.000244140625 à 25 %, 0.000564575195312 à 10 %. Le clip des lobes négatifs devient fréquent dès que le bruit augmente. Le biais moyen enregistré passe de −0.000145221191104 sans bruit à +0.00319508997294 à 25 % et +0.00796342845439 à 10 %.

## 6. Métriques du prototype

Recopiées de `metriques.csv`. Non recalculées. Espace [0, 1], `data_range` = 1. RMSE = racine de la moyenne de (x reconstruit − x)². `rmse_hu` = RMSE × 2000, c'est-à-dire le même écart exprimé sur la largeur de la fenêtre, pas un HU natif restauré.

| Cas | N0 | PSNR (dB) | SSIM | RMSE | RMSE fenêtre (HU) |
| --- | --- | --- | --- | --- | --- |
| sans_bruit |  | 35.5557634322 | 0.963883226953 | 0.0166806061555 | 33.361212311 |
| dose_25 | 6750 | 25.305788438 | 0.547476670011 | 0.054288842 | 108.577684 |
| dose_10 | 2700 | 21.7677981762 | 0.398298111381 | 0.0815849574168 | 163.169914834 |

Le notebook recopie ces trois PSNR, ces trois SSIM, ces trois RMSE, les RMSE fenêtre 33.361212311, 108.577684 et 163.169914834, et les comptes nuls 1/130680 et 18/130680. Ils coïncident avec le CSV.

Lecture, sans nouvelle métrique. L'erreur sans bruit est celle de la chaîne discrète Radon / rampe / clips : environ 33 HU de RMSE fenêtre, corrélation 0,997, écart absolu moyen 0,00987195224315. À 25 % le RMSE passe à 0,054288842 (environ 109 HU de fenêtre) et le PSNR descend d'un peu plus de 10 dB. À 10 % le RMSE passe à 0,0815849574168 (environ 163 HU de fenêtre) et le PSNR descend encore d'environ 3,5 dB. Le SSIM passe de 0,964 à 0,547 puis à 0,398. L'erreur ajoutée par la dose dépasse l'erreur d'aller-retour. Sur cette coupe, le bruit de dose domine l'erreur de reconstruction. C'est le comportement attendu d'une simulation basse intensité à filtre rampe. Ce n'est pas une performance clinique.

Le script avait des garde-fous avant d'ajouter le bruit (corrélation ≥ 0,70, écart absolu moyen ≤ 0,35, image non constante, peu de HU hors [−1500, 3000]). Le CSV montre que l'aller-retour sans bruit les satisfait : la simulation des deux doses a bien eu lieu. Le rapport du prototype le dit aussi : ces seuils ne sont pas des seuils cliniques.

## 7. Paramètres justifiés pour ce prototype, et paramètres encore à valider

| Paramètre | Statut pour cette coupe | Commentaire |
| --- | --- | --- |
| Fenêtre [−1000, 1000] puis x = (HU + 1000) / 2000 | Justifié pour le prototype | C'est la recette Partie A déjà figée. L'inverse ne rend que le HU fenêtré de la grille 256. |
| mu_rel = max(HU/1000 + 1, 0), air 0, eau 1, os plafond 2 | Justifié comme échelle relative | Cohérent avec la fenêtre. L'os au-dessus de 1000 HU est saturé à 2. |
| pas_cm = espacement_après / 10 = 0,140625 cm, axes égaux | Justifié pour C219 index 172 | PixelSpacing natif 0,703125 mm sur 512, doublé par le resize. Les deux axes sont égaux. |
| 360 angles, 0° inclus, 180° exclu, pas 0,5° | Justifié pour le prototype | Demi-tour parallèle, sans doubler l'angle 0 et 180. |
| circle = false, pas de masque | Justifié pour cette coupe | Coins bas jusqu'à 0,614 ; 26,05 % de l'extérieur au-dessus de 0,05. |
| FBP rampe, sortie 256, interpolation linéaire, preserve_range | Justifié comme opérateur de référence | L'aller-retour à 35,6 dB montre que l'opérateur discret est utilisable. La rampe n'atténue pas le bruit. |
| Plancher des comptes à 1, zéros comptés avant | Justifié comme garde numérique | 1 et 18 zéros ici. Le biais si lambda ≪ 1 n'est pas le cas de cette coupe. |
| Métriques sur [0, 1], rmse_hu = RMSE × 2000 | Justifié | Même définition dans le code, le CSV, le rapport du prototype et le notebook. |
| Graine [42, 219, 172, dose_code], numpy 2.4.6 | Justifiée pour reproduire ce run | 219 est une constante du script. |
| N0 = 27000, doses 25 % et 10 % | À valider avant la cohorte | Réglage expérimental, `n0_statut` = initial non validé. Pas une dose clinique. À geler tel quel si l'on veut un dataset comparable à ce prototype, pas à « corriger » sans décision. |
| mu_eau = 0,20 cm⁻¹ | À valider avant la cohorte | Hypothèse ronde, non mesurée. Elle règle le niveau de bruit, pas l'image sans bruit. |
| Une seule coupe, C219 index 172, train | À valider avant la cohorte | Preuve de chaîne. Pas un échantillon de la cohorte. |
| Isotropie du pas après resize | À contrôler patient par patient | Le script s'arrête si les deux axes diffèrent de plus de 0,0001 mm. Ce cas n'a été lu que pour C219 index 172. |
| Deux schémas de méta | À traiter dans le lecteur avant cohorte | 75 × `lignes_index`, 24 × `{stats, lignes}`. Le prototype ne lit que le premier. |
| Graine patient | À figer avant cohorte | Décider comment l'entier patient est obtenu, et ne plus le laisser en constante 219 seule. |
| Doses 25 et 10 seulement | À confirmer | Ce sont les deux doses du prototype. En ajouter d'autres serait un autre protocole. |
| Split train / validation / test | À ne pas recalculer | C219 est train. Un reshuffle changerait le sens du dataset. |

## 8. Configuration proposée

**Proposition, pas appliquée.** Ce bloc n'a pas été écrit dans `F:\MedRestore_Gen\config\bruit.json`. Le fichier existant, limité à la coupe C219 index 172, est laissé tel quel. Il porte déjà `une_seule_coupe: true` et `n0_statut: "initial_non_valide"`.

Les paramètres du prototype sont cohérents entre le code, la config, le CSV, le rapport de coupe et le notebook. Recommandation : les geler pour une génération future, au lieu de les retoucher au moment de passer à la cohorte. Geler signifie reprendre les mêmes formules et les mêmes constantes, pas lancer la génération.

```text
statut: proposition, pas appliquée
porte: une génération ultérieure, seulement après validation explicite

fenetre_hu: [-1000, 1000]
normalisation: x = (HU_fenetre + 1000) / 2000
mu_rel: max(HU/1000 + 1, 0)
mu_eau_cm_inv: 0.20
mu_eau_statut: hypothese_ronde_non_mesuree
pas: espacement_apres_mm / 10, un seul pas, et arrêt si |axe_ligne - axe_colonne| > 1e-4 mm
theta: linspace(0, 180, 360, endpoint=false), degrés
radon: preserve_range true
circle: false si le test des coins 8×8 (seuil x = 0,05) ou de l'extérieur (fraction 0,01) échoue
         pour C219 index 172 le résultat gelé est circle false, sans masque
iradon: filter_name ramp, output_size 256, interpolation linear, preserve_range true, même circle
N0_reference: 27000
n0_statut: initial_non_valide
doses: 25 -> 6750 (dose_code 25), 10 -> 2700 (dose_code 10), division entière
plancher: p = -log(max(counts, 1) / N0), zéros comptés avant
graine: SeedSequence([42, entier_patient, index_dans_npy, dose_code])
        le prototype utilise l'entier 219
metriques: data_range 1 sur [0, 1], rmse_hu = rmse * 2000
schemas_meta: lire lignes_index et {stats, lignes}, comme donnees_partition.py
splits: ceux de la Partie A, sans reshuffle
caches et dossiers temporaires: sur F:\MedRestore_Gen, jamais sur C:
```

Contrôles minimaux avant d'étendre au-delà de cette coupe, à faire dans un run dédié et encore sans écrire le dataset complet :

1. Pour chaque patient, lire les deux espacements après resize, refuser ou traiter à part tout couple anisotrope, et calculer `pas_cm` depuis l'espacement après 256, pas depuis le PixelSpacing natif seul.
2. Lire les deux schémas de méta. Ne pas supposer `lignes_index` partout.
3. Sur quelques coupes extrêmes seulement (beaucoup d'air, beaucoup d'os), compter les zéros de Poisson et le minimum de lambda aux deux doses, avec la graine figée. Si lambda descend bien sous 1 de façon massive, revenir à la validation avant de continuer.
4. Ne pas reshuffle `train.txt`, `validation.txt`, `test.txt`.
5. Garder les caches sur F:. C: n'a plus de place pour un journal ou un temporaire (section 9).
6. Vérifier qu'un aller-retour sans bruit sur ces coupes de contrôle reste du même ordre que les 35,6 dB de ce prototype avant d'engager les 32 073 coupes.

## 9. Espace disque

Mesure de cette session, une commande `Get-PSDrive`, code de sortie 0. Aucune seconde tentative.

| Lecteur | Octets libres maintenant | Octets utilisés |
| --- | --- | --- |
| C: | 0 | 247 857 147 904 |
| F: | 52 141 248 512 | 203 246 432 256 |

F: libre = 52,141 Go (10⁹ octets) = 48,560 Gio (2³⁰ octets). Le rapport du prototype indiquait 52 154 544 128 octets libres sur F: après écriture des figures, soit 52,155 Go. L'écart jusqu'à la mesure d'aujourd'hui est de 13 295 616 octets.

C: est à 0 octet libre au moment de cette mesure. C'est plus serré que la fourchette déjà vue pendant la session (de l'ordre de 9 Mo dans `chemins_session_avant`, environ 248 Mo juste après le prototype, et des épisodes ENOSPC vers 24–260 Mo). La cause déjà établie reste la même : le lanceur de terminal et les journaux de session écrivent sur C:, alors que les volumes CT sont sur F:. L'interpréteur reste `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe`. Il n'a pas été déplacé. Cette unique commande a abouti ; aucun processus lourd n'a été relancé ensuite.

Estimation de la génération, non lancée. Le décompte 32 073 coupes est celui déjà établi pour la cohorte. Les 99 volumes n'ont pas été recomptés ici.

```text
une coupe float32 256×256     = 262 144 octets
32 073 coupes                 = 8 407 744 512 octets par volume
deux volumes (entrée et cible)= 16 815 489 024 octets
                              ≈ 16,82 Go (10⁹) ≈ 15,66 Gio
```

F: libre aujourd'hui, 52 141 248 512 octets, moins ces deux volumes, laisserait 35 325 759 488 octets, soit environ 35,3 Go. La réserve souhaitée d'au moins 10 Go serait donc tenue par les deux tableaux float32 seuls, au moment de cette mesure, s'il n'y avait ni fichier temporaire, ni figure, ni journal.

Cette marge ne tient pas compte de C:. Avec 0 octet libre sur C:, toute écriture hors de F: (journal du terminal, cache pip, fichier temporaire par défaut) peut échouer par ENOSPC même si F: peut contenir les 16,8 Go. Une génération future devra fixer TEMP, TMP, TMPDIR et les caches sur F: avant d'importer numpy, comme le fait déjà `simuler_bruit.py`. Cet audit ne lance pas cette génération.

## 10. Protocole proposé pour la suite

1. L'utilisateur valide, ou corrige, la proposition de la section 8. Tant que cette validation n'est pas donnée, `config\bruit.json` et `simuler_bruit.py` restent inchangés.
2. Si la proposition est acceptée, adapter le lecteur de méta aux deux schémas et la graine patient, toujours sans écrire les paires, puis refaire les contrôles minimaux de la section 8 sur quelques coupes.
3. Seulement après ces contrôles, et avec les caches sur F:, engendrer les deux volumes float32. Ne pas reshuffle les splits. Ne pas relancer la Partie A.
4. Conserver ce prototype C219 index 172 comme référence : les mêmes formules doivent y redonner les métriques déjà écrites dans `metriques.csv`.

Arrêt. En attente de validation de l'utilisateur avant toute modification du code ou génération du dataset.
