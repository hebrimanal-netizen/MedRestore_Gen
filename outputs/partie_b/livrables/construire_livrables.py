# -*- coding: utf-8 -*-
"""Livrables Partie B (Fiche 04) reconstruits à partir de l'état réel du disque.

Lecture seule partout, sauf dans outputs\\partie_b\\livrables\\.
Ne lance ni Radon, ni FBP, ni génération, ni multiprocessing.

Modes :
  (défaut)          contrôles rapides : métadonnées, en-têtes NPY, tailles, états, index.
  --statistiques    échantillon léger : au plus 3 coupes par patient terminé (mmap),
                    statistiques de y - x, PSNR, SSIM ; comparaison bit à bit au pilote.
  --complet         vérification intégrale de chaque .npy final (SHA-256, NaN/Inf, [0, 1])
                    par blocs. Long : à lancer seulement quand la génération est finie.

Commande :
  python F:\\MedRestore_Gen\\outputs\\partie_b\\livrables\\construire_livrables.py [--statistiques] [--complet]
"""

import argparse
import ast
import calendar
import csv
import ctypes
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

RACINE = Path(r"F:\MedRestore_Gen")
TEMP = RACINE / "temp"
for _nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR"):
    os.environ[_nom] = str(TEMP)
os.environ["MPLBACKEND"] = "Agg"

PARTIE_B = RACINE / "outputs" / "partie_b"
PAIRES = PARTIE_B / "paires"
Y = PAIRES / "y"
ETATS = PAIRES / "etats_patients"
VERROUS = PAIRES / "verrous"
RAPPORTS = PAIRES / "rapports"
INDEX_CSV = PAIRES / "index.csv"
BILAN_CSV = PAIRES / "bilan_patients.csv"
ETAT_GENERATION = PAIRES / "etat_generation.json"
MANIFESTE = RAPPORTS / "manifeste_28_npy_20261207.csv"
PROCESSED = RACINE / "data" / "processed"
SPLITS = RACINE / "data" / "splits"
PILOTE = PARTIE_B / "pilote"
PROTOTYPE = PARTIE_B / "prototype_C219_slice172"
LIVRABLES = PARTIE_B / "livrables"

OCTETS_COUPE = 256 * 256 * 4
OFFSET_ATTENDU = 128
COUPES_COHORTE = 32073
PATIENTS_COHORTE = 99
DOSES = (("dose25", 25, 6750), ("dose10", 10, 2700))
NOMS_SPLITS = ("train", "validation", "test")
# Débit mesuré le 2026-12-06 (lancement_parallele.md) : environ 727 coupes/h par worker.
DEBIT_COUPES_H_PAR_WORKER = 727
DATA_RANGE = 1.0
BLOC_COUPES_COMPLET = 16

STATUTS = ("terminé", "en cours", "en attente", "exclu", "échec")

FICHIER_INDEX = "index_patients_coupes.csv"
FICHIER_BILAN = "bilan_patients_statut.md"
FICHIER_VALIDATION = "rapport_validation_fichiers.md"
FICHIER_INTEGRALE = "validation_integrale.csv"
FICHIER_RESUME = "etat_livrables.json"
FICHIER_STATS_MD = "statistiques_bruit.md"
FICHIER_STATS_CSV = "statistiques_bruit_echantillon.csv"
FICHIER_STATS_AGREGE = "statistiques_bruit_agregees.csv"
FICHIER_SOURCES_CSV = "metriques_disponibles_sources.csv"
FICHIER_PILOTE_CSV = "reproductibilite_pilote_vs_generation.csv"
FICHIER_RAPPORT = "rapport_scientifique_partie_b.md"


# --------------------------------------------------------------------------- utilitaires

def utc_maintenant():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def baisser_priorite():
    try:
        noyau = ctypes.windll.kernel32
        noyau.SetPriorityClass(noyau.GetCurrentProcess(), 0x00004000)
    except Exception:
        pass


def chemin_sortie(nom):
    racine = LIVRABLES.resolve()
    chemin = (LIVRABLES / nom).resolve()
    if chemin.parent != racine:
        raise SystemExit(f"STOP écriture hors du dossier livrables refusée : {chemin}")
    return chemin


def ecrire_texte(nom, texte):
    chemin = chemin_sortie(nom)
    LIVRABLES.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + ".tmp")
    temporaire.write_text(texte, encoding="utf-8", newline="\n")
    os.replace(temporaire, chemin)
    return chemin


def ecrire_csv(nom, colonnes, lignes):
    chemin = chemin_sortie(nom)
    LIVRABLES.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + ".tmp")
    with temporaire.open("w", encoding="utf-8-sig", newline="") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=colonnes, lineterminator="\n", extrasaction="ignore")
        auteur.writeheader()
        for ligne in lignes:
            auteur.writerow({cle: ("" if ligne.get(cle) is None else ligne.get(cle)) for cle in colonnes})
    os.replace(temporaire, chemin)
    return chemin


def maj_marqueurs(nom, bloc, contenu):
    """Remplace le texte entre <!-- AUTO:bloc:DEBUT --> et <!-- AUTO:bloc:FIN --> d'un livrable."""
    chemin = chemin_sortie(nom)
    if not chemin.is_file():
        return False
    texte = chemin.read_text(encoding="utf-8")
    debut = f"<!-- AUTO:{bloc}:DEBUT -->"
    fin = f"<!-- AUTO:{bloc}:FIN -->"
    i = texte.find(debut)
    j = texte.find(fin)
    if i < 0 or j < 0 or j < i:
        return False
    nouveau = texte[: i + len(debut)] + "\n" + contenu.rstrip() + "\n" + texte[j:]
    if nouveau != texte:
        ecrire_texte(nom, nouveau)
    return True


def fmt(valeur, chiffres=6):
    if valeur is None or valeur == "":
        return ""
    if isinstance(valeur, bool):
        return "oui" if valeur else "non"
    if isinstance(valeur, int):
        return str(valeur)
    try:
        nombre = float(valeur)
    except (TypeError, ValueError):
        return str(valeur)
    if nombre != nombre:
        return "nan"
    return format(nombre, f".{chiffres}g")


def entier_fr(n):
    return f"{int(n):,}".replace(",", "\u202f")


def table_md(entetes, lignes):
    sortie = ["| " + " | ".join(entetes) + " |", "| " + " | ".join("---" for _ in entetes) + " |"]
    for ligne in lignes:
        sortie.append("| " + " | ".join(str(c) for c in ligne) + " |")
    return "\n".join(sortie)


def mtime_ticks(chemin):
    """mtime en unités de 100 ns depuis l'epoch, comme le format .NET du manifeste."""
    return os.stat(chemin).st_mtime_ns // 100


def mtime_iso7(chemin):
    ticks = mtime_ticks(chemin)
    secondes, reste = divmod(ticks, 10_000_000)
    return datetime.fromtimestamp(secondes, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") + f".{reste:07d}Z"


def ticks_depuis_iso7(texte):
    """'2026-12-06T18:03:24.6711975Z' -> ticks de 100 ns."""
    texte = texte.strip().rstrip("Z")
    if "." in texte:
        base, fraction = texte.split(".", 1)
    else:
        base, fraction = texte, "0"
    fraction = (fraction + "0000000")[:7]
    dt = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
    return calendar.timegm(dt.timetuple()) * 10_000_000 + int(fraction)


def lire_entete_npy(chemin):
    """En-tête NPY seul (au plus quelques centaines d'octets lus)."""
    with open(chemin, "rb") as fichier:
        magic = fichier.read(6)
        if magic != b"\x93NUMPY":
            return None, "magic NPY absent"
        version = fichier.read(2)
        if len(version) != 2:
            return None, "version illisible"
        if version[0] == 1:
            taille = int.from_bytes(fichier.read(2), "little")
        elif version[0] in (2, 3):
            taille = int.from_bytes(fichier.read(4), "little")
        else:
            return None, f"version NPY {version[0]} inconnue"
        brut = fichier.read(taille)
        offset = fichier.tell()
    try:
        info = ast.literal_eval(brut.decode("latin1").strip())
        forme = tuple(int(v) for v in info["shape"])
    except Exception as erreur:
        return None, f"en-tête illisible : {erreur}"
    return {
        "shape": forme,
        "descr": str(info.get("descr")),
        "fortran": bool(info.get("fortran_order")),
        "offset": int(offset),
        "version": f"{version[0]}.{version[1]}",
    }, ""


def controler_entete(chemin, n_attendu):
    """Contrôle rapide : shape (N,256,256), float32 little-endian, ordre C, offset 128, taille N*262144+128."""
    resultat = {
        "chemin": str(chemin),
        "taille": None,
        "taille_attendue": None,
        "shape": "",
        "dtype": "",
        "offset": None,
        "mtime_utc": "",
        "ok": False,
        "detail": "",
    }
    try:
        resultat["taille"] = os.stat(chemin).st_size
        resultat["mtime_utc"] = mtime_iso7(chemin)
        entete, erreur = lire_entete_npy(chemin)
    except OSError as erreur_os:
        resultat["detail"] = f"lecture impossible : {erreur_os}"
        return resultat
    if entete is None:
        resultat["detail"] = erreur
        return resultat
    resultat["shape"] = "x".join(str(v) for v in entete["shape"])
    resultat["dtype"] = entete["descr"]
    resultat["offset"] = entete["offset"]
    problemes = []
    if n_attendu is None:
        problemes.append("N attendu inconnu")
    else:
        resultat["taille_attendue"] = int(n_attendu) * OCTETS_COUPE + OFFSET_ATTENDU
        if entete["shape"] != (int(n_attendu), 256, 256):
            problemes.append(f"shape {entete['shape']} ≠ ({n_attendu}, 256, 256)")
        if resultat["taille"] != resultat["taille_attendue"]:
            problemes.append(f"taille {resultat['taille']} ≠ {resultat['taille_attendue']}")
    if entete["descr"] not in ("<f4", "|f4"):
        problemes.append(f"dtype {entete['descr']} ≠ <f4")
    if entete["fortran"]:
        problemes.append("ordre Fortran")
    if entete["offset"] != OFFSET_ATTENDU:
        problemes.append(f"offset {entete['offset']} ≠ {OFFSET_ATTENDU}")
    resultat["ok"] = not problemes
    resultat["detail"] = " ; ".join(problemes)
    return resultat


# --------------------------------------------------------------------------- processus

_noyau = None


def _kernel32():
    global _noyau
    if _noyau is None:
        _noyau = ctypes.WinDLL("kernel32", use_last_error=True)
        _noyau.OpenProcess.restype = wintypes.HANDLE
        _noyau.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        _noyau.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        _noyau.QueryFullProcessImageNameW.argtypes = (
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        )
        _noyau.CloseHandle.argtypes = (wintypes.HANDLE,)
    return _noyau


def etat_processus(pid):
    """Renvoie ('vivant'|'absent'|'inconnu', nom de l'exécutable)."""
    try:
        noyau = _kernel32()
    except Exception:
        return "inconnu", ""
    poignee = noyau.OpenProcess(0x1000, False, int(pid))
    if not poignee:
        code = ctypes.get_last_error()
        return ("absent" if code == 87 else "inconnu"), ""
    try:
        sortie = wintypes.DWORD()
        vivant = bool(noyau.GetExitCodeProcess(poignee, ctypes.byref(sortie))) and sortie.value == 259
        tampon = ctypes.create_unicode_buffer(1024)
        taille = wintypes.DWORD(1024)
        nom = tampon.value if noyau.QueryFullProcessImageNameW(poignee, 0, tampon, ctypes.byref(taille)) else ""
        return ("vivant" if vivant else "absent"), nom
    finally:
        noyau.CloseHandle(poignee)


def processus_generateurs():
    """PID et ligne de commande des processus generer_paires* (lecture seule, via CIM)."""
    commande = (
        "$m = 'generer' + '_paires'; "
        "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match $m } | "
        "ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.CommandLine }"
    )
    try:
        brut = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", commande],
            capture_output=True,
            text=True,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as erreur:
        return None, f"détection impossible : {erreur}"
    resultat = []
    for ligne in brut.stdout.splitlines():
        if "|" in ligne:
            pid, cmd = ligne.split("|", 1)
            if pid.strip().isdigit():
                resultat.append({"pid": int(pid), "commande": cmd.strip()})
    return resultat, ""


# --------------------------------------------------------------------------- lecture des sources

def charger_splits():
    affectation = {}
    ordre = []
    for nom in NOMS_SPLITS:
        for brut in (SPLITS / f"{nom}.txt").read_text(encoding="utf-8-sig").splitlines():
            patient = brut.strip()
            if patient:
                if patient in affectation:
                    raise SystemExit(f"STOP {patient} présent dans deux splits")
                affectation[patient] = nom
                ordre.append(patient)
    return affectation, ordre


def lire_meta(patient):
    """Les deux schémas de méta de la Partie A : plat `lignes_index` et imbriqué `{stats, lignes}`."""
    chemin = PROCESSED / f"{patient}.meta.json"
    info = {"schema": "", "n": None, "partition": "", "pas_cm": None, "pas_unique": None, "erreur": ""}
    if not chemin.is_file():
        info["erreur"] = "méta absente"
        return info
    try:
        brut = json.loads(chemin.read_text(encoding="utf-8"))
    except Exception as erreur:
        info["erreur"] = f"méta illisible : {erreur}"
        return info
    if isinstance(brut.get("stats"), dict) and isinstance(brut.get("lignes"), list):
        info["schema"] = "stats_lignes"
        stats, lignes = brut["stats"], brut["lignes"]
    elif isinstance(brut.get("lignes_index"), list):
        info["schema"] = "lignes_index"
        stats, lignes = brut, brut["lignes_index"]
    else:
        info["erreur"] = "schéma de méta inconnu"
        return info
    try:
        info["n"] = int(stats["coupes_enregistrees"])
    except Exception:
        info["erreur"] = "coupes_enregistrees illisible"
    info["partition"] = str(stats.get("partition", ""))
    pas = set()
    for ligne in lignes:
        try:
            pas.add(round(float(ligne["espacement_ligne_apres_mm"]) / 10.0, 10))
        except Exception:
            pass
    if pas:
        info["pas_cm"] = min(pas)
        info["pas_unique"] = len(pas) == 1
    if info["n"] is not None and len(lignes) != info["n"]:
        info["erreur"] = f"{len(lignes)} lignes pour coupes_enregistrees={info['n']}"
    del brut, lignes
    return info


def lire_csv_instantane(chemin):
    """Lecture d'un seul trait : le générateur remplace ces fichiers par os.replace, il ne faut pas les garder ouverts."""
    if not Path(chemin).is_file():
        return []
    texte = Path(chemin).read_bytes().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(texte, newline="")))


def compter_index_csv():
    comptes = {}
    chemin_x = {}
    for ligne in lire_csv_instantane(INDEX_CSV):
        patient = ligne.get("patient_id", "")
        comptes[patient] = comptes.get(patient, 0) + 1
        if patient not in chemin_x:
            chemin_x[patient] = ligne.get("chemin_x", "")
    return comptes, chemin_x


def lire_json(chemin):
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8"))
    except Exception:
        return None


def lire_manifeste():
    manifeste = {}
    if not MANIFESTE.is_file():
        return manifeste
    with MANIFESTE.open(encoding="utf-8-sig", newline="") as fichier:
        for ligne in csv.DictReader(fichier):
            manifeste[(ligne["patient"], ligne["dose"])] = ligne
    return manifeste


def lire_verrou(patient):
    chemin = VERROUS / f"{patient}.lock"
    if not chemin.is_file():
        return {"present": False, "pid": None, "etat": "", "image": ""}
    try:
        contenu = chemin.read_bytes()[:64].decode("ascii", "replace").strip()
    except OSError:
        contenu = ""
    pid = int(contenu) if contenu.isdigit() else None
    etat, image = ("inconnu", "") if pid is None else etat_processus(pid)
    if etat == "vivant" and image and not image.lower().endswith(("python.exe", "pythonw.exe")):
        etat = "absent (PID réutilisé par " + Path(image).name + ")"
    return {"present": True, "pid": pid, "etat": etat, "image": image}


# --------------------------------------------------------------------------- état patient par patient

def construire_etat():
    affectation, ordre = charger_splits()
    etat_gen = lire_json(ETAT_GENERATION) or {}
    exclus = dict(etat_gen.get("patients_exclus_en_attente") or {})
    echecs = dict(etat_gen.get("patients_en_echec") or {})
    index_comptes, index_chemin_x = compter_index_csv()
    bilan = {ligne.get("patient_id", "") for ligne in lire_csv_instantane(BILAN_CSV)}
    manifeste = lire_manifeste()

    patients = []
    for patient in ordre:
        split = affectation[patient]
        meta = lire_meta(patient)
        n = meta["n"]
        chemin_x = PROCESSED / f"{patient}.npy"
        x_ctrl = controler_entete(chemin_x, n) if chemin_x.is_file() else {"ok": False, "detail": "x absent"}
        etat_json = lire_json(ETATS / f"{patient}.json") if (ETATS / f"{patient}.json").is_file() else None
        verrou = lire_verrou(patient)
        ligne = {
            "patient_id": patient,
            "split": split,
            "schema_meta": meta["schema"],
            "partition_meta": meta["partition"],
            "n_coupes_attendu": n,
            "pas_cm": fmt(meta["pas_cm"], 10) if meta["pas_cm"] is not None else "",
            "x_entete_ok": x_ctrl["ok"],
            "chemin_x": str(chemin_x),
            "etat_patient_json": "absent" if etat_json is None else ("termine=true" if etat_json.get("termine") else "termine=false"),
            "lignes_index_csv": index_comptes.get(patient, 0),
            "dans_bilan_patients_csv": patient in bilan,
            "verrou": "" if not verrou["present"] else f"PID {verrou['pid']} ({verrou['etat']})",
        }
        problemes_meta = []
        if meta["erreur"]:
            problemes_meta.append(meta["erreur"])
        if meta["partition"] and meta["partition"] != split:
            problemes_meta.append(f"partition méta {meta['partition']} ≠ split {split}")
        if not x_ctrl["ok"]:
            problemes_meta.append("x : " + x_ctrl.get("detail", ""))
        if meta["pas_unique"] is False:
            problemes_meta.append("pas_cm non constant dans le patient")

        finaux = {}
        parts = {}
        for nom_dose, _code, _n0 in DOSES:
            final = Y / nom_dose / f"{patient}.npy"
            part = Y / nom_dose / f"{patient}.npy.part"
            if final.is_file():
                controle = controler_entete(final, n)
                cle = (patient, nom_dose)
                if cle in manifeste:
                    ref = manifeste[cle]
                    try:
                        meme = (
                            int(ref["taille"]) == controle["taille"]
                            and ticks_depuis_iso7(ref["mtime_utc"]) == mtime_ticks(final)
                        )
                    except Exception:
                        meme = False
                    controle["manifeste"] = "identique (taille+mtime)" if meme else "DIFFÉRENT du manifeste"
                    controle["manifeste_statut"] = ref.get("statut", "")
                else:
                    controle["manifeste"] = "hors manifeste"
                    controle["manifeste_statut"] = ""
                finaux[nom_dose] = controle
            else:
                finaux[nom_dose] = None
            parts[nom_dose] = os.stat(part).st_size if part.is_file() else None
            ligne[f"{nom_dose}_npy_present"] = finaux[nom_dose] is not None
            ligne[f"{nom_dose}_octets"] = "" if finaux[nom_dose] is None else finaux[nom_dose]["taille"]
            ligne[f"{nom_dose}_entete_ok"] = "" if finaux[nom_dose] is None else finaux[nom_dose]["ok"]
            ligne[f"{nom_dose}_manifeste"] = "" if finaux[nom_dose] is None else finaux[nom_dose]["manifeste"]
            ligne[f"{nom_dose}_part_octets"] = "" if parts[nom_dose] is None else parts[nom_dose]
            ligne[f"chemin_y_{nom_dose}"] = str(final)

        tous_finaux_ok = all(finaux[d] is not None and finaux[d]["ok"] for d, _c, _n in DOSES)
        un_final_invalide = any(finaux[d] is not None and not finaux[d]["ok"] for d, _c, _n in DOSES)
        etat_termine = bool(etat_json and etat_json.get("termine"))
        index_complet = n is not None and index_comptes.get(patient, 0) == n
        details = []
        if patient in exclus:
            statut = "exclu"
            details.append(f"{exclus[patient].get('statut', 'EXCLU')} : {exclus[patient].get('motif', '')}")
        elif patient in echecs:
            statut = "échec"
            details.append(f"ECHEC : {echecs[patient].get('erreur', '')}")
        elif tous_finaux_ok and etat_termine and index_complet:
            statut = "terminé"
        elif verrou["present"] and verrou["etat"] in ("vivant", "inconnu"):
            statut = "en cours"
            details.append(f"verrou tenu par PID {verrou['pid']} ({verrou['etat']})")
        elif un_final_invalide:
            statut = "échec"
            details.append("npy final présent mais en-tête ou taille invalide")
        elif tous_finaux_ok:
            statut = "en attente"
            manque = []
            if not etat_termine:
                manque.append("état patient")
            if not index_complet:
                manque.append(f"index.csv ({index_comptes.get(patient, 0)}/{n} lignes)")
            details.append("npy finaux valides mais " + " et ".join(manque) + " manquant(s)")
        else:
            statut = "en attente"
            if verrou["present"]:
                details.append(f"verrou orphelin PID {verrou['pid']} ({verrou['etat']})")
            orphelins = [f"{d}.part {parts[d]} o" for d, _c, _n in DOSES if parts[d] is not None]
            if orphelins:
                attendu = "" if n is None else f" sur {n * OCTETS_COUPE + OFFSET_ATTENDU} o attendus"
                details.append("fichiers .part non finaux : " + ", ".join(orphelins) + attendu + " ; à recalculer intégralement")
            presents = [d for d, _c, _n in DOSES if finaux[d] is not None]
            if presents:
                details.append("une seule dose finale présente : " + ", ".join(presents))
        if problemes_meta:
            details.append("contrôle méta/x : " + " ; ".join(problemes_meta))
        ligne["statut"] = statut
        ligne["coupes_generees"] = n if statut == "terminé" else 0
        ligne["detail"] = " | ".join(d for d in details if d)
        ligne["_finaux"] = finaux
        ligne["_parts"] = parts
        patients.append(ligne)
    return patients, etat_gen


def resumer(patients):
    resume = {}
    for groupe in NOMS_SPLITS + ("total",):
        sel = [p for p in patients if groupe == "total" or p["split"] == groupe]
        compte = {s: sum(1 for p in sel if p["statut"] == s) for s in STATUTS}
        n_total = sum(int(p["n_coupes_attendu"] or 0) for p in sel)
        n_admissibles = sum(int(p["n_coupes_attendu"] or 0) for p in sel if p["statut"] != "exclu")
        generees = sum(int(p["coupes_generees"]) for p in sel)
        resume[groupe] = {
            "patients": len(sel),
            "admissibles": len(sel) - compte["exclu"],
            "statuts": compte,
            "coupes_total": n_total,
            "coupes_admissibles": n_admissibles,
            "coupes_generees": generees,
        }
    return resume


# --------------------------------------------------------------------------- sorties rapides

COLONNES_INDEX = [
    "patient_id",
    "split",
    "schema_meta",
    "n_coupes_attendu",
    "pas_cm",
    "statut",
    "coupes_generees",
    "dose25_npy_present",
    "dose25_octets",
    "dose25_entete_ok",
    "dose25_manifeste",
    "dose25_part_octets",
    "dose10_npy_present",
    "dose10_octets",
    "dose10_entete_ok",
    "dose10_manifeste",
    "dose10_part_octets",
    "etat_patient_json",
    "lignes_index_csv",
    "dans_bilan_patients_csv",
    "verrou",
    "x_entete_ok",
    "chemin_x",
    "chemin_y_dose25",
    "chemin_y_dose10",
    "detail",
]


def ecrire_index(patients):
    lignes = []
    for p in patients:
        ligne = {}
        for cle in COLONNES_INDEX:
            valeur = p.get(cle)
            ligne[cle] = ("oui" if valeur else "non") if isinstance(valeur, bool) else valeur
        lignes.append(ligne)
    return ecrire_csv(FICHIER_INDEX, COLONNES_INDEX, lignes)


def phrase_etat_global(resume, generateurs):
    total = resume["total"]
    st = total["statuts"]
    reste = total["admissibles"] - st["terminé"]
    if reste > 0 or st["en cours"] > 0:
        etat = "**génération en cours** (non terminée)"
    else:
        etat = (
            "tous les patients admissibles ont leurs deux volumes finaux sur disque ; "
            "la cohorte de 99 n'est pas complète tant que les patients exclus restent en attente ; "
            "validation intégrale (`--complet`) à faire avant de déclarer la génération close"
        )
    if generateurs is None:
        proc = "processus générateur : détection impossible"
    elif generateurs:
        proc = "processus generer_paires* actifs : " + ", ".join(str(g["pid"]) for g in generateurs)
    else:
        proc = "aucun processus generer_paires* actif au moment du relevé"
    return etat, proc


def bloc_tableau_etat(resume, horodatage, generateurs):
    etat, proc = phrase_etat_global(resume, generateurs)
    lignes = []
    for groupe in NOMS_SPLITS + ("total",):
        r = resume[groupe]
        s = r["statuts"]
        lignes.append(
            [
                groupe if groupe != "total" else "**total**",
                r["patients"],
                r["admissibles"],
                s["terminé"],
                s["en cours"],
                s["en attente"],
                s["exclu"],
                s["échec"],
                entier_fr(r["coupes_generees"]),
                entier_fr(r["coupes_admissibles"]),
                entier_fr(r["coupes_total"]),
            ]
        )
    tableau = table_md(
        [
            "Split",
            "Patients",
            "Admissibles",
            "Terminés",
            "En cours",
            "En attente",
            "Exclus",
            "Échecs",
            "Coupes générées",
            "Coupes admissibles",
            "Coupes total",
        ],
        lignes,
    )
    total = resume["total"]
    reste = total["coupes_admissibles"] - total["coupes_generees"]
    return (
        f"Relevé automatique du **{iso(horodatage)}** (UTC) par `construire_livrables.py` — état : {etat}.\n"
        f"{proc}.\n\n"
        f"{tableau}\n\n"
        f"Patients terminés : **{total['statuts']['terminé']} / {total['admissibles']} admissibles** "
        f"({total['patients']} dans la cohorte). Coupes générées : **{entier_fr(total['coupes_generees'])} / "
        f"{entier_fr(total['coupes_admissibles'])} admissibles** ({entier_fr(total['coupes_total'])} au total). "
        f"Reste : {entier_fr(reste)} coupes.\n"
    )


def ecrire_bilan(patients, resume, horodatage, generateurs, etat_gen):
    total = resume["total"]
    reste = total["coupes_admissibles"] - total["coupes_generees"]
    try:
        libre_c = shutil.disk_usage("C:\\").free
        libre_f = shutil.disk_usage("F:\\").free
        espace = f"C: libre {libre_c / 1e9:.2f} Go ; F: libre {libre_f / 1e9:.2f} Go."
    except OSError:
        espace = "espace libre non mesuré."
    par_statut = []
    for statut in STATUTS:
        sel = [p for p in patients if p["statut"] == statut]
        if not sel:
            continue
        if statut in ("terminé", "en attente") and len(sel) > 20:
            noms = ", ".join(p["patient_id"] for p in sel)
            par_statut.append(f"- **{statut}** ({len(sel)}) : {noms}")
        else:
            elements = []
            for p in sel:
                texte = f"{p['patient_id']} ({p['split']}, N={p['n_coupes_attendu']})"
                if p["detail"]:
                    texte += f" — {p['detail']}"
                elements.append(texte)
            par_statut.append(f"- **{statut}** ({len(sel)}) :\n  - " + "\n  - ".join(elements))
    estimation = ""
    if reste > 0:
        h1 = reste / DEBIT_COUPES_H_PAR_WORKER
        h2 = reste / (2 * DEBIT_COUPES_H_PAR_WORKER)
        estimation = (
            f"\n## Estimation du temps restant (indicative)\n\n"
            f"Débit mesuré le 2026-12-06 (`rapports/lancement_parallele.md`) : environ "
            f"{DEBIT_COUPES_H_PAR_WORKER} coupes/h par worker. Pour {entier_fr(reste)} coupes : "
            f"≈ {h1:.1f} h avec 1 worker, ≈ {h2:.1f} h avec 2 workers, hors interruptions.\n"
        )
    anomalies = [p for p in patients if p["statut"] == "terminé" and (
        any((p["_finaux"][d] or {}).get("manifeste") == "DIFFÉRENT du manifeste" for d, _c, _n in DOSES)
    )]
    alerte = ""
    if anomalies:
        alerte = "\n**ALERTE** : fichiers différents du manifeste SHA-256 (taille ou mtime) : " + ", ".join(
            p["patient_id"] for p in anomalies
        ) + ".\n"
    texte = (
        "# Bilan des patients — génération Partie B\n\n"
        "Fichier produit automatiquement par `construire_livrables.py` (lecture seule). "
        "Ne pas éditer à la main : relancer le script.\n\n"
        f"{bloc_tableau_etat(resume, horodatage, generateurs)}\n"
        f"{alerte}"
        "## Règles de statut\n\n"
        "- **terminé** : les deux `.npy` finaux (`y\\dose25`, `y\\dose10`) existent, leur en-tête est valide "
        "(shape `(N, 256, 256)`, `<f4`, offset 128, taille N·262 144 + 128 octets, N lu dans la méta de la Partie A), "
        "`etats_patients\\<patient>.json` porte `termine=true` et `index.csv` contient N lignes pour ce patient. "
        "Les `.part` ne comptent jamais.\n"
        "- **en cours** : verrou `verrous\\<patient>.lock` tenu par un processus Python vivant.\n"
        "- **en attente** : pas encore traité, ou fichiers `.part` / verrou orphelins (à recalculer).\n"
        "- **exclu** : listé dans `etat_generation.json` → `patients_exclus_en_attente`.\n"
        "- **échec** : listé dans `patients_en_echec`, ou `.npy` final présent mais invalide.\n\n"
        "Coupes admissibles = somme des N des patients non exclus. Coupes générées = somme des N des patients terminés.\n\n"
        "## Patients par statut\n\n"
        + "\n".join(par_statut)
        + "\n"
        + estimation
        + "\n## Contexte machine au relevé\n\n"
        + f"{espace}\n\n"
        + "État écrit par le générateur (`etat_generation.json`, recopié tel quel) : "
        + f"statut `{etat_gen.get('statut', '?')}`, patients_termines {etat_gen.get('patients_termines', '?')}, "
        + f"coupes_terminees {etat_gen.get('coupes_terminees', '?')}, utc `{etat_gen.get('utc', '?')}`, "
        + f"generation_complete_cohorte `{etat_gen.get('generation_complete_cohorte', '?')}`.\n"
    )
    return ecrire_texte(FICHIER_BILAN, texte)


def lire_integrale_existante():
    chemin = chemin_sortie(FICHIER_INTEGRALE)
    if not chemin.is_file():
        return None
    with chemin.open(encoding="utf-8-sig", newline="") as fichier:
        return list(csv.DictReader(fichier))


def ecrire_validation(patients, horodatage, integrale):
    manifeste = lire_manifeste()
    lignes_entete = []
    n_ok = n_total = 0
    for p in patients:
        for nom_dose, _c, _n in DOSES:
            controle = p["_finaux"][nom_dose]
            if controle is None:
                continue
            n_total += 1
            n_ok += 1 if controle["ok"] else 0
            lignes_entete.append(
                [
                    p["patient_id"],
                    nom_dose,
                    p["statut"],
                    controle["shape"],
                    controle["dtype"],
                    controle["offset"],
                    controle["taille"],
                    controle["taille_attendue"],
                    "OK" if controle["ok"] else "ÉCHEC " + controle["detail"],
                    controle["manifeste"],
                    controle["mtime_utc"],
                ]
            )
    parts = []
    for p in patients:
        for nom_dose, _c, _n in DOSES:
            if p["_parts"][nom_dose] is not None:
                parts.append([p["patient_id"], nom_dose, p["_parts"][nom_dose], p["statut"]])

    lignes_manifeste = []
    for (patient, dose), ref in sorted(manifeste.items()):
        chemin = Path(ref["chemin"])
        if chemin.is_file():
            try:
                meme = int(ref["taille"]) == os.stat(chemin).st_size and ticks_depuis_iso7(ref["mtime_utc"]) == mtime_ticks(chemin)
            except Exception:
                meme = False
            actuel = "oui" if meme else "NON"
        else:
            actuel = "fichier absent"
        lignes_manifeste.append(
            [
                patient,
                dose,
                ref["shape"],
                ref["dtype"],
                ref["taille"],
                ref["min"],
                ref["max"],
                ref["nan"],
                ref["inf"],
                ref["hors_0_1"],
                ref["octets_lus"],
                f"`{ref['sha256']}`",
                ref["statut"],
                actuel,
            ]
        )
    n_manifeste_ok = sum(1 for r in manifeste.values() if r.get("statut") == "OK")

    if integrale:
        ok_int = sum(1 for r in integrale if r.get("statut") == "OK")
        lignes_int = [
            [
                r["patient"],
                r["dose"],
                r["n_coupes"],
                r["nan"],
                r["inf"],
                r["hors_0_1"],
                r["min"],
                r["max"],
                f"`{r['sha256']}`",
                r["sha256_vs_manifeste"],
                r["statut"],
                r["utc"],
            ]
            for r in integrale
        ]
        section_integrale = (
            f"Dernière vérification intégrale (`{FICHIER_INTEGRALE}`) : **{ok_int} / {len(integrale)} OK**.\n\n"
            + table_md(
                ["Patient", "Dose", "N", "NaN", "Inf", "Hors [0,1]", "min", "max", "SHA-256", "vs manifeste", "Statut", "UTC"],
                lignes_int,
            )
            + "\n\nCes résultats valent pour les fichiers tels qu'ils étaient à l'heure indiquée.\n"
        )
    else:
        section_integrale = (
            "**Non exécutée.** La vérification intégrale (lecture complète de chaque `.npy` final par blocs de "
            f"{BLOC_COUPES_COMPLET} coupes : SHA-256, NaN, Inf, valeurs hors [0, 1], min, max) se lance à la fin "
            "de la génération avec :\n\n"
            "```powershell\n"
            "$env:TEMP='F:\\MedRestore_Gen\\temp'; $env:TMP=$env:TEMP; $env:TMPDIR=$env:TEMP; $env:MPLCONFIGDIR=$env:TEMP\n"
            "& 'C:\\Users\\info\\AppData\\Local\\Programs\\Python\\Python311\\python.exe' "
            "F:\\MedRestore_Gen\\outputs\\partie_b\\livrables\\construire_livrables.py --complet\n"
            "```\n\n"
            "Elle relit environ 2 × 8,3 Go sur F: : ne pas la lancer pendant la génération.\n"
        )

    texte = (
        "# Rapport de validation des fichiers — Partie B\n\n"
        f"Produit automatiquement par `construire_livrables.py` le **{iso(horodatage)}** (UTC). Lecture seule. "
        "Génération en cours tant que le bilan l'indique : ce rapport ne déclare pas la cohorte complète.\n\n"
        "## 1. Contrôle rapide des en-têtes (tous les `.npy` finaux présents)\n\n"
        "Pour chaque `y\\dose25\\<patient>.npy` et `y\\dose10\\<patient>.npy` (jamais les `.part`) : "
        "magic NPY, shape `(N, 256, 256)` avec N = `coupes_enregistrees` de la méta Partie A, dtype `<f4`, "
        "ordre C, offset 128, taille = N·262 144 + 128 octets. Les pixels ne sont pas lus dans ce mode. "
        "La colonne « manifeste » compare taille et mtime au manifeste SHA-256 du 2026-12-07.\n\n"
        f"Résultat : **{n_ok} / {n_total} en-têtes OK**.\n\n"
        + table_md(
            ["Patient", "Dose", "Statut", "Shape", "dtype", "Offset", "Taille", "Taille attendue", "Contrôle", "Manifeste", "mtime UTC"],
            lignes_entete,
        )
        + "\n\n"
        + (
            "Fichiers `.part` présents (non finaux, ignorés pour les comptes) :\n\n"
            + table_md(["Patient", "Dose", "Octets", "Statut patient"], parts)
            + "\n\n"
            if parts
            else "Aucun fichier `.part` présent.\n\n"
        )
        + "## 2. Vérification complète déjà faite : manifeste SHA-256 du 2026-12-07\n\n"
        f"Source : `{MANIFESTE}` (recopié, non recalculé). Lecture intégrale des fichiers à l'époque "
        "(octets_lus = taille). **"
        f"{n_manifeste_ok} / {len(manifeste)} OK** dans le manifeste. "
        "La dernière colonne indique si taille et mtime actuels sont identiques au manifeste.\n\n"
        + table_md(
            ["Patient", "Dose", "Shape", "dtype", "Taille", "min", "max", "NaN", "Inf", "Hors [0,1]", "Octets lus", "SHA-256", "Statut", "Inchangé"],
            lignes_manifeste,
        )
        + "\n\nÀ l'écriture, le générateur contrôle déjà chaque volume (`volume_y_valide` dans `generer_paires.py` : "
        "taille, shape, dtype, puis pixels finis dans [0, 1] par blocs de 32 coupes). Les fichiers hors manifeste "
        "n'ont pas encore de SHA-256 de référence.\n\n"
        "## 3. Vérification intégrale finale (`--complet`)\n\n"
        + section_integrale
    )
    return ecrire_texte(FICHIER_VALIDATION, texte)


def bloc_validation_resume(patients, integrale):
    n_ok = n_total = 0
    for p in patients:
        for nom_dose, _c, _n in DOSES:
            controle = p["_finaux"][nom_dose]
            if controle is not None:
                n_total += 1
                n_ok += 1 if controle["ok"] else 0
    manifeste = lire_manifeste()
    n_man = sum(1 for r in manifeste.values() if r.get("statut") == "OK")
    texte = (
        f"- En-têtes des `.npy` finaux présents : **{n_ok} / {n_total} OK** (shape, dtype, offset, taille).\n"
        f"- Manifeste SHA-256 du 2026-12-07 (lecture intégrale) : **{n_man} / {len(manifeste)} OK**.\n"
    )
    if integrale:
        ok_int = sum(1 for r in integrale if r.get("statut") == "OK")
        texte += f"- Vérification intégrale `--complet` : **{ok_int} / {len(integrale)} OK** (voir `{FICHIER_VALIDATION}`).\n"
    else:
        texte += "- Vérification intégrale `--complet` : **non exécutée** (à lancer à la fin de la génération).\n"
    return texte


# --------------------------------------------------------------------------- mode --complet

def verifier_integralement(patients, horodatage):
    import numpy as np

    manifeste = lire_manifeste()
    lignes = []
    for p in patients:
        for nom_dose, _c, _n in DOSES:
            controle = p["_finaux"][nom_dose]
            if controle is None or not controle["ok"]:
                continue
            chemin = Path(controle["chemin"])
            n = int(p["n_coupes_attendu"])
            debut_t = time.time()
            empreinte = hashlib.sha256()
            nan = inf = hors = 0
            mini, maxi = float("inf"), float("-inf")
            statut, detail = "OK", ""
            lus = 0
            try:
                with open(chemin, "rb") as fichier:
                    entete = fichier.read(OFFSET_ATTENDU)
                    empreinte.update(entete)
                    lus += len(entete)
                    for debut in range(0, n, BLOC_COUPES_COMPLET):
                        k = min(BLOC_COUPES_COMPLET, n - debut)
                        brut = fichier.read(k * OCTETS_COUPE)
                        if len(brut) != k * OCTETS_COUPE:
                            raise OSError(f"lecture tronquée à la coupe {debut}")
                        empreinte.update(brut)
                        lus += len(brut)
                        bloc = np.frombuffer(brut, dtype="<f4")
                        nan += int(np.count_nonzero(np.isnan(bloc)))
                        inf += int(np.count_nonzero(np.isinf(bloc)))
                        finis = bloc[np.isfinite(bloc)]
                        if finis.size:
                            mini = min(mini, float(finis.min()))
                            maxi = max(maxi, float(finis.max()))
                            hors += int(np.count_nonzero((finis < 0.0) | (finis > 1.0)))
                        del brut, bloc, finis
                    reste = fichier.read(1)
                    if reste:
                        raise OSError("octets en trop après la dernière coupe")
            except OSError as erreur:
                statut, detail = "ÉCHEC", f"lecture : {erreur}"
            sha = empreinte.hexdigest().upper()
            ref = manifeste.get((p["patient_id"], nom_dose))
            vs = "hors manifeste" if ref is None else ("identique" if ref["sha256"].upper() == sha else "DIFFÉRENT")
            if statut == "OK" and (nan or inf or hors):
                statut, detail = "ÉCHEC", "NaN, Inf ou valeur hors [0, 1]"
            if statut == "OK" and vs == "DIFFÉRENT":
                statut, detail = "ÉCHEC", "SHA-256 différent du manifeste"
            lignes.append(
                {
                    "patient": p["patient_id"],
                    "dose": nom_dose,
                    "chemin": str(chemin),
                    "n_coupes": n,
                    "taille": controle["taille"],
                    "octets_lus": lus,
                    "sha256": sha,
                    "sha256_vs_manifeste": vs,
                    "nan": nan,
                    "inf": inf,
                    "hors_0_1": hors,
                    "min": fmt(mini, 9) if mini != float("inf") else "",
                    "max": fmt(maxi, 9) if maxi != float("-inf") else "",
                    "duree_s": f"{time.time() - debut_t:.2f}",
                    "statut": statut,
                    "detail": detail,
                    "utc": iso(utc_maintenant()),
                }
            )
            print(f"  {p['patient_id']} {nom_dose} {statut} {sha[:12]}…", flush=True)
    colonnes = [
        "patient", "dose", "chemin", "n_coupes", "taille", "octets_lus", "sha256", "sha256_vs_manifeste",
        "nan", "inf", "hors_0_1", "min", "max", "duree_s", "statut", "detail", "utc",
    ]
    ecrire_csv(FICHIER_INTEGRALE, colonnes, lignes)
    return lignes


# --------------------------------------------------------------------------- mode --statistiques

def indices_echantillon(n):
    """Début, milieu, fin du volume, à 10 %, 50 % et 90 % de N pour éviter les coupes d'extrémité."""
    return sorted({n // 10, n // 2, n - 1 - n // 10})


def lire_csv(chemin):
    if not Path(chemin).is_file():
        return []
    with open(chemin, encoding="utf-8-sig", newline="") as fichier:
        return list(csv.DictReader(fichier))


def fermer(tableau):
    mapping = getattr(tableau, "_mmap", None)
    if mapping is not None:
        mapping.close()


def mesurer(np, psnr_fn, ssim_fn, x, y):
    diff = y - x
    mse = float(np.mean(diff ** 2))
    psnr = float(psnr_fn(x, y, data_range=DATA_RANGE))
    psnr_formule = float("inf") if mse == 0.0 else float(10.0 * np.log10(DATA_RANGE ** 2 / mse))
    return {
        "moyenne_y_moins_x": float(np.mean(diff)),
        "ecart_type_y_moins_x": float(np.std(diff)),
        "rmse": float(np.sqrt(mse)),
        "rmse_hu": float(np.sqrt(mse)) * 2000.0,
        "psnr": psnr,
        "psnr_formule": psnr_formule,
        "ssim": float(ssim_fn(x, y, data_range=DATA_RANGE)),
        "y_min": float(y.min()),
        "y_max": float(y.max()),
        "y_fini": bool(np.isfinite(y).all()),
    }


def statistiques(patients, horodatage):
    import numpy as np
    from skimage.metrics import peak_signal_noise_ratio, structural_similarity

    termines = [p for p in patients if p["statut"] == "terminé"]
    lignes = []
    for p in termines:
        n = int(p["n_coupes_attendu"])
        x_mm = np.load(p["chemin_x"], mmap_mode="r")
        y_mm = {d: np.load(p[f"chemin_y_{d}"], mmap_mode="r") for d, _c, _n in DOSES}
        try:
            if tuple(x_mm.shape) != (n, 256, 256) or any(tuple(v.shape) != (n, 256, 256) for v in y_mm.values()):
                raise SystemExit(f"STOP forme inattendue pour {p['patient_id']}")
            for index in indices_echantillon(n):
                x = np.array(x_mm[index], dtype=np.float64)
                fraction_air = float(np.mean(x == 0.0))
                for nom_dose, code, n0 in DOSES:
                    y = np.array(y_mm[nom_dose][index], dtype=np.float64)
                    m = mesurer(np, peak_signal_noise_ratio, structural_similarity, x, y)
                    lignes.append(
                        {
                            "patient_id": p["patient_id"],
                            "split": p["split"],
                            "n_coupes": n,
                            "index_dans_npy": index,
                            "position": f"{index / max(n - 1, 1):.2f}",
                            "dose": nom_dose,
                            "dose_code": code,
                            "N0": n0,
                            "pas_cm": p["pas_cm"],
                            "x_moyenne": fmt(float(np.mean(x)), 8),
                            "x_fraction_0": fmt(fraction_air, 6),
                            "moyenne_y_moins_x": fmt(m["moyenne_y_moins_x"], 8),
                            "ecart_type_y_moins_x": fmt(m["ecart_type_y_moins_x"], 8),
                            "rmse": fmt(m["rmse"], 8),
                            "rmse_hu": fmt(m["rmse_hu"], 8),
                            "psnr_db": fmt(m["psnr"], 10),
                            "ssim": fmt(m["ssim"], 10),
                            "y_min": fmt(m["y_min"], 8),
                            "y_max": fmt(m["y_max"], 8),
                            "y_fini": "oui" if m["y_fini"] else "non",
                            "psnr_skimage_egal_formule": "oui" if (
                                not np.isfinite(m["psnr_formule"]) or abs(m["psnr"] - m["psnr_formule"]) <= 1e-6
                            ) else "non",
                            "_m": m,
                        }
                    )
                del x
        finally:
            fermer(x_mm)
            for v in y_mm.values():
                fermer(v)
            del x_mm, y_mm

    # Agrégats par dose et par split.
    agregats = []
    for nom_dose, code, n0 in DOSES:
        for groupe in ("tous",) + NOMS_SPLITS:
            sel = [l["_m"] for l in lignes if l["dose"] == nom_dose and (groupe == "tous" or l["split"] == groupe)]
            if not sel:
                continue
            ligne = {"dose": nom_dose, "N0": n0, "groupe": groupe, "n_coupes_echantillon": len(sel),
                     "n_patients": len({l["patient_id"] for l in lignes if l["dose"] == nom_dose and (groupe == "tous" or l["split"] == groupe)})}
            for cle in ("moyenne_y_moins_x", "ecart_type_y_moins_x", "rmse_hu", "psnr", "ssim"):
                valeurs = np.array([s[cle] for s in sel], dtype=np.float64)
                ligne[f"{cle}_moyenne"] = fmt(float(valeurs.mean()), 6)
                ligne[f"{cle}_et"] = fmt(float(valeurs.std(ddof=1)) if valeurs.size > 1 else 0.0, 6)
                ligne[f"{cle}_mediane"] = fmt(float(np.median(valeurs)), 6)
                ligne[f"{cle}_min"] = fmt(float(valeurs.min()), 6)
                ligne[f"{cle}_max"] = fmt(float(valeurs.max()), 6)
            agregats.append(ligne)

    # Pilote : bit à bit contre la génération complète, et métriques recalculées sur y float32 stocké.
    pilote = lire_csv(PILOTE / "index_pilote.csv")
    statut_par_patient = {p["patient_id"]: p for p in patients}
    comparaisons = []
    for ligne in pilote:
        if ligne.get("cas") not in ("dose_25", "dose_10"):
            continue
        patient = ligne["patient_id"]
        index = int(ligne["index_dans_npy"])
        nom_dose = "dose25" if ligne["cas"] == "dose_25" else "dose10"
        info = statut_par_patient.get(patient)
        resultat = {
            "patient_id": patient,
            "index_dans_npy": index,
            "dose": nom_dose,
            "chemin_pilote": ligne.get("chemin_y", ""),
            "psnr_pilote_csv": ligne.get("psnr", ""),
            "ssim_pilote_csv": ligne.get("ssim", ""),
            "statut_patient": info["statut"] if info else "inconnu",
        }
        if not info or info["statut"] != "terminé":
            resultat["bit_a_bit"] = "non comparable (patient non terminé)"
            comparaisons.append(resultat)
            continue
        coupe_pilote = np.load(ligne["chemin_y"])
        volume = np.load(info[f"chemin_y_{nom_dose}"], mmap_mode="r")
        x_mm = np.load(info["chemin_x"], mmap_mode="r")
        try:
            coupe_gen = np.array(volume[index])
            x = np.array(x_mm[index], dtype=np.float64)
        finally:
            fermer(volume)
            fermer(x_mm)
            del volume, x_mm
        egal = coupe_pilote.dtype == coupe_gen.dtype and coupe_pilote.shape == coupe_gen.shape and coupe_pilote.tobytes() == coupe_gen.tobytes()
        m = mesurer(np, peak_signal_noise_ratio, structural_similarity, x, coupe_gen.astype(np.float64))
        resultat.update(
            {
                "bit_a_bit": "identique" if egal else "DIFFÉRENT",
                "ecart_max_abs": fmt(float(np.max(np.abs(coupe_pilote.astype(np.float64) - coupe_gen.astype(np.float64)))), 6),
                "psnr_y_float32_stocke": fmt(m["psnr"], 12),
                "ssim_y_float32_stocke": fmt(m["ssim"], 12),
                "ecart_psnr_vs_csv": fmt(m["psnr"] - float(ligne["psnr"]), 3),
                "ecart_ssim_vs_csv": fmt(m["ssim"] - float(ligne["ssim"]), 3),
            }
        )
        comparaisons.append(resultat)

    colonnes = [
        "patient_id", "split", "n_coupes", "index_dans_npy", "position", "dose", "dose_code", "N0", "pas_cm",
        "x_moyenne", "x_fraction_0", "moyenne_y_moins_x", "ecart_type_y_moins_x", "rmse", "rmse_hu",
        "psnr_db", "ssim", "y_min", "y_max", "y_fini", "psnr_skimage_egal_formule",
    ]
    ecrire_csv(FICHIER_STATS_CSV, colonnes, lignes)
    colonnes_ag = ["dose", "N0", "groupe", "n_patients", "n_coupes_echantillon"]
    for cle in ("moyenne_y_moins_x", "ecart_type_y_moins_x", "rmse_hu", "psnr", "ssim"):
        colonnes_ag += [f"{cle}_moyenne", f"{cle}_et", f"{cle}_mediane", f"{cle}_min", f"{cle}_max"]
    ecrire_csv(FICHIER_STATS_AGREGE, colonnes_ag, agregats)
    ecrire_csv(
        FICHIER_PILOTE_CSV,
        [
            "patient_id", "index_dans_npy", "dose", "statut_patient", "bit_a_bit", "ecart_max_abs",
            "psnr_pilote_csv", "psnr_y_float32_stocke", "ecart_psnr_vs_csv",
            "ssim_pilote_csv", "ssim_y_float32_stocke", "ecart_ssim_vs_csv", "chemin_pilote",
        ],
        comparaisons,
    )
    sources = ecrire_sources(pilote)
    ecrire_statistiques_md(lignes, agregats, comparaisons, pilote, sources, horodatage, len(termines))
    return lignes, agregats, comparaisons


def ecrire_sources(pilote):
    lignes = []
    for ligne in lire_csv(PROTOTYPE / "metriques.csv"):
        lignes.append(
            {
                "source": "prototype_C219_slice172/metriques.csv",
                "patient_id": "C219",
                "index_dans_npy": 172,
                "cas": ligne["cas"],
                "N0": ligne.get("N0", ""),
                "psnr_db": ligne["psnr"],
                "ssim": ligne["ssim"],
                "rmse": ligne["rmse"],
                "rmse_hu": ligne["rmse_hu"],
                "correlation": ligne.get("correlation", ""),
                "biais_moyen": ligne.get("biais_moyen", ""),
                "pct_counts_egal_0": ligne.get("pct_counts_egal_0", ""),
            }
        )
    for ligne in pilote:
        lignes.append(
            {
                "source": "pilote/index_pilote.csv",
                "patient_id": ligne["patient_id"],
                "index_dans_npy": ligne["index_dans_npy"],
                "cas": ligne["cas"],
                "N0": ligne.get("N0", ""),
                "psnr_db": ligne["psnr"],
                "ssim": ligne["ssim"],
                "rmse": ligne["rmse"],
                "rmse_hu": ligne["rmse_hu"],
                "pct_counts_egal_0": ligne.get("pct_counts_egal_0", ""),
            }
        )
    colonnes = ["source", "patient_id", "index_dans_npy", "cas", "N0", "psnr_db", "ssim", "rmse", "rmse_hu",
                "correlation", "biais_moyen", "pct_counts_egal_0"]
    ecrire_csv(FICHIER_SOURCES_CSV, colonnes, lignes)
    return lignes


def ecrire_statistiques_md(lignes, agregats, comparaisons, pilote, sources, horodatage, n_patients):
    proto = [s for s in sources if s["source"].startswith("prototype")]
    pil = [s for s in sources if s["source"].startswith("pilote")]
    t_proto = table_md(
        ["Cas", "N0", "PSNR (dB)", "SSIM", "RMSE", "RMSE fenêtre (HU)", "Corrélation", "Comptes nuls (%)"],
        [[s["cas"], s["N0"], s["psnr_db"], s["ssim"], s["rmse"], s["rmse_hu"], s["correlation"], s["pct_counts_egal_0"]] for s in proto],
    )
    t_pil = table_md(
        ["Patient", "Index", "Cas", "N0", "PSNR (dB)", "SSIM", "RMSE", "RMSE fenêtre (HU)", "Comptes nuls (%)"],
        [[s["patient_id"], s["index_dans_npy"], s["cas"], s["N0"], s["psnr_db"], s["ssim"], s["rmse"], s["rmse_hu"], s["pct_counts_egal_0"]] for s in pil],
    )
    t_ag = table_md(
        ["Dose", "N0", "Groupe", "Patients", "Coupes", "moy(y−x) moyenne", "σ(y−x) moyenne ± ET", "RMSE fenêtre HU (moy.)",
         "PSNR dB moy. ± ET", "PSNR médiane [min ; max]", "SSIM moy. ± ET", "SSIM médiane [min ; max]"],
        [
            [
                a["dose"], a["N0"], a["groupe"], a["n_patients"], a["n_coupes_echantillon"],
                a["moyenne_y_moins_x_moyenne"],
                f"{a['ecart_type_y_moins_x_moyenne']} ± {a['ecart_type_y_moins_x_et']}",
                a["rmse_hu_moyenne"],
                f"{a['psnr_moyenne']} ± {a['psnr_et']}",
                f"{a['psnr_mediane']} [{a['psnr_min']} ; {a['psnr_max']}]",
                f"{a['ssim_moyenne']} ± {a['ssim_et']}",
                f"{a['ssim_mediane']} [{a['ssim_min']} ; {a['ssim_max']}]",
            ]
            for a in agregats
        ],
    )
    t_det = table_md(
        ["Patient", "Split", "Index", "Pos.", "Dose", "frac. x=0", "moy(y−x)", "σ(y−x)", "PSNR (dB)", "SSIM"],
        [
            [l["patient_id"], l["split"], l["index_dans_npy"], l["position"], l["dose"], l["x_fraction_0"],
             l["moyenne_y_moins_x"], l["ecart_type_y_moins_x"], fmt(l["_m"]["psnr"], 6), fmt(l["_m"]["ssim"], 6)]
            for l in lignes
        ],
    )
    t_cmp = table_md(
        ["Patient", "Index", "Dose", "Statut patient", "Pilote vs génération", "PSNR pilote (CSV)", "PSNR sur y stocké", "Écart PSNR", "Écart SSIM"],
        [
            [c["patient_id"], c["index_dans_npy"], c["dose"], c["statut_patient"], c["bit_a_bit"], c["psnr_pilote_csv"],
             c.get("psnr_y_float32_stocke", ""), c.get("ecart_psnr_vs_csv", ""), c.get("ecart_ssim_vs_csv", "")]
            for c in comparaisons
        ],
    )
    n_coupes = len({(l["patient_id"], l["index_dans_npy"]) for l in lignes})
    texte = f"""# Statistiques de bruit — Partie B

Produit par `construire_livrables.py --statistiques` le **{iso(horodatage)}** (UTC). Lecture seule.
**Génération en cours** : ces chiffres ne portent pas sur la cohorte complète.

## 1. Ce qui est disponible, et où

| Source | Contenu | Statut |
| --- | --- | --- |
| `prototype_C219_slice172/metriques.csv` | PSNR, SSIM, RMSE, corrélation, biais, comptes nuls, lambda — C219 index 172, sans bruit / dose 25 / dose 10 | disponible, recopié (section 2) |
| `pilote/index_pilote.csv` | PSNR, SSIM, RMSE, comptes nuls — 6 coupes (C219 i172, C219 i0, C238 i114, C001 i157, C095 i161, C009 i140), sans bruit / dose 25 / dose 10 | disponible, recopié (section 3) |
| `paires/index.csv` | une ligne par coupe : graines, N0, pas_cm, chemins | **aucune métrique** (pas de colonne PSNR/SSIM) |
| `paires/etats_patients/*.json` | `termine`, `n_coupes`, `split`, `schema`, chemins | **aucune métrique** |
| `paires/bilan_patients.csv`, `etat_generation.json` | comptes et tailles | **aucune métrique** |
| `notebooks/Partie_B_Simulation_CT.ipynb` | relit `metriques.csv` du prototype (audit scientifique, § 2) | rien de plus que le prototype |

Dans la génération complète, `simuler_coupe` calcule PSNR, SSIM, RMSE (contre x, `data_range` = 1) pour chaque coupe et chaque dose,
mais ces valeurs ne sont **pas sauvegardées** (`enregistrer_index_complet` n'écrit pas de métriques). Ne sont donc **pas disponibles**
pour les coupes générées : PSNR/SSIM/RMSE calculés en mémoire, métriques de la reconstruction sans bruit (non sauvegardée),
corrélation centrée, écart absolu moyen, comptes nuls avant plancher, fractions clippées.

## 2. Prototype C219, index 172 (recopié de `metriques.csv`)

{t_proto}

## 3. Pilote, 6 coupes (recopié de `pilote/index_pilote.csv`)

{t_pil}

## 4. Échantillon léger recalculé sur les volumes générés

Méthode : au plus 3 coupes par patient **terminé** (index N//10, N//2, N−1−N//10, soit environ 10 %, 50 % et 90 % du volume),
lues par `np.load(mmap_mode="r")` dans `y\\dose25`, `y\\dose10` et le volume propre x de la Partie A
(`data\\processed\\<patient>.npy`, même chemin que `generer_paires.py`). Aucun Radon, aucune FBP.
Grandeurs, en espace normalisé [0, 1] : moyenne et écart-type (σ, ddof = 0) de y − x sur les 65 536 pixels, RMSE,
RMSE fenêtre = RMSE × 2000 (comme dans le code), PSNR et SSIM de `skimage.metrics` avec `data_range` = 1
(mêmes appels que `metriques` de `generer_paires.py`, référence x, estimation y). y est relu en float32 tel que stocké,
converti en float64 ; le générateur, lui, mesurait l'image float64 avant le cast : l'écart attendu est négligeable (mesuré au § 5).

**Taille de l'échantillon : {n_coupes} coupes de {n_patients} patients terminés, × 2 doses = {len(lignes)} mesures.**
C'est un échantillon, pas la cohorte. Les coupes d'extrémité très riches en air donnent des PSNR bas (voir le pilote, C219 index 0).

### 4.1 Agrégats (moyenne ± écart-type entre coupes, ddof = 1)

{t_ag}

### 4.2 Détail par coupe

Fichier complet : `{FICHIER_STATS_CSV}` (agrégats : `{FICHIER_STATS_AGREGE}`).

{t_det}

## 5. Reproductibilité : pilote contre génération complète

Pour chaque coupe bruitée du pilote dont le patient est terminé, la coupe de `pilote\\coupes\\` est comparée octet par octet
à la même coupe du volume généré, et PSNR/SSIM sont recalculés sur le y stocké pour les comparer au CSV du pilote.

{t_cmp}

Fichier : `{FICHIER_PILOTE_CSV}`.
"""
    return ecrire_texte(FICHIER_STATS_MD, texte)


def bloc_statistiques_resume():
    agregats = lire_csv(chemin_sortie(FICHIER_STATS_AGREGE))
    comparaisons = lire_csv(chemin_sortie(FICHIER_PILOTE_CSV))
    if not agregats:
        return "Statistiques d'échantillon non encore calculées (lancer `construire_livrables.py --statistiques`).\n"
    stats_md = chemin_sortie(FICHIER_STATS_MD)
    date = ""
    if stats_md.is_file():
        for ligne in stats_md.read_text(encoding="utf-8").splitlines():
            if "Produit par" in ligne:
                date = ligne
                break
    tous = [a for a in agregats if a["groupe"] == "tous"]
    t = table_md(
        ["Dose", "N0", "Patients", "Coupes", "σ(y−x) moyenne", "PSNR dB moy. ± ET", "PSNR [min ; max]", "SSIM moy. ± ET", "SSIM [min ; max]"],
        [
            [a["dose"], a["N0"], a["n_patients"], a["n_coupes_echantillon"], a["ecart_type_y_moins_x_moyenne"],
             f"{a['psnr_moyenne']} ± {a['psnr_et']}", f"[{a['psnr_min']} ; {a['psnr_max']}]",
             f"{a['ssim_moyenne']} ± {a['ssim_et']}", f"[{a['ssim_min']} ; {a['ssim_max']}]"]
            for a in tous
        ],
    )
    comparables = [c for c in comparaisons if c.get("bit_a_bit") in ("identique", "DIFFÉRENT")]
    identiques = sum(1 for c in comparables if c["bit_a_bit"] == "identique")
    return (
        f"{date.replace('Produit par', 'Calculé par').strip()}\n\n"
        "Échantillon léger (au plus 3 coupes par patient terminé, détail et méthode dans `statistiques_bruit.md`) :\n\n"
        f"{t}\n\n"
        f"Pilote contre génération complète : **{identiques} / {len(comparables)}** coupes bruitées comparables identiques octet par octet "
        f"(`{FICHIER_PILOTE_CSV}`).\n"
    )


# --------------------------------------------------------------------------- principal

def main(argv=None):
    parser = argparse.ArgumentParser(description="Livrables Partie B (lecture seule hors livrables).")
    parser.add_argument("--statistiques", action="store_true", help="échantillon léger de statistiques de bruit")
    parser.add_argument("--complet", action="store_true", help="vérification intégrale SHA-256/NaN/Inf/[0,1] (long)")
    args = parser.parse_args(argv)
    baisser_priorite()
    horodatage = utc_maintenant()
    print(f"construire_livrables {iso(horodatage)} statistiques={args.statistiques} complet={args.complet}", flush=True)

    patients, etat_gen = construire_etat()
    resume = resumer(patients)
    generateurs, erreur_proc = processus_generateurs()
    if erreur_proc:
        print(erreur_proc, flush=True)

    ecrire_index(patients)
    ecrire_bilan(patients, resume, horodatage, generateurs, etat_gen)

    if args.complet:
        print("Vérification intégrale…", flush=True)
        verifier_integralement(patients, horodatage)
    integrale = lire_integrale_existante()
    ecrire_validation(patients, horodatage, integrale)

    if args.statistiques:
        print("Statistiques d'échantillon…", flush=True)
        statistiques(patients, horodatage)

    resume_json = {
        "utc": iso(horodatage),
        "generation_en_cours": resume["total"]["statuts"]["terminé"] < resume["total"]["admissibles"]
        or resume["total"]["statuts"]["en cours"] > 0,
        "processus_generateurs": generateurs,
        "resume": resume,
        "patients": {p["patient_id"]: {"split": p["split"], "statut": p["statut"], "n": p["n_coupes_attendu"], "detail": p["detail"]} for p in patients},
    }
    ecrire_texte(FICHIER_RESUME, json.dumps(resume_json, ensure_ascii=False, indent=2) + "\n")

    maj_marqueurs(FICHIER_RAPPORT, "ETAT_GENERATION", bloc_tableau_etat(resume, horodatage, generateurs))
    maj_marqueurs(FICHIER_RAPPORT, "VALIDATION_FICHIERS", bloc_validation_resume(patients, integrale))
    maj_marqueurs(FICHIER_RAPPORT, "STATISTIQUES_ECHANTILLON", bloc_statistiques_resume())

    total = resume["total"]
    print(
        f"terminés {total['statuts']['terminé']}/{total['admissibles']} admissibles ({total['patients']} cohorte) ; "
        f"en cours {total['statuts']['en cours']} ; en attente {total['statuts']['en attente']} ; "
        f"exclus {total['statuts']['exclu']} ; échecs {total['statuts']['échec']} ; "
        f"coupes {total['coupes_generees']}/{total['coupes_admissibles']} admissibles ({total['coupes_total']} total)",
        flush=True,
    )


if __name__ == "__main__":
    main()
