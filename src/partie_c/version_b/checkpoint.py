# -*- coding: utf-8 -*-
"""Checkpoints Version B. Aucune écriture dans les dossiers Version A."""

from __future__ import annotations

import hashlib
import json
import random
import shutil
from pathlib import Path

import numpy as np
import torch

from .utils import exiger_dossier_version_b


SCHEMA_CHECKPOINT = 1
FORMULATION = "version_b_epsilon_residuel"
CLES_COMPATIBILITE = (
    "graine",
    "taille_image",
    "taille_source",
    "canaux_base",
    "multiplicateurs",
    "blocs_residuels",
    "attention_au_goulot",
    "dimension_temps",
    "pas_diffusion",
    "calendrier",
    "beta_debut",
    "beta_fin",
    "espace",
    "clip_r0",
    "borne_r0",
    "optimiseur",
    "formulation",
)
MARQUES_NON_ENTRAINEES = {"fumee_locale", "essai_technique", "test_cpu"}


def empreinte_configuration(configuration: dict) -> str:
    """Empreinte des choix scientifiques. Le lot et le GPU n'en font pas partie."""
    stable = {}
    for cle in CLES_COMPATIBILITE:
        if cle not in configuration:
            continue
        valeur = configuration[cle]
        if isinstance(valeur, tuple):
            valeur = list(valeur)
        stable[cle] = valeur
    brut = json.dumps(stable, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(brut).hexdigest()


def verifier_espace(chemin: Path, reserve_octets: int) -> dict:
    ancre = chemin if chemin.exists() else chemin.parent
    usage = shutil.disk_usage(ancre)
    return {
        "chemin": str(ancre),
        "total": usage.total,
        "libre": usage.free,
        "reserve": reserve_octets,
        "suffisant": usage.free >= reserve_octets,
    }


def _etats_rng() -> dict:
    etat = {
        "torch_rng": torch.get_rng_state(),
        "python_rng": random.getstate(),
        "numpy_rng": np.random.get_state(),
    }
    if torch.cuda.is_available():
        etat["cuda_rng"] = torch.cuda.get_rng_state_all()
    return etat


def sauver_checkpoint(
    chemin: Path,
    modele: torch.nn.Module,
    optimiseur: torch.optim.Optimizer,
    epoque: int,
    pas_global: int,
    configuration: dict,
    graine: int,
    meilleure_perte: float,
    marque: str = "entrainement",
    sans_progres: int = 0,
    generateur: torch.Generator | None = None,
    scaler=None,
    lots_faits_dans_epoque: int | None = None,
    generateur_debut_epoque=None,
) -> None:
    """Écrit un checkpoint atomique dans un dossier Version B."""
    exiger_dossier_version_b(chemin.parent)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".part")
    charge = {
        "schema": SCHEMA_CHECKPOINT,
        "formulation": FORMULATION,
        "marque": marque,
        "empreinte": empreinte_configuration(configuration),
        "torch": torch.__version__,
        "modele": modele.state_dict(),
        "optimiseur": optimiseur.state_dict() if optimiseur is not None else None,
        "epoque": epoque,
        "pas_global": pas_global,
        "configuration": configuration,
        "graine": graine,
        "meilleure_perte": meilleure_perte,
        "sans_progres": sans_progres,
        "cible_ddpm": "epsilon",
        "cible_residuelle": "r0 = x - y",
        "reconstruction": "x_hat = y + r_hat_0",
    }
    charge.update(_etats_rng())
    if generateur is not None:
        charge["generateur"] = generateur.get_state()
    if scaler is not None:
        charge["scaler"] = scaler.state_dict()
    if lots_faits_dans_epoque is not None:
        charge["lots_faits_dans_epoque"] = int(lots_faits_dans_epoque)
    if generateur_debut_epoque is not None:
        charge["generateur_debut_epoque"] = generateur_debut_epoque
    try:
        torch.save(charge, temporaire)
        temporaire.replace(chemin)
    except OSError:
        if temporaire.exists():
            temporaire.unlink()
        raise


def promouvoir_meilleur(dossier: Path, source: Path) -> None:
    """Conserve le meilleur précédent avant de le remplacer. Critère : validation."""
    exiger_dossier_version_b(dossier)
    meilleur = dossier / "meilleur.pt"
    precedent = dossier / "meilleur_precedent.pt"
    if meilleur.exists():
        shutil.copy2(meilleur, precedent)
    shutil.copy2(source, meilleur)


def verifier_compatibilite(charge: dict, configuration: dict, autoriser_essai: bool = False) -> None:
    if int(charge.get("schema", 0)) != SCHEMA_CHECKPOINT:
        raise RuntimeError("Checkpoint sans schéma compatible Version B.")
    if charge.get("formulation") != FORMULATION:
        raise RuntimeError(f"Formulation inattendue : {charge.get('formulation')}")
    if charge.get("marque") in MARQUES_NON_ENTRAINEES and not autoriser_essai:
        raise RuntimeError(
            f"Le checkpoint marqué {charge.get('marque')} est un essai, pas un modèle entraîné. Reprise refusée."
        )
    if int(charge.get("graine")) != int(configuration["graine"]):
        raise RuntimeError("La graine du checkpoint diffère de la configuration.")
    if charge.get("empreinte") != empreinte_configuration(configuration):
        raise RuntimeError("La configuration scientifique du checkpoint ne correspond pas au fichier YAML.")


def etat_rng_cpu(etat, nom: str):
    if isinstance(etat, (list, tuple)):
        return type(etat)(etat_rng_cpu(item, f"{nom}[{i}]") for i, item in enumerate(etat))
    if not torch.is_tensor(etat):
        raise RuntimeError(f"{nom} n'est pas un tenseur RNG. Checkpoint conservé.")
    if etat.dtype != torch.uint8:
        raise RuntimeError(
            f"{nom} a le dtype {etat.dtype}, incompatible avec torch.ByteTensor. Checkpoint conservé."
        )
    cpu = etat.detach().to(device="cpu")
    if cpu.dtype != torch.uint8 or cpu.device.type != "cpu":
        raise RuntimeError(f"{nom} n'a pas pu être ramené en ByteTensor CPU. Checkpoint conservé.")
    return cpu.contiguous()


def reprendre_checkpoint(
    chemin: Path,
    modele,
    optimiseur,
    appareil: torch.device,
    configuration: dict | None = None,
    autoriser_essai: bool = False,
    generateur: torch.Generator | None = None,
    scaler=None,
) -> dict:
    try:
        charge = torch.load(chemin, map_location=appareil, weights_only=False)
    except OSError:
        raise
    if configuration is not None:
        verifier_compatibilite(charge, configuration, autoriser_essai)
    modele.load_state_dict(charge["modele"])
    if optimiseur is not None and charge.get("optimiseur") is not None:
        optimiseur.load_state_dict(charge["optimiseur"])
    if scaler is not None and "scaler" in charge:
        scaler.load_state_dict(charge["scaler"])
    if "torch_rng" in charge:
        torch.set_rng_state(etat_rng_cpu(charge["torch_rng"], "torch_rng"))
    if "python_rng" in charge:
        random.setstate(tuple(charge["python_rng"]) if isinstance(charge["python_rng"], list) else charge["python_rng"])
    if "numpy_rng" in charge:
        np.random.set_state(charge["numpy_rng"])
    if generateur is not None and "generateur" in charge:
        generateur.set_state(etat_rng_cpu(charge["generateur"], "generateur"))
    if torch.cuda.is_available() and "cuda_rng" in charge:
        torch.cuda.set_rng_state_all(etat_rng_cpu(charge["cuda_rng"], "cuda_rng"))
    return charge
