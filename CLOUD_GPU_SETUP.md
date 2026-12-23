# Version A — GPU externe

Ce poste n'a pas de GPU NVIDIA. L'entraînement de référence reste celui de `configs/version_a_cloud.yaml` : graine 42, U-Net, perte MSE sur epsilon, DDPM linéaire T = 1000, patch 128, 20 époques, patience 8. Le lot 4 et la précision mixte automatique ne changent pas ces choix. Le test ne sert qu'après le choix du checkpoint sur la perte de validation.

PyTorch CUDA s'installe sur la machine distante, pas ici :

```bash
CONFIRM_INSTALL=1 bash scripts/cloud/installer_pytorch.sh cu126
```

`cu130` ou `cu132` seulement si le pilote de la machine distante l'exige. Puis :

```bash
python -m pip install -r requirements-cloud.txt
python scripts/cloud/check_gpu.py --exiger-cuda
bash scripts/cloud/lancer_version_a.sh
```

Sans CUDA, `lancer_version_a.sh` s'arrête. Il ne bascule pas sur le CPU.

## Chemin préparé : Kaggle, quota GPU gratuit

Aucun compte n'est configuré sur cette machine. Le script `scripts/cloud/envoyer_kaggle.py` ne contacte Kaggle que si `F:\MedRestore_Gen\secrets\kaggle.json` existe. Il demande `enable_gpu` vrai et `enable_tpu` faux. Il ne demande pas d'A100 ni d'autre forme payante.

Le premier paquet contient les 249 volumes train et validation et le code. Le second contient seulement les volumes de test. Le script distant ne lie le test dans l'arbre lu par le chargeur qu'après `meilleur.pt`.

Les originaux restent sur `F:`. Les empreintes sont dans `outputs/cloud_preparation/manifeste_train_validation.csv`.

## Ce qu'il ne faut pas faire

- Ne pas lancer `python -m src.partie_c.version_a.train --entrainement-complet` sur ce CPU.
- Ne pas reprendre `outputs/partie_c/version_a/checkpoints/` : ce sont des artefacts de fumée, refusés par la reprise.
- Ne pas entrer de carte bancaire, sur Kaggle ni sur Colab. Colab affiche des offres Google AI payantes ; elles ne sont pas utilisées. Le volume train+validation mesure 15 392 078 976 octets, trop juste pour le quota Drive gratuit de 15 Go.
