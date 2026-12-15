# -*- coding: utf-8 -*-
"""Outils Version C : graine, lecture d'une coupe, configuration, gardes.

Aucun fichier de Version A ou de Version B n'est écrit par ce module.
"""

from __future__ import annotations

import os
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import yaml
from numpy.lib import format as format_npy


def preparer_repertoires_temporaires(racine: Path) -> None:
    """Dirige TEMP, TMP, TMPDIR et MPLCONFIGDIR vers le disque du projet."""
    dossier = racine / "temp"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR"):
        os.environ[nom] = str(dossier)


def fixer_graine(graine: int) -> None:
    """Fixe les générateurs Python, NumPy et PyTorch. Seed de référence : 42."""
    random.seed(graine)
    np.random.seed(graine)
    torch.manual_seed(graine)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(graine)


def appareil_effectif(demande: str) -> torch.device:
    """Choisit CPU si CUDA est absent. Ne suppose jamais un GPU."""
    if demande == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA a été demandé, mais cette installation de PyTorch ne le fournit pas.")
        return torch.device("cuda")
    if demande == "cpu":
        return torch.device("cpu")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def lire_coupe_npy(chemin: Path, index: int) -> np.ndarray:
    """Lit une seule coupe float32 256×256, sans charger le volume."""
    try:
        with chemin.open("rb") as flux:
            version = format_npy.read_magic(flux)
            if version == (1, 0):
                forme, fortran, dtype = format_npy.read_array_header_1_0(flux)
            elif version == (2, 0):
                forme, fortran, dtype = format_npy.read_array_header_2_0(flux)
            else:
                raise OSError(f"En-tête NPY non pris en charge : {chemin}")
            if fortran:
                raise OSError(f"Volume en ordre Fortran, lecture refusée : {chemin}")
            if dtype.str not in ("<f4", "|f4") or tuple(forme[1:]) != (256, 256):
                raise OSError(f"Géométrie inattendue {forme} {dtype} : {chemin}")
            if index < 0 or index >= int(forme[0]):
                raise OSError(f"Indice {index} hors volume de longueur {forme[0]} : {chemin}")
            debut = flux.tell()
            flux.seek(debut + index * 256 * 256 * 4)
            brut = flux.read(256 * 256 * 4)
    except OSError:
        raise
    if len(brut) != 256 * 256 * 4:
        raise OSError(f"Lecture incomplète de la coupe {index} : {chemin}")
    return np.frombuffer(brut, dtype="<f4").copy().reshape(256, 256)


def exiger_fini(valeur, message: str) -> None:
    """Arrête le pas si une perte ou un gradient n'est pas fini."""
    if isinstance(valeur, torch.Tensor):
        fini = bool(torch.isfinite(valeur).all().item())
    else:
        fini = valeur == valeur and valeur not in (float("inf"), float("-inf"))
    if not fini:
        raise FloatingPointError(message)


def exiger_dossier_version_c(chemin: Path) -> Path:
    """Refuse tout dossier de sortie qui appartiendrait à Version A ou B."""
    resolu = chemin.resolve()
    texte = str(resolu).replace("\\", "/").lower()
    if "version_a" in texte or "version_b" in texte:
        raise RuntimeError(f"Écriture refusée dans un chemin Version A ou B : {resolu}")
    if "version_c" not in texte:
        raise RuntimeError(f"Le dossier de sortie doit appartenir à Version C : {resolu}")
    return resolu


def decrire_tenseur(tenseur: torch.Tensor) -> dict:
    """min, max, moyenne et forme d'un tenseur fini."""
    plat = tenseur.detach().cpu().float()
    return {
        "forme": list(plat.shape),
        "min": float(plat.min()),
        "max": float(plat.max()),
        "moyenne": float(plat.mean()),
        "fini": bool(torch.isfinite(plat).all()),
    }


@dataclass
class Configuration:
    graine: int
    appareil: str
    taille_image: int
    taille_source: int
    batch: int
    workers: int
    canaux_base: int
    multiplicateurs: tuple
    blocs_residuels: int
    attention_au_goulot: bool
    dimension_temps: int
    pas_diffusion: int
    calendrier: str
    beta_debut: float
    beta_fin: float
    espace: str
    clip_r0: bool
    borne_r0: float
    optimiseur: str
    taux_apprentissage: float
    weight_decay: float
    epoques: int
    patience: int
    clip_gradient: float
    precision_mixte: bool
    intervalle_sauvegarde_secondes: int
    pas_ddim_figures: int
    dossier_sortie: str
    pin_memory: bool
    precision_mode: str
    pas_journal: int
    reserve_gio: float
    formulation: str
    lambda_contours: float
    methode_contours: str
    bf16_materiel_seulement: bool

    def vers_dict(self) -> dict:
        return {
            "graine": self.graine,
            "appareil": self.appareil,
            "taille_image": self.taille_image,
            "taille_source": self.taille_source,
            "batch": self.batch,
            "workers": self.workers,
            "canaux_base": self.canaux_base,
            "multiplicateurs": list(self.multiplicateurs),
            "blocs_residuels": self.blocs_residuels,
            "attention_au_goulot": self.attention_au_goulot,
            "dimension_temps": self.dimension_temps,
            "pas_diffusion": self.pas_diffusion,
            "calendrier": self.calendrier,
            "beta_debut": self.beta_debut,
            "beta_fin": self.beta_fin,
            "espace": self.espace,
            "clip_r0": self.clip_r0,
            "borne_r0": self.borne_r0,
            "optimiseur": self.optimiseur,
            "taux_apprentissage": self.taux_apprentissage,
            "weight_decay": self.weight_decay,
            "epoques": self.epoques,
            "patience": self.patience,
            "clip_gradient": self.clip_gradient,
            "precision_mixte": self.precision_mixte,
            "intervalle_sauvegarde_secondes": self.intervalle_sauvegarde_secondes,
            "pas_ddim_figures": self.pas_ddim_figures,
            "dossier_sortie": self.dossier_sortie,
            "pin_memory": self.pin_memory,
            "precision_mode": self.precision_mode,
            "pas_journal": self.pas_journal,
            "reserve_gio": self.reserve_gio,
            "formulation": self.formulation,
            "lambda_contours": self.lambda_contours,
            "methode_contours": self.methode_contours,
            "bf16_materiel_seulement": self.bf16_materiel_seulement,
        }


def charger_configuration(chemin: Path) -> Configuration:
    with chemin.open(encoding="utf-8") as flux:
        brut = yaml.safe_load(flux)
    return Configuration(
        graine=int(brut["graine"]),
        appareil=str(brut["appareil"]),
        taille_image=int(brut["taille_image"]),
        taille_source=int(brut["taille_source"]),
        batch=int(brut["batch"]),
        workers=int(brut["workers"]),
        canaux_base=int(brut["canaux_base"]),
        multiplicateurs=tuple(int(v) for v in brut["multiplicateurs"]),
        blocs_residuels=int(brut["blocs_residuels"]),
        attention_au_goulot=bool(brut["attention_au_goulot"]),
        dimension_temps=int(brut["dimension_temps"]),
        pas_diffusion=int(brut["pas_diffusion"]),
        calendrier=str(brut["calendrier"]),
        beta_debut=float(brut["beta_debut"]),
        beta_fin=float(brut["beta_fin"]),
        espace=str(brut["espace"]),
        clip_r0=bool(brut.get("clip_r0", True)),
        borne_r0=float(brut.get("borne_r0", 1.0)),
        optimiseur=str(brut["optimiseur"]),
        taux_apprentissage=float(brut["taux_apprentissage"]),
        weight_decay=float(brut["weight_decay"]),
        epoques=int(brut["epoques"]),
        patience=int(brut["patience"]),
        clip_gradient=float(brut["clip_gradient"]),
        precision_mixte=bool(brut["precision_mixte"]),
        intervalle_sauvegarde_secondes=int(brut["intervalle_sauvegarde_secondes"]),
        pas_ddim_figures=int(brut["pas_ddim_figures"]),
        dossier_sortie=str(brut["dossier_sortie"]),
        pin_memory=bool(brut.get("pin_memory", False)),
        precision_mode=str(brut.get("precision_mode", "auto" if brut.get("precision_mixte") else "aucun")),
        pas_journal=int(brut.get("pas_journal", 20)),
        reserve_gio=float(brut.get("reserve_gio", 5)),
        formulation=str(brut.get("formulation", "version_c_epsilon_residuel_contours")),
        lambda_contours=float(brut.get("lambda_contours", 0.1)),
        methode_contours=str(brut.get("methode_contours", "sobel")),
        bf16_materiel_seulement=bool(brut.get("bf16_materiel_seulement", True)),
    )
