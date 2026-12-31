# MedRestore Gen — Conditional Residual Diffusion for Low-Dose CT Image Denoising

[![Repository](https://img.shields.io/badge/GitHub-MedRestore__Gen-181717?logo=github)](https://github.com/hebrimanal-netizen/MedRestore_Gen)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-DDPM-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Dataset](https://img.shields.io/badge/TCIA-LDCT--and--Projection--data-0B6E4F)](https://doi.org/10.7937/9npb-2637)
[![Data license](https://img.shields.io/badge/Chest%20CT-CC%20BY%204.0-lightgrey)](https://creativecommons.org/licenses/by/4.0/)

Débruitage de coupes TDM thoraciques à faible dose **simulée**, par diffusion conditionnelle. La faible dose n’est pas une seconde acquisition clinique : un bruit de Poisson est appliqué dans le domaine des projections, puis l’image est reconstruite par rétroprojection filtrée.

Trois formulations partagent le même U-Net conditionnel :

- **Version A** diffuse l’image propre `x`.
- **Versions B et C** diffusent le résidu `r0 = x - y`.
- **Version C** ajoute une pénalité de contours de Sobel.

Les notebooks finaux du 29 décembre 2026 sont publiés tels quels, avec leurs cellules, sorties et visualisations :

- [`nootbooks - version finale - 29-12/MedRestore_Version_A_Reprise_200E_60Batches_Batch1_CORRIGE.ipynb`](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_A_Reprise_200E_60Batches_Batch1_CORRIGE.ipynb)
- [`nootbooks - version finale - 29-12/MedRestore_Version_B_300epochs_60batches_batch1_MEME_LOGIQUE_A.ipynb`](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_B_300epochs_60batches_batch1_MEME_LOGIQUE_A.ipynb)
- [`nootbooks - version finale - 29-12/MedRestore_Version_C_300epochs_60batches_batch1_CONTINUATION.ipynb`](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_C_300epochs_60batches_batch1_CONTINUATION.ipynb)

Le nom du dossier conserve la graphie `nootbooks`.

## Table des matières

1. [Présentation du projet](#1-présentation-du-projet)
2. [Contexte médical et bruit CT](#2-contexte-médical-et-bruit-ct)
3. [Objectifs](#3-objectifs)
4. [Diffusion résiduelle conditionnelle](#4-diffusion-résiduelle-conditionnelle)
5. [Architecture générale](#5-architecture-générale)
6. [Prétraitement des images CT](#6-prétraitement-des-images-ct)
7. [Versions A, B et C](#7-versions-a-b-et-c)
8. [Technologies](#8-technologies)
9. [Organisation du dépôt](#9-organisation-du-dépôt)
10. [Résultats expérimentaux](#10-résultats-expérimentaux)
11. [Comparaison des modèles](#11-comparaison-des-modèles)
12. [Limites et perspectives](#12-limites-et-perspectives)
13. [Références et dataset TCIA](#13-références-et-dataset-tcia)
14. [Installation et exécution](#14-installation-et-exécution)
15. [Licence](#15-licence)

## 1. Présentation du projet

MedRestore Gen est un pipeline de restauration d’images TDM. Il part d’une coupe thoracique pleine dose, construit une paire `(x, y)` où `y` est une faible dose simulée, puis entraîne un modèle de diffusion conditionnelle à estimer `x` à partir de `y`.

Ce dépôt publie le code, les configurations, les splits patients, les notes de méthode, des rapports de métadonnées, des figures PNG scientifiques et les trois notebooks finaux. Il ne publie pas les fichiers DICOM, les volumes NumPy ni les checkpoints.

## 2. Contexte médical et bruit CT

En TDM, réduire la dose diminue l’irradiation mais augmente le bruit quantique. Ce bruit dégrade le contraste des structures thoraciques et peut masquer des détails utiles à la lecture.

Dans ce projet, la faible dose est **simulée**. Les paires ne comparent donc pas deux examens cliniques distincts. Les identifiants utilisés (`C001`, …) sont des identifiants de recherche TCIA, pas des noms de patients.

## 3. Objectifs

1. Constituer une cohorte thoracique TCIA, la fenêtrer, et la découper par patient.
2. Construire des paires propre / bruitée à deux doses simulées, sans mélanger volumes complets et échantillon de 100 coupes.
3. Version A : DDPM conditionnel qui prédit le bruit ajouté à `x`.
4. Version B : même perte de prédiction de bruit, appliquée au résidu `r0 = x - y`, avec reconstruction `x_hat = y + r_hat_0`.
5. Version C : formulation B plus un terme de contours de Sobel.
6. Choisir le checkpoint sur la perte de validation. Le split test reste fermé tant que ce choix n’est pas fait.

## 4. Diffusion résiduelle conditionnelle

Le processus direct, la perte de prédiction de bruit et le pas inverse suivent la famille DDPM de Ho, Jain et Abbeel (2020).

Pour les versions B et C :

```text
r0 = x - y
r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon
epsilon_hat = epsilon_theta(r_t, y, t)
r_hat_0 = (r_t - sqrt(1 - alpha_bar_t) * epsilon_hat) / sqrt(alpha_bar_t)
x_hat = y + r_hat_0
```

`epsilon` est la cible DDPM. `r0` est le résidu observé. Ce ne sont pas le même tenseur. `r0` est calculé à la lecture d’une paire ; il n’est pas stocké comme fichier séparé.

## 5. Architecture générale

```text
DICOM TCIA
   -> HU, fenêtre [-1000, 1000], resize 256x256
   -> simulation Poisson + FBP  => paires (x, y)
   -> patches 128x128
   -> U-Net conditionnel (2 canaux : tenseur diffusé + y)
   -> A : x_hat
      B/C : x_hat = y + r_hat_0
   -> métriques PSNR / SSIM / RMSE
```

Le U-Net commun, mesuré à **5 908 321** paramètres dans les artefacts antérieurs du projet :

- entrée à deux canaux ;
- embedding temporel sinusoïdal de dimension 128 ;
- quatre niveaux, largeur de base 32, multiplicateurs `(1, 2, 4, 4)` ;
- deux blocs résiduels par niveau (GroupNorm, SiLU) ;
- attention uniquement au goulot ;
- sortie à un canal : la prédiction de bruit `epsilon_theta`.

Calendrier DDPM linéaire, `T = 1000`, `beta` de `1e-4` à `0.02`. Optimiseur AdamW, taux `1e-4`, weight decay `0.01`, clip de gradient `1`.

## 6. Prétraitement des images CT

Prétraitement codé :

1. Unités Hounsfield à partir de la pente et de l’intercept DICOM.
2. Fenêtre fixe `[-1000, 1000]` HU, puis `x = (HU + 1000) / 2000`, borné dans `[0, 1]`.
3. Redimensionnement bilinéaire 512×512 → 256×256.

Simulation de faible dose :

1. Retour approximatif vers un intégral de ligne.
2. Transformée de Radon, 360 angles sur 180 degrés.
3. Tirage de Poisson. Référence imposée `N0 = 27000`. Dose 25 % : `N0 = 6750`. Dose 10 % : `N0 = 2700`.
4. `-log(max(counts, 1) / N0)`, rétroprojection filtrée, retour dans `[0, 1]`.

`N0` est un paramètre de simulation imposé, pas une calibration dosimétrique validée. `config/bruit.json` enregistre `n0_statut: initial_non_valide` sur le prototype à une coupe.

Repères issus de l’audit du 15 décembre 2026, toujours documentés dans ce dépôt :

| Élément | Valeur |
|---|---|
| Séries thoraciques retenues | 99, `Full Dose Images`, `CHEST` |
| Coupes DICOM locales | 32 073, originellement 512×512 |
| Volumes traités | 99 tableaux float32 `(N, 256, 256)` |
| Split patient, graine 42 | 69 train / 15 validation / 15 test |
| Patient `C158` | présent dans `data/splits/train.txt`, exclu ensuite de l’index des paires |

Les paires couvrent 98 patients et 17 411 coupes alignées par dose. Le stock mélange volumes complets et échantillon de 100 coupes.

Baselines de **simulation**, pas scores de restauration. Source : `outputs/partie_b/rapport_metriques.json`. `data_range = 1`.

| Dose | Coupes | PSNR moyen | SSIM moyen | RMSE moyen |
|---|---:|---:|---:|---:|
| 25 % | 17 411 | 23.283 | 0.415 | 0.0760 |
| 10 % | 17 411 | 19.927 | 0.289 | 0.1095 |

## 7. Versions A, B et C

| | Version A | Version B | Version C |
|---|---|---|---|
| Tenseur diffusé | image propre `x` | résidu `r0 = x - y` | identique à B |
| Cible réseau | `epsilon_theta(x_t, y, t)` | `epsilon_theta(r_t, y, t)` | identique à B |
| Restauration | `x_hat` à partir du bruit prédit, borné dans `[0, 1]` | `x_hat = y + r_hat_0`, puis borné à l’échantillonnage | identique à B à l’inférence |
| Perte | MSE sur `epsilon` | MSE sur `epsilon` | `L_diff + lambda_contours * L_contour` |
| Code | `src/partie_c/version_a/` | `src/partie_c/version_b/` | `src/partie_c/version_c/` |
| Config | `configs/version_a.yaml`, `version_a_cloud.yaml`, `version_a_colab.yaml` | `configs/version_b.yaml` | `configs/version_c.yaml` |
| Notebook final | [Version A](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_A_Reprise_200E_60Batches_Batch1_CORRIGE.ipynb) | [Version B](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_B_300epochs_60batches_batch1_MEME_LOGIQUE_A.ipynb) | [Version C](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_C_300epochs_60batches_batch1_CONTINUATION.ipynb) |

Version C, perte de contours :

```text
S(I) = sqrt( (I * Kx)^2 + (I * Ky)^2 + 1e-12 )
L_contour = mean | S(x_hat) - S(x) |
L = L_diff + lambda_contours * L_contour
```

`lambda_contours = 0.01` dans `configs/version_c.yaml` et dans le notebook final C.

Les YAML locaux décrivent encore le protocole court (`epoques: 20`, `patience: 8`). Les notebooks finaux documentent les reprises longues réellement exécutées : jusqu’à 300 époques, 60 batches maximum par époque pour B et C.

## 8. Technologies

| Composant | Rôle |
|---|---|
| Python 3.11 | langage du pipeline |
| PyTorch | DDPM, U-Net, entraînement GPU |
| NumPy | volumes et métriques |
| pydicom | lecture DICOM |
| scikit-image, SciPy | Radon / iradon, métriques d’image |
| Pillow, Matplotlib | figures |
| PyYAML | configurations |
| Jupyter / Google Colab | notebooks finaux |
| Kaggle | jeux de données et GPU distant, jeton hors dépôt |

`requirements.txt` liste les dépendances directes. PyTorch s’installe à part, selon le GPU. Voir `CLOUD_GPU_SETUP.md`.

## 9. Organisation du dépôt

Arborescence réelle de la branche `main` publiée :

```text
nootbooks - version finale - 29-12/   notebooks finaux A, B, C du 29-12
notebooks/                           notebooks Colab et copies github_clean
medrestore/                          catalogue, DICOM, split, simulation, paires
src/partie_c/version_a/              DDPM conditionnel sur l'image propre
src/partie_c/version_b/              DDPM résiduel
src/partie_c/version_c/              DDPM résiduel + contours Sobel
configs/                             YAML A, B, C
config/bruit.json                    paramètres du prototype à une coupe
data/splits/                         listes patients, graine 42
data/processed/*.meta.json           manifestes de volumes, sans pixels
scripts/cloud/                       GPU, PyTorch, Kaggle
outputs/                             rapports, index, figures PNG
AUDIT_COMPLET_MEDRESTORE_GEN.md
CLOUD_GPU_SETUP.md
version_b_methodology.md
version_c_methodology.md
README.md
```

Les notebooks `notebooks/Partie_B_Simulation_CT.ipynb` et `notebooks/Partie_B_Simulation_et_Analyse_du_Bruit_CT.ipynb` restent hors git. Leurs copies sans sorties sont dans `notebooks/github_clean/`.

## 10. Résultats expérimentaux

Toutes les valeurs ci-dessous ont été relues dans les notebooks finaux du 29-12. Aucune métrique de test scellé n’est ajoutée : les notebooks indiquent que le split test n’a pas servi à sélectionner le modèle, et le notebook C rappelle qu’une évaluation test antérieure s’était interrompue.

### Tableau de synthèse demandé

Les trois nombres sont arrondis sans décimale. Ils **ne mesurent pas la même chose**.

| Version | PSNR de synthèse | Nature réelle de la valeur |
|---|---:|---|
| A | 31 dB | moyenne de validation, ensemble K=5 |
| B | 34 dB | maximum observé sur une coupe |
| C | 31 dB | moyenne des deux maxima de dose, pas moyenne globale |

### Version A

Source : notebook final A, validation complète, 1 500 coupes, 15 patients, DDIM `t=375`, ensemble K=5, checkpoint Run03 époque 172.

| Mesure | Valeur |
|---|---|
| PSNR moyen K=5 | 31,6843 dB |
| SSIM moyen K=5 | 0,8456 |
| RMSE moyen K=5 | 0,026287 |
| PSNR min / max observés dans le même résumé | 27,621763 dB / 34,892618 dB |

Le notebook affiche `PSNR_K5_moyen = 31.684329`, `SSIM_K5_moyen = 0.845626`, `RMSE_K5_moyen = 0.026287`.

### Version B

Source : notebook final B.

| Mesure | Valeur | Nature |
|---|---|---|
| PSNR maximal observé | 34,1055 dB | une coupe, `C293`, `dose25` |
| SSIM associé | 0,9098 | même coupe |
| RMSE associé | 0,019712 | même coupe |
| PSNR moyen DDIM100, K=15 | 30,873932 dB | moyenne sur 100 exemples |
| SSIM moyen DDIM100, K=15 | 0,827674 | même lot de 100 exemples |
| RMSE moyen DDIM100, K=15 | 0,028975 | même lot de 100 exemples |

**Contradiction à ne pas masquer :** 34,1055 dB est le maximum observé, pas le PSNR moyen de la Version B. La moyenne vérifiée sur 100 exemples DDIM100 est 30,873932 dB.

### Version C

Source : notebook final C, continuation jusqu’à 300 époques.

| Mesure | Valeur |
|---|---|
| Entraînement | 300 époques |
| Meilleur checkpoint | époque 216 |
| Meilleure perte de validation | 0,0031874414 |
| Lambda contours | 0,01 |
| Maximum Dose10 | 31,076826 dB |
| Maximum Dose25 | 32,825782 dB |
| Moyenne des deux maxima | 31,9513 dB |
| PSNR moyen de reconstruction | 23,961580 dB |
| SSIM moyen de reconstruction | 0,688416 |
| RMSE moyen de reconstruction | 0,069952 |
| Nombre de coupes du diagnostic | 280 |

**31,9513 dB n’est pas le PSNR moyen global de la Version C.** C’est la moyenne de `31,076826` et `32,825782`. Le PSNR moyen relu dans le même notebook est 23,961580 dB.

## 11. Comparaison des modèles

Les protocoles d’évaluation des trois notebooks ne sont pas identiques. Une comparaison directe des seuls chiffres de synthèse serait trompeuse.

| Version | Moyenne vérifiée | Maximum vérifié | Protocole relu |
|---|---|---|---|
| A | 31,6843 dB | 34,892618 dB | validation, 1 500 coupes, K=5 |
| B | 30,873932 dB | 34,1055 dB | 100 exemples, DDIM100, K=15 ; max sur une coupe |
| C | 23,961580 dB | 32,825782 dB | diagnostic 280 coupes ; max Dose25 |

Lecture prudente :

- Sur les **moyennes** relues, A reste au-dessus de B, et C est nettement plus bas.
- Sur les **maxima**, A atteint 34,89 dB, B 34,11 dB, C 32,83 dB.
- Le tableau de synthèse 31 / 34 / 31 mélange une moyenne A, un maximum B et une moyenne de maxima C.

Aucune de ces valeurs n’est un score de test scellé.

## 12. Limites et perspectives

- La faible dose est simulée. Un transfert clinique exigerait une nouvelle mesure.
- `N0 = 27000` n’est pas calibré dans ce dépôt.
- Les moyennes A, B et C ne viennent pas du même protocole d’évaluation.
- Le split test n’a pas de score final publié ici.
- Les YAML du dépôt décrivent encore le protocole court ; les notebooks finaux portent les reprises longues.
- Les poids et volumes restent hors git.
- `generer_paires.py` et les générateurs associés codent encore `F:\MedRestore_Gen`.
- Perspectives : évaluation test unique et comparable pour A, B et C ; publication des historiques d’époques ; calibration de `N0` ; mesure sur dose clinique réelle.

## 13. Références et dataset TCIA

Dataset :

McCollough, C., Chen, B., Holmes III, D., Duan, X., Yu, Z., Yu, L., Leng, S., Fletcher, J. (2020). *Low Dose CT Image and Projection Data (LDCT-and-Projection-data)* (Version 8) [dataset]. The Cancer Imaging Archive. https://doi.org/10.7937/9npb-2637

Collection : https://www.cancerimagingarchive.net/collection/ldct-and-projection-data/

Les images thoraciques de cette collection sont distribuées sous [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Les utilisateurs doivent suivre la [politique d’usage TCIA](https://www.cancerimagingarchive.net/data-usage-policies-and-restrictions/), y compris l’interdiction de réidentifier les participants. Les images de tête de la même collection restent en accès contrôlé NIH et ne font pas partie de ce projet thoracique.

Remerciement demandé par TCIA : subventions EB017095 et EB017185 (Cynthia McCollough, PI), National Institute of Biomedical Imaging and Bioengineering.

Publication associée :

Moen, T. R., Chen, B., Holmes, D. R., III, Duan, X., Yu, Z., Yu, L., Leng, S., Fletcher, J. G., & McCollough, C. H. (2020). Low dose CT image and projection dataset. *Medical Physics*. https://doi.org/10.1002/mp.14594

Méthodes :

Ho, J., Jain, A., and Abbeel, P. (2020). Denoising Diffusion Probabilistic Models. *Advances in Neural Information Processing Systems*.

Ronneberger, O., Fischer, P., and Brox, T. (2015). U-Net: Convolutional Networks for Biomedical Image Segmentation.

Clark, K. et al. (2013). The Cancer Imaging Archive (TCIA). *Journal of Digital Imaging*, 26(6), 1045-1057. https://doi.org/10.1007/s10278-013-9622-7

Les notebooks finaux A et B contiennent des visualisations de coupes thoraciques dérivées de cette collection publique. Leur publication ici reprend l’attribution ci-dessus.

## 14. Installation et exécution

Python 3.11. Depuis la racine du dépôt :

```bash
python -m pip install -r requirements.txt
```

Installer PyTorch séparément, selon la machine.

CPU, lecture du code et contrôles de fumée uniquement :

```bash
python -m pip install torch
```

GPU Linux, d’après `scripts/cloud/installer_pytorch.sh` :

```bash
CONFIRM_INSTALL=1 bash scripts/cloud/installer_pytorch.sh cu126
python -m pip install -r requirements-cloud.txt
```

Commandes principales :

```bash
python medrestore/donnees_partition.py
python medrestore/verifier_partie_a.py
python medrestore/simuler_bruit.py
python medrestore/generer_paires.py --pilote
python medrestore/generer_echantillon_100.py --manifeste

python -m src.partie_c.version_a.train --config configs/version_a.yaml --smoke
python -m src.partie_c.version_a.train --config configs/version_a_cloud.yaml --entrainement-complet
python -m src.partie_c.version_b.train --config configs/version_b.yaml --entrainement-complet
python -m src.partie_c.version_c.train --config configs/version_c.yaml --entrainement-complet
```

L’entraînement complet exige `--entrainement-complet` et un GPU. Ne pas le lancer sur un poste CPU.

Les notebooks finaux s’ouvrent depuis [`nootbooks - version finale - 29-12/`](nootbooks%20-%20version%20finale%20-%2029-12). Ils ont été exécutés dans Colab et conservent leurs sorties.

Jeton Kaggle : `secrets/kaggle.json`, hors git. Les notebooks Colab lisent `KAGGLE_USERNAME` et `KAGGLE_KEY` depuis les secrets Colab. Les noms, sans valeurs, sont dans `.env.example`.

## 15. Licence

Aucun fichier `LICENSE` n’est inclus. Aucune licence open source n’a été choisie pour ce code source. Ne pas supposer un droit de copie ou de redistribution du code tant que l’auteur n’a pas ajouté de licence.

Les conditions CC BY 4.0 de LDCT-and-Projection-data s’appliquent au **dataset**, pas au code de ce dépôt.
