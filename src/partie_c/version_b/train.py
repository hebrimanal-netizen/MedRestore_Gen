# -*- coding: utf-8 -*-
"""Entraînement de la version B : DDPM résiduel conditionnel.

Cible DDPM : epsilon. Résidu observé : r0 = x - y. Reconstruction : x_hat = y + r_hat_0.
Le split test n'est jamais lu ici. L'entraînement complet exige --entrainement-complet.
Le meilleur checkpoint est choisi uniquement sur la perte de validation.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import signal
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from .checkpoint import (
    etat_rng_cpu,
    promouvoir_meilleur,
    reprendre_checkpoint,
    sauver_checkpoint,
    verifier_espace,
)
from .dataset import JeuPairesResidu, construire_index, filtrer_split, lire_splits
from .diffusion import DiffusionResiduelle, verifier_equations
from .model import UNetResiduelConditionnel, compter_parametres
from .utils import (
    appareil_effectif,
    charger_configuration,
    decrire_tenseur,
    exiger_dossier_version_b,
    exiger_fini,
    fixer_graine,
    preparer_repertoires_temporaires,
)
from .validate import perte_bruit_validation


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


def construire_diffusion(config) -> DiffusionResiduelle:
    return DiffusionResiduelle(
        pas=config.pas_diffusion,
        calendrier=config.calendrier,
        beta_debut=config.beta_debut,
        beta_fin=config.beta_fin,
        espace=config.espace,
        clip_r0=config.clip_r0,
        borne_r0=config.borne_r0,
    )


def construire_optimiseur(config, modele):
    if config.optimiseur == "adamw":
        return torch.optim.AdamW(modele.parameters(), lr=config.taux_apprentissage, weight_decay=config.weight_decay)
    if config.optimiseur == "adam":
        return torch.optim.Adam(modele.parameters(), lr=config.taux_apprentissage, weight_decay=config.weight_decay)
    raise ValueError(config.optimiseur)


def doit_arreter(epoques_sans_progres: int, patience: int) -> bool:
    return epoques_sans_progres >= patience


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


def lots_a_sauter_depuis_checkpoint(charge: dict, config) -> int:
    """Sauter les lots déjà faits seulement si le checkpoint décrit l'époque.

    Un ancien dernier.pt sans lots_faits_dans_epoque ou sans
    generateur_debut_epoque reprend au début de l'époque enregistrée.
    """
    if not bool(getattr(config, "sauter_lots_reprise", True)):
        return 0
    if "lots_faits_dans_epoque" not in charge:
        return 0
    if "generateur_debut_epoque" not in charge:
        return 0
    return max(0, int(charge["lots_faits_dans_epoque"]))


def creer_chargeur(jeu, config, appareil, melanger: bool, generateur: torch.Generator | None):
    options = {
        "batch_size": config.batch,
        "shuffle": melanger,
        "num_workers": config.workers,
        "collate_fn": coller,
        "pin_memory": bool(config.pin_memory and appareil.type == "cuda"),
        "persistent_workers": config.workers > 0,
        "worker_init_fn": initialiser_worker if config.workers > 0 else None,
        "generator": generateur if melanger else None,
    }
    if config.workers > 0:
        options["prefetch_factor"] = 2
    return DataLoader(jeu, **options)


def pas_apprentissage(
    modele,
    diffusion,
    optimiseur,
    lot,
    appareil,
    clip_gradient: float,
    dtype_mixte=None,
    scaler=None,
) -> float:
    modele.train()
    # r0 est fourni : x0 n'entre pas dans L = MSE(epsilon_theta, epsilon).
    x0 = lot["x0"]
    y = lot["y"].to(appareil, non_blocking=True)
    r0 = lot["r0"].to(appareil, non_blocking=True)
    optimiseur.zero_grad(set_to_none=True)
    if dtype_mixte is None:
        perte = diffusion.perte(modele, x0, y, r0)
    else:
        with torch.autocast(device_type=appareil.type, dtype=dtype_mixte):
            perte = diffusion.perte(modele, x0, y, r0)
    exiger_fini(perte, "Perte d'apprentissage non finie.")
    if scaler is None:
        perte.backward()
        for parametre in modele.parameters():
            if parametre.grad is not None:
                exiger_fini(parametre.grad, "Gradient non fini.")
        if clip_gradient > 0:
            torch.nn.utils.clip_grad_norm_(modele.parameters(), clip_gradient)
        optimiseur.step()
    else:
        scaler.scale(perte).backward()
        scaler.unscale_(optimiseur)
        if clip_gradient > 0:
            torch.nn.utils.clip_grad_norm_(modele.parameters(), clip_gradient)
        scaler.step(optimiseur)
        scaler.update()
    return float(perte.detach())


def ecrire_ligne(chemin: Path, entete: str, ligne: str) -> None:
    exiger_dossier_version_b(chemin.parent)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not chemin.exists():
        chemin.write_text(entete + "\n", encoding="utf-8")
    with chemin.open("a", encoding="utf-8") as flux:
        flux.write(ligne + "\n")


def copier_historique(source: Path, destination: Path) -> None:
    if source.is_file():
        exiger_dossier_version_b(destination.parent)
        destination.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")


def restaurer_ddim(modele, diffusion, y: torch.Tensor, pas_ddim: int) -> torch.Tensor:
    return diffusion.echantillonner_ddim(modele, y, pas_ddim)


def metriques_simples(reference, restauree) -> dict:
    a = reference.detach().cpu().float().clamp(0, 1)
    b = restauree.detach().cpu().float().clamp(0, 1)
    mse = float(torch.mean((a - b) ** 2))
    psnr = float("inf") if mse == 0 else float(10.0 * torch.log10(torch.tensor(1.0 / mse)))
    return {"rmse": float(mse ** 0.5), "psnr": psnr}


def entrainer(config, racine: Path, reprise: bool) -> None:
    preparer_repertoires_temporaires(racine)
    fixer_graine(config.graine)
    appareil = appareil_effectif(config.appareil)
    if (
        appareil.type == "cuda"
        and bool(getattr(config, "cudnn_benchmark", False))
        and int(config.taille_image) == 128
    ):
        torch.backends.cudnn.benchmark = True
    dtype_mixte, scaler, nom_precision = choisir_precision(config, appareil)
    dossier = exiger_dossier_version_b(racine / config.dossier_sortie)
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
    dernier = checkpoints / "dernier.pt"
    configuration = config.vers_dict()
    lots_sautes_reprise = 0
    generateur_debut_reprise = None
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
        lots_sautes_reprise = lots_a_sauter_depuis_checkpoint(charge, config)
        if lots_sautes_reprise > 0:
            generateur_debut_reprise = charge["generateur_debut_epoque"]
            print(
                f"REPRISE_SAUT_LOTS epoque={epoque_debut} lots_faits={lots_sautes_reprise} pas_global={pas_global}",
                flush=True,
            )
        elif "lots_faits_dans_epoque" not in charge:
            print(
                "REPRISE_SANS_INDEX_LOT : le checkpoint ne contient pas lots_faits_dans_epoque. "
                "L'époque enregistrée recommence au premier lot. Les prochains checkpoints ajouteront cette clé.",
                flush=True,
            )
        elif lots_sautes_reprise == 0 and int(charge.get("lots_faits_dans_epoque", 0)) > 0:
            print(
                "REPRISE_SANS_GENERATEUR_DEBUT : lots déjà faits connus, mais generateur_debut_epoque absent. "
                "L'époque recommence pour ne pas changer le mélange.",
                flush=True,
            )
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
                "lots_sautes_reprise": lots_sautes_reprise,
                "cudnn_benchmark": bool(getattr(config, "cudnn_benchmark", False)),
                "sauter_lots_reprise": bool(getattr(config, "sauter_lots_reprise", True)),
                "bf16_materiel_seulement": bool(getattr(config, "bf16_materiel_seulement", True)),
                "formulation": "version_b_epsilon_residuel",
                "cible_ddpm": "epsilon",
                "cible_residuelle": "r0 = x - y",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    etat = {
        "epoque": epoque_debut,
        "pas_global": pas_global,
        "meilleure": meilleure,
        "sans_progres": sans_progres,
        "lots_faits_dans_epoque": 0,
        "generateur_debut_epoque": None,
    }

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
            lots_faits_dans_epoque=etat["lots_faits_dans_epoque"],
            generateur_debut_epoque=etat["generateur_debut_epoque"],
        )

    def sur_signal(signum, frame):
        del signum, frame
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, sur_signal)
    epoques_max = min(int(config.epoques), 20)
    dernier_enregistrement = time.time()
    try:
        for epoque in range(epoque_debut, epoques_max):
            etat["epoque"] = epoque
            somme_train = 0.0
            comptes_train = 0
            comptes_moyenne = 0
            lots_a_sauter = 0
            if epoque == epoque_debut and lots_sautes_reprise > 0 and generateur_debut_reprise is not None:
                generateur.set_state(etat_rng_cpu(generateur_debut_reprise, "generateur_debut_epoque"))
                lots_a_sauter = lots_sautes_reprise
                etat["generateur_debut_epoque"] = generateur.get_state()
            else:
                etat["generateur_debut_epoque"] = generateur.get_state()
            etat["lots_faits_dans_epoque"] = lots_a_sauter
            print(
                f"EPOQUE {epoque + 1}/{epoques_max} DEBUT pas_global={etat['pas_global']}",
                flush=True,
            )
            for lot in chargeur:
                if lots_a_sauter > 0:
                    lots_a_sauter -= 1
                    comptes_train += 1
                    continue
                if any(patient in ids_test for patient in lot["patient"]):
                    raise RuntimeError("Un lot d'apprentissage contient un patient test.")
                perte = pas_apprentissage(
                    modele, diffusion, optimiseur, lot, appareil, config.clip_gradient, dtype_mixte, scaler
                )
                etat["pas_global"] += 1
                somme_train += perte
                comptes_train += 1
                comptes_moyenne += 1
                etat["lots_faits_dans_epoque"] = comptes_train
                if comptes_train % 20 == 0:
                    print(
                        f"EPOQUE {epoque + 1} BATCH {comptes_train} PAS {etat['pas_global']} TRAIN_LOSS {perte}",
                        flush=True,
                    )
                if etat["pas_global"] % config.pas_journal == 0:
                    ecrire_ligne(
                        logs / "historique_train.csv",
                        "pas_global,epoque,perte,dose",
                        f"{etat['pas_global']},{epoque},{perte},{'|'.join(lot['dose'])}",
                    )
                maintenant = time.time()
                if int(config.intervalle_sauvegarde_secondes) >= 0 and (
                    maintenant - dernier_enregistrement
                ) >= int(config.intervalle_sauvegarde_secondes):
                    sauver_etat("horaire", etat["epoque"])
                    dernier_enregistrement = maintenant
                    print(
                        f"SAUVEGARDE_HORAIRE epoque={epoque + 1} lots_faits={comptes_train} pas={etat['pas_global']}",
                        flush=True,
                    )
            pertes = perte_bruit_validation(modele, diffusion, chargeur_val, appareil, lots_max=32)
            for nom, valeur in pertes.items():
                exiger_fini(valeur, f"Perte de validation non finie ({nom}).")
            perte_val = pertes.get("toutes", float("inf"))
            perte_train = somme_train / max(comptes_moyenne, 1)
            suivi = {}
            for decalage, nom_dose in ((0, "dose25"), (1, "dose10")):
                mesures = []
                for rang in range(4):
                    exemple = jeu_val[rang * 2 + decalage]
                    if exemple["split"] != "validation" or exemple["patient"] in ids_test:
                        raise RuntimeError("La figure de suivi a quitté la validation.")
                    condition = exemple["y"].unsqueeze(0).to(appareil, non_blocking=True)
                    reference = exemple["x0"].unsqueeze(0).to(appareil, non_blocking=True)
                    restauree = restaurer_ddim(modele, diffusion, condition, config.pas_ddim_figures)
                    mesures.append(metriques_simples(reference, restauree))
                suivi[nom_dose] = {
                    cle: sum(mesure[cle] for mesure in mesures) / len(mesures) for cle in ("psnr", "rmse")
                }
            ligne_val = (
                f"{epoque + 1},{etat['pas_global']},{perte_train},"
                f"{pertes.get('dose25', '')},{pertes.get('dose10', '')},{perte_val},"
                f"{suivi['dose25']['psnr']},{suivi['dose25']['rmse']},"
                f"{suivi['dose10']['psnr']},{suivi['dose10']['rmse']}"
            )
            ecrire_ligne(
                logs / "historique_validation.csv",
                "epoque,pas_global,perte_train,perte_dose25,perte_dose10,perte_toutes,psnr_dose25,rmse_dose25,psnr_dose10,rmse_dose10",
                ligne_val,
            )
            copier_historique(logs / "historique_validation.csv", dossier / "training_history.csv")
            etat["lots_faits_dans_epoque"] = 0
            sauver_etat("entrainement", epoque + 1)
            print(
                f"EPOQUE {epoque + 1} FIN TRAIN_LOSS {perte_train} VALIDATION_LOSS {perte_val}",
                flush=True,
            )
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
    """Contrôles CPU courts. Ne lance pas les époques de la configuration."""
    destination = racine / config.dossier_sortie / "logs" / "fumee_cpu.json"
    if destination.exists():
        raise RuntimeError("fumee_cpu.json existe déjà et n'est pas remplacé.")
    preparer_repertoires_temporaires(racine)
    fixer_graine(config.graine)
    torch.set_num_threads(2)
    appareil = torch.device("cpu")
    equations = verifier_equations()
    entrees = construire_index(racine)
    splits = lire_splits(racine)
    test_ids = set(splits["test"])
    train = filtrer_split(entrees, "train")
    validation = filtrer_split(entrees, "validation")
    patients_train = {entree["patient"] for entree in train}
    patients_val = {entree["patient"] for entree in validation}
    if patients_train & patients_val or patients_train & test_ids or patients_val & test_ids:
        raise RuntimeError("Les partitions train, validation et test se recouvrent.")
    if "C158" in patients_train:
        raise RuntimeError("C158 est entré dans l'apprentissage.")
    jeu_train = JeuPairesResidu(racine, train, config.taille_image, False, config.graine, "apprentissage")
    exemple = jeu_train[0]
    stats = {
        "x0": decrire_tenseur(exemple["x0"]),
        "y": decrire_tenseur(exemple["y"]),
        "r0": decrire_tenseur(exemple["r0"]),
        "patient": exemple["patient"],
        "dose": exemple["dose"],
        "indice": int(exemple["indice"]),
        "split": exemple["split"],
    }
    modele = construire_modele(config).to(appareil)
    diffusion = construire_diffusion(config).to(appareil)
    parametres = compter_parametres(modele)
    lot = coller([jeu_train[0], jeu_train[1]])
    t = torch.randint(0, diffusion.pas, (lot["r0"].shape[0],))
    epsilon = torch.randn_like(lot["r0"])
    r_t = diffusion.q_echantillon(lot["r0"], t, epsilon)
    prediction = modele(r_t, lot["y"], t)
    perte = diffusion.perte(modele, lot["x0"], lot["y"], lot["r0"])
    perte.backward()
    reconstruction = lot["y"] + lot["r0"]
    erreur_rec = float((reconstruction - lot["x0"]).abs().max())
    bilan = {
        "appareil": str(appareil),
        "cuda": torch.cuda.is_available(),
        "equations": equations,
        "parametres": parametres,
        "stats_echantillon": stats,
        "forme_prediction": list(prediction.shape),
        "perte": float(perte.detach()),
        "erreur_reconstruction": erreur_rec,
        "entrainement_complet": False,
        "patients_train": len(patients_train),
        "patients_validation": len(patients_val),
        "patients_test_non_charges": len(test_ids),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    return bilan


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--config", default="configs/version_b.yaml")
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
