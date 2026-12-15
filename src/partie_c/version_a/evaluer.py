# -*- coding: utf-8 -*-
"""Évaluation finale de la version A.

Le checkpoint doit déjà avoir été choisi sur la perte de validation.
Ce module ne réentraîne pas et ne choisit pas un autre modèle.
Le split test n'est lu qu'avec --evaluation-finale.
Les métriques écrites sont celles calculées ici, pas des valeurs saisies.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import torch

from .config import charger_configuration
from .dataset import JeuPairesDose, construire_index, filtrer_split, lire_splits
from .metrics import psnr, rmse, ssim
from .sample import restaurer, sauver_carte_erreur, sauver_planche_evaluation
from .train import construire_diffusion, construire_modele
from .utils import appareil_effectif, exiger_fini, preparer_repertoires_temporaires, reprendre_checkpoint


def coupes_planche(entrees: list[dict]) -> set[tuple[str, int]]:
    """Coupe médiane de chaque patient, choisie sur l'indice, avant toute métrique."""
    par_patient = defaultdict(list)
    for entree in entrees:
        par_patient[entree["patient"]].append(int(entree["indice"]))
    return {(patient, sorted(set(indices))[len(set(indices)) // 2]) for patient, indices in par_patient.items()}


def _lire_validation(chemin: Path) -> list[dict]:
    if not chemin.is_file():
        raise RuntimeError(f"Historique de validation absent : {chemin}")
    with chemin.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if not lignes:
        raise RuntimeError("L'historique de validation est vide : aucun checkpoint n'a été choisi.")
    return lignes


def _clef(patient: str, indice: int, dose: str) -> str:
    return f"{patient},{indice},{dose}"


def _deja_faits(chemin: Path) -> set[str]:
    if not chemin.is_file():
        return set()
    with chemin.open(encoding="utf-8", newline="") as flux:
        return {_clef(ligne["patient"], int(ligne["indice"]), ligne["dose"]) for ligne in csv.DictReader(flux)}


def _ajouter_ligne(chemin: Path, ligne: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not chemin.exists()
    with chemin.open("a", encoding="utf-8", newline="") as flux:
        colonnes = [
            "patient",
            "indice",
            "dose",
            "psnr",
            "ssim",
            "rmse",
            "psnr_dose",
            "ssim_dose",
            "rmse_dose",
            "finie",
        ]
        ecrivain = csv.DictWriter(flux, fieldnames=colonnes)
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerow(ligne)


def _moyennes(lignes: list[dict]) -> dict:
    sommes = defaultdict(lambda: defaultdict(float))
    comptes = defaultdict(int)
    for ligne in lignes:
        comptes[ligne["dose"]] += 1
        comptes["toutes"] += 1
        for cle in ("psnr", "ssim", "rmse", "psnr_dose", "ssim_dose", "rmse_dose"):
            valeur = float(ligne[cle])
            sommes[ligne["dose"]][cle] += valeur
            sommes["toutes"][cle] += valeur
    return {
        dose: {cle: sommes[dose][cle] / comptes[dose] for cle in sommes[dose]} | {"n": comptes[dose]}
        for dose in sommes
    }


def evaluer(config, racine: Path) -> dict:
    preparer_repertoires_temporaires(racine)
    appareil = appareil_effectif(config.appareil)
    if appareil.type != "cuda":
        raise RuntimeError("L'évaluation finale demande le GPU CUDA. Elle n'est pas lancée sur CPU.")
    dossier = racine / config.dossier_sortie
    checkpoints = dossier / "checkpoints"
    meilleur = checkpoints / "meilleur.pt"
    if not meilleur.is_file():
        raise RuntimeError(f"Aucun meilleur.pt : le modèle n'a pas été sélectionné. {meilleur}")
    historique = _lire_validation(dossier / "historique_validation.csv")
    pertes = [float(ligne["perte_toutes"]) for ligne in historique]
    perte_min = min(pertes)
    epoque_min = min(historique, key=lambda ligne: float(ligne["perte_toutes"]))
    modele = construire_modele(config).to(appareil)
    diffusion = construire_diffusion(config).to(appareil)
    charge = reprendre_checkpoint(meilleur, modele, None, appareil, config.vers_dict(), autoriser_essai=False)
    if charge.get("marque") != "entrainement":
        raise RuntimeError(f"Le checkpoint retenu n'est pas un entraînement : {charge.get('marque')}")
    if int(charge.get("epoque", 0)) < 1 or int(charge.get("pas_global", 0)) < 1:
        raise RuntimeError("Le checkpoint ne correspond à aucune époque terminée.")
    if abs(float(charge["meilleure_perte"]) - perte_min) > 1e-4:
        raise RuntimeError(
            "La perte du checkpoint ne correspond pas au minimum de historique_validation.csv. "
            "Évaluation refusée."
        )
    ids_test = set(lire_splits(racine)["test"])
    entrees = filtrer_split(construire_index(racine), "test", autoriser_test=True)
    if {entree["patient"] for entree in entrees} != ids_test:
        raise RuntimeError("L'index de test ne couvre pas exactement test.txt.")
    if any(entree["split"] != "test" for entree in entrees):
        raise RuntimeError("Une entrée hors test est entrée dans l'évaluation.")
    jeu = JeuPairesDose(racine, entrees, config.taille_image, False, config.graine, "evaluation_finale")
    planches = coupes_planche(entrees)
    destination = dossier / "evaluation_test"
    tableau = destination / "metriques_par_coupe.csv"
    faits = _deja_faits(tableau)
    modele.eval()
    for index in range(len(jeu)):
        exemple = jeu[index]
        if exemple["split"] != "test" or exemple["patient"] not in ids_test:
            raise RuntimeError("L'évaluation a quitté le split test.")
        clef = _clef(exemple["patient"], int(exemple["indice"]), exemple["dose"])
        if clef in faits:
            continue
        condition = exemple["y"].unsqueeze(0).to(appareil)
        reference = exemple["x0"].unsqueeze(0).to(appareil)
        restauree = restaurer(modele, diffusion, condition, "ddim", config.pas_ddim_figures)
        exiger_fini(restauree, "Image restaurée non finie.")
        mesures = {
            "psnr": psnr(reference, restauree),
            "ssim": ssim(reference, restauree),
            "rmse": rmse(reference, restauree),
            "psnr_dose": psnr(reference, condition),
            "ssim_dose": ssim(reference, condition),
            "rmse_dose": rmse(reference, condition),
        }
        for nom, valeur in mesures.items():
            exiger_fini(valeur, f"Métrique non finie ({nom}).")
        if (exemple["patient"], int(exemple["indice"])) in planches:
            titre = (
                f"{exemple['patient']} test indice {exemple['indice']} {exemple['dose']} "
                f"DDIM {config.pas_ddim_figures}"
            )
            sauver_planche_evaluation(
                destination / "figures" / f"{exemple['patient']}_{exemple['indice']}_{exemple['dose']}.png",
                reference[0],
                condition[0],
                restauree[0],
                titre,
            )
            sauver_carte_erreur(
                destination / "cartes" / f"{exemple['patient']}_{exemple['indice']}_{exemple['dose']}.png",
                reference[0],
                restauree[0],
                titre,
            )
        _ajouter_ligne(
            tableau,
            {
                "patient": exemple["patient"],
                "indice": int(exemple["indice"]),
                "dose": exemple["dose"],
                "finie": True,
                **mesures,
            },
        )
        faits.add(clef)
        if len(faits) % 50 == 0:
            print(f"EVALUATION {len(faits)}/{len(jeu)}", flush=True)
    with tableau.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if len(lignes) != len(jeu):
        raise RuntimeError(f"Évaluation incomplète : {len(lignes)} lignes pour {len(jeu)} paires.")
    bilan = {
        "entrainement_complet": True,
        "evaluation_finale": True,
        "split": "test",
        "methode": "ddim",
        "pas_ddim": config.pas_ddim_figures,
        "patch": config.taille_image,
        "source": config.taille_source,
        "fenetre": "patch central, pas un redimensionnement",
        "checkpoint": str(meilleur),
        "pas_global": int(charge["pas_global"]),
        "epoque": int(charge["epoque"]),
        "perte_validation_min": perte_min,
        "epoque_validation_min": int(epoque_min["epoque"]),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "patients": len(ids_test),
        "paires": len(lignes),
        "moyennes": _moyennes(lignes),
        "planches": sorted(f"{patient}_{indice}" for patient, indice in planches),
    }
    sortie = destination / "metriques_test.json"
    sortie.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bilan["moyennes"], indent=2, ensure_ascii=False))
    print(f"EVALUATION_OK {sortie}")
    return bilan


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--config", default="configs/version_a_cloud.yaml")
    analyseur.add_argument("--evaluation-finale", action="store_true")
    arguments = analyseur.parse_args()
    if not arguments.evaluation_finale:
        raise SystemExit("Évaluation non lancée. Le test exige --evaluation-finale, après le choix sur validation.")
    racine = Path(__file__).resolve().parents[3]
    config = charger_configuration(racine / arguments.config)
    try:
        evaluer(config, racine)
    except OSError as erreur:
        print(f"ERREUR_IO {type(erreur).__name__} {getattr(erreur, 'winerror', '')} {erreur}")
        raise SystemExit(1) from erreur
    except RuntimeError as erreur:
        print(f"EVALUATION_REFUSEE {erreur}")
        raise SystemExit(1) from erreur


if __name__ == "__main__":
    main()
