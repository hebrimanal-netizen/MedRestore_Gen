# -*- coding: utf-8 -*-
"""Échantillon de 100 coupes par patient restant. N'écrit jamais dans paires/y.

Ce n'est pas un volume complet. Chaque patient restant a ses propres indices,
indices = unique(round(linspace(0, N-1, 100))), indices originaux de la Partie A.
K, le nombre de coupes acceptées, peut être inférieur à 100. K n'est pas N.

Chaque coupe acceptée est écrite tout de suite dans un NPY ``.encours-{pid}``,
hors du ``.npy`` final. Ce final n'existe qu'après les 100 candidates, et
seulement avec la forme (K, 256, 256). Environ 4,2 Mo ne sont pas récupérés :
les libérer exigerait d'effacer le sinogramme dans ``simuler_coupe``, donc de
modifier ``generer_paires.py``.

Lancement :
    python F:\\MedRestore_Gen\\medrestore\\generer_echantillon_100.py --manifeste
    python F:\\MedRestore_Gen\\medrestore\\generer_echantillon_100.py --generer

--generer refuse de démarrer si le disque, la RAM, la batterie ou les
événements USB/NTFS ne passent pas les seuils. Il n'appelle pas generer_paires
en processus, et ne modifie pas ce module.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
TEMP = RACINE / "temp"
PROCESSED = RACINE / "data" / "processed"
PAIRES = RACINE / "outputs" / "partie_b" / "paires"
SOURCE = RACINE / "medrestore" / "generer_paires.py"
DEST = RACINE / "outputs" / "partie_b" / "echantillon_100"
ETAT = PAIRES / "etat_generation.json"

SHA_SOURCE = "3503451BB55B5E96740C40E6B969FE626EEDF7867C4F747A61B31D72E967E6FB"
EXCLU = "C158"
DOSES = ((25, 6750), (10, 2700))
SEUIL_F_RESERVE = 10_000_000_000
SEUIL_F_MARGE = 14_000_000_000
SEUIL_F_ARRET = 12_000_000_000
SEUIL_RAM = int(1.6 * 1024**3)
ATTENDU_SELECTION = 6400
ATTENDU_RESTANTS = 64
ATTENDU_COMPLETS = 34
CAPACITE_CANDIDATS = 100
# 256 * 256 * 4. Volume publié : K * 262144 + 128, jamais (100, ...) si K < 100.
OCTETS_PIXELS_COUPE = 262144
OCTETS_ENTETE_NPY = 128

COLONNES_SELECTION = (
    "patient_id",
    "split",
    "nombre_total_coupes",
    "nombre_selectionne",
    "indice_original",
    "statut_controle",
    "motif",
)
COLONNES_PAIRES = (
    "patient_id",
    "split",
    "nombre_total_coupes",
    "nombre_selectionne",
    "indice_original",
    "dose",
    "N0",
    "statut",
    "chemin",
    "checksum_sha256",
    "shape",
)
COLONNES_BILAN = (
    "patient_id",
    "split",
    "nombre_total_coupes",
    "nombre_selectionne",
    "nombre_acceptees",
    "nombre_rejetees",
    "doses_ecrites",
    "chemin_dose25",
    "chemin_dose10",
    "note",
)

STATUTS_NON_CANDIDATS = frozenset({"volume_complet_conserve", "exclu_en_attente"})


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def poser_environnement():
    """Caches sur F:\\MedRestore_Gen\\temp, avant numpy."""
    TEMP.mkdir(parents=True, exist_ok=True)
    os.chdir(RACINE)
    for nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR"):
        os.environ[nom] = str(TEMP)
    os.environ["MPLBACKEND"] = "Agg"
    os.environ["PYTHONPYCACHEPREFIX"] = str(TEMP / "pycache")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    for nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR"):
        valeur = Path(os.environ[nom])
        if valeur.drive.upper() != "F:":
            raise SystemExit(f"STOP {nom} hors de F: : {valeur}")


def sha256_fichier(chemin):
    digest = hashlib.sha256()
    with Path(chemin).open("rb") as fichier:
        for bloc in iter(lambda: fichier.read(1024 * 1024), b""):
            digest.update(bloc)
    return digest.hexdigest().upper()


def verifier_source_intact():
    if not SOURCE.is_file():
        raise SystemExit(f"STOP source absente : {SOURCE}")
    lu = sha256_fichier(SOURCE)
    if lu != SHA_SOURCE:
        raise SystemExit(f"STOP SHA generer_paires.py {lu} ≠ {SHA_SOURCE}")
    return lu


def charger_protocole():
    """Charge generer_paires.py sans passer par medrestore/__init__.py."""
    spec = importlib.util.spec_from_file_location("generer_paires_protocole", SOURCE)
    if spec is None or spec.loader is None:
        raise SystemExit("STOP import de generer_paires impossible")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def processus_python():
    code = r"""
Get-CimInstance Win32_Process |
  Where-Object { $_.Name -match '^python' } |
  ForEach-Object { '{0}`t{1}' -f $_.ProcessId, $_.CommandLine }
"""
    resultat = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "-"],
        input=code,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    lignes = []
    for brut in (resultat.stdout or "").splitlines():
        if "`t" in brut or "\t" in brut:
            sep = "\t" if "\t" in brut else "`t"
            pid_texte, commande = brut.split(sep, 1)
            if pid_texte.strip().isdigit():
                lignes.append((int(pid_texte.strip()), commande))
    return lignes


def generer_paires_deja_lance():
    for pid, commande in processus_python():
        texte = commande or ""
        if "generer_paires.py" in texte or "generer_paires_parallele.py" in texte:
            return pid, texte
    return None


def echantillon_deja_lance():
    moi = os.getpid()
    for pid, commande in processus_python():
        if pid == moi:
            continue
        if "generer_echantillon_100.py" in (commande or ""):
            return pid, commande
    return None


def exiger_echantillon(chemin):
    chemin = Path(chemin).resolve()
    base = DEST.resolve()
    if chemin != base and base not in chemin.parents:
        raise SystemExit(f"STOP sortie hors echantillon : {chemin}")
    paires = PAIRES.resolve()
    data = (RACINE / "data").resolve()
    for zone in (paires, data, SOURCE.resolve()):
        if chemin == zone or zone in chemin.parents:
            raise SystemExit(f"STOP écriture interdite : {chemin}")
    if chemin.drive.upper() != "F:":
        raise SystemExit(f"STOP sortie hors de F: : {chemin}")
    return chemin


def ecrire_texte(chemin, texte):
    chemin = exiger_echantillon(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + f".encours-{os.getpid()}")
    temporaire.write_text(texte, encoding="utf-8", newline="\n")
    os.replace(temporaire, chemin)


def ecrire_csv(chemin, colonnes, lignes):
    chemin = exiger_echantillon(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + f".encours-{os.getpid()}")
    with temporaire.open("w", encoding="utf-8", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=list(colonnes), lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for ligne in lignes:
            writer.writerow({cle: ligne.get(cle, "") for cle in colonnes})
    os.replace(temporaire, chemin)


def lire_csv(chemin):
    with Path(chemin).open(encoding="utf-8", newline="") as fichier:
        return list(csv.DictReader(fichier))


def journaliser(message):
    print(message, flush=True)
    chemin = DEST / "journal.md"
    DEST.mkdir(parents=True, exist_ok=True)
    with exiger_echantillon(chemin).open("a", encoding="utf-8", newline="\n") as fichier:
        fichier.write(message.rstrip() + "\n")


def n_meta_et_partition(patient):
    chemin = PROCESSED / f"{patient}.meta.json"
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    if isinstance(brut.get("stats"), dict) and "coupes_enregistrees" in brut["stats"]:
        return int(brut["stats"]["coupes_enregistrees"]), brut["stats"].get("partition")
    if "coupes_enregistrees" in brut:
        return int(brut["coupes_enregistrees"]), brut.get("partition")
    raise SystemExit(f"STOP méta sans coupes_enregistrees : {patient}")


def n_entete(gp, patient):
    entete = gp.lire_entete_npy(PROCESSED / f"{patient}.npy")
    if entete["descr"] not in ("<f4", "|f4"):
        raise SystemExit(f"STOP dtype NPY {entete['descr']} pour {patient}")
    forme = entete["shape"]
    if len(forme) != 3 or forme[1:] != (256, 256):
        raise SystemExit(f"STOP forme NPY {forme} pour {patient}")
    return int(forme[0])


def noms_npy(dossier):
    if not dossier.is_dir():
        raise SystemExit(f"STOP dossier absent : {dossier}")
    return {chemin.stem for chemin in dossier.glob("*.npy") if chemin.is_file()}


def classer_patients(gp):
    affectation = gp.charger_splits()
    processed = sorted(chemin.stem for chemin in PROCESSED.glob("*.npy") if chemin.is_file())
    if len(processed) != 99:
        raise SystemExit(f"STOP {len(processed)} volumes Partie A, 99 attendus")
    if len(affectation) != 99 or set(affectation) != set(processed):
        raise SystemExit("STOP les splits et data/processed ne décrivent pas les mêmes 99 patients")
    dose25 = noms_npy(PAIRES / "y" / "dose25")
    dose10 = noms_npy(PAIRES / "y" / "dose10")
    if dose25 != dose10:
        raise SystemExit(
            "STOP dose25 et dose10 n'ont pas les mêmes npy finaux : "
            f"seulement25={sorted(dose25 - dose10)} seulement10={sorted(dose10 - dose25)}"
        )
    if len(dose25) != ATTENDU_COMPLETS:
        raise SystemExit(f"STOP {len(dose25)} patients complets, {ATTENDU_COMPLETS} attendus")
    if EXCLU in dose25:
        raise SystemExit("STOP C158 a un npy final, le classement est à revoir")
    etat = json.loads(ETAT.read_text(encoding="utf-8"))
    statut_c158 = etat.get("patients_exclus_en_attente", {}).get(EXCLU, {}).get("statut")
    if statut_c158 != "EXCLU_EN_ATTENTE":
        raise SystemExit(f"STOP statut C158 inattendu : {statut_c158}")
    if EXCLU not in processed:
        raise SystemExit("STOP C158 absent de la Partie A")
    restants = [patient for patient in processed if patient not in dose25 and patient != EXCLU]
    if len(restants) != ATTENDU_RESTANTS:
        raise SystemExit(f"STOP {len(restants)} patients restants, {ATTENDU_RESTANTS} attendus")
    if set(restants) & dose25 or EXCLU in restants:
        raise SystemExit("STOP classement patients non disjoint")
    infos = {}
    for patient in processed:
        n_header = n_entete(gp, patient)
        n_json, partition = n_meta_et_partition(patient)
        split = affectation[patient]
        if n_header != n_json:
            raise SystemExit(f"STOP N en-tête {n_header} ≠ méta {n_json} pour {patient}")
        if partition != split:
            raise SystemExit(f"STOP partition méta {partition} ≠ split {split} pour {patient}")
        infos[patient] = {"n": n_header, "split": split}
    return sorted(dose25), restants, infos


def indices_patient(np, n):
    """Formule imposée. unique peut retirer un doublon : on ne complète pas."""
    return np.unique(np.round(np.linspace(0, int(n) - 1, 100)).astype(np.int64))


def controler_formule(np):
    indices = indices_patient(np, 257)
    if len(indices) != 100 or int(indices[0]) != 0 or int(indices[-1]) != 256:
        raise SystemExit(f"STOP auto-test N=257 : {len(indices)} indices, bornes {indices[:1]} {indices[-1:]}")


def lignes_selection(np, complets, restants, infos):
    lignes = []
    resume = []
    for patient in restants:
        n = infos[patient]["n"]
        split = infos[patient]["split"]
        indices = indices_patient(np, n)
        k = int(len(indices))
        if k != 100:
            motif = f"linspace a produit {k} indices distincts, pas 100 ; aucun indice ajouté"
        else:
            motif = ""
        if k == 0 or int(indices[0]) < 0 or int(indices[-1]) > n - 1:
            raise SystemExit(f"STOP indices hors volume {patient} N={n}")
        for indice in indices:
            lignes.append(
                {
                    "patient_id": patient,
                    "split": split,
                    "nombre_total_coupes": str(n),
                    "nombre_selectionne": str(k),
                    "indice_original": str(int(indice)),
                    "statut_controle": "en_attente",
                    "motif": motif,
                }
            )
        resume.append({"patient": patient, "n": n, "split": split, "k": k})
    for patient in complets:
        lignes.append(
            {
                "patient_id": patient,
                "split": infos[patient]["split"],
                "nombre_total_coupes": str(infos[patient]["n"]),
                "nombre_selectionne": "0",
                "indice_original": "",
                "statut_controle": "volume_complet_conserve",
                "motif": "deux npy finaux dans paires/y ; aucun fichier échantillon écrit",
            }
        )
    lignes.append(
        {
            "patient_id": EXCLU,
            "split": infos[EXCLU]["split"],
            "nombre_total_coupes": str(infos[EXCLU]["n"]),
            "nombre_selectionne": "0",
            "indice_original": "",
            "statut_controle": "exclu_en_attente",
            "motif": "EXCLU_EN_ATTENTE ; rien généré",
        }
    )
    return lignes, resume


def selection_deja_exacte(np, restants, infos):
    chemin = DEST / "manifeste_selection.csv"
    if not chemin.is_file():
        return False
    lignes = lire_csv(chemin)
    candidats = [ligne for ligne in lignes if ligne.get("statut_controle") not in STATUTS_NON_CANDIDATS]
    if len(candidats) != ATTENDU_SELECTION:
        return False
    par_patient = {}
    for ligne in candidats:
        par_patient.setdefault(ligne["patient_id"], []).append(int(ligne["indice_original"]))
    if set(par_patient) != set(restants):
        return False
    for patient in restants:
        attendu = [int(v) for v in indices_patient(np, infos[patient]["n"])]
        if par_patient[patient] != attendu:
            return False
    return True


def compter_statuts(lignes, patient):
    acceptees = rejetees = attente = 0
    for ligne in lignes:
        if ligne["patient_id"] != patient or ligne["statut_controle"] in STATUTS_NON_CANDIDATS:
            continue
        statut = ligne["statut_controle"]
        if statut == "acceptee":
            acceptees += 1
        elif statut == "rejetee":
            rejetees += 1
        elif statut == "en_attente":
            attente += 1
    return acceptees, rejetees, attente


def chemins_doses(patient):
    return {dose: DEST / "y" / f"dose{dose}" / f"{patient}.npy" for dose, _n0 in DOSES}


def ecrire_bilan(restants, infos, selection):
    lignes = []
    somme = 0
    patients_100 = 0
    for patient in restants:
        k = int(infos[patient]["k"]) if "k" in infos[patient] else int(
            next(ligne["nombre_selectionne"] for ligne in selection if ligne["patient_id"] == patient and ligne["indice_original"] != "")
        )
        somme += k
        if k == 100:
            patients_100 += 1
        acceptees, rejetees, _attente = compter_statuts(selection, patient)
        doses = 0
        chemins = {}
        for dose, _n0 in DOSES:
            chemin = chemins_doses(patient)[dose]
            chemins[dose] = str(chemin) if chemin.is_file() else ""
            if chemin.is_file():
                doses += 1
        note = "100 indices distincts" if k == 100 else f"seulement {k} indices distincts, non complété"
        lignes.append(
            {
                "patient_id": patient,
                "split": infos[patient]["split"],
                "nombre_total_coupes": str(infos[patient]["n"]),
                "nombre_selectionne": str(k),
                "nombre_acceptees": str(acceptees),
                "nombre_rejetees": str(rejetees),
                "doses_ecrites": str(doses),
                "chemin_dose25": chemins[25],
                "chemin_dose10": chemins[10],
                "note": note,
            }
        )
    ok = somme == ATTENDU_SELECTION and patients_100 == ATTENDU_RESTANTS
    lignes.append(
        {
            "patient_id": "CONTROLE_SOMME",
            "split": "",
            "nombre_total_coupes": "",
            "nombre_selectionne": str(somme),
            "nombre_acceptees": str(sum(int(ligne["nombre_acceptees"]) for ligne in lignes)),
            "nombre_rejetees": str(sum(int(ligne["nombre_rejetees"]) for ligne in lignes)),
            "doses_ecrites": "",
            "chemin_dose25": "",
            "chemin_dose10": "",
            "note": (
                f"somme des sélectionnées = {somme} ; attendu {ATTENDU_SELECTION} ; "
                f"patients à 100 indices = {patients_100}/{ATTENDU_RESTANTS} ; "
                + ("OK" if ok else "ECART documenté, aucun indice ajouté")
            ),
        }
    )
    ecrire_csv(DEST / "bilan_par_patient.csv", COLONNES_BILAN, lignes)
    return somme, patients_100, ok


def mesurer_machine():
    code = r"""
$ErrorActionPreference = 'Continue'
$os = Get-CimInstance Win32_OperatingSystem
$bat = @(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1)
$vol = Get-Volume -DriveLetter F
$fvol = Get-CimInstance Win32_Volume | Where-Object { $_.DriveLetter -eq 'F:' } | Select-Object -First 1
Write-Output ('RAM_FREE_BYTES=' + [int64]($os.FreePhysicalMemory * 1024))
if ($bat) { Write-Output ('BATTERY=' + $bat.BatteryStatus) } else { Write-Output 'BATTERY=' }
Write-Output ('F_HEALTH=' + $vol.HealthStatus)
Write-Output ('F_OP=' + $vol.OperationalStatus)
Write-Output ('F_FREE_VOL=' + [int64]$vol.SizeRemaining)
Write-Output ('F_GUID=' + $fvol.DeviceID)
function Compte($provider, $ids, $minutes) {
  $start = (Get-Date).AddMinutes(-$minutes)
  try {
    $e = @(Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName=$provider; Id=$ids; StartTime=$start} -ErrorAction Stop)
    $tri = $e | Sort-Object TimeCreated -Descending | Select-Object -First 1
    '{0}|{1}|{2}' -f $e.Count, $tri.TimeCreated.ToString('o'), $tri.Id
  } catch { '0||' + ($_.Exception.Message -replace '\s+',' ') }
}
foreach ($spec in @(
  @{n='UASPStor'; id=@(129)},
  @{n='disk'; id=@(11,51,153,157)},
  @{n='Microsoft-Windows-Ntfs'; id=@(7,50,55,140)},
  @{n='Ntfs'; id=@(7,50,55,140)},
  @{n='partmgr'; id=@(1006)}
)) {
  Write-Output ('EV30|' + $spec.n + '|' + (Compte $spec.n $spec.id 30))
  Write-Output ('EV2880|' + $spec.n + '|' + (Compte $spec.n $spec.id 2880))
}
try {
  $p = @(Get-WinEvent -FilterHashtable @{LogName='System'; Id=1006; StartTime=(Get-Date).AddMinutes(-30)} -ErrorAction Stop)
  $t = ($p | Sort-Object TimeCreated -Descending | Select-Object -First 1).TimeCreated.ToString('o')
  Write-Output ('EV30|Partition1006|' + $p.Count + '|' + $t + '|1006')
} catch { Write-Output 'EV30|Partition1006|0||' }
try {
  $n7 = Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Ntfs'; Id=7; StartTime=(Get-Date).AddDays(-2)} -MaxEvents 1 -ErrorAction Stop
  $msg = ($n7.Message -replace '\s+', ' ')
  if ($msg.Length -gt 360) { $msg = $msg.Substring(0, 360) }
  Write-Output ('NTFS7_TIME=' + $n7.TimeCreated.ToString('o'))
  Write-Output ('NTFS7_MSG=' + $msg)
} catch { Write-Output ('NTFS7_TIME=ERR ' + ($_.Exception.Message -replace '\s+',' ')); Write-Output 'NTFS7_MSG=' }
"""
    TEMP.mkdir(parents=True, exist_ok=True)
    script = TEMP / "mesurer_echantillon.ps1"
    script.write_text(code, encoding="utf-8-sig")
    try:
        resultat = subprocess.run(
            ["powershell", "-NoProfile", "-File", str(script)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            check=False,
        )
    except subprocess.TimeoutExpired as erreur:
        return {
            "events": [],
            "BATTERY": "",
            "RAM_FREE_BYTES": "0",
            "F_HEALTH": "",
            "F_OP": "",
            "timeout": str(erreur),
        }
    mesures = {"stdout": resultat.stdout or "", "stderr": resultat.stderr or "", "code": resultat.returncode}
    for ligne in mesures["stdout"].splitlines():
        if "=" in ligne and not ligne.startswith("EV"):
            cle, valeur = ligne.split("=", 1)
            mesures[cle.strip()] = valeur.strip()
        elif ligne.startswith("EV30|") or ligne.startswith("EV2880|"):
            mesures.setdefault("events", []).append(ligne.strip())
    return mesures


def portes(mesures, libre_f):
    raisons = []
    evenements_30 = []
    dernier = ""
    for ligne in mesures.get("events", []):
        morceaux = ligne.split("|")
        if len(morceaux) < 4:
            continue
        fenetre, nom, compte = morceaux[0], morceaux[1], morceaux[2]
        quand = morceaux[3] if len(morceaux) > 3 else ""
        if fenetre == "EV30" and compte.isdigit() and int(compte) > 0:
            evenements_30.append(f"{nom} x{compte} à {quand}")
            if quand > dernier:
                dernier = quand
    if evenements_30:
        raisons.append("événements de la liste dans les 30 dernières minutes : " + " ; ".join(evenements_30))
    batterie = mesures.get("BATTERY", "")
    if batterie != "2":
        raisons.append(f"BatteryStatus={batterie or 'inconnu'}, 2 attendu")
    try:
        ram = int(mesures.get("RAM_FREE_BYTES", "0"))
    except ValueError:
        ram = 0
    if ram < SEUIL_RAM:
        raisons.append(f"RAM libre {ram} octets < {SEUIL_RAM}")
    if libre_f < SEUIL_F_MARGE:
        raisons.append(f"F: libre {libre_f} octets < {SEUIL_F_MARGE}")
    sante = mesures.get("F_HEALTH", "")
    operation = mesures.get("F_OP", "")
    if sante.lower() != "healthy" or "repair" in operation.lower() or "full" in operation.lower():
        raisons.append(f"F: instable HealthStatus={sante} OperationalStatus={operation}")
    return raisons, dernier, ram


def ecrire_documents(resume, somme, patients_100, mesures, raisons, dernier, ram, libre_f, libre_c, acceptees, rejetees):
    formule = "indices = np.unique(np.round(np.linspace(0, N-1, 100)).astype(np.int64))"
    n_min = min(item["n"] for item in resume)
    n_max = max(item["n"] for item in resume)
    premier = resume[0]["patient"] if resume else ""
    raisons_texte = "\n".join(f"- {raison}" for raison in raisons) if raisons else "- aucune"
    readme = f"""# Échantillon 100 coupes par patient

Ce dossier n'est pas un volume complet et ne remplace pas `outputs/partie_b/paires/y`.

Formule, par patient, sur les indices originaux de la Partie A (0 .. N-1) :

    {formule}

`np.unique` retire les doublons. S'il reste moins de 100 indices, aucun indice n'est ajouté.

`manifeste_selection.csv` conserve l'indice original. Il n'est pas renuméroté.
Pour un patient restant, `nombre_selectionne` est le nombre d'indices distincts de ce patient (100 attendu), pas un quota global.

Les fichiers `y/dose25/{{patient}}.npy` et `y/dose10/{{patient}}.npy`, quand ils existent, sont float32 de forme (K, 256, 256).
K est le nombre de coupes acceptées par `controler_sans_bruit`, dans l'ordre croissant des indices originaux.
K n'est pas N, et K peut être inférieur à 100. La ligne k (origine 0) correspond au k-ième indice original accepté, listé dans le manifeste. Ce n'est pas l'indice original lui-même.

Les 34 patients déjà complets dans `paires/y` ont le statut `volume_complet_conserve` : aucun npy n'est écrit ici pour eux.
C158 a le statut `exclu_en_attente` : rien n'est généré.
`en_attente` signifie que le contrôle sans bruit n'a pas encore été exécuté. Ce n'est pas une acceptation.

Deux doses : dose25 N0=6750 (code 25) et dose10 N0=2700 (code 10).
Graine : SeedSequence([42, patient_int, indice_original, dose_code]).
"""
    ecrire_texte(DEST / "README.md", readme)
    rapport = f"""# Stratégie — échantillon 100 coupes par patient

Mesure : {utc_now()}.

## Formule

`{formule}`

Un patient, ses propres coupes. 64 patients × 100 indices = 6 400 coupes candidates avant contrôle qualité.
Ce n'est pas 100 coupes au total pour les 64. Les indices du manifeste sont les indices originaux de la Partie A.

## Doses

dose25, N0 = 6750, dose_code = 25. dose10, N0 = 2700, dose_code = 10.
Protocole importé de `medrestore/generer_paires.py` (radon 360, Poisson, FBP rampe, clip [0, 1] float32). Le fichier source n'est pas modifié.

## Patients non régénérés

Les {ATTENDU_COMPLETS} patients qui ont déjà les deux npy finaux dans `paires/y` restent `volume_complet_conserve`. Aucun fichier échantillon pour eux.
C158 est `EXCLU_EN_ATTENTE`. Rien n'est généré. Les `.part` de C157 dans `paires/y` ne sont pas des volumes finaux et ne sont pas supprimés.

## Effectif relu

- Patients restants : {len(resume)}
- Patients avec exactement 100 indices : {patients_100}
- Coupes sélectionnées : {somme} / {ATTENDU_SELECTION}
- N restant minimum : {n_min}
- N restant maximum : {n_max}
- Premier patient incomplet, ordre d'identifiant : {premier}

## État de F:

- Libre : {libre_f} octets
- C: libre : {libre_c} octets
- HealthStatus : {mesures.get('F_HEALTH', '')}
- OperationalStatus : {mesures.get('F_OP', '')}
- GUID F: : {mesures.get('F_GUID', '')}
- RAM libre : {ram} octets
- BatteryStatus : {mesures.get('BATTERY', '')}
- Dernier NTFS 7 : {mesures.get('NTFS7_TIME', '')}
- Message : {mesures.get('NTFS7_MSG', '')}

## Génération

La génération de volumes n'est pas lancée.

{raisons_texte}

Dernier horodatage d'incident dans la fenêtre de 30 minutes : {dernier or 'aucun dans cette fenêtre'}.
"""
    ecrire_texte(DEST / "rapport_strategie.md", rapport)
    journaliser(
        "\n".join(
            [
                f"## {utc_now()} — manifeste",
                "",
                "Génération non lancée. Aucun volume de bruit écrit.",
                f"Patients avec exactement 100 indices : {patients_100}/{len(resume)}.",
                f"Coupes sélectionnées : {somme}/{ATTENDU_SELECTION}.",
                f"Acceptées : {acceptees}. Rejetées : {rejetees}. Doses écrites : voir bilan_par_patient.csv.",
                f"Premier patient incomplet : {premier}.",
                f"F: libre {libre_f} octets, HealthStatus={mesures.get('F_HEALTH', '')}, OperationalStatus={mesures.get('F_OP', '')}.",
                f"RAM libre {ram} octets. BatteryStatus={mesures.get('BATTERY', '')}.",
                "Blocages :",
                raisons_texte,
                f"Dernier incident fenêtre 30 min : {dernier or 'aucun'}.",
                f"Dernier NTFS 7 : {mesures.get('NTFS7_TIME', '')}.",
                "",
            ]
        )
    )


def verifier_fichiers(np, restants, infos, somme_attendue):
    selection = lire_csv(DEST / "manifeste_selection.csv")
    candidats = [ligne for ligne in selection if ligne["statut_controle"] not in STATUTS_NON_CANDIDATS]
    if len(candidats) != ATTENDU_SELECTION:
        raise SystemExit(f"STOP vérification : {len(candidats)} candidats, {ATTENDU_SELECTION} attendus")
    par_patient = {}
    for ligne in candidats:
        if ligne["statut_controle"] not in {"en_attente", "acceptee", "rejetee"}:
            raise SystemExit(f"STOP statut candidat inattendu : {ligne}")
        par_patient.setdefault(ligne["patient_id"], []).append(int(ligne["indice_original"]))
    if list(par_patient) != list(restants) and set(par_patient) != set(restants):
        raise SystemExit("STOP patients candidats différents des 64")
    for patient in restants:
        attendu = [int(v) for v in indices_patient(np, infos[patient]["n"])]
        lus = par_patient[patient]
        if lus != attendu:
            raise SystemExit(f"STOP indices relus différents de la formule pour {patient}")
        if len(set(lus)) != len(lus):
            raise SystemExit(f"STOP indices dupliqués pour {patient}")
        if len(lus) != 100 and not any(
            ligne["patient_id"] == patient and "aucun indice ajouté" in ligne["motif"] for ligne in candidats
        ):
            raise SystemExit(f"STOP {patient} a {len(lus)} indices sans motif d'écart")
    complets = [ligne for ligne in selection if ligne["statut_controle"] == "volume_complet_conserve"]
    exclus = [ligne for ligne in selection if ligne["statut_controle"] == "exclu_en_attente"]
    if len(complets) != ATTENDU_COMPLETS or len(exclus) != 1 or exclus[0]["patient_id"] != EXCLU:
        raise SystemExit("STOP lignes complets/C158 incorrectes")
    if any(ligne["indice_original"] for ligne in complets + exclus):
        raise SystemExit("STOP un patient non généré a un indice")
    bilan = lire_csv(DEST / "bilan_par_patient.csv")
    patients = [ligne for ligne in bilan if ligne["patient_id"] != "CONTROLE_SOMME"]
    if len(patients) != ATTENDU_RESTANTS:
        raise SystemExit(f"STOP bilan {len(patients)} patients")
    controle = [ligne for ligne in bilan if ligne["patient_id"] == "CONTROLE_SOMME"]
    if len(controle) != 1 or int(controle[0]["nombre_selectionne"]) != somme_attendue:
        raise SystemExit("STOP ligne de contrôle du bilan")
    paires = DEST / "manifeste_paires.csv"
    if not paires.is_file():
        raise SystemExit("STOP manifeste_paires absent")
    with paires.open(encoding="utf-8") as fichier:
        entete = fichier.readline().strip()
    if entete.split(",") != list(COLONNES_PAIRES):
        raise SystemExit("STOP en-tête manifeste_paires inattendu")
    if any((DEST / "y").glob("**/*.npy")):
        raise SystemExit("STOP un npy échantillon a été écrit pendant le manifeste")


def executer_manifeste(gp, np):
    controler_formule(np)
    complets, restants, infos = classer_patients(gp)
    if selection_deja_exacte(np, restants, infos):
        journaliser(f"## {utc_now()} — manifeste déjà exact, indices conservés")
        selection = lire_csv(DEST / "manifeste_selection.csv")
    else:
        if (DEST / "manifeste_selection.csv").is_file():
            ancien = lire_csv(DEST / "manifeste_selection.csv")
            if any(ligne["statut_controle"] in {"acceptee", "rejetee"} for ligne in ancien):
                raise SystemExit("STOP manifeste inexact mais déjà contrôlé : non reconstruit, pour ne pas effacer les rejets")
        selection, resume_brut = lignes_selection(np, complets, restants, infos)
        ecrire_csv(DEST / "manifeste_selection.csv", COLONNES_SELECTION, selection)
        for item in resume_brut:
            infos[item["patient"]]["k"] = item["k"]
    for patient in restants:
        if "k" not in infos[patient]:
            infos[patient]["k"] = len(indices_patient(np, infos[patient]["n"]))
    paires = DEST / "manifeste_paires.csv"
    if not paires.is_file() or sum(1 for _ in paires.open(encoding="utf-8")) <= 1:
        ecrire_csv(paires, COLONNES_PAIRES, [])
    resume = [
        {"patient": patient, "n": infos[patient]["n"], "split": infos[patient]["split"], "k": infos[patient]["k"]}
        for patient in restants
    ]
    somme, patients_100, ok = ecrire_bilan(restants, infos, selection)
    if not ok:
        journaliser(f"ECART somme={somme} patients_100={patients_100}")
    libre_f = int(shutil.disk_usage("F:\\").free)
    libre_c = int(shutil.disk_usage("C:\\").free)
    mesures = mesurer_machine()
    raisons, dernier, ram = portes(mesures, libre_f)
    acceptees = sum(1 for ligne in selection if ligne["statut_controle"] == "acceptee")
    rejetees = sum(1 for ligne in selection if ligne["statut_controle"] == "rejetee")
    ecrire_documents(
        resume, somme, patients_100, mesures, raisons, dernier, ram, libre_f, libre_c, acceptees, rejetees
    )
    verifier_fichiers(np, restants, infos, somme)
    print(f"MANIFESTE_OK patients_100={patients_100} selectionnes={somme} generation=non", flush=True)
    print(f"PREMIER={resume[0]['patient']} NMIN={min(item['n'] for item in resume)} NMAX={max(item['n'] for item in resume)}", flush=True)
    print("BLOCAGES:", flush=True)
    for raison in raisons:
        print(f"- {raison}", flush=True)
    return raisons


def taille_volume_k(k):
    return OCTETS_ENTETE_NPY + int(k) * OCTETS_PIXELS_COUPE


def est_npy_final(chemin):
    """Vrai seulement pour un nom ``{patient}.npy``. Un .encours ou un .part ne l'est pas."""
    nom = Path(chemin).name
    if not nom.endswith(".npy") or nom.count(".") != 1:
        return False
    if ".encours" in nom or ".part" in nom:
        return False
    return True


def contenu_volume_valide(gp, np, chemin, k):
    """Forme (K, 256, 256), float32, sans NaN/Inf, valeurs dans [0, 1], taille exacte.

    Ne décide pas si le nom est un final : la reprise le fait à part.
    """
    if int(k) <= 0:
        return False
    chemin = Path(chemin)
    if not chemin.is_file():
        return False
    try:
        entete = gp.lire_entete_npy(chemin)
    except SystemExit:
        return False
    if entete["descr"] not in ("<f4", "|f4") or entete["shape"] != (int(k), 256, 256):
        return False
    if int(entete["decalage"]) != OCTETS_ENTETE_NPY:
        return False
    if chemin.stat().st_size != taille_volume_k(k):
        return False
    try:
        volume = np.load(chemin, mmap_mode="r", allow_pickle=False)
    except (OSError, ValueError):
        return False
    try:
        if volume.dtype != np.float32 or tuple(int(v) for v in volume.shape) != (int(k), 256, 256):
            return False
        if not np.isfinite(volume).all():
            return False
        if float(volume.min()) < 0.0 or float(volume.max()) > 1.0:
            return False
    finally:
        mapping = getattr(volume, "_mmap", None)
        if mapping is not None:
            mapping.close()
        del volume
    return True


def volume_echantillon_valide(gp, np, chemin, k, indices_acceptes):
    """Reprise : un .encours, un temporaire, ou un fichier trop court ne compte pas."""
    del indices_acceptes
    if not est_npy_final(chemin):
        return False
    return contenu_volume_valide(gp, np, chemin, k)


def patient_paire_valide(gp, np, patient, selection, chemins=None):
    """DEJA_VALIDE ne regarde que les deux .npy finaux.

    ``chemins`` reste None pendant --generer : les seuls fichiers consultés
    sont alors ``y/dose25/{patient}.npy`` et ``y/dose10/{patient}.npy``.
    Un .encours tronqué, un fichier trop court, ou un temporaire renvoie False.
    """
    acceptes = [
        int(ligne["indice_original"])
        for ligne in selection
        if ligne["patient_id"] == patient and ligne["statut_controle"] == "acceptee"
    ]
    k = len(acceptes)
    if k == 0:
        return False
    destinations = chemins_doses(patient) if chemins is None else chemins
    for dose, _n0 in DOSES:
        if dose not in destinations:
            return False
        chemin = Path(destinations[dose])
        if chemin.name != f"{patient}.npy":
            return False
        if not volume_echantillon_valide(gp, np, chemin, k, acceptes):
            return False
    return True


def poser_priorite():
    """AboveNormal et affinité 0xF sur ce processus seulement.

    GetCurrentProcess doit rester un HANDLE 64 bits : sans restype, ctypes
    tronque le pointeur et SetPriorityClass échoue.
    """
    import ctypes
    from ctypes import wintypes

    noyau = ctypes.WinDLL("kernel32", use_last_error=True)
    noyau.GetCurrentProcess.restype = wintypes.HANDLE
    noyau.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    noyau.SetPriorityClass.restype = wintypes.BOOL
    noyau.SetProcessAffinityMask.argtypes = (wintypes.HANDLE, ctypes.c_size_t)
    noyau.SetProcessAffinityMask.restype = wintypes.BOOL
    handle = noyau.GetCurrentProcess()
    if not noyau.SetPriorityClass(handle, 0x00008000):
        raise SystemExit(f"STOP priorité AboveNormal refusée (erreur {ctypes.get_last_error()})")
    if not noyau.SetProcessAffinityMask(handle, 0xF):
        raise SystemExit(f"STOP affinité 0xF refusée (erreur {ctypes.get_last_error()})")


def fermer_memmap(tableau):
    tableau.flush()
    mapping = getattr(tableau, "_mmap", None)
    if mapping is not None:
        mapping.close()


def ouvrir_volume_encours(np, final):
    """Préalloue (100, 256, 256) dans ``{patient}.npy.encours-{pid}``.

    Ce fichier n'est pas le ``.npy`` final. ``np.load`` peut le lire.
    """
    final = exiger_echantillon(final)
    if final.exists():
        raise SystemExit(f"STOP fichier déjà présent, non écrasé : {final}")
    if not est_npy_final(final):
        raise SystemExit(f"STOP cible finale inattendue : {final.name}")
    temporaire = final.with_name(final.name + f".encours-{os.getpid()}")
    if temporaire.exists():
        raise SystemExit(f"STOP temporaire déjà présent, non écrasé : {temporaire}")
    temporaire.parent.mkdir(parents=True, exist_ok=True)
    memoire = np.lib.format.open_memmap(
        temporaire,
        mode="w+",
        dtype=np.float32,
        shape=(CAPACITE_CANDIDATS, 256, 256),
    )
    return temporaire, memoire


def deposer_coupe_acceptee(gp, volumes, slot, coupe, pas_cm, patient, index):
    """Pixels de ``gp.simuler_coupe`` seulement, puis ``gp.en_float32``.

    Le produit et ses tableaux float64 sont relâchés dès que les deux
    float32 sont copiés dans le temporaire.

    Non appliqué : environ 4,2 Mo. Les libérer demanderait d'effacer le
    sinogramme à l'intérieur de ``simuler_coupe``. Cette fonction est dans
    ``generer_paires.py``, qui n'est pas modifié.
    """
    produit = gp.simuler_coupe(coupe, pas_cm, patient, index)
    try:
        for dose, _n0 in DOSES:
            image32 = gp.en_float32(produit["doses"][dose]["image"])
            volumes[dose][int(slot)] = image32
            del image32
    finally:
        del produit
    del coupe


def reduire_encours_a_k(np, temporaire, k):
    """Le préalloué (100, 256, 256) n'est jamais publié tel quel.

    L'en-tête devient (k, 256, 256) et le fichier est tronqué à
    ``k * 262144 + 128`` octets. Les lignes au-delà de K, y compris des
    zéros de préallocation, ne font pas partie du volume.
    """
    temporaire = Path(temporaire)
    if ".encours-" not in temporaire.name:
        raise SystemExit(f"STOP réduction refusée hors .encours : {temporaire.name}")
    k = int(k)
    if not 1 <= k <= CAPACITE_CANDIDATS:
        raise SystemExit(f"STOP K={k} hors 1..{CAPACITE_CANDIDATS}")
    if temporaire.stat().st_size < taille_volume_k(k):
        raise SystemExit(f"STOP temporaire trop court pour K={k} : {temporaire.name}")
    bio = io.BytesIO()
    from numpy.lib import format as format_npy

    format_npy.write_array_header_1_0(
        bio,
        {"descr": "<f4", "fortran_order": False, "shape": (k, 256, 256)},
    )
    entete = bio.getvalue()
    if len(entete) != OCTETS_ENTETE_NPY:
        raise SystemExit(f"STOP en-tête NPY {len(entete)} octets, {OCTETS_ENTETE_NPY} attendus")
    attendu = taille_volume_k(k)
    with temporaire.open("r+b") as fichier:
        fichier.seek(0)
        actuel = fichier.read(OCTETS_ENTETE_NPY)
        if len(actuel) < OCTETS_ENTETE_NPY or not actuel.startswith(b"\x93NUMPY"):
            raise SystemExit(f"STOP temporaire illisible : {temporaire.name}")
        fichier.seek(0)
        fichier.write(entete)
        fichier.truncate(attendu)
        fichier.flush()
        os.fsync(fichier.fileno())
    if temporaire.stat().st_size != attendu:
        raise SystemExit(f"STOP taille après réduction {temporaire.stat().st_size} ≠ {attendu}")


def remplacer_volume_final(temporaire, final):
    """``os.replace`` seulement. L'appelant a déjà validé le contenu de K."""
    final = exiger_echantillon(final)
    temporaire = Path(temporaire)
    if not est_npy_final(final):
        raise SystemExit(f"STOP promotion vers un nom non final : {final.name}")
    if ".encours-" not in temporaire.name:
        raise SystemExit(f"STOP remplacement refusé : la source n'est pas un .encours ({temporaire.name})")
    if final.exists():
        raise SystemExit(f"STOP final apparu pendant l'écriture, non écrasé : {final}")
    if not temporaire.is_file():
        raise SystemExit(f"STOP temporaire absent : {temporaire}")
    os.replace(temporaire, final)


def executer_generer(gp, np):
    deja = generer_paires_deja_lance()
    if deja:
        print(f"GENERATION_NON_LANCEE generer_paires déjà actif pid={deja[0]}", flush=True)
        return
    autre = echantillon_deja_lance()
    if autre:
        print(f"GENERATION_NON_LANCEE échantillon déjà actif pid={autre[0]}", flush=True)
        return
    if not (DEST / "manifeste_selection.csv").is_file():
        raise SystemExit("STOP manifeste absent : lancer --manifeste d'abord")
    libre_f = int(shutil.disk_usage("F:\\").free)
    mesures = mesurer_machine()
    raisons, dernier, _ram = portes(mesures, libre_f)
    # Full Repair Needed est un drapeau collant tant que chkdsk n'a pas tourné.
    # Ce cycle l'interdit. Le veto de lancement reste : événements < 30 min, RAM, secteur, espace libre.
    bloquantes = [raison for raison in raisons if not raison.startswith("F: instable")]
    if bloquantes:
        journaliser(
            f"## {utc_now()} — génération refusée\n\n"
            + "\n".join(f"- {raison}" for raison in raisons)
            + f"\n\nDernier incident : {dernier or 'voir raisons'}\n"
        )
        print("GENERATION_NON_LANCEE", flush=True)
        for raison in bloquantes:
            print(f"- {raison}", flush=True)
        return
    for raison in raisons:
        if raison.startswith("F: instable"):
            journaliser(
                f"{utc_now()} NOTE {raison}. Aucun événement de la liste depuis 30 min : "
                "démarrage autorisé par la procédure, chkdsk non lancé."
            )
    gp.importer_scientifique()
    np = gp.np
    poser_priorite()
    selection = lire_csv(DEST / "manifeste_selection.csv")
    restants = []
    for ligne in selection:
        if ligne["statut_controle"] in STATUTS_NON_CANDIDATS:
            continue
        if ligne["patient_id"] not in restants:
            restants.append(ligne["patient_id"])
    journaliser(f"## {utc_now()} — génération démarrée pid={os.getpid()} patients={len(restants)}")
    debut = time.perf_counter()
    faits = 0
    # Un seul passage sur les 64. Aucun return après un patient réussi.
    for patient in restants:
        print(f"PATIENT_DEBUT {patient}", flush=True)
        libre = int(shutil.disk_usage("F:\\").free)
        if libre < SEUIL_F_ARRET:
            journaliser(f"ARRET F: libre {libre} < {SEUIL_F_ARRET} avant {patient}. Rien supprimé.")
            print(f"ARRET_DISQUE patient={patient} libre={libre}", flush=True)
            return
        print(f"CONTROLE_DISQUE {patient}", flush=True)
        mesures = mesurer_machine()
        if mesures.get("timeout"):
            journaliser(f"MESURE_TIMEOUT avant {patient}. Pas un incident disque confirmé. La boucle continue.")
        print(f"CONTROLE_DISQUE_OK {patient}", flush=True)
        raisons, dernier, _ram = portes(mesures, libre)
        if any("événements" in raison for raison in raisons):
            journaliser(f"ARRET incident avant {patient} : {raisons}. Dernier={dernier}. Rien supprimé.")
            print(f"ARRET_INCIDENT patient={patient}", flush=True)
            return
        if patient_paire_valide(gp, np, patient, selection):
            print(f"DEJA_VALIDE {patient}", flush=True)
            continue
        for dose, _n0 in DOSES:
            chemin = chemins_doses(patient)[dose]
            if chemin.exists():
                raise SystemExit(f"STOP {patient} a déjà {chemin.name} sans paire valide des deux doses : non écrasé")
        meta = gp.verifier_association(gp.lire_meta(patient), gp.charger_splits())
        gp.verifier_npy(meta)
        indices = [int(v) for v in indices_patient(np, meta["n"])]
        manifestes = [
            int(ligne["indice_original"])
            for ligne in selection
            if ligne["patient_id"] == patient and ligne["indice_original"] != ""
        ]
        if manifestes != indices:
            raise SystemExit(f"STOP manifeste et formule divergent pour {patient}")
        acceptes = []
        etat = {"memmaps": {}, "temporaires": {}}
        try:
            for dose, _n0 in DOSES:
                etat["temporaires"][dose], etat["memmaps"][dose] = ouvrir_volume_encours(
                    np, chemins_doses(patient)[dose]
                )
            for rang, index in enumerate(indices, start=1):
                if int(shutil.disk_usage("F:\\").free) < SEUIL_F_ARRET:
                    journaliser(f"ARRET F: sous 12 Go pendant {patient} index {index}. Aucun npy de ce patient écrit. Rien supprimé.")
                    print(f"ARRET_DISQUE patient={patient} index={index}", flush=True)
                    return
                try:
                    deposer_coupe_acceptee(
                        gp,
                        etat["memmaps"],
                        len(acceptes),
                        gp.lire_une_coupe(meta, index),
                        meta["pas_par_index"][index]["pas_cm"],
                        patient,
                        index,
                    )
                except SystemExit as erreur:
                    message = str(erreur)
                    if message.startswith("STOP avant le bruit"):
                        for ligne in selection:
                            if ligne["patient_id"] == patient and ligne["indice_original"] == str(index):
                                ligne["statut_controle"] = "rejetee"
                                ligne["motif"] = message
                        continue
                    journaliser(f"ARRET {patient} index {index} : {message}. Aucun npy de ce patient écrit.")
                    raise
                acceptes.append(index)
                for ligne in selection:
                    if ligne["patient_id"] == patient and ligne["indice_original"] == str(index):
                        ligne["statut_controle"] = "acceptee"
                        ligne["motif"] = ""
                if rang % 20 == 0 or rang == len(indices):
                    print(
                        f"COUPE {patient} {rang}/{len(indices)} index={index} acceptees={len(acceptes)}",
                        flush=True,
                    )
            if not acceptes:
                ecrire_csv(DEST / "manifeste_selection.csv", COLONNES_SELECTION, selection)
                journaliser(f"PATIENT_SANS_COUPE_ACCEPTEE {patient} rejetées={len(indices)}. Aucun npy écrit.")
                continue
            k = len(acceptes)
            try:
                for dose, _n0 in DOSES:
                    fermer_memmap(etat["memmaps"].pop(dose))
                    reduire_encours_a_k(np, etat["temporaires"][dose], k)
                for dose, _n0 in DOSES:
                    if not contenu_volume_valide(gp, np, etat["temporaires"][dose], k):
                        raise SystemExit(
                            "STOP validation échouée, final non écrit : "
                            f"{chemins_doses(patient)[dose]}"
                        )
                    if Path(etat["temporaires"][dose]).stat().st_size != taille_volume_k(k):
                        raise SystemExit(
                            f"STOP taille {Path(etat['temporaires'][dose]).stat().st_size} ≠ {taille_volume_k(k)}"
                        )
                for dose, _n0 in DOSES:
                    remplacer_volume_final(etat["temporaires"][dose], chemins_doses(patient)[dose])
            except (OSError, SystemExit) as erreur:
                journaliser(f"ARRET écriture {patient} : {erreur}. Finaux non remplacés. Rien supprimé.")
                raise
        finally:
            for tableau in list(etat["memmaps"].values()):
                try:
                    fermer_memmap(tableau)
                except Exception:
                    pass
            etat["memmaps"].clear()
        ecrire_csv(DEST / "manifeste_selection.csv", COLONNES_SELECTION, selection)
        paires = lire_csv(DEST / "manifeste_paires.csv") if (DEST / "manifeste_paires.csv").is_file() else []
        paires = [ligne for ligne in paires if ligne["patient_id"] != patient]
        for dose, n0 in DOSES:
            chemin = chemins_doses(patient)[dose]
            somme_sha = sha256_fichier(chemin)
            forme = f"({len(acceptes)}, 256, 256)"
            for index in acceptes:
                paires.append(
                    {
                        "patient_id": patient,
                        "split": meta["split"],
                        "nombre_total_coupes": str(meta["n"]),
                        "nombre_selectionne": str(len(indices)),
                        "indice_original": str(index),
                        "dose": str(dose),
                        "N0": str(n0),
                        "statut": "ecrit",
                        "chemin": str(chemin),
                        "checksum_sha256": somme_sha,
                        "shape": forme,
                    }
                )
        ecrire_csv(DEST / "manifeste_paires.csv", COLONNES_PAIRES, paires)
        infos = {item: {"n": 0, "split": "", "k": 0} for item in restants}
        for item in restants:
            infos[item]["n"] = int(next(ligne["nombre_total_coupes"] for ligne in selection if ligne["patient_id"] == item))
            infos[item]["split"] = next(ligne["split"] for ligne in selection if ligne["patient_id"] == item)
            infos[item]["k"] = int(next(ligne["nombre_selectionne"] for ligne in selection if ligne["patient_id"] == item and ligne["indice_original"] != ""))
        ecrire_bilan(restants, infos, selection)
        faits += 1
        duree = time.perf_counter() - debut
        debit = (faits * 100) / (duree / 3600.0) if duree else 0
        journaliser(
            f"PATIENT_OK {patient} K={len(acceptes)} selectionne={len(indices)} "
            f"sha25={sha256_fichier(chemins_doses(patient)[25])} "
            f"sha10={sha256_fichier(chemins_doses(patient)[10])} "
            f"debit_environ={debit:.0f}_coupes_h pid={os.getpid()}"
        )
        print(f"PATIENT_OK {patient} K={len(acceptes)} debit={debit:.0f}", flush=True)
    journaliser(f"BOUCLE_FIN patients_nouveaux={faits} pid={os.getpid()}")
    print(f"BOUCLE_FIN patients_nouveaux={faits}", flush=True)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    poser_environnement()
    verifier_source_intact()
    if generer_paires_deja_lance():
        pid, _commande = generer_paires_deja_lance()
        print(f"STOP generer_paires déjà en cours pid={pid}. Rien écrit.", flush=True)
        return 0
    args = list(argv)
    if args == ["--manifeste"]:
        mode = "manifeste"
    elif args == ["--generer"]:
        mode = "generer"
    else:
        raise SystemExit("STOP précisez --manifeste ou --generer. Rien n'est lancé par défaut.")
    gp = charger_protocole()
    import numpy as np

    if mode == "manifeste":
        executer_manifeste(gp, np)
        verifier_source_intact()
        return 0
    executer_generer(gp, np)
    verifier_source_intact()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
