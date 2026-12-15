# -*- coding: utf-8 -*-
"""Outils communs : graine, lecture d'une coupe, checkpoints."""

from __future__ import annotations

import os
import random
import shutil
from pathlib import Path

import numpy as np
import torch
from numpy.lib import format as format_npy


def preparer_repertoires_temporaires(racine: Path) -> None:
    """Dirige les fichiers temporaires vers le disque du projet."""
    dossier = racine / "temp"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR"):
        os.environ.setdefault(nom, str(dossier))


def fixer_graine(graine: int) -> None:
    """Fixe les générateurs utilisés par le tirage des pas et des lots."""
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


SCHEMA_CHECKPOINT = 1
FORMULATION = "version_a_epsilon"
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
    "clip_x0",
    "optimiseur",
)
MARQUES_NON_ENTRAINEES = {"fumee_locale", "essai_technique"}


def empreinte_configuration(configuration: dict) -> str:
    """Empreinte des choix scientifiques. Le lot et le GPU n'en font pas partie."""
    import hashlib
    import json

    stable = {}
    for cle in CLES_COMPATIBILITE:
        valeur = configuration[cle]
        if isinstance(valeur, tuple):
            valeur = list(valeur)
        stable[cle] = valeur
    brut = json.dumps(stable, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(brut).hexdigest()


def verifier_espace(chemin: Path, reserve_octets: int) -> dict:
    """Mesure l'espace libre du disque qui porte le chemin."""
    ancre = chemin if chemin.exists() else chemin.parent
    usage = shutil.disk_usage(ancre)
    return {
        "chemin": str(ancre),
        "total": usage.total,
        "libre": usage.free,
        "reserve": reserve_octets,
        "suffisant": usage.free >= reserve_octets,
    }


def exiger_fini(valeur, message: str) -> None:
    """Arrête le pas si une perte ou un gradient n'est pas fini."""
    if isinstance(valeur, torch.Tensor):
        fini = bool(torch.isfinite(valeur).all().item())
    else:
        fini = valeur == valeur and valeur not in (float("inf"), float("-inf"))
    if not fini:
        raise FloatingPointError(message)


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
) -> None:
    """Écrit un checkpoint atomique. Une erreur disque arrête l'écriture."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(chemin.suffix + ".part")
    charge = {
        "schema": SCHEMA_CHECKPOINT,
        "formulation": FORMULATION,
        "marque": marque,
        "empreinte": empreinte_configuration(configuration),
        "torch": torch.__version__,
        "modele": modele.state_dict(),
        "optimiseur": optimiseur.state_dict(),
        "epoque": epoque,
        "pas_global": pas_global,
        "configuration": configuration,
        "graine": graine,
        "meilleure_perte": meilleure_perte,
        "sans_progres": sans_progres,
        "torch_rng": torch.get_rng_state(),
    }
    if generateur is not None:
        charge["generateur"] = generateur.get_state()
    if torch.cuda.is_available():
        charge["cuda_rng"] = torch.cuda.get_rng_state_all()
    try:
        torch.save(charge, temporaire)
        temporaire.replace(chemin)
    except OSError:
        if temporaire.exists():
            temporaire.unlink()
        raise


def promouvoir_meilleur(dossier: Path, source: Path) -> None:
    """Conserve le meilleur précédent avant de le remplacer."""
    meilleur = dossier / "meilleur.pt"
    precedent = dossier / "meilleur_precedent.pt"
    if meilleur.exists():
        shutil.copy2(meilleur, precedent)
    shutil.copy2(source, meilleur)


def verifier_compatibilite(charge: dict, configuration: dict, autoriser_essai: bool = False) -> None:
    """Refuse une reprise si le checkpoint ne correspond pas à la version A."""
    if int(charge.get("schema", 0)) != SCHEMA_CHECKPOINT:
        raise RuntimeError(
            "Checkpoint sans schéma compatible. Les fichiers de fumée antérieurs ne sont pas un modèle entraîné."
        )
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
    """Ramène un état RNG uint8 sur CPU. Aucune conversion de dtype."""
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
    if not torch.equal(cpu, etat.detach().cpu()):
        raise RuntimeError(f"{nom} : la copie CPU n'a pas préservé l'état RNG. Checkpoint conservé.")
    return cpu.contiguous()


def reprendre_checkpoint(
    chemin: Path,
    modele,
    optimiseur,
    appareil: torch.device,
    configuration: dict | None = None,
    autoriser_essai: bool = False,
    generateur: torch.Generator | None = None,
) -> dict:
    """Recharge un checkpoint après avoir vérifié sa compatibilité."""
    try:
        charge = torch.load(chemin, map_location=appareil, weights_only=False)
    except OSError:
        raise
    if configuration is not None:
        verifier_compatibilite(charge, configuration, autoriser_essai)
    modele.load_state_dict(charge["modele"])
    if optimiseur is not None and "optimiseur" in charge:
        optimiseur.load_state_dict(charge["optimiseur"])
    if "torch_rng" in charge:
        torch.set_rng_state(etat_rng_cpu(charge["torch_rng"], "torch_rng"))
    if generateur is not None and "generateur" in charge:
        generateur.set_state(etat_rng_cpu(charge["generateur"], "generateur"))
    if torch.cuda.is_available() and "cuda_rng" in charge:
        torch.cuda.set_rng_state_all(etat_rng_cpu(charge["cuda_rng"], "cuda_rng"))
    return charge
