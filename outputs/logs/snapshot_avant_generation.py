# -*- coding: utf-8 -*-
"""Relevé stdlib des tailles et mtimes avant la génération. Aucun import scientifique."""
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
SORTIE = RACINE / "outputs" / "partie_b" / "paires" / "rapports" / "signatures_avant.json"

DOSSIERS = (
    RACINE / "data" / "splits",
    RACINE / "data" / "processed",
    RACINE / "data" / "raw",
    RACINE / "outputs" / "figures",
    RACINE / "outputs" / "rapports",
    RACINE / "outputs" / "partie_b" / "prototype_C219_slice172",
    RACINE / "outputs" / "partie_b" / "pilote",
    RACINE / "notebooks",
    RACINE / "config",
)

FICHIERS = (
    RACINE / "medrestore" / "simuler_bruit.py",
    RACINE / "medrestore" / "generer_paires.py",
    RACINE / "medrestore" / "donnees_partition.py",
    RACINE / "medrestore" / "verifier_partie_a.py",
)


def signature(chemin):
    info = chemin.stat()
    return {
        "chemin": str(chemin.resolve()),
        "octets": int(info.st_size),
        "mtime_ns": int(info.st_mtime_ns),
    }


def main():
    fichiers = []
    for dossier in DOSSIERS:
        if not dossier.is_dir():
            raise SystemExit(f"STOP dossier absent : {dossier}")
        for chemin in dossier.rglob("*"):
            if chemin.is_file():
                fichiers.append(signature(chemin))
    for chemin in FICHIERS:
        if not chemin.is_file():
            raise SystemExit(f"STOP fichier absent : {chemin}")
        fichiers.append(signature(chemin))
    fichiers.sort(key=lambda item: item["chemin"].lower())
    patients = []
    total_coupes = 0
    for meta in sorted((RACINE / "data" / "processed").glob("C*.meta.json")):
        brut = json.loads(meta.read_text(encoding="utf-8"))
        if isinstance(brut.get("stats"), dict):
            stats = brut["stats"]
        else:
            stats = brut
        n = int(stats["coupes_enregistrees"])
        patients.append({"patient_id": meta.name.replace(".meta.json", ""), "n": n, "octets_npy": (meta.with_suffix("").with_suffix(".npy")).stat().st_size})
        total_coupes += n
    patients.sort(key=lambda item: (item["n"], item["patient_id"]))
    contenu = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "cwd": os.getcwd(),
        "C_libre": int(shutil.disk_usage("C:\\").free),
        "F_libre": int(shutil.disk_usage("F:\\").free),
        "n_fichiers": len(fichiers),
        "n_patients_meta": len(patients),
        "total_coupes_meta": total_coupes,
        "patient_le_plus_petit": patients[0],
        "patient_le_plus_grand": patients[-1],
        "fichiers": fichiers,
        "patients": patients,
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(contenu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"FICHIERS {len(fichiers)}")
    print(f"PATIENTS {len(patients)}")
    print(f"COUPES {total_coupes}")
    print(f"MIN {patients[0]['patient_id']} {patients[0]['n']}")
    print(f"MAX {patients[-1]['patient_id']} {patients[-1]['n']}")
    print(f"C {contenu['C_libre']}")
    print(f"F {contenu['F_libre']}")


if __name__ == "__main__":
    main()
