# -*- coding: utf-8 -*-
"""Liste des fichiers train et validation. Aucune écriture dans les sources."""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

from numpy.lib import format as format_npy


def entete_npy(chemin: Path) -> tuple:
    with chemin.open("rb") as flux:
        version = format_npy.read_magic(flux)
        if version == (1, 0):
            forme, fortran, dtype = format_npy.read_array_header_1_0(flux)
        elif version == (2, 0):
            forme, fortran, dtype = format_npy.read_array_header_2_0(flux)
        else:
            raise OSError(f"En-tête NPY refusé : {chemin}")
    return tuple(int(v) for v in forme), bool(fortran), dtype.str


def empreinte_sha256(chemin: Path) -> str:
    import time

    dernier = None
    for essai in range(6):
        digest = hashlib.sha256()
        try:
            with chemin.open("rb") as flux:
                while True:
                    bloc = flux.read(1024 * 1024)
                    if not bloc:
                        break
                    digest.update(bloc)
            return digest.hexdigest()
        except OSError as erreur:
            dernier = erreur
            time.sleep(min(2 * (essai + 1), 10))
    raise OSError(f"Lecture impossible après reprises : {chemin.name}") from dernier


def _lire_ids(chemin: Path) -> list[str]:
    return [ligne.strip() for ligne in chemin.read_text(encoding="utf-8").splitlines() if ligne.strip()]


def lister_fichiers(racine: Path) -> list[dict]:
    """Fichiers nécessaires à l'entraînement, sans aucun volume de test."""
    splits = {nom: _lire_ids(racine / "data" / "splits" / f"{nom}.txt") for nom in ("train", "validation", "test")}
    test = set(splits["test"])
    if "C158" not in set(splits["train"]):
        raise RuntimeError("C158 devrait rester dans le split train gelé, comme patient exclu.")
    with (racine / "outputs" / "partie_b" / "bilan_global_dataset.csv").open(encoding="utf-8", newline="") as flux:
        bilan = list(csv.DictReader(flux))
    if any(ligne["patient"] == "C158" for ligne in bilan):
        raise RuntimeError("C158 est présent dans le bilan retenu.")
    fichiers = []
    patients = {"train": set(), "validation": set()}
    for ligne in bilan:
        patient = ligne["patient"]
        split = ligne["split"]
        if patient in test or split == "test":
            continue
        if split not in ("train", "validation"):
            raise RuntimeError(f"Split inattendu pour {patient}")
        if patient == "C158":
            raise RuntimeError("C158 ne doit pas être copié.")
        patients[split].add(patient)
        n_clean = int(ligne["n_clean"])
        propres = racine / "data" / "processed" / f"{patient}.npy"
        fichiers.append(_decouvrir(racine, propres, patient, split, "clean", (n_clean, 256, 256)))
        if ligne["groupe"] == "complet":
            if split != "train":
                raise RuntimeError(f"Volume complet hors train : {patient}")
            base = racine / "outputs" / "partie_b" / "paires" / "y"
            forme = (n_clean, 256, 256)
        elif ligne["groupe"] == "echantillon":
            base = racine / "outputs" / "partie_b" / "echantillon_100" / "y"
            forme = (100, 256, 256)
        else:
            raise RuntimeError(ligne["groupe"])
        for dose in ("dose25", "dose10"):
            fichiers.append(_decouvrir(racine, base / dose / f"{patient}.npy", patient, split, dose, forme))
    if patients["train"] & test or patients["validation"] & test:
        raise RuntimeError("Un patient test est entré dans la liste de transfert.")
    if "C158" in patients["train"] or "C158" in patients["validation"]:
        raise RuntimeError("C158 est entré dans la liste de transfert.")
    metadonnees = [
        racine / "data" / "splits" / "train.txt",
        racine / "data" / "splits" / "validation.txt",
        racine / "data" / "splits" / "test.txt",
        racine / "data" / "splits" / "protocole.json",
        racine / "outputs" / "partie_b" / "bilan_global_dataset.csv",
        racine / "outputs" / "partie_b" / "echantillon_100" / "manifeste_selection.csv",
        racine / "outputs" / "partie_b" / "echantillon_100" / "manifeste_paires.csv",
    ]
    for chemin in metadonnees:
        if not chemin.is_file():
            raise OSError(f"Métadonnée absente : {chemin}")
        fichiers.append(
            {
                "chemin": chemin,
                "relatif": chemin.relative_to(racine).as_posix(),
                "patient": "",
                "split": "metadonnee",
                "role": "metadonnee",
                "octets": chemin.stat().st_size,
                "forme_attendue": "",
                "forme_lue": "",
                "dtype": "",
            }
        )
    return fichiers


def lister_fichiers_test(racine: Path) -> list[dict]:
    """Volumes du test, tenus hors du jeu d'entraînement.

    Ils ne sont destinés qu'à l'évaluation finale, après le choix du
    checkpoint sur la perte de validation.
    """
    splits = {nom: _lire_ids(racine / "data" / "splits" / f"{nom}.txt") for nom in ("train", "validation", "test")}
    test_ids = set(splits["test"])
    if test_ids & set(splits["train"]) or test_ids & set(splits["validation"]):
        raise RuntimeError("Le split test recouvre train ou validation.")
    with (racine / "outputs" / "partie_b" / "bilan_global_dataset.csv").open(encoding="utf-8", newline="") as flux:
        bilan = list(csv.DictReader(flux))
    fichiers = []
    patients = set()
    for ligne in bilan:
        if ligne["split"] != "test":
            continue
        patient = ligne["patient"]
        if patient not in test_ids:
            raise RuntimeError(f"Patient test du bilan absent de test.txt : {patient}")
        if patient == "C158":
            raise RuntimeError("C158 ne doit pas entrer dans l'évaluation.")
        patients.add(patient)
        n_clean = int(ligne["n_clean"])
        fichiers.append(
            _decouvrir(
                racine,
                racine / "data" / "processed" / f"{patient}.npy",
                patient,
                "test",
                "clean",
                (n_clean, 256, 256),
            )
        )
        if ligne["groupe"] != "echantillon":
            raise RuntimeError(f"Patient test hors échantillon : {patient} ({ligne['groupe']})")
        base = racine / "outputs" / "partie_b" / "echantillon_100" / "y"
        for dose in ("dose25", "dose10"):
            fichiers.append(
                _decouvrir(racine, base / dose / f"{patient}.npy", patient, "test", dose, (100, 256, 256))
            )
    if patients != test_ids:
        manquants = sorted(test_ids - patients)
        raise RuntimeError(f"Patients test incomplets : {manquants}")
    return fichiers


def _decouvrir(racine: Path, chemin: Path, patient: str, split: str, role: str, forme_attendue: tuple) -> dict:
    if not chemin.is_file():
        raise OSError(f"Fichier absent : {chemin}")
    forme, fortran, dtype = entete_npy(chemin)
    if fortran or dtype not in ("<f4", "|f4") or forme != forme_attendue:
        raise RuntimeError(f"Volume inattendu {chemin} : {forme} {dtype} fortran={fortran}, attendu {forme_attendue}")
    return {
        "chemin": chemin,
        "relatif": chemin.relative_to(racine).as_posix(),
        "patient": patient,
        "split": split,
        "role": role,
        "octets": chemin.stat().st_size,
        "forme_attendue": "x".join(str(v) for v in forme_attendue),
        "forme_lue": "x".join(str(v) for v in forme),
        "dtype": dtype,
    }
