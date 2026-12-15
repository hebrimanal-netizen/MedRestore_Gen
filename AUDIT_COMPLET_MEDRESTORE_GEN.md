# Audit technique complet — MedRestore Gen

**Racine auditée :** `F:\MedRestore_Gen`  
**Date de l'audit :** 15 décembre 2026  
**Nature :** lecture seule du dépôt. Le seul fichier écrit par cet audit est le présent document. Aucun entraînement, aucune évaluation, aucune suppression et aucune modification d'un fichier de projet existant n'ont été effectués.  
**Interpréteur utilisé pour les contrôles :** `C:\Users\info\AppData\Local\Programs\Python\Python311\python.exe`

## Comment lire les statuts

Chaque livrable est étiqueté avec une seule des mentions suivantes.

| Statut | Sens dans ce rapport |
|---|---|
| Réalisé et vérifié | Le fichier ou le résultat a été relu ou recompté pendant cet audit. |
| Réalisé mais non vérifiable actuellement | Un artefact existe, mais une pièce nécessaire (journal, GPU, historique) manque pour le confirmer de bout en bout. |
| En cours | Une décision ou une reprise est encore ouverte, avec une trace datée. |
| Non commencé | Aucun artefact d'exécution correspondant n'est sur le disque. |
| Échoué ou abandonné | Une tentative a été arrêtée, ou un objectif a été remplacé sans être mené au périmètre initial. |

Lorsqu'un document contredit un fichier plus récent, les deux sont cités. La source la plus récente, ou celle qui contient la mesure elle-même, est indiquée.

Les nombres ci-dessous sont copiés depuis des fichiers ou recalculés en lecture seule (en-têtes NPY, `np.load` en `mmap_mode="r"`, `torch.load(..., map_location="cpu")`, comptages de fichiers). Aucune métrique absente n'est interpolée. Si une valeur n'est pas sur le disque, elle est marquée **absente**.

---

# 1. Présentation générale

## 1.1 Titre et périmètre

Aucun fichier de titre de mémoire (page de garde, `README` à la racine) n'est présent. Le nom opérationnel du dépôt est **MedRestore Gen**. Le travail réalisé est un pipeline de débruitage de coupes TDM thoraciques simulées à faible dose, par modèles de diffusion conditionnels, en trois formulations appelées Version A, Version B et Version C.

La citation de collection enregistrée dans le code, et non une mesure sur les pixels, est :

> McCollough, C. et al. (2020). Low Dose CT Image and Projection Data (LDCT-and-Projection-data). The Cancer Imaging Archive. https://doi.org/10.7937/9npb-2637

Source : `F:\MedRestore_Gen\medrestore\donnees_partition.py`, constante `CITATION_TCIA` (lignes 79-82) et `COLLECTION_LDCT = "LDCT-and-Projection-data"` (ligne 66).

## 1.2 Problème scientifique

Les coupes cliniques téléchargées sont des images TDM **pleine dose** du thorax. Le dépôt ne contient pas de paires cliniques basse dose appariées aux mêmes coupes. La basse dose est **simulée** : passage en intégrale de projection, transformée de Radon, bruit de Poisson, puis rétroprojection filtrée (FBP). Le réseau doit estimer la coupe nette `x` à partir de la coupe simulée `y`.

Deux doses sont codées :

- dose 25 % : `N0 = 6750` ;
- dose 10 % : `N0 = 2700` ;

avec la référence imposée `N0_ref = 27000`, donc `N0 = N0_ref × dose / 100` en arithmétique entière (`27000 * 25 // 100` et `27000 * 10 // 100`).

`F:\MedRestore_Gen\config\bruit.json` porte le champ `"n0_statut": "initial_non_valide"` (ligne 6) sur le prototype d'une coupe. Le générateur de production utilise néanmoins la même constante (`N0_REFERENCE = 27000` dans `F:\MedRestore_Gen\medrestore\simuler_bruit.py`, ligne 56). **N0 est un paramètre de simulation imposé, pas une calibration dosimétrique validée dans ce dépôt.**

## 1.3 Objectifs

**Objectif principal, tel qu'il est codé.** Apprendre un débruiteur conditionnel qui, à partir de `y` (dose 25 % ou 10 %), produit une estimation de la coupe nette `x`, sur des patchs 128 × 128 extraits de coupes 256 × 256 normalisées dans `[0, 1]`.

**Objectifs spécifiques présents dans le code et les configurations.**

1. Constituer une cohorte thorax TCIA, fenêtrée et normalisée, partitionnée par patient.
2. Construire des paires nettes / bruitées à deux doses, sans mélanger les volumes complets et l'échantillon de 100 coupes.
3. Version A : DDPM conditionnel qui prédit le bruit `ε` ajouté à l'image nette `x`.
4. Version B : même calendrier, mais le processus diffuse le résidu `r0 = x − y`, et la restauration est `x̂ = y + r̂0`.
5. Version C : même formulation que B, plus une perte de contours de Sobel pondérée par `λ`.
6. Choisir le checkpoint sur la perte de validation, et ne lire le test qu'après ce choix.

Le choix final sur le test **n'a pas été exécuté** (partie 7 et partie 10).

## 1.4 Principe du débruitage LDCT simulé

La chaîne, du pixel DICOM à la paire d'apprentissage, est la suivante.

1. Unités Hounsfield lues, pas inventées : `HU = SV × RescaleSlope + RescaleIntercept`.
2. Fenêtre fixe `[-1000, 1000]` HU, puis `x = (HU_fenêtré + 1000) / 2000`.
3. Réduction bilinéaire 512 × 512 → 256 × 256. Les 32 073 coupes indexées sont toutes d'origine 512 × 512 (partie 2.3).
4. Retour vers une intégrale approchée, Radon à 360 angles, Poisson, logarithme avec plancher à 1 compte, FBP rampe, retour dans la même fenêtre, clip `[0, 1]`.
5. Le réseau ne voit pas le sinogramme. Il voit le patch net `x` et le patch dégradé `y`.

## 1.5 Architecture de la solution

Trois variantes partagent le même U-Net conditionnel (2 canaux d'entrée, 1 canal de sortie, 5 908 321 paramètres). Elles diffèrent par la grandeur diffusée et par la perte.

| Version | Grandeur diffusée | Cible du réseau | Restauration | Perte |
|---|---|---|---|---|
| A | `x_t` construit depuis `x` | `ε_θ(x_t, y, t)` | `x̂` déduit de `ε_θ`, clip `[0, 1]` | MSE sur `ε` |
| B | `r_t` construit depuis `r0 = x − y` | `ε_θ(r_t, y, t)` | `x̂ = clip(y + r̂0, 0, 1)` | MSE sur `ε` |
| C | identique à B | identique à B | identique à B à l'inférence | `L_diff + λ L_Sobel`, `λ = 0.01` |

Le conditionnement est la concaténation de canaux : l'image bruitée du processus et `y`. Le pas `t` entre par un embedding sinusoïdal de dimension 128.

## 1.6 Pile technique constatée sur cette machine

Contrôle exécuté pendant l'audit.

| Élément | Valeur mesurée |
|---|---|
| Système | Windows 10.0.22631 (`platform.platform()` : `Windows-10-10.0.22631-SP0`) |
| Python | 3.11.9 |
| PyTorch local | `2.13.0+cpu` |
| CUDA dans ce PyTorch | `torch.cuda.is_available() = False`, `torch.version.cuda = None` |
| NumPy | 2.4.6 |
| pydicom | 3.0.2 |
| scikit-image | 0.26.0 |
| SciPy | 1.17.1 |
| PyYAML | 6.0.3 |
| Pillow | 12.3.0 |
| Matplotlib | 3.11.2 |

`F:\MedRestore_Gen\requirements.txt` ne fixe que NumPy, pydicom, Pillow et Matplotlib. PyTorch n'y figure pas. `requirements-cloud.txt` exclut aussi PyTorch, qui s'installe à part (`F:\MedRestore_Gen\docs\CLOUD_GPU_SETUP.md`).

Le checkpoint Version B a été **enregistré** avec une autre construction : `torch` stocké dans le fichier = `2.14.1+cu130` (partie 5). Ce n'est pas l'installation locale.

## 1.7 Organisation des dossiers

| Chemin | Rôle vérifié |
|---|---|
| `F:\MedRestore_Gen\data\raw` | 99 dossiers patients et `catalogue_series.csv` |
| `F:\MedRestore_Gen\data\processed` | 99 volumes `.npy` et 99 `.meta.json` |
| `F:\MedRestore_Gen\data\splits` | `train.txt`, `validation.txt`, `test.txt`, `protocole.json` |
| `F:\MedRestore_Gen\data\tmp_zip` | dossier présent, 0 fichier au moment de l'audit |
| `F:\MedRestore_Gen\medrestore` | extraction DICOM, simulation, génération des paires |
| `F:\MedRestore_Gen\src\partie_c` | code des versions A, B et C |
| `F:\MedRestore_Gen\configs` | YAML A, A cloud, A Colab, B, C |
| `F:\MedRestore_Gen\config\bruit.json` | paramètres du prototype une coupe |
| `F:\MedRestore_Gen\notebooks` | 9 notebooks |
| `F:\MedRestore_Gen\outputs` | figures, paires, métriques, checkpoints |
| `F:\MedRestore_Gen\scripts\cloud` | scripts Kaggle / GPU distant |
| `F:\MedRestore_Gen\docs` | méthode B, méthode C, note GPU |
| `F:\MedRestore_Gen\secrets` | `kaggle.json` (66 octets, non ouvert) et `LISEZMOI.txt` |
| `F:\MedRestore_Gen\temp` | brouillons, copies, tests locaux ; non utilisés comme source principale |

Il n'existe pas de dossier `outputs\cloud\version_a`.

### Conclusion de la partie 1

Le dépôt implémente un problème de débruitage sur basse dose **simulée**, pas sur des acquisitions LDCT cliniques appariées. Les trois versions sont séparées dans le code. Seule la Version B possède un poids d'entraînement sur ce disque, et cet entraînement n'est pas accompagné de son journal.

---

# 2. Préparation et prétraitement

**Statut global de la Partie A données : Réalisé et vérifié** pour les 99 volumes thorax, la fenêtre HU, la forme NPY et la partition. **LIDC-IDRI : Non commencé** comme source de pixels.

## 2.1 Jeu TCIA, comptes DICOM, données manquantes, LIDC-IDRI

### Catalogue

`F:\MedRestore_Gen\data\raw\catalogue_series.csv`, relu pendant l'audit (encodage UTF-8 avec BOM).

| Quantité | Valeur |
|---|---|
| Lignes de séries | 698 |
| `PatientID` distincts | 200 |
| `selectionnee = oui` | 99 |
| `selectionnee = non` | 599 |
| Somme de `ImageCount` des 99 séries retenues | 32 073 |
| Description des séries retenues | `Full Dose Images` pour les 99 |
| `BodyPartExamined` des séries retenues | `CHEST` pour les 99 |

Motifs du catalogue complet (toutes séries, pas seulement les retenues) :

| Motif | Séries |
|---|---|
| projection | 398 |
| faible_dose | 100 |
| thorax_pleine_dose | 99 |
| foie_pleine_dose | 100 |
| autre | 1 |

Les projections, la faible dose et le foie sont dans le catalogue. Ils ne sont pas les séries retenues.

### Fichiers sur le disque

| Contrôle | Résultat de cet audit |
|---|---|
| Dossiers patients dans `data\raw` | 99 |
| Fichiers `.dcm` | 32 073 |
| Disposition | 75 patients à plat, 24 patients avec un sous-dossier `dicom` |
| Volumes `data\processed\*.npy` | 99 |
| Sidecars `*.meta.json` | 99 |
| Patients du split sans NPY | aucun |
| NPY hors split | aucun |

Le compte DICOM relu (32 073) est égal à la somme `ImageCount` des 99 séries `Full Dose Images`, et au champ `coupes_dicom_valides` de `F:\MedRestore_Gen\outputs\rapports\rapport_verification.json` (ligne 110), daté `2026-12-02T07:15:12+00:00`.

`F:\MedRestore_Gen\outputs\rapports\index_coupes.csv` : 32 073 lignes de coupes (32 074 lignes fichier, en-tête compris). Répartition `partition` : train 22 407, validation 4 850, test 4 816. Somme 32 073.

Le journal `F:\MedRestore_Gen\outputs\logs\journal.txt` enregistre, le `2026-12-01T23:12:27+00:00` : « Catalogue LDCT : 698 séries, 99 thorax pleine dose. » La clôture du `2026-12-02T07:15:12+00:00` dit : « Livrables écrits. Statut terminee. Validés 99/99. Échecs aucun. »

### Données manquantes

- Aucun des 99 patients retenus n'est absent du NPY ni du DICOM au moment de cet audit.
- Les 101 autres `PatientID` du catalogue (200 − 99) n'ont pas de dossier dans `data\raw`.
- Les séries foie, faible dose et projections ne sont pas matérialisées en plus des 32 073 DICOM.
- Le code documente un accès tête / dbGaP non obtenu (`TEXTE_ACCES_TETE`, `donnees_partition.py`, lignes 83-92). Aucune série tête n'a été comptée parmi les DICOM présents.
- `data\tmp_zip` est vide. Les ZIP de téléchargement des patients déjà décrits dans les métadonnées sont marqués supprimés (exemple C219, partie 2.2).

### LIDC-IDRI

`COLLECTION_LIDC = "LIDC-IDRI"` est un repli, appelé seulement si le thorax LDCT est inaccessible (`donnees_partition.py`, lignes 66-67 et 1881-1887).

Le journal, trois fois (`2026-12-01T23:12:30`, `23:13:18`, `23:45:57` UTC), contient : « Contrôle LIDC sans téléchargement : LIDC-IDRI-0001 ImageCount=133 telecharge=False ».

Aucun dossier `LIDC-IDRI-*` n'est dans `data\raw`. Les 99 dossiers suivent le préfixe `C`. **Statut LIDC-IDRI : Non commencé** comme source de pixels. Le contrôle de joignabilité, lui, a été journalisé.

## 2.2 Scripts d'extraction, conversion HU, organisation

Script principal : `F:\MedRestore_Gen\medrestore\donnees_partition.py`.  
Notebook d'appel, sans sortie enregistrée : `F:\MedRestore_Gen\notebooks\01_donnees_et_partition.ipynb` (1 cellule de code, `execution_count` vide).  
Vérificateur : `F:\MedRestore_Gen\medrestore\verifier_partie_a.py`.

Conversion, lignes 446-453 :

```text
HU = valeur_stockée × RescaleSlope + RescaleIntercept
```

`RescaleSlope` ou `RescaleIntercept` absent entraîne un refus (lignes 521-522). L'intercept −1024 n'est pas imposé par défaut ; il est lu. Sur C219, la métadonnée donne `pente = 1.0` et `intercept = -1024.0`, et `ecart_hu_pydicom_max = 0.0`.

Organisation d'un patient retenu :

- DICOM : `F:\MedRestore_Gen\data\raw\<ID>\*.dcm` ou `...\dicom\*.dcm` ;
- volume : `F:\MedRestore_Gen\data\processed\<ID>.npy` ;
- sidecar : `F:\MedRestore_Gen\data\processed\<ID>.meta.json`.

Exemple relu, `C219.meta.json` (scalaire de tête, pas une statistique de cohorte) :

| Champ | Valeur |
|---|---|
| `patient_id` | C219 |
| `partition` | train |
| `image_count_api` / `dicom_ct_lus` / `coupes_enregistrees` | 344 / 344 / 344 |
| `coupes_ecartees_non_axiales` | 0 |
| `dtype_npy` | float32 |
| `hu_min` / `hu_max` / `hu_moyenne` | −1024.0 / 1709.0 / −471.49693574461827 |
| `fraction_sous_fenetre` | 0.10673726991165516 |
| `fraction_sur_fenetre` | 0.0010625151700751727 |
| `constructeur` / `noyau` | Siemens Healthcare / B50f |
| `lignes_origine` / `colonnes_origine` | 512 / 512 |
| `transfer_syntax` | 1.2.840.10008.1.2.1 |
| `zip_supprime` / `brut_conserve` | true / true |
| `sha256_npy` | `933fdadccf3450a081a74d0d697748f49da2a67f6037110f9974b9f341b0b22b` |

La première ligne d'index de C219 pointe vers `F:\MedRestore_Gen\data\raw\C219\00000340.dcm`, instance 344, `position_z_mm = -366.85`, espacement natif 0.703125 mm, espacement après redimensionnement 1.40625 mm. Les 344 coupes de ce sidecar sont en 512 × 512.

Les minima et maxima HU de cohorte **ne sont pas recalculés** dans cet audit. Seuls quatre volumes ont été parcourus voxel à voxel (partie 2.3).

## 2.3 Fenêtre, formules, 512 vers 256, formats

Constantes, `donnees_partition.py` lignes 70-77 :

- `BORNE_HU_MAX = 1000.0` (la borne basse utilisée par `fenetrer_hu` est `BORNE_HU_MIN`, et les formules écrites plus bas fixent la fenêtre à −1000) ;
- `TAILLE_IMAGE = 256` ;
- empreinte de recette : `v1-hu-fenetre-1000-1000-norm-256`.

Formules codées (lignes 456-470) :

\[
HU_{w} = \mathrm{clip}(HU,\ -1000,\ 1000)
\]

\[
x = \frac{HU_{w} + 1000}{2000} = \frac{HU_{w} - (-1000)}{2000}
\]

La fenêtre n'est pas recalculée au min/max de la coupe. Le redimensionnement est bilinéaire Pillow, mode flottant `F`, sans passage en 8 bits (`redimensionner_256`, lignes 473-484). Le sidecar C219 le dit explicitement : le passage 512 vers 256 perd de l'information spatiale.

**Contrôle d'origine sur toute la cohorte.** Dans `index_coupes.csv`, les 32 073 lignes ont `lignes_origine × colonnes_origine = 512 × 512`. Aucune autre taille native n'apparaît.

**Contrôle d'en-tête NPY sur les 99 volumes** (lecture de l'en-tête, sans charger les pixels) :

| Contrôle | Résultat |
|---|---|
| Fichiers | 99 / 99 |
| `dtype` little-endian float32 (`<f4`) | 99 / 99 |
| Forme `(N, 256, 256)`, ordre C | 99 / 99 |
| Taille fichier = en-tête + `N × 256 × 256 × 4` | 99 / 99 |
| `N` minimum / maximum | 229 / 396 |
| Somme des `N` | 32 073 |

**Contrôle voxel de cet audit** (`mmap`, volume entier) :

| Fichier | Forme | min | max | moyenne | fini | fraction hors `[0, 1]` |
|---|---|---|---|---|---|---|
| `data\processed\C219.npy` | 344 × 256 × 256 | 0 | 1 | 0.2651804983615875 | oui | 0 |
| `data\processed\C158.npy` | 363 × 256 × 256 | 0 | 1 | 0.23462927341461182 | oui | 0 |
| `data\processed\C001.npy` | 314 × 256 × 256 | 0 | 1 | 0.24571456015110016 | oui | 0 |
| `data\processed\C012.npy` | 351 × 256 × 256 | 0 | 1 | 0.21071170270442963 | oui | 0 |

C219 est train, C158 est train exclu des paires, C001 est validation, C012 est test. Ce n'est pas un balayage des 99 volumes. Le rapport du 2 décembre 2026 déclare un contrôle d'en-tête, pas une relecture de tous les voxels (`rapport_verification.json`, champ `controle`).

C158, coupes 0 à 6, relues ici :

| Index | min | max | écart-type | fraction de zéros |
|---|---|---|---|---|
| 0 à 4 | 0 | 0 | 0 | 1 |
| 5 | 0 | 0.0010000000474974513 | 1.8919610738521442e-05 | 0.9958038330078125 |
| 6 | 0 | 0.02388281375169754 | 0.0009711267193779349 | 0.9629974365234375 |

Cela confirme le constat déjà écrit dans `F:\MedRestore_Gen\outputs\partie_b\paires\rapports\anomalie_C158.md` : les premières coupes sont de l'air dans la fenêtre (valeur 0).

## 2.4 Visualisations de contrôle qualité

`F:\MedRestore_Gen\outputs\figures` contient **199 PNG**, répartis ainsi par cet audit :

| Motif de nom | Nombre |
|---|---|
| `*_avant_apres.png` | 99 |
| `*_histogramme_hu.png` | 99 |
| `cohorte_volumes_normalises.png` | 1 |

Le rapport du 2 décembre 2026 pointe la planche de cohorte (`rapport_verification.json`, champ `figure_cohorte`). Ces figures décrivent le prétraitement. Elles ne décrivent pas un débruitage par réseau.

## 2.5 Partition train / validation / test, graine, fuite

Fichiers, horodatage interne `2026-12-01T20:44:43+00:00`, graine 42 :

- `F:\MedRestore_Gen\data\splits\protocole.json`
- `F:\MedRestore_Gen\data\splits\train.txt` (69 lignes)
- `F:\MedRestore_Gen\data\splits\validation.txt` (15 lignes)
- `F:\MedRestore_Gen\data\splits\test.txt` (15 lignes)

| Split | Effectif du protocole | Effectif relu | Proportion visée dans le code |
|---|---|---|---|
| train | 69 | 69 | 0.70 |
| validation | 15 | 15 | 0.15 |
| test | 15 | 15 | 0.15 |

`GRAINE_PARTITION = 42` (`donnees_partition.py`, ligne 72). Unité : le patient. Le journal du 1er décembre 2026 dit que la partition existante a été conservée, pas retirée.

Intersections recalculées pendant l'audit : **vides**. Union = les 99 identifiants qui ont un NPY. `patients_non_assignes` et `patients_absents_du_catalogue` sont des listes vides dans `protocole.json`.

C158 est dans `train.txt` et dans le bloc `train` de `protocole.json`. Il reste dans la partition de la Partie A. Il est exclu plus tard des paires (partie 3). Ce n'est pas une fuite vers le test : c'est un patient d'entraînement retiré de la génération de bruit.

Listes intégrales, identiques entre les `.txt` et `protocole.json`.

**Test (15) :** C012, C166, C227, C031, C213, C257, C042, C067, C100, C111, C121, C290, C009, C049, C245.

**Validation (15) :** C001, C293, C174, C272, C162, C261, C095, C218, C249, C232, C189, C102, C099, C258, C295.

**Train (69) :** C219, C180, C267, C027, C115, C098, C002, C224, C050, C182, C238, C030, C160, C266, C158, C268, C155, C130, C193, C107, C170, C221, C141, C113, C246, C203, C280, C023, C125, C234, C186, C150, C140, C135, C296, C157, C252, C037, C124, C081, C128, C129, C070, C190, C175, C231, C021, C120, C241, C145, C004, C052, C126, C169, C202, C078, C179, C092, C016, C019, C077, C151, C181, C299, C072, C217, C137, C255, C074.

### Fuite vers les paquets d'entraînement

`F:\MedRestore_Gen\outputs\cloud_preparation\manifeste_train_validation.csv` : 256 lignes de données.

| Rôle | Lignes |
|---|---|
| clean, dose25, dose10 | 83 chacun, soit 249 volumes |
| metadonnee | 7 |

Patients des volumes : **83** (68 train + 15 validation). C158 absent. Intersection des patients de volumes avec `test.txt` : **vide**. Splits des lignes de volumes : train 204 lignes (68 × 3), validation 45 lignes (15 × 3).

Les 7 métadonnées ont un champ `patient` vide. Leurs chemins sont :

- `data/splits/train.txt`
- `data/splits/validation.txt`
- `data/splits/test.txt`
- `data/splits/protocole.json`
- `outputs/partie_b/bilan_global_dataset.csv`
- `outputs/partie_b/echantillon_100/manifeste_selection.csv`
- `outputs/partie_b/echantillon_100/manifeste_paires.csv`

Le manifeste d'entraînement **liste donc le fichier `test.txt`**. Il ne liste aucun volume de patient test. L'archive `F:\MedRestore_Gen\temp\medrestore_train_val.zip` (15 394 863 775 octets, horodatage fichier 12/12/2026 08:37:49) n'a pas été rouverte : cet audit ne confirme pas son contenu octet par octet.

`F:\MedRestore_Gen\outputs\cloud_preparation\manifeste_test_scelle.csv` : 45 volumes, 15 patients, rôles clean / dose25 / dose10 à parts égales. Aucun de ces patients n'est dans les volumes train+validation. L'archive `F:\MedRestore_Gen\outputs\cloud_preparation\envoi_test_scelle\medrestore_va_test_scelle.zip` pèse 2 048 930 396 octets (horodatage fichier 14/12/2026 19:58:48). Elle n'a pas été extraite.

Le rapport `F:\MedRestore_Gen\outputs\partie_c\version_a\rapport_entrainement_colab.md` (13 décembre 2026) écrit qu'aucune ligne de test n'est dans le paquet train+validation, et donne 2 048 923 264 octets pour le test scellé. Le CSV actuel contient la ligne métadonnée `test.txt`, et le ZIP de test actuellement sur le disque a une autre taille. Le CSV et la taille du ZIP du 14 décembre sont plus récents que ce rapport. Les volumes test restent absents du manifeste de volumes.

## 2.6 Tableau des opérations de prétraitement

| Étape | Opération | Fichiers | Statut |
|---|---|---|---|
| Catalogue NBIA | 698 séries, 99 `Full Dose Images` thorax retenues | `data\raw\catalogue_series.csv` | Réalisé et vérifié |
| Téléchargement DICOM | 32 073 fichiers, égaux à `ImageCount` | `data\raw\C*\*.dcm` | Réalisé et vérifié |
| Contrôle axial et LUT | formule HU, écart pydicom consigné par patient dans le sidecar | `*.meta.json`, `donnees_partition.py` | Réalisé et vérifié sur le code et sur C219 ; écarts de cohorte non réagrégés ici |
| Fenêtre et normalisation | clip HU `[-1000, 1000]`, division par 2000 | `donnees_partition.py` lignes 456-470 | Réalisé et vérifié |
| 512 → 256 | bilinéaire | même fichier, lignes 473-484 ; index 512 × 512 pour 32 073 coupes | Réalisé et vérifié |
| Écriture NPY | float32 `(N, 256, 256)` | 99 fichiers, 32 073 coupes | Réalisé et vérifié (en-têtes) ; voxels `[0, 1]` vérifiés sur 4 volumes |
| Figures QC | 99 avant/après, 99 histogrammes HU, 1 planche cohorte | `outputs\figures` | Réalisé et vérifié (comptage des noms) |
| Partition patient | graine 42, 69 / 15 / 15, intersections vides | `data\splits` | Réalisé et vérifié |
| LIDC-IDRI pixels | repli non déclenché | journal seulement | Non commencé |
| Séries foie, projections, faible dose | cataloguées, non retenues | catalogue | Non commencé comme données d'apprentissage |

### Conclusion de la partie 2

La cohorte utile de la Partie A est de **99 patients thorax pleine dose**, **32 073 coupes** float32 256 × 256, partition **69 / 15 / 15**, graine **42**, sans intersection de patients. C158 y est inclus, côté train. LIDC-IDRI n'a pas fourni de pixels. La fenêtre et le passage 512 → 256 sont ceux du code, et la taille native 512 est confirmée sur les 32 073 lignes d'index.

---

# 3. Création des données d'entraînement (Partie B)

**Statut du jeu de 98 patients : Réalisé et vérifié.**  
**Statut de la génération complète 99/99 en volumes entiers : Échoué ou abandonné**, remplacée par 34 volumes entiers et 64 échantillons.  
**Statut de C158 : En cours** comme décision scientifique ; la génération est arrêtée et le statut `EXCLU_EN_ATTENTE` est écrit.

## 3.1 Deux stocks qui ne doivent pas être mélangés

Le code de l'échantillon l'écrit dans l'en-tête de `F:\MedRestore_Gen\medrestore\generer_echantillon_100.py` : il n'écrit pas dans `paires\y`.

| Stock | Chemin | Patients | Forme relue | Coupes (somme des `N`) |
|---|---|---|---|---|
| Complet dose 25 | `outputs\partie_b\paires\y\dose25` | 34 | float32, 256 × 256, `N` variable | 11 011 |
| Complet dose 10 | `outputs\partie_b\paires\y\dose10` | 34 | identique | 11 011 |
| Échantillon dose 25 | `outputs\partie_b\echantillon_100\y\dose25` | 64 | `(100, 256, 256)` pour les 64 | 6 400 |
| Échantillon dose 10 | `outputs\partie_b\echantillon_100\y\dose10` | 64 | `(100, 256, 256)` pour les 64 | 6 400 |

Intersection des identifiants complet ∩ échantillon : **vide**. Les ensembles dose 25 et dose 10 sont égaux dans chaque stock. C158 est absent des quatre dossiers.

Total : **98 patients**, **17 411 coupes par dose**, **34 822 images simulées**.

`F:\MedRestore_Gen\outputs\partie_b\bilan_global_dataset.csv` : 98 lignes, toutes `aligne = oui`, C158 absent, sommes `paires_dose25 = paires_dose10 = 17411`.

| Groupe | Split | Patients |
|---|---|---|
| complet | train | 34 |
| echantillon | train | 34 |
| echantillon | validation | 15 |
| echantillon | test | 15 |

Les 34 volumes complets sont tous dans le train. Validation et test ne contiennent que des échantillons de 100 coupes. Patients d'apprentissage effectifs : 68, soit les 69 du `train.txt` moins C158.

## 3.2 Règle d'échantillonnage et doses

Indices, `generer_echantillon_100.py` ligne 307 :

```text
indices = unique(round(linspace(0, N-1, 100)))
```

`EXCLU = "C158"` (ligne 47). Doses `(25, 6750)` et `(10, 2700)` (ligne 48). Constantes d'attendu : 64 patients restants, 34 complets, 6 400 coupes sélectionnées.

`manifeste_selection.csv` : 6 435 lignes de données.

| `statut_controle` | Lignes | Motif |
|---|---|---|
| acceptee | 6 400 | vide |
| volume_complet_conserve | 34 | « deux npy finaux dans paires/y ; aucun fichier échantillon écrit » |
| exclu_en_attente | 1 (C158) | « EXCLU_EN_ATTENTE ; rien généré » |

Patients distincts dans ce manifeste : 99. `manifeste_paires.csv` : 12 800 lignes de données (6 400 × 2 doses).

`paires\index.csv` : 11 011 lignes de données, une par coupe des 34 volumes complets. En-tête relu : patient, index, split, schéma, espacements, graines `[42, id, index, dose]`, `N0_dose25 = 6750`, `N0_dose10 = 2700`, chemins `x`, `y` dose 25 et dose 10.

Fichiers partiels encore présents, 128 octets chacun, non comptés dans les 34 :

- `F:\MedRestore_Gen\outputs\partie_b\paires\y\dose25\C157.npy.part`
- `F:\MedRestore_Gen\outputs\partie_b\paires\y\dose10\C157.npy.part`

C157 possède par ailleurs un volume final dans le stock complet (il est dans les 34). Les `.part` sont des restes, pas des volumes.

## 3.3 Formules de simulation

Référence : `F:\MedRestore_Gen\medrestore\simuler_bruit.py`.

\[
N_0(25) = 6750,\qquad N_0(10) = 2700,\qquad N_{0,\mathrm{ref}} = 27000
\]

\[
HU = 2000\,x - 1000
\]

\[
\mu_{\mathrm{rel}} = \max(HU/1000 + 1,\ 0)
\]

\[
f = \mu_{\mathrm{rel}} \times 0{,}20\ \mathrm{cm}^{-1} \times \Delta_{\mathrm{cm}}
\]

`MU_EAU = 0.20` est commenté comme valeur ronde imposée, pas une calibration (lignes 58 et 295-306).

Bruit (`simuler_dose`, lignes 408-436) :

\[
\lambda = N_0 \exp(-p),\qquad \mathrm{comptes} \sim \mathrm{Poisson}(\lambda)
\]

\[
\tilde p = -\log\big(\max(\mathrm{comptes}, 1) / N_0\big)
\]

La graine est `SeedSequence([42, id_patient, index, code_dose])`. Elle dépend du code de dose, pas d'un second tirage libre.

Reconstruction (`reconstruire`, lignes 331-340) : `iradon`, filtre `ramp`, `output_size=256`, interpolation linéaire, `circle=False`, `preserve_range=True`, puis retour fenêtre et clip `[0, 1]`.

`config\bruit.json` fixe, pour la coupe prototype C219 index 172 : 360 angles de 0 à 180 degrés, `endpoint=false`, `circle=false`. Le champ `regle_circle` explique pourquoi le masque circulaire n'est pas appliqué (fraction extérieure au-dessus du seuil sur cette coupe).

Angles, `N0`, filtre rampe et clip sont repris dans `outputs\partie_b\rapport_metriques.json`, objet `parametres` (lignes 2-29).

## 3.4 C158

`F:\MedRestore_Gen\outputs\partie_b\paires\etat_generation.json`, champ daté `utc = 2026-12-08T08:34:45.215725+00:00` :

- `patients_exclus_en_attente.C158.statut = EXCLU_EN_ATTENTE` ;
- motif : exclu par `--exclure`, en attente de décision scientifique ;
- `patients_termines = 34`, `patients_attendus = 99`, `generation_complete_cohorte = false`, `statut = en_cours`.

Ce JSON décrit la génération des **volumes complets** au 8 décembre 2026. Il est antérieur à l'échantillon des 64 patients (journal de génération cité dans `echantillon_100\rapport_verification_partie_b.json` : début `2026-12-10T19:28:42.199830+00:00`, fin `2026-12-11T00:21:07.209448+00:00`, durée 17 545.01 s). Pour le jeu final de 98 patients, `bilan_global_dataset.csv` et les quatre dossiers NPY sont plus récents et plus fiables que `etat_generation.json`.

L'anomalie est physique au sens du contrôle : les coupes 0 à 4 de C158 sont constantes et nulles, la FBP sans bruit est constante, la corrélation centrée vaut NaN. Le contrôle n'a pas été désactivé. **Aucune décision de réinclusion ou d'exclusion définitive de ces coupes n'est enregistrée au-delà de `EXCLU_EN_ATTENTE`.**

## 3.5 Contrôle voxel des doses (échantillon de cet audit)

| Fichier | Forme | min | max | moyenne | hors `[0, 1]` |
|---|---|---|---|---|---|
| `paires\y\dose25\C219.npy` | 344 × 256 × 256 | 0 | 1 | 0.2713504433631897 | 0 |
| `paires\y\dose10\C219.npy` | 344 × 256 × 256 | 0 | 1 | 0.2779286801815033 | 0 |
| `echantillon_100\y\dose25\C009.npy` | 100 × 256 × 256 | 0 | 1 | 0.28333476185798645 | 0 |
| `echantillon_100\y\dose10\C009.npy` | 100 × 256 × 256 | 0 | 1 | 0.29096725583076477 | 0 |

`rapport_metriques.json`, objet `couverture.voxels_hors_0_1`, déclare 0 voxel hors `[0, 1]` pour clean, dose25 et dose10 sur les 17 411 coupes alignées. Ce passage est daté par l'horodatage du fichier (11/12/2026 02:40:03) et par `duree_passage_secondes = 879.937`. Cet audit n'a pas refait ce passage sur les 34 822 images.

## 3.6 Lignes de base PSNR, SSIM, RMSE

Ce sont des métriques **entre la coupe nette et la dose simulée**, avant tout réseau. `data_range = 1`. RMSE dans l'échelle normalisée, pas en HU.

Source de cohorte : `F:\MedRestore_Gen\outputs\partie_b\rapport_metriques.json`.  
Détail par coupe : `F:\MedRestore_Gen\outputs\partie_b\metriques_par_coupe.csv` (34 822 lignes de données ; colonnes `patient, groupe, split, indice_original, dose, psnr, ssim, rmse` ; dose25 17 411, dose10 17 411 ; complet 22 022 lignes, échantillon 12 800 lignes).

### Cohorte, 17 411 coupes par dose

| Dose | n | PSNR moyenne | PSNR médiane | PSNR écart-type | SSIM moyenne | RMSE moyenne |
|---|---|---|---|---|---|---|
| dose25 | 17411 | 23.28326837 | 23.87195897 | 3.89959447 | 0.415144 | 0.07600237 |
| dose10 | 17411 | 19.92669837 | 20.09254408 | 3.54524624 | 0.28894648 | 0.10947494 |

RMSE dose25 : médiane 0.06403273, min 0.00519297, max 0.20566962.  
RMSE dose10 : médiane 0.0989402, min 0.00808287, max 0.22767224.  
SSIM dose25 : min 0.09651658, max 0.917485.  
SSIM dose10 : min 0.07118647, max 0.81674934.

### Par split (toujours la dose contre le net, pas un réseau)

| Split | n | PSNR dose25 | PSNR dose10 | SSIM dose25 | SSIM dose10 | RMSE dose25 | RMSE dose10 |
|---|---|---|---|---|---|---|---|
| train | 14411 | 23.25913887 | 19.94677022 | 0.4151198 | 0.28973099 | 0.07656839 | 0.10942562 |
| validation | 1500 | 23.7774129 | 20.18418374 | 0.43405622 | 0.30051838 | 0.07016251 | 0.1055583 |
| test | 1500 | 23.02094401 | 19.476376 | 0.39646434 | 0.26983755 | 0.07640429 | 0.11386547 |

Les moyennes test sont la ligne de base à battre par un futur débruiteur sur ce split. Elles ne sont pas des scores de Version A ou B.

### Test de Wilcoxon

`rapport_metriques.json`, objet `wilcoxon_moyennes_patient`. Test bilatéral sur les **moyennes par patient**, dose 25 contre dose 10, sans correction de multiplicité, pas un test coupe par coupe.

| Périmètre | n patients | statistique PSNR, SSIM et RMSE | p-value |
|---|---|---|---|
| global | 98 | 0.0 | 8.33039747348591e-18 |
| complet | 34 | 0.0 | 1.1641532182693481e-10 |
| echantillon | 64 | 0.0 | 3.5254980732707397e-12 |
| train | 68 | 0.0 | 7.64105456650688e-13 |
| validation | 15 | 0.0 | 6.103515625e-05 |
| test | 15 | 0.0 | 6.103515625e-05 |

Différence moyenne de PSNR par patient (dose25 − dose10), global : 3.4256811. La statistique 0 signifie que, sur ces moyennes patient, la dose 25 % est au moins aussi bonne que la dose 10 % pour chaque patient du test de rangs tel qu'il a été calculé. Le fichier ne contient pas la liste des signes patient par patient ; la statistique 0.0 et les différences moyennes positives pour PSNR et SSIM, négatives pour RMSE, sont les chiffres écrits.

### Prototype une coupe, à ne pas confondre avec la cohorte

`F:\MedRestore_Gen\outputs\partie_b\prototype_C219_slice172\metriques.csv`, patient C219, index 172 seulement.

| Cas | N0 | PSNR | SSIM | RMSE |
|---|---|---|---|---|
| sans bruit | vide | 35.5557634322 | 0.963883226953 | 0.0166806061555 |
| dose 25 | 6750 | 25.305788438 | 0.547476670011 | 0.054288842 |
| dose 10 | 2700 | 21.7677981762 | 0.398298111381 | 0.0815849574168 |

`rmse_hu` de ce CSV vaut le RMSE normalisé multiplié par 2000 (colonne présente : 108.577684 HU à la dose 25 sur cette seule coupe).

## 3.7 Figures de la Partie B

| Dossier | PNG comptés |
|---|---|
| `outputs\partie_b\figures` | 8 |
| `outputs\partie_b\figures_analyse_bruit_20261208` | 8 |
| `outputs\partie_b\pilote\figures` | 6 |
| `outputs\partie_b\prototype_C219_slice172` | 11 |

Noms observés dans `outputs\partie_b\figures` : comparaisons de doses, histogrammes, cartes d'erreur, distributions et boîtes de PSNR et SSIM, synthèse. Les figures du 8 décembre 2026 portent sur C219 index 172 (sinogrammes et reconstructions). Ce ne sont pas des sorties de réseau.

## 3.8 Pipeline tel qu'il est sur le disque

1. Volumes nets Partie A, 99 patients.
2. Génération complète arrêtée à 34 patients train (`etat_generation.json` du 8 décembre 2026), C158 exclu.
3. Les 64 patients restants, hors C158 et hors les 34 complets, reçoivent 100 coupes × 2 doses dans `echantillon_100` (fin journalisée le 11 décembre 2026).
4. `bilan_global_dataset.csv` aligne les deux stocks.
5. `metriques_par_coupe.csv` et `rapport_metriques.json` mesurent la dose contre le net.
6. Les chargeurs A/B/C lisent le net dans `data\processed`, le complet dans `paires\y`, l'échantillon dans `echantillon_100\y` (`dataset.py` de chaque version). Le test est refusé hors usage `evaluation_finale`.

### Conclusion de la partie 3

Le jeu d'apprentissage existe : **98 patients, 17 411 coupes par dose**, deux stocks disjoints, C158 hors des NPY de paires, métriques de ligne de base écrites et recomptées au niveau des fichiers. La cohorte n'est pas 99/99 en paires. La ligne de base test, dose contre net, est un PSNR moyen de **23.02094401** (dose 25 %) et **19.476376** (dose 10 %) sur **1 500** coupes.

---

# 4. Version A

**Code, configuration et test de fumée : Réalisé et vérifié.**  
**Entraînement complet : Non commencé** sur ce disque.  
**Métriques de test d'un modèle entraîné : absentes.**

## 4.1 Rôle

Version de référence. Le processus diffuse la coupe nette. Le réseau prédit le bruit gaussien, pas le résidu. Fichiers : `F:\MedRestore_Gen\src\partie_c\version_a\`. Formulation nommée dans le code actuel : `version_a_epsilon` (`utils.py`, ligne 74).

## 4.2 U-Net

`unet.py`. Entrée : `concat(x_t, y)` soit 2 canaux (`forward`, lignes 133-136). Sortie : 1 canal, `ε`. Embedding temporel sinusoïdal de dimension 128, puis MLP vers `4 × 128`. Blocs résiduels GroupNorm + SiLU + convolution 3 × 3, injection du temps. Attention spatiale au goulot si `attention_au_goulot` est vrai. Initialisation Kaiming (convolutions) et Xavier (linéaires). Aucun poids préentraîné n'est chargé (docstring, lignes 1-7).

Configuration commune aux trois YAML A (`configs\version_a.yaml`, `version_a_cloud.yaml`, `version_a_colab.yaml`) :

| Hyperparamètre | Valeur |
|---|---|
| `canaux_base` | 32 |
| `multiplicateurs` | `[1, 2, 4, 4]` donc 32, 64, 128, 128 |
| `blocs_residuels` | 2 |
| `attention_au_goulot` | true |
| `dimension_temps` | 128 |
| `taille_image` / `taille_source` | 128 / 256 |
| Paramètres, test de fumée et checkpoints | 5 908 321, 228 tenseurs |

Le nombre 5 908 321 est dans `outputs\partie_c\version_a\smoke_test.json` (champ `parametres`) et a été recalculé par somme des `numel` des deux checkpoints locaux.

## 4.3 DDPM, bêta, alpha, perte, inverse, clip

`diffusion.py`.

\[
\beta_t = \mathrm{linspace}(10^{-4},\ 0{,}02,\ T=1000)
\]

\[
\alpha_t = 1 - \beta_t,\qquad \bar\alpha_t = \prod_{s=1}^{t} \alpha_s
\]

Valeurs mesurées par `verifier_equations` et copiées dans `smoke_test.json` :

| Quantité | Valeur |
|---|---|
| `beta_0` | 9.999999747378752e-05 |
| `beta_dernier` | 0.019999999552965164 |
| `alpha_bar_0` | 0.9998999834060669 |
| `alpha_bar_dernier` | 4.0358307160204276e-05 |

Processus direct (lignes 76-79) :

\[
x_t = \sqrt{\bar\alpha_t}\, x_0 + \sqrt{1-\bar\alpha_t}\,\epsilon
\]

Perte (lignes 91-97) :

\[
L = \mathrm{MSE}\big(\epsilon_\theta(x_t, y, t),\ \epsilon\big)
\]

`t` est tiré uniformément dans `{0, …, T-1}`. `ε` est gaussien standard. La prédiction du résidu `x − y` n'est pas implémentée dans ce fichier (docstring, lignes 3-6).

Reconstruction pendant l'inverse, avec `clip_x0: true` et `espace: image` (lignes 81-89) :

\[
\hat x_0 = \mathrm{clip}_{[0,1]}\left(\frac{x_t - \sqrt{1-\bar\alpha_t}\,\epsilon_\theta}{\sqrt{\bar\alpha_t}}\right)
\]

Le pas inverse DDPM (lignes 99-115) est la moyenne postérieure habituelle, plus un bruit gaussien tant que `t > 0`. L'échantillonnage complet part de `randn` de la forme de `y` et descend de `T-1` à 0 (lignes 117-124).

DDIM (lignes 127-146) : indices `linspace(0, T-1, pas)`, pas de bruit supplémentaire (`η = 0`). Ce n'est pas la procédure d'entraînement. `pas_ddim_figures: 50` dans les trois YAML.

Un calendrier cosinus est codé et n'est pas celui des YAML. Les YAML fixent `calendrier: lineaire`.

## 4.4 Configuration d'entraînement

| Réglage | `version_a.yaml` (local) | `version_a_cloud.yaml` | `version_a_colab.yaml` |
|---|---|---|---|
| graine | 42 | 42 | 42 |
| appareil | auto | cuda | cuda |
| batch | 1 | 4 | 4 |
| workers | 0 | 4 | 0 |
| époques / patience | 20 / 8 | 20 / 8 | 20 / 8 |
| optimiseur | AdamW, lr 1e-4, weight decay 0.01 | identique | identique |
| clip gradient | 1.0 | 1.0 | 1.0 |
| précision mixte | false | true, mode auto | true, mode auto |
| dossier de sortie | `outputs/partie_c/version_a` | `outputs/cloud/version_a` | `outputs/cloud/version_a` |

Les commentaires des YAML cloud et Colab disent que le lot, les workers et la précision ne changent pas la science, et que l'entraînement n'est pas lancé par le YAML seul : il faut `--entrainement-complet`.

Entraînement complet dans `train.py` : patchs aléatoires 128 × 128 sur le train (`aleatoire=True`, ligne 186), patchs centrés en validation (ligne 187). Le test est filtré hors de cet appel. Le meilleur checkpoint est celui de plus petite perte de bruit sur la validation, pas le PSNR (`train.py`, autour des lignes 337-341).

## 4.5 Checkpoints locaux : fumée, pas un modèle entraîné

Dossier : `F:\MedRestore_Gen\outputs\partie_c\version_a\checkpoints\`.  
Horodatages locaux : `dernier.pt` et `meilleur_precedent.pt` à 11/12/2026 23:39:14 ; `meilleur.pt` et `suivant.pt` à 11/12/2026 23:39:19. Taille de chacun : 71 163 105 octets.

`torch.load` sur CPU, pendant cet audit :

| Fichier | SHA-256 | époque | pas global | `meilleure_perte` | pas Adam | batch dans la config embarquée | précision mixte embarquée |
|---|---|---|---|---|---|---|---|
| `meilleur.pt` | `CD6A1FE21BA1C8681990A0659F052410C53328B32F33C59666BF581FBED7CB32` | 0 | 4 | 0.2650136947631836 | 3 | 1 | false |
| `dernier.pt` | `93DF5CAAD72410B7C9151765C98B7CA0C38BAD940CC3C2612F7674DA9FD6FB93` | 0 | 3 | 1.2650136947631836 | 3 | 1 | false |

SHA-256 : `suivant.pt` = `meilleur.pt`, et `meilleur_precedent.pt` = `dernier.pt`.

Les clés présentes sont seulement : `configuration`, `epoque`, `graine`, `meilleure_perte`, `modele`, `optimiseur`, `pas_global`. Il n'y a **pas** de champ `marque`, `schema`, `formulation` ni `torch` dans ces fichiers. Le code actuel de `utils.py` écrirait ces champs. `utils.py` a été modifié après ces checkpoints (horodatage fichier 13/12/2026 22:03:15). Le chargeur actuel refuse un checkpoint sans schéma compatible et traite ce cas comme une fumée antérieure.

Le lien avec `smoke_test.json` (écrit le 11/12/2026 23:39:24, `entrainement_complet: false`) est numérique :

- les trois pertes de pas sont 1.621748685836792, 1.415692925453186, 1.2650136947631836 ;
- `dernier.pt` stocke exactement la troisième, 1.2650136947631836, au pas 3 ;
- `train.py` lignes 468-477 sauve ensuite `suivant.pt` avec `meilleure_perte = min(pertes) - 1`, soit 0.2650136947631836, au pas global 4, après avoir restauré l'optimiseur du pas 3 ;
- le pas Adam relevé vaut 3, cohérent avec cette restauration.

La config embarquée a `batch: 1` et `precision_mixte: false`, donc `version_a.yaml`, pas le YAML Colab (`batch: 4`, précision mixte). **Ce `meilleur.pt` n'est pas un entraînement Colab.**

`outputs\cloud\version_a` est absent. Aucun `historique_validation.csv` Version A n'a été trouvé. `outputs\cloud_preparation\essai_technique\dernier.pt` (12/12/2026 08:11:57, 71 168 930 octets) est un autre essai : `marque = essai_technique`, `formulation = version_a_epsilon`, époque 0, pas global 1, perte 1.9030694961547852, torch `2.13.0+cpu`. `test_technique.json` confirme `entrainement_complet: false` et `cuda_disponible: false`.

## 4.6 Résultats vérifiables

Uniquement le test de fumée, réseau presque non entraîné, images 128 × 128, CPU.

| Mesure | Valeur dans `smoke_test.json` |
|---|---|
| Appareil | cpu, `cuda: false` |
| Coupes index / train / validation | 17411 / 14411 / 1500 |
| Patients train / validation / test non chargés | 68 / 15 / 15 |
| PSNR / SSIM / RMSE, DDPM court à 8 pas | 7.2022435026104334 / 0.005751150067186689 / 0.4364030957221985 |
| PSNR / SSIM / RMSE, DDIM 4 pas sur un calendrier T = 1000 | 7.558416916051305 / 0.00366514092647624 / 0.41886991262435913 |
| Figure | `outputs\partie_c\version_a\figures\fumee_clean_bruitee_restauree.png` |

Ces PSNR décrivent un réseau de fumée. Ils ne sont pas une performance de débruitage.

Le rapport `rapport_entrainement_colab.md` (13 décembre 2026) dit : époques réalisées aucune, `meilleur.pt` d'entraînement absent, test non évalué, aucune session Colab ouverte depuis la machine. Les notebooks `MedRestore_Version_A_Colab.ipynb` (17 cellules de code) et `MedRestore_Version_A_Colab_FIXED.ipynb` (16 cellules de code) n'ont **aucune** sortie d'exécution enregistrée. Aucun fichier plus récent ne vient contredire ce rapport pour la Version A.

## 4.7 Recherche des chiffres 24.0337 et 18.9774

Une recherche sur le dépôt des chaînes `24.0337` et `18.9774` ne renvoie **aucune** occurrence. Elles sont **absentes**. Elles ne coïncident pas non plus avec les moyennes de ligne de base du test (23.02094401 et 19.476376). Il n'existe donc pas, sur ce disque, de PSNR test Version A à 24.0337 ni de PSNR test Version B à 18.9774.

### Conclusion de la partie 4

La Version A est spécifiée et le test de fumée du 11 décembre 2026 est chiffré. L'entraînement de 20 époques n'a pas laissé de checkpoint, de courbe ni de métrique de test. Le fichier nommé `meilleur.pt` sous `outputs\partie_c\version_a\checkpoints` est l'artefact de fumée d'époque 0.

---

# 5. Version B

**Code et tests CPU : Réalisé et vérifié.**  
**Poids d'un entraînement de 9 époques : Réalisé mais non vérifiable actuellement** (le fichier de poids est vérifié ; le journal d'époques et le nom du GPU sont absents).  
**Époques 10 à 20 : non attestées.**  
**Évaluation test : Non commencé.**

## 5.1 Pourquoi un résidu

`F:\MedRestore_Gen\docs\version_b_methodology.md` et `src\partie_c\version_b\diffusion.py`. L'image dégradée `y` contient déjà l'anatomie. Le résidu observé est la correction :

\[
r_0 = x - y
\]

Le réseau ne prédit pas `r0`. Il prédit le bruit du processus de diffusion appliqué à `r0`. La méthode écrite le 14 décembre 2026 à 09:30 dit qu'aucun entraînement B n'avait été lancé. Cette phrase est **antérieure** au checkpoint du 15 décembre 2026 à 04:29:09. Le checkpoint est la source la plus récente pour l'existence des poids. Le document de méthode n'a pas été mis à jour après le retour des poids. `outputs\cloud\version_b\checkpoints\LISEZMOI.txt` (14/12/2026 09:16) dit encore qu'aucun modèle n'a été entraîné : même décalage.

## 5.2 Équations réellement codées

`diffusion.py`, classe `DiffusionResiduelle`.

\[
r_t = \sqrt{\bar\alpha_t}\, r_0 + \sqrt{1-\bar\alpha_t}\,\epsilon
\]

\[
L = \mathrm{MSE}\big(\epsilon_\theta(r_t, y, t),\ \epsilon\big)
\]

Si `r0` est fourni par le chargeur, il est utilisé tel quel et `x` n'entre pas dans la MSE (lignes 113-131). Le chargeur calcule `r0 = x0 - y` **après** le même patch 128 × 128 sur `x` et sur `y` (`dataset.py`, lignes 199-208).

À l'échantillonnage (lignes 101-111 et 162-166) :

\[
\hat r_0 = \mathrm{clip}_{[-1,\ 1]}\left(\frac{r_t - \sqrt{1-\bar\alpha_t}\,\epsilon_\theta}{\sqrt{\bar\alpha_t}}\right)
\]

\[
\hat x = \mathrm{clip}_{[0,\ 1]}(y + \hat r_0)
\]

`clip_r0: true` et `borne_r0: 1.0` viennent de `configs\version_b.yaml`. Le clip de `r0` n'est pas appliqué dans la perte d'entraînement : `predire_r0` n'est appelé que dans le pas inverse et dans DDIM. Le clip de `x̂` dans `[0, 1]` est appliqué à la fin de `echantillonner` et de `echantillonner_ddim`.

Le calendrier est celui de A : T = 1000, linéaire, bêta de 1e-4 à 0.02. Les mêmes `alpha_bar` sont recopiés dans `outputs\cloud\version_b\logs\tests_cpu.json`.

U-Net : `model.py`, classe `UNetResiduelConditionnel`. Entrée `concat(r_t, y)`, sortie `ε`. Même capacité que A. Le docstring dit qu'aucun poids de A n'est chargé. **5 908 321 paramètres, 228 tenseurs**, confirmés par `tests_cpu.json` et par le checkpoint.

## 5.3 Entraînement, FP16, GradScaler

`configs\version_b.yaml` : graine 42, batch 4, workers 0, 20 époques, patience 8, AdamW lr 1e-4, weight decay 0.01, clip de gradient 1.0, `precision_mixte: true`, `precision_mode: auto`, `bf16_materiel_seulement: true`, `pas_ddim_figures: 50`, dossier `outputs/cloud/version_b`.

`train.py`, `choisir_precision` (lignes 112-131) : sur CPU la précision mixte est coupée ; en `auto`, le BF16 n'est pris que s'il est matériel ; sinon FP16 et `GradScaler`. Le scaler n'est pas créé pour le BF16.

`pas_apprentissage` (lignes 166-203) envoie `y` et `r0` sur l'appareil. `x0` reste sur le tenseur d'origine. Comme `r0` est passé à `perte`, `x0` n'est pas lu pour la MSE. Ce n'est pas une substitution de cible. Ce serait une erreur seulement si `r0` était omis et que `x0` devait être combiné à `y` sur le GPU.

Patchs : aléatoires à l'entraînement (ligne 254), centrés en validation (ligne 255).

Le critère de `meilleur.pt` est la perte de validation `perte_toutes` (MSE sur `ε`, 32 lots), pas le PSNR. Le PSNR et le RMSE de suivi portent sur 4 patchs centrés par dose, DDIM 50 pas, et seraient écrits dans `historique_validation.csv`. Le SSIM n'est pas dans ce suivi (`metriques_simples`, lignes 225-230). Le SSIM n'apparaît que dans `evaluer.py`, qui n'a pas été exécuté.

Contrôle CPU du 14 décembre 2026, `tests_cpu.json`, `entrainement_lance: false` :

| Contrôle | Valeur |
|---|---|
| Perte sur un lot de 4, cible `ε` | 1.5852149724960327 |
| MSE prédiction contre `r0`, déclarée non utilisée | 0.6163443326950073 |
| `perte_egale_mse_residu` | false |
| Erreur max de `y + r0` et de `reconstruire` | 5.960464477539063e-08 |

La cible entraînée sur CPU était bien `ε`, pas `r0`.

## 5.4 Analyse de `meilleur.pt`

Fichier : `F:\MedRestore_Gen\outputs\cloud\version_b\checkpoints\meilleur.pt`  
Taille : 71 201 061 octets.  
Horodatage local : 2026-12-15 04:29:09.  
SHA-256 relu pendant cet audit : `41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5`.

Ce SHA est celui attendu par `evaluer.py` ligne 41. Il coïncide avec la lecture. Le chargement n'a pas modifié le fichier (lecture seule, `map_location="cpu"`).

| Champ | Valeur dans le checkpoint |
|---|---|
| `schema` | 1 |
| `formulation` | `version_b_epsilon_residuel` |
| `marque` | `entrainement` |
| `epoque` | 9 |
| `pas_global` | 64854 |
| `lots_faits_dans_epoque` | 0 |
| `graine` | 42 |
| `meilleure_perte` | 0.003254693758066196 |
| `sans_progres` | 0 |
| `cible_ddpm` | epsilon |
| `cible_residuelle` | `r0 = x - y` |
| `reconstruction` | `x_hat = y + r_hat_0` |
| `empreinte` | `7108c3bdf83991f9b9770dec47ae2a3b2d2683adce11052f05db7670cda199d6` |
| `torch` | `2.14.1+cu130` |
| scaler | présent (`scaler` non nul) |
| `cuda_rng` | clé présente |
| paramètres / tenseurs | 5 908 321 / 228 |
| AdamW | lr 0.0001, weight decay 0.01, betas 0.9 et 0.999 |
| pas Adam, identique sur les 228 états | 64832 |
| config embarquée | batch 4, T 1000, linéaire, bêta 1e-4 à 0.02, clip r0, borne 1, 20 époques, précision mixte auto, `bf16_materiel_seulement` true, DDIM figures 50 |

`lots_faits_dans_epoque = 0` et `marque = entrainement` correspondent à la sauvegarde de fin d'époque dans `train.py` (remise à zéro du compteur puis `sauver_etat`, lignes 455-456), pas à une sauvegarde horaire en milieu d'époque.

`dernier.pt` est **absent**. `meilleur_precedent.pt` est **absent**. `historique_validation.csv`, `historique_train.csv` et `training_history.csv` sont **absents**. `evaluation_test` est **absent**. Aucun PNG sous `outputs\cloud\version_b`.

### Cohérence arithmétique du pas 64854

Le train effectif a 14 411 coupes (`smoke_test.json` Version A, même index). Le chargeur double les doses : 28 822 exemples. Batch 4, `drop_last` non activé dans `creer_chargeur` : 7 205 lots de 4 et 1 lot de 2, soit **7 206** lots par époque. `7206 × 9 = 64854`. Le pas global du checkpoint tombe donc exactement sur **9 époques complètes** du chargeur actuel, batch 4. C'est un contrôle de cohérence avec le code et l'index. Ce n'est pas un journal d'entraînement : le CSV d'époques est absent.

Le pas Adam vaut 64832, soit 22 de moins que `pas_global`. Le code incrémente `pas_global` après `pas_apprentissage`, et `GradScaler` peut ne pas appeler le pas d'optimiseur si le gradient n'est pas fini. **La cause des 22 pas n'est pas journalisée sur ce disque.** L'hypothèse GradScaler est compatible avec le code FP16 ; elle n'est pas démontrée.

`sans_progres = 0` signifie que l'époque 9 améliorait la meilleure perte au moment de cette sauvegarde. La patience est 8. Rien dans le fichier ne dit que l'arrêt précoce s'est déclenché. Rien ne dit non plus que les époques 10 à 20 ont eu lieu : sans `dernier.pt`, une suite éventuelle dont l'époque 9 serait restée la meilleure est **indiscernable** d'un arrêt après l'époque 9. Les deux lectures restent ouvertes.

La perte 0.003254693758066196 est une perte sur `ε`, pas un PSNR. Le test CPU non entraîné était à environ 1.585 sur un lot. Une perte d'ε aussi basse n'est pas, à elle seule, une qualité d'image (partie 6).

Le nom de carte GPU est **absent** du checkpoint. La présence de `cuda_rng` et de `torch 2.14.1+cu130` établit qu'un GPU CUDA a servi à l'enregistrement. Le notebook Colab exige une T4 ; cette exigence n'est pas une preuve que la T4 a été celle du run. Les notebooks `MedRestore_Version_B_Colab.ipynb` n'ont aucune sortie d'exécution enregistrée (19 cellules de code, compteur d'exécution vide).

## 5.5 Évaluation

`evaluer.py` refuse de démarrer sans `historique_validation.csv`, sans CUDA (`exiger_cuda`, lignes 372-377), et si la perte du checkpoint s'écarte de plus de 1e-4 du minimum de `perte_toutes`. Il exige aussi le SHA, l'époque 9 et le pas 64854. Le dossier prévu est `outputs\cloud\version_b\evaluation_test\`. Il n'existe pas.

Donc : **aucune PSNR, SSIM ou RMSE de restauration Version B n'est sur le disque.** Les chiffres 18.9774 et 24.0337 sont absents (partie 4.7).

## 5.6 Limites déjà visibles sans métrique de test

- Vingt époques étaient prévues ; neuf sont dans le meilleur fichier ; la suite n'est pas sur le disque.
- Le journal qui justifierait le choix du checkpoint manque, alors que l'évaluateur le réclame.
- Le suivi d'image pendant l'entraînement ne calcule pas le SSIM.
- L'évaluation prévue regarde des patchs centrés 128 × 128 en DDIM 50 pas, pas la coupe 256 × 256 en DDPM complet.
- L'environnement local est un PyTorch CPU 2.13, le fichier a été écrit avec PyTorch CUDA 2.14.1. La lecture des métadonnées a réussi. La reprise d'un entraînement n'a pas été testée, et elle n'était pas autorisée pour cet audit.

### Conclusion de la partie 5

Un checkpoint d'entraînement Version B, époque 9, pas 64854, perte de validation sur `ε` égale à 0.003254693758066196, SHA confirmé, est sur le disque. Il a été produit avec CUDA et un GradScaler. La courbe, le GPU exact, les époques éventuelles après 9, et toute métrique d'image sont absents. L'évaluation test n'a pas été lancée.

---

# 6. Comparaison scientifique A et B

## 6.1 Tableau

Légende de la colonne « Preuve » : **code** = lu dans les sources ; **fichier** = relu dans un artefact ; **absent** = pas sur le disque ; **annoncé seulement** = cité par une consigne extérieure au dépôt, sans fichier.

| Sujet | Version A | Version B | Preuve |
|---|---|---|---|
| Objectif d'apprentissage | prédire `ε` ajouté à `x` | prédire `ε` ajouté à `r0 = x − y` | code |
| Équation directe | `x_t = √ᾱ x + √(1−ᾱ) ε` | `r_t = √ᾱ r0 + √(1−ᾱ) ε` | code |
| Conditionnement | `concat(x_t, y)` | `concat(r_t, y)` | code |
| Architecture | U-Net, base 32, multiplicateurs 1-2-4-4, 2 blocs, attention au goulot, temps 128 | identique, classe séparée, poids non copiés depuis A | code |
| Paramètres | 5 908 321 | 5 908 321 | fichier (fumée A et checkpoint B) |
| Calendrier | linéaire, T = 1000, β de 1e-4 à 0.02 | identique | YAML et checkpoints |
| `ᾱ` extrêmes | 0.9998999834060669 et 4.0358307160204276e-05 | mêmes valeurs dans le test CPU | fichier |
| Pas DDIM prévus pour les figures | 50 | 50 | YAML |
| DDIM du test de fumée A | 4 pas, PSNR 7.558 | non applicable | fichier fumée |
| Perte | MSE(`ε_θ`, `ε`) | MSE(`ε_θ`, `ε`) | code |
| Clip | `x̂` dans `[0, 1]` si `clip_x0` | `r̂0` dans `[−1, 1]`, puis `x̂ = y + r̂0` dans `[0, 1]` | code et YAML |
| Précision du run réel | fumée locale : mixte désactivée, batch 1, CPU | checkpoint : mixte demandée, scaler présent, batch 4, torch `2.14.1+cu130` | fichier |
| Optimiseur | AdamW, lr 1e-4, weight decay 0.01, betas 0.9 / 0.999 dans l'état | identique dans l'état du checkpoint | fichier |
| Époques prévues | 20, patience 8 | 20, patience 8 | YAML |
| Époques réellement dans le meilleur fichier | 0, pas global 4, marque de schéma absente, perte 0.2650136947631836 | 9, pas global 64854, marque `entrainement`, perte ε 0.003254693758066196 | fichier |
| Checkpoint de reprise `dernier.pt` | présent, fumée | absent | fichier |
| Historique d'époques | absent | absent | fichier |
| PSNR / SSIM / RMSE de restauration sur le test | absents | absents | recherche sur le dépôt |
| PSNR 24.0337 (A) et 18.9774 (B) | absents | absents | recherche sur le dépôt |
| Ligne de base test, dose contre net, pas un modèle | PSNR 23.02094401 (dose25) et 19.476376 (dose10), n = 1500 | mêmes images, mêmes chiffres | `rapport_metriques.json` |
| Dose 25 et dose 10 dans l'entraînement | alternées, une entrée sur deux | identique | `dataset.py` |
| Patients test dans le chargeur d'apprentissage | refusés | refusés | code |

## 6.2 Ce qui est confirmé et ce qui est seulement annoncé

**Confirmé.** Les deux formulations sont codées comme ci-dessus. A n'a pas de modèle entraîné local. B a des poids d'époque 9 dont le SHA, la perte ε et le pas global ont été relus. Les lignes de base dose-contre-net existent. Les PSNR de fumée A, autour de 7.2, décrivent un réseau non entraîné.

**Annoncé seulement, et absent du disque.** Une comparaison chiffrée « A à 24.0337 de PSNR, B à 18.9774 ». Aucun fichier, notebook exécuté ou JSON d'évaluation ne contient ces deux nombres. Les notebooks Colab A et B n'ont pas de sorties sauvées. On ne peut pas dire, à partir de ce dépôt, que B est inférieur à A en PSNR.

## 6.3 Pourquoi B pourrait restituer moins bien que A

Trois niveaux, à ne pas mélanger.

### Erreurs de code confirmées

Aucune erreur qui entraînerait B sur `r0` au lieu de `ε` n'est présente dans `perte`. Le test CPU du 14 décembre 2026 montre deux nombres différents : 1.585 contre `ε`, 0.616 contre `r0`, et `perte_egale_mse_residu: false`.

Le fait que `x0` ne soit pas envoyé sur le GPU dans `pas_apprentissage` est réel (ligne 178) et sans effet sur la MSE tant que `r0` est fourni. Ce n'est pas une preuve de mauvais PSNR.

L'écart de 22 pas entre `pas_global` (64854) et le pas Adam (64832) est réel. Sa cause n'est pas dans un journal. Ce n'est pas, en l'état, une erreur démontrée de formulation.

### Écart de formulation, écrit dans le code, pas encore mesuré en qualité d'image

1. **La grandeur diffusée n'a pas la même échelle.** `x` vit dans `[0, 1]`. Le RMSE dose-contre-net est 0.076 (dose 25 %) et 0.109 (dose 10 %) sur 17 411 coupes : `r0 = x − y` est petit devant un bruit standard `N(0, I)`. Le même calendrier `β ∈ [1e-4, 0.02]` noie donc `r0` plus tôt que `x`.
2. **La perte sélectionne le checkpoint sur `ε`, pas sur l'image.** Pour un résidu petit, `r_t ≈ √(1−ᾱ) ε` sur une grande partie des `t`. Prédire `ε` peut donner une MSE très faible — la valeur 0.00325 du checkpoint est de cet ordre de grandeur, très en dessous du lot CPU non entraîné à 1.585 — tout en laissant une erreur amplifiée quand on divise par `√ᾱ` pour retrouver `r̂0`.
3. **La restauration ajoute le résidu à `y`.** Si `r̂0` est bruité, `x̂ = y + r̂0` peut être pire que l'identité `x̂ = y`. La Version A reconstruit l'image elle-même et la ramène dans `[0, 1]`. Les deux erreurs ne se propagent pas de la même façon.
4. **Le clip de `r̂0` à `[−1, 1]`** est cohérent avec des images dans `[0, 1]` (`x − y` ne sort pas de `[−1, 1]` si `x` et `y` y restent), mais il n'enseigne pas à la perte à respecter les contours.

### Hypothèses qui demandent une expérience

- DDIM à 50 pas contre le DDPM complet à 1000 pas.
- Patch central 128 × 128 contre la coupe 256 × 256.
- FP16 et les 22 pas d'optimiseur non expliqués.
- Arrêt à 9 époques sur 20, ou poursuite non rapatriée.
- Comparer B à l'identité `y`, pas seulement à un futur A, sur le même protocole.
- Recalibrer le calendrier sur l'échelle de `r0`, ou pondérer la perte par `t`. Aucun de ces essais n'est dans le dépôt.

### Conclusion de la partie 6

A et B ont la même capacité, le même calendrier et la même cible `ε`. Ils ne diffusent pas la même grandeur. Aucune comparaison de PSNR, SSIM ou RMSE entre un A entraîné et un B entraîné n'existe ici. L'infériorité éventuelle de B est une hypothèse de formulation, plus un dossier d'entraînement incomplet. Ce n'est pas un résultat expérimental de ce disque.

---

# 7. Protocole d'évaluation

**Statut : Non commencé** pour toute restauration par réseau sur le test.  
**Statut : Réalisé et vérifié** pour le protocole écrit et pour les métriques dose-contre-net de la Partie B.

## 7.1 Ce que le code ferait

`F:\MedRestore_Gen\src\partie_c\version_b\evaluer.py`.

Conditions de lancement, toutes inscrites dans le source :

1. `--evaluation-finale` (le module le dit dans sa docstring et les tests CPU de la Version C montrent le même refus sans drapeau).
2. CUDA obligatoire. Message prévu : l'évaluation n'est pas lancée sur CPU.
3. `historique_validation.csv` présent, avec colonne `perte_toutes`.
4. `meilleure_perte` du checkpoint égale au minimum de cette colonne, à 1e-4 près.
5. SHA-256, époque 9, pas 64854.
6. Patients exactement ceux de `test.txt` (15).
7. Usage du jeu : `evaluation_finale`.
8. Patchs **centrés** (`aleatoire=False`), taille 128.
9. Inférence : `echantillonner_ddim` avec `pas_ddim_figures` (50 dans le YAML).
10. Métriques après clip `[0, 1]`, `data_range = 1` : PSNR, SSIM, RMSE de `x̂` contre `x`, et les mêmes trois grandeurs de `y` contre `x`.
11. Écriture prévue : `outputs\cloud\version_b\evaluation_test\metriques_par_coupe.csv` et des planches PNG pour la coupe médiane de chaque patient.

Le SSIM de skimage et le PSNR utilisent `data_range=1` (`evaluer.py`, lignes 67-82). Le RMSE est la racine de la moyenne des carrés dans `[0, 1]`.

\[
\mathrm{PSNR} = 10 \log_{10} \frac{1}{\mathrm{MSE}},\qquad \mathrm{data\_range}=1
\]

La Version A a un `evaluer.py` et un `metrics.py` du même type (PSNR, SSIM, RMSE, clip `[0, 1]`). Aucune sortie de cet évaluateur n'est sur le disque.

La Version C calcule en plus une erreur de contours, et refuse un taux de faux contours si le paramètre `d` n'est pas fourni (`metrics.py`, mentionné par `tests_corrections_cpu.json` : `d_officiel: null`, `refus_sans_d: true`). Aucune valeur de `d` n'est fixée.

## 7.2 Ce qui a été mesuré

| Comparaison | Où | Statut |
|---|---|---|
| Dose simulée contre net, 98 patients | `rapport_metriques.json`, `metriques_par_coupe.csv` | Réalisé et vérifié |
| Aller-retour sans bruit et deux doses, une coupe C219 / 172 | `prototype_C219_slice172\metriques.csv` | Réalisé et vérifié, périmètre d'une coupe |
| Fumée Version A, DDPM 8 pas et DDIM 4 pas | `smoke_test.json` | Réalisé et vérifié, réseau non entraîné |
| Lot CPU Version B, perte ε | `tests_cpu.json` | Réalisé et vérifié, pas une restauration |
| DDIM 50 pas, Version C, réseau non entraîné, 4 patchs validation | `calibration_lambda\justification.md` : RMSE 0.38684090971946716, PSNR 8.25114111175974 | Réalisé et vérifié comme contrôle de code, explicitement pas une qualité |
| A entraîné contre B entraîné contre l'identité, sur le test | aucun fichier | Non commencé |

## 7.3 Visuels disponibles

Figures de données et de bruit : partie 2.4 et partie 3.7.  
Figure de réseau : une seule, la planche de fumée A.  
Figures d'évaluation B ou C : **aucune** (0 PNG sous `outputs\cloud\version_b` et sous `outputs\cloud\version_c`).

## 7.4 Limites du protocole, même une fois lancé

- Le test visé a 1 500 coupes par dose, toutes issues de l'échantillon de 100 coupes, pas des volumes complets.
- Les métriques prévues sont des patchs centraux 128 × 128, pas des coupes 256 × 256.
- L'inférence prévue est un DDIM à 50 pas, pas le DDPM à 1 000 pas.
- Le choix du checkpoint B est la MSE sur `ε`, sur 32 lots de validation, pas le PSNR de ces patchs.
- Sans le CSV de validation, le code d'évaluation s'arrête avant le test. C'est l'état actuel.
- Cette machine n'a pas CUDA dans PyTorch. L'évaluateur B refuserait de tourner ici même si le CSV revenait.

### Conclusion de la partie 7

Le protocole de test est écrit, verrouillé, et non exécuté. Les seuls grands tableaux chiffrés du dépôt comparent la dose simulée à l'image nette.

---

# 8. Environnement

## 8.1 Machine d'audit

Relevé du 15 décembre 2026, section 1.6. Python 3.11.9, PyTorch `2.13.0+cpu`, CUDA indisponible dans cette installation. Disque `F:` : total 255 387 680 768 octets, occupé 232 975 499 264 octets, libre 22 412 181 504 octets (environ 237.85 Gio, 216.97 Gio et 20.87 Gio).

Le 11 décembre 2026, `outputs\partie_c\audit_environnement.md` indiquait 39.64 Gio libres et une RAM d'environ 15.65 Gio. La RAM n'a pas été remesurée dans cet audit. L'espace libre actuel est plus bas que ce chiffre de décembre.

`nvidia-smi` n'a pas été relancé. L'indicateur utilisé est `torch.cuda.is_available() = False` pour l'interpréteur du dépôt.

## 8.2 Où les poids B ont été écrits

Le checkpoint B contient `torch = 2.14.1+cu130` et une clé `cuda_rng`. L'entraînement correspondant n'a pas eu lieu dans le PyTorch CPU local. Le nom du GPU est absent. Les notebooks Colab n'ont pas de sorties sauvées qui permettraient de lire un journal de session.

## 8.3 Colab, Kaggle, archives

| Artefact | Constat |
|---|---|
| `temp\medrestore_train_val.zip` | 15 394 863 775 octets, 12/12/2026 08:37:49, non rouvert |
| `manifeste_train_validation.csv` | 249 volumes, 83 patients, aucun volume test, mais une métadonnée `test.txt` |
| `envoi_test_scelle\medrestore_va_test_scelle.zip` | 2 048 930 396 octets, 14/12/2026 19:58:48, non extrait |
| `secrets\kaggle.json` | présent, 66 octets, 12/12/2026 08:20:55, **contenu non lu** |
| `rapport_entrainement_colab.md` | 13/12/2026, affirme qu'il n'y avait pas de clé API et qu'aucune session Colab n'avait tourné |

Le fichier `kaggle.json` existait déjà la veille du rapport qui dit qu'il n'y a pas de clé. Comme le JSON n'a pas été ouvert, on ne tranche pas entre un fichier invalide et un rapport inexact. Aucun secret n'est recopié ici.

`docs\CLOUD_GPU_SETUP.md` décrit un poste sans GPU NVIDIA, un installateur CUDA distant, et l'interdiction de reprendre les checkpoints de fumée de la Version A. Ce document ne connaît pas le checkpoint B du 15 décembre.

## 8.4 Correctifs de compatibilité déjà dans le code

Ils sont dans les sources, pas dans un journal d'entraînement :

- Version A Colab : le rapport du 13 décembre retire `importlib.reload(torch)` à cause d'un conflit Triton. Les notebooks n'ont pas de trace d'exécution.
- Version B : `bf16_materiel_seulement: true` pour ne pas prendre un BF16 émulé sur T4 ; FP16 + GradScaler sinon (`version_b.yaml`, lignes 46-53, et `train.py`). Le scaler présent dans le checkpoint va dans le sens d'un run FP16, puisque le BF16 ne construit pas de scaler.
- Version B : `cudnn_benchmark: false`, `sauter_lots_reprise: true`.
- Version C : Sobel forcé en FP32 hors autocast (`losses.py`). Tests CPU du 15 décembre 2026 : `dtype_sobel = torch.float32`.

## 8.5 Écart de version PyTorch

Lire le checkpoint B avec PyTorch 2.13 CPU a fonctionné pour les métadonnées et le `state_dict`. Cela ne garantit pas une reprise numérique identique sous 2.14 CUDA, ni l'inverse. Aucune reprise n'a été lancée.

### Conclusion de la partie 8

Le poste d'audit est un CPU sans CUDA, avec assez de place pour lire les checkpoints (environ 20.9 Gio libres) mais pas le montage prévu pour un entraînement local. Les poids B viennent d'un PyTorch CUDA 2.14.1. Le nom du GPU et le journal de session ne sont pas dans le dépôt.

---

# 9. Chronologie

Les dates viennent des horodatages internes (`+00:00` quand le fichier le dit) ou de l'horodatage local du système de fichiers. Il n'y a pas de date de début de projet antérieure au 1er décembre 2026 dans les fichiers inspectés. `requirements.txt` et `medrestore\__init__.py` portent l'horodatage local 01/12/2026 19:58.

| Moment | Fait | Source |
|---|---|---|
| 2026-12-01 19:58 local | Fichiers Python de base déjà datés | horodatage `requirements.txt`, `__init__.py` |
| 2026-12-01T20:44:43Z | Partition figée, graine 42, 69/15/15 | `data\splits\protocole.json` |
| 2026-12-01T23:12:09Z | Journal de prétraitement, catalogue 698 séries, 99 thorax | `outputs\logs\journal.txt` |
| 2026-12-01T23:12:30Z | Contrôle LIDC sans téléchargement | même journal |
| 2026-12-01 soir au 2026-12-02T07:15:12Z | 99/99 volumes écrits, 32 073 coupes | journal et `rapport_verification.json` |
| 2026-12-02 | Prototype une coupe C219 index 172, `N0` marqué `initial_non_valide` dans `config\bruit.json` | horodatages du dossier prototype, contenu du JSON |
| 2026-12-03 | Pilote multi-patients (figures datées dans `pilote`) | horodatage du dossier `outputs\partie_b\pilote` |
| 2026-12-07 | Note d'anomalie C158, exclusion en attente | `anomalie_C158.md` |
| 2026-12-08T08:34:45Z | Génération volumes complets : 34 terminés, cohorte non complète | `etat_generation.json` |
| 2026-12-08 | Figures d'analyse de bruit C219 / 172 | dossier `figures_analyse_bruit_20261208` |
| 2026-12-10T19:28:42Z au 2026-12-11T00:21:07Z | Échantillon 64 × 100 × 2 doses | `echantillon_100\rapport_verification_partie_b.json` |
| 2026-12-11 02:16 à 02:40 local | `bilan_global_dataset.csv`, `metriques_par_coupe.csv`, `rapport_metriques.json` | horodatages fichiers |
| 2026-12-11 23:34 à 23:39 local | Code et fumée Version A, checkpoints époque 0 | horodatages et `smoke_test.json` |
| 2026-12-12 08:11 local | Essai technique Version A, 1 pas, CPU | `essai_technique\dernier.pt` |
| 2026-12-12 08:20 local | `secrets\kaggle.json` présent (66 octets, non lu) | horodatage fichier |
| 2026-12-12 08:37 local | Archive train+validation, 15 394 863 775 octets | `temp\medrestore_train_val.zip` |
| 2026-12-13 | Rapports Colab Version A : entraînement non lancé, notebooks sans sortie | `rapport_entrainement_colab.md`, notebooks |
| 2026-12-14 09:16 à 09:30 local | Texte « Version B non entraînée », tests CPU | `LISEZMOI.txt`, `version_b_methodology.md`, `tests_cpu.json` |
| 2026-12-14 19:58 local | ZIP du test scellé, 2 048 930 396 octets | `medrestore_va_test_scelle.zip` |
| 2026-12-15 04:29:09 local | `meilleur.pt` Version B, époque 9, pas 64854 | checkpoint relu |
| 2026-12-15 04:26 à 04:32 local | Calibration `λ = 0.01` et tests CPU des corrections Version C, entraînement non lancé | `calibration_lambda`, `tests_corrections_cpu.json` |

### Conclusion de la partie 9

En deux semaines de fichiers datés, la cohorte et les paires sont closes au périmètre 98 patients, la Version A s'arrête à une fumée, la Version B reçoit des poids sans journal, la Version C reste au stade du code et du choix de `λ` sur un réseau non entraîné.

---

# 10. État actuel et travail restant

| Bloc | Statut | Preuve |
|---|---|---|
| Prétraitement 99 patients, fenêtre, 256, split 42 | Réalisé et vérifié | parties 2.1 à 2.5 |
| LIDC-IDRI | Non commencé | journal `telecharge=False`, aucun dossier |
| Volumes complets pour les 99 | Échoué ou abandonné | `etat_generation.json` : 34/99, puis stratégie d'échantillon |
| Paires 34 complets + 64 × 100, deux doses, sans mélange | Réalisé et vérifié | comptages NPY, bilan, 17 411 |
| C158 | En cours | `EXCLU_EN_ATTENTE`, coupes 0-4 nulles relues, pas de décision finale |
| Lignes de base dose contre net | Réalisé et vérifié | `rapport_metriques.json` |
| Version A, code et fumée | Réalisé et vérifié | `smoke_test.json`, checkpoints époque 0 |
| Version A, 20 époques et test | Non commencé | pas de dossier `outputs\cloud\version_a`, rapport Colab du 13/12, notebooks sans sortie |
| Version B, code et tests CPU | Réalisé et vérifié | `tests_cpu.json` |
| Version B, poids époque 9 | Réalisé mais non vérifiable actuellement | checkpoint relu ; historique absent |
| Version B, époques 10-20 | Non attestées | `dernier.pt` absent |
| Version B, évaluation test | Non commencé | `evaluation_test` absent, CUDA local absent, CSV de validation absent |
| Version C, code, Sobel FP32, `λ = 0.01`, tests CPU | Réalisé et vérifié | `version_c.yaml`, `justification.md`, `tests_corrections_cpu.json` (`tous_reussis: true`, `entrainement_lance: false`) |
| Version C, entraînement | Non commencé | pas de `meilleur.pt`, `LISEZMOI.txt` du dossier checkpoints, docstring du YAML |
| Comparaison A/B/C sur images | Non commencé | aucun `metriques_test` ; recherche 24.0337 / 18.9774 vide |
| Évaluation finale scellée | Non commencé | évaluateur B non lancé |
| Documentation scientifique à jour | En cours | méthode B du 14/12 contredit le checkpoint du 15/12 ; pas de document de méthode A dans `docs\` |

### Version C, état utile pour la suite

Même résidu que B. Perte :

\[
L = L_{\mathrm{diff}} + \lambda L_{\mathrm{contour}},\qquad \lambda = 0{,}01
\]

\[
L_{\mathrm{contour}} = \mathrm{moyenne}\,\big|S(\hat x) - S(x)\big|
\]

`S` est la magnitude de Sobel, calculée en FP32 hors autocast (`losses.py`). Pendant l'apprentissage, `r̂0` et `x̂` ne sont pas clampés, pour laisser passer le gradient (`diffusion.py` Version C, lignes 145-147). Au moment des métriques, `x̂` est clampé dans `[0, 1]`.

Le choix de `λ` est documenté **avant** les mesures (`critere_avant_mesures.md`), sur validation, patient C001, 8 patchs, graine 42, `t` figés, réseau non entraîné.

| λ | r = λ L_contour / L_diff | admissible |
|---|---|---|
| 0.01 | 0.5832565577857871 | oui |
| 0.05 | 2.9162827889289353 | non |
| 0.1 | 5.832565577857871 | non |
| 0.2 | 11.665131155715741 | non |

`L_diff = 1.5954806804656982`, `L_contour = 93.05745697021484` (`grille.csv`). La justification dit qu'une recalibration après un vrai entraînement resterait à faire, toujours sur validation. Aucun entraînement n'est lancé. Les tests du 15 décembre 2026 vérifient aussi que les fichiers A et B comparés n'ont pas changé pendant ces corrections (`fichiers_a_b_inchanges`).

### Conclusion de la partie 10

Les données et la ligne de base sont en place. Le seul modèle entraîné rapatrié est la Version B à l'époque 9, sans courbe et sans test. La Version A entraînée et la Version C entraînée n'existent pas ici. La comparaison demandée par un jury n'a pas de tableau de résultats de réseaux.

---

# 11. Recommandations

Aucune de ces actions n'a été exécutée par cet audit. Elles ne modifient pas le code tant qu'une vérification de données n'a pas échoué.

## 11.1 Vérifications avant tout nouvel entraînement

1. Rapatrier, depuis la session qui a écrit le SHA `41914F51…`, les fichiers `historique_validation.csv`, `historique_train.csv` et `dernier.pt`, sans réécrire `meilleur.pt`.
2. Contrôler que le minimum de `perte_toutes` vaut 0.003254693758066196 à 1e-4 près, et que la ligne correspond à l'époque 9 et au pas 64854. C'est la condition déjà codée dans `evaluer.py`.
3. Si ces fichiers sont introuvables, ne pas inventer la courbe. Recalculer sur GPU, **sur la validation seulement**, la perte ε du checkpoint, et l'écrire dans un nouveau journal daté. Ne pas ouvrir le test pour cela.
4. Expliquer les 22 pas d'écart Adam / `pas_global` à partir du journal de session s'il réapparaît. En son absence, les compter comme non résolus.
5. Ne pas reprendre `outputs\partie_c\version_a\checkpoints\meilleur.pt` : époque 0, pas 4, perte 0.265 qui est `min(pertes de fumée) − 1`.
6. Vérifier que l'archive de test scellé du 14 décembre (2 048 930 396 octets) correspond au manifeste de 45 volumes avant de l'utiliser. Cet audit ne l'a pas décompressée.
7. Décider du sort de `test.txt` copié comme métadonnée du manifeste train+validation : les volumes test n'y sont pas, la liste des identifiants test y est nommée.
8. Trancher C158 : exclusion définitive, ou règle pour les coupes d'air (indices 0 à 4 sont exactement nulles). Tant que le statut reste `EXCLU_EN_ATTENTE`, le jeu de paires reste à 98 patients.
9. Laisser les `C157.npy.part` de 128 octets hors des comptes, ou les archiver à part sans les charger.

## 11.2 Expériences, par priorité

1. **Évaluation test de B, une fois le CSV de validation retrouvé ou la perte de validation recalculée.** CUDA, `--evaluation-finale`, DDIM 50, patch central 128, SHA inchangé. Sortie dans `outputs\cloud\version_b\evaluation_test\`. Comparer chaque dose à l'identité `y` sur les mêmes patchs. Les lignes de base 256 × 256 du test (PSNR 23.02094401 et 19.476376) ne sont pas le même protocole : ne pas les soustraire directement à un PSNR de patch 128.
2. **Ne pas entraîner C** avant d'avoir ce tableau B contre l'identité. Le `λ = 0.01` vient d'un réseau non entraîné ; la note de calibration demande déjà une révision sur validation après entraînement.
3. **Ne pas relancer A** tant que le protocole d'évaluation de B n'est pas figé, afin que A, s'il est entraîné, subisse le même DDIM, le même crop et les mêmes doses.
4. Expérience de formulation, sur validation seulement : à perte ε égale, mesurer le PSNR de `x̂` et le PSNR de `y`. C'est le test direct de l'hypothèse « bien prédire `ε` sur un petit résidu n'améliore pas l'image ».
5. Laisser de côté, tant que ces mesures n'existent pas, un changement de calendrier ou un abandon du résidu.

## 11.3 Corrections possibles, non appliquées

- Journaliser le nombre de pas sautés par `GradScaler` à côté de `pas_global`.
- Enregistrer le nom du GPU et la précision réellement choisie (`fp16` ou `bf16`) dans le checkpoint. Aujourd'hui on le déduit du scaler.
- Aligner `docs\version_b_methodology.md` et les `LISEZMOI.txt` sur le checkpoint du 15 décembre, en distinguant poids présents et évaluation absente.
- Après un entraînement C, recalibrer `λ` sur validation seulement, avec le critère déjà écrit, pas sur le test.

## 11.4 Tests à garder avant un réentraînement

- `tests_cpu.json` Version B : la perte n'est pas la MSE sur `r0`.
- Reconstruction `y + r0` à 5.960464477539063e-08.
- Version C : Sobel en FP32, refus sans `d`, `λ = 0.01`, pas d'import de A ni de B, entraînement non lancé.
- Chargeur : C158 absent, test inaccessible sans `evaluation_finale`, pas de patient commun entre complet et échantillon.
- SHA de `meilleur.pt` B inchangé : `41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5`.

## 11.5 Métriques à conserver

Pour chaque dose, sur le test seulement après verrouillage du checkpoint :

- PSNR, SSIM, RMSE de `x̂` contre `x` ;
- PSNR, SSIM, RMSE de `y` contre `x` sur **les mêmes patchs** ;
- effectif, moyenne, médiane, écart-type ;
- temps d'inférence par coupe, déjà prévu dans `evaluer.py`.

Ne pas remplacer ces chiffres par la perte ε. Ne pas publier le PSNR de fumée (environ 7.2) ni le PSNR DDIM du réseau C non entraîné (8.25114111175974) comme performances.

La ligne de base pleine coupe 256 × 256 reste dans `rapport_metriques.json` et doit garder son périmètre.

## 11.6 Critères de complétion

Le volet débruitage est complet pour un jury lorsque, simultanément :

1. le checkpoint évalué a un SHA, une époque et une perte de validation reliés à un CSV ;
2. le test n'a servi qu'une fois, après ce choix ;
3. les tableaux PSNR / SSIM / RMSE existent pour l'identité et pour chaque version entraînée, aux deux doses, avec le même crop et le même nombre de pas DDIM ;
4. C158 a une décision écrite, inclusion ou exclusion ;
5. les documents de méthode ne contredisent plus les checkpoints.

Cet état n'est pas atteint.

### Conclusion de la partie 11

La prochaine action utile est de retrouver le journal de validation du checkpoint B déjà entraîné, puis de lancer l'évaluateur existant sur GPU. Réentraîner A, B ou C avant cette lecture ajouterait un second modèle sans référence.

---

# 12. Synthèse demandée

## 12.1 Résumé exécutif

MedRestore Gen prépare 99 scanners thoraciques pleine dose du TCIA (32 073 coupes DICOM, float32 `(N, 256, 256)` dans une fenêtre HU `[-1000, 1000]`), partitionnés par patient avec la graine 42 en 69 / 15 / 15. LIDC-IDRI n'a pas été téléchargé. La basse dose est simulée (Radon, Poisson, FBP) avec `N0 = 6750` et `2700`. Le jeu d'apprentissage vérifié compte **98 patients** et **17 411 coupes par dose** : 34 volumes train complets et 64 patients à 100 coupes, stocks disjoints. C158 reste `EXCLU_EN_ATTENTE` à cause de coupes d'air constantes. Sur le test, la dose simulée seule atteint un PSNR moyen de 23.02094401 (25 %) et 19.476376 (10 %), n = 1500.

La Version A est implémentée et n'a qu'un checkpoint de fumée (époque 0, pas 4). La Version B a un vrai checkpoint d'entraînement relu le 15 décembre 2026 : époque 9, pas 64854, perte ε 0.003254693758066196, SHA `41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5`, PyTorch `2.14.1+cu130`. Son historique et son évaluation test sont absents. La Version C est codée, `λ = 0.01` est choisi sur un réseau non entraîné, et l'entraînement n'est pas lancé. Les PSNR 24.0337 et 18.9774 ne figurent nulle part dans le dépôt.

## 12.2 Tableau de progression

| Volet | Statut | Pièce la plus forte |
|---|---|---|
| Cohorte, normalisation, split | Réalisé et vérifié | 99 NPY, 32 073 DICOM, `protocole.json` |
| Paires 98 patients, deux doses | Réalisé et vérifié | 4 dossiers NPY, bilan, 17 411 |
| Ligne de base PSNR/SSIM/RMSE | Réalisé et vérifié | `rapport_metriques.json` |
| C158 | En cours | `EXCLU_EN_ATTENTE` |
| Version A entraînée | Non commencé | fumée époque 0 seulement |
| Version B entraînée (9/20) | Réalisé mais non vérifiable actuellement | `meilleur.pt` sans CSV |
| Version B test | Non commencé | `evaluation_test` absent |
| Version C entraînée | Non commencé | tests CPU et `λ` seulement |
| Comparaison A/B/C | Non commencé | nombres annoncés absents |
| LIDC, foie, projections | Non commencé | catalogue seulement |

## 12.3 Cinq problèmes ouverts

1. **Aucun score de restauration sur le test.** Le protocole existe (`evaluer.py`, DDIM 50, patch central, deux doses, comparaison à `y`), et il n'a produit aucun fichier. Les PSNR 24.0337 (A) et 18.9774 (B) sont absents.
2. **Le checkpoint B n'est pas auditable jusqu'à son choix.** Époque 9 sur 20 prévues, `dernier.pt` absent, historique absent, pas Adam 64832 contre pas global 64854, nom de GPU absent, PyTorch du fichier (`2.14.1+cu130`) différent du poste (`2.13.0+cpu`).
3. **La perte ε sur un petit résidu n'est pas une mesure d'image.** `r0` a l'échelle du RMSE de dose (0.076 et 0.109), le calendrier est celui d'une image dans `[0, 1]`, et le checkpoint est choisi sur une perte ε de 0.00325. L'effet sur le PSNR reste à mesurer contre l'identité `y`.
4. **C158 et les coupes d'air.** Cinq coupes de C158 sont exactement nulles. Le patient est hors des paires, encore dans le split train, sans décision définitive. Le même phénomène n'a pas été quantifié sur les 98 autres patients dans cet audit.
5. **La Version C n'a pas de modèle, et son `λ` est calibré à vide.** `λ = 0.01` est le seul candidat admissible sur un réseau non entraîné (`L_contour ≈ 93.06`). Une comparaison A/B/C serait prématurée, et le document de méthode B du 14 décembre contredit déjà le checkpoint du 15 décembre.

## 12.4 Prochaine action concrète

Retrouver le `historique_validation.csv` de la session qui a produit `F:\MedRestore_Gen\outputs\cloud\version_b\checkpoints\meilleur.pt`, vérifier que son minimum de `perte_toutes` correspond à 0.003254693758066196 à l'époque 9, puis lancer sur un GPU CUDA l'évaluateur déjà écrit (`--evaluation-finale`), sans réentraîner et sans modifier ce checkpoint. Si le CSV est perdu, recalculer seulement la perte de validation, pas le test, et l'écrire à côté du SHA avant d'ouvrir les 15 patients de test.

---

*Fin du rapport. Contrôles numériques exécutés en lecture seule le 15 décembre 2026. Aucun autre fichier du dépôt n'a été modifié pour produire ce document.*
