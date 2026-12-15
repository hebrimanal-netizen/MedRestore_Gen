# Audit d'environnement — Partie C, version A

Audit réalisé avant toute modification du code d'entraînement et sans écriture dans les volumes, les manifestes ou les splits. Aucune erreur d'entrée-sortie n'est survenue pendant ces lectures.

## Matériel et logiciel

| Élément | Constat |
|---|---|
| Système | Windows 10.0.22631 |
| Python | 3.11.9, `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe` |
| PyTorch | 2.13.0+cpu |
| CUDA dans PyTorch | non disponible (`torch.cuda.is_available()` est faux, `torch.version.cuda` est vide) |
| GPU NVIDIA | `nvidia-smi` est absent : aucun GPU NVIDIA n'est exposé à ce poste |
| RAM | 15,65 Go au total. Au moment de l'audit, environ 0,79 Go étaient libres (94,9 % occupés) |
| Disque F: | 237,85 Go au total, 198,21 Go occupés, 39,64 Go libres |

Bibliothèques importables avec cet interpréteur : NumPy 2.4.6, scikit-image 0.26.0, SciPy 1.17.1, Matplotlib 3.11.2, PyYAML 6.0.3, Pillow 12.3.0, pydicom 3.0.2, tqdm 4.70.0.

La version de PyTorch installée est une construction CPU. Un éventuel entraînement utilisera le processeur. La précision mixte CUDA n'est pas disponible. Avec moins d'un gigaoctet libre au moment de l'audit, un U-Net large en 256 × 256 et un lot supérieur à 1 risquent de manquer de mémoire. La configuration retenue pour les essais est donc un patch de 128 pixels et un lot de taille 1. L'architecture accepte aussi le 256 × 256 complet si la mémoire le permet plus tard.

## Données et manifestes

Lectures d'en-têtes NPY et de CSV seulement. Aucun pixel n'a été réécrit.

| Contrôle | Résultat |
|---|---|
| `data/processed/` | volumes CLEAN présents pour les 98 patients retenus |
| `outputs/partie_b/paires/y/dose25` et `dose10` | 34 et 34 volumes complets |
| `outputs/partie_b/echantillon_100/y/dose25` et `dose10` | 64 et 64 volumes de 100 coupes |
| Recouvrement complet / échantillon | aucun |
| `data/splits/train.txt` | 69 patients, dont C158 |
| `data/splits/validation.txt` | 15 patients |
| `data/splits/test.txt` | 15 patients |
| Doublon entre splits | aucun |
| `bilan_global_dataset.csv` | 98 patients alignés, C158 absent |
| Volumes complets | 34 patients, tous en train, 11 011 coupes |
| Patients échantillonnés | 64 patients, 6 400 coupes |
| Répartition échantillon | train 34, validation 15, test 15 |
| Total | 17 411 coupes CLEAN, donc 17 411 images par dose |
| `manifeste_selection.csv` | 6 400 lignes acceptées, 34 volumes complets conservés, 1 exclusion (C158) |
| `manifeste_paires.csv` | 12 800 lignes écrites, 6 400 en dose 25 et 6 400 en dose 10 |
| Ordre des indices dose 25 et dose 10 | identique à la sélection, pour les 64 patients |
| En-têtes NPY | aucune forme inattendue sur les 98 patients |
| Split du bilan et split gelé | identiques pour les 98 patients |

C158 figure dans le split train gelé et dans le manifeste comme exclu. Il n'a pas de volume final. Il ne sera pas chargé.

Les 34 volumes complets restent entiers : l'indice de CLEAN, de DOSE25 et de DOSE10 est le même. Pour les 64 patients échantillonnés, seules les positions du manifeste sont autorisées. La dose à la position k correspond à l'indice original k du manifeste, et CLEAN est lu à cet indice original.

Le test (15 patients, 1 500 coupes) est réservé à l'évaluation finale. Il n'entre ni dans l'entraînement, ni dans le choix des hyperparamètres, ni dans le choix des checkpoints.
