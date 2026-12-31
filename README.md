# MedRestore Gen — Conditional Residual Diffusion for Low-Dose CT Image Denoising

[![Repository](https://img.shields.io/badge/GitHub-MedRestore__Gen-181717?logo=github)](https://github.com/hebrimanal-netizen/MedRestore_Gen)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-DDPM-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Dataset](https://img.shields.io/badge/TCIA-LDCT--and--Projection--data-0B6E4F)](https://doi.org/10.7937/9npb-2637)

MedRestore Gen restaure des coupes TDM thoraciques à faible dose simulée. Le projet compare trois versions de débruitage et publie les notebooks finaux du 29 décembre 2026.

## Présentation

La faible dose utilisée ici n’est pas une seconde acquisition clinique. Un bruit de Poisson est appliqué dans le domaine des projections, puis l’image est reconstruite. Chaque version apprend à retrouver une coupe plus propre à partir de cette entrée bruitée.

## Versions

**Version A**  
Première approche de débruitage des images CT.

**Version B**  
Amélioration de l’approche et des performances de débruitage.

**Version C**  
Approche basée sur la diffusion résiduelle conditionnelle.

## Résultats des trois versions

| Métrique | Version A | Version B | Version C |
|---|---:|---:|---:|
| PSNR | 31,6843 dB | 34,1055 dB | 31,9513 dB |
| SSIM | 0,8456 | 0,9098 | 0,688416 |
| RMSE | 0,026287 | 0,019712 | 0,069952 |

## Notebooks finaux

Les notebooks sont publiés tels quels, avec leurs cellules, sorties et visualisations.

- [Version A — `MedRestore_Version_A_Reprise_200E_60Batches_Batch1_CORRIGE.ipynb`](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_A_Reprise_200E_60Batches_Batch1_CORRIGE.ipynb)
- [Version B — `MedRestore_Version_B_300epochs_60batches_batch1_MEME_LOGIQUE_A.ipynb`](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_B_300epochs_60batches_batch1_MEME_LOGIQUE_A.ipynb)
- [Version C — `MedRestore_Version_C_300epochs_60batches_batch1_CONTINUATION.ipynb`](nootbooks%20-%20version%20finale%20-%2029-12/MedRestore_Version_C_300epochs_60batches_batch1_CONTINUATION.ipynb)

Dossier : [`nootbooks - version finale - 29-12`](nootbooks%20-%20version%20finale%20-%2029-12)

## Organisation du dépôt

```text
nootbooks - version finale - 29-12/   notebooks finaux A, B, C
notebooks/                           notebooks Colab et copies github_clean
medrestore/                          données, split, simulation, paires
src/partie_c/version_a/              Version A
src/partie_c/version_b/              Version B
src/partie_c/version_c/              Version C
configs/                             configurations YAML
data/splits/                         listes patients
outputs/                             rapports et figures
```

## Installation

Python 3.11, depuis la racine du dépôt :

```bash
python -m pip install -r requirements.txt
```

PyTorch s’installe séparément, selon la machine. Voir `CLOUD_GPU_SETUP.md`.

## Dataset

McCollough, C. et al. (2020). *Low Dose CT Image and Projection Data (LDCT-and-Projection-data)*. The Cancer Imaging Archive.  
https://doi.org/10.7937/9npb-2637

Les images thoraciques de cette collection sont distribuées sous [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Les utilisateurs doivent respecter la politique d’usage TCIA, y compris l’interdiction de réidentifier les participants.

## Licence

Aucune licence open source n’a été choisie pour le code de ce dépôt. Les conditions CC BY 4.0 s’appliquent au dataset TCIA, pas au code source.
