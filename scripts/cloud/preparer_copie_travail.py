# -*- coding: utf-8 -*-
"""Prépare la liste, les empreintes ou une copie locale train/validation.

Par défaut, aucun fichier source n'est copié et aucun réseau n'est contacté.
--empreintes lit les volumes pour calculer SHA-256.
--copier écrit une copie sous le dossier demandé, après contrôle de l'espace.
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from inventaire_donnees import empreinte_sha256, lister_fichiers  # noqa: E402


def ecrire_manifeste(fichiers: list[dict], destination: Path, calculer: bool) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as flux:
        colonnes = ["relatif", "patient", "split", "role", "octets", "forme_lue", "dtype", "sha256"]
        ecrivain = csv.DictWriter(flux, fieldnames=colonnes)
        ecrivain.writeheader()
        for fichier in fichiers:
            empreinte = empreinte_sha256(fichier["chemin"]) if calculer else ""
            fichier["sha256"] = empreinte
            ecrivain.writerow({cle: fichier.get(cle, "") for cle in colonnes})
    liste = destination.with_name("liste_fichiers_train_validation.txt")
    liste.write_text("".join(fichier["relatif"] + "\n" for fichier in fichiers), encoding="utf-8")


def copier(fichiers: list[dict], destination: Path, reserve_octets: int) -> None:
    besoin = sum(fichier["octets"] for fichier in fichiers) + reserve_octets
    usage = shutil.disk_usage(destination if destination.exists() else destination.parent)
    if usage.free < besoin:
        raise OSError(f"Espace insuffisant : {usage.free} libres, {besoin} demandés.")
    for fichier in fichiers:
        cible = destination / fichier["relatif"]
        cible.parent.mkdir(parents=True, exist_ok=True)
        temporaire = cible.with_suffix(cible.suffix + ".part")
        shutil.copy2(fichier["chemin"], temporaire)
        temporaire.replace(cible)
        if "sha256" in fichier and fichier["sha256"]:
            obtenu = empreinte_sha256(cible)
            if obtenu != fichier["sha256"]:
                raise RuntimeError(f"Empreinte différente après copie : {fichier['relatif']}")


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--racine", default=str(RACINE))
    analyseur.add_argument("--manifeste", default=str(RACINE / "outputs" / "cloud_preparation" / "manifeste_train_validation.csv"))
    analyseur.add_argument("--empreintes", action="store_true")
    analyseur.add_argument("--copier", default="")
    analyseur.add_argument("--limite", type=int, default=0)
    analyseur.add_argument("--reserve-octets", type=int, default=1024**3)
    arguments = analyseur.parse_args()
    try:
        fichiers = lister_fichiers(Path(arguments.racine))
    except OSError as erreur:
        print(f"ERREUR_IO {erreur}")
        raise SystemExit(1) from erreur
    if any(fichier["split"] == "test" and fichier["role"] != "metadonnee" for fichier in fichiers):
        raise RuntimeError("La liste contient un volume de test.")
    if arguments.limite > 0:
        fichiers = fichiers[: arguments.limite]
    ecrire_manifeste(fichiers, Path(arguments.manifeste), arguments.empreintes)
    print(f"MANIFESTE {arguments.manifeste} fichiers {len(fichiers)} empreintes {arguments.empreintes}")
    if arguments.copier:
        copier(fichiers, Path(arguments.copier), arguments.reserve_octets)
        print(f"COPIE_LOCALE {arguments.copier}")
    else:
        print("COPIE_NON_EFFECTUEE")


if __name__ == "__main__":
    main()
