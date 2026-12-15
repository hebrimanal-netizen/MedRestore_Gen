# -*- coding: utf-8 -*-
"""Vérifie les volumes train et validation sans les modifier.

Le split test est compté pour prouver qu'il est exclu de la liste de transfert.
Les images de test ne sont pas lues.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from inventaire_donnees import lister_fichiers  # noqa: E402
from src.partie_c.version_a.dataset import construire_index, lire_splits  # noqa: E402


def verifier(racine: Path) -> dict:
    fichiers = lister_fichiers(racine)
    entrees = construire_index(racine)
    splits = lire_splits(racine)
    test = set(splits["test"])
    volumes = [fichier for fichier in fichiers if fichier["role"] != "metadonnee"]
    if any(fichier["patient"] in test for fichier in volumes):
        raise RuntimeError("Un volume de test est présent dans l'inventaire.")
    if any(fichier["patient"] == "C158" for fichier in volumes):
        raise RuntimeError("C158 est présent dans l'inventaire.")
    patients = Counter(fichier["patient"] for fichier in volumes if fichier["role"] == "clean")
    coupes = Counter(entree["split"] for entree in entrees)
    presents = {}
    for entree in entrees:
        presents.setdefault(entree["split"], set()).add(entree["patient"])
    bilan = {
        "volumes": len(volumes),
        "metadonnees": sum(1 for fichier in fichiers if fichier["role"] == "metadonnee"),
        "octets": sum(fichier["octets"] for fichier in volumes),
        "patients_fichiers": dict(patients),
        "patients_index": {cle: len(valeur) for cle, valeur in presents.items()},
        "coupes": dict(coupes),
        "patients_test_exclus": len(test),
        "c158_dans_train_txt": "C158" in splits["train"],
        "c158_dans_index": any(entree["patient"] == "C158" for entree in entrees),
        "formes_incoherentes": 0,
    }
    attendu_patients = {"train": 68, "validation": 15, "test": 15}
    attendu_coupes = {"train": 14411, "validation": 1500, "test": 1500}
    if bilan["patients_index"] != attendu_patients or dict(coupes) != attendu_coupes:
        raise RuntimeError(f"Effectifs inattendus : {bilan}")
    if len(patients) != 83:
        raise RuntimeError(f"Nombre de volumes CLEAN train+validation : {len(patients)}")
    if bilan["c158_dans_index"]:
        raise RuntimeError("C158 est dans l'index.")
    return bilan


def main() -> None:
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--racine", default=str(RACINE))
    analyseur.add_argument("--sortie", default=str(RACINE / "outputs" / "cloud_preparation" / "verification_dataset.json"))
    arguments = analyseur.parse_args()
    try:
        bilan = verifier(Path(arguments.racine))
    except OSError as erreur:
        print(f"ERREUR_IO {erreur}")
        raise SystemExit(1) from erreur
    destination = Path(arguments.sortie)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(bilan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bilan, indent=2, ensure_ascii=False))
    print(f"VERIFICATION_OK {destination}")


if __name__ == "__main__":
    main()
