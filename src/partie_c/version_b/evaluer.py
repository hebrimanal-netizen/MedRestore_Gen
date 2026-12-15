# -*- coding: utf-8 -*-
"""Évaluation finale de la version B.

Le checkpoint doit déjà avoir été choisi sur la perte de validation.
Ce module ne réentraîne pas et ne choisit pas un autre modèle.
Le split test n'est lu qu'avec --evaluation-finale et usage evaluation_finale.
Les métriques écrites sont celles calculées ici, pas des valeurs saisies.
L'écriture future est prévue sous outputs/cloud/version_b/evaluation_test/.
meilleur.pt est lu, jamais réécrit.
Ce module n'importe ni Version A ni Version C.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

from .checkpoint import FORMULATION, SCHEMA_CHECKPOINT, reprendre_checkpoint, verifier_compatibilite
from .dataset import JeuPairesResidu, construire_index, filtrer_split, lire_splits
from .train import choisir_precision, construire_diffusion, construire_modele
from .utils import (
    charger_configuration,
    exiger_dossier_version_b,
    exiger_fini,
    fixer_graine,
    preparer_repertoires_temporaires,
)

SHA_MEILLEUR_ATTENDU = "41914F51EC77B2EAACAE98F275FEC54F7BBC985F67907CED6AFF3ED5DD9B01C5"
EPOQUE_ATTENDUE = 9
PAS_ATTENDU = 64854
DATASET_TEST = "medrestore-va-test-scelle"
MANIFESTE_RELATIF = Path("outputs") / "cloud_preparation" / "manifeste_test_scelle.csv"
DOSES = ("dose25", "dose10")


def sha256_fichier(chemin: Path) -> str:
    hasher = hashlib.sha256()
    with chemin.open("rb") as flux:
        while True:
            bloc = flux.read(8 * 1024 * 1024)
            if not bloc:
                break
            hasher.update(bloc)
    return hasher.hexdigest()


def _image(tenseur) -> np.ndarray:
    tableau = tenseur.detach().cpu().float().numpy() if torch.is_tensor(tenseur) else np.asarray(tenseur, dtype=np.float32)
    while tableau.ndim > 2:
        tableau = tableau[0]
    return np.clip(tableau, 0.0, 1.0)


def rmse(reference, restauree) -> float:
    a = _image(reference)
    b = _image(restauree)
    return float(np.sqrt(np.mean((a - b) ** 2)))


def psnr(reference, restauree) -> float:
    from skimage.metrics import peak_signal_noise_ratio

    return float(peak_signal_noise_ratio(_image(reference), _image(restauree), data_range=1.0))


def ssim(reference, restauree) -> float:
    from skimage.metrics import structural_similarity

    return float(structural_similarity(_image(reference), _image(restauree), data_range=1.0))


def coupes_planche(entrees: list[dict]) -> set[tuple[str, int]]:
    """Coupe médiane de chaque patient, choisie sur l'indice, avant toute métrique."""
    par_patient = defaultdict(list)
    for entree in entrees:
        par_patient[entree["patient"]].append(int(entree["indice"]))
    return {(patient, sorted(set(indices))[len(set(indices)) // 2]) for patient, indices in par_patient.items()}


def _lire_validation(dossier: Path) -> list[dict]:
    candidats = (
        dossier / "logs" / "historique_validation.csv",
        dossier / "historique_validation.csv",
        dossier / "training_history.csv",
    )
    chemin = next((item for item in candidats if item.is_file()), None)
    if chemin is None:
        raise RuntimeError(
            "Historique de validation absent. "
            f"Cherché : {', '.join(str(item) for item in candidats)}"
        )
    with chemin.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if not lignes:
        raise RuntimeError("L'historique de validation est vide : aucun checkpoint n'a été choisi.")
    if "perte_toutes" not in lignes[0]:
        raise RuntimeError(f"L'historique {chemin} n'a pas de colonne perte_toutes.")
    return lignes


def _clef(patient: str, indice: int, dose: str) -> str:
    return f"{patient},{indice},{dose}"


def _colonnes() -> list[str]:
    return [
        "patient",
        "indice",
        "dose",
        "psnr",
        "ssim",
        "rmse",
        "psnr_dose",
        "ssim_dose",
        "rmse_dose",
        "temps_inference_s",
        "finie",
    ]


def _deja_faits(chemin: Path) -> set[str]:
    if not chemin.is_file():
        return set()
    with chemin.open(encoding="utf-8", newline="") as flux:
        return {_clef(ligne["patient"], int(ligne["indice"]), ligne["dose"]) for ligne in csv.DictReader(flux)}


def _ajouter_ligne(chemin: Path, ligne: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not chemin.exists()
    with chemin.open("a", encoding="utf-8", newline="") as flux:
        ecrivain = csv.DictWriter(flux, fieldnames=_colonnes())
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerow({cle: ligne.get(cle, "") for cle in _colonnes()})


def _moyennes(lignes: list[dict]) -> dict:
    sommes = defaultdict(lambda: defaultdict(float))
    comptes = defaultdict(int)
    cles = ("psnr", "ssim", "rmse", "psnr_dose", "ssim_dose", "rmse_dose", "temps_inference_s")
    for ligne in lignes:
        comptes[ligne["dose"]] += 1
        comptes["toutes"] += 1
        for cle in cles:
            valeur = float(ligne[cle])
            sommes[ligne["dose"]][cle] += valeur
            sommes["toutes"][cle] += valeur
    return {
        dose: {cle: sommes[dose][cle] / comptes[dose] for cle in sommes[dose]} | {"n": comptes[dose]}
        for dose in sommes
    }


def _enregistrer(figure, chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    try:
        figure.savefig(chemin, dpi=140, bbox_inches="tight")
    except OSError:
        import matplotlib.pyplot as plt

        plt.close(figure)
        raise
    import matplotlib.pyplot as plt

    plt.close(figure)


def sauver_planche_evaluation(chemin: Path, propre, bruitee, restauree, titre: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    erreur = (restauree - propre).detach().cpu().float().abs().squeeze()
    images = [
        propre.detach().cpu().float().squeeze(),
        bruitee.detach().cpu().float().squeeze(),
        restauree.detach().cpu().float().squeeze(),
        erreur,
    ]
    noms = ["CLEAN", "NOISY", "RESTORED", "|CLEAN-RESTORED|"]
    figure, axes = plt.subplots(1, 4, figsize=(12.6, 3.6))
    for axe, image, nom in zip(axes, images, noms):
        tableau = image.numpy()
        if nom.startswith("|"):
            trace = axe.imshow(tableau, cmap="magma", vmin=0, vmax=1)
            figure.colorbar(trace, ax=axe, fraction=0.046, pad=0.04)
        else:
            axe.imshow(tableau, cmap="gray", vmin=0, vmax=1)
        axe.set_title(nom)
        axe.axis("off")
    figure.suptitle(titre, y=1.03)
    figure.tight_layout()
    _enregistrer(figure, chemin)


def sauver_carte_erreur(chemin: Path, propre, restauree, titre: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    erreur = (restauree - propre).detach().cpu().float().abs().squeeze()
    figure, axe = plt.subplots(figsize=(4.4, 3.8))
    trace = axe.imshow(erreur.numpy(), cmap="magma", vmin=0, vmax=1)
    axe.set_title(titre)
    axe.axis("off")
    figure.colorbar(trace, ax=axe, fraction=0.046, pad=0.04)
    figure.tight_layout()
    _enregistrer(figure, chemin)


def lire_manifeste_test(racine: Path) -> list[dict]:
    manifeste = racine / MANIFESTE_RELATIF
    if not manifeste.is_file():
        raise RuntimeError(f"Manifeste test scellé absent : {manifeste}")
    with manifeste.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if len(lignes) != 45:
        raise RuntimeError(f"Le manifeste test n'a pas 45 fichiers : {len(lignes)}")
    patients = {ligne["patient"] for ligne in lignes}
    if len(patients) != 15:
        raise RuntimeError(f"Le manifeste test n'a pas 15 patients : {len(patients)}")
    if any(ligne.get("split") != "test" for ligne in lignes):
        raise RuntimeError("Le manifeste test contient un split autre que test.")
    return lignes


def verifier_fichiers_test(racine: Path, lignes: list[dict]) -> dict:
    manquants = []
    ecarts = []
    for ligne in lignes:
        relatif = ligne["relatif"].replace("\\", "/")
        chemin = racine / Path(relatif)
        if not chemin.is_file():
            manquants.append(relatif)
            continue
        taille = chemin.stat().st_size
        empreinte = sha256_fichier(chemin).lower()
        if taille != int(ligne["octets"]) or empreinte != ligne["sha256"].strip().lower():
            ecarts.append(
                {
                    "relatif": relatif,
                    "taille_lue": taille,
                    "taille_attendue": int(ligne["octets"]),
                    "sha256_lu": empreinte,
                    "sha256_manifeste": ligne["sha256"].strip().lower(),
                }
            )
    return {
        "ok": not manquants and not ecarts,
        "manquants": manquants,
        "ecarts": ecarts,
        "n": len(lignes),
        "patients": len({ligne["patient"] for ligne in lignes}),
    }


def _authentifier_kaggle():
    """Charge les identifiants sans les afficher."""
    os.environ.setdefault("KAGGLE_CONFIG_DIR", "/content/kaggle")
    candidats = [
        Path(os.environ.get("KAGGLE_CONFIG_DIR", "")) / "kaggle.json",
        Path("/content/kaggle/kaggle.json"),
        Path.home() / ".kaggle" / "kaggle.json",
    ]
    utilisateur = os.environ.get("KAGGLE_USERNAME", "").strip()
    for chemin in candidats:
        if not chemin.is_file():
            continue
        try:
            brut = json.loads(chemin.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not utilisateur:
            utilisateur = str(brut.get("username", "")).strip()
        brut = None
        break
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api, utilisateur


def telecharger_test_scelle(racine: Path, lignes: list[dict]) -> None:
    """Télécharge le paquet scellé seulement si les fichiers locaux manquent."""
    api, utilisateur = _authentifier_kaggle()
    if not utilisateur:
        raise RuntimeError("Identifiant Kaggle absent. Téléchargement du test refusé.")
    destination = Path(os.environ.get("TEMP", str(racine / "temp"))) / "test_scelle"
    destination.mkdir(parents=True, exist_ok=True)
    journal = destination / "kaggle_journal_test.txt"
    ancien = sys.stdout
    try:
        sys.stdout = journal.open("w", encoding="utf-8")
        api.dataset_download_files(
            utilisateur + "/" + DATASET_TEST,
            path=str(destination),
            unzip=True,
            quiet=True,
        )
    except Exception as erreur:
        raise RuntimeError(
            "TEST_DATASET_ABSENT. Le test n'est pas disponible localement. "
            "Déposer le paquet scellé dans un dataset privé séparé nommé "
            "medrestore-va-test-scelle, puis relancer l'évaluation."
        ) from erreur
    finally:
        if sys.stdout is not ancien:
            sys.stdout.close()
        sys.stdout = ancien
        utilisateur = ""
        api = None
    for archive in destination.rglob("*.zip"):
        with zipfile.ZipFile(archive) as flux:
            flux.extractall(destination)

    def localiser(relatif: str) -> Path | None:
        for chemin in destination.rglob(Path(relatif).name):
            if chemin.as_posix().endswith(relatif):
                return chemin
        return None

    for ligne in lignes:
        relatif = ligne["relatif"].replace("\\", "/")
        source = localiser(relatif)
        if source is None:
            raise RuntimeError(f"TEST_FICHIER_ABSENT {relatif}")
        cible = racine / Path(relatif)
        cible.parent.mkdir(parents=True, exist_ok=True)
        if not cible.exists():
            shutil.copy2(source, cible)


def assurer_test_scelle(racine: Path) -> list[dict]:
    lignes = lire_manifeste_test(racine)
    etat = verifier_fichiers_test(racine, lignes)
    if etat["ok"]:
        print("TEST_DEJA_PRESENT_ET_VERIFIE", flush=True)
        return lignes
    if etat["ecarts"] and not etat["manquants"]:
        raise RuntimeError(f"TEST_EMPREINTE_DIFFERENTE {etat['ecarts'][0]['relatif']}")
    print("TEST_TELECHARGEMENT_NECESSAIRE", flush=True)
    telecharger_test_scelle(racine, lignes)
    etat = verifier_fichiers_test(racine, lignes)
    if not etat["ok"]:
        if etat["manquants"]:
            raise RuntimeError(f"TEST_FICHIER_ABSENT {etat['manquants'][0]}")
        raise RuntimeError(f"TEST_EMPREINTE_DIFFERENTE {etat['ecarts'][0]['relatif']}")
    print(
        f"TEST_VERIFIE volumes={etat['n']} patients={etat['patients']}",
        flush=True,
    )
    return lignes


def exiger_cuda() -> torch.device:
    if not torch.cuda.is_available():
        raise RuntimeError(
            "L'évaluation finale demande le GPU CUDA. Elle n'est pas lancée sur CPU."
        )
    return torch.device("cuda")


def charger_meilleur(chemin: Path, config, appareil: torch.device) -> tuple[dict, object, object]:
    if not chemin.is_file():
        raise RuntimeError(f"Aucun meilleur.pt : le modèle n'a pas été sélectionné. {chemin}")
    sha_avant = sha256_fichier(chemin).upper()
    if sha_avant != SHA_MEILLEUR_ATTENDU:
        raise RuntimeError(
            f"SHA-256 de meilleur.pt inattendu : {sha_avant}. "
            f"Attendu : {SHA_MEILLEUR_ATTENDU}."
        )
    modele = construire_modele(config).to(appareil)
    diffusion = construire_diffusion(config).to(appareil)
    charge = reprendre_checkpoint(
        chemin,
        modele,
        None,
        appareil,
        config.vers_dict(),
        autoriser_essai=False,
    )
    verifier_compatibilite(charge, config.vers_dict(), autoriser_essai=False)
    if int(charge.get("schema", 0)) != SCHEMA_CHECKPOINT:
        raise RuntimeError(f"Schéma de checkpoint inattendu : {charge.get('schema')}")
    if charge.get("formulation") != FORMULATION:
        raise RuntimeError(f"Formulation inattendue : {charge.get('formulation')}")
    if charge.get("marque") != "entrainement":
        raise RuntimeError(f"Le checkpoint retenu n'est pas un entraînement : {charge.get('marque')}")
    if int(charge.get("epoque", 0)) != EPOQUE_ATTENDUE:
        raise RuntimeError(f"Époque de meilleur.pt inattendue : {charge.get('epoque')}")
    if int(charge.get("pas_global", 0)) != PAS_ATTENDU:
        raise RuntimeError(f"Pas global de meilleur.pt inattendu : {charge.get('pas_global')}")
    sha_apres = sha256_fichier(chemin).upper()
    if sha_apres != sha_avant:
        raise RuntimeError("meilleur.pt a changé pendant le chargement. Évaluation refusée.")
    return charge, modele, diffusion


def _contexte_precision(dtype_mixte):
    if dtype_mixte is None:
        from contextlib import nullcontext

        return nullcontext()
    return torch.autocast(device_type="cuda", dtype=dtype_mixte)


def choisir_taille_lot(modele, diffusion, appareil, taille_image: int, pas_ddim: int, dtype_mixte) -> int:
    """Choisit un lot selon la mémoire GPU, sur un tenseur factice. Aucune coupe test n'est lue."""
    modele.eval()
    for taille in (8, 4, 2, 1):
        try:
            y = torch.zeros(taille, 1, taille_image, taille_image, device=appareil)
            with torch.inference_mode():
                with _contexte_precision(dtype_mixte):
                    sortie = diffusion.echantillonner_ddim(modele, y, pas_ddim)
            if int(sortie.shape[0]) != taille:
                raise RuntimeError("La sonde de lot a renvoyé une forme inattendue.")
            del y, sortie
            torch.cuda.empty_cache()
            return taille
        except RuntimeError as erreur:
            if "out of memory" not in str(erreur).lower():
                raise
            torch.cuda.empty_cache()
    raise RuntimeError("Mémoire GPU insuffisante même pour un lot de taille 1.")


def restaurer_lot(modele, diffusion, y: torch.Tensor, pas_ddim: int, dtype_mixte) -> torch.Tensor:
    with torch.inference_mode():
        with _contexte_precision(dtype_mixte):
            return diffusion.echantillonner_ddim(modele, y, pas_ddim)


def evaluer(config, racine: Path) -> dict:
    preparer_repertoires_temporaires(racine)
    appareil = exiger_cuda()
    fixer_graine(config.graine)
    dtype_mixte, _, nom_precision = choisir_precision(config, appareil)
    dossier = exiger_dossier_version_b(racine / config.dossier_sortie)
    checkpoints = dossier / "checkpoints"
    meilleur = checkpoints / "meilleur.pt"
    historique = _lire_validation(dossier)
    pertes = [float(ligne["perte_toutes"]) for ligne in historique]
    perte_min = min(pertes)
    epoque_min = min(historique, key=lambda ligne: float(ligne["perte_toutes"]))
    charge, modele, diffusion = charger_meilleur(meilleur, config, appareil)
    if abs(float(charge["meilleure_perte"]) - perte_min) > 1e-4:
        raise RuntimeError(
            "La perte du checkpoint ne correspond pas au minimum de historique_validation.csv. "
            "Évaluation refusée."
        )
    assurer_test_scelle(racine)
    ids_test = set(lire_splits(racine)["test"])
    if len(ids_test) != 15:
        raise RuntimeError(f"test.txt n'a pas 15 patients : {len(ids_test)}")
    entrees = filtrer_split(construire_index(racine), "test", autoriser_test=True)
    if {entree["patient"] for entree in entrees} != ids_test:
        raise RuntimeError("L'index de test ne couvre pas exactement test.txt.")
    if any(entree["split"] != "test" for entree in entrees):
        raise RuntimeError("Une entrée hors test est entrée dans l'évaluation.")
    if any(entree["patient"] not in ids_test for entree in entrees):
        raise RuntimeError("Un patient hors test.txt est entré dans l'évaluation.")
    jeu = JeuPairesResidu(racine, entrees, config.taille_image, False, config.graine, "evaluation_finale")
    if jeu.usage != "evaluation_finale":
        raise RuntimeError("Le jeu test exige usage evaluation_finale.")
    planches = coupes_planche(entrees)
    destination = exiger_dossier_version_b(dossier / "evaluation_test")
    destination.mkdir(parents=True, exist_ok=True)
    tableau = destination / "metriques_par_coupe.csv"
    faits = _deja_faits(tableau)
    modele.eval()
    taille_lot = choisir_taille_lot(
        modele, diffusion, appareil, config.taille_image, config.pas_ddim_figures, dtype_mixte
    )
    sha_checkpoint = sha256_fichier(meilleur).upper()
    tampon = {dose: [] for dose in DOSES}

    def vider(dose: str) -> None:
        lot = tampon[dose]
        if not lot:
            return
        condition = torch.stack([exemple["y"] for exemple in lot]).to(appareil)
        reference = torch.stack([exemple["x0"] for exemple in lot]).to(appareil)
        torch.cuda.synchronize()
        debut = time.perf_counter()
        restauree = restaurer_lot(modele, diffusion, condition, config.pas_ddim_figures, dtype_mixte)
        torch.cuda.synchronize()
        duree = float(time.perf_counter() - debut) / len(lot)
        for position, exemple in enumerate(lot):
            exiger_fini(restauree[position], "Image restaurée non finie.")
            mesures = {
                "psnr": psnr(reference[position], restauree[position]),
                "ssim": ssim(reference[position], restauree[position]),
                "rmse": rmse(reference[position], restauree[position]),
                "psnr_dose": psnr(reference[position], condition[position]),
                "ssim_dose": ssim(reference[position], condition[position]),
                "rmse_dose": rmse(reference[position], condition[position]),
                "temps_inference_s": duree,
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
                    reference[position],
                    condition[position],
                    restauree[position],
                    titre,
                )
                sauver_carte_erreur(
                    destination / "cartes" / f"{exemple['patient']}_{exemple['indice']}_{exemple['dose']}.png",
                    reference[position],
                    restauree[position],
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
            faits.add(_clef(exemple["patient"], int(exemple["indice"]), exemple["dose"]))
        tampon[dose] = []
        if len(faits) % 50 == 0:
            print(f"EVALUATION {len(faits)}/{len(jeu)} lot={taille_lot}", flush=True)

    for index in range(len(jeu)):
        exemple = jeu[index]
        if exemple["split"] != "test" or exemple["patient"] not in ids_test:
            raise RuntimeError("L'évaluation a quitté le split test.")
        if exemple["dose"] not in DOSES:
            raise RuntimeError(f"Dose inattendue : {exemple['dose']}")
        clef = _clef(exemple["patient"], int(exemple["indice"]), exemple["dose"])
        if clef in faits:
            continue
        tampon[exemple["dose"]].append(exemple)
        if len(tampon[exemple["dose"]]) >= taille_lot:
            vider(exemple["dose"])
    for dose in DOSES:
        vider(dose)
    with tableau.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if len(lignes) != len(jeu):
        raise RuntimeError(f"Évaluation incomplète : {len(lignes)} lignes pour {len(jeu)} paires.")
    if sha256_fichier(meilleur).upper() != sha_checkpoint:
        raise RuntimeError("meilleur.pt a changé pendant l'évaluation.")
    bilan = {
        "entrainement_complet": True,
        "evaluation_finale": True,
        "split": "test",
        "methode": "ddim",
        "pas_ddim": config.pas_ddim_figures,
        "patch": config.taille_image,
        "source": config.taille_source,
        "fenetre": "patch central, pas un redimensionnement",
        "formulation": FORMULATION,
        "reconstruction": "x_hat = y + r_hat_0",
        "checkpoint": str(meilleur),
        "sha256_checkpoint": sha_checkpoint,
        "schema": int(charge["schema"]),
        "marque": charge.get("marque"),
        "meilleure_perte": float(charge["meilleure_perte"]),
        "pas_global": int(charge["pas_global"]),
        "epoque": int(charge["epoque"]),
        "critere_selection": "perte_bruit_validation",
        "perte_validation_min": perte_min,
        "epoque_validation_min": int(epoque_min["epoque"]),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "precision": nom_precision,
        "taille_lot": taille_lot,
        "graine": int(config.graine),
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
    analyseur.add_argument("--config", default="configs/version_b.yaml")
    analyseur.add_argument("--evaluation-finale", action="store_true")
    arguments = analyseur.parse_args()
    if not arguments.evaluation_finale:
        raise SystemExit(
            "Évaluation non lancée. Le test exige --evaluation-finale, après le choix sur validation."
        )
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
