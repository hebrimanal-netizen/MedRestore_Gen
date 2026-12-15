# -*- coding: utf-8 -*-
"""Générateur des paires basse dose de la Partie B.

Les formules sont celles de ``simuler_bruit.py``. Ce module ne l'importe pas :
importer le prototype exécute son préambule (répertoire de travail, caches,
import de numpy) et son lecteur reste fermé sur C219 index 172. Les formules
sont recopiées ici. ``simuler_bruit.py`` n'est pas modifié, et ce module
n'écrit jamais dans ``outputs/partie_b/prototype_C219_slice172``.

Lancement, depuis n'importe quel répertoire, en nommant le fichier :

    python F:\\MedRestore_Gen\\medrestore\\generer_paires.py --pilote

    python F:\\MedRestore_Gen\\medrestore\\generer_paires.py --complet --je-confirme-les-32073-coupes

Ne pas utiliser ``python -m medrestore.generer_paires`` : ``medrestore/__init__.py``
importe le pipeline de la Partie A, donc numpy, avant ce fichier.

Le mode complet existe et reste refusé sans les deux arguments explicites
``--complet --je-confirme-les-32073-coupes``. Le pilote ne l'appelle pas.
"""

from __future__ import annotations

import ast
import csv
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
TMP = RACINE / "outputs" / "logs" / "tmp"
CACHE = RACINE / "outputs" / "logs" / "cache"
PROCESSED = RACINE / "data" / "processed"
SPLITS = RACINE / "data" / "splits"
CONFIG = RACINE / "config" / "bruit.json"
PROTOTYPE = RACINE / "outputs" / "partie_b" / "prototype_C219_slice172"
PAIRES = RACINE / "outputs" / "partie_b" / "paires"
PILOTE = RACINE / "outputs" / "partie_b" / "pilote"
INDEX_COUPES = RACINE / "outputs" / "rapports" / "index_coupes.csv"

# 150 Mo et 10 Go, convention décimale déjà utilisée pour la réserve de la Partie B.
SEUIL_C_OCTETS = 150_000_000
SEUIL_F_OCTETS = 10_000_000_000
# Plafond du pilote : 6 coupes, deux doses float32, quelques PNG. Largement au-dessus du réel.
ESTIMATION_PILOTE_OCTETS = 20_000_000
OCTETS_COUPE = 256 * 256 * 4
COUPES_ATTENDUES = 32073

# Constantes physiques du prototype. Elles ne sont pas recalibrées ici.
N0_REFERENCE = 27000
DOSES = ((25, 6750), (10, 2700))
MU_EAU = 0.20
TOLERANCE_ESPACEMENT = 1e-4
DATA_RANGE = 1.0
# circle est imposé. Le test des coins du prototype a donné False sur C219
# index 172 ; le généraliser pourrait le faire basculer sur une autre coupe.
CIRCLE = False

CORR_MIN_SANS_BRUIT = 0.70
EAM_MAX_SANS_BRUIT = 0.35
ECART_TYPE_MIN = 1e-3
FRACTION_HU_SAUVAGE_MAX = 0.05

# Schémas constatés. Le train est entièrement plat ; ces ensembles sont hors train.
PLAT_VALIDATION = frozenset({"C001", "C162", "C174", "C272", "C293"})
PLAT_TEST = frozenset({"C012"})
IMBRIQUE_VALIDATION = frozenset(
    {"C095", "C099", "C102", "C189", "C218", "C232", "C249", "C258", "C261", "C295"}
)
IMBRIQUE_TEST = frozenset(
    {
        "C009",
        "C031",
        "C042",
        "C049",
        "C067",
        "C100",
        "C111",
        "C121",
        "C166",
        "C213",
        "C227",
        "C245",
        "C257",
        "C290",
    }
)

# Référence lue dans metriques.csv du prototype. Sert à comparer, pas à inventer un résultat.
PSNR_PROTOTYPE = {
    "sans_bruit": "35.5557634322",
    "dose_25": "25.305788438",
    "dose_10": "21.7677981762",
}
SSIM_PROTOTYPE = {
    "sans_bruit": "0.963883226953",
    "dose_25": "0.547476670011",
    "dose_10": "0.398298111381",
}
RMSE_PROTOTYPE = {
    "sans_bruit": "0.0166806061555",
    "dose_25": "0.054288842",
    "dose_10": "0.0815849574168",
}

# Remplis seulement après le contrôle d'espace, jamais au chargement du module.
np = None
plt = None
radon = None
iradon = None
peak_signal_noise_ratio = None
structural_similarity = None
matplotlib = None


def preparer_processus():
    """Pose les caches sur F: avant numpy, matplotlib ou scikit-image."""
    os.chdir(RACINE)
    TMP.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    os.environ["TEMP"] = str(TMP)
    os.environ["TMP"] = str(TMP)
    os.environ["TMPDIR"] = str(TMP)
    os.environ["MPLCONFIGDIR"] = str(TMP)
    os.environ["PYTHONPYCACHEPREFIX"] = str(CACHE)
    os.environ["XDG_CACHE_HOME"] = str(CACHE)
    os.environ["PIP_CACHE_DIR"] = str(CACHE)
    os.environ["MPLBACKEND"] = "Agg"
    for nom in ("TEMP", "TMP", "TMPDIR", "MPLCONFIGDIR", "PYTHONPYCACHEPREFIX", "XDG_CACHE_HOME", "PIP_CACHE_DIR"):
        valeur = os.environ.get(nom)
        if not valeur or Path(valeur).drive.upper() != "F:":
            raise SystemExit(f"STOP {nom} ne pointe pas vers F: : {valeur}")
    if Path.cwd().resolve() != RACINE.resolve():
        raise SystemExit(f"STOP cwd inattendu : {Path.cwd()}")


def disque_libre(lecteur):
    return int(shutil.disk_usage(lecteur).free)


def formater(valeur):
    """Même texte que le CSV du prototype, pour comparer des chaînes et non des arrondis cachés."""
    if valeur is None or valeur == "":
        return ""
    if isinstance(valeur, str):
        return valeur
    if np is not None and isinstance(valeur, (bool, np.bool_)):
        return "true" if bool(valeur) else "false"
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int) or (np is not None and isinstance(valeur, np.integer)):
        return str(int(valeur))
    nombre = float(valeur)
    if nombre != nombre or nombre in (float("inf"), float("-inf")):
        return "non_fini"
    return format(nombre, ".12g")


def entier_patient(patient_id):
    """C219 -> 219. Jamais hash() de Python, dont la graine n'est pas stable."""
    if not isinstance(patient_id, str) or len(patient_id) < 2 or patient_id[0] != "C":
        raise SystemExit(f"STOP identifiant patient illisible : {patient_id}")
    if not patient_id[1:].isdigit():
        raise SystemExit(f"STOP identifiant patient illisible : {patient_id}")
    return int(patient_id[1:])


def nom_dose(dose_code):
    return f"dose{int(dose_code)}"


def chemin_y_complet(patient_id, dose_code):
    """Volume patient : paires/y/dose25/{patient}.npy ou paires/y/dose10/{patient}.npy."""
    return PAIRES / "y" / nom_dose(dose_code) / f"{patient_id}.npy"


def journal(message):
    print(message, flush=True)


def n0_attendu(dose_code):
    """Division entière du prototype : 27000 * dose // 100."""
    n0 = N0_REFERENCE * int(dose_code) // 100
    if (int(dose_code), n0) not in DOSES:
        raise SystemExit(f"STOP dose refusée : {dose_code} -> N0 {n0}")
    return n0


def graine_liste(patient_id, index, dose_code):
    return [42, entier_patient(patient_id), int(index), int(dose_code)]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def signature(chemin):
    info = chemin.stat()
    return {"chemin": str(chemin.resolve()), "octets": int(info.st_size), "mtime_ns": int(info.st_mtime_ns)}


def zones_interdites():
    return (
        RACINE / "data",
        RACINE / "outputs" / "figures",
        RACINE / "outputs" / "rapports",
        PROTOTYPE,
        RACINE / "config" / "bruit.json",
        RACINE / "medrestore" / "simuler_bruit.py",
    )


def exiger_sortie(chemin, mode):
    """Refuse data, les figures de la Partie A, les rapports, et le dossier du prototype."""
    chemin = Path(chemin).resolve()
    if mode == "pilote":
        racine_ok = PILOTE.resolve()
    elif mode == "complet":
        racine_ok = PAIRES.resolve()
    else:
        raise SystemExit(f"STOP mode de sortie inconnu : {mode}")
    if chemin != racine_ok and racine_ok not in chemin.parents:
        raise SystemExit(f"STOP sortie hors zone {mode} : {chemin}")
    if chemin.drive.upper() != "F:":
        raise SystemExit(f"STOP sortie hors de F: : {chemin}")
    for zone in zones_interdites():
        zone_resolue = zone.resolve()
        if chemin == zone_resolue or zone_resolue in chemin.parents:
            raise SystemExit(f"STOP écriture interdite : {chemin}")
    return chemin


def ecrire_texte_atomique(chemin, texte, mode):
    chemin = exiger_sortie(chemin, mode)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    part = chemin.with_name(chemin.name + ".part")
    part.write_text(texte, encoding="utf-8", newline="\n")
    os.replace(part, chemin)


def marquer_autorise_remplacement(chemin):
    """Un rapport d'arrêt peut être remplacé par un pilote réellement exécuté.

    Un rapport déjà marqué terminé, ou un fichier dont on ne connaît pas le
    statut, n'est pas écrasé.
    """
    if not chemin.is_file():
        return True
    try:
        debut = chemin.read_text(encoding="utf-8")[:4000]
    except OSError:
        return False
    # Les rapports d'arrêt de cette session portent ces marques. Un pilote
    # réellement exécuté peut les remplacer. Un résultat déjà mesuré, non.
    if "pilote_termine" in debut or "pilote_interrompu" in debut or "pilote_mesure" in debut:
        return False
    return "pilote_non_lance" in debut or "simulation_non_lancee" in debut


def importer_scientifique():
    """Import lourd, seulement après le contrôle d'espace et les variables F:."""
    global np, plt, radon, iradon, peak_signal_noise_ratio, structural_similarity, matplotlib
    import numpy as _np
    import matplotlib as _matplotlib

    _matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    from skimage.metrics import peak_signal_noise_ratio as _psnr
    from skimage.metrics import structural_similarity as _ssim
    from skimage.transform import iradon as _iradon
    from skimage.transform import radon as _radon

    np = _np
    matplotlib = _matplotlib
    plt = _plt
    peak_signal_noise_ratio = _psnr
    structural_similarity = _ssim
    iradon = _iradon
    radon = _radon


def charger_splits():
    """Lit les trois fichiers gelés. Un patient dans deux splits est une fuite : on s'arrête."""
    groupes = {}
    affectation = {}
    for nom in ("train", "validation", "test"):
        chemin = SPLITS / f"{nom}.txt"
        if not chemin.is_file():
            raise SystemExit(f"STOP split manquant : {chemin}")
        patients = []
        for brut in chemin.read_text(encoding="utf-8-sig").splitlines():
            patient = brut.strip()
            if not patient:
                continue
            if patient in affectation:
                raise SystemExit(f"STOP fuite : {patient} est dans {affectation[patient]} et dans {nom}")
            affectation[patient] = nom
            patients.append(patient)
        groupes[nom] = patients
    if [len(groupes[nom]) for nom in ("train", "validation", "test")] != [69, 15, 15]:
        raise SystemExit(
            "STOP effectifs de splits inattendus : "
            + ", ".join(f"{nom}={len(groupes[nom])}" for nom in ("train", "validation", "test"))
        )
    if len(affectation) != 99:
        raise SystemExit(f"STOP {len(affectation)} patients dans les splits, 99 attendus")
    for patient in IMBRIQUE_VALIDATION:
        if affectation.get(patient) != "validation":
            raise SystemExit(f"STOP {patient} devrait être validation imbriquée, split={affectation.get(patient)}")
    for patient in IMBRIQUE_TEST:
        if affectation.get(patient) != "test":
            raise SystemExit(f"STOP {patient} devrait être test imbriqué, split={affectation.get(patient)}")
    for patient in PLAT_VALIDATION:
        if affectation.get(patient) != "validation":
            raise SystemExit(f"STOP {patient} devrait être validation plate, split={affectation.get(patient)}")
    for patient in PLAT_TEST:
        if affectation.get(patient) != "test":
            raise SystemExit(f"STOP {patient} devrait être test plat, split={affectation.get(patient)}")
    for patient in IMBRIQUE_VALIDATION | IMBRIQUE_TEST:
        if affectation.get(patient) == "train":
            raise SystemExit(f"STOP schéma imbriqué dans le train : {patient}")
    return affectation


def schema_attendu(patient, split):
    if patient in IMBRIQUE_VALIDATION | IMBRIQUE_TEST:
        return "stats_lignes"
    if split == "train" or patient in PLAT_VALIDATION | PLAT_TEST:
        return "lignes_index"
    raise SystemExit(f"STOP {patient} ({split}) hors des listes de schéma")


def lire_meta(patient):
    """Lit un JSON sans le réécrire. Accepte le plat et l'imbriqué, et s'arrête sinon."""
    chemin = PROCESSED / f"{patient}.meta.json"
    if not chemin.is_file():
        raise SystemExit(f"STOP méta absente : {chemin}")
    brut = json.loads(chemin.read_text(encoding="utf-8"))
    if not isinstance(brut, dict):
        raise SystemExit(f"STOP méta illisible : {patient}")
    a_imbrique = isinstance(brut.get("stats"), dict) and isinstance(brut.get("lignes"), list)
    a_plat = isinstance(brut.get("lignes_index"), list)
    if a_imbrique and a_plat:
        raise SystemExit(f"STOP les deux schémas sont présents : {patient}")
    if a_imbrique:
        if set(brut.keys()) != {"stats", "lignes"}:
            raise SystemExit(f"STOP schéma imbriqué inattendu pour {patient} : {sorted(brut.keys())}")
        schema = "stats_lignes"
        stats = brut["stats"]
        lignes = brut["lignes"]
    elif a_plat:
        if isinstance(brut.get("stats"), dict):
            raise SystemExit(f"STOP schéma plat avec une clé stats : {patient}")
        schema = "lignes_index"
        stats = brut
        lignes = brut["lignes_index"]
    else:
        raise SystemExit(f"STOP mauvais schéma de méta : {patient}")
    if stats.get("patient_id") != patient:
        raise SystemExit(
            f"STOP patient {stats.get('patient_id')} ≠ nom de fichier {patient}"
        )
    try:
        n_meta = int(stats["coupes_enregistrees"])
        forme = [int(v) for v in stats["forme_npy"]]
    except (KeyError, TypeError, ValueError) as erreur:
        raise SystemExit(f"STOP forme ou nombre de coupes illisible pour {patient} : {erreur}") from erreur
    if len(lignes) != n_meta or forme != [n_meta, 256, 256]:
        raise SystemExit(
            f"STOP N incohérent pour {patient} : lignes={len(lignes)}, "
            f"coupes_enregistrees={n_meta}, forme={forme}"
        )
    if stats.get("dtype_npy") != "float32":
        raise SystemExit(f"STOP dtype_npy {stats.get('dtype_npy')} pour {patient}, float32 attendu")
    if stats.get("partition") not in ("train", "validation", "test"):
        raise SystemExit(f"STOP partition méta illisible pour {patient} : {stats.get('partition')}")
    indices = []
    pas_par_index = {}
    for ligne in lignes:
        if ligne.get("patient_id") != patient:
            raise SystemExit(f"STOP ligne d'index d'un autre patient dans {patient}")
        if ligne.get("partition") != stats.get("partition"):
            raise SystemExit(f"STOP partition de ligne ≠ partition méta pour {patient}")
        try:
            index = int(ligne["index_dans_npy"])
        except (KeyError, TypeError, ValueError) as erreur:
            raise SystemExit(f"STOP index illisible dans {patient} : {erreur}") from erreur
        pas_par_index[index] = controler_espacement(ligne, patient, index)
        indices.append(index)
    if indices != list(range(n_meta)):
        raise SystemExit(f"STOP les index de {patient} ne sont pas 0..{n_meta - 1}")
    return {
        "patient_id": patient,
        "schema": schema,
        "partition_meta": stats["partition"],
        "n": n_meta,
        "dtype_npy": "float32",
        "forme": forme,
        "pas_par_index": pas_par_index,
        "chemin_meta": chemin,
        "chemin_npy": PROCESSED / f"{patient}.npy",
    }


def controler_espacement(ligne, patient, index):
    """Pas en cm = espacement après resize, en mm, divisé par 10. Arrêt si l'axe n'est pas isotrope."""
    cles = (
        "espacement_ligne_mm",
        "espacement_colonne_mm",
        "espacement_ligne_apres_mm",
        "espacement_colonne_apres_mm",
    )
    for cle in cles:
        if ligne.get(cle) is None:
            raise SystemExit(f"STOP PixelSpacing manquant ({cle}) {patient} index {index}")
    try:
        natif_l = float(ligne["espacement_ligne_mm"])
        natif_c = float(ligne["espacement_colonne_mm"])
        apres_l = float(ligne["espacement_ligne_apres_mm"])
        apres_c = float(ligne["espacement_colonne_apres_mm"])
    except (TypeError, ValueError) as erreur:
        raise SystemExit(f"STOP PixelSpacing illisible {patient} index {index} : {erreur}") from erreur
    if min(natif_l, natif_c, apres_l, apres_c) <= 0:
        raise SystemExit(f"STOP PixelSpacing non positif {patient} index {index}")
    if abs(apres_l - apres_c) > TOLERANCE_ESPACEMENT:
        raise SystemExit(
            f"STOP espacement après resize non isotrope {patient} index {index} : "
            f"{apres_l} mm contre {apres_c} mm (tolérance {TOLERANCE_ESPACEMENT} mm)"
        )
    if abs(natif_l - natif_c) > TOLERANCE_ESPACEMENT:
        raise SystemExit(
            f"STOP PixelSpacing natif non isotrope {patient} index {index} : {natif_l} mm contre {natif_c} mm"
        )
    return {
        "espacement_ligne_mm": natif_l,
        "espacement_colonne_mm": natif_c,
        "espacement_ligne_apres_mm": apres_l,
        "espacement_colonne_apres_mm": apres_c,
        "pas_cm": apres_l / 10.0,
    }


def verifier_association(meta, affectation):
    patient = meta["patient_id"]
    split = affectation.get(patient)
    if split is None:
        raise SystemExit(f"STOP {patient} absent des trois splits")
    if meta["partition_meta"] != split:
        raise SystemExit(
            f"STOP partition méta {meta['partition_meta']} ≠ split {split} pour {patient}"
        )
    attendu = schema_attendu(patient, split)
    if meta["schema"] != attendu:
        raise SystemExit(
            f"STOP mauvais schéma pour {patient} : lu {meta['schema']}, attendu {attendu} ({split})"
        )
    meta["split"] = split
    meta["schema_attendu"] = attendu
    return meta


def lire_entete_npy(chemin):
    """En-tête seul. Le volume n'est pas chargé."""
    with chemin.open("rb") as fichier:
        magic = fichier.read(6)
        if magic != b"\x93NUMPY":
            raise SystemExit(f"STOP magic NPY inattendu : {chemin.name}")
        version = fichier.read(2)
        if len(version) != 2:
            raise SystemExit(f"STOP version NPY illisible : {chemin.name}")
        majeur = version[0]
        if majeur == 1:
            taille = int.from_bytes(fichier.read(2), "little")
        elif majeur in (2, 3):
            taille = int.from_bytes(fichier.read(4), "little")
        else:
            raise SystemExit(f"STOP version NPY {majeur} : {chemin.name}")
        texte = fichier.read(taille).decode("latin1").strip()
        decalage = fichier.tell()
    try:
        info = ast.literal_eval(texte)
    except (SyntaxError, ValueError) as erreur:
        raise SystemExit(f"STOP en-tête NPY illisible {chemin.name} : {erreur}") from erreur
    if bool(info.get("fortran_order")):
        raise SystemExit(f"STOP NPY en ordre Fortran : {chemin.name}")
    forme = tuple(int(v) for v in info["shape"])
    return {"shape": forme, "descr": str(info.get("descr")), "decalage": int(decalage)}


def verifier_npy(meta):
    """Contrôle forme, float32 et taille. N'ouvre pas les pixels des autres coupes."""
    chemin = meta["chemin_npy"]
    if not chemin.is_file():
        raise SystemExit(f"STOP volume absent : {chemin}")
    entete = lire_entete_npy(chemin)
    n = meta["n"]
    if entete["shape"] != (n, 256, 256):
        raise SystemExit(f"STOP forme NPY {entete['shape']} ≠ {(n, 256, 256)} pour {meta['patient_id']}")
    if entete["descr"] not in ("<f4", "|f4"):
        raise SystemExit(f"STOP dtype NPY {entete['descr']} pour {meta['patient_id']}, float32 little-endian attendu")
    attendu = entete["decalage"] + n * OCTETS_COUPE
    taille = chemin.stat().st_size
    if taille != attendu:
        raise SystemExit(
            f"STOP taille NPY {taille} ≠ en-tête {entete['decalage']} + {n} coupes pour {meta['patient_id']}"
        )
    meta["entete"] = entete
    return entete


def lire_une_coupe(meta, index):
    """Lit 256 Ko. Le reste du volume reste sur le disque."""
    if np is None:
        raise SystemExit("STOP lecture pixel avant l'import scientifique")
    entete = meta["entete"]
    n = entete["shape"][0]
    if not 0 <= int(index) < n:
        raise SystemExit(f"STOP index {index} hors volume {meta['patient_id']} (N={n})")
    decalage = entete["decalage"] + int(index) * OCTETS_COUPE
    with meta["chemin_npy"].open("rb") as fichier:
        fichier.seek(decalage)
        brut = fichier.read(OCTETS_COUPE)
    if len(brut) != OCTETS_COUPE:
        raise SystemExit(f"STOP coupe tronquée {meta['patient_id']} index {index}")
    coupe = np.frombuffer(brut, dtype="<f4").copy().reshape(256, 256)
    if coupe.dtype != np.float32 or coupe.shape != (256, 256):
        raise SystemExit(f"STOP coupe lue inattendue {meta['patient_id']} index {index}")
    if not np.isfinite(coupe).all():
        raise SystemExit(f"STOP NaN ou Inf dans x, {meta['patient_id']} index {index}")
    if float(coupe.min()) < 0.0 or float(coupe.max()) > 1.0:
        raise SystemExit(
            f"STOP x hors [0, 1] pour {meta['patient_id']} index {index} : "
            f"min {float(coupe.min())}, max {float(coupe.max())}"
        )
    return coupe


def verifier_config_physique():
    """Lit la config du prototype sans la réécrire. Les constantes du code doivent être les siennes."""
    if not CONFIG.is_file():
        raise SystemExit("STOP config/bruit.json absent")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    if int(cfg.get("n0_reference")) != N0_REFERENCE:
        raise SystemExit("STOP n0_reference de la config différent de 27000")
    if float(cfg.get("mu_eau_cm_inv")) != MU_EAU:
        raise SystemExit("STOP mu_eau de la config différent de 0.20")
    if cfg.get("circle") is not False:
        raise SystemExit("STOP la config du prototype n'a pas circle=false")
    return cfg


def verifier_csv_c219_172(pas):
    """Même verrou que le prototype, limité à la coupe de référence. Lecture seule."""
    if not INDEX_COUPES.is_file():
        raise SystemExit("STOP index_coupes.csv absent")
    trouve = None
    with INDEX_COUPES.open(encoding="utf-8-sig", newline="") as fichier:
        for entree in csv.DictReader(fichier):
            if entree.get("patient_id") == "C219" and int(entree.get("index_dans_npy", -1)) == 172:
                trouve = entree
                break
    if trouve is None:
        raise SystemExit("STOP ligne CSV absente pour C219 index 172")
    csv_l = float(trouve["espacement_ligne_apres_mm"])
    csv_c = float(trouve["espacement_colonne_apres_mm"])
    if abs(csv_l - pas["espacement_ligne_apres_mm"]) > TOLERANCE_ESPACEMENT:
        raise SystemExit("STOP espacement méta et CSV différents pour C219 index 172")
    if abs(csv_c - pas["espacement_colonne_apres_mm"]) > TOLERANCE_ESPACEMENT:
        raise SystemExit("STOP espacement colonne méta et CSV différents pour C219 index 172")


def theta_radon():
    """360 angles, 0 inclus, 180 exclu. Le dernier vaut 179,5."""
    theta = np.linspace(0.0, 180.0, 360, endpoint=False)
    if theta.shape != (360,) or float(theta[0]) != 0.0 or abs(float(theta[-1]) - 179.5) > 1e-9:
        raise SystemExit("STOP grille d'angles incorrecte")
    return theta


def vers_integrale(image, pas_cm):
    """Passe de x normalisé à la contribution de chaque pixel à l'intégrale.

    x = (HU_fenêtré + 1000) / 2000 est déjà dans le NPY.
    HU = x * 2000 - 1000, fenêtre [-1000, 1000].
    mu_rel = max(HU / 1000 + 1, 0). L'eau vaut 1, l'air au plancher vaut 0.
    f = mu_rel * mu_eau * pas_cm. mu_eau = 0,20 cm-1 est imposé, pas mesuré.
    """
    hu = image * 2000.0 - 1000.0
    mu_rel = np.maximum(hu / 1000.0 + 1.0, 0.0)
    integrale = mu_rel * MU_EAU * pas_cm
    return hu, mu_rel, integrale


def integrale_vers_image(integrale, pas_cm):
    """Inverse la même échelle, puis réapplique la fenêtre et le clip [0, 1]."""
    facteur = MU_EAU * pas_cm
    if facteur <= 0.0:
        raise SystemExit("STOP facteur mu_eau * pas_cm non positif")
    mu_rel = np.maximum(integrale / facteur, 0.0)
    hu = mu_rel * 1000.0 - 1000.0
    fraction_hu_sup = float(np.mean(hu > 1000.0))
    fraction_hu_inf = float(np.mean(hu < -1000.0))
    hu_fenetre = np.clip(hu, -1000.0, 1000.0)
    normalisee = (hu_fenetre + 1000.0) / 2000.0
    fraction_hors = float(np.mean((normalisee < 0.0) | (normalisee > 1.0)))
    normalisee = np.clip(normalisee, 0.0, 1.0)
    return {
        "mu_rel": mu_rel,
        "hu": hu,
        "image": normalisee,
        "fraction_hu_sup_1000": fraction_hu_sup,
        "fraction_hu_inf_1000": fraction_hu_inf,
        "fraction_hors_01_avant_clip": fraction_hors,
    }


def reconstruire(sinogramme, theta):
    """FBP rampe, sortie 256, circle imposé à False."""
    return iradon(
        sinogramme,
        theta=theta,
        output_size=256,
        filter_name="ramp",
        interpolation="linear",
        circle=CIRCLE,
        preserve_range=True,
    )


def metriques(reference, estimation):
    """PSNR et SSIM sur [0, 1]. RMSE_HU = RMSE * 2000, largeur de la fenêtre."""
    diff = estimation - reference
    mse = float(np.mean(diff ** 2))
    rmse = float(np.sqrt(mse))
    if mse == 0.0:
        psnr_formule = float("inf")
    else:
        psnr_formule = float(10.0 * np.log10((DATA_RANGE ** 2) / mse))
    psnr = float(peak_signal_noise_ratio(reference, estimation, data_range=DATA_RANGE))
    if np.isfinite(psnr_formule) and abs(psnr - psnr_formule) > 1e-6:
        raise SystemExit(f"STOP PSNR skimage {psnr} et formule {psnr_formule} divergent")
    ssim = float(structural_similarity(reference, estimation, data_range=DATA_RANGE))
    return {
        "psnr": psnr,
        "ssim": ssim,
        "rmse": rmse,
        "rmse_hu": rmse * 2000.0,
    }


def controler_sans_bruit(image, correlation, ecart_absolu, hu):
    """Mêmes garde-fous que le prototype, avant d'ajouter le bruit. Ce ne sont pas des seuils cliniques."""
    problemes = []
    if not np.isfinite(image).all() or not np.isfinite(hu).all():
        problemes.append("NaN ou Inf dans la reconstruction sans bruit")
    if float(np.std(image)) < ECART_TYPE_MIN:
        problemes.append("reconstruction sans bruit presque constante")
    if not np.isfinite(correlation) or correlation < CORR_MIN_SANS_BRUIT:
        problemes.append(f"correlation sans bruit trop basse : {correlation}")
    if ecart_absolu > EAM_MAX_SANS_BRUIT:
        problemes.append(f"ecart absolu moyen trop grand : {ecart_absolu}")
    fraction_sauvage = float(np.mean((hu < -1500.0) | (hu > 3000.0)))
    if fraction_sauvage > FRACTION_HU_SAUVAGE_MAX:
        problemes.append(f"fraction HU hors [-1500, 3000] : {fraction_sauvage}")
    return problemes


def correlation_centree(reference, estimation):
    centre_ref = reference - float(np.mean(reference))
    centre_est = estimation - float(np.mean(estimation))
    denominateur = float(np.sqrt(np.sum(centre_ref ** 2) * np.sum(centre_est ** 2)))
    if denominateur == 0.0:
        return float("nan")
    return float(np.sum(centre_ref * centre_est) / denominateur)


def simuler_poisson(sinogramme, patient_id, index, dose_code):
    """lambda = N0 * exp(-p), puis p_bruité = -log(max(comptes, 1) / N0).

    Les comptes nuls sont comptés avant le plancher. La graine dépend du patient,
    de l'index et du code de dose. Deux appels avec les mêmes entiers redonnent
    le même tableau.
    """
    n0 = n0_attendu(dose_code)
    graine = graine_liste(patient_id, index, dose_code)
    generateur = np.random.default_rng(np.random.SeedSequence(graine))
    lam = n0 * np.exp(-sinogramme)
    if np.any(lam < 0.0) or not np.isfinite(lam).all():
        raise SystemExit(f"STOP lambda non fini {patient_id} index {index} dose {dose_code}")
    comptes = generateur.poisson(lam)
    zeros = int(np.count_nonzero(comptes == 0))
    total = int(comptes.size)
    projection = -np.log(np.maximum(comptes, 1) / float(n0))
    if not np.isfinite(projection).all():
        raise SystemExit(f"STOP projection bruitée non finie {patient_id} index {index} dose {dose_code}")
    return projection, {
        "dose_code": int(dose_code),
        "N0": int(n0),
        "graine": graine,
        "counts_zeros": zeros,
        "counts_total": total,
        "pct_counts_egal_0": 100.0 * zeros / total,
    }


def simuler_coupe(image_f32, pas_cm, patient_id, index):
    """Une coupe, l'aller-retour sans bruit, puis les deux doses. circle reste False."""
    if CIRCLE is not False:
        raise SystemExit("STOP circle doit rester False")
    image = np.asarray(image_f32, dtype=np.float64)
    _hu, _mu, integrale = vers_integrale(image, pas_cm)
    theta = theta_radon()
    sinogramme = radon(integrale, theta=theta, circle=CIRCLE, preserve_range=True)
    if not np.isfinite(sinogramme).all():
        raise SystemExit(f"STOP sinogramme non fini {patient_id} index {index}")
    f_hat = reconstruire(sinogramme, theta)
    if not np.isfinite(f_hat).all():
        raise SystemExit(f"STOP FBP sans bruit non finie {patient_id} index {index}")
    retour = integrale_vers_image(f_hat, pas_cm)
    mesures_sb = metriques(image, retour["image"])
    correlation = correlation_centree(image, retour["image"])
    ecart_absolu = float(np.mean(np.abs(retour["image"] - image)))
    problemes = controler_sans_bruit(retour["image"], correlation, ecart_absolu, retour["hu"])
    if problemes:
        raise SystemExit(
            "STOP avant le bruit, "
            f"{patient_id} index {index} : " + " | ".join(problemes)
        )
    doses = {}
    for dose_code, _n0 in DOSES:
        projection, bruit = simuler_poisson(sinogramme, patient_id, index, dose_code)
        f_dose = reconstruire(projection, theta)
        if not np.isfinite(f_dose).all():
            raise SystemExit(f"STOP FBP dose {dose_code} non finie {patient_id} index {index}")
        retour_dose = integrale_vers_image(f_dose, pas_cm)
        mesures = metriques(image, retour_dose["image"])
        if not all(np.isfinite(mesures[cle]) for cle in ("psnr", "ssim", "rmse")):
            raise SystemExit(f"STOP métriques non finies {patient_id} index {index} dose {dose_code}")
        doses[int(dose_code)] = {
            "image": retour_dose["image"],
            "mesures": mesures,
            "bruit": bruit,
            "fraction_hors_01_avant_clip": retour_dose["fraction_hors_01_avant_clip"],
        }
    return {
        "sans_bruit": retour["image"],
        "mesures_sans_bruit": mesures_sb,
        "doses": doses,
    }


def controler_image_sortie(image, etiquette):
    """Le clip du prototype ramène y dans [0, 1]. Un dépassement est un arrêt, pas un silence."""
    tableau = np.asarray(image)
    if tableau.shape != (256, 256):
        raise SystemExit(f"STOP shape {tableau.shape} pour {etiquette}")
    if not np.isfinite(tableau).all():
        raise SystemExit(f"STOP NaN ou Inf dans {etiquette}")
    mini = float(np.min(tableau))
    maxi = float(np.max(tableau))
    if mini < 0.0 or maxi > 1.0:
        raise SystemExit(
            f"STOP {etiquette} hors [0, 1] après clip : min {mini}, max {maxi}. "
            "Le retour du prototype clippe (HU fenêtré + 1000) / 2000 dans [0, 1]."
        )
    return mini, maxi


def en_float32(image):
    sortie = np.ascontiguousarray(image, dtype=np.float32)
    if sortie.dtype != np.float32:
        raise SystemExit("STOP le cast float32 a échoué")
    controler_image_sortie(sortie, "float32")
    return sortie


def sauver_npy_2d(chemin, image32):
    """Écrit une coupe pilote. Un fichier final déjà présent n'est pas réécrit."""
    chemin = exiger_sortie(chemin, "pilote")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.is_file() and chemin.stat().st_size > 0:
        existant = np.load(chemin, allow_pickle=False)
        if existant.shape == image32.shape and existant.dtype == np.float32 and np.array_equal(existant, image32):
            return "deja_identique"
        raise SystemExit(f"STOP fichier pilote déjà présent et différent, non écrasé : {chemin}")
    part = chemin.with_name(chemin.name + ".part")
    if part.exists():
        part.unlink()
    with part.open("wb") as fichier:
        np.save(fichier, image32, allow_pickle=False)
    os.replace(part, chemin)
    return "ecrit"


def npy_volume_valide(chemin, n):
    if not chemin.is_file():
        return False
    try:
        entete = lire_entete_npy(chemin)
    except SystemExit:
        return False
    if entete["descr"] not in ("<f4", "|f4"):
        return False
    if entete["shape"] != (int(n), 256, 256):
        return False
    return chemin.stat().st_size == entete["decalage"] + int(n) * OCTETS_COUPE


def pixels_volume_ok(chemin, n):
    """En-tête déjà accepté. Refuse NaN, Inf, ou une valeur hors [0, 1]."""
    if np is None:
        raise SystemExit("STOP contrôle pixel avant l'import scientifique")
    volume = np.load(chemin, mmap_mode="r")
    try:
        if volume.dtype != np.float32 or tuple(int(v) for v in volume.shape) != (int(n), 256, 256):
            return False
        for debut in range(0, int(n), 32):
            bloc = np.asarray(volume[debut:debut + 32])
            if not np.isfinite(bloc).all():
                return False
            if float(bloc.min()) < 0.0 or float(bloc.max()) > 1.0:
                return False
        return True
    finally:
        mapping = getattr(volume, "_mmap", None)
        if mapping is not None:
            mapping.close()
        del volume


def volume_y_valide(chemin, n):
    """Reprise : taille, shape, dtype, puis pixels. Un .part n'est pas un volume fini."""
    if not npy_volume_valide(chemin, n):
        return False
    return pixels_volume_ok(chemin, n)


def coupes_pilote_demandees():
    """Liste fermée. Pas une boucle sur les 99 patients.

    C219 a 344 coupes : 344 // 2 = 172, donc le second index ne peut pas être
    N // 2 sans répéter la coupe du prototype. La consigne permet 0 ou N // 2 :
    on prend 0.
    """
    return (
        {"patient": "C219", "index": 172, "role": "train_plat_reproductibilite_prototype"},
        {"patient": "C219", "index": 0, "role": "train_plat_autre_index_0_car_N_sur_2_vaut_172"},
        {"patient": "C238", "index": "milieu", "role": "train_plat_autre_patient_petit"},
        {"patient": "C001", "index": "milieu", "role": "validation_plat"},
        {"patient": "C095", "index": "milieu", "role": "validation_imbrique"},
        {"patient": "C009", "index": "milieu", "role": "test_imbrique"},
    )


def choisir_remplacement(demande, affectation, deja):
    """Si le patient nommé manque ou si son schéma est faux, prend le plus proche du même split."""
    patient = demande["patient"]
    split = affectation.get(patient)
    if split is None:
        raise SystemExit(f"STOP impossible de remplacer {patient} : split inconnu")
    schema = schema_attendu(patient, split)
    n_vise = None
    chemin_meta = PROCESSED / f"{patient}.meta.json"
    if chemin_meta.is_file():
        try:
            n_vise = int(json.loads(chemin_meta.read_text(encoding="utf-8")).get("coupes_enregistrees") or 0)
        except (json.JSONDecodeError, TypeError, ValueError, AttributeError):
            n_vise = None
    meilleur = None
    for candidat in (SPLITS / f"{split}.txt").read_text(encoding="utf-8-sig").splitlines():
        candidat = candidat.strip()
        if not candidat or candidat == patient or candidat in deja:
            continue
        if schema_attendu(candidat, split) != schema:
            continue
        if not (PROCESSED / f"{candidat}.meta.json").is_file():
            continue
        if not (PROCESSED / f"{candidat}.npy").is_file():
            continue
        try:
            meta = verifier_association(lire_meta(candidat), affectation)
            verifier_npy(meta)
        except SystemExit:
            continue
        ecart = 0 if n_vise is None else abs(meta["n"] - n_vise)
        if meilleur is None or (ecart, candidat) < meilleur[0]:
            meilleur = ((ecart, candidat), meta)
    if meilleur is None:
        raise SystemExit(f"STOP aucun remplaçant pour {patient}")
    meta = meilleur[1]
    return meta, (
        f"{patient} inutilisable, remplacé par {meta['patient_id']} "
        f"({split}, {meta['schema']}, N={meta['n']})"
    )


def resoudre_demandes(affectation):
    resolues = []
    notes = []
    deja = set()
    for demande in coupes_pilote_demandees():
        patient = demande["patient"]
        meta = None
        try:
            if not (PROCESSED / f"{patient}.meta.json").is_file() or not (PROCESSED / f"{patient}.npy").is_file():
                raise SystemExit(f"STOP fichier manquant pour {patient}")
            meta = verifier_association(lire_meta(patient), affectation)
            verifier_npy(meta)
        except SystemExit as erreur:
            meta, note = choisir_remplacement(demande, affectation, deja)
            notes.append(f"{note}. Cause : {erreur}")
            patient = meta["patient_id"]
        if demande["index"] == "milieu":
            index = meta["n"] // 2
            if index == 172 and patient != "C219":
                index = 0
                notes.append(
                    f"{patient} : N // 2 valait 172, index 0 retenu pour ne pas répéter la coupe du prototype."
                )
        else:
            index = int(demande["index"])
        if not 0 <= index < meta["n"]:
            raise SystemExit(f"STOP index {index} hors de {patient} (N={meta['n']})")
        if patient == "C219" and index == 172:
            verifier_csv_c219_172(meta["pas_par_index"][index])
        deja.add(patient)
        resolues.append({"demande": demande, "meta": meta, "index": index, "patient": patient})
    return resolues, notes


def lire_reference_prototype():
    """Relit le CSV du prototype sans le modifier. Un chiffre différent des chaînes connues arrête."""
    chemin = PROTOTYPE / "metriques.csv"
    with chemin.open(encoding="utf-8", newline="") as fichier:
        lignes = list(csv.DictReader(fichier))
    if [ligne["cas"] for ligne in lignes] != ["sans_bruit", "dose_25", "dose_10"]:
        raise SystemExit("STOP metriques.csv du prototype a changé de cas")
    for ligne in lignes:
        cas = ligne["cas"]
        if ligne["psnr"] != PSNR_PROTOTYPE[cas]:
            raise SystemExit(f"STOP PSNR prototype inattendu pour {cas} : {ligne['psnr']}")
        if ligne["ssim"] != SSIM_PROTOTYPE[cas]:
            raise SystemExit(f"STOP SSIM prototype inattendu pour {cas} : {ligne['ssim']}")
        if ligne["rmse"] != RMSE_PROTOTYPE[cas]:
            raise SystemExit(f"STOP RMSE prototype inattendu pour {cas} : {ligne['rmse']}")
    return {ligne["cas"]: ligne for ligne in lignes}


def comparer_au_prototype(resultat):
    """Échec si la chaîne .12g diffère du CSV. L'écart est conservé, pas arrondi pour passer."""
    mesures = {
        "sans_bruit": resultat["mesures_sans_bruit"],
        "dose_25": resultat["doses"][25]["mesures"],
        "dose_10": resultat["doses"][10]["mesures"],
    }
    ecarts = []
    for cas, reference in (
        ("sans_bruit", PSNR_PROTOTYPE),
        ("dose_25", PSNR_PROTOTYPE),
        ("dose_10", PSNR_PROTOTYPE),
    ):
        for cle, table in (("psnr", PSNR_PROTOTYPE), ("ssim", SSIM_PROTOTYPE), ("rmse", RMSE_PROTOTYPE)):
            obtenu = formater(mesures[cas][cle])
            attendu = table[cas]
            if obtenu != attendu:
                ecarts.append(
                    {
                        "cas": cas,
                        "metrique": cle,
                        "attendu_csv": attendu,
                        "obtenu": obtenu,
                        "obtenu_brut": mesures[cas][cle],
                        "echec": True,
                    }
                )
    return ecarts


def chemin_coupe_pilote(patient, index, dose_code):
    return PILOTE / "coupes" / f"{patient}_i{int(index):04d}_{nom_dose(dose_code)}.npy"


def sauver_figure(chemin, patient, index, image_x, sans_bruit, dose25, dose10):
    chemin = exiger_sortie(chemin, "pilote")
    if chemin.is_file() and chemin.stat().st_size > 0:
        raise SystemExit(f"STOP figure déjà présente, non régénérée : {chemin}")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    figure, axes = plt.subplots(1, 4, figsize=(14.5, 4.0), constrained_layout=True)
    panneaux = (
        ("x", image_x),
        ("FBP sans bruit", sans_bruit),
        ("dose 25", dose25),
        ("dose 10", dose10),
    )
    for axe, (titre, image) in zip(axes, panneaux):
        axe.imshow(image, cmap="gray", vmin=0.0, vmax=1.0, interpolation="nearest")
        axe.set_title(titre)
        axe.set_xticks([])
        axe.set_yticks([])
    figure.suptitle(f"{patient} index {index} — x et reconstructions [0, 1]")
    # Le suffixe doit rester .png : Matplotlib choisit le format d'après l'extension.
    part = chemin.with_name(chemin.stem + ".part.png")
    try:
        figure.savefig(part, dpi=120)
    finally:
        plt.close(figure)
    os.replace(part, chemin)


def signatures_protegees():
    fichiers = [
        RACINE / "medrestore" / "simuler_bruit.py",
        CONFIG,
        PROTOTYPE / "metriques.csv",
        PROTOTYPE / "rapport.md",
        PROTOTYPE / "parametres.json",
        PROTOTYPE / "chemins_session.json",
        SPLITS / "train.txt",
        SPLITS / "validation.txt",
        SPLITS / "test.txt",
        SPLITS / "protocole.json",
    ]
    if PROTOTYPE.is_dir():
        fichiers.extend(sorted(PROTOTYPE.glob("*.png")))
    return {str(chemin.resolve()): signature(chemin) for chemin in fichiers if chemin.is_file()}


def colonnes_index():
    return [
        "patient_id",
        "index_dans_npy",
        "split",
        "schema",
        "role",
        "n_coupes",
        "espacement_ligne_mm",
        "espacement_ligne_apres_mm",
        "espacement_colonne_apres_mm",
        "pas_cm",
        "cas",
        "dose_code",
        "N0",
        "graine",
        "psnr",
        "ssim",
        "rmse",
        "rmse_hu",
        "pct_counts_egal_0",
        "counts_zeros",
        "counts_total",
        "y_dtype",
        "y_shape",
        "y_min",
        "y_max",
        "nan",
        "chemin_x",
        "chemin_y",
        "statut",
    ]


def ecrire_index(chemin, lignes, mode):
    tampon = []
    tampon.append(",".join(colonnes_index()))
    for ligne in lignes:
        valeurs = []
        for cle in colonnes_index():
            texte = "" if ligne.get(cle) is None else str(ligne[cle])
            if any(caractere in texte for caractere in ",\"\n"):
                texte = '"' + texte.replace('"', '""') + '"'
            valeurs.append(texte)
        tampon.append(",".join(valeurs))
    ecrire_texte_atomique(chemin, "\n".join(tampon) + "\n", mode)


def executer_pilote(libre_c_avant, libre_f_avant):
    """Quelques coupes nommées. N'écrit pas dans paires/y et ne marque aucun patient terminé."""
    if libre_f_avant - ESTIMATION_PILOTE_OCTETS < SEUIL_F_OCTETS:
        raise SystemExit(
            f"STOP le pilote ferait passer F: sous 10 Go : libre {libre_f_avant}, "
            f"estimation {ESTIMATION_PILOTE_OCTETS}"
        )
    avant = signatures_protegees()
    verifier_config_physique()
    lire_reference_prototype()
    affectation = charger_splits()
    resolues, notes = resoudre_demandes(affectation)
    # Un patient à la fois, et une seule coupe en mémoire.
    resultats = []
    for item in resolues:
        meta = item["meta"]
        index = item["index"]
        pas = meta["pas_par_index"][index]
        coupe = lire_une_coupe(meta, index)
        produit = simuler_coupe(coupe, pas["pas_cm"], meta["patient_id"], index)
        images32 = {}
        for dose_code in (25, 10):
            controler_image_sortie(produit["doses"][dose_code]["image"], f"{meta['patient_id']} i{index} dose {dose_code}")
            images32[dose_code] = en_float32(produit["doses"][dose_code]["image"])
            destination = chemin_coupe_pilote(meta["patient_id"], index, dose_code)
            sauver_npy_2d(destination, images32[dose_code])
            produit["doses"][dose_code]["chemin_y"] = str(destination)
            produit["doses"][dose_code]["y32"] = images32[dose_code]
        controler_image_sortie(produit["sans_bruit"], f"{meta['patient_id']} i{index} sans bruit")
        item["produit"] = produit
        item["x32"] = en_float32(coupe)
        resultats.append(item)
        del coupe

    references = [item for item in resultats if item["patient"] == "C219" and item["index"] == 172]
    if len(references) != 1:
        bit_a_bit = False
        ecarts = [
            {
                "cas": "C219/172",
                "metrique": "presence",
                "attendu_csv": "coupe presente",
                "obtenu": f"{len(references)}",
                "obtenu_brut": None,
                "echec": True,
            }
        ]
        notes.append("ÉCHEC : C219 index 172 absent, comparaison au prototype et test bit à bit non faits.")
    else:
        reference = references[0]
        # Second passage entier. La graine est reconstruite, pas gardée du premier tirage.
        coupe_2 = lire_une_coupe(reference["meta"], 172)
        second = simuler_coupe(
            coupe_2,
            reference["meta"]["pas_par_index"][172]["pas_cm"],
            "C219",
            172,
        )
        y_a = reference["produit"]["doses"][25]["y32"]
        y_b = en_float32(second["doses"][25]["image"])
        bit_a_bit = bool(np.array_equal(y_a, y_b) and y_a.tobytes() == y_b.tobytes())
        ecarts = comparer_au_prototype(reference["produit"])
        del coupe_2, second

    for item in resultats:
        figure = PILOTE / "figures" / f"{item['patient']}_i{item['index']:04d}_comparaison.png"
        sauver_figure(
            figure,
            item["patient"],
            item["index"],
            item["x32"],
            item["produit"]["sans_bruit"],
            item["produit"]["doses"][25]["image"],
            item["produit"]["doses"][10]["image"],
        )
        item["figure"] = str(figure)

    lignes = []
    for item in resultats:
        pas = item["meta"]["pas_par_index"][item["index"]]
        base = {
            "patient_id": item["patient"],
            "index_dans_npy": item["index"],
            "split": item["meta"]["split"],
            "schema": item["meta"]["schema"],
            "role": item["demande"]["role"],
            "n_coupes": item["meta"]["n"],
            "espacement_ligne_mm": formater(pas["espacement_ligne_mm"]),
            "espacement_ligne_apres_mm": formater(pas["espacement_ligne_apres_mm"]),
            "espacement_colonne_apres_mm": formater(pas["espacement_colonne_apres_mm"]),
            "pas_cm": formater(pas["pas_cm"]),
            "chemin_x": str(item["meta"]["chemin_npy"]),
        }
        sb = item["produit"]["mesures_sans_bruit"]
        lignes.append(
            {
                **base,
                "cas": "sans_bruit",
                "dose_code": "",
                "N0": "",
                "graine": "",
                "psnr": formater(sb["psnr"]),
                "ssim": formater(sb["ssim"]),
                "rmse": formater(sb["rmse"]),
                "rmse_hu": formater(sb["rmse_hu"]),
                "pct_counts_egal_0": "",
                "counts_zeros": "",
                "counts_total": "",
                "y_dtype": "",
                "y_shape": "",
                "y_min": "",
                "y_max": "",
                "nan": "false",
                "chemin_y": "",
                "statut": "pilote_mesure",
            }
        )
        for dose_code in (25, 10):
            bloc = item["produit"]["doses"][dose_code]
            y32 = bloc["y32"]
            lignes.append(
                {
                    **base,
                    "cas": f"dose_{dose_code}",
                    "dose_code": str(dose_code),
                    "N0": str(bloc["bruit"]["N0"]),
                    "graine": json.dumps(bloc["bruit"]["graine"]),
                    "psnr": formater(bloc["mesures"]["psnr"]),
                    "ssim": formater(bloc["mesures"]["ssim"]),
                    "rmse": formater(bloc["mesures"]["rmse"]),
                    "rmse_hu": formater(bloc["mesures"]["rmse_hu"]),
                    "pct_counts_egal_0": formater(bloc["bruit"]["pct_counts_egal_0"]),
                    "counts_zeros": str(bloc["bruit"]["counts_zeros"]),
                    "counts_total": str(bloc["bruit"]["counts_total"]),
                    "y_dtype": "float32",
                    "y_shape": "(256, 256)",
                    "y_min": formater(float(y32.min())),
                    "y_max": formater(float(y32.max())),
                    "nan": "false",
                    "chemin_y": bloc["chemin_y"],
                    "statut": "pilote_mesure",
                }
            )

    apres_fichiers = signatures_protegees()
    if avant != apres_fichiers:
        raise SystemExit("STOP un fichier protégé a changé pendant le pilote")
    libre_c_apres = disque_libre("C:\\")
    libre_f_apres = disque_libre("F:\\")
    if libre_f_apres < SEUIL_F_OCTETS:
        raise SystemExit(f"STOP F: est passé sous 10 Go : {libre_f_apres}")

    ecrire_rapports_pilote_termine(
        lignes=lignes,
        notes=notes,
        bit_a_bit=bit_a_bit,
        ecarts=ecarts,
        libre_c_avant=libre_c_avant,
        libre_f_avant=libre_f_avant,
        libre_c_apres=libre_c_apres,
        libre_f_apres=libre_f_apres,
        resultats=resultats,
    )
    return {"bit_a_bit": bit_a_bit, "ecarts": ecarts, "notes": notes}


def ecrire_rapports_pilote_termine(lignes, notes, bit_a_bit, ecarts, libre_c_avant, libre_f_avant, libre_c_apres, libre_f_apres, resultats):
    for chemin in (PILOTE / "rapport_pilote.md", PILOTE / "rapport_controles.md", PILOTE / "index_pilote.csv", PILOTE / "etat_pilote.json"):
        if chemin.is_file() and not marquer_autorise_remplacement(chemin):
            raise SystemExit(f"STOP rapport pilote déjà valide, non écrasé : {chemin}")
    verdict_bits = "égal bit à bit" if bit_a_bit else "ÉCHEC bit à bit"
    if ecarts:
        verdict_proto = "ÉCHEC : au moins une chaîne .12g diffère du CSV du prototype"
    else:
        verdict_proto = "les chaînes .12g de PSNR, SSIM et RMSE coïncident avec metriques.csv"
    lignes_mesures = []
    for ligne in lignes:
        lignes_mesures.append(
            f"- {ligne['patient_id']} index {ligne['index_dans_npy']} {ligne['cas']} : "
            f"PSNR {ligne['psnr']}, SSIM {ligne['ssim']}, RMSE {ligne['rmse']}, "
            f"RMSE_HU {ligne['rmse_hu']}, comptes nuls {ligne['pct_counts_egal_0']}"
        )
    texte_ecarts = "\n".join(
        f"- ÉCHEC {item['cas']} {item['metrique']} : CSV {item['attendu_csv']}, obtenu {item['obtenu']}"
        for item in ecarts
    ) or "- Aucun écart de chaîne .12g sur PSNR, SSIM et RMSE de C219 index 172."
    rapport = f"""statut: pilote_termine

# Pilote Partie B

UTC : {utc_now()}

Ce pilote n'est pas la génération des 32 073 coupes. Aucun patient n'est marqué terminé dans `outputs/partie_b/paires`.

## Espace

- C: avant : {libre_c_avant} octets
- F: avant : {libre_f_avant} octets
- C: après : {libre_c_apres} octets
- F: après : {libre_f_apres} octets

## Métriques mesurées

{chr(10).join(lignes_mesures)}

## Reproductibilité

C219 index 172, dose 25, second passage : {verdict_bits}.

## Prototype

{verdict_proto}

{texte_ecarts}

## Notes

{chr(10).join('- ' + note for note in notes) if notes else '- Aucun remplacement de patient.'}
"""
    controles = f"""statut: pilote_termine

# Contrôles du pilote

UTC : {utc_now()}

- NaN / Inf : aucun sur les coupes écrites, sinon l'exécution se serait arrêtée.
- Shape : (256, 256), dtype float32, valeurs dans [0, 1] après le clip du retour.
- Splits : un patient, un seul fichier parmi train, validation, test. L'index enregistre ce split.
- Bit à bit dose 25 de C219 index 172 : {verdict_bits}.
- Comparaison au prototype : {verdict_proto}
{texte_ecarts}
- Génération complète : non lancée.
- Dossier du prototype et Partie A : signatures inchangées.
"""
    etat = {
        "statut": "pilote_termine",
        "generation_complete": False,
        "ceci_nest_pas_la_generation_complete": True,
        "patients_marques_termines_dans_paires": [],
        "aucun_patient_termine_dans_paires": True,
        "paires_y_ecrit": False,
        "bit_a_bit_C219_172_dose25": bit_a_bit,
        "ecarts_prototype": ecarts,
        "n_coupes_pilote": len(resultats),
        "utc": utc_now(),
    }
    ecrire_texte_atomique(PILOTE / "rapport_pilote.md", rapport, "pilote")
    ecrire_texte_atomique(PILOTE / "rapport_controles.md", controles, "pilote")
    ecrire_index(PILOTE / "index_pilote.csv", lignes, "pilote")
    ecrire_texte_atomique(
        PILOTE / "etat_pilote.json",
        json.dumps(etat, ensure_ascii=False, indent=2) + "\n",
        "pilote",
    )


def ecrire_suivi_generation(metas, termines, statut, note):
    """État, bilan et rapport sous paires/. N'ouvre pas les pixels."""
    par_id = {meta["patient_id"]: meta for meta in metas}
    coupes = sum(par_id[pid]["n"] for pid in termines)
    etat = {
        "statut": statut,
        "patients_termines": len(termines),
        "patients_attendus": 99,
        "coupes_terminees": coupes,
        "coupes_attendues": COUPES_ATTENDUES,
        "fichiers_dose25": len(termines),
        "fichiers_dose10": len(termines),
        "dernier": note,
        "utc": utc_now(),
        "generation_complete_cohorte": len(termines) == 99 and statut == "termine",
    }
    ecrire_texte_atomique(
        PAIRES / "etat_generation.json",
        json.dumps(etat, ensure_ascii=False, indent=2) + "\n",
        "complet",
    )
    colonnes = [
        "patient_id",
        "split",
        "schema",
        "n_coupes",
        "octets_dose25",
        "octets_dose10",
        "chemin_dose25",
        "chemin_dose10",
    ]
    lignes = []
    for pid in termines:
        meta = par_id[pid]
        c25 = chemin_y_complet(pid, 25)
        c10 = chemin_y_complet(pid, 10)
        lignes.append(
            {
                "patient_id": pid,
                "split": meta["split"],
                "schema": meta["schema"],
                "n_coupes": str(meta["n"]),
                "octets_dose25": str(c25.stat().st_size) if c25.is_file() else "",
                "octets_dose10": str(c10.stat().st_size) if c10.is_file() else "",
                "chemin_dose25": str(c25),
                "chemin_dose10": str(c10),
            }
        )
    chemin_csv = exiger_sortie(PAIRES / "bilan_patients.csv", "complet")
    part = chemin_csv.with_name(chemin_csv.name + ".part")
    chemin_csv.parent.mkdir(parents=True, exist_ok=True)
    with part.open("w", encoding="utf-8", newline="\n") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=colonnes, lineterminator="\n")
        auteur.writeheader()
        auteur.writerows(lignes)
    os.replace(part, chemin_csv)
    rapport = (
        f"statut: {statut}\n\n"
        f"# Génération Partie B\n\n"
        f"UTC : {etat['utc']}\n\n"
        f"- Patients : {len(termines)} / 99\n"
        f"- Coupes : {coupes} / {COUPES_ATTENDUES}\n"
        f"- Fichiers dose25 : {len(termines)}\n"
        f"- Fichiers dose10 : {len(termines)}\n"
        f"- Dernier : {note}\n"
        f"- N0 dose25 = 6750 (code 25), N0 dose10 = 2700 (code 10)\n"
        f"- x n'est pas dupliqué\n"
        f"- Prototype C219 : non modifié par ce rapport\n"
    )
    ecrire_texte_atomique(PAIRES / "rapports" / "rapport_generation.md", rapport + "\n", "complet")


def verifier_reproductibilite_c219(meta):
    """Relance la coupe 172 et compare les chaînes .12g au CSV. N'écrit pas dans le prototype."""
    if meta["patient_id"] != "C219":
        return
    if 172 not in meta["pas_par_index"]:
        raise SystemExit("STOP C219 sans index 172")
    journal("C219_172_COMPARAISON début")
    lire_reference_prototype()
    verifier_csv_c219_172(meta["pas_par_index"][172])
    coupe = lire_une_coupe(meta, 172)
    produit = simuler_coupe(coupe, meta["pas_par_index"][172]["pas_cm"], "C219", 172)
    ecarts = comparer_au_prototype(produit)
    del coupe, produit
    if ecarts:
        lignes = "\n".join(
            f"- {item['cas']} {item['metrique']} : attendu {item['attendu_csv']}, obtenu {item['obtenu']}"
            for item in ecarts
        )
        texte = (
            "statut: stop_ecart_prototype\n\n"
            "# STOP C219 index 172\n\n"
            "Les chaînes .12g diffèrent du CSV du prototype. "
            "Le dossier du prototype n'a pas été modifié.\n\n"
            f"{lignes}\n"
        )
        ecrire_texte_atomique(PAIRES / "rapports" / "rapport_generation.md", texte, "complet")
        raise SystemExit("STOP écart C219 index 172 hors arrondi (.12g). Prototype non modifié.")
    journal("C219_172_OK chaînes .12g identiques au CSV du prototype")


def executer_complet(confirmation, libre_f):
    """Un patient à la fois, vers paires/y/dose25 et dose10. N'est atteint que si le CLI le demande."""
    if confirmation != "je-confirme-les-32073-coupes":
        raise SystemExit("STOP mode complet refusé sans la confirmation explicite")
    affectation = charger_splits()
    verifier_config_physique()
    ordre = []
    for nom in ("train", "validation", "test"):
        for patient in (SPLITS / f"{nom}.txt").read_text(encoding="utf-8-sig").splitlines():
            patient = patient.strip()
            if patient:
                ordre.append(patient)
    if len(ordre) != 99 or len(set(ordre)) != 99:
        raise SystemExit("STOP le mode complet n'a pas 99 patients distincts")
    restant = 0
    metas = []
    for patient in ordre:
        meta = verifier_association(lire_meta(patient), affectation)
        verifier_npy(meta)
        metas.append(meta)
        for dose_code, _n0 in DOSES:
            chemin = chemin_y_complet(patient, dose_code)
            if not volume_y_valide(chemin, meta["n"]):
                restant += meta["n"] * OCTETS_COUPE + 4096
    total_coupes = sum(meta["n"] for meta in metas)
    if total_coupes != COUPES_ATTENDUES:
        raise SystemExit(f"STOP {total_coupes} coupes, {COUPES_ATTENDUES} attendues")
    if libre_f - restant < SEUIL_F_OCTETS:
        raise SystemExit(
            f"STOP F: passerait sous 10 Go : libre {libre_f}, reste à écrire {restant}"
        )
    journal(
        f"COMPLET_DEBUT patients=99 coupes={total_coupes} reste_octets={restant} F_LIBRE={libre_f}"
    )
    termines = []
    ecrire_suivi_generation(metas, termines, "en_cours", "démarrage")
    for meta in metas:
        libre_maintenant = disque_libre("F:\\")
        besoin = 0
        for dose_code, _n0 in DOSES:
            if not npy_volume_valide(chemin_y_complet(meta["patient_id"], dose_code), meta["n"]):
                besoin += meta["n"] * OCTETS_COUPE + 4096
        if libre_maintenant - besoin < SEUIL_F_OCTETS:
            ecrire_suivi_generation(
                metas,
                termines,
                "arret_espace",
                f"{meta['patient_id']} F={libre_maintenant} besoin={besoin}",
            )
            raise SystemExit(
                f"STOP F: passerait sous 10 Go avant {meta['patient_id']} : "
                f"libre {libre_maintenant}, besoin {besoin}"
            )
        generer_un_patient(meta)
        if meta["patient_id"] == "C219":
            verifier_reproductibilite_c219(meta)
        termines.append(meta["patient_id"])
        statut = "termine" if len(termines) == 99 else "en_cours"
        ecrire_suivi_generation(metas, termines, statut, meta["patient_id"])
        journal(f"PATIENT_OK {meta['patient_id']} {len(termines)}/99")
    for meta in metas:
        etat = PAIRES / "etats_patients" / f"{meta['patient_id']}.json"
        doses_ok = all(
            volume_y_valide(chemin_y_complet(meta["patient_id"], dose_code), meta["n"])
            for dose_code, _n0 in DOSES
        )
        if not (etat.is_file() and doses_ok):
            raise SystemExit(f"STOP cohorte incomplète : {meta['patient_id']}")
    journal("COMPLET_OK")


def fermer_memmap(tableau):
    """Ferme le handle Windows avant le renommage, sinon os.replace échoue."""
    tableau.flush()
    mapping = getattr(tableau, "_mmap", None)
    if mapping is not None:
        mapping.close()


def index_patient_deja_complet(meta):
    chemin = PAIRES / "index.csv"
    if not chemin.is_file():
        return False
    with chemin.open(encoding="utf-8", newline="") as fichier:
        nombre = sum(1 for ligne in csv.DictReader(fichier) if ligne.get("patient_id") == meta["patient_id"])
    return nombre == meta["n"]


def enregistrer_index_complet(meta):
    """Une ligne par coupe. x n'est pas recopié : seul son chemin est écrit."""
    if index_patient_deja_complet(meta):
        return
    chemin = exiger_sortie(PAIRES / "index.csv", "complet")
    colonnes = [
        "patient_id",
        "index_dans_npy",
        "split",
        "schema",
        "espacement_ligne_apres_mm",
        "espacement_colonne_apres_mm",
        "pas_cm",
        "graine_dose25",
        "graine_dose10",
        "N0_dose25",
        "N0_dose10",
        "chemin_x",
        "chemin_y_dose25",
        "chemin_y_dose10",
    ]
    existantes = []
    if chemin.is_file():
        with chemin.open(encoding="utf-8", newline="") as fichier:
            existantes = [ligne for ligne in csv.DictReader(fichier) if ligne.get("patient_id") != meta["patient_id"]]
    nouvelles = []
    for index in range(meta["n"]):
        pas = meta["pas_par_index"][index]
        nouvelles.append(
            {
                "patient_id": meta["patient_id"],
                "index_dans_npy": str(index),
                "split": meta["split"],
                "schema": meta["schema"],
                "espacement_ligne_apres_mm": formater(pas["espacement_ligne_apres_mm"]),
                "espacement_colonne_apres_mm": formater(pas["espacement_colonne_apres_mm"]),
                "pas_cm": formater(pas["pas_cm"]),
                "graine_dose25": json.dumps(graine_liste(meta["patient_id"], index, 25)),
                "graine_dose10": json.dumps(graine_liste(meta["patient_id"], index, 10)),
                "N0_dose25": "6750",
                "N0_dose10": "2700",
                "chemin_x": str(meta["chemin_npy"]),
                "chemin_y_dose25": str(chemin_y_complet(meta["patient_id"], 25)),
                "chemin_y_dose10": str(chemin_y_complet(meta["patient_id"], 10)),
            }
        )
    part = chemin.with_name(chemin.name + ".part")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with part.open("w", encoding="utf-8", newline="\n") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=colonnes, lineterminator="\n", extrasaction="ignore")
        auteur.writeheader()
        for ligne in existantes:
            auteur.writerow({cle: ligne.get(cle, "") for cle in colonnes})
        auteur.writerows(nouvelles)
    os.replace(part, chemin)


def generer_un_patient(meta):
    """Deux volumes y. Un NPY final valide (taille, shape, dtype, [0, 1], sans NaN/Inf) n'est pas réécrit."""
    patient = meta["patient_id"]
    chemins = {
        dose_code: exiger_sortie(chemin_y_complet(patient, dose_code), "complet")
        for dose_code, _n0 in DOSES
    }
    journal(
        f"PATIENT_DEBUT {patient} N={meta['n']} split={meta['split']} schema={meta['schema']}"
    )
    if all(volume_y_valide(chemins[dose_code], meta["n"]) for dose_code, _n0 in DOSES):
        ecrire_etat_patient(meta, chemins, deja=True)
        enregistrer_index_complet(meta)
        journal(f"PATIENT_REPRISE {patient} volumes valides, non recalculés")
        return
    manquantes = [dose_code for dose_code, _n0 in DOSES if not volume_y_valide(chemins[dose_code], meta["n"])]
    octets = sum(meta["n"] * OCTETS_COUPE + 4096 for _dose in manquantes)
    libre = disque_libre("F:\\")
    if libre - octets < SEUIL_F_OCTETS:
        raise SystemExit(
            f"STOP F: passerait sous 10 Go pendant {patient} : libre {libre}, ecriture {octets}"
        )
    journal(f"PATIENT_ECRITURE {patient} doses={manquantes} octets={octets} F_LIBRE={libre}")
    parties = {}
    remplaces = set()
    try:
        for dose_code in manquantes:
            part = chemins[dose_code].with_name(chemins[dose_code].name + ".part")
            if part.exists():
                journal(f"PART_ORPHELIN_SUPPRIME {part}")
                part.unlink()
            part.parent.mkdir(parents=True, exist_ok=True)
            parties[dose_code] = np.lib.format.open_memmap(
                part, mode="w+", dtype=np.float32, shape=(meta["n"], 256, 256)
            )
        for index in range(meta["n"]):
            coupe = lire_une_coupe(meta, index)
            produit = simuler_coupe(coupe, meta["pas_par_index"][index]["pas_cm"], patient, index)
            for dose_code in manquantes:
                image = en_float32(produit["doses"][dose_code]["image"])
                parties[dose_code][index] = image
            del coupe, produit
        for dose_code in list(manquantes):
            fermer_memmap(parties.pop(dose_code))
            part = chemins[dose_code].with_name(chemins[dose_code].name + ".part")
            os.replace(part, chemins[dose_code])
            remplaces.add(dose_code)
            if not volume_y_valide(chemins[dose_code], meta["n"]):
                raise SystemExit(f"STOP volume écrit invalide : {chemins[dose_code]}")
    except BaseException:
        for tableau in list(parties.values()):
            try:
                fermer_memmap(tableau)
            except Exception:
                pass
        parties.clear()
        for dose_code in manquantes:
            if dose_code in remplaces:
                continue
            part = chemins[dose_code].with_name(chemins[dose_code].name + ".part")
            if part.exists() and not npy_volume_valide(chemins[dose_code], meta["n"]):
                try:
                    part.unlink()
                except OSError:
                    pass
        raise
    ecrire_etat_patient(meta, chemins, deja=False)
    enregistrer_index_complet(meta)
    journal(f"PATIENT_FIN {patient} N={meta['n']}")


def ecrire_etat_patient(meta, chemins, deja):
    etat_chemin = exiger_sortie(PAIRES / "etats_patients" / f"{meta['patient_id']}.json", "complet")
    if etat_chemin.is_file() and deja:
        return
    contenu = {
        "patient_id": meta["patient_id"],
        "termine": True,
        "generation_complete_cohorte": False,
        "n_coupes": meta["n"],
        "split": meta["split"],
        "schema": meta["schema"],
        "fichiers": {nom_dose(code): str(chemin) for code, chemin in chemins.items()},
        "utc": utc_now(),
    }
    ecrire_texte_atomique(etat_chemin, json.dumps(contenu, ensure_ascii=False, indent=2) + "\n", "complet")


def analyser_arguments(argv):
    args = list(argv)
    if not args or any(arg.startswith("-") and arg not in ("--pilote", "--complet", "--je-confirme-les-32073-coupes") for arg in args):
        raise SystemExit(
            "STOP précisez --pilote. Le mode complet exige --complet --je-confirme-les-32073-coupes "
            "et n'est pas le défaut."
        )
    pilote = args.count("--pilote")
    complet = args.count("--complet")
    confirme = args.count("--je-confirme-les-32073-coupes")
    if pilote > 1 or complet > 1 or confirme > 1:
        raise SystemExit("STOP argument répété")
    if pilote and complet:
        raise SystemExit("STOP --pilote et --complet sont incompatibles")
    if pilote and confirme:
        raise SystemExit("STOP le pilote ne prend pas la confirmation de cohorte")
    if pilote:
        return "pilote"
    if complet and confirme:
        return "complet"
    raise SystemExit(
        "STOP mode complet refusé. Il faut --complet --je-confirme-les-32073-coupes. "
        "Sans ces deux arguments, rien n'est généré."
    )


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    preparer_processus()
    mode = analyser_arguments(sys.argv[1:] if argv is None else argv)
    libre_c = disque_libre("C:\\")
    libre_f = disque_libre("F:\\")
    print(f"C_LIBRE {libre_c}")
    print(f"F_LIBRE {libre_f}")
    if libre_c < SEUIL_C_OCTETS:
        raise SystemExit(
            f"STOP simulation non lancée : C: a {libre_c} octets libres, seuil {SEUIL_C_OCTETS}. "
            "Aucun import scientifique, aucun Radon, aucun Poisson."
        )
    importer_scientifique()
    if matplotlib.get_backend().lower() != "agg":
        raise SystemExit(f"STOP backend matplotlib {matplotlib.get_backend()}")
    if mode == "pilote":
        executer_pilote(libre_c, libre_f)
        print("PILOTE_OK")
        return
    if mode == "complet":
        executer_complet("je-confirme-les-32073-coupes", libre_f)
        print("COMPLET_OK")
        return
    raise SystemExit("STOP mode non atteint")


if __name__ == "__main__":
    main()
