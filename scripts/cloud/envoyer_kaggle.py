# -*- coding: utf-8 -*-
"""Envoie train+validation, puis le test scellé, vers un GPU Kaggle gratuit.

Sans fichier de clé, rien n'est envoyé et aucun compte n'est créé.
Le script ne demande pas de paiement et ne sélectionne pas de GPU payant.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from inventaire_donnees import empreinte_sha256, lister_fichiers, lister_fichiers_test  # noqa: E402

CLE_PROJET = RACINE / "secrets" / "kaggle.json"
CLE_STANDARD = Path.home() / ".kaggle" / "kaggle.json"
PAQUET_TRAIN = RACINE / "outputs" / "cloud_preparation" / "paquet_train_validation"
PAQUET_TEST = RACINE / "outputs" / "cloud_preparation" / "paquet_test_scelle"
MANIFESTE = RACINE / "outputs" / "cloud_preparation" / "manifeste_train_validation.csv"


def trouver_cle() -> Path | None:
    if CLE_PROJET.is_file():
        return CLE_PROJET
    if CLE_STANDARD.is_file():
        return CLE_STANDARD
    return None


def message_blocage() -> str:
    return """
BLOCAGE_AUTH : aucune clé Kaggle. Aucun fichier n'a été envoyé.

Action manuelle, sans paiement :
1. Ouvrir https://www.kaggle.com/account/login?returnUrl=%2Fsettings%2Faccount
2. Créer un compte gratuit, ou se connecter. Ne pas saisir de carte bancaire.
   Si un écran demande un abonnement, un GPU A100 ou des crédits payants : fermer, ne pas accepter.
3. Si Kaggle demande un code sur le téléphone, le saisir soi-même sur la page Kaggle.
4. Sur https://www.kaggle.com/settings/account , section API, Create New Token.
5. Enregistrer le fichier téléchargé, sans le renommer, ici :
   F:\\MedRestore_Gen\\secrets\\kaggle.json
   Ne pas le coller dans le chat.
6. Revenir au projet et demander de reprendre. La commande est :
   python scripts/cloud/envoyer_kaggle.py
   Elle envoie d'abord les 249 volumes train+validation (empreintes déjà calculées),
   jamais les NPY de test dans ce premier paquet. Le test part dans un second
   paquet, lié seulement après meilleur.pt.
""".strip()


def preparer_temporaires() -> None:
    dossier = RACINE / "temp"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR", "PIP_CACHE_DIR"):
        os.environ[nom] = str(dossier if nom != "PIP_CACHE_DIR" else dossier / "pip-cache")
    (dossier / "pip-cache").mkdir(parents=True, exist_ok=True)


class Masque:
    """Garde le secret en mémoire seulement pour l'effacer des messages."""

    def __init__(self, cle: Path) -> None:
        brut = json.loads(cle.read_text(encoding="utf-8"))
        self._utilisateur = str(brut.get("username", "")).strip()
        self._valeurs = [str(valeur) for valeur in brut.values() if isinstance(valeur, str) and len(str(valeur)) > 2]
        self.ok = bool(self._utilisateur) and bool(str(brut.get("key", "")).strip())

    def utilisateur(self) -> str:
        return self._utilisateur

    def texte(self, valeur: str) -> str:
        for secret in self._valeurs:
            valeur = valeur.replace(secret, "[masque]")
        return valeur


def verifier_manifeste() -> list[dict]:
    import csv

    fichiers = lister_fichiers(RACINE)
    with MANIFESTE.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if [ligne["relatif"] for ligne in lignes] != [fichier["relatif"] for fichier in fichiers]:
        raise SystemExit("Le manifeste ne correspond plus à l'inventaire. Envoi arrêté.")
    test = {ligne.strip() for ligne in (RACINE / "data" / "splits" / "test.txt").read_text(encoding="utf-8").splitlines() if ligne.strip()}
    for index, (fichier, ligne) in enumerate(zip(fichiers, lignes), start=1):
        volume_test = fichier["role"] != "metadonnee" and (fichier["patient"] in test or fichier["split"] == "test")
        if volume_test:
            raise SystemExit(f"Volume test dans le paquet d'entraînement : {fichier['relatif']}")
        try:
            empreinte = empreinte_sha256(fichier["chemin"])
        except OSError:
            raise SystemExit(f"Lecture impossible, envoi arrêté : {fichier['relatif']}") from None
        if ligne["sha256"] != empreinte:
            raise SystemExit(f"Empreinte différente, envoi arrêté : {fichier['relatif']}")
        if index % 25 == 0:
            print(f"EMPREINTES {index}/{len(fichiers)}", flush=True)
    return fichiers


def lier(fichiers: list[dict], destination: Path, marque: str) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    for fichier in fichiers:
        cible = destination / fichier["relatif"]
        cible.parent.mkdir(parents=True, exist_ok=True)
        os.link(fichier["chemin"], cible)
    (destination / marque).write_text("scelle\n", encoding="utf-8")


def copier_code(destination: Path) -> None:
    origines = [
        RACINE / "src",
        RACINE / "configs" / "version_a_cloud.yaml",
        RACINE / "requirements-cloud.txt",
        RACINE / "scripts" / "cloud" / "check_gpu.py",
        RACINE / "scripts" / "cloud" / "lancer_version_a.sh",
        RACINE / "scripts" / "cloud" / "kaggle" / "lancer_kaggle.py",
    ]
    for origine in origines:
        cible = destination / origine.relative_to(RACINE)
        if origine.is_dir():
            shutil.copytree(origine, cible)
        else:
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origine, cible)


def ecrire_metadata(destination: Path, utilisateur: str, slug: str, titre: str) -> None:
    (destination / "dataset-metadata.json").write_text(
        json.dumps(
            {
                "title": titre,
                "id": f"{utilisateur}/{slug}",
                "licenses": [{"name": "CC-BY-4.0"}],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def installer_kaggle() -> None:
    site = RACINE / "temp" / "site-kaggle"
    site.mkdir(parents=True, exist_ok=True)
    if str(site) not in sys.path:
        sys.path.insert(0, str(site))
    try:
        import kaggle  # noqa: F401
    except ImportError:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--target", str(site), "kaggle"],
            env=os.environ.copy(),
        )


def kaggle(arguments: list[str], cle: Path) -> subprocess.CompletedProcess:
    environnement = os.environ.copy()
    environnement["KAGGLE_CONFIG_DIR"] = str(cle.parent)
    return subprocess.run(
        [sys.executable, "-m", "kaggle", *arguments],
        cwd=RACINE,
        env=environnement,
        text=True,
        capture_output=True,
        check=False,
    )


def controler_test(fichiers: list[dict]) -> None:
    import csv

    destination = RACINE / "outputs" / "cloud_preparation" / "manifeste_test_scelle.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as flux:
        colonnes = ["relatif", "patient", "split", "role", "octets", "sha256"]
        ecrivain = csv.DictWriter(flux, fieldnames=colonnes)
        ecrivain.writeheader()
        for fichier in fichiers:
            if fichier["split"] != "test":
                raise SystemExit(f"Le paquet scellé contient un fichier hors test : {fichier['relatif']}")
            ecrivain.writerow(
                {
                    "relatif": fichier["relatif"],
                    "patient": fichier["patient"],
                    "split": fichier["split"],
                    "role": fichier["role"],
                    "octets": fichier["octets"],
                    "sha256": empreinte_sha256(fichier["chemin"]),
                }
            )
    print(f"EMPREINTES_TEST_OK fichiers={len(fichiers)} manifeste={destination}")


SLUG_TRAIN = "medrestore-va-train-val"
ARCHIVE_TRAIN = RACINE / "temp" / "medrestore_train_val.zip"
DOSSIER_ENVOI = RACINE / "outputs" / "cloud_preparation" / "envoi_train_validation"
MOTS_PAIEMENT = ("payment", "billing", "credit card", "carte bancaire", "a100", "invoice", "facturation")


def paiement_demande(texte: str) -> bool:
    bas = texte.lower()
    return any(mot in bas for mot in MOTS_PAIEMENT)


def archive_reutilisable(destination: Path, fichiers: list[dict]) -> bool:
    import zipfile

    if not destination.is_file():
        return False
    test = {
        ligne.strip()
        for ligne in (RACINE / "data" / "splits" / "test.txt").read_text(encoding="utf-8").splitlines()
        if ligne.strip()
    }
    with zipfile.ZipFile(destination) as archive:
        noms = set(archive.namelist())
    if "PAQUET_TRAIN_VALIDATION.txt" not in noms:
        return False
    if any(fichier["relatif"] not in noms for fichier in fichiers):
        return False
    for nom in noms:
        if nom.endswith(".npy") and (Path(nom).stem in test or Path(nom).stem == "C158"):
            return False
    return True


def construire_archive(fichiers: list[dict], masque: Masque, destination: Path) -> int:
    import zipfile

    test = {
        ligne.strip()
        for ligne in (RACINE / "data" / "splits" / "test.txt").read_text(encoding="utf-8").splitlines()
        if ligne.strip()
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination.unlink()
    comptes = 0
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
        for index, fichier in enumerate(fichiers, start=1):
            if fichier["role"] != "metadonnee" and fichier["patient"] in test:
                raise SystemExit("Archive refusée : un volume de test y est entré.")
            archive.write(fichier["chemin"], fichier["relatif"])
            comptes += 1
            if index % 25 == 0:
                print(f"ARCHIVE {index}/{len(fichiers)}", flush=True)
        for origine in (
            RACINE / "src",
            RACINE / "configs" / "version_a_cloud.yaml",
            RACINE / "requirements-cloud.txt",
            RACINE / "scripts" / "cloud" / "check_gpu.py",
            RACINE / "scripts" / "cloud" / "lancer_version_a.sh",
            RACINE / "scripts" / "cloud" / "kaggle" / "lancer_kaggle.py",
        ):
            if origine.is_dir():
                for chemin in origine.rglob("*"):
                    if chemin.is_file() and "__pycache__" not in chemin.parts:
                        archive.write(chemin, chemin.relative_to(RACINE).as_posix())
                        comptes += 1
            else:
                archive.write(origine, origine.relative_to(RACINE).as_posix())
                comptes += 1
        archive.writestr("PAQUET_TRAIN_VALIDATION.txt", "scelle\n")
        comptes += 1
        for nom in archive.namelist():
            if nom.endswith(".npy"):
                patient = Path(nom).stem
                if patient in test or patient == "C158":
                    raise SystemExit("Archive refusée après écriture : volume interdit.")
    print(f"ARCHIVE_OK entrees={comptes} octets={destination.stat().st_size}")
    del masque
    return comptes


def client_kaggle():
    site = str(RACINE / "temp" / "site-kaggle")
    ombre = (RACINE / "scripts" / "cloud").resolve()
    sys.path[:] = [entree for entree in sys.path if not entree or Path(entree).resolve() != ombre]
    os.environ["KAGGLE_CONFIG_DIR"] = str(CLE_PROJET.parent)
    sys.path.insert(0, site)
    for nom in list(sys.modules):
        if nom == "kaggle" or nom.startswith("kaggle."):
            del sys.modules[nom]
    import kaggle

    module = sys.modules.get("kaggle.api.kaggle_api_extended")
    if module is None:
        raise SystemExit("BIBLIOTHEQUE_KAGGLE_INTROUVABLE")
    origine = str(getattr(module, "__file__", ""))
    if "site-kaggle" not in origine.replace("/", "\\"):
        raise SystemExit("BIBLIOTHEQUE_KAGGLE_INTROUVABLE")
    api = module.KaggleApi()
    api.authenticate()
    if not getattr(api, "_authenticated", False):
        raise SystemExit("AUTH_FAIL")
    return api


def publier_train(masque: Masque) -> str:
    if DOSSIER_ENVOI.exists():
        shutil.rmtree(DOSSIER_ENVOI)
    DOSSIER_ENVOI.mkdir(parents=True)
    lien = DOSSIER_ENVOI / ARCHIVE_TRAIN.name
    os.link(ARCHIVE_TRAIN, lien)
    ecrire_metadata(DOSSIER_ENVOI, masque.utilisateur(), SLUG_TRAIN, "MedRestore VA train validation")
    api = client_kaggle()
    import contextlib
    import threading

    journal = RACINE / "temp" / "envoi_kaggle.log"
    print("ENVOI_DEBUT", flush=True)
    arret = threading.Event()
    sortie_reelle = sys.stdout

    def suivre() -> None:
        dernier = ""
        while not arret.wait(20):
            if not journal.is_file():
                continue
            try:
                brut = journal.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            ligne = ""
            for brute in masque.texte(brut).splitlines():
                if any(mot in brute.lower() for mot in ("http", "token", "key=", "[masque]")):
                    continue
                if "%" in brute or "upload" in brute.lower():
                    ligne = " ".join(brute.split())[:160]
            if ligne and ligne != dernier:
                print(f"ENVOI_PROGRESSION {ligne}", file=sortie_reelle, flush=True)
                dernier = ligne

    fil = threading.Thread(target=suivre, daemon=True)
    fil.start()
    try:
        with journal.open("w", encoding="utf-8") as flux:
            with contextlib.redirect_stdout(flux), contextlib.redirect_stderr(flux):
                resultat = api.dataset_create_new(str(DOSSIER_ENVOI), public=False, quiet=False, dir_mode="skip")
    except Exception as erreur:
        texte = masque.texte(str(erreur))
        if paiement_demande(texte):
            print("BLOCAGE_PAIEMENT. Aucune carte n'a été saisie.")
            raise SystemExit(3) from None
        print("ENVOI_ECHOUE", type(erreur).__name__)
        raise SystemExit(1) from None
    finally:
        arret.set()
    statut = str(getattr(resultat, "status", "")).lower()
    erreur = masque.texte(str(getattr(resultat, "error", "") or ""))
    if paiement_demande(erreur):
        print("BLOCAGE_PAIEMENT. Aucune carte n'a été saisie.")
        raise SystemExit(3)
    if statut != "ok":
        if "already" in erreur.lower():
            print("DATASET_DEJA_PRESENT nouvelle_version", flush=True)
            try:
                with journal.open("w", encoding="utf-8") as flux:
                    with contextlib.redirect_stdout(flux), contextlib.redirect_stderr(flux):
                        resultat = api.dataset_create_version(
                            str(DOSSIER_ENVOI),
                            "reprise train validation sans test",
                            quiet=False,
                            dir_mode="skip",
                        )
            except Exception as erreur_version:
                texte = masque.texte(str(erreur_version))
                if paiement_demande(texte):
                    print("BLOCAGE_PAIEMENT. Aucune carte n'a été saisie.")
                    raise SystemExit(3) from None
                print("ENVOI_ECHOUE", type(erreur_version).__name__)
                raise SystemExit(1) from None
            statut = str(getattr(resultat, "status", "")).lower()
            erreur = masque.texte(str(getattr(resultat, "error", "") or ""))
            if paiement_demande(erreur):
                print("BLOCAGE_PAIEMENT. Aucune carte n'a été saisie.")
                raise SystemExit(3)
        if statut != "ok":
            print("ENVOI_REFUSE", statut if statut.isalpha() else "statut_inattendu")
            raise SystemExit(1)
    print("ENVOI_ACCEPTE slug=medrestore-va-train-val prive=oui")
    return f"{masque.utilisateur()}/{SLUG_TRAIN}"


def pousser_kernel_gratuit(masque: Masque, cle: Path) -> None:
    dossier = RACINE / "outputs" / "cloud_preparation" / "kernel_kaggle"
    if dossier.exists():
        shutil.rmtree(dossier)
    dossier.mkdir(parents=True)
    shutil.copy2(RACINE / "scripts" / "cloud" / "kaggle" / "lancer_kaggle.py", dossier / "lancer_kaggle.py")
    slug = "medrestore-va-train"
    source = (dossier / "lancer_kaggle.py").read_text(encoding="utf-8")
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "cells": [
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": source.splitlines(keepends=True),
            }
        ],
    }
    (dossier / "lancer_kaggle.ipynb").write_text(json.dumps(notebook), encoding="utf-8")
    meta = {
        "id": f"{masque.utilisateur()}/{slug}",
        "title": "MedRestore VA Train",
        "code_file": "lancer_kaggle.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": "true",
        "enable_gpu": "true",
        "enable_tpu": "false",
        "enable_internet": "true",
        "machine_shape": "NvidiaTeslaT4",
        "docker_image": "gcr.io/kaggle-gpu-images/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf",
        "docker_image_pinning_type": "latest",
        "dataset_sources": [f"{masque.utilisateur()}/{SLUG_TRAIN}"],
        "competition_sources": [],
        "kernel_sources": [],
    }
    if meta.get("machine_shape") != "NvidiaTeslaT4":
        raise SystemExit("Kernel refusé : la forme demandée n'est pas le T4 du quota gratuit.")
    if not str(meta.get("docker_image", "")).startswith("gcr.io/kaggle-gpu-images/python@sha256:"):
        raise SystemExit("Kernel refusé : l'image n'est pas l'image GPU Kaggle.")
    if any(nom in meta for nom in ("accelerator", "gpu_type")):
        raise SystemExit("Kernel refusé : un paramètre de GPU payant est présent.")
    if meta["enable_tpu"] != "false" or meta["enable_gpu"] != "true":
        raise SystemExit("Kernel refusé : le réglage GPU n'est pas le quota gratuit.")
    if len(meta["dataset_sources"]) != 1 or "test" in meta["dataset_sources"][0]:
        raise SystemExit("Kernel refusé : le test ne doit pas être monté.")
    (dossier / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    del cle
    api = client_kaggle()
    journal = RACINE / "temp" / "kernel_kaggle.log"
    try:
        import contextlib

        with journal.open("w", encoding="utf-8") as flux:
            with contextlib.redirect_stdout(flux), contextlib.redirect_stderr(flux):
                resultat = api.kernels_push(str(dossier))
    except Exception as erreur:
        texte = masque.texte(str(erreur))
        if paiement_demande(texte):
            print("BLOCAGE_PAIEMENT. Le kernel gratuit n'a pas été confirmé. Aucune carte n'a été saisie.")
            raise SystemExit(3) from None
        print("KERNEL_REFUSE", type(erreur).__name__)
        raise SystemExit(1) from None
    erreur = masque.texte(str(getattr(resultat, "error", "") or ""))
    if paiement_demande(erreur):
        print("BLOCAGE_PAIEMENT. Le kernel gratuit n'a pas été confirmé. Aucune carte n'a été saisie.")
        raise SystemExit(3)
    if erreur.strip():
        court = " ".join(masque.texte(erreur).split())[:160]
        if any(mot in court.lower() for mot in ("http", "token", "key=")):
            court = "message_masque"
        print("KERNEL_REFUSE", court)
        raise SystemExit(1)
    if list(getattr(resultat, "invalid_dataset_sources", []) or []):
        print("KERNEL_REFUSE source_dataset")
        raise SystemExit(1)
    print(
        f"KERNEL_GRATUIT_POUSSE enable_gpu=true enable_tpu=false machine_shape=NvidiaTeslaT4 image=kaggle-gpu-images/python "
        f"dataset=train-validation version={int(getattr(resultat, 'version_number', 0) or 0)}"
    )


def controler_tailles() -> list[dict]:
    import csv

    fichiers = lister_fichiers(RACINE)
    with MANIFESTE.open(encoding="utf-8", newline="") as flux:
        lignes = list(csv.DictReader(flux))
    if [ligne["relatif"] for ligne in lignes] != [fichier["relatif"] for fichier in fichiers]:
        raise SystemExit("Le manifeste ne correspond plus à l'inventaire. Envoi arrêté.")
    test = {
        ligne.strip()
        for ligne in (RACINE / "data" / "splits" / "test.txt").read_text(encoding="utf-8").splitlines()
        if ligne.strip()
    }
    for fichier, ligne in zip(fichiers, lignes):
        volume_test = fichier["role"] != "metadonnee" and (fichier["patient"] in test or fichier["split"] == "test")
        if volume_test:
            raise SystemExit(f"Volume test dans le paquet d'entraînement : {fichier['relatif']}")
        if fichier["chemin"].stat().st_size != int(ligne["octets"]):
            raise SystemExit(f"Taille différente, envoi arrêté : {fichier['relatif']}")
        fichier["octets"] = int(ligne["octets"])
    return fichiers


def verifier_integralite_distante(reference: str, fichiers: list[dict], octets_archive: int) -> None:
    import time

    import requests

    brut = json.loads(CLE_PROJET.read_text(encoding="utf-8"))
    auth = (str(brut.get("username", "")).strip(), str(brut.get("key", "")).strip())
    del brut
    owner, slug = reference.split("/", 1)
    statut = ""
    for _ in range(40):
        try:
            reponse = requests.get(
                f"https://www.kaggle.com/api/v1/datasets/status/{owner}/{slug}",
                auth=auth,
                timeout=60,
            )
        except requests.RequestException as erreur:
            if paiement_demande(str(erreur)):
                print("BLOCAGE_PAIEMENT pendant la vérification distante.")
                raise SystemExit(3) from None
            print("STATUT_INDISPONIBLE", type(erreur).__name__)
            raise SystemExit(1) from None
        if reponse.status_code != 200:
            if paiement_demande(reponse.text or ""):
                print("BLOCAGE_PAIEMENT pendant la vérification distante.")
                raise SystemExit(3)
            print("STATUT_INDISPONIBLE", reponse.status_code)
            raise SystemExit(1)
        statut = reponse.text.strip().strip('"')
        if not statut.isidentifier():
            statut = "inattendu"
        print(f"STATUT_DATASET {statut}", flush=True)
        if statut in {"ready", "error", "failed"}:
            break
        time.sleep(30)
    if statut != "ready":
        print(f"INTEGRITE_EN_ATTENTE statut={statut}")
        raise SystemExit(1)
    distants = []
    jeton = None
    for _ in range(40):
        params = {"pageSize": 200}
        if jeton:
            params["pageToken"] = jeton
        reponse = requests.get(
            f"https://www.kaggle.com/api/v1/datasets/list/{owner}/{slug}",
            params=params,
            auth=auth,
            timeout=120,
        )
        if reponse.status_code != 200:
            print("LISTE_INDISPONIBLE", reponse.status_code)
            raise SystemExit(1)
        corps = reponse.json()
        distants.extend(corps.get("datasetFiles") or [])
        jeton = corps.get("nextPageToken") or None
        if not jeton:
            break
    noms = {str(fichier.get("name", "")).replace("\\", "/") for fichier in distants}
    tailles = {
        str(fichier.get("name", "")).replace("\\", "/"): int(fichier.get("totalBytes") or 0) for fichier in distants
    }
    volumes = [fichier for fichier in fichiers if fichier["role"] != "metadonnee"]
    test = {
        ligne.strip()
        for ligne in (RACINE / "data" / "splits" / "test.txt").read_text(encoding="utf-8").splitlines()
        if ligne.strip()
    }
    if any(Path(nom).stem in test or Path(nom).stem == "C158" for nom in noms if nom.endswith(".npy")):
        print("INTEGRITE_ECHOUEE volume_interdit")
        raise SystemExit(1)
    if any(fichier["relatif"] in noms for fichier in volumes):
        manquants = [fichier["relatif"] for fichier in volumes if fichier["relatif"] not in noms]
        ecarts = [
            fichier["relatif"]
            for fichier in volumes
            if fichier["relatif"] in tailles and tailles[fichier["relatif"]] != fichier["octets"]
        ]
        if manquants or ecarts or "PAQUET_TRAIN_VALIDATION.txt" not in noms:
            print(f"INTEGRITE_ECHOUEE manquants={len(manquants)} ecarts={len(ecarts)}")
            raise SystemExit(1)
        print(
            f"INTEGRITE_OK mode=fichiers volumes={len(volumes)} fichiers={len(noms)} "
            f"octets={sum(fichier['octets'] for fichier in volumes)} test=0"
        )
        return
    archives = [nom for nom in noms if nom.endswith(".zip")]
    if len(archives) == 1 and tailles[archives[0]] == octets_archive:
        print(f"INTEGRITE_OK mode=archive octets={octets_archive} volumes_dans_archive={len(volumes)}")
        return
    print(f"INTEGRITE_ECHOUEE fichiers_distants={len(noms)} archives={len(archives)}")
    raise SystemExit(1)


def main() -> None:
    import argparse

    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--train-seulement", action="store_true")
    analyseur.add_argument("--kernel-gratuit", action="store_true")
    arguments = analyseur.parse_args()
    preparer_temporaires()
    os.environ["KAGGLE_CONFIG_DIR"] = str(CLE_PROJET.parent)
    cle = trouver_cle()
    if cle is None:
        print(message_blocage())
        raise SystemExit(2)
    masque = Masque(cle)
    if not masque.ok:
        print("FORMAT_INVALID")
        raise SystemExit(2)
    print("CLE_TROUVEE")
    if not arguments.train_seulement and not arguments.kernel_gratuit:
        print("RIEN_ENVOYE. Préciser --train-seulement. Le test n'est pas envoyé par ce script.")
        return
    if arguments.train_seulement:
        print("VERIFICATION_EMPREINTES")
        fichiers = verifier_manifeste()
    else:
        print("CONTROLE_TAILLES")
        fichiers = controler_tailles()
    volumes = [fichier for fichier in fichiers if fichier["role"] != "metadonnee"]
    print(
        f"{'EMPREINTES_OK' if arguments.train_seulement else 'TAILLES_OK'} fichiers={len(fichiers)} volumes={len(volumes)} "
        f"patients={len({fichier['patient'] for fichier in volumes})} "
        f"octets={sum(fichier['octets'] for fichier in volumes)} test_dans_liste=0"
    )
    if arguments.train_seulement:
        libre = shutil.disk_usage(RACINE).free
        besoin = sum(fichier["octets"] for fichier in fichiers) + 2 * 1024**3
        if libre < besoin:
            print(f"ESPACE_INSUFFISANT libre={libre} besoin={besoin}")
            raise SystemExit(1)
    installer_kaggle()
    if arguments.train_seulement:
        if not archive_reutilisable(ARCHIVE_TRAIN, fichiers):
            construire_archive(fichiers, masque, ARCHIVE_TRAIN)
        else:
            print(f"ARCHIVE_REUTILISEE octets={ARCHIVE_TRAIN.stat().st_size}")
        reference = publier_train(masque)
        verifier_integralite_distante(reference, fichiers, ARCHIVE_TRAIN.stat().st_size)
    if arguments.kernel_gratuit and not arguments.train_seulement:
        verifier_integralite_distante(
            f"{masque.utilisateur()}/{SLUG_TRAIN}",
            fichiers,
            ARCHIVE_TRAIN.stat().st_size,
        )
    if arguments.kernel_gratuit:
        pousser_kernel_gratuit(masque, cle)
        print("ENTRAINEMENT_NON_TERMINE. Aucune loss d'époque n'est encore sur F:.")


if __name__ == "__main__":
    main()
