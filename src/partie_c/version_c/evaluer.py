# -*- coding: utf-8 -*-
"""Évaluation finale de la version C.

Le checkpoint doit déjà avoir été choisi sur la perte totale de validation.
Ce critère diffère de Version A et de Version B, qui sélectionnent sur la
perte de bruit. Ce module ne réentraîne pas et ne choisit pas un autre modèle.
Le split test n'est lu qu'avec --evaluation-finale.
Les métriques écrites sont celles calculées ici, pas des valeurs saisies.
L'écriture est prévue sous outputs/cloud/version_c/evaluation_test/.
Le taux de faux contours n'est calculé que si --d est fourni. Aucune valeur
de d n'est inventée.
Ce module n'est pas exécuté pendant la préparation des corrections.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import torch

from .checkpoint import reprendre_checkpoint
from .dataset import JeuPairesResidu, construire_index, filtrer_split, lire_splits
from .metrics import (
    erreur_contours,
    mesurer_temps_inference,
    psnr,
    rmse,
    ssim,
    taux_faux_contours,
    variance_multi_echantillons,
)
from .train import construire_diffusion, construire_modele
from .utils import appareil_effectif, charger_configuration, exiger_dossier_version_c, exiger_fini, preparer_repertoires_temporaires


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


def _colonnes(avec_d: bool) -> list[str]:
    colonnes = [
        "patient",
        "indice",
        "dose",
        "psnr",
        "ssim",
        "rmse",
        "erreur_contours",
        "psnr_dose",
        "ssim_dose",
        "rmse_dose",
        "erreur_contours_dose",
        "temps_inference_s",
        "variance_multi_echantillons",
        "finie",
    ]
    if avec_d:
        colonnes.insert(-1, "taux_faux_contours")
    return colonnes


def _deja_faits(chemin: Path) -> set[str]:
    if not chemin.is_file():
        return set()
    with chemin.open(encoding="utf-8", newline="") as flux:
        return {_clef(ligne["patient"], int(ligne["indice"]), ligne["dose"]) for ligne in csv.DictReader(flux)}


def _ajouter_ligne(chemin: Path, ligne: dict, avec_d: bool) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not chemin.exists()
    with chemin.open("a", encoding="utf-8", newline="") as flux:
        ecrivain = csv.DictWriter(flux, fieldnames=_colonnes(avec_d))
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerow({cle: ligne.get(cle, "") for cle in _colonnes(avec_d)})


def _moyennes(lignes: list[dict], cles: tuple[str, ...]) -> dict:
    sommes = defaultdict(lambda: defaultdict(float))
    comptes = defaultdict(int)
    for ligne in lignes:
        comptes[ligne["dose"]] += 1
        comptes["toutes"] += 1
        for cle in cles:
            if ligne.get(cle, "") == "":
                continue
            valeur = float(ligne[cle])
            sommes[ligne["dose"]][cle] += valeur
            sommes["toutes"][cle] += valeur
    resultat = {}
    for dose in sommes:
        n = comptes[dose]
        resultat[dose] = {cle: sommes[dose][cle] / n for cle in sommes[dose]}
        resultat[dose]["n"] = n
    return resultat


def evaluer(config, racine: Path, d=None, n_echantillons: int = 4) -> dict:
    preparer_repertoires_temporaires(racine)
    appareil = appareil_effectif(config.appareil)
    if appareil.type != "cuda":
        raise RuntimeError("L'évaluation finale demande le GPU CUDA. Elle n'est pas lancée sur CPU.")
    dossier = exiger_dossier_version_c(racine / config.dossier_sortie)
    checkpoints = dossier / "checkpoints"
    meilleur = checkpoints / "meilleur.pt"
    if not meilleur.is_file():
        raise RuntimeError(f"Aucun meilleur.pt : le modèle n'a pas été sélectionné. {meilleur}")
    historique = _lire_validation(dossier / "logs" / "historique_validation.csv")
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
            "La perte du checkpoint ne correspond pas au minimum de perte_toutes "
            "dans historique_validation.csv. Évaluation refusée."
        )
    ids_test = set(lire_splits(racine)["test"])
    entrees = filtrer_split(construire_index(racine), "test", autoriser_test=True)
    if {entree["patient"] for entree in entrees} != ids_test:
        raise RuntimeError("L'index de test ne couvre pas exactement test.txt.")
    if any(entree["split"] != "test" for entree in entrees):
        raise RuntimeError("Une entrée hors test est entrée dans l'évaluation.")
    jeu = JeuPairesResidu(racine, entrees, config.taille_image, False, config.graine, "evaluation_finale")
    destination = exiger_dossier_version_c(dossier / "evaluation_test")
    destination.mkdir(parents=True, exist_ok=True)
    tableau = destination / "metriques_par_coupe.csv"
    faits = _deja_faits(tableau)
    avec_d = d is not None
    modele.eval()
    cles_moyenne = [
        "psnr",
        "ssim",
        "rmse",
        "erreur_contours",
        "psnr_dose",
        "ssim_dose",
        "rmse_dose",
        "erreur_contours_dose",
        "temps_inference_s",
        "variance_multi_echantillons",
    ]
    if avec_d:
        cles_moyenne.append("taux_faux_contours")
    for index in range(len(jeu)):
        exemple = jeu[index]
        if exemple["split"] != "test" or exemple["patient"] not in ids_test:
            raise RuntimeError("L'évaluation a quitté le split test.")
        clef = _clef(exemple["patient"], int(exemple["indice"]), exemple["dose"])
        if clef in faits:
            continue
        condition = exemple["y"].unsqueeze(0).to(appareil)
        reference = exemple["x0"].unsqueeze(0).to(appareil)
        chrono = mesurer_temps_inference(
            diffusion.echantillonner_ddim, modele, condition, config.pas_ddim_figures
        )
        restauree = chrono["sortie"]
        exiger_fini(restauree, "Image restaurée non finie.")
        reconstructions = [restauree]
        for _ in range(max(0, int(n_echantillons) - 1)):
            reconstructions.append(diffusion.echantillonner_ddim(modele, condition, config.pas_ddim_figures))
        variance = variance_multi_echantillons(reconstructions)
        mesures = {
            "psnr": psnr(reference, restauree),
            "ssim": ssim(reference, restauree),
            "rmse": rmse(reference, restauree),
            "erreur_contours": erreur_contours(reference, restauree),
            "psnr_dose": psnr(reference, condition),
            "ssim_dose": ssim(reference, condition),
            "rmse_dose": rmse(reference, condition),
            "erreur_contours_dose": erreur_contours(reference, condition),
            "temps_inference_s": chrono["secondes"],
            "variance_multi_echantillons": variance["variance_moyenne"],
            "finie": True,
        }
        if avec_d:
            mesures["taux_faux_contours"] = taux_faux_contours(reference, restauree, d)
        for nom, valeur in mesures.items():
            if nom == "finie":
                continue
            exiger_fini(valeur, f"Métrique non finie ({nom}).")
        _ajouter_ligne(tableau, {"patient": exemple["patient"], "indice": int(exemple["indice"]), "dose": exemple["dose"], **mesures}, avec_d)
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
        "critere_selection": "perte_totale_validation",
        "perte_validation_min": perte_min,
        "epoque_validation_min": int(epoque_min["epoque"]),
        "lambda_contours": config.lambda_contours,
        "d_faux_contours": d,
        "d_fourni": avec_d,
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "patients": len(ids_test),
        "paires": len(lignes),
        "moyennes": _moyennes(lignes, tuple(cles_moyenne)),
        "planches": sorted(f"{patient}_{indice}" for patient, indice in coupes_planche(entrees)),
    }
    sortie = destination / "metriques_test.json"
    sortie.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bilan["moyennes"], indent=2, ensure_ascii=False))
    print(f"EVALUATION_OK {sortie}")
    return bilan


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--config", default="configs/version_c.yaml")
    analyseur.add_argument("--evaluation-finale", action="store_true")
    analyseur.add_argument("--d", default=None, help="Tolérance en pixels pour les faux contours. Obligatoire pour cette métrique. Aucune valeur par défaut.")
    arguments = analyseur.parse_args()
    if not arguments.evaluation_finale:
        raise SystemExit("Évaluation non lancée. Le test exige --evaluation-finale, après le choix sur validation.")
    racine = Path(__file__).resolve().parents[3]
    config = charger_configuration(racine / arguments.config)
    d = None if arguments.d is None or str(arguments.d).strip() == "" else arguments.d
    try:
        evaluer(config, racine, d=d)
    except OSError as erreur:
        print(f"ERREUR_IO {type(erreur).__name__} {getattr(erreur, 'winerror', '')} {erreur}")
        raise SystemExit(1) from erreur
    except RuntimeError as erreur:
        print(f"EVALUATION_REFUSEE {erreur}")
        raise SystemExit(1) from erreur


if __name__ == "__main__":
    main()
