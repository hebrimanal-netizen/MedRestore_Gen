# -*- coding: utf-8 -*-
"""Adaptateur indépendant des paires CLEAN / dose, résidu calculé à la volée.

Les volumes ne sont pas chargés en mémoire. Chaque élément associe une coupe
CLEAN à une image DOSE25 ou DOSE10 du même patient. Le résidu r0 = x - y
est calculé au moment de la lecture, pas stocké.
Le test n'est construit que si l'appel l'autorise explicitement.
Ce module n'écrit rien et n'importe pas Version A.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from .utils import lire_coupe_npy


DOSES = ("dose25", "dose10")


def _lire_ids(chemin: Path) -> list[str]:
    return [ligne.strip() for ligne in chemin.read_text(encoding="utf-8").splitlines() if ligne.strip()]


def lire_splits(racine: Path) -> dict[str, list[str]]:
    return {nom: _lire_ids(racine / "data" / "splits" / f"{nom}.txt") for nom in ("train", "validation", "test")}


def construire_index(racine: Path) -> list[dict]:
    """Reconstruit les 17 411 coupes à partir du bilan et des manifestes, sans les modifier."""
    bilan_chemin = racine / "outputs" / "partie_b" / "bilan_global_dataset.csv"
    selection_chemin = racine / "outputs" / "partie_b" / "echantillon_100" / "manifeste_selection.csv"
    paires_chemin = racine / "outputs" / "partie_b" / "echantillon_100" / "manifeste_paires.csv"
    try:
        with bilan_chemin.open(encoding="utf-8", newline="") as flux:
            bilan = list(csv.DictReader(flux))
        with selection_chemin.open(encoding="utf-8", newline="") as flux:
            selection = list(csv.DictReader(flux))
        with paires_chemin.open(encoding="utf-8", newline="") as flux:
            paires = list(csv.DictReader(flux))
    except OSError:
        raise

    splits = lire_splits(racine)
    split_de = {}
    for nom, identifiants in splits.items():
        for identifiant in identifiants:
            if identifiant in split_de:
                raise RuntimeError(f"Patient présent dans deux splits : {identifiant}")
            split_de[identifiant] = nom

    indices = defaultdict(list)
    for ligne in selection:
        if ligne["statut_controle"] != "acceptee":
            continue
        indices[ligne["patient_id"]].append(int(ligne["indice_original"]))

    indices_paires = defaultdict(lambda: {"25": [], "10": []})
    for ligne in paires:
        if ligne["statut"] != "ecrit":
            continue
        indices_paires[ligne["patient_id"]][ligne["dose"]].append(int(ligne["indice_original"]))

    entrees = []
    complets = echantillon = 0
    for ligne in bilan:
        if ligne["aligne"] != "oui":
            raise RuntimeError(f"Patient non aligné : {ligne['patient']}")
        patient = ligne["patient"]
        if patient == "C158":
            raise RuntimeError("C158 ne doit pas figurer dans le bilan retenu.")
        if split_de.get(patient) != ligne["split"]:
            raise RuntimeError(f"Split incohérent pour {patient}")
        groupe = ligne["groupe"]
        if groupe == "complet":
            if ligne["split"] != "train":
                raise RuntimeError(f"Volume complet hors train : {patient}")
            n = int(ligne["n_clean"])
            if int(ligne["n_dose25"]) != n or int(ligne["n_dose10"]) != n:
                raise RuntimeError(f"Longueurs dose inégales pour {patient}")
            for indice in range(n):
                entrees.append(
                    {
                        "patient": patient,
                        "groupe": "complet",
                        "split": ligne["split"],
                        "indice": indice,
                        "position": indice,
                    }
                )
            complets += 1
        elif groupe == "echantillon":
            liste = indices[patient]
            if len(liste) != 100:
                raise RuntimeError(f"{patient} n'a pas 100 indices acceptés.")
            if indices_paires[patient]["25"] != liste or indices_paires[patient]["10"] != liste:
                raise RuntimeError(f"Indices dose désalignés pour {patient}")
            for position, indice in enumerate(liste):
                entrees.append(
                    {
                        "patient": patient,
                        "groupe": "echantillon",
                        "split": ligne["split"],
                        "indice": indice,
                        "position": position,
                    }
                )
            echantillon += 1
        else:
            raise RuntimeError(f"Groupe inconnu : {groupe}")

    if complets != 34 or echantillon != 64 or len(entrees) != 17411:
        raise RuntimeError(
            f"Inventaire inattendu : {complets} complets, {echantillon} échantillonnés, {len(entrees)} coupes."
        )
    if any(entree["patient"] == "C158" for entree in entrees):
        raise RuntimeError("C158 est entré dans l'index.")
    return entrees


def filtrer_split(entrees: list[dict], split: str, autoriser_test: bool = False) -> list[dict]:
    if split == "test" and not autoriser_test:
        raise RuntimeError("Le split test est réservé à l'évaluation finale.")
    if split not in ("train", "validation", "test"):
        raise RuntimeError(f"Split inconnu : {split}")
    return [entree for entree in entrees if entree["split"] == split]


class JeuPairesResidu(Dataset):
    """Une entrée sur deux alterne DOSE25 et DOSE10. r0 = CLEAN - dose, à la volée."""

    def __init__(
        self,
        racine: Path,
        entrees: list[dict],
        taille_image: int,
        aleatoire: bool,
        graine: int,
        usage: str = "apprentissage",
    ) -> None:
        if usage not in ("apprentissage", "validation", "evaluation_finale"):
            raise ValueError(usage)
        self.racine = racine
        self.entrees = entrees
        self.taille_image = taille_image
        self.aleatoire = aleatoire
        self.graine = graine
        self.usage = usage
        if taille_image > 256 or taille_image < 16:
            raise ValueError("La taille demandée doit rester entre 16 et 256.")

    def __len__(self) -> int:
        return len(self.entrees) * 2

    def _chemin(self, entree: dict, dose: str) -> Path:
        patient = entree["patient"]
        if dose == "clean":
            return self.racine / "data" / "processed" / f"{patient}.npy"
        if entree["groupe"] == "complet":
            return self.racine / "outputs" / "partie_b" / "paires" / "y" / dose / f"{patient}.npy"
        return self.racine / "outputs" / "partie_b" / "echantillon_100" / "y" / dose / f"{patient}.npy"

    def _extraire(self, image: np.ndarray, cle: int) -> np.ndarray:
        if self.taille_image == 256:
            return image
        marge = 256 - self.taille_image
        if self.aleatoire:
            generateur = np.random.Generator(np.random.PCG64(self.graine + cle))
            i0 = int(generateur.integers(0, marge + 1))
            j0 = int(generateur.integers(0, marge + 1))
        else:
            i0 = j0 = marge // 2
        return image[i0 : i0 + self.taille_image, j0 : j0 + self.taille_image]

    def __getitem__(self, index: int) -> dict:
        entree = self.entrees[index // 2]
        dose = DOSES[index % 2]
        if entree["split"] == "test" and self.usage != "evaluation_finale":
            raise RuntimeError("Une coupe test a été demandée hors de l'évaluation finale.")
        if self.usage == "apprentissage" and entree["split"] != "train":
            raise RuntimeError("L'apprentissage ne peut lire que le split train.")
        if self.usage == "validation" and entree["split"] != "validation":
            raise RuntimeError("La validation ne peut lire que le split validation.")
        position_dose = entree["position"]
        try:
            propre = lire_coupe_npy(self._chemin(entree, "clean"), entree["indice"])
            bruitee = lire_coupe_npy(self._chemin(entree, dose), position_dose)
        except OSError as erreur:
            raise OSError(
                f"Lecture impossible : patient {entree['patient']}, "
                f"indice {entree['indice']}, dose {dose}, split {entree['split']}"
            ) from erreur
        cle = index + 17 * entree["indice"]
        propre = self._extraire(propre, cle)
        bruitee = self._extraire(bruitee, cle)
        if propre.dtype != np.float32 or not propre.flags["C_CONTIGUOUS"]:
            propre = np.ascontiguousarray(propre, dtype=np.float32)
        if bruitee.dtype != np.float32 or not bruitee.flags["C_CONTIGUOUS"]:
            bruitee = np.ascontiguousarray(bruitee, dtype=np.float32)
        x0 = torch.from_numpy(propre).unsqueeze(0)
        y = torch.from_numpy(bruitee).unsqueeze(0)
        r0 = x0 - y
        return {
            "x0": x0,
            "y": y,
            "r0": r0,
            "patient": entree["patient"],
            "split": entree["split"],
            "groupe": entree["groupe"],
            "indice": entree["indice"],
            "dose": dose,
        }
