# -*- coding: utf-8 -*-
"""Entraînement de la version C : DDPM résiduel conditionnel avec contours.

Cible DDPM : epsilon. Résidu : r0 = x - y. Reconstruction : x_hat = y + r_hat_0.
Perte totale : L_diff + lambda_contours * L_contour.
Le split test n'est jamais lu ici. L'entraînement complet exige --entrainement-complet.
Le meilleur checkpoint est choisi uniquement sur la perte totale de validation
L = L_diff + lambda_contours * L_contour. Ce critère est conservé.
Il diffère de Version A et de Version B, qui sélectionnent sur la perte de bruit.
Les deux pertes (totale et diffusion) sont journalisées. Le critère n'est pas
changé en silence.
Sobel et la perte de contours restent en FP32, hors autocast.
"""

from __future__ import annotations

import argparse
import json
import random
import signal
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from .checkpoint import (
    promouvoir_meilleur,
    reprendre_checkpoint,
    sauver_checkpoint,
    verifier_espace,
)
from .dataset import JeuPairesResidu, construire_index, filtrer_split, lire_splits
from .diffusion import DiffusionResiduelleContours, verifier_equations
from .model import UNetResiduelConditionnel, compter_parametres
from .utils import (
    appareil_effectif,
    charger_configuration,
    decrire_tenseur,
    exiger_dossier_version_c,
    exiger_fini,
    fixer_graine,
    preparer_repertoires_temporaires,
)
from .metrics import psnr as psnr_metrique
from .metrics import rmse as rmse_metrique
from .validate import pertes_validation


def coller(exemples: list[dict]) -> dict:
    return {
        "x0": torch.stack([exemple["x0"] for exemple in exemples]),
        "y": torch.stack([exemple["y"] for exemple in exemples]),
        "r0": torch.stack([exemple["r0"] for exemple in exemples]),
        "patient": [exemple["patient"] for exemple in exemples],
        "split": [exemple["split"] for exemple in exemples],
        "groupe": [exemple["groupe"] for exemple in exemples],
        "indice": [exemple["indice"] for exemple in exemples],
        "dose": [exemple["dose"] for exemple in exemples],
    }


def construire_modele(config) -> UNetResiduelConditionnel:
    return UNetResiduelConditionnel(
        canaux_base=config.canaux_base,
        multiplicateurs=config.multiplicateurs,
        blocs_residuels=config.blocs_residuels,
        dimension_temps=config.dimension_temps,
        attention_au_goulot=config.attention_au_goulot,
    )


def construire_diffusion(config) -> DiffusionResiduelleContours:
    return DiffusionResiduelleContours(
        pas=config.pas_diffusion,
        calendrier=config.calendrier,
        beta_debut=config.beta_debut,
        beta_fin=config.beta_fin,
        espace=config.espace,
        clip_r0=config.clip_r0,
        borne_r0=config.borne_r0,
        lambda_contours=config.lambda_contours,
        methode_contours=config.methode_contours,
    )


def construire_optimiseur(config, modele):
    if config.optimiseur == "adamw":
        return torch.optim.AdamW(modele.parameters(), lr=config.taux_apprentissage, weight_decay=config.weight_decay)
    if config.optimiseur == "adam":
        return torch.optim.Adam(modele.parameters(), lr=config.taux_apprentissage, weight_decay=config.weight_decay)
    raise ValueError(config.optimiseur)


def doit_arreter(epoques_sans_progres: int, patience: int) -> bool:
    return epoques_sans_progres >= patience


def echeance_horaire(instant_precedent: float, instant: float, intervalle: int) -> bool:
    return intervalle >= 0 and (instant - instant_precedent) >= intervalle


def initialiser_worker(identifiant: int) -> None:
    del identifiant
    graine = torch.initial_seed() % (2**32)
    np.random.seed(graine)
    random.seed(graine)


def bf16_materiel(appareil: torch.device) -> bool:
    """BF16 accéléré seulement à partir d'Ampere. T4 (7.5) n'a pas ces Tensor Cores."""
    if appareil.type != "cuda" or not torch.cuda.is_available():
        return False
    majeur, _ = torch.cuda.get_device_capability(appareil)
    if majeur < 8:
        return False
    try:
        return bool(torch.cuda.is_bf16_supported(including_emulation=False))
    except TypeError:
        return bool(torch.cuda.is_bf16_supported())


def choisir_precision(config, appareil: torch.device):
    """AMP si CUDA est présent et compatible. Sur CPU, l'AMP reste désactivé.

    precision_mode auto : BF16 seulement si le GPU a un BF16 matériel.
    Sur T4, auto choisit FP16 + GradScaler. Un BF16 demandé explicitement
    reste possible, mais ce n'est pas le bon choix sur T4.
    Aligné sur Version B, sans importer Version B.
    """
    if not config.precision_mixte or config.precision_mode == "aucun":
        return None, None, "desactive"
    if appareil.type != "cuda" or not torch.cuda.is_available():
        return None, None, "desactive_cpu"
    materiel_seulement = bool(getattr(config, "bf16_materiel_seulement", True))
    if materiel_seulement:
        bf16_possible = bf16_materiel(appareil)
    else:
        bf16_possible = bool(torch.cuda.is_bf16_supported())
    if config.precision_mode == "bf16" or (config.precision_mode == "auto" and bf16_possible):
        return torch.bfloat16, None, "bf16"
    if config.precision_mode in ("fp16", "auto"):
        return torch.float16, torch.amp.GradScaler("cuda"), "fp16"
    raise ValueError(f"Mode de précision inconnu : {config.precision_mode}")


def creer_chargeur(jeu, config, appareil, melanger: bool, generateur: torch.Generator | None):
    return DataLoader(
        jeu,
        batch_size=config.batch,
        shuffle=melanger,
        num_workers=config.workers,
        collate_fn=coller,
        pin_memory=bool(config.pin_memory and appareil.type == "cuda"),
        persistent_workers=config.workers > 0,
        worker_init_fn=initialiser_worker if config.workers > 0 else None,
        generator=generateur if melanger else None,
    )


def pas_apprentissage(
    modele,
    diffusion,
    optimiseur,
    lot,
    appareil,
    clip_gradient: float,
    dtype_mixte=None,
    scaler=None,
) -> dict:
    modele.train()
    x0 = lot["x0"].to(appareil, non_blocking=True)
    y = lot["y"].to(appareil, non_blocking=True)
    r0 = lot["r0"].to(appareil, non_blocking=True)
    optimiseur.zero_grad(set_to_none=True)
    if dtype_mixte is None:
        details = diffusion.composantes(modele, x0, y, r0)
        perte = details["totale"]
    else:
        with torch.autocast(device_type=appareil.type, dtype=dtype_mixte):
            details = diffusion.composantes(modele, x0, y, r0)
            perte = details["totale"]
    exiger_fini(perte, "Perte d'apprentissage non finie.")
    exiger_fini(details["diffusion"], "Perte de diffusion non finie.")
    exiger_fini(details["contours"], "Perte de contours non finie.")
    if scaler is None:
        perte.backward()
    else:
        scaler.scale(perte).backward()
        scaler.unscale_(optimiseur)
    for parametre in modele.parameters():
        if parametre.grad is not None:
            exiger_fini(parametre.grad, "Gradient non fini.")
    if clip_gradient > 0:
        torch.nn.utils.clip_grad_norm_(modele.parameters(), clip_gradient)
    if scaler is None:
        optimiseur.step()
    else:
        scaler.step(optimiseur)
        scaler.update()
    return {
        "totale": float(perte.detach()),
        "diffusion": float(details["diffusion"].detach()),
        "contours": float(details["contours"].detach()),
    }


def ecrire_ligne(chemin: Path, entete: str, ligne: str) -> None:
    exiger_dossier_version_c(chemin.parent)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not chemin.exists():
        chemin.write_text(entete + "\n", encoding="utf-8")
    with chemin.open("a", encoding="utf-8") as flux:
        flux.write(ligne + "\n")


def copier_historique(source: Path, destination: Path) -> None:
    if source.is_file():
        exiger_dossier_version_c(destination.parent)
        destination.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")


def restaurer_ddim(modele, diffusion, y: torch.Tensor, pas_ddim: int) -> torch.Tensor:
    return diffusion.echantillonner_ddim(modele, y, pas_ddim)


def metriques_simples(reference, restauree) -> dict:
    """RMSE et PSNR sur des images clampées [0, 1], data_range = 1."""
    return {"rmse": rmse_metrique(reference, restauree), "psnr": psnr_metrique(reference, restauree)}


def entrainer(config, racine: Path, reprise: bool) -> None:
    preparer_repertoires_temporaires(racine)
    fixer_graine(config.graine)
    appareil = appareil_effectif(config.appareil)
    dtype_mixte, scaler, nom_precision = choisir_precision(config, appareil)
    dossier = exiger_dossier_version_c(racine / config.dossier_sortie)
    espace = verifier_espace(dossier if dossier.exists() else racine, int(config.reserve_gio * 1024**3))
    if not espace["suffisant"]:
        raise OSError(f"Espace disque insuffisant : {espace['libre']} octets libres, réserve {espace['reserve']}.")
    entrees = construire_index(racine)
    train = filtrer_split(entrees, "train")
    validation = filtrer_split(entrees, "validation")
    ids_test = set(lire_splits(racine)["test"])
    if any(entree["patient"] in ids_test for entree in train + validation):
        raise RuntimeError("Un patient test est entré dans l'entraînement ou la validation.")
    jeu_train = JeuPairesResidu(racine, train, config.taille_image, True, config.graine, "apprentissage")
    jeu_val = JeuPairesResidu(racine, validation, config.taille_image, False, config.graine, "validation")
    generateur = torch.Generator()
    generateur.manual_seed(config.graine)
    modele = construire_modele(config).to(appareil)
    diffusion = construire_diffusion(config).to(appareil)
    if int(diffusion.pas) != int(config.pas_diffusion):
        raise RuntimeError("Le calendrier de diffusion ne correspond pas à la configuration.")
    optimiseur = construire_optimiseur(config, modele)
    checkpoints = dossier / "checkpoints"
    logs = dossier / "logs"
    checkpoints.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    pas_global = 0
    epoque_debut = 0
    meilleure = float("inf")
    sans_progres = 0
    dernier_enregistrement = time.time()
    dernier = checkpoints / "dernier.pt"
    configuration = config.vers_dict()
    if reprise:
        if not dernier.exists():
            raise RuntimeError(f"Reprise demandée, aucun checkpoint valide : {dernier}")
        charge = reprendre_checkpoint(
            dernier,
            modele,
            optimiseur,
            appareil,
            configuration,
            autoriser_essai=False,
            generateur=generateur,
            scaler=scaler,
        )
        pas_global = int(charge["pas_global"])
        epoque_debut = int(charge["epoque"])
        meilleure = float(charge["meilleure_perte"])
        sans_progres = int(charge.get("sans_progres", 0))
    chargeur = creer_chargeur(jeu_train, config, appareil, True, generateur)
    chargeur_val = creer_chargeur(jeu_val, config, appareil, False, None)
    (dossier / "configuration_lancee.json").write_text(
        json.dumps(
            {
                "configuration": configuration,
                "precision": nom_precision,
                "appareil": str(appareil),
                "cuda": torch.cuda.is_available(),
                "torch": torch.__version__,
                "reprise": reprise,
                "pas_depart": pas_global,
                "formulation": "version_c_epsilon_residuel_contours",
                "cible_ddpm": "epsilon",
                "cible_residuelle": "r0 = x - y",
                "lambda_contours": config.lambda_contours,
                "bf16_materiel_seulement": bool(getattr(config, "bf16_materiel_seulement", True)),
                "critere_selection": "perte_totale_validation",
                "critere_selection_note": (
                    "meilleur.pt sur la perte totale de validation. "
                    "Diffère de A/B, qui sélectionnent sur la perte de bruit. "
                    "Les deux pertes sont journalisées."
                ),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    etat = {"epoque": epoque_debut, "pas_global": pas_global, "meilleure": meilleure, "sans_progres": sans_progres}

    def sauver_etat(marque: str, epoque: int) -> None:
        sauver_checkpoint(
            dernier,
            modele,
            optimiseur,
            epoque,
            etat["pas_global"],
            configuration,
            config.graine,
            etat["meilleure"],
            marque=marque,
            sans_progres=etat["sans_progres"],
            generateur=generateur,
            scaler=scaler,
        )

    def sur_signal(signum, frame):
        del signum, frame
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, sur_signal)
    epoques_max = min(int(config.epoques), 20)
    try:
        for epoque in range(epoque_debut, epoques_max):
            etat["epoque"] = epoque
            somme_train = 0.0
            somme_diff = 0.0
            somme_cont = 0.0
            comptes_train = 0
            print(
                f"EPOQUE {epoque + 1}/{epoques_max} DEBUT pas_global={etat['pas_global']}",
                flush=True,
            )
            for lot in chargeur:
                if any(patient in ids_test for patient in lot["patient"]):
                    raise RuntimeError("Un lot d'apprentissage contient un patient test.")
                pertes_pas = pas_apprentissage(
                    modele, diffusion, optimiseur, lot, appareil, config.clip_gradient, dtype_mixte, scaler
                )
                etat["pas_global"] += 1
                somme_train += pertes_pas["totale"]
                somme_diff += pertes_pas["diffusion"]
                somme_cont += pertes_pas["contours"]
                comptes_train += 1
                if comptes_train % 20 == 0:
                    print(
                        f"EPOQUE {epoque + 1} BATCH {comptes_train} PAS {etat['pas_global']} "
                        f"TRAIN_LOSS {pertes_pas['totale']} DIFF {pertes_pas['diffusion']} "
                        f"CONTOURS {pertes_pas['contours']}",
                        flush=True,
                    )
                if etat["pas_global"] % config.pas_journal == 0:
                    ecrire_ligne(
                        logs / "historique_train.csv",
                        "pas_global,epoque,perte_totale,perte_diffusion,perte_contours,dose",
                        f"{etat['pas_global']},{epoque},{pertes_pas['totale']},{pertes_pas['diffusion']},"
                        f"{pertes_pas['contours']},{'|'.join(lot['dose'])}",
                    )
                maintenant = time.time()
                if echeance_horaire(dernier_enregistrement, maintenant, config.intervalle_sauvegarde_secondes):
                    sauver_checkpoint(
                        checkpoints / f"horaire_{etat['pas_global']}.pt",
                        modele,
                        optimiseur,
                        epoque,
                        etat["pas_global"],
                        configuration,
                        config.graine,
                        etat["meilleure"],
                        marque="horaire",
                        sans_progres=etat["sans_progres"],
                        generateur=generateur,
                        scaler=scaler,
                    )
                    dernier_enregistrement = maintenant
            pertes = pertes_validation(modele, diffusion, chargeur_val, appareil, lots_max=32)
            for nom, valeur in pertes.items():
                exiger_fini(valeur, f"Perte de validation non finie ({nom}).")
            perte_val = pertes.get("toutes", float("inf"))
            perte_val_bruit = pertes.get("diffusion", float("inf"))
            perte_train = somme_train / max(comptes_train, 1)
            suivi = {}
            for decalage, nom_dose in ((0, "dose25"), (1, "dose10")):
                mesures = []
                for rang in range(4):
                    exemple = jeu_val[rang * 2 + decalage]
                    if exemple["split"] != "validation" or exemple["patient"] in ids_test:
                        raise RuntimeError("La figure de suivi a quitté la validation.")
                    condition = exemple["y"].unsqueeze(0).to(appareil)
                    reference = exemple["x0"].unsqueeze(0).to(appareil)
                    restauree = restaurer_ddim(modele, diffusion, condition, config.pas_ddim_figures)
                    mesures.append(metriques_simples(reference, restauree))
                suivi[nom_dose] = {
                    cle: sum(mesure[cle] for mesure in mesures) / len(mesures) for cle in ("psnr", "rmse")
                }
            ligne_val = (
                f"{epoque + 1},{etat['pas_global']},{perte_train},"
                f"{somme_diff / max(comptes_train, 1)},{somme_cont / max(comptes_train, 1)},"
                f"{pertes.get('dose25', '')},{pertes.get('dose10', '')},{perte_val},"
                f"{pertes.get('diffusion', '')},{pertes.get('contours', '')},"
                f"{suivi['dose25']['psnr']},{suivi['dose25']['rmse']},"
                f"{suivi['dose10']['psnr']},{suivi['dose10']['rmse']}"
            )
            ecrire_ligne(
                logs / "historique_validation.csv",
                "epoque,pas_global,perte_train,perte_train_diffusion,perte_train_contours,"
                "perte_dose25,perte_dose10,perte_toutes,perte_diffusion,perte_contours,"
                "psnr_dose25,rmse_dose25,psnr_dose10,rmse_dose10",
                ligne_val,
            )
            copier_historique(logs / "historique_validation.csv", dossier / "training_history.csv")
            sauver_etat("entrainement", epoque + 1)
            print(
                f"EPOQUE {epoque + 1} FIN TRAIN_LOSS {perte_train} "
                f"VALIDATION_LOSS {perte_val} VALIDATION_DIFF {perte_val_bruit} "
                f"VALIDATION_CONTOURS {pertes.get('contours', '')} "
                f"SELECTION perte_totale_validation",
                flush=True,
            )
            # Critère conservé : perte totale de validation, pas la perte de bruit.
            if perte_val < etat["meilleure"]:
                etat["meilleure"] = perte_val
                etat["sans_progres"] = 0
                sauver_etat("entrainement", epoque + 1)
                promouvoir_meilleur(checkpoints, dernier)
            else:
                etat["sans_progres"] += 1
            if doit_arreter(etat["sans_progres"], config.patience):
                print(f"ARRET_PRECOCE epoque={epoque + 1} patience={config.patience}", flush=True)
                break
    except KeyboardInterrupt:
        sauver_etat("interruption", etat["epoque"])
        print(f"Interruption : checkpoint écrit dans {dernier}")
        raise SystemExit(130) from None
    except (FloatingPointError, OSError):
        try:
            sauver_etat("interruption", etat["epoque"])
        except OSError as erreur_sauvegarde:
            print(f"ERREUR_IO pendant la sauvegarde d'interruption : {erreur_sauvegarde}")
        raise


def protocole_fumee(config, racine: Path) -> dict:
    destination = racine / config.dossier_sortie / "logs" / "fumee_cpu.json"
    if destination.exists():
        raise RuntimeError("fumee_cpu.json existe déjà et n'est pas remplacé.")
    preparer_repertoires_temporaires(racine)
    fixer_graine(config.graine)
    torch.set_num_threads(2)
    equations = verifier_equations()
    entrees = construire_index(racine)
    splits = lire_splits(racine)
    train = filtrer_split(entrees, "train")
    validation = filtrer_split(entrees, "validation")
    jeu_train = JeuPairesResidu(racine, train, config.taille_image, False, config.graine, "apprentissage")
    exemple = jeu_train[0]
    modele = construire_modele(config)
    diffusion = construire_diffusion(config)
    lot = coller([jeu_train[0], jeu_train[1]])
    details = diffusion.composantes(modele, lot["x0"], lot["y"], lot["r0"])
    details["totale"].backward()
    reconstruction = lot["y"] + lot["r0"]
    bilan = {
        "equations": equations,
        "parametres": compter_parametres(modele),
        "stats_echantillon": {
            "x0": decrire_tenseur(exemple["x0"]),
            "y": decrire_tenseur(exemple["y"]),
            "r0": decrire_tenseur(exemple["r0"]),
            "patient": exemple["patient"],
            "dose": exemple["dose"],
        },
        "perte_diffusion": float(details["diffusion"].detach()),
        "perte_contours": float(details["contours"].detach()),
        "perte_totale": float(details["totale"].detach()),
        "erreur_reconstruction": float((reconstruction - lot["x0"]).abs().max()),
        "entrainement_complet": False,
        "patients_train": len({e["patient"] for e in train}),
        "patients_validation": len({e["patient"] for e in validation}),
        "patients_test_non_charges": len(splits["test"]),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    return bilan


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--config", default="configs/version_c.yaml")
    analyseur.add_argument("--smoke", action="store_true")
    analyseur.add_argument("--entrainement-complet", action="store_true")
    analyseur.add_argument("--reprise", action="store_true")
    arguments = analyseur.parse_args()
    racine = Path(__file__).resolve().parents[3]
    config = charger_configuration(racine / arguments.config)
    try:
        if arguments.smoke:
            print(json.dumps(protocole_fumee(config, racine), indent=2, ensure_ascii=False))
            return
        if arguments.entrainement_complet:
            entrainer(config, racine, arguments.reprise)
            return
    except OSError as erreur:
        print(f"ERREUR_IO {type(erreur).__name__} {getattr(erreur, 'winerror', '')} {erreur}")
        raise SystemExit(1) from erreur
    print("Entraînement complet non lancé. Utiliser --entrainement-complet après lecture du rapport.")


if __name__ == "__main__":
    main()
