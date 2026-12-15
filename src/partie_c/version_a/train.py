# -*- coding: utf-8 -*-
"""Entraînement de la version A et protocole de fumée.

Le split test n'est jamais lu ici. L'entraînement complet exige
--entrainement-complet. --smoke exécute seulement les contrôles demandés
avant un lancement long.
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

from .config import charger_configuration
from .dataset import JeuPairesDose, construire_index, filtrer_split, lire_splits
from .diffusion import DiffusionDDPM, verifier_equations
from .sample import decrire_restauration, restaurer, sauver_planche
from .unet import UNetConditionnel, compter_parametres
from .utils import (
    appareil_effectif,
    exiger_fini,
    fixer_graine,
    preparer_repertoires_temporaires,
    promouvoir_meilleur,
    reprendre_checkpoint,
    sauver_checkpoint,
    verifier_espace,
)
from .validate import perte_bruit_validation


def coller(exemples: list[dict]) -> dict:
    return {
        "x0": torch.stack([exemple["x0"] for exemple in exemples]),
        "y": torch.stack([exemple["y"] for exemple in exemples]),
        "patient": [exemple["patient"] for exemple in exemples],
        "split": [exemple["split"] for exemple in exemples],
        "groupe": [exemple["groupe"] for exemple in exemples],
        "indice": [exemple["indice"] for exemple in exemples],
        "dose": [exemple["dose"] for exemple in exemples],
    }


def construire_modele(config) -> UNetConditionnel:
    return UNetConditionnel(
        canaux_base=config.canaux_base,
        multiplicateurs=config.multiplicateurs,
        blocs_residuels=config.blocs_residuels,
        dimension_temps=config.dimension_temps,
        attention_au_goulot=config.attention_au_goulot,
    )


def construire_diffusion(config) -> DiffusionDDPM:
    return DiffusionDDPM(
        pas=config.pas_diffusion,
        calendrier=config.calendrier,
        beta_debut=config.beta_debut,
        beta_fin=config.beta_fin,
        espace=config.espace,
        clip_x0=config.clip_x0,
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
    """Aligne les générateurs de chaque worker sur la graine du chargeur."""
    del identifiant
    graine = torch.initial_seed() % (2**32)
    np.random.seed(graine)
    random.seed(graine)


def choisir_precision(config, appareil: torch.device):
    """Choisit BF16, FP16, ou aucune précision mixte. CUDA absent : rien n'est activé."""
    if not config.precision_mixte or config.precision_mode == "aucun":
        return None, None, "desactive"
    if appareil.type != "cuda" or not torch.cuda.is_available():
        raise RuntimeError("La précision mixte demande un GPU CUDA, absent ici.")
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
) -> float:
    modele.train()
    x0 = diffusion.vers_diffusion(lot["x0"].to(appareil, non_blocking=True))
    y = diffusion.vers_diffusion(lot["y"].to(appareil, non_blocking=True))
    optimiseur.zero_grad(set_to_none=True)
    if dtype_mixte is None:
        perte = diffusion.perte(modele, x0, y)
    else:
        with torch.autocast(device_type=appareil.type, dtype=dtype_mixte):
            perte = diffusion.perte(modele, x0, y)
    exiger_fini(perte, "Perte d'apprentissage non finie.")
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
    return float(perte.detach())


def ecrire_ligne(chemin: Path, entete: str, ligne: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not chemin.exists():
        chemin.write_text(entete + "\n", encoding="utf-8")
    with chemin.open("a", encoding="utf-8") as flux:
        flux.write(ligne + "\n")


def entrainer(config, racine: Path, reprise: bool) -> None:
    preparer_repertoires_temporaires(racine)
    fixer_graine(config.graine)
    appareil = appareil_effectif(config.appareil)
    dtype_mixte, scaler, nom_precision = choisir_precision(config, appareil)
    dossier = racine / config.dossier_sortie
    espace = verifier_espace(dossier if dossier.exists() else racine, int(config.reserve_gio * 1024**3))
    if not espace["suffisant"]:
        raise OSError(f"Espace disque insuffisant : {espace['libre']} octets libres, réserve {espace['reserve']}.")
    entrees = construire_index(racine)
    train = filtrer_split(entrees, "train")
    validation = filtrer_split(entrees, "validation")
    ids_test = set(lire_splits(racine)["test"])
    if any(entree["patient"] in ids_test for entree in train + validation):
        raise RuntimeError("Un patient test est entré dans l'entraînement ou la validation.")
    jeu_train = JeuPairesDose(racine, train, config.taille_image, True, config.graine, "apprentissage")
    jeu_val = JeuPairesDose(racine, validation, config.taille_image, False, config.graine, "validation")
    generateur = torch.Generator()
    generateur.manual_seed(config.graine)
    modele = construire_modele(config).to(appareil)
    diffusion = construire_diffusion(config).to(appareil)
    optimiseur = construire_optimiseur(config, modele)
    checkpoints = dossier / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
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
            dernier, modele, optimiseur, appareil, configuration, autoriser_essai=False, generateur=generateur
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
        )

    def sur_signal(signum, frame):
        del signum, frame
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, sur_signal)
    try:
        for epoque in range(epoque_debut, config.epoques):
            etat["epoque"] = epoque
            somme_train = 0.0
            comptes_train = 0
            print(
                f"EPOQUE {epoque + 1}/{config.epoques} DEBUT pas_global={etat['pas_global']}",
                flush=True,
            )
            for lot in chargeur:
                if any(patient in ids_test for patient in lot["patient"]):
                    raise RuntimeError("Un lot d'apprentissage contient un patient test.")
                perte = pas_apprentissage(
                    modele, diffusion, optimiseur, lot, appareil, config.clip_gradient, dtype_mixte, scaler
                )
                etat["pas_global"] += 1
                somme_train += perte
                comptes_train += 1
                if comptes_train % 20 == 0:
                    print(
                        f"EPOQUE {epoque + 1} BATCH {comptes_train} PAS {etat['pas_global']} TRAIN_LOSS {perte}",
                        flush=True,
                    )
                if etat["pas_global"] % config.pas_journal == 0:
                    ecrire_ligne(
                        dossier / "historique_train.csv",
                        "pas_global,epoque,perte,dose",
                        f"{etat['pas_global']},{epoque},{perte},{'|'.join(lot['dose'])}",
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
                    )
                    dernier_enregistrement = maintenant
            pertes = perte_bruit_validation(modele, diffusion, chargeur_val, appareil, lots_max=32)
            for nom, valeur in pertes.items():
                exiger_fini(valeur, f"Perte de validation non finie ({nom}).")
            perte_val = pertes.get("toutes", float("inf"))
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
                    restauree = restaurer(modele, diffusion, condition, "ddim", config.pas_ddim_figures)
                    mesures.append(decrire_restauration(reference, condition, restauree))
                    if rang == 0:
                        sauver_planche(
                            dossier / "figures" / f"epoque_{epoque + 1}_{nom_dose}.png",
                            reference[0],
                            condition[0],
                            restauree[0],
                            f"{exemple['patient']} {exemple['split']} indice {exemple['indice']} {nom_dose}",
                        )
                suivi[nom_dose] = {
                    cle: sum(mesure[cle] for mesure in mesures) / len(mesures)
                    for cle in ("psnr", "ssim", "rmse")
                }
            ecrire_ligne(
                dossier / "historique_validation.csv",
                "epoque,pas_global,perte_train,perte_dose25,perte_dose10,perte_toutes,psnr_dose25,ssim_dose25,rmse_dose25,psnr_dose10,ssim_dose10,rmse_dose10",
                f"{epoque + 1},{etat['pas_global']},{perte_train},{pertes.get('dose25', '')},{pertes.get('dose10', '')},{perte_val},"
                f"{suivi['dose25']['psnr']},{suivi['dose25']['ssim']},{suivi['dose25']['rmse']},"
                f"{suivi['dose10']['psnr']},{suivi['dose10']['ssim']},{suivi['dose10']['rmse']}",
            )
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
    """Contrôles courts. Ne lance pas les époques de la configuration."""
    destination_existante = racine / config.dossier_sortie / "smoke_test.json"
    if destination_existante.exists():
        raise RuntimeError(
            "smoke_test.json existe déjà et n'est pas remplacé. "
            "Les checkpoints de fumée ne sont pas un modèle entraîné."
        )
    preparer_repertoires_temporaires(racine)
    fixer_graine(config.graine)
    torch.set_num_threads(2)
    appareil = appareil_effectif(config.appareil)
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
    try:
        filtrer_split(entrees, "test")
    except RuntimeError:
        test_bloque = True
    else:
        test_bloque = False
    if not test_bloque:
        raise RuntimeError("Le split test aurait pu être chargé sans autorisation.")
    jeu_train = JeuPairesDose(racine, train, config.taille_image, False, config.graine, "apprentissage")
    jeu_val = JeuPairesDose(racine, validation, config.taille_image, False, config.graine, "validation")
    lot_dose25 = jeu_train[0]
    lot_dose10 = jeu_train[1]
    if lot_dose25["dose"] != "dose25" or lot_dose10["dose"] != "dose10":
        raise RuntimeError("L'alternance des doses n'est pas équilibrée.")
    if lot_dose25["patient"] != lot_dose10["patient"] or lot_dose25["indice"] != lot_dose10["indice"]:
        raise RuntimeError("Les deux doses ne pointent pas vers la même coupe CLEAN.")
    if lot_dose25["x0"].shape != (1, config.taille_image, config.taille_image):
        raise RuntimeError(f"Forme inattendue : {tuple(lot_dose25['x0'].shape)}")
    if not torch.isfinite(lot_dose25["x0"]).all() or not torch.isfinite(lot_dose25["y"]).all():
        raise RuntimeError("Un tenseur de coupe n'est pas fini.")
    chargeur = DataLoader([jeu_train[0], jeu_train[1], jeu_train[2]], batch_size=config.batch, collate_fn=coller)
    lots = []
    for lot in chargeur:
        lots.append({cle: valeur for cle, valeur in lot.items()})
        if len(lots) == 2:
            break
    modele = construire_modele(config).to(appareil)
    diffusion = construire_diffusion(config).to(appareil)
    optimiseur = construire_optimiseur(config, modele)
    parametres = compter_parametres(modele)
    pertes = []
    for lot in lots:
        pertes.append(pas_apprentissage(modele, diffusion, optimiseur, lot, appareil, config.clip_gradient))
    troisieme = pas_apprentissage(modele, diffusion, optimiseur, lots[0], appareil, config.clip_gradient)
    pertes.append(troisieme)
    if any(not (perte == perte) for perte in pertes):
        raise RuntimeError("Une perte d'apprentissage n'est pas finie.")
    chargeur_val = DataLoader([jeu_val[0], jeu_val[1]], batch_size=1, collate_fn=coller)
    pertes_val = perte_bruit_validation(modele, diffusion, chargeur_val, appareil, lots_max=2)
    y = jeu_val[0]["y"].unsqueeze(0).to(appareil)
    x0 = jeu_val[0]["x0"].unsqueeze(0).to(appareil)
    diffusion_courte = DiffusionDDPM(pas=8, calendrier="lineaire", beta_debut=1e-4, beta_fin=0.02).to(appareil)
    debut = time.perf_counter()
    restauree = restaurer(modele, diffusion_courte, y, "ddpm", pas_ddim=8)
    duree_ddpm = time.perf_counter() - debut
    debut = time.perf_counter()
    restauree_ddim = restaurer(modele, diffusion, y, "ddim", pas_ddim=4)
    duree_ddim = time.perf_counter() - debut
    metriques = decrire_restauration(x0, y, restauree)
    metriques_ddim = decrire_restauration(x0, y, restauree_ddim)
    dossier = racine / config.dossier_sortie
    figure = dossier / "figures" / "fumee_clean_bruitee_restauree.png"
    sauver_planche(
        figure,
        x0[0],
        y[0],
        restauree[0],
        f"{jeu_val[0]['patient']} validation indice {jeu_val[0]['indice']} {jeu_val[0]['dose']}",
    )
    checkpoints = dossier / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    sauver_checkpoint(
        checkpoints / "dernier.pt",
        modele,
        optimiseur,
        0,
        3,
        config.vers_dict(),
        config.graine,
        min(pertes),
        marque="fumee_locale",
    )
    promouvoir_meilleur(checkpoints, checkpoints / "dernier.pt")
    with torch.no_grad():
        modele.entree.weight.add_(0.1)
    poids_perturbe = modele.entree.weight.detach().clone()
    reprendre_checkpoint(
        checkpoints / "dernier.pt",
        modele,
        optimiseur,
        appareil,
        config.vers_dict(),
        autoriser_essai=True,
    )
    if torch.allclose(modele.entree.weight, poids_perturbe):
        raise RuntimeError("La reprise n'a pas restauré les poids.")
    sauver_checkpoint(
        checkpoints / "suivant.pt",
        modele,
        optimiseur,
        0,
        4,
        config.vers_dict(),
        config.graine,
        min(pertes) - 1,
        marque="fumee_locale",
    )
    promouvoir_meilleur(checkpoints, checkpoints / "suivant.pt")
    if not (checkpoints / "meilleur_precedent.pt").exists():
        raise RuntimeError("Le meilleur précédent n'a pas été conservé.")
    horaire_ok = echeance_horaire(0.0, 3600.0, 3600) and not echeance_horaire(0.0, 3599.0, 3600)
    arret_ok = doit_arreter(8, 8) and not doit_arreter(7, 8)
    bilan = {
        "appareil": str(appareil),
        "cuda": torch.cuda.is_available(),
        "equations": equations,
        "coupes_index": len(entrees),
        "coupes_train": len(train),
        "coupes_validation": len(validation),
        "patients_train": len(patients_train),
        "patients_validation": len(patients_val),
        "patients_test_non_charges": len(test_ids),
        "parametres": parametres,
        "forme_lot": list(lot_dose25["x0"].shape),
        "patient_lot": lot_dose25["patient"],
        "indice_lot": int(lot_dose25["indice"]),
        "groupe_lot": lot_dose25["groupe"],
        "pertes_trois_pas": pertes,
        "pertes_validation": pertes_val,
        "echantillon_ddpm_T8": metriques,
        "duree_ddpm_T8_s": duree_ddpm,
        "echantillon_ddim_4_sur_T1000": metriques_ddim,
        "duree_ddim_s": duree_ddim,
        "reprise_poids": True,
        "meilleur_precedent": True,
        "echeance_horaire": horaire_ok,
        "arret_precoce": arret_ok,
        "figure": str(figure),
        "entrainement_complet": False,
    }
    destination = dossier / "smoke_test.json"
    try:
        destination.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        raise
    return bilan


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--config", default="configs/version_a.yaml")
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
