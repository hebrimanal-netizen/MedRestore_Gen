# Plan d'accélération — génération Partie B

Diagnostic seulement. Aucune modification de `medrestore/generer_paires.py`, aucun changement d'angles, de N0, de plancher, de FBP ou de `circle`, aucune écriture dans les `.npy`, les `.part` ou les logs de génération. Le PID 24128 n'a pas été arrêté, suspendu ni relancé. Aucun second calcul et aucun benchmark Radon/iradon n'a été lancé.

Constat de clôture : le processus était encore vivant au contrôle du 2026-12-06 19:21:06 UTC (CPU cumulé 979,4 s). Ce contrôle n'est pas un troisième relevé d'entrées-sorties.

Les durées ci-dessous qui ne viennent pas des deux relevés sont des **estimations structurelles**, pas un profil. Le code n'a pas été chronométré : un `time.perf_counter` autour de `radon` / `iradon` aurait pris le même cœur que le PID 24128.

---

## 1. CPU, RAM, disque du PID 24128

Deux relevés, `Get-Process` + `GetProcessIoCounters`, sans autre charge lancée par ce diagnostic.

| | Relevé 1 | Relevé 2 |
|---|---:|---:|
| UTC | 2026-12-06 19:16:49,812 | 2026-12-06 19:17:14,924 |
| CPU cumulé | 809,375 s | 826,422 s |
| Working set | 275 427 328 o (263 Mio) | 278 396 928 o (265 Mio) |
| Private bytes | 871 211 008 o (831 Mio) | 871 211 008 o (inchangé) |
| ReadTransferCount | 133 583 037 o | 134 893 757 o |
| WriteTransferCount | 11 953 o | 11 953 o |
| Lectures (opérations) | 4 144 | 4 149 |
| Écritures (opérations) | 88 | 88 |
| Threads / handles | 23 / 299 | 23 / 299 |

Intervalle : **25,112 s**. CPU consommé : **17,047 s**, soit **67,9 % d'un cœur** et **5,7 % des 12 cœurs**. Le working set a bougé de +2,8 Mio. Le pic de working set au second relevé est 284 Mio.

Depuis le démarrage (2026-12-06 18:56:01 UTC) jusqu'au second relevé, le CPU cumulé (826 s sur ~1 274 s d'horloge) représente environ 65 % d'un cœur. Le créneau de 25 s est du même ordre. Un contrôle CPU seul à 19:21:06 UTC (979 s cumulées) reste autour de 66 % d'un cœur sur les ~3,9 min suivantes. Ce n'est pas une saturation d'un cœur, et ce n'est pas non plus du calcul multithread utile : 23 threads existent (réserve typique BLAS / OpenMP), mais le temps CPU tient dans un seul cœur.

Mémoire machine au moment du second relevé : 16 024 Mo visibles, **1 433 Mo libres**.

Disque sur l'intervalle :

- Écritures : **0 octet**, 0 opération. Le cumul depuis le démarrage n'est que 11 953 o.
- Lectures : **1 310 720 o en 5 opérations**, soit exactement 5 × 262 144 o.

`lire_une_coupe` lit précisément 256 × 256 × 4 = 262 144 o par coupe (`OCTETS_COUPE`). Ces 5 lectures sont donc 5 coupes d'entrée. Cadence sur cette fenêtre : **5,02 s/coupe** (25,112 / 5) et **3,41 s de CPU par coupe**. Débit disque : ~52 Ko/s en lecture, 0 en écriture.

Le journal (`outputs/partie_b/paires/logs/generation.log`, lecture seule) place le calcul en cours sur **C224, N = 332**, doses 25 et 10, après reprise sans recalcul de C219, C180, C267, C027, C115, C098 et C002. Ces sept patients totalisent 2 188 coupes. 32 073 − 2 188 = **29 885**, ce qui recoupe le relevé de 19:10 UTC : ce chiffre compte toutes les coupes qui ne sont pas encore dans un `.npy` final, **y compris les 332 de C224**. Un `.part` n'est pas un volume fini (`generer_un_patient` ne renomme qu'à la fin du patient). Les coupes de C224 déjà calculées dans le memmap sont donc encore dans les 29 885. Le CPU cumulé (~830–980 s) est compatible avec de l'ordre de 200 à 280 coupes déjà faites, soit une surestimation de **moins d'une demi-heure** sur un horizon d'une quarantaine d'heures. Le plan garde 29 885 comme base, sans nouveau recensement (un scan des volumes toucherait le disque pour rien).

Les cadences citées avant ce diagnostic (4,77 s/coupe sur l'intervalle C098→C002, 6,33 s/coupe et ~48 % d'un cœur vers 19:05 UTC) ne sont pas reprises comme mesures de cette fenêtre. Sur **cette** fenêtre le processus est à 5,02 s/coupe et 68 % d'un cœur. Les deux ordres de grandeur restent le même : plusieurs secondes par coupe, très en dessous d'un cœur, disque au repos. Projection sur 29 885 coupes :

| Cadence | Heures |
|---|---:|
| 5,02 s (cette fenêtre) | **41,7 h** |
| 4,77 s (relevé antérieur) | 39,6 h |
| 6,33 s (relevé antérieur) | 52,5 h |

La suite du plan utilise 41,7 h. La fourchette 40–53 h rappelle que la cadence bouge d'un créneau à l'autre.

---

## 2. Part du temps — estimation structurelle, pas un profil

Par coupe, `simuler_coupe` (lignes 710–753) enchaîne :

1. **Un** `radon` sur l'intégrale (360 angles, `circle=False`, `preserve_range=True`).
2. **Un** `iradon` sans bruit, filtre rampe, interpolation linéaire, sortie 256, `circle=False`.
3. Le garde-fou `controler_sans_bruit` (corrélation, écart absolu, HU).
4. Pour chaque dose (25 puis 10) : Poisson sur **le même** sinogramme, puis `iradon`, puis PSNR/SSIM.

`generer_un_patient` (lignes 1618–1624) ne conserve que `produit["doses"][dose]["image"]`, converti en float32. Les dictionnaires `mesures`, `mesures_sans_bruit` et `bruit` sont jetés.

Inventaire, scikit-image 0.26.0, `radon_transform.py` lu, pas exécuté :

- `circle=False` padde l'image 256 à la diagonale. `ceil(sqrt(2)×256 − 256) = 107`, image paddée **363×363**. Le sinogramme fait **(363, 360)**.
- `radon` : boucle Python de **360** `warp` (bilinéaire, ordre 1 par défaut), puis une somme par colonne. Pas de paramètre de parallélisme.
- `iradon` : pas de conversion cercle→carré quand `circle=False`. Filtre de Fourier sur **1 024** (prochaine puissance de deux au-dessus de 2×363), puis boucle Python de **360** `np.interp` sur la grille 256×256. Ceci est répété **3 fois** (sans bruit, dose 25, dose 10).
- Poisson : 2 tirages sur 363×360 = 130 680 cases. Graine `[42, id_patient, index, code_dose]` via `SeedSequence`, générateur local.
- SSIM : 3 appels. Défaut de `structural_similarity` : `uniform_filter` 7×7, cinq filtres par appel, sur 256×256. PSNR : une moyenne de carrés, calculée deux fois (formule locale et skimage), les deux négligeables devant un `warp`.

Total d'itérations lourdes : 360 warp + 3×360 interp = **1 440** passages sur des grilles d'environ 10⁵ points. Un SSIM (cinq filtres 256²) ou un Poisson (1,3×10⁵ tirages) a la taille d'**une** de ces itérations, pas des 1 440.

**Estimation structurelle :** les 3 `iradon` et le `radon` dominent. Les trois reconstructions pèsent plus que la projection unique, parce qu'elles sont trois et que chaque angle interpole toute l'image. Poisson, PSNR, SSIM, conversion µ / HU et corrélation sont secondaires, nettement sous 10 % du temps de coupe. La part SSIM est vraisemblablement de l'ordre de 1 %. Aucun pourcentage plus serré n'est une mesure.

---

## 3. et 4. Options, gain, risque, contrainte

Toutes s'appliquent **seulement à une reprise ultérieure**, après l'arrêt naturel du PID 24128 ou une autorisation explicite. Aucune ne doit être lancée pendant qu'il tourne (1,4 Go libres, et le cœur qu'il utilise ne doit pas être partagé avec un second Radon).

Classement par gain décroissant. Le gain d'Astra n'est pas chiffré : il n'est pas placé au-dessus d'un gain mesuré.

### 1. Plusieurs patients en parallèle après l'arrêt — gain le plus grand, bits conservés

`graine_liste` ne dépend que du patient, de l'index et de la dose. Chaque `simuler_poisson` crée son `default_rng(SeedSequence(...))`. L'ordre des coupes ne change ni le sinogramme ni le bruit. Lancer la **même** `simuler_coupe` dans plusieurs processus, un patient par processus (fichiers `.npy` distincts, un seul écrivain par `.part`), reproduit les pixels.

| Hypothèse | Facteur | Durée sur 29 885 coupes à 5,02 s |
|---|---:|---:|
| 4 processus, plafond linéaire | ×4 | 10,4 h |
| 4 processus, bande passante (plus probable) | ×3 à ×3,5 | 12 à 14 h |
| 8 processus, si 4 ont bien tenu | ×5 à ×6 | 7 à 8 h |

Le plafond machine est 12 cœurs. Le code actuel n'en utilise que 0,68. Quatre processus identiques restent le premier palier : chaque worker a aujourd'hui un working set ~265 Mio et 831 Mio privés, la machine n'a que 16 Go, et le memmap d'un patient (C224 : 174 Mo pour les deux doses) s'ajoute. Huit processus seulement si quatre ont scalé sans swap.

- Gain : **environ ×3 à ×4**, soit **~28 à 31 h** en moins sur 41,7 h. C'est le seul levier qui change l'ordre de grandeur.
- Risque reproductibilité : **nul** si c'est le même interpréteur, la même scikit-image, les mêmes arguments (`theta`, N0, plancher `max(comptes, 1)`, rampe, `circle=False`, `interpolation="linear"`).
- Risque pratique : **faible** (RAM, deux écrivains sur le même `.part`, oubli du garde-fou C219). Pas maintenant : 1 433 Mo libres.
- Contrainte : reprise suivante seulement. Pas un second `generer_paires.py --complet` à côté du PID 24128.

### 2. Supprimer l'iradon sans bruit — gain réel, garde-fou perdu

Le sinogramme est calculé **avant** cette reconstruction. Poisson relit ce sinogramme, pas l'image sans bruit. Les volumes `y` ne contiennent que les deux doses. Retirer cet `iradon` ne change pas les pixels des doses **pour une coupe qui serait passée**.

Il alimente toutefois `controler_sans_bruit`, qui peut `SystemExit` avant le bruit (corrélation, écart absolu, HU hors bornes). Le retirer change le comportement d'arrêt, pas la formule des doses.

- Gain : **une reconstruction sur quatre étapes lourdes**. Fourchette structurelle **15 à 30 %** du temps de coupe, soit **environ 6 à 12 h** sur 41,7 h. Pas un facteur 2.
- Risque pixels des doses : **faible** (ils ne dépendent pas de cette image). Risque de laisser passer une coupe que le garde-fou aurait arrêtée : réel. Ce n'est pas une action sûre.
- Contrainte : reprise suivante seulement. À ne pas faire si le STOP sans bruit fait partie du contrat de la cohorte.

### 3. Ne plus calculer PSNR/SSIM sur le chemin complet — bits identiques, gain faible

`metriques` ne réécrit pas l'image.

- Elle fait `diff = estimation - reference` (tableau neuf) et ne range que des flottants.
- `peak_signal_noise_ratio` passe par `np.asarray` puis une erreur quadratique moyenne. Pas d'écriture `image[...] =`.
- `structural_similarity` est appelée sans `gradient` et sans `full`. Elle rebinde `im1` / `im2` en local (`astype(..., copy=False)`, sans effet si le tableau est déjà en float64, ce qui est le cas après `integrale_vers_image`) et filtre dans de nouveaux tableaux. Le chemin gradient, le seul qui recombine les pixels d'entrée, n'est pas pris.
- L'appel a lieu **après** le Poisson de la dose. Le générateur suivant est un nouveau `SeedSequence`. Supprimer l'appel ne décale pas la graine.

`en_float32` / `controler_image_sortie` vérifient déjà forme, fini, et [0, 1] avant l'écriture. Le seul arrêt en plus est un PSNR/SSIM non fini sur une image pourtant finie (cas rare, variance nulle).

- Gain : **sous 5 %**, ordre de grandeur **~1 %**, soit **une fraction d'heure, au plus environ 2 h** sur 41,7 h. Pas un levier.
- Risque pixels : **nul** pour toute coupe que les deux chemins mènent au bout.
- Contrainte : reprise suivante. Inutile tout seul ; acceptable si le fichier est déjà modifié pour le parallélisme.

### 4. Réutiliser le sinogramme pour les 3 reconstructions — déjà le cas

```716:736:medrestore/generer_paires.py
    theta = theta_radon()
    sinogramme = radon(integrale, theta=theta, circle=CIRCLE, preserve_range=True)
    ...
    f_hat = reconstruire(sinogramme, theta)
    ...
        projection, bruit = simuler_poisson(sinogramme, patient_id, index, dose_code)
        f_dose = reconstruire(projection, theta)
```

Un seul `radon`. Les deux doses bruitent ce sinogramme. Il n'y a pas de second ou de troisième `radon` à retirer.

- Gain : **0**.
- Risque : aucun, rien à changer.
- Le filtre de Fourier et `theta_radon()` sont reconstruits à chaque appel. C'est négligeable devant 1 440 interpolations. Les mettre en cache dans une réécriture d'`iradon` ferait courir un risque de bits pour un gain invisible.

### 5. Memmap — le disque n'est pas le goulot

Les `.part` sont préalloués (`open_memmap` en `w+` sur `(n, 256, 256)` float32). `fermer_memmap` ne flush qu'à la fin du patient. Sur 25 s : 0 octet écrit, et les seules lectures sont les 5 coupes d'entrée.

- Gain : **~0**. Forcer un flush par coupe ajouterait des écritures et ralentirait.
- Risque : nul à ne rien changer.
- Contrainte : ne pas « optimiser » le memmap du processus en cours.

### 6. Astra, ou un autre projecteur — risque élevé pour les bits

`skimage.transform.radon` 0.26.0 n'a pas de mode parallèle. Astra (et tout projecteur ligne / CUDA) n'est pas la suite `warp` + somme, ni la suite FFT rampe + `np.interp` de cet `iradon`. Les pixels changeraient. Un test limité à C219 index 172 ne prouve pas l'identité sur le reste de la cohorte.

Une réécriture Numba de la boucle d'angles a le même piège : l'addition `reconstructed += interpolant(t)` n'est pas associative. Une réduction parallèle dans un autre ordre change des bits. Seul un calcul angle par angle **dans le même ordre**, avec les mêmes `np.interp`, garderait les bits — et ce serait alors une copie de la boucle, facile à rater, pour un gain inférieur au parallélisme par patient.

- Gain : **non mesuré** (benchmark interdit pendant que le PID 24128 tourne). Un projecteur dédié peut être plusieurs fois plus rapide. Ce n'est pas un chiffre de ce dépôt.
- Risque reproductibilité : **élevé**.
- Contrainte : hors reprise bit à bit. Pas maintenant, de toute façon.

---

## 5. Recommandation

**À faire, seulement après l'arrêt naturel du PID 24128 ou une autorisation explicite.**

1. **Paralléliser par patient** la reprise, avec la même `simuler_coupe`, les mêmes graines, les mêmes N0 (6 750 et 2 700), le même plancher, la même rampe, `circle=False`. Premier palier : **4 processus**, un patient et un seul écrivain par `.part`. Gain attendu ×3 à ×4 (environ 10 à 14 h au lieu de 42 h sur les 29 885). Vérifier le bit-à-bit sur une coupe déjà connue (C219 index 172) avant d'ouvrir le reste, sans relancer la cohorte en double.
2. **Si le fichier est modifié pour cela**, retirer l'appel à `metriques` du chemin complet. Les images restent identiques. Le gain est faible (autour d'une heure ou moins). Garder `en_float32`.

**À ne pas faire.**

- Ne pas lancer un second processus, un pool de coupes, ou un benchmark Radon/iradon tant que le PID 24128 vit.
- Ne pas changer les angles (360, 0 inclus, 180 exclu), N0, le plancher `max(comptes, 1)`, le filtre rampe, l'interpolation linéaire, ni `circle=False`.
- Ne pas remplacer scikit-image par Astra ou une autre bibliothèque pour cette cohorte.
- Ne pas réécrire `iradon` (filtre en cache, threads sur les angles, réduction parallèle) : gain faible ou risque de bits, alors que le parallélisme par patient est déjà bit-exact.
- Ne pas retirer l'`iradon` sans bruit : le gain (6 à 12 h, estimation structurelle) supprime le STOP de `controler_sans_bruit`.
- Ne pas toucher au memmap. Le goulot n'est pas le disque.
- Ne pas « réutiliser le radon » : c'est déjà fait.

---

## Conclusion

Le processus actuel n'a pas été modifié. PID 24128 toujours en cours au 2026-12-06 19:21:06 UTC, commande inchangée (`generer_paires.py --complet --je-confirme-les-32073-coupes`). Aucun `.part` supprimé, aucune écriture dans les volumes ni dans les logs de génération. `generer_paires.py` et la Partie A n'ont pas été touchés. Seul fichier créé : ce rapport.
