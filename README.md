# MedRestore Gen

Conditional diffusion models for denoising **simulated** low-dose chest CT.
The low dose is not a second clinical acquisition. It is a Poisson noise process
applied in the projection domain, then reconstructed by filtered back-projection.
Three formulations share one conditional U-Net: Version A diffuses the clean
image, Versions B and C diffuse the residual `r0 = x - y`, and Version C adds a
Sobel contour penalty.

This repository publishes the code, the configurations, the patient-level
splits, the method notes, metadata reports, and scientific PNG figures.
It does **not** publish DICOM files, NumPy volumes, or checkpoints.

No source-code license has been selected. See [License](#license).

## How to read the numbers

Three labels are used below. Nothing in this file is a new measurement.

| Label | Meaning |
|---|---|
| Verified on disk | Read from a file in this project, or recomputed in the read-only audit of 15 December 2026 (`AUDIT_COMPLET_MEDRESTORE_GEN.md`). |
| Documented, not a finished experiment | Written in a method note or a report file. Where a later file disagrees, both are cited. |
| Unfinished | No corresponding artefact is on disk. |

No image-quality score of a trained Version A, B, or C model on the test split is on disk. Baseline PSNR, SSIM, and RMSE below compare the **simulated dose** with the **clean slice**. They are not restoration scores.

## Scientific objectives

The coded objective is to estimate a clean axial slice `x` from a simulated low-dose slice `y`, on 128×128 patches taken from 256×256 images normalised to `[0, 1]`.

1. Build a chest cohort from TCIA, window it, and split it by patient.
2. Build clean / noisy pairs at two simulated doses, without mixing full volumes and the 100-slice sample.
3. Version A: a conditional DDPM that predicts the noise added to `x`.
4. Version B: the same noise-prediction loss, applied to the residual `r0 = x - y`, with reconstruction `x_hat = y + r_hat_0`.
5. Version C: the Version B formulation plus a Sobel contour term.
6. Select the checkpoint on the validation loss. Open the test split only after that choice.

The test evaluation has not been run (unfinished).

## Dataset and preprocessing

**Collection (citation stored in `medrestore/donnees_partition.py`).**
McCollough, C. et al. (2020). *Low Dose CT Image and Projection Data*
(LDCT-and-Projection-data). The Cancer Imaging Archive.
<https://doi.org/10.7937/9npb-2637>

The collection page used by the code is
<https://www.cancerimagingarchive.net/collection/ldct-and-projection-data/>.
The catalogue is read from the NBIA API. A `LICENSE` file inside each downloaded
patient folder states that the collection is distributed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). That notice covers
the **dataset**, which is not in this repository. It is not a license for this
source code. Users must obtain the data from TCIA and follow the TCIA data-use
policy, including the ban on re-identifying participants.

**Verified on disk (15 December 2026 audit).**

| Item | Value |
|---|---|
| Series rows in the catalogue | 698 |
| Selected series | 99 chest series, description `Full Dose Images`, body part `CHEST` |
| DICOM slices on disk | 32 073, all originally 512×512 |
| Processed volumes | 99 float32 NPY arrays, shape `(N, 256, 256)`, values in `[0, 1]` on the volumes that were spot-checked |
| Split | by patient, seed 42, 69 train / 15 validation / 15 test |
| Not used as training pixels | projections, clinical low dose, liver series, LIDC-IDRI |

`data/splits/` is included. Identifiers are research IDs (`C001`, …), not names.
`outputs/rapports/index_coupes.csv` is a slice index (research ID, DICOM UIDs,
geometry). It does not contain pixels. `outputs/rapports/catalogue_series.csv`
is the series catalogue (research ID, series description, scanner manufacturer).
It does not contain a patient-name column.

**Preprocessing, as coded.**

1. Hounsfield units from the DICOM rescale slope and intercept.
2. Fixed window `[-1000, 1000]` HU, then `x = (HU + 1000) / 2000`, clipped to `[0, 1]`.
3. Bilinear resize 512×512 → 256×256.

Patient `C158` remains in `data/splits/train.txt`. Later pair indexing excludes
`C158`. The effective training cohort used by Versions A, B, and C is 68
patients, with 15 validation and 15 test. The test patients are not loaded for
training or for checkpoint selection.

## Simulated low-dose generation

There are no paired clinical low-dose slices. The simulator in
`medrestore/simuler_bruit.py` and `medrestore/generer_paires.py`:

1. Maps the normalised image back to an approximate line integral
   (`mu_rel = max(HU / 1000 + 1, 0)`, then `f = mu_rel * mu_water * step`).
2. Takes a Radon transform with 360 angles over 180 degrees.
3. Draws Poisson counts. The imposed reference is `N0 = 27000`.
   Dose 25% uses `N0 = 6750`. Dose 10% uses `N0 = 2700`.
4. Takes `-log(max(counts, 1) / N0)`, then a ramp filtered back-projection
   (`circle=false`), and returns the image to the same window and to `[0, 1]`.

`N0` is an imposed simulation parameter. `config/bruit.json` records
`n0_statut: initial_non_valide` on the one-slice prototype. It is not a
validated dosimetry calibration.

**Verified on disk.** Pair generation covers 98 patients and 17 411 aligned
slices per dose. Generating full volumes for all 99 patients was not finished:
the stored set mixes full volumes and a 100-slice sample. `C158` is excluded
from the pairs (`EXCLU_EN_ATTENTE`). Details are in
`outputs/partie_b/bilan_global_dataset.csv` and the audit, section 3.

**Simulation baselines, not model scores.** Source:
`outputs/partie_b/rapport_metriques.json`, re-read by the audit.
`data_range = 1`. RMSE is in the normalised scale, not in HU.

| Dose | Slices | Mean PSNR | Mean SSIM | Mean RMSE |
|---|---:|---:|---:|---:|
| 25% | 17 411 | 23.283 | 0.415 | 0.0760 |
| 10% | 17 411 | 19.927 | 0.289 | 0.1095 |

Per-slice values, including the test patients, are in
`outputs/partie_b/metriques_par_coupe.csv`. Those rows measure the noise that
was inserted. They are the baseline a future denoiser would have to beat.
They are not Version A, B, or C scores.

## DDPM and the conditional U-Net

Versions A, B, and C use the same network capacity, measured at **5 908 321**
parameters (verified on disk in the Version A smoke file and in the Version B
checkpoint metadata).

- Input: two channels, the diffused tensor concatenated with `y`.
- Time: sinusoidal embedding of dimension 128, added inside each residual block.
- Four levels, base width 32, multipliers `(1, 2, 4, 4)` → 32, 64, 128, 128.
- Two residual blocks per level (GroupNorm, SiLU).
- Downsampling by stride-2 convolution. Upsampling by nearest-neighbour, then convolution. Skip connections are concatenations.
- Self-attention at the bottleneck only.
- Output: one channel, the noise prediction `epsilon_theta`. The network does not predict the clean image or the residual directly.
- Optimiser: AdamW, learning rate `1e-4`, weight decay `0.01`, gradient clip `1`.
- Schedule: linear DDPM, `T = 1000`, `beta` from `1e-4` to `0.02`.
- Patches: 128×128 from 256×256 sources. Training patches are random. Validation patches are centred.
- Doses alternate. Seed 42. Maximum 20 epochs. Patience 8.
- DDIM (`eta = 0`, 50 steps in the YAML files) is for figures and for the planned evaluation. It is not the training procedure.

The forward process, the noise-prediction loss, and the posterior reverse step
follow the DDPM family of Ho, Jain, and Abbeel (2020), as stated in the project
report text. The U-Net skip structure follows the idea of Ronneberger, Fischer,
and Brox (2015). Channel counts, bottleneck attention, and time injection are
those of this code, not those of the 2015 paper.

## Versions A, B, and C

| | Version A | Version B | Version C |
|---|---|---|---|
| What is diffused | clean image `x` | residual `r0 = x - y` | same as B |
| Network target | `epsilon_theta(x_t, y, t)` | `epsilon_theta(r_t, y, t)` | same as B |
| Restoration | `x_hat` from the predicted noise, clipped to `[0, 1]` | `x_hat = y + r_hat_0`, then clipped to `[0, 1]` at sampling | same as B at inference |
| Training loss | MSE on `epsilon` | MSE on `epsilon` | `L_diff + lambda_contours * L_contour` |
| Checkpoint rule | validation noise loss | validation noise loss | validation **total** loss |
| Code | `src/partie_c/version_a/` | `src/partie_c/version_b/` | `src/partie_c/version_c/` |
| Config | `configs/version_a.yaml` (local), `version_a_cloud.yaml`, `version_a_colab.yaml` | `configs/version_b.yaml` | `configs/version_c.yaml` |

### Residual formulation (B and C)

```text
r0 = x - y
r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon
epsilon_hat = epsilon_theta(r_t, y, t)
r_hat_0 = (r_t - sqrt(1 - alpha_bar_t) * epsilon_hat) / sqrt(alpha_bar_t)
x_hat = y + r_hat_0
```

`epsilon` is the DDPM target. `r0` is the observed residual. They are not the
same tensor. `r0` is computed when a pair is read. It is not stored as its own
file. During training of Version C, `r_hat_0` is not clipped, so the contour
gradient can flow. Sampling still clips `x_hat` to `[0, 1]`.

Equations and the CPU checks of 14 December 2026 are written in
`docs/version_b_methodology.md`. That note says training had not been started.
A later checkpoint file contradicts the “not started” sentence for Version B.
See the status table below. The note was not rewritten after the checkpoint appeared.

### Contour loss (C only)

Sobel kernels `Kx` and `Ky` (3×3) are applied to `x_hat` and to `x`, in FP32,
with autocast disabled around the contour term:

```text
S(I) = sqrt( (I * Kx)^2 + (I * Ky)^2 + 1e-12 )
L_contour = mean | S(x_hat) - S(x) |
L = L_diff + lambda_contours * L_contour
```

`lambda_contours` is `0.01` in `configs/version_c.yaml`. The method note records
that this value was chosen on validation only, on an **untrained** network,
seed 42, with `t` and `epsilon` frozen, before the test split was opened.
The admissible band was written down before the measurements. Only `0.01` on
the grid `{0.01, 0.05, 0.1, 0.2}` fell inside it. This is a calibration of a
loss weight, not a restoration result. Sobel adds no parameters. Canny is not
used, because the hysteresis threshold is not a simple gradient. No external
contour network is loaded.

`d` for the false-contour rate is not set. `evaluer.py` refuses that metric
without an explicit `--d`. No default was invented.

## Training and evaluation protocol

Full training does not start from the YAML file alone. The command must pass
`--entrainement-complet`. The local machine used for the audit has PyTorch
`2.13.0+cpu` and `torch.cuda.is_available() == False`. Do not start the full
run on that CPU. `scripts/cloud/lancer_version_a.sh` stops when CUDA is absent.

Planned protocol, common to A, B, and C:

- Train on the training patients only. Validate every epoch.
- Write `dernier.pt` and `meilleur.pt`. Keep an RNG state for resume.
- Choose `meilleur.pt` on the validation loss (noise loss for A and B, total loss for C). Do not look at the test split to make that choice.
- Mixed precision only when CUDA supports it. On a T4, `bf16_materiel_seulement: true` is there so automatic BF16 does not select emulated BF16. The intended T4 path is FP16 with `GradScaler`.
- Final evaluation is a separate command with `--evaluation-finale`.

**Status. Verified on disk unless the row says otherwise.**

| Piece | Status |
|---|---|
| Cohort, window, 256×256 volumes, patient split | Done. Audit section 2. |
| Simulated pairs for 98 patients | Done, with the full-volume / 100-slice mix described above. `C158` still an open exclusion. |
| Version A code and CPU smoke test | Done. `outputs/partie_c/version_a/smoke_test.json` has `entrainement_complet: false`. |
| Version A full training | Unfinished. The local `meilleur.pt` under `outputs/partie_c/version_a/` is an epoch-0 smoke artefact (71 163 105 bytes, 11 December 2026), not a Colab training run. `docs` and `outputs/partie_c/version_a/rapport_entrainement_colab.md` record no completed Colab epochs. |
| Version B code and CPU forward / backward checks | Done. `docs/version_b_methodology.md`. |
| Version B weights | A file `outputs/cloud/version_b/checkpoints/meilleur.pt` is on the training machine (71 201 061 bytes, 15 December 2026 04:29 local, SHA-256 `41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5`). Metadata inside it: formulation `version_b_epsilon_residuel`, epoch 9, global step 64854, validation noise loss `0.003254693758066196`, seed 42, `torch 2.14.1+cu130`, GradScaler present. The epoch CSV, `dernier.pt`, the GPU name, and any later epochs are **absent**. The loss is on `epsilon`, not a PSNR. Image metrics of this checkpoint are unfinished. The weight file is not in git. |
| Version C code and untrained `lambda` calibration | Done as a code and calibration check. Training is unfinished. |
| Test-set restoration metrics for A, B, or C | Unfinished. No PSNR, SSIM, or RMSE of a trained denoiser is on disk. |

The Version A smoke file also records an untrained short sampler on one
128×128 patch: DDPM with 8 steps, PSNR 7.20, SSIM 0.0058, RMSE 0.436; DDIM with
4 steps on the `T = 1000` grid, PSNR 7.56, SSIM 0.0037, RMSE 0.419. Those
figures show that sampling returns a finite tensor. They are not a denoising
performance.

## What is not published

Kept on the local disk, excluded by `.gitignore`, not deleted:

| Path | Why |
|---|---|
| `data/raw/` DICOM tree | 32 073 DICOM slices, about 16 GB. `data/raw/catalogue_series.csv` is published. |
| `data/processed/*.npy` | 99 NPY volumes, about 8 GB. `*.meta.json` manifests are published. |
| `outputs/**/*.npy`, `*.part`, `*.pt`, `*.zip` | Pair volumes, partial writes, checkpoints, transfer archives |
| `outputs/cloud_preparation/envoi_*/` | Dataset packs prepared for upload |
| `temp/` | Local scratch, caches, draft notebooks, about 15 GB |
| `secrets/` | `kaggle.json` and its readme. The token was not copied into git |
| `notebooks/Partie_B_Simulation_CT.ipynb` and `notebooks/Partie_B_Simulation_et_Analyse_du_Bruit_CT.ipynb` | Saved outputs embed CT figures. Output-stripped copies are in `notebooks/github_clean/`. The originals stay on disk. |

`data/splits/` uses research IDs. `data/raw/catalogue_series.csv` is the series
catalogue (research IDs `Cxxx` and `Lxxx`, no names). `data/processed/*.meta.json`
is the per-volume manifest: shape, HU summary, slice geometry. The `.npy` arrays
are not included.

Scientific PNG figures are included. They document preprocessing and the
simulated dose. They are not a DICOM dump and they are not restoration scores
of a trained model.

| Folder | Contents |
|---|---|
| `outputs/figures/` | 99 windowing plates `Cxxx_avant_apres.png`, 99 HU histograms, one cohort plate |
| `outputs/comparaison_resolution/` | Resolution comparison and error map |
| `outputs/partie_b/figures/` | Dose comparison and simulation PSNR / SSIM |
| `outputs/partie_b/figures_analyse_bruit_20261208/` | Noise analysis for C219, slice 172 |
| `outputs/partie_b/pilote/figures/` | Six-slice pilot |
| `outputs/partie_b/prototype_C219_slice172/` | One-slice prototype |
| `outputs/partie_c/version_a/figures/` | Untrained smoke sampler. Not a trained result. |
| `docs/rapport_scientifique/final/` | Illustrated report of 15 December 2026: `MedRestore_Gen_Rapport_Illustre.docx`, `MedRestore_Gen_Rapport_Illustre.pdf`, `INVENTAIRE_FIGURES.md`, and 51 plates. |

## Installation

Python 3.11 was used (3.11.9 on the audit machine). From the repository root:

```bash
python -m pip install -r requirements.txt
```

Install PyTorch yourself so the wheel matches the machine.

- CPU, for reading the code and for smoke checks only:

  ```bash
  python -m pip install torch
  ```

  The audit machine has `torch==2.13.0+cpu`.

- Linux GPU, as written in `scripts/cloud/installer_pytorch.sh` (the script
  prints the command and installs only if `CONFIRM_INSTALL=1`):

  ```bash
  CONFIRM_INSTALL=1 bash scripts/cloud/installer_pytorch.sh cu126
  python -m pip install -r requirements-cloud.txt
  ```

  Replace `cu126` with `cu130` or `cu132` only when the remote driver requires it.
  `requirements-cloud.txt` does not list PyTorch, on purpose.

Create `temp/` at the repository root before long jobs. The generators redirect
`TEMP`, `TMP`, and `TMPDIR` there. On the machine that produced this tree that
directory is `F:\MedRestore_Gen\temp`. Do not point temporary files at a small
system drive.

Kaggle, if you use `scripts/cloud/envoyer_kaggle.py`: place a token at
`secrets/kaggle.json`. That directory is gitignored. Colab notebooks read
`KAGGLE_USERNAME` and `KAGGLE_KEY` from Colab Secrets. Names without values are
in `.env.example`. This repository does not load a `.env` file by itself.

## Commands

Run them from the repository root. Part B generators are started as files,
not as `python -m medrestore....`, because `medrestore/__init__.py` imports the
Part A pipeline.

```bash
# Part A — catalogue, DICOM, HU window, patient split. Downloads data.
python medrestore/donnees_partition.py

# Re-read volumes already on disk. Does not download.
python medrestore/verifier_partie_a.py

# One-slice noise prototype (C219, index 172). Writes under outputs/.
python medrestore/simuler_bruit.py

# Six-slice pilot. Does not generate the full cohort.
python medrestore/generer_paires.py --pilote

# 100-slice sample manifest. --generer is a separate, gated write.
python medrestore/generer_echantillon_100.py --manifeste
```

`generer_paires.py --complet` exists and refuses to run unless
`--je-confirme-les-32073-coupes` is also passed. The parallel driver
(`generer_paires_parallele.py`) refuses to run unless
`--je-confirme-le-parallele` is passed. Both hard-code `F:\MedRestore_Gen`.

Training and evaluation:

```bash
# Local smoke check. Does not run the 20-epoch protocol.
python -m src.partie_c.version_a.train --config configs/version_a.yaml --smoke

# Full training. Requires a GPU for the cloud configs. Not started by the YAML alone.
python -m src.partie_c.version_a.train --config configs/version_a_cloud.yaml --entrainement-complet
python -m src.partie_c.version_b.train --config configs/version_b.yaml --entrainement-complet
python -m src.partie_c.version_c.train --config configs/version_c.yaml --entrainement-complet

# Resume when dernier.pt is a real training checkpoint, not the Version A smoke file.
python -m src.partie_c.version_b.train --config configs/version_b.yaml --entrainement-complet --reprise

# Sealed test. Not run in this project. Version C needs an explicit --d for the false-contour rate.
python -m src.partie_c.version_a.evaluer --config configs/version_a_cloud.yaml --evaluation-finale
python -m src.partie_c.version_b.evaluer --config configs/version_b.yaml --evaluation-finale
python -m src.partie_c.version_c.evaluer --config configs/version_c.yaml --evaluation-finale --d <pixels>
```

Remote GPU helper, after the CUDA wheel:

```bash
python scripts/cloud/check_gpu.py --exiger-cuda
bash scripts/cloud/lancer_version_a.sh
```

Notebooks under `notebooks/` are the Colab and analysis sources.
`notebooks/Partie_B_Simulation_CT.ipynb` and
`notebooks/Partie_B_Simulation_et_Analyse_du_Bruit_CT.ipynb` contain saved
figure outputs and are not in git. Output-stripped copies, sources unchanged,
are in `notebooks/github_clean/`. The originals were not modified.

## Repository layout

```text
medrestore/                 Part A and Part B: DICOM, split, Poisson simulation, pairs
src/partie_c/version_a/     Conditional DDPM on the clean image
src/partie_c/version_b/     Residual DDPM
src/partie_c/version_c/     Residual DDPM plus Sobel contour loss
configs/                    YAML for A (local, cloud, Colab), B, and C
config/bruit.json           One-slice prototype parameters
data/splits/                Patient lists and protocole.json (research IDs)
data/raw, data/processed    Present locally, not in git
notebooks/                  Sources. Two executed notebooks are replaced by github_clean/
scripts/cloud/              GPU check, PyTorch install note, Kaggle packaging
docs/                       Method notes for B and C, GPU note, PFE report sources
outputs/                    Reports, indexes, and PNG figures. Weights and NPY are not in git
AUDIT_COMPLET_MEDRESTORE_GEN.md
```

`docs/rapport_pfe/` holds the report generator and
`Rapport_PFE_MedRestore_Gen.pdf` / `.docx`. The figure inventory states that
the Word frames were empty when the report was generated: no CT slice was
embedded there. Scientific claims in the report should be checked against the
audit when the two differ. The audit is the later read-only pass.

There is no separate `tests/` package. CPU checks live in the smoke path and
in notes under `docs/`. Scratch scripts under `temp/` are local and are not
published.

## Limitations and reproducibility

- The low dose is simulated. Results would not transfer to a clinical low-dose protocol without a new measurement.
- `N0 = 27000` is imposed, not calibrated in this repository.
- Some patients are stored as full noisy volumes and others as 100-slice samples. Do not mix those stocks when building a loader index. The Version A/B/C loaders already skip `C158` and follow the index rules in `dataset.py`.
- `generer_paires.py`, `generer_paires_parallele.py`, and `generer_echantillon_100.py` hard-code `F:\MedRestore_Gen`.
- Version A has no finished training run on disk. Version B has weights and checkpoint metadata, and does not have the epoch log the evaluator requires. Version C has not been trained.
- No test-set comparison of A, B, and C exists. A lower noise-prediction loss is not, by itself, a higher PSNR.
- The Version B weight file was written with `torch 2.14.1+cu130`. The install script documents `torch==2.13.0`. Those are different versions.
- The planned evaluation uses centred 128×128 patches and DDIM with 50 steps, not a full-slice DDPM of 1000 steps.
- At large `t`, `r_hat_0` can be unstable, so the contour term of Version C is then applied to a noisy reconstruction. The method note states this limit.
- Reproducibility of the split is the seed 42 patient lists in `data/splits/`. Reproducibility of a training curve is not possible from this repository alone: the weight files and the Version B history CSV are not published, and the history CSV is absent even locally.

## Acknowledgements and references

Dataset, as cited by the code:

McCollough, C. et al. (2020). Low Dose CT Image and Projection Data
(LDCT-and-Projection-data). The Cancer Imaging Archive.
<https://doi.org/10.7937/9npb-2637>

Method family, as cited by `docs/rapport_pfe/texte_parties_4_7.py`:

Ho, J., Jain, A., and Abbeel, P. (2020). Denoising Diffusion Probabilistic
Models. Advances in Neural Information Processing Systems.

Ronneberger, O., Fischer, P., and Brox, T. (2015). U-Net: Convolutional
Networks for Biomedical Image Segmentation.

## License

No `LICENSE` file is included. No open-source license has been selected for
this source code (not MIT, not Apache-2.0, not a public-domain dedication).
Do not assume a right to copy or redistribute the code until the author adds
a license.

The CC BY 4.0 terms quoted in the TCIA collection apply to
LDCT-and-Projection-data. They do not license this repository.
