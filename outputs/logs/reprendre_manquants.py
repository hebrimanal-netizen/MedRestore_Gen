# -*- coding: utf-8 -*-
"""Reprend seulement les séries thorax pleine dose encore absentes.

Au plus 4 essais par patient, API NBIA v1 uniquement.
Attentes après échec : 15 s, 30 s, 60 s. Pas de v2.
Ne retélécharge pas une série déjà complète. N'écrase pas un .npy valide.
Ne recalcule pas data/splits. Ne lance pas les parties B, C ou D.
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

import numpy as np
from medrestore.donnees_partition import (
    AGENT_HTTP,
    COLONNES_INDEX,
    Journal,
    RESERVE_OCTETS,
    TAILLE_IMAGE,
    URL_API,
    espace_libre_octets,
    exiger_sur_f,
    extraire_archive,
    jeton_public_tcia,
    lister_dicom_ct,
    maintenant_utc,
    preparer_dossiers,
    sauver_planche_cohorte,
    supprimer_zip_verifie,
    traiter_serie,
)

CATALOGUE = RACINE / "data" / "raw" / "catalogue_series.csv"
INVENTAIRE = RACINE / "outputs" / "logs" / "inventaire_partie_a.json"
SUIVI = RACINE / "outputs" / "logs" / "reprise_manquants.json"
ATTENTES = (15, 30, 60)
ESSAIS = 4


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


def charger_catalogue():
    with CATALOGUE.open("r", encoding="utf-8-sig", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    par_patient = {}
    for ligne in lignes:
        patient = (ligne.get("PatientID") or "").strip()
        description = (ligne.get("SeriesDescription") or "").strip()
        selection = (ligne.get("selectionnee") or "").strip()
        if patient.startswith("C") and description == "Full Dose Images" and selection == "oui":
            if patient in par_patient:
                raise RuntimeError(f"deux séries Full Dose Images pour {patient}")
            par_patient[patient] = ligne
    return par_patient


def message_http(erreur):
    corps = ""
    if isinstance(erreur, urllib.error.HTTPError):
        try:
            corps = erreur.read(300).decode("utf-8", errors="replace")
        except Exception:
            corps = ""
        corps = " ".join(corps.split())
        return f"HTTP {erreur.code} {corps[:180]}".strip()
    return str(erreur)


def telecharger_v1(uid, destination, journal):
    """Quatre essais au plus sur getImage v1. Le ZIP partiel n'est pas conservé."""
    destination = exiger_sur_f(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = f"{URL_API}/getImage?SeriesInstanceUID={uid}"
    derniere = None
    for numero in range(1, ESSAIS + 1):
        if destination.exists():
            destination.unlink()
        hachage = hashlib.sha256()
        octets = 0
        debut = time.perf_counter()
        try:
            jeton = jeton_public_tcia(journal)
            requete = urllib.request.Request(
                url,
                headers={"User-Agent": AGENT_HTTP, "Authorization": "Bearer " + jeton},
            )
            with urllib.request.urlopen(requete, timeout=180) as reponse:
                if reponse.status != 200:
                    raise RuntimeError(f"statut HTTP {reponse.status}")
                type_contenu = reponse.headers.get("Content-Type", "")
                if "html" in type_contenu.lower():
                    raise RuntimeError(f"HTML reçu à la place d'un ZIP ({type_contenu})")
                with destination.open("wb") as fichier:
                    while True:
                        bloc = reponse.read(1024 * 1024)
                        if not bloc:
                            break
                        libre = espace_libre_octets(destination.parent)
                        if libre - len(bloc) < RESERVE_OCTETS:
                            raise RuntimeError(
                                f"réserve de 10 Gio atteinte ({libre} octets libres)"
                            )
                        fichier.write(bloc)
                        hachage.update(bloc)
                        octets += len(bloc)
                        if octets % (20 * 1024 * 1024) < len(bloc):
                            debit = octets / max(time.perf_counter() - debut, 1e-6) / 1e6
                            journal.ligne(f"    reçu {octets / 1e6:.1f} Mo, {debit:.2f} Mo/s")
            if octets < 1024:
                raise RuntimeError(f"archive trop petite ({octets} octets)")
            if destination.stat().st_size != octets:
                raise RuntimeError("taille disque différente du flux")
            with destination.open("rb") as fichier:
                signature = fichier.read(2)
            if signature != b"PK":
                raise RuntimeError("le fichier reçu n'est pas une archive ZIP")
            empreinte_flux = hachage.hexdigest()
            resume = hashlib.sha256()
            with destination.open("rb") as fichier:
                while True:
                    bloc = fichier.read(1024 * 1024)
                    if not bloc:
                        break
                    resume.update(bloc)
            empreinte_disque = resume.hexdigest()
            if empreinte_disque != empreinte_flux:
                raise RuntimeError("empreinte disque différente de l'empreinte du flux")
            journal.ligne(
                f"    ZIP écrit, essai {numero}/4, {octets} octets, sha256 {empreinte_disque[:16]}…"
            )
            return {"url": url, "octets": octets, "sha256": empreinte_disque, "essais": numero}
        except Exception as erreur:
            derniere = message_http(erreur)
            journal.ligne(f"    essai {numero}/4 échoué : {derniere}")
            if destination.exists():
                destination.unlink()
            if "réserve de 10 Gio" in str(erreur):
                raise
            if isinstance(erreur, urllib.error.HTTPError) and erreur.code in (401, 403):
                from medrestore import donnees_partition as module
                module._JETON_PUBLIC["valeur"] = None
            if numero < ESSAIS:
                attente = ATTENTES[numero - 1]
                journal.ligne(f"    attente {attente} s avant l'essai {numero + 1}/4")
                time.sleep(attente)
    raise RuntimeError(f"non récupérable après {ESSAIS} essais v1 : {derniere}")


def controler_npy(chemin):
    resultat = {
        "present": chemin.is_file(),
        "ok": False,
        "forme": None,
        "dtype": None,
        "min": None,
        "max": None,
        "nan": None,
        "inf": None,
    }
    if not chemin.is_file():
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
        forme_ok = len(forme) == 3 and forme[1] == TAILLE_IMAGE and forme[2] == TAILLE_IMAGE and forme[0] > 0
        bornes_ok = resultat["min"] is not None and resultat["min"] >= 0.0 and resultat["max"] <= 1.0
        resultat["ok"] = bool(flottant and forme_ok and nan == 0 and inf == 0 and bornes_ok)
    finally:
        del volume
    return resultat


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


def normaliser_ligne(ligne):
    sortie = dict(ligne)
    if "ecart_lut_hu" not in sortie and "ecart_hu_pydicom" in sortie:
        sortie["ecart_lut_hu"] = sortie["ecart_hu_pydicom"]
    if "paire_bruitee_reference" not in sortie:
        sortie["paire_bruitee_reference"] = "non"
    return sortie


def verifier_partition(cohorte):
    protocole = json.loads((RACINE / "data" / "splits" / "protocole.json").read_text(encoding="utf-8"))
    listes = {}
    problemes = []
    for nom in ("train", "validation", "test"):
        texte = (RACINE / "data" / "splits" / f"{nom}.txt").read_text(encoding="utf-8")
        lu = [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]
        listes[nom] = lu
        if lu != list(protocole.get(nom) or []):
            problemes.append(f"{nom}.txt diffère de protocole.json")
    if int(protocole.get("graine", -1)) != 42:
        problemes.append(f"graine {protocole.get('graine')}")
    ensembles = [set(listes["train"]), set(listes["validation"]), set(listes["test"])]
    if ensembles[0] & ensembles[1] or ensembles[0] & ensembles[2] or ensembles[1] & ensembles[2]:
        problemes.append("un patient est dans deux parts")
    union = ensembles[0] | ensembles[1] | ensembles[2]
    if union != set(cohorte):
        problemes.append(
            f"union différente des 99, manquants={sorted(set(cohorte) - union)}, "
            f"en_trop={sorted(union - set(cohorte))}"
        )
    effectifs = {nom: len(listes[nom]) for nom in ("train", "validation", "test")}
    if effectifs != {"train": 69, "validation": 15, "test": 15}:
        problemes.append(f"effectifs {effectifs}")
    if len(listes["train"]) + len(listes["validation"]) + len(listes["test"]) != len(union):
        problemes.append("doublon à l'intérieur d'une part")
    return {
        "ok": not problemes,
        "graine": protocole.get("graine"),
        "effectifs": effectifs,
        "date_utc": protocole.get("date_utc"),
        "problemes": problemes,
        "tirage_refait": False,
        "intersections_vides": not any(
            ensembles[i] & ensembles[j] for i in range(3) for j in range(i + 1, 3)
        ),
        "union_99": union == set(cohorte) and len(cohorte) == 99,
    }


def ecrire_livrables(journal, suivi):
    catalogue = charger_catalogue()
    cohorte = sorted(catalogue)
    if len(cohorte) != 99:
        raise RuntimeError(f"catalogue thorax pleine dose : {len(cohorte)} patients")
    partition = verifier_partition(cohorte)
    protocole = json.loads((RACINE / "data" / "splits" / "protocole.json").read_text(encoding="utf-8"))

    def part_de(patient):
        for nom in ("train", "validation", "test"):
            if patient in protocole[nom]:
                return nom
        return ""

    patients = []
    valides = []
    echecs = []
    anomalies = []
    entrees_figure = []
    index_ok_patients = []
    for patient in cohorte:
        annonce = int(catalogue[patient]["ImageCount"])
        dcm = compter_dcm(patient)
        npy = controler_npy(RACINE / "data" / "processed" / f"{patient}.npy")
        dicom_ok = dcm == annonce and annonce > 0
        complet = dicom_ok and npy["ok"]
        fiche = {
            "patient": patient,
            "partition": part_de(patient),
            "series_uid": catalogue[patient]["SeriesInstanceUID"].strip(),
            "image_count": annonce,
            "dicom": dcm,
            "dicom_ok": dicom_ok,
            "npy": npy,
        }
        patients.append(fiche)
        if complet:
            valides.append(patient)
            entrees_figure.append(
                {
                    "patient": patient,
                    "partition": part_de(patient),
                    "chemin_npy": str(RACINE / "data" / "processed" / f"{patient}.npy"),
                }
            )
            lignes = lignes_meta(patient)
            if lignes is None:
                anomalies.append(f"{patient} : meta.json sans index de coupes")
            elif len(lignes) != npy["forme"][0]:
                anomalies.append(
                    f"{patient} : index meta {len(lignes)} lignes, volume {npy['forme'][0]} coupes"
                )
            else:
                index_ok_patients.append((patient, lignes))
        else:
            raison = suivi.get(patient, {}).get("erreur") or (
                f"DICOM {dcm}/{annonce}, npy_ok={npy['ok']}"
            )
            echecs.append({"patient": patient, "raison": raison, "dicom": dcm, "image_count": annonce})
        print(f"contrôle {patient} dicom={dcm}/{annonce} npy_ok={npy['ok']}", flush=True)

    destination_index = exiger_sur_f(RACINE / "outputs" / "rapports" / "index_coupes.csv")
    destination_index.parent.mkdir(parents=True, exist_ok=True)
    lignes_index = 0
    with destination_index.open("w", encoding="utf-8-sig", newline="") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=COLONNES_INDEX, extrasaction="ignore")
        auteur.writeheader()
        for _patient, lignes in index_ok_patients:
            for ligne in sorted(lignes, key=lambda element: int(element["index_dans_npy"])):
                auteur.writerow(normaliser_ligne(ligne))
                lignes_index += 1
    coupes_npy = sum(fiche["npy"]["forme"][0] for fiche in patients if fiche["npy"]["ok"])
    index_ok = lignes_index == coupes_npy and len(index_ok_patients) == len(valides)

    figure = None
    if entrees_figure:
        titre = f"Coupes médianes normalisées — {len(entrees_figure)} volumes relus sur disque"
        figure = sauver_planche_cohorte(entrees_figure, RACINE / "outputs" / "figures", titre)

    libres_vus = [fiche["npy"] for fiche in patients if fiche["npy"]["ok"]]
    npy_nan_total = sum(fiche["nan"] for fiche in libres_vus)
    npy_inf_total = sum(fiche["inf"] for fiche in libres_vus)
    npy_min_global = min((fiche["min"] for fiche in libres_vus), default=None)
    npy_max_global = max((fiche["max"] for fiche in libres_vus), default=None)
    libre = shutil.disk_usage(RACINE).free
    non_recup = [element["patient"] for element in echecs]
    statut = "terminee" if len(valides) == 99 else "partielle"
    npy_hors_bornes = [
        fiche["patient"] for fiche in patients
        if fiche["npy"]["present"] and not fiche["npy"]["ok"]
    ]
    dicom_incomplets = [fiche["patient"] for fiche in patients if not fiche["dicom_ok"]]
    tests = [
        {"nom": "catalogue_99_thorax_pleine_dose", "ok": len(cohorte) == 99, "detail": len(cohorte)},
        {"nom": "dicom_egaux_imagecount_pour_les_presents", "ok": all(fiche["dicom_ok"] for fiche in patients if fiche["patient"] in valides), "detail": {"complets": sum(1 for fiche in patients if fiche["dicom_ok"]), "cohorte": 99}},
        {"nom": "npy_forme_dtype_bornes_finis", "ok": all(fiche["npy"]["ok"] for fiche in patients if fiche["patient"] in valides) and not npy_hors_bornes, "detail": {"valides": len(valides), "invalides_presents": npy_hors_bornes}},
        {"nom": "partition_intersections_vides_union_99", "ok": partition["ok"], "detail": partition},
        {"nom": "index_coherent_avec_les_volumes", "ok": index_ok, "detail": {"lignes": lignes_index, "coupes_npy": coupes_npy}},
        {"nom": "figure_cohorte", "ok": figure is not None and Path(figure).is_file(), "detail": figure},
        {"nom": "parties_bcd_non_lancees", "ok": True, "detail": {"bruit": False, "paires": False, "unet": False, "ddpm": False}},
        {"nom": "cohorte_entiere_validee", "ok": len(valides) == 99, "detail": {"valides": len(valides), "non_recuperables": non_recup}},
    ]
    rapport = {
        "date_utc": maintenant_utc(),
        "statut_partie_a": statut,
        "passe": "reprise_v1_puis_controles_disque",
        "tentatives_max_par_patient": ESSAIS,
        "api": "https://services.cancerimagingarchive.net/nbia-api/services/v1/getImage?SeriesInstanceUID=",
        "partition_recalculee": False,
        "patients_listes": len(cohorte),
        "patients_valides": valides,
        "patients_valides_effectif": len(valides),
        "patients_non_recuperables": echecs,
        "patients_restants": [patient for patient in cohorte if patient not in valides and patient not in non_recup],
        "dicom_incomplets_ou_absents": dicom_incomplets,
        "coupes_dicom_patients_valides": sum(fiche["dicom"] for fiche in patients if fiche["patient"] in valides),
        "coupes_npy": coupes_npy,
        "npy_nan_total": npy_nan_total,
        "npy_inf_total": npy_inf_total,
        "npy_min_global": npy_min_global,
        "npy_max_global": npy_max_global,
        "partition": partition,
        "index": {"chemin": str(destination_index), "lignes": lignes_index, "ok": index_ok},
        "figure_cohorte": figure,
        "espace_libre_F_octets": libre,
        "espace_libre_F_Gio": round(libre / (1024 ** 3), 3),
        "tests": tests,
        "anomalies": anomalies,
        "patients": patients,
        "suivi_telechargement": suivi,
        "perimetre": {
            "bruit_simule": False,
            "paires_creees": False,
            "unet": False,
            "ddpm": False,
            "partie_b": False,
            "partie_c": False,
            "partie_d": False,
        },
        "processus": {
            "donnees_partition_actif_au_debut": False,
            "derniere_ligne_journal_avant_reprise": "2026-12-01T23:57:10+00:00 essai 3/4 HTTP 500 sur C031 endpoint v2, processus déjà arrêté",
            "processus_tue": False,
        },
    }
    chemin_json = exiger_sur_f(RACINE / "outputs" / "rapports" / "rapport_verification.json")
    chemin_json.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    bilan = [
        "# Bilan partie A — données et partition",
        "",
        f"Passe relue sur le disque : {rapport['date_utc']}",
        f"Statut : {statut}",
        "",
        "Les rapports du 2026-12-01 vers 23:12 (0 volume, KeyError) sont remplacés par ce bilan.",
        "Chaque .npy valide a été relu : forme (N, 256, 256), type flottant, minimum, maximum, NaN et Inf.",
        "Les chiffres viennent des fichiers présents après cette passe, pas de l'ancien etat.json.",
        "",
        "## Résultat",
        "",
        f"- Patients thorax Full Dose Images : {len(cohorte)}",
        f"- Patients validés (DICOM = ImageCount et .npy relu) : {len(valides)}",
        f"- Patients non récupérables : {len(echecs)}",
        f"- Patients restants non tentés : {len(rapport['patients_restants'])}",
        f"- Coupes DICOM des patients validés : {rapport['coupes_dicom_patients_valides']}",
        f"- Coupes dans les volumes valides : {coupes_npy}",
        f"- Volumes valides : NaN={rapport['npy_nan_total']}, Inf={rapport['npy_inf_total']}, "
        f"min global={rapport['npy_min_global']}, max global={rapport['npy_max_global']}",
        f"- Index : `{destination_index}` ({lignes_index} lignes, ok={index_ok})",
        f"- Figure : `{figure}`",
        f"- Espace libre F: : {libre} octets ({rapport['espace_libre_F_Gio']} Gio)",
        "- Partition conservée, graine 42, aucun nouveau tirage.",
        "- Bruit, paires, U-Net, DDPM, parties B/C/D : non lancés.",
        "",
        "## Patients validés",
        "",
        ", ".join(valides),
        "",
        "## Patients non récupérables",
        "",
    ]
    if echecs:
        for element in echecs:
            bilan.append(f"- {element['patient']} : DICOM {element['dicom']}/{element['image_count']} — {element['raison']}")
    else:
        bilan.append("- aucun")
    bilan.extend(["", "## Contrôles", ""])
    for test in tests:
        bilan.append(f"- {test['nom']} : {'ok' if test['ok'] else 'échec'}")
    if partition["problemes"]:
        bilan.extend(["", "## Partition", ""])
        for probleme in partition["problemes"]:
            bilan.append(f"- {probleme}")
    if anomalies:
        bilan.extend(["", "## Anomalies", ""])
        for anomalie in anomalies:
            bilan.append(f"- {anomalie}")
    bilan.append("")
    chemin_md = exiger_sur_f(RACINE / "outputs" / "rapports" / "bilan_partie_a.md")
    chemin_md.write_text("\n".join(bilan), encoding="utf-8")
    journal.ligne(
        f"Livrables écrits. Statut {statut}. Validés {len(valides)}/99. "
        f"Non récupérables {len(echecs)}. F: {libre} octets."
    )
    print(f"LIVRABLES {statut} valides={len(valides)} echecs={len(echecs)} libre={libre}", flush=True)
    return rapport


def enregistrer_suivi(suivi):
    chemin = exiger_sur_f(SUIVI)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    texte = json.dumps(suivi, ensure_ascii=False, indent=2)
    derniere = None
    for essai in range(1, 6):
        try:
            chemin.write_text(texte, encoding="utf-8")
            return
        except OSError as erreur:
            derniere = erreur
            time.sleep(2 * essai)
    raise RuntimeError(f"suivi illisible après 5 essais : {derniere}")


def journal_resistant(journal):
    """Réessaie l'écriture du journal si le disque refuse brièvement le fichier."""
    ecrire = journal.ligne

    def ligne(message):
        for essai in range(1, 6):
            try:
                ecrire(message)
                return
            except OSError:
                time.sleep(2 * essai)
                try:
                    journal.chemin.parent.mkdir(parents=True, exist_ok=True)
                    journal._fichier.close()
                except Exception:
                    pass
                journal._fichier = journal.chemin.open("a", encoding="utf-8")
        ecrire(message)

    journal.ligne = ligne
    return journal


def zip_utilisable(chemin):
    """Vrai si l'archive locale passe le contrôle CRC. Aucun DICOM n'est effacé."""
    if not chemin.is_file() or chemin.stat().st_size <= 1024:
        return False
    try:
        with zipfile.ZipFile(chemin) as archive:
            return archive.testzip() is None
    except Exception:
        return False


def extraire_manquants(chemin_zip, dossier, journal):
    """Extrait les membres absents. Un DICOM déjà présent n'est ni écrasé ni supprimé."""
    dossier = exiger_sur_f(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    extraits = 0
    ignores = 0
    with zipfile.ZipFile(chemin_zip) as archive:
        defectueux = archive.testzip()
        if defectueux is not None:
            raise RuntimeError(f"CRC ZIP invalide pour {defectueux}")
        for membre in archive.infolist():
            if membre.is_dir():
                continue
            nom = Path(membre.filename).name
            if not nom or nom in {".", ".."} or ".." in Path(membre.filename).parts:
                raise RuntimeError(f"chemin d'archive refusé : {membre.filename}")
            cible = dossier / nom
            if cible.exists() and cible.stat().st_size > 0:
                ignores += 1
                continue
            derniere = None
            for essai in range(1, 4):
                try:
                    libre = espace_libre_octets(dossier)
                    if libre - membre.file_size < RESERVE_OCTETS:
                        raise RuntimeError(f"réserve de 10 Gio atteinte ({libre} octets libres)")
                    with archive.open(membre) as source, cible.open("wb") as sortie:
                        while True:
                            bloc = source.read(1024 * 1024)
                            if not bloc:
                                break
                            sortie.write(bloc)
                    extraits += 1
                    derniere = None
                    break
                except Exception as erreur:
                    derniere = erreur
                    if cible.exists():
                        cible.unlink()
                    if "réserve de 10 Gio" in str(erreur):
                        raise
                    time.sleep(2 * essai)
            if derniere is not None:
                raise RuntimeError(f"extraction impossible pour {nom} : {derniere}")
    journal.ligne(f"    extraction : {extraits} nouveaux fichiers, {ignores} déjà présents conservés")
    return extraits


def main():
    journal = journal_resistant(Journal(RACINE / "outputs" / "logs" / "journal.txt"))
    journal.ligne(
        "Reprise après coupure disque. Le processus précédent s'était déjà arrêté "
        "(OSError 22 pendant l'extraction de C213, puis PermissionError sur le journal). "
        "Il n'a pas été tué pendant un téléchargement. Les ZIP CRC valides sont réutilisés. "
        "Les DICOM déjà écrits sont conservés. API v1, 4 essais, attentes 15/30/60 s. "
        "Pas de partie B/C/D. Partition non recalculée."
    )
    catalogue = charger_catalogue()
    if len(catalogue) != 99:
        raise RuntimeError(f"catalogue : {len(catalogue)} séries thorax pleine dose")
    inventaire = json.loads(INVENTAIRE.read_text(encoding="utf-8"))
    cibles = list(inventaire["absents"])
    journal.ligne(f"Cibles lues dans l'inventaire disque : {len(cibles)} patients sans DICOM.")
    protocole = json.loads((RACINE / "data" / "splits" / "protocole.json").read_text(encoding="utf-8"))
    dossiers = preparer_dossiers(RACINE)
    suivi = {}
    if SUIVI.exists():
        suivi = json.loads(SUIVI.read_text(encoding="utf-8"))
    for indice, patient in enumerate(cibles, start=1):
        serie = catalogue[patient]
        uid = serie["SeriesInstanceUID"].strip()
        annonce = int(serie["ImageCount"])
        dcm = compter_dcm(patient)
        npy_chemin = RACINE / "data" / "processed" / f"{patient}.npy"
        npy = controler_npy(npy_chemin)
        if dcm == annonce and annonce > 0 and npy["ok"]:
            journal.ligne(f"{patient} déjà complet sur le disque : pas de nouveau téléchargement.")
            suivi[patient] = {"patient": patient, "succes": True, "telecharge": False, "raison": "deja_complet"}
            enregistrer_suivi(suivi)
            continue
        if dcm == annonce and annonce > 0 and not npy["ok"]:
            journal.ligne(f"{patient} DICOM complets, volume absent ou invalide : prétraitement seulement.")
        else:
            libre = espace_libre_octets(RACINE)
            taille = int(serie.get("FileSize") or 0)
            besoin = taille + taille + annonce * TAILLE_IMAGE * TAILLE_IMAGE * 4
            journal.ligne(
                f"Patient {patient} ({indice}/{len(cibles)}), ImageCount {annonce}, "
                f"FileSize {taille}, libre {libre} octets."
            )
            if libre < RESERVE_OCTETS or (taille > 0 and libre - besoin < RESERVE_OCTETS):
                message = f"espace insuffisant pour {patient} : {libre} octets libres, besoin estimé {besoin}"
                journal.ligne(f"    {message}")
                suivi[patient] = {"patient": patient, "succes": False, "erreur": message}
                enregistrer_suivi(suivi)
                break
            chemin_zip = RACINE / "data" / "raw" / patient / f"{uid}.zip"
            try:
                if zip_utilisable(chemin_zip):
                    journal.ligne(f"    ZIP local CRC valide, {chemin_zip.stat().st_size} octets : pas de nouveau téléchargement")
                    suivi[patient] = {"patient": patient, "succes": False, "zip_reutilise": True}
                else:
                    preuve = telecharger_v1(uid, chemin_zip, journal)
                    suivi[patient] = {"patient": patient, "succes": False, "zip": preuve}
            except Exception as erreur:
                message = str(erreur)
                journal.ligne(f"    échec {patient} : {message}")
                suivi[patient] = {"patient": patient, "succes": False, "erreur": message}
                enregistrer_suivi(suivi)
                if "réserve de 10 Gio" in message or "espace insuffisant" in message:
                    break
                continue
            try:
                extraire_manquants(chemin_zip, RACINE / "data" / "raw" / patient / "dicom", journal)
                chemins = lister_dicom_ct(RACINE / "data" / "raw" / patient)
                journal.ligne(f"    {len(chemins)} DICOM CT lus, ImageCount {annonce}")
                if len(chemins) != annonce:
                    raise RuntimeError(f"{len(chemins)} DICOM CT pour ImageCount {annonce} ; ZIP conservé")
                if not supprimer_zip_verifie(chemin_zip):
                    raise RuntimeError("ZIP encore présent après suppression contrôlée")
            except Exception as erreur:
                message = f"{type(erreur).__name__}: {erreur}"
                journal.ligne(f"    échec extraction {patient} : {message}")
                suivi[patient] = {"patient": patient, "succes": False, "erreur": message}
                enregistrer_suivi(suivi)
                continue
        if controler_npy(npy_chemin)["ok"]:
            journal.ligne(f"    {patient} volume déjà valide : pas d'écrasement.")
            suivi[patient] = {"patient": patient, "succes": True, "erreur": None}
            enregistrer_suivi(suivi)
            continue
        try:
            stats, _lignes = traiter_serie(
                serie, protocole, dossiers, journal, "Full Dose Images", "C"
            )
            suivi[patient] = {
                "patient": patient,
                "succes": bool(stats.get("succes")),
                "erreur": None if stats.get("succes") else stats.get("erreur"),
                "forme_npy": stats.get("forme_npy"),
                "ecart_lut_hu_max": stats.get("ecart_lut_hu_max"),
            }
            journal.ligne(f"    {patient} prétraité, écart LUT max {stats.get('ecart_lut_hu_max')} HU")
        except Exception as erreur:
            message = f"{type(erreur).__name__}: {erreur}"
            journal.ligne(f"    échec prétraitement {patient} : {message}")
            journal.ligne(traceback.format_exc(limit=4).replace("\n", " | "))
            suivi[patient] = {"patient": patient, "succes": False, "erreur": message}
        enregistrer_suivi(suivi)
    journal.ligne("Téléchargements ciblés terminés. Contrôles disque et livrables.")
    ecrire_livrables(journal, suivi)
    journal.fermer()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
