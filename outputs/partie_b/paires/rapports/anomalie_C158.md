# Anomalie C158 — en attente de décision scientifique

Rédigé le 2026-12-07 (UTC). Lecture seule de `data\processed\C158.npy` et `C158.meta.json` (np.load mmap_mode="r"). mtime de `C158.npy` avant et après lecture : 2026-12-01T23:27:55.7750156Z (inchangé).

## Patient et erreur

- Patient : C158, split train, schéma `lignes_index`, N = 363, forme `[363, 256, 256]`, float32.
- Index en échec : 0 (premier index calculé).
- Message exact (journal `generation_parallele.log`, 2026-12-06T21:32:48Z, worker 372) :
  `STOP avant le bruit, C158 index 0 : reconstruction sans bruit presque constante | correlation sans bruit trop basse : nan`
- Aucun `C158.npy` ni `C158.npy.part` (dose25, dose10), aucun `etats_patients\C158.json`, aucune ligne C158 dans `index.csv` ni `bilan_patients.csv`.

## Ligne de méta de l'index 0

`fichier_dicom` = `data\raw\C158\00000222.dcm`, `numero_instance` = 363, `position_z_mm` = -385.85, espacement 0.7421875 mm (natif) / 1.484375 mm (après resize), `hu_min` = -1000.0, `hu_max` = -1000.0. L'index 1 (instance 362, z = -384.85) a aussi `hu_min` = `hu_max` = -1000.0.

## Valeurs de x (normalisé [0, 1]) par coupe

| Index | min | max | moyenne | écart-type | fraction = 0 | valeurs distinctes |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.000000 | 0.000000 | 0.000000 | 0.0 | 1.0000 | 1 |
| 1 | 0.000000 | 0.000000 | 0.000000 | 0.0 | 1.0000 | 1 |
| 2 | 0.000000 | 0.000000 | 0.000000 | 0.0 | 1.0000 | 1 |
| 3 | 0.000000 | 0.000000 | 0.000000 | 0.0 | 1.0000 | 1 |
| 4 | 0.000000 | 0.000000 | 0.000000 | 0.0 | 1.0000 | 1 |
| 5 | 0.000000 | 0.001000 | 0.000001 | 1.89e-05 | 0.9958 | 119 |
| 6 | 0.000000 | 0.023883 | 0.000117 | 9.71e-04 | 0.9630 | 1201 |
| 7 | 0.000000 | 0.056461 | 0.000820 | 4.25e-03 | 0.9144 | 3092 |
| 20 | 0.000000 | 0.525047 | 0.126094 | 1.19e-01 | 0.1588 | 35477 |
| 50 | 0.000000 | 0.928984 | 0.277556 | 2.28e-01 | 0.0101 | 28240 |
| 180 | 0.000000 | 0.958406 | 0.204005 | 2.16e-01 | 0.0100 | 32816 |
| 362 | 0.000000 | 1.000000 | 0.216207 | 2.34e-01 | 0.0101 | 28856 |

Coupes dont l'écart-type de x est sous 1e-3 : index 0 à 6. Premier index avec écart-type de x ≥ 1e-3 : 7.
(Ce seuil appliqué à x sert seulement à décrire les données. Le contrôle du générateur porte sur la reconstruction sans bruit, pas sur x.)

## Lecture du contrôle (code non modifié)

Dans `generer_paires.py`, `controler_sans_bruit` signale « presque constante » si `std(reconstruction sans bruit) < ECART_TYPE_MIN = 1e-3`, et « corrélation trop basse » si la corrélation centrée n'est pas finie ou est sous `CORR_MIN_SANS_BRUIT = 0.70`. `correlation_centree` renvoie `nan` quand le dénominateur est nul, ce qui arrive si x est constant.

## Conclusion

L'hypothèse est confirmée par les valeurs : la coupe 0 de C158 vaut exactement 0 partout (HU = -1000, air, hors corps). Le sinogramme est nul, la FBP sans bruit est constante, l'écart-type de x est nul, donc la corrélation centrée vaut `nan`. Le contrôle fait ce pour quoi il a été écrit. Ce n'est pas un bug de calcul.

Les coupes 1 à 4 sont aussi entièrement à 0. Les coupes 5 et 6 sont quasi vides. Si le contrôle reste tel quel, ces coupes déclencheraient probablement le même arrêt. Cela n'a pas été testé, aucune simulation n'a été lancée sur C158.

## Décision prise

- Le contrôle scientifique n'a pas été modifié, désactivé ni contourné. Ses seuils et les formules sont inchangés (`generer_paires.py` : SHA-256 3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB, identique avant et après).
- C158 est **isolé** : la reprise du 2026-12-07 est lancée avec `--exclure C158`. Le journal contient `EXCLU_EN_ATTENTE C158 non lancé, non terminé, non compté`. `etat_generation.json` contient `patients_exclus_en_attente.C158.statut = "EXCLU_EN_ATTENTE"`. C158 n'est pas compté dans les patients ni dans les coupes terminés.
- **C158 reste en attente d'une décision scientifique de l'utilisateur.** Exemples de choix possibles, non appliqués : exclure définitivement ces coupes vides de la cohorte (ce qui change N), définir une règle pour les coupes d'air, ou exclure le patient. Tant qu'aucune décision n'est prise, la cohorte ne peut pas atteindre 99/99.
