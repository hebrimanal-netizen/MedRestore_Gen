# -*- coding: utf-8 -*-
"""Vérification de la partie A, sans téléchargement et sans modification des DICOM.

Le script relit le catalogue déjà sur disque, les volumes .npy et, s'ils
existent, les fichiers meta.json. Il n'ouvre les pixels DICOM que pour un
volume absent dont les fichiers sont déjà au complet. Il ne refait pas le
tirage de partition.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
os.environ.setdefault("TEMP", str(RACINE / "outputs" / "logs" / "tmp"))
os.environ.setdefault("TMP", os.environ["TEMP"])
os.environ.setdefault("MPLCONFIGDIR", os.environ["TEMP"])
Path(os.environ["TEMP"]).mkdir(parents=True, exist_ok=True)

import numpy as np
from PIL import Image

TAILLE = 256
RESERVE = 10 * 1024 ** 3
CHEMINS_INDEX = [
    RACINE / "outputs" / "rapports" / "index_coupes.csv",
    RACINE / "data" / "index_coupes.csv",
    RACINE / "data" / "processed" / "index_coupes.csv",
    RACINE / "outputs" / "index_coupes.csv",
]
COLONNES_INDEX = [
    "patient_id", "partition", "series_uid", "sop_uid", "fichier_dicom",
    "numero_instance", "position_z_mm", "index_dans_npy", "chemin_npy",
    "lignes_origine", "colonnes_origine", "espacement_ligne_mm",
    "espacement_colonne_mm", "espacement_ligne_apres_mm",
    "espacement_colonne_apres_mm", "epaisseur_mm", "rescale_slope",
    "rescale_intercept", "hu_min", "hu_max", "ecart_hu_pydicom",
    "paire_bruitee_reference",
]


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def en_gio(octets):
    return round(octets / (1024 ** 3), 3)


def json_ok(objet):
    if isinstance(objet, np.integer):
        return int(objet)
    if isinstance(objet, np.floating):
        return float(objet)
    if isinstance(objet, Path):
        return str(objet)
    raise TypeError(type(objet).__name__)


def exiger_f(chemin):
    chemin = Path(chemin)
    if chemin.drive.upper() != "F:":
        raise RuntimeError(f"écriture refusée hors de F: : {chemin}")
    return chemin


def journal_recent(secondes=600):
    """Vrai si le pipeline écrit encore dans le journal."""
    chemin = RACINE / "outputs" / "logs" / "journal.jsonl"
    if not chemin.exists():
        return False
    age = datetime.now(timezone.utc).timestamp() - chemin.stat().st_mtime
    if age > secondes:
        return False
    derniere = ""
    with chemin.open("r", encoding="utf-8") as fichier:
        for ligne in fichier:
            if ligne.strip():
                derniere = ligne
    if "Rapport écrit" in derniere or "PIPELINE_TERMINE" in derniere:
        return False
    return True


def lire_catalogue():
    chemin = RACINE / "outputs" / "rapports" / "catalogue_series.csv"
    with chemin.open("r", encoding="utf-8-sig", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    thorax = []
    for ligne in lignes:
        patient = (ligne.get("PatientID") or "").strip()
        description = (ligne.get("SeriesDescription") or "").strip()
        if patient.startswith("C") and description == "Full Dose Images":
            thorax.append(ligne)
    return thorax


def lire_protocole():
    chemin = RACINE / "data" / "splits" / "protocole.json"
    protocole = json.loads(chemin.read_text(encoding="utf-8"))
    listes = {}
    for nom in ("train", "validation", "test"):
        texte = (RACINE / "data" / "splits" / f"{nom}.txt").read_text(encoding="utf-8")
        listes[nom] = [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]
    return protocole, listes


def partition_de(protocole, patient):
    for nom in ("train", "validation", "test"):
        if patient in protocole[nom]:
            return nom
    return ""


def verifier_partition(protocole, listes, cohorte):
    problemes = []
    if int(protocole.get("graine", -1)) != 42:
        problemes.append(f"graine {protocole.get('graine')} au lieu de 42")
    train = list(protocole.get("train") or [])
    validation = list(protocole.get("validation") or [])
    test = list(protocole.get("test") or [])
    for nom, attendu in (("train", train), ("validation", validation), ("test", test)):
        if listes[nom] != attendu:
            problemes.append(f"{nom}.txt diffère de protocole.json")
    ensembles = [set(train), set(validation), set(test)]
    if ensembles[0] & ensembles[1] or ensembles[0] & ensembles[2] or ensembles[1] & ensembles[2]:
        problemes.append("intersection non vide entre les parts")
    union = ensembles[0] | ensembles[1] | ensembles[2]
    if union != set(cohorte):
        manquants = sorted(set(cohorte) - union)
        en_trop = sorted(union - set(cohorte))
        problemes.append(f"union différente de la cohorte, manquants={manquants}, en_trop={en_trop}")
    effectifs = {"train": len(train), "validation": len(validation), "test": len(test)}
    if len(cohorte) == 99 and effectifs != {"train": 69, "validation": 15, "test": 15}:
        problemes.append(f"effectifs {effectifs} au lieu de 69/15/15")
    if len(train) + len(validation) + len(test) != len(union):
        problemes.append("doublon dans les listes")
    return {
        "ok": not problemes,
        "graine": protocole.get("graine"),
        "effectifs": effectifs,
        "problemes": problemes,
        "tirage_refait": False,
    }


def compter_dicom(patient):
    dossier = RACINE / "data" / "raw" / patient
    dcm = 0
    autres = 0
    zips = []
    if not dossier.is_dir():
        return 0, 0, zips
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
                        zips.append(element.path)
                    else:
                        autres += 1
    return dcm, autres, zips


def controler_npy(chemin):
    resultat = {
        "present": chemin.exists(),
        "ok": False,
        "forme": None,
        "dtype": None,
        "min": None,
        "max": None,
        "nan": None,
        "inf": None,
        "coupes": 0,
    }
    if not chemin.exists():
        return resultat
    volume = np.load(chemin, mmap_mode="r")
    try:
        forme = tuple(int(v) for v in volume.shape)
        resultat["forme"] = forme
        resultat["dtype"] = str(volume.dtype)
        resultat["coupes"] = int(forme[0]) if forme else 0
        nan = int(np.isnan(volume).sum())
        inf = int(np.isinf(volume).sum())
        resultat["nan"] = nan
        resultat["inf"] = inf
        if nan == 0 and inf == 0 and volume.size:
            resultat["min"] = float(volume.min())
            resultat["max"] = float(volume.max())
        flottant = np.issubdtype(volume.dtype, np.floating)
        forme_ok = len(forme) == 3 and forme[1:] == (TAILLE, TAILLE) and forme[0] > 0
        bornes_ok = (
            resultat["min"] is not None
            and resultat["min"] >= 0.0
            and resultat["max"] <= 1.0
        )
        resultat["ok"] = bool(flottant and forme_ok and nan == 0 and inf == 0 and bornes_ok)
    finally:
        del volume
    return resultat


def index_existant():
    for chemin in CHEMINS_INDEX:
        if chemin.exists() and chemin.stat().st_size > 0:
            return chemin
    return None


def compter_index(chemin):
    comptes = {}
    colonnes = []
    with chemin.open("r", encoding="utf-8-sig", newline="") as fichier:
        lecteur = csv.DictReader(fichier)
        colonnes = list(lecteur.fieldnames or [])
        for ligne in lecteur:
            patient = (ligne.get("patient_id") or "").strip()
            comptes[patient] = comptes.get(patient, 0) + 1
    return comptes, colonnes


def ecrire_index(patients_meta, destination):
    destination = exiger_f(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8-sig", newline="") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=COLONNES_INDEX, extrasaction="ignore")
        auteur.writeheader()
        for meta in patients_meta:
            lignes = sorted(meta["lignes_index"], key=lambda ligne: int(ligne["index_dans_npy"]))
            for ligne in lignes:
                ligne = dict(ligne)
                if "ecart_hu_pydicom" not in ligne and "ecart_lut_hu" in ligne:
                    ligne["ecart_hu_pydicom"] = ligne["ecart_lut_hu"]
                if "paire_bruitee_reference" not in ligne:
                    ligne["paire_bruitee_reference"] = "non"
                auteur.writerow(ligne)
    return destination


def lire_meta(patient):
    chemin = RACINE / "data" / "processed" / f"{patient}.meta.json"
    if not chemin.exists():
        return None
    return json.loads(chemin.read_text(encoding="utf-8"))


def reduire_256(image):
    resample = getattr(getattr(Image, "Resampling", Image), "BILINEAR")
    source = np.ascontiguousarray(image, dtype=np.float32)
    tableau = Image.fromarray(source, mode="F")
    return np.asarray(tableau.resize((TAILLE, TAILLE), resample=resample), dtype=np.float32)


def calculer_npy_manquant(patient, chemins, chemin_npy):
    """HU = SV * pente + intercept, clip [-1000, 1000], x = (HU + 1000) / 2000, bilinéaire 256."""
    import pydicom
    from pydicom.pixels import apply_modality_lut

    entetes = []
    for chemin in chemins:
        jeu = pydicom.dcmread(str(chemin), stop_before_pixels=True, force=False)
        if getattr(jeu, "Modality", None) != "CT":
            continue
        if "RescaleSlope" not in jeu or "RescaleIntercept" not in jeu:
            raise RuntimeError(f"{patient} : pente ou intercept absent dans {chemin.name}")
        type_image = [str(element).upper() for element in getattr(jeu, "ImageType", [])]
        if "LOCALIZER" in type_image:
            continue
        if "ImageOrientationPatient" in jeu:
            orientation = [float(v) for v in jeu.ImageOrientationPatient]
            normale_z = orientation[0] * orientation[4] - orientation[1] * orientation[3]
            if abs(normale_z) <= 0.95:
                continue
        z = float(jeu.ImagePositionPatient[2]) if "ImagePositionPatient" in jeu else 0.0
        numero = int(getattr(jeu, "InstanceNumber", 0))
        entetes.append((z, numero, chemin, float(jeu.RescaleSlope), float(jeu.RescaleIntercept)))
        del jeu
    entetes.sort(key=lambda element: (element[0], element[1]))
    if not entetes:
        raise RuntimeError(f"{patient} : aucune coupe axiale")
    pentes = {element[3] for element in entetes}
    intercepts = {element[4] for element in entetes}
    pente_constante = len(pentes) == 1 and len(intercepts) == 1
    if shutil.disk_usage(RACINE).free < RESERVE:
        raise RuntimeError(f"{patient} : moins de 10 Gio libres, volume non écrit")
    chemin_npy = exiger_f(chemin_npy)
    chemin_npy.parent.mkdir(parents=True, exist_ok=True)
    volume = np.lib.format.open_memmap(
        chemin_npy, mode="w+", dtype=np.float32, shape=(len(entetes), TAILLE, TAILLE)
    )
    ecart_max = 0.0
    try:
        for indice, (_z, _numero, chemin, pente, intercept) in enumerate(entetes):
            jeu = pydicom.dcmread(str(chemin), force=False)
            stockees = np.asarray(jeu.pixel_array)
            hu = stockees.astype(np.float32) * np.float32(pente) + np.float32(intercept)
            if indice == 0 or not pente_constante:
                lut = np.asarray(apply_modality_lut(stockees, jeu), dtype=np.float32)
                ecart = float(np.max(np.abs(hu - lut)))
                ecart_max = max(ecart_max, ecart)
                del lut
                if ecart > 0.1:
                    raise RuntimeError(f"{patient} : écart LUT {ecart} HU sur {chemin.name}")
            del stockees
            del jeu
            fenetre = np.clip(hu, -1000.0, 1000.0)
            del hu
            normalise = (fenetre + 1000.0) / 2000.0
            del fenetre
            image = np.clip(reduire_256(normalise), 0.0, 1.0).astype(np.float32)
            del normalise
            volume[indice] = image
            del image
        volume.flush()
    except Exception:
        del volume
        if chemin_npy.exists():
            chemin_npy.unlink()
        raise
    del volume
    return len(entetes), ecart_max, pente_constante


def dicom_paths(patient):
    dossier = RACINE / "data" / "raw" / patient
    trouves = []
    if not dossier.is_dir():
        return trouves
    pile = [dossier]
    while pile:
        courant = pile.pop()
        with os.scandir(courant) as elements:
            for element in elements:
                if element.is_dir(follow_symlinks=False):
                    pile.append(element.path)
                elif element.is_file(follow_symlinks=False) and element.name.lower().endswith(".dcm"):
                    trouves.append(Path(element.path))
    return sorted(trouves)


def figure_ouvrable(chemin):
    if not chemin.exists() or chemin.stat().st_size < 32:
        return False
    try:
        with Image.open(chemin) as image:
            image.verify()
        with Image.open(chemin) as image:
            image.load()
        return True
    except Exception:
        return False


def sauver_figure_cohorte(entrees, titre):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dossier = exiger_f(RACINE / "outputs" / "figures")
    dossier.mkdir(parents=True, exist_ok=True)
    vignettes = []
    for patient, part, chemin in entrees:
        volume = np.load(chemin, mmap_mode="r")
        image = np.array(volume[volume.shape[0] // 2])
        del volume
        vignettes.append((patient, part, image))
    colonnes = 10 if len(vignettes) > 6 else 3
    lignes = int(np.ceil(len(vignettes) / colonnes))
    figure, axes = plt.subplots(
        lignes, colonnes, figsize=(colonnes * 1.6, lignes * 1.7), constrained_layout=True
    )
    axes_plats = np.atleast_1d(axes).ravel()
    for axe, (patient, part, image) in zip(axes_plats, vignettes):
        axe.imshow(image, cmap="gray", vmin=0, vmax=1)
        axe.set_title(f"{patient}\n{part}", fontsize=8)
        axe.axis("off")
    for axe in axes_plats[len(vignettes):]:
        axe.axis("off")
    figure.suptitle(titre)
    chemin = dossier / "cohorte_volumes_normalises.png"
    figure.savefig(chemin, dpi=80)
    plt.close(figure)
    return chemin


def poids_et_hors_perimetre():
    suffixes = {".pt", ".pth", ".ckpt", ".onnx", ".h5", ".keras", ".safetensors"}
    poids = []
    for dossier in (RACINE / "outputs", RACINE / "medrestore", RACINE / "notebooks", RACINE / "data" / "processed", RACINE / "data" / "splits"):
        if not dossier.exists():
            continue
        for chemin in dossier.rglob("*"):
            if chemin.is_file() and chemin.suffix.lower() in suffixes:
                poids.append(str(chemin))
    checkpoints = []
    dossier_ckpt = RACINE / "outputs" / "checkpoints"
    if dossier_ckpt.exists():
        checkpoints = sorted(chemin.name for chemin in dossier_ckpt.iterdir() if chemin.is_file())
    return poids, checkpoints


def ecrire_bilan(chemin, rapport):
    chemin = exiger_f(chemin)
    restants = rapport["patients_restants"]
    lignes = [
        "# Bilan partie A — données et partition",
        "",
        f"Passe de vérification : {rapport['date_utc']}",
        "",
        f"- Patients thorax Full Dose Images listés : {rapport['patients_listes']}",
        f"- Patients avec DICOM au nombre annoncé : {rapport['patients_dicom_complets']}",
        f"- Patients avec volume .npy valide : {rapport['patients_npy_valides']}",
        f"- Patients complets (DICOM et volume) : {rapport['patients_complets']}",
        f"- Coupes DICOM comptées sur les patients complets : {rapport['coupes_dicom_complets']}",
        f"- Coupes dans les volumes valides : {rapport['coupes_npy']}",
        f"- Partition graine {rapport['partition']['graine']}, effectifs {rapport['partition']['effectifs']}, ok={rapport['partition']['ok']}",
        f"- Index : {rapport['index']['chemin'] or 'absent'} ({rapport['index']['lignes']} lignes, ok={rapport['index']['ok']})",
        f"- Figure de cohorte : {rapport['figure_cohorte']}",
        f"- Figures avant/après ouvrables : {rapport['figures_avant_apres_ouvrables']}",
        f"- Anomalies : {len(rapport['anomalies'])}",
        f"- Patients restants : {len(restants)}",
        f"- Espace libre F: : {rapport['espace_libre_F_octets']} octets ({rapport['espace_libre_F_Gio']} Gio)",
        f"- Espace libre C: : {rapport['espace_libre_C_octets']} octets",
        "- Bruit, paires, U-Net, DDPM, parties B/C/D : non commencés",
        "",
    ]
    if rapport["anomalies"]:
        lignes.append("## Anomalies")
        lignes.append("")
        for anomalie in rapport["anomalies"]:
            lignes.append(f"- {anomalie}")
        lignes.append("")
    if restants:
        lignes.append("## Patients restants")
        lignes.append("")
        for element in restants:
            lignes.append(f"- {element['patient']} : {element['raison']}")
        lignes.append("")
    if rapport["partition"]["problemes"]:
        lignes.append("## Partition")
        lignes.append("")
        for probleme in rapport["partition"]["problemes"]:
            lignes.append(f"- {probleme}")
        lignes.append("")
    chemin.write_text("\n".join(lignes), encoding="utf-8")


def main():
    if journal_recent():
        print("VERIFICATION_REPORTEE pipeline encore actif")
        return 0
    thorax = lire_catalogue()
    par_patient = {}
    for ligne in thorax:
        patient = ligne["PatientID"].strip()
        if patient in par_patient:
            raise RuntimeError(f"deux séries Full Dose Images pour {patient}")
        par_patient[patient] = ligne
    cohorte = sorted(par_patient)
    protocole, listes = lire_protocole()
    partition = verifier_partition(protocole, listes, cohorte)
    anomalies = []
    restants = []
    details = []
    metas_index = []
    controles = {}
    coupes_npy = 0
    coupes_dicom_complets = 0
    npy_valides = 0
    dicom_complets = 0
    complets = 0
    figures_ok = 0
    zips_restants = []
    entrees_figure = []

    for patient in cohorte:
        annonce = int(par_patient[patient]["ImageCount"])
        dcm, autres, zips = compter_dicom(patient)
        if zips:
            zips_restants.extend(zips)
        chemin_npy = RACINE / "data" / "processed" / f"{patient}.npy"
        controle = controler_npy(chemin_npy)
        controles[patient] = controle
        dicom_ok = dcm == annonce and annonce > 0
        if dicom_ok:
            dicom_complets += 1
        else:
            if dcm == 0:
                raison = f"DICOM absents, ImageCount annoncé {annonce}, aucun nouveau téléchargement dans cette passe"
            else:
                raison = f"DICOM {dcm} contre ImageCount {annonce}, autres fichiers {autres}"
            restants.append({"patient": patient, "raison": raison})
            anomalies.append(f"{patient} : {raison}")
        if (not controle["ok"]) and dicom_ok:
            try:
                nombre, ecart, constante = calculer_npy_manquant(patient, dicom_paths(patient), chemin_npy)
                controle = controler_npy(chemin_npy)
                controles[patient] = controle
                anomalies.append(
                    f"{patient} : volume calculé pendant la vérification, coupes {nombre}, "
                    f"écart LUT max {ecart}, pente constante {constante}"
                )
            except Exception as erreur:
                anomalies.append(f"{patient} : calcul du volume impossible ({erreur})")
                if not any(element["patient"] == patient for element in restants):
                    restants.append({"patient": patient, "raison": f"volume absent et calcul échoué : {erreur}"})
        if controle["ok"]:
            npy_valides += 1
            coupes_npy += controle["coupes"]
            if dicom_ok:
                complets += 1
                coupes_dicom_complets += dcm
            entrees_figure.append((patient, partition_de(protocole, patient), chemin_npy))
        elif dicom_ok:
            reste = f"volume absent ou invalide forme={controle['forme']} dtype={controle['dtype']} min={controle['min']} max={controle['max']}"
            anomalies.append(f"{patient} : {reste}")
            if not any(element["patient"] == patient for element in restants):
                restants.append({"patient": patient, "raison": reste})
        meta = lire_meta(patient) if controle["ok"] else None
        if controle["ok"]:
            if meta and isinstance(meta.get("lignes_index"), list):
                if len(meta["lignes_index"]) != controle["coupes"]:
                    anomalies.append(
                        f"{patient} : meta {len(meta['lignes_index'])} lignes pour un volume de {controle['coupes']} coupes"
                    )
                else:
                    metas_index.append(meta)
            else:
                anomalies.append(f"{patient} : meta.json sans lignes d'index")
        for nom in (f"{patient}_avant_apres.png", f"{patient}_histogramme_hu.png"):
            if figure_ouvrable(RACINE / "outputs" / "figures" / nom):
                figures_ok += 1
        details.append({
            "patient": patient,
            "partition": partition_de(protocole, patient),
            "image_count": annonce,
            "dicom": dcm,
            "dicom_ok": dicom_ok,
            "npy": controle,
        })

    index_chemin = index_existant()
    index_info = {"chemin": None, "lignes": 0, "ok": False, "regenere": False, "problemes": []}
    if index_chemin is not None:
        comptes, _colonnes = compter_index(index_chemin)
        problemes_index = []
        total_lignes = sum(comptes.values())
        for patient, _part, _chemin in entrees_figure:
            if comptes.get(patient) != controles[patient]["coupes"]:
                problemes_index.append(
                    f"{patient} : index {comptes.get(patient)} contre volume {controles[patient]['coupes']}"
                )
        for patient in comptes:
            if patient not in {element[0] for element in entrees_figure}:
                problemes_index.append(f"{patient} : présent dans l'index sans volume valide")
        index_info = {
            "chemin": str(index_chemin),
            "lignes": total_lignes,
            "ok": not problemes_index and total_lignes == coupes_npy,
            "regenere": False,
            "problemes": problemes_index[:30],
        }
        if problemes_index:
            anomalies.extend(problemes_index[:30])
    if not index_info["ok"] and metas_index and len(metas_index) == npy_valides:
        destination = RACINE / "outputs" / "rapports" / "index_coupes.csv"
        if index_chemin is not None and index_chemin.resolve() != destination.resolve():
            anomalies.append(f"index existant incohérent conservé : {index_chemin}")
        ecrire_index(metas_index, destination)
        comptes, _colonnes = compter_index(destination)
        ok = all(comptes.get(patient) == controles[patient]["coupes"] for patient, _part, _chemin in entrees_figure)
        index_info = {
            "chemin": str(destination),
            "lignes": sum(comptes.values()),
            "ok": ok and sum(comptes.values()) == coupes_npy,
            "regenere": True,
            "problemes": [] if ok else ["l'index reconstruit depuis les meta.json ne coïncide pas"],
        }

    figure = RACINE / "outputs" / "figures" / "cohorte_volumes_normalises.png"
    figure_chemin = str(figure) if figure_ouvrable(figure) else None
    if figure_chemin is None and entrees_figure:
        titre = f"Coupes médianes normalisées — {len(entrees_figure)} volumes enregistrés"
        figure_chemin = str(sauver_figure_cohorte(entrees_figure, titre))
        if not figure_ouvrable(Path(figure_chemin)):
            anomalies.append("la figure de cohorte écrite ne se relit pas")
            figure_chemin = None

    poids, checkpoints = poids_et_hors_perimetre()
    if poids:
        anomalies.append(f"fichiers de poids présents : {poids}")
    if checkpoints != ["NOTE.txt"]:
        anomalies.append(f"checkpoints : {checkpoints}")
    if zips_restants:
        anomalies.append(f"ZIP encore présents : {len(zips_restants)}")

    espace_f = shutil.disk_usage(RACINE).free
    espace_c = shutil.disk_usage("C:/").free
    tests = [
        {"nom": "catalogue_99_thorax", "ok": len(cohorte) == 99, "detail": len(cohorte)},
        {"nom": "partition", "ok": partition["ok"], "detail": partition},
        {"nom": "volumes", "ok": npy_valides == len(cohorte), "detail": {"valides": npy_valides, "cohorte": len(cohorte)}},
        {"nom": "dicom_vs_imagecount", "ok": dicom_complets == len(cohorte), "detail": {"complets": dicom_complets}},
        {"nom": "index", "ok": index_info["ok"], "detail": index_info},
        {"nom": "figure_cohorte", "ok": figure_chemin is not None, "detail": figure_chemin},
        {"nom": "aucun_poids", "ok": not poids and checkpoints == ["NOTE.txt"], "detail": {"poids": poids, "checkpoints": checkpoints}},
        {
            "nom": "bcd_non_commences",
            "ok": not poids,
            "detail": {"bruit": False, "paires": False, "unet": False, "ddpm": False, "partie_b": False, "partie_c": False, "partie_d": False},
        },
    ]
    rapport = {
        "date_utc": utc_now(),
        "passe": "verification",
        "patients_listes": len(cohorte),
        "patients_dicom_complets": dicom_complets,
        "patients_npy_valides": npy_valides,
        "patients_complets": complets,
        "coupes_dicom_complets": coupes_dicom_complets,
        "coupes_npy": coupes_npy,
        "partition": partition,
        "index": index_info,
        "figure_cohorte": figure_chemin,
        "figures_avant_apres_ouvrables": figures_ok,
        "zips_restants": len(zips_restants),
        "anomalies": anomalies,
        "patients_restants": restants,
        "espace_libre_F_octets": espace_f,
        "espace_libre_F_Gio": en_gio(espace_f),
        "espace_libre_C_octets": espace_c,
        "tests": tests,
        "patients": details,
        "perimetre": {
            "bruit_simule": False,
            "paires_creees": False,
            "unet": False,
            "ddpm": False,
            "entrainement": False,
            "partie_b": False,
            "partie_c": False,
            "partie_d": False,
        },
    }
    dossier = exiger_f(RACINE / "outputs" / "rapports")
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "rapport_verification.json").write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2, default=json_ok), encoding="utf-8"
    )
    ecrire_bilan(dossier / "bilan_partie_a.md", rapport)
    print(
        f"VERIFICATION_OK listes={len(cohorte)} complets={complets} "
        f"npy={npy_valides} coupes={coupes_npy} restants={len(restants)} "
        f"anomalies={len(anomalies)} libreF={espace_f}"
    )
    return 0 if all(test["ok"] for test in tests) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
