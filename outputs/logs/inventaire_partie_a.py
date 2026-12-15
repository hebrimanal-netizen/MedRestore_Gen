# -*- coding: utf-8 -*-
"""Inventaire lecture seule de la partie A. N'écrit qu'un petit JSON sur F:."""
from __future__ import annotations

import csv
import json
import os
import shutil
from pathlib import Path

import numpy as np

RACINE = Path(r"F:\MedRestore_Gen")
os.environ["TEMP"] = str(RACINE / "outputs" / "logs" / "tmp")
os.environ["TMP"] = os.environ["TEMP"]
os.environ["MPLCONFIGDIR"] = os.environ["TEMP"]
Path(os.environ["TEMP"]).mkdir(parents=True, exist_ok=True)

CATALOGUES = [
    RACINE / "data" / "raw" / "catalogue_series.csv",
    RACINE / "outputs" / "rapports" / "catalogue_series.csv",
]


def series_thorax(chemin):
    with chemin.open("r", encoding="utf-8-sig", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    thorax = []
    for ligne in lignes:
        patient = (ligne.get("PatientID") or "").strip()
        description = (ligne.get("SeriesDescription") or "").strip()
        selection = (ligne.get("selectionnee") or "").strip()
        if patient.startswith("C") and description == "Full Dose Images" and selection == "oui":
            thorax.append(ligne)
    return thorax


def compter(patient):
    dossier = RACINE / "data" / "raw" / patient
    dcm = 0
    zip_octets = []
    autres = 0
    if not dossier.is_dir():
        return dcm, zip_octets, autres, False
    pile = [dossier]
    while pile:
        courant = pile.pop()
        with os.scandir(courant) as elements:
            for element in elements:
                if element.is_dir(follow_symlinks=False):
                    pile.append(element.path)
                elif element.is_file(follow_symlinks=False):
                    nom = element.name.lower()
                    if nom.endswith(".dcm"):
                        dcm += 1
                    elif nom.endswith(".zip"):
                        zip_octets.append({"chemin": element.path, "octets": element.stat().st_size})
                    else:
                        autres += 1
    return dcm, zip_octets, autres, True


def controler_npy(chemin, annonce):
    resultat = {
        "present": chemin.exists(),
        "ok": False,
        "forme": None,
        "dtype": None,
        "min": None,
        "max": None,
        "nan": None,
        "inf": None,
        "octets": chemin.stat().st_size if chemin.exists() else 0,
    }
    if not chemin.exists():
        return resultat
    volume = np.load(chemin, mmap_mode="r")
    try:
        forme = tuple(int(v) for v in volume.shape)
        resultat["forme"] = list(forme)
        resultat["dtype"] = str(volume.dtype)
        nan = int(np.isnan(volume).sum())
        inf = int(np.isinf(volume).sum())
        resultat["nan"] = nan
        resultat["inf"] = inf
        if nan == 0 and inf == 0 and volume.size:
            resultat["min"] = float(volume.min())
            resultat["max"] = float(volume.max())
        flottant = np.issubdtype(volume.dtype, np.floating)
        forme_ok = len(forme) == 3 and forme[1:] == (256, 256) and forme[0] > 0
        bornes_ok = resultat["min"] is not None and resultat["min"] >= 0.0 and resultat["max"] <= 1.0
        resultat["ok"] = bool(flottant and forme_ok and nan == 0 and inf == 0 and bornes_ok)
        resultat["n_egal_imagecount"] = bool(forme_ok and forme[0] == annonce)
    finally:
        del volume
    return resultat


def main():
    catalogues = {}
    for chemin in CATALOGUES:
        series = series_thorax(chemin)
        catalogues[str(chemin)] = {
            "series": len(series),
            "patients": sorted({ligne["PatientID"].strip() for ligne in series}),
        }
    reference = series_thorax(CATALOGUES[0])
    par_patient = {}
    for ligne in reference:
        patient = ligne["PatientID"].strip()
        if patient in par_patient:
            raise SystemExit(f"doublon {patient}")
        par_patient[patient] = ligne
    patients = sorted(par_patient)
    valides = []
    dicom_ok_npy_ko = []
    echecs = []
    restants = []
    details = []
    for indice, patient in enumerate(patients, start=1):
        annonce = int(par_patient[patient]["ImageCount"])
        uid = par_patient[patient]["SeriesInstanceUID"].strip()
        dcm, zips, autres, dossier = compter(patient)
        npy = controler_npy(RACINE / "data" / "processed" / f"{patient}.npy", annonce)
        dicom_ok = dcm == annonce and annonce > 0
        complet = dicom_ok and npy["ok"]
        entree = {
            "patient": patient,
            "uid": uid,
            "image_count": annonce,
            "dossier": dossier,
            "dicom": dcm,
            "autres": autres,
            "zips": zips,
            "dicom_ok": dicom_ok,
            "npy_ok": npy["ok"],
            "npy": {cle: npy[cle] for cle in ("present", "forme", "dtype", "min", "max", "nan", "inf", "ok")},
        }
        details.append(entree)
        if complet:
            valides.append(patient)
        elif dicom_ok and not npy["ok"]:
            dicom_ok_npy_ko.append(patient)
        elif not dicom_ok:
            if dcm == 0 and not npy["ok"]:
                restants.append(patient)
            else:
                echecs.append(patient)
        print(
            f"{indice}/99 {patient} dicom={dcm}/{annonce} npy_ok={npy['ok']} forme={npy['forme']}",
            flush=True,
        )
    libre = shutil.disk_usage(RACINE).free
    rapport = {
        "patients_catalogue": len(patients),
        "catalogues": {cle: {"series": valeur["series"], "patients": len(valeur["patients"])} for cle, valeur in catalogues.items()},
        "catalogues_identiques": catalogues[str(CATALOGUES[0])]["patients"] == catalogues[str(CATALOGUES[1])]["patients"],
        "valides": valides,
        "dicom_complets_npy_invalides": dicom_ok_npy_ko,
        "dicom_incomplets_ou_absents": sorted(set(echecs) | set(restants)),
        "absents": restants,
        "incomplets": echecs,
        "espace_libre_F_octets": libre,
        "details_non_valides": [element for element in details if not (element["dicom_ok"] and element["npy_ok"])],
    }
    destination = RACINE / "outputs" / "logs" / "inventaire_partie_a.json"
    destination.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print("INVENTAIRE", destination)
    print("valides", len(valides))
    print("dicom_ok_npy_ko", dicom_ok_npy_ko)
    print("absents", restants)
    print("incomplets", echecs)
    print("libre", libre)


if __name__ == "__main__":
    main()
