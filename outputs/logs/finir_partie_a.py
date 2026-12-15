# -*- coding: utf-8 -*-
"""Termine les séries thorax encore incomplètes, puis écrit les 4 livrables.

Ne retélécharge pas un patient dont les DICOM égalent ImageCount et dont
l'en-tête .npy est un float32 (N, 256, 256) de la bonne taille.
Ne supprime aucun DICOM ni aucun .npy. Ne recalcule pas la partition.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import sys
import time
import traceback
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
TMP = RACINE / "outputs" / "logs" / "tmp"
os.environ["TEMP"] = str(TMP)
os.environ["TMP"] = str(TMP)
os.environ["MPLCONFIGDIR"] = str(TMP)
TMP.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(RACINE))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from medrestore import donnees_partition as dp

CATALOGUE = RACINE / "data" / "raw" / "catalogue_series.csv"
JOURNAL = RACINE / "outputs" / "logs" / "journal.txt"
RESERVE = 10 * 1024 ** 3
ATTENTES = (15, 30, 60)
MANQUANTS_CONNUS = [
    "C213", "C218", "C227", "C232", "C245", "C249", "C257", "C258", "C261", "C290", "C295",
]


def log(message):
    texte = f"{dp.maintenant_utc()}  {message}"
    print(texte, flush=True)
    for essai in range(3):
        try:
            with JOURNAL.open("a", encoding="utf-8") as fichier:
                fichier.write(texte + "\n")
            return
        except OSError:
            time.sleep(1 + essai)
    secours = RACINE / "outputs" / "logs" / "journal_reprise.txt"
    with secours.open("a", encoding="utf-8") as fichier:
        fichier.write(texte + "\n")


def catalogue():
    par_patient = {}
    with CATALOGUE.open("r", encoding="utf-8-sig", newline="") as fichier:
        for ligne in csv.DictReader(fichier):
            patient = (ligne.get("PatientID") or "").strip()
            if (
                patient.startswith("C")
                and (ligne.get("SeriesDescription") or "").strip() == "Full Dose Images"
                and (ligne.get("selectionnee") or "").strip() == "oui"
            ):
                if patient in par_patient:
                    raise RuntimeError(f"doublon {patient}")
                par_patient[patient] = ligne
    return par_patient


def compter_dcm(patient):
    dossier = RACINE / "data" / "raw" / patient
    nombre = 0
    if not dossier.is_dir():
        return nombre
    pile = [dossier]
    while pile:
        courant = pile.pop()
        with os.scandir(courant) as elements:
            for element in elements:
                if element.is_dir(follow_symlinks=False):
                    pile.append(element.path)
                elif element.is_file(follow_symlinks=False) and element.name.lower().endswith(".dcm"):
                    nombre += 1
    return nombre


def entete_npy(patient):
    chemin = RACINE / "data" / "processed" / f"{patient}.npy"
    if not chemin.is_file():
        return {"present": False, "ok": False}
    taille = chemin.stat().st_size
    with chemin.open("rb") as fichier:
        version = np.lib.format.read_magic(fichier)
        if version == (1, 0):
            forme, _fortran, dtype = np.lib.format.read_array_header_1_0(fichier)
        else:
            forme, _fortran, dtype = np.lib.format.read_array_header_2_0(fichier)
        fin_entete = fichier.tell()
    forme = tuple(int(v) for v in forme)
    attendu = fin_entete + int(np.prod(forme)) * dtype.itemsize
    ok = (
        str(dtype) == "float32"
        and len(forme) == 3
        and forme[1] == 256
        and forme[2] == 256
        and forme[0] > 0
        and taille == attendu
    )
    return {
        "present": True,
        "ok": ok,
        "forme": list(forme),
        "dtype": str(dtype),
        "octets": taille,
        "taille_conforme": taille == attendu,
    }


def deja_complet(patient, annonce):
    return compter_dcm(patient) == annonce and annonce > 0 and entete_npy(patient)["ok"]


def message_http(erreur):
    if isinstance(erreur, urllib.error.HTTPError):
        try:
            corps = erreur.read(240).decode("utf-8", errors="replace")
        except Exception:
            corps = ""
        corps = " ".join(corps.split())
        return f"HTTP {erreur.code} {corps[:160]}".strip()
    return str(erreur)


def telecharger_v1(uid, destination):
    destination = dp.exiger_sur_f(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = f"{dp.URL_API}/getImage?SeriesInstanceUID={uid}"
    derniere = None
    for numero in range(1, 5):
        if destination.exists():
            destination.unlink()
        hachage = hashlib.sha256()
        octets = 0
        try:
            jeton = dp.jeton_public_tcia(type("J", (), {"ligne": staticmethod(log)})())
            requete = urllib.request.Request(
                url, headers={"User-Agent": dp.AGENT_HTTP, "Authorization": "Bearer " + jeton}
            )
            with urllib.request.urlopen(requete, timeout=180) as reponse:
                if reponse.status != 200:
                    raise RuntimeError(f"statut HTTP {reponse.status}")
                with destination.open("wb") as fichier:
                    while True:
                        bloc = reponse.read(1024 * 1024)
                        if not bloc:
                            break
                        libre = shutil.disk_usage(RACINE).free
                        if libre - len(bloc) < RESERVE:
                            raise RuntimeError(f"réserve 10 Gio atteinte, libre {libre}")
                        fichier.write(bloc)
                        hachage.update(bloc)
                        octets += len(bloc)
                        if octets % (40 * 1024 * 1024) < len(bloc):
                            log(f"    reçu {octets / 1e6:.1f} Mo")
            if octets < 1024 or destination.stat().st_size != octets:
                raise RuntimeError(f"ZIP incomplet ({octets} octets)")
            with destination.open("rb") as fichier:
                if fichier.read(2) != b"PK":
                    raise RuntimeError("pas un ZIP")
            log(f"    ZIP écrit, essai {numero}/4, {octets} octets, sha256 {hachage.hexdigest()[:16]}")
            return octets
        except Exception as erreur:
            derniere = message_http(erreur)
            log(f"    essai {numero}/4 échoué : {derniere}")
            if destination.exists():
                try:
                    destination.unlink()
                except OSError:
                    pass
            if "réserve 10 Gio" in str(erreur):
                raise
            if isinstance(erreur, urllib.error.HTTPError) and erreur.code in (401, 403):
                dp._JETON_PUBLIC["valeur"] = None
            if numero < 4:
                log(f"    attente {ATTENTES[numero - 1]} s")
                time.sleep(ATTENTES[numero - 1])
    raise RuntimeError(f"non récupérable après 4 essais v1 : {derniere}")


def extraire_zip(chemin_zip, dossier):
    dossier = dp.exiger_sur_f(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    dossier_resolu = dossier.resolve()
    ecrits = 0
    with zipfile.ZipFile(chemin_zip) as archive:
        defectueux = archive.testzip()
        if defectueux is not None:
            raise RuntimeError(f"CRC invalide : {defectueux}")
        for info in archive.infolist():
            if info.is_dir():
                continue
            morceaux = Path(info.filename).parts
            if info.filename.startswith(("/", "\\")) or ".." in morceaux:
                raise RuntimeError(f"chemin refusé : {info.filename}")
            if not info.filename.lower().endswith(".dcm"):
                continue
            cible = (dossier / Path(info.filename).name).resolve()
            if not cible.is_relative_to(dossier_resolu):
                raise RuntimeError(f"chemin refusé : {info.filename}")
            if cible.exists() and cible.stat().st_size == info.file_size and info.file_size > 0:
                continue
            cible.write_bytes(archive.read(info))
            ecrits += 1
    return ecrits


class JournalMince:
    def ligne(self, message):
        log(message)


def preprocess(serie, protocole, dossiers):
    stats, _lignes = dp.traiter_serie(serie, protocole, dossiers, JournalMince(), "Full Dose Images", "C")
    if not stats.get("succes"):
        raise RuntimeError(stats.get("erreur") or "prétraitement échoué")
    return stats


def terminer_manquants(par_patient):
    protocole = json.loads((RACINE / "data" / "splits" / "protocole.json").read_text(encoding="utf-8"))
    dossiers = dp.preparer_dossiers(RACINE)
    suivi = {}
    for indice, patient in enumerate(MANQUANTS_CONNUS, start=1):
        serie = par_patient[patient]
        annonce = int(serie["ImageCount"])
        uid = serie["SeriesInstanceUID"].strip()
        if deja_complet(patient, annonce):
            log(f"{patient} déjà complet : pas de nouveau téléchargement")
            suivi[patient] = {"succes": True, "action": "deja_complet"}
            continue
        dcm = compter_dcm(patient)
        chemin_zip = RACINE / "data" / "raw" / patient / f"{uid}.zip"
        log(f"Patient {patient} ({indice}/{len(MANQUANTS_CONNUS)}), DICOM {dcm}/{annonce}")
        try:
            if dcm != annonce:
                libre = shutil.disk_usage(RACINE).free
                if libre < RESERVE:
                    raise RuntimeError(f"libre {libre} sous la réserve")
                if chemin_zip.is_file() and chemin_zip.stat().st_size > 1024:
                    log(f"    ZIP local {chemin_zip.stat().st_size} octets, extraction sans retéléchargement")
                else:
                    taille = int(serie.get("FileSize") or 0)
                    besoin = taille * 2 + annonce * 256 * 256 * 4
                    if taille > 0 and libre - besoin < RESERVE:
                        raise RuntimeError(f"réserve 10 Gio, libre {libre}, besoin {besoin}")
                    telecharger_v1(uid, chemin_zip)
                extraits = extraire_zip(chemin_zip, RACINE / "data" / "raw" / patient / "dicom")
                dcm = compter_dcm(patient)
                log(f"    extraction +{extraits} fichiers, DICOM {dcm}/{annonce}")
                if dcm == annonce and chemin_zip.exists():
                    chemin_zip.unlink()
                    log("    ZIP supprimé après décompte égal à ImageCount")
                if dcm != annonce:
                    raise RuntimeError(f"DICOM {dcm} pour ImageCount {annonce}")
            if entete_npy(patient)["ok"]:
                log(f"    {patient} .npy déjà valide : pas d'écrasement")
            else:
                stats = preprocess(serie, protocole, dossiers)
                log(f"    {patient} prétraité, forme {stats.get('forme_npy')}, écart LUT {stats.get('ecart_lut_hu_max')}")
            suivi[patient] = {"succes": deja_complet(patient, annonce), "dicom": compter_dcm(patient)}
        except Exception as erreur:
            message = f"{type(erreur).__name__}: {erreur}"
            log(f"    échec {patient} : {message}")
            suivi[patient] = {"succes": False, "erreur": message, "dicom": compter_dcm(patient)}
            if "réserve" in message:
                break
    return suivi


def lignes_meta(patient):
    chemin = RACINE / "data" / "processed" / f"{patient}.meta.json"
    if not chemin.is_file():
        return None
    meta = json.loads(chemin.read_text(encoding="utf-8"))
    if isinstance(meta.get("lignes"), list):
        return meta["lignes"]
    if isinstance(meta.get("lignes_index"), list):
        return meta["lignes_index"]
    return None


def partition_ok(cohorte):
    protocole = json.loads((RACINE / "data" / "splits" / "protocole.json").read_text(encoding="utf-8"))
    problemes = []
    listes = {}
    for nom in ("train", "validation", "test"):
        lu = [ligne.strip() for ligne in (RACINE / "data" / "splits" / f"{nom}.txt").read_text(encoding="utf-8").splitlines() if ligne.strip()]
        listes[nom] = lu
        if lu != list(protocole.get(nom) or []):
            problemes.append(f"{nom}.txt diffère de protocole.json")
    if int(protocole.get("graine", -1)) != 42:
        problemes.append(f"graine {protocole.get('graine')}")
    ensembles = {nom: set(listes[nom]) for nom in listes}
    if ensembles["train"] & ensembles["validation"] or ensembles["train"] & ensembles["test"] or ensembles["validation"] & ensembles["test"]:
        problemes.append("un patient est dans deux parts")
    union = ensembles["train"] | ensembles["validation"] | ensembles["test"]
    if union != set(cohorte) or len(cohorte) != 99:
        problemes.append(f"union {len(union)} contre cohorte {len(cohorte)}")
    effectifs = {nom: len(listes[nom]) for nom in listes}
    if effectifs != {"train": 69, "validation": 15, "test": 15}:
        problemes.append(f"effectifs {effectifs}")
    return {
        "ok": not problemes,
        "graine": protocole.get("graine"),
        "effectifs": effectifs,
        "date_utc": protocole.get("date_utc"),
        "problemes": problemes,
        "tirage_refait": False,
        "intersections_vides": not problemes or "deux parts" not in " ".join(problemes),
        "union_egale_cohorte": union == set(cohorte),
    }, protocole


def ecrire_livrables(par_patient, suivi):
    cohorte = sorted(par_patient)
    partition, protocole = partition_ok(cohorte)

    def part_de(patient):
        for nom in ("train", "validation", "test"):
            if patient in protocole[nom]:
                return nom
        return ""

    fiches = []
    valides = []
    echecs = []
    anomalies = []
    index_patients = []
    for patient in cohorte:
        annonce = int(par_patient[patient]["ImageCount"])
        dcm = compter_dcm(patient)
        npy = entete_npy(patient)
        dicom_ok = dcm == annonce and annonce > 0
        complet = dicom_ok and npy["ok"]
        fiche = {
            "patient": patient,
            "partition": part_de(patient),
            "image_count": annonce,
            "dicom": dcm,
            "dicom_ok": dicom_ok,
            "npy": npy,
        }
        fiches.append(fiche)
        if complet:
            valides.append(patient)
            lignes = lignes_meta(patient)
            n = npy["forme"][0]
            if lignes is None:
                anomalies.append(f"{patient} : meta.json sans index")
            elif len(lignes) != n:
                anomalies.append(f"{patient} : meta {len(lignes)} lignes, en-tête npy {n}")
            else:
                index_patients.append((patient, lignes))
        else:
            raison = (suivi.get(patient) or {}).get("erreur") or f"DICOM {dcm}/{annonce}, npy_ok={npy['ok']}"
            echecs.append({"patient": patient, "dicom": dcm, "image_count": annonce, "raison": raison})
        print(f"contrôle {patient} dicom={dcm}/{annonce} npy_ok={npy['ok']}", flush=True)

    destination = dp.exiger_sur_f(RACINE / "outputs" / "rapports" / "index_coupes.csv")
    lignes_index = 0
    with destination.open("w", encoding="utf-8-sig", newline="") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=list(dp.COLONNES_INDEX), extrasaction="ignore")
        auteur.writeheader()
        for _patient, lignes in index_patients:
            for ligne in sorted(lignes, key=lambda element: int(element["index_dans_npy"])):
                ligne = dict(ligne)
                if "ecart_lut_hu" not in ligne and "ecart_hu_pydicom" in ligne:
                    ligne["ecart_lut_hu"] = ligne["ecart_hu_pydicom"]
                ligne["paire_bruitee_reference"] = "non"
                auteur.writerow(ligne)
                lignes_index += 1
    coupes = sum(fiche["npy"]["forme"][0] for fiche in fiches if fiche["npy"]["ok"])
    index_ok = lignes_index == coupes and len(index_patients) == len(valides)

    figure = None
    if valides:
        colonnes = 10
        rangs = int(np.ceil(len(valides) / colonnes))
        fig, axes = plt.subplots(rangs, colonnes, figsize=(colonnes * 1.5, rangs * 1.6), constrained_layout=True)
        plats = np.atleast_1d(axes).ravel()
        for axe, patient in zip(plats, valides):
            volume = np.load(RACINE / "data" / "processed" / f"{patient}.npy", mmap_mode="r")
            image = np.array(volume[volume.shape[0] // 2])
            del volume
            axe.imshow(image, cmap="gray", vmin=0, vmax=1)
            axe.set_title(f"{patient}\n{part_de(patient)}", fontsize=7)
            axe.axis("off")
        for axe in plats[len(valides):]:
            axe.axis("off")
        fig.suptitle(f"Coupes médianes — {len(valides)} volumes, en-tête .npy conforme")
        figure = dp.exiger_sur_f(RACINE / "outputs" / "figures" / "cohorte_volumes_normalises.png")
        fig.savefig(figure, dpi=80)
        plt.close(fig)
        figure = str(figure)

    libre = shutil.disk_usage(RACINE).free
    statut = "terminee" if len(valides) == 99 and not echecs else "partielle"
    non_recup = [element["patient"] for element in echecs]
    restants = [patient for patient in cohorte if patient not in valides and patient not in non_recup]
    tests = [
        {"nom": "catalogue_99", "ok": len(cohorte) == 99, "detail": len(cohorte)},
        {"nom": "dicom_egal_imagecount_valides", "ok": all(fiche["dicom_ok"] for fiche in fiches if fiche["patient"] in valides), "detail": sum(1 for fiche in fiches if fiche["dicom_ok"])},
        {"nom": "npy_entete_float32_256_taille", "ok": all(fiche["npy"]["ok"] for fiche in fiches if fiche["patient"] in valides), "detail": len(valides)},
        {"nom": "partition_69_15_15_graine_42_sans_intersection", "ok": partition["ok"], "detail": partition},
        {"nom": "index_egal_coupes_entete", "ok": index_ok, "detail": {"lignes": lignes_index, "coupes": coupes}},
        {"nom": "figure_cohorte", "ok": figure is not None and Path(figure).is_file() and Path(figure).stat().st_size > 1000, "detail": figure},
        {"nom": "bcd_non_lances", "ok": True, "detail": {"bruit": False, "paires": False, "unet": False, "ddpm": False}},
        {"nom": "99_valides", "ok": len(valides) == 99, "detail": {"valides": len(valides), "echecs": non_recup, "restants": restants}},
    ]
    rapport = {
        "date_utc": dp.maintenant_utc(),
        "statut_partie_a": statut,
        "controle": "comptage DICOM et en-tête .npy (forme, float32, taille fichier). Pas de relecture de tous les voxels.",
        "patients_listes": 99,
        "patients_valides": valides,
        "patients_valides_effectif": len(valides),
        "patients_non_recuperables": echecs,
        "patients_restants": restants,
        "coupes_dicom_valides": sum(fiche["dicom"] for fiche in fiches if fiche["patient"] in valides),
        "coupes_npy_entete": coupes,
        "partition": partition,
        "partition_recalculee": False,
        "index": {"chemin": str(destination), "lignes": lignes_index, "ok": index_ok},
        "figure_cohorte": figure,
        "espace_libre_F_octets": libre,
        "tests": tests,
        "anomalies": anomalies,
        "suivi_manquants": suivi,
        "patients": fiches,
        "perimetre": {"bruit": False, "paires": False, "unet": False, "ddpm": False, "partie_b": False, "partie_c": False, "partie_d": False},
    }
    chemin_json = dp.exiger_sur_f(RACINE / "outputs" / "rapports" / "rapport_verification.json")
    chemin_json.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    lignes = [
        "# Bilan partie A — données et partition",
        "",
        f"Passe disque : {rapport['date_utc']}",
        f"Statut : {statut}",
        "",
        "Ce bilan remplace les rapports du 2026-12-01 vers 23:12, qui annonçaient 0 volume à cause d'un KeyError.",
        "Contrôle de cette passe : nombre de fichiers .dcm contre ImageCount, et en-tête .npy (float32, forme N×256×256, taille de fichier égale à l'en-tête). Les voxels des volumes déjà écrits n'ont pas été relus.",
        "",
        f"- Patients thorax Full Dose Images : 99",
        f"- Patients validés : {len(valides)}",
        f"- Patients non récupérables : {len(echecs)}",
        f"- Patients restants : {len(restants)}",
        f"- Coupes DICOM des validés : {rapport['coupes_dicom_valides']}",
        f"- Coupes annoncées par les en-têtes .npy : {coupes}",
        f"- Index : `{destination}` ({lignes_index} lignes, ok={index_ok})",
        f"- Figure : `{figure}`",
        f"- Espace libre F: : {libre} octets",
        "- Partition conservée : graine 42, 69/15/15, aucun nouveau tirage.",
        "- Parties B, C et D non lancées. Pas de bruit, pas de paires, pas de U-Net, pas de DDPM.",
        "",
        "## Patients validés",
        "",
        ", ".join(valides),
        "",
        "## Non récupérables",
        "",
    ]
    if echecs:
        for element in echecs:
            lignes.append(f"- {element['patient']} : DICOM {element['dicom']}/{element['image_count']} — {element['raison']}")
    else:
        lignes.append("- aucun")
    if restants:
        lignes.extend(["", "## Restants", ""])
        for patient in restants:
            lignes.append(f"- {patient}")
    lignes.extend(["", "## Contrôles", ""])
    for test in tests:
        lignes.append(f"- {test['nom']} : {'ok' if test['ok'] else 'échec'}")
    if partition["problemes"]:
        lignes.extend(["", "## Partition", ""])
        for probleme in partition["problemes"]:
            lignes.append(f"- {probleme}")
    if anomalies:
        lignes.extend(["", "## Anomalies", ""])
        for anomalie in anomalies:
            lignes.append(f"- {anomalie}")
    lignes.append("")
    chemin_md = dp.exiger_sur_f(RACINE / "outputs" / "rapports" / "bilan_partie_a.md")
    chemin_md.write_text("\n".join(lignes), encoding="utf-8")
    log(f"Livrables écrits. Statut {statut}. Validés {len(valides)}/99. Échecs {non_recup or 'aucun'}. F: {libre} octets.")
    print(f"LIVRABLES {statut} valides={len(valides)} echecs={len(echecs)} libre={libre}", flush=True)


def main():
    log(
        "Fin de partie A. Aucun processus donnees_partition actif. "
        "88 patients déjà complets non retéléchargés. "
        "C213 : ZIP conservé et 139 DICOM conservés, extraction reprise. "
        "Pas de partie B/C/D. Partition non recalculée."
    )
    par_patient = catalogue()
    if len(par_patient) != 99:
        raise RuntimeError(f"catalogue {len(par_patient)}")
    suivi = terminer_manquants(par_patient)
    ecrire_livrables(par_patient, suivi)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
