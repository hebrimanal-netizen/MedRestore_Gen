# -*- coding: utf-8 -*-
"""Contrôles courts de la préparation cloud. N'entraîne pas et n'écrit pas dans la fumée."""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import torch

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from src.partie_c.version_a.config import charger_configuration
from src.partie_c.version_a.dataset import JeuPairesDose, construire_index, filtrer_split, lire_splits
from src.partie_c.version_a.train import (
    choisir_precision,
    construire_diffusion,
    construire_modele,
    construire_optimiseur,
    creer_chargeur,
    pas_apprentissage,
)
from src.partie_c.version_a.utils import (
    appareil_effectif,
    empreinte_configuration,
    exiger_fini,
    reprendre_checkpoint,
    sauver_checkpoint,
    verifier_compatibilite,
    verifier_espace,
)


def main() -> dict:
    locale = charger_configuration(RACINE / "configs" / "version_a.yaml")
    nuage = charger_configuration(RACINE / "configs" / "version_a_cloud.yaml")
    if empreinte_configuration(locale.vers_dict()) != empreinte_configuration(nuage.vers_dict()):
        raise RuntimeError("La configuration cloud ne reprend pas les choix scientifiques locaux.")
    if nuage.graine != 42 or locale.graine != 42:
        raise RuntimeError("La graine a changé.")
    entrees = construire_index(RACINE)
    splits = lire_splits(RACINE)
    test = set(splits["test"])
    train = filtrer_split(entrees, "train")
    validation = filtrer_split(entrees, "validation")
    try:
        filtrer_split(entrees, "test")
    except RuntimeError:
        test_bloque = True
    else:
        raise RuntimeError("Le split test aurait été chargé.")
    if any(entree["patient"] in test for entree in train + validation):
        raise RuntimeError("Patient test dans train ou validation.")
    if any(entree["patient"] == "C158" for entree in entrees):
        raise RuntimeError("C158 dans l'index.")
    jeu = JeuPairesDose(RACINE, train, locale.taille_image, False, locale.graine, "apprentissage")
    chargeur = creer_chargeur(jeu, locale, appareil_effectif("cpu"), False, None)
    lot = next(iter(chargeur))
    if any(patient in test for patient in lot["patient"]):
        raise RuntimeError("Le lot chargé contient un patient test.")
    appareil = appareil_effectif("cpu")
    modele = construire_modele(locale).to(appareil)
    diffusion = construire_diffusion(locale).to(appareil)
    optimiseur = construire_optimiseur(locale, modele)
    perte = pas_apprentissage(modele, diffusion, optimiseur, lot, appareil, locale.clip_gradient)
    if not math.isfinite(perte):
        raise RuntimeError("Perte non finie.")
    try:
        exiger_fini(float("nan"), "nan attendu")
    except FloatingPointError:
        nan_bloque = True
    else:
        raise RuntimeError("Un NaN aurait été accepté.")
    try:
        choisir_precision(nuage, appareil)
    except RuntimeError as erreur:
        precision = str(erreur)
    else:
        raise RuntimeError("La précision mixte se serait activée sans CUDA.")
    dossier = RACINE / "outputs" / "cloud_preparation" / "essai_technique"
    if dossier.exists():
        shutil.rmtree(dossier)
    dossier.mkdir(parents=True)
    chemin = dossier / "dernier.pt"
    configuration = locale.vers_dict()
    sauver_checkpoint(chemin, modele, optimiseur, 0, 1, configuration, locale.graine, perte, marque="essai_technique")
    with torch.no_grad():
        modele.entree.weight.add_(0.2)
    perturbe = modele.entree.weight.detach().clone()
    reprendre_checkpoint(chemin, modele, optimiseur, appareil, configuration, autoriser_essai=True)
    if torch.allclose(modele.entree.weight, perturbe):
        raise RuntimeError("La reprise technique n'a pas restauré les poids.")
    try:
        reprendre_checkpoint(chemin, modele, optimiseur, appareil, configuration, autoriser_essai=False)
    except RuntimeError:
        essai_refuse = True
    else:
        raise RuntimeError("Un essai technique aurait été repris comme entraînement.")
    ancienne = configuration | {"graine": 7}
    charge = torch.load(chemin, map_location="cpu", weights_only=False)
    try:
        verifier_compatibilite(charge, ancienne, autoriser_essai=True)
    except RuntimeError:
        graine_refusee = True
    else:
        raise RuntimeError("Une graine différente aurait été acceptée.")
    fumee = RACINE / "outputs" / "partie_c" / "version_a" / "checkpoints" / "dernier.pt"
    try:
        reprendre_checkpoint(fumee, modele, optimiseur, appareil, configuration, autoriser_essai=False)
    except RuntimeError:
        fumee_refusee = True
    else:
        raise RuntimeError("Le checkpoint de fumée aurait été repris.")
    espace = verifier_espace(RACINE, 1024**3)
    bilan = {
        "cuda_disponible": torch.cuda.is_available(),
        "precision_mixte_executee": False,
        "precision_message": precision,
        "test_bloque": test_bloque,
        "nan_bloque": nan_bloque,
        "essai_refuse_comme_entrainement": essai_refuse,
        "graine_differente_refusee": graine_refusee,
        "fumee_refusee": fumee_refusee,
        "perte_un_pas": perte,
        "patient_lot": lot["patient"][0],
        "split_lot": lot["split"][0],
        "forme": list(lot["x0"].shape),
        "coupes_train": len(train),
        "coupes_validation": len(validation),
        "patients_test": len(test),
        "espace_suffisant_1gio": espace["suffisant"],
        "espace_libre_octets": espace["libre"],
        "empreintes_identiques": True,
        "entrainement_complet": False,
    }
    destination = RACINE / "outputs" / "cloud_preparation" / "test_technique.json"
    destination.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bilan, indent=2, ensure_ascii=False))
    return bilan


if __name__ == "__main__":
    main()
