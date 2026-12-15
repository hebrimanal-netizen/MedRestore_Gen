# -*- coding: utf-8 -*-
"""Point d'entrée Kaggle pour la version A.

Le paquet test reste hors de l'arbre d'entraînement. Il n'est lié qu'après
l'écriture de meilleur.pt. Sans CUDA, le script s'arrête : pas de CPU.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def trouver(marque: str) -> Path | None:
    racine = Path("/kaggle/input")
    if not racine.is_dir():
        raise SystemExit("Entrée Kaggle absente.")
    for dossier in racine.iterdir():
        if (dossier / marque).is_file():
            return dossier
    return None


def copier_code(source: Path, travail: Path) -> None:
    for relatif in (
        "src",
        "configs/version_a_cloud.yaml",
        "requirements-cloud.txt",
        "scripts/cloud/check_gpu.py",
        "scripts/cloud/lancer_version_a.sh",
    ):
        origine = source / relatif
        destination = travail / relatif
        if origine.is_dir():
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(origine, destination)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origine, destination)


def lier_arbre(source: Path, travail: Path) -> None:
    ignores = {"src", "configs", "scripts"}
    for chemin in source.rglob("*"):
        if not chemin.is_file():
            continue
        relatif = chemin.relative_to(source)
        if relatif.parts[0] in ignores or relatif.name in {
            "PAQUET_TRAIN_VALIDATION.txt",
            "PAQUET_TEST_SCELLE.txt",
            "requirements-cloud.txt",
            "dataset-metadata.json",
        }:
            continue
        destination = travail / relatif
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            continue
        destination.symlink_to(chemin)


def ids_test(travail: Path) -> set[str]:
    return {ligne.strip() for ligne in (travail / "data" / "splits" / "test.txt").read_text(encoding="utf-8").splitlines() if ligne.strip()}


def affirmer_test_absent(travail: Path) -> None:
    test = ids_test(travail)
    presents = []
    for dossier in (
        travail / "data" / "processed",
        travail / "outputs" / "partie_b" / "paires" / "y" / "dose25",
        travail / "outputs" / "partie_b" / "paires" / "y" / "dose10",
        travail / "outputs" / "partie_b" / "echantillon_100" / "y" / "dose25",
        travail / "outputs" / "partie_b" / "echantillon_100" / "y" / "dose10",
    ):
        if not dossier.is_dir():
            continue
        for chemin in dossier.glob("*.npy"):
            if chemin.stem in test:
                presents.append(chemin.name)
    if presents:
        raise SystemExit("TEST_PRESENT_AVANT_ENTRAINEMENT " + " ".join(sorted(set(presents))[:12]))
    print("TEST_NON_LIE", flush=True)


def executer(travail: Path, arguments: list[str]) -> None:
    environnement = os.environ.copy()
    environnement["PYTHONPATH"] = str(travail)
    environnement["TEMP"] = str(travail / "temp")
    environnement["TMP"] = str(travail / "temp")
    environnement["TMPDIR"] = str(travail / "temp")
    environnement["MPLCONFIGDIR"] = str(travail / "temp")
    (travail / "temp").mkdir(parents=True, exist_ok=True)
    resultat = subprocess.run([sys.executable, *arguments], cwd=travail, env=environnement, check=False)
    if resultat.returncode != 0:
        raise SystemExit(resultat.returncode)


def sonder_gpu() -> str:
    try:
        resultat = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, check=False)
    except FileNotFoundError:
        print("NVIDIA_SMI code=absent", flush=True)
        raise SystemExit("GPU_ABSENT") from None
    texte = " ".join(((resultat.stdout or "") + " " + (resultat.stderr or "")).split())
    print(f"NVIDIA_SMI code={resultat.returncode} {texte[:180]}", flush=True)
    if resultat.returncode != 0 or "GPU" not in texte.upper():
        raise SystemExit("GPU_ABSENT")
    if any(puce in texte.upper() for puce in ("A100", "H100", "H200", "B200")):
        raise SystemExit("GPU_PAYANT_REFUSE")
    if not any(puce in texte.upper() for puce in ("T4", "P100", "L4")):
        raise SystemExit("GPU_NON_RECONNU")
    return texte


def assurer_cuda() -> str:
    sonder_gpu()
    import torch

    print(f"TORCH {torch.__version__} CUDA {torch.cuda.is_available()}", flush=True)
    if not torch.cuda.is_available():
        print("INSTALL_CUDA_TORCH cu126", flush=True)
        commande = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "torch==2.13.0",
            "torchvision==0.28.0",
            "--index-url",
            "https://download.pytorch.org/whl/cu126",
        ]
        resultat = subprocess.run(commande, check=False)
        if resultat.returncode != 0:
            raise SystemExit("INSTALL_CUDA_ECHOUEE")
        for nom in list(sys.modules):
            if nom == "torch" or nom.startswith("torch."):
                del sys.modules[nom]
        import torch
        print(f"TORCH {torch.__version__} CUDA {torch.cuda.is_available()}", flush=True)
    if not torch.cuda.is_available():
        raise SystemExit("CUDA_ABSENT. Arrêt : pas d'entraînement CPU.")
    nom_gpu = torch.cuda.get_device_name(0)
    print(f"GPU {nom_gpu}", flush=True)
    if any(puce in nom_gpu.upper() for puce in ("A100", "H100", "H200", "B200")):
        raise SystemExit("GPU_PAYANT_REFUSE")
    return nom_gpu


def main() -> None:
    assurer_cuda()
    travail = Path("/kaggle/working/MedRestore_Gen")
    travail.mkdir(parents=True, exist_ok=True)
    train = trouver("PAQUET_TRAIN_VALIDATION.txt")
    if train is None:
        import zipfile

        for archive in Path("/kaggle/input").rglob("*.zip"):
            print("EXTRACTION_ARCHIVE", flush=True)
            with zipfile.ZipFile(archive) as flux:
                flux.extractall(travail)
            if (travail / "PAQUET_TRAIN_VALIDATION.txt").is_file():
                train = travail
                break
    if train is None:
        raise SystemExit("PAQUET_TRAIN_ABSENT")
    if train.resolve() != travail.resolve():
        copier_code(train, travail)
        lier_arbre(train, travail)
    affirmer_test_absent(travail)
    try:
        import matplotlib  # noqa: F401
        import skimage  # noqa: F401
        import yaml  # noqa: F401
    except ImportError:
        executer(travail, ["-m", "pip", "install", "-q", "-r", "requirements-cloud.txt"])
    dernier = travail / "outputs" / "cloud" / "version_a" / "checkpoints" / "dernier.pt"
    commande = ["-m", "src.partie_c.version_a.train", "--config", "configs/version_a_cloud.yaml", "--entrainement-complet"]
    if dernier.is_file():
        commande.append("--reprise")
    executer(travail, commande)
    meilleur = travail / "outputs" / "cloud" / "version_a" / "checkpoints" / "meilleur.pt"
    if not meilleur.is_file():
        raise SystemExit("ENTRAINEMENT_SANS_MEILLEUR")
    test = trouver("PAQUET_TEST_SCELLE.txt")
    if test is None:
        print("TEST_ABSENT_EVALUATION_REPORTEE", flush=True)
        return
    lier_arbre(test, travail)
    print("TEST_LIE_APRES_CHECKPOINT", flush=True)
    executer(travail, ["-m", "src.partie_c.version_a.evaluer", "--config", "configs/version_a_cloud.yaml", "--evaluation-finale"])


if __name__ == "__main__":
    main()
