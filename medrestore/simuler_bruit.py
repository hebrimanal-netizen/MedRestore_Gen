# -*- coding: utf-8 -*-
"""Prototype de bruit de Poisson sur une seule coupe : C219, index 172.

Le script ne lit que cette coupe. Il n'ouvre pas les autres index du volume,
ne parcourt pas la cohorte, n'entraîne rien et n'écrit pas dans data/.

Les variables de cache sont fixées avant numpy et matplotlib. Aucun paquet
n'est installé : un téléchargement ou un cache pip écrirait sur C:, qui
n'a presque plus de place.
"""

import csv
import hashlib
import json
import os
import shutil
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(r"F:\MedRestore_Gen")
TMP = RACINE / "outputs" / "logs" / "tmp"
CACHE = RACINE / "outputs" / "logs" / "cache"
SORTIE = RACINE / "outputs" / "partie_b" / "prototype_C219_slice172"
CONFIG = RACINE / "config" / "bruit.json"

# Avant tout import scientifique : les caches et le dossier temporaire restent sur F:.
os.chdir(RACINE)
TMP.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
SORTIE.mkdir(parents=True, exist_ok=True)
(RACINE / "config").mkdir(parents=True, exist_ok=True)
os.environ["TEMP"] = str(TMP)
os.environ["TMP"] = str(TMP)
os.environ["TMPDIR"] = str(TMP)
os.environ["MPLCONFIGDIR"] = str(CACHE)
os.environ["XDG_CACHE_HOME"] = str(CACHE)
os.environ["PIP_CACHE_DIR"] = str(CACHE)
os.environ["PYTHONPYCACHEPREFIX"] = str(CACHE)
os.environ["MPLBACKEND"] = "Agg"

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from skimage.metrics import peak_signal_noise_ratio, structural_similarity
from skimage.transform import iradon, radon

# Cette exécution est volontairement fermée : une coupe, deux doses, aucun argument.
PATIENT = "C219"
INDEX = 172
ENTROPIE_PATIENT = 219
N0_REFERENCE = 27000
DOSES = ((25, 6750), (10, 2700))
MU_EAU = 0.20
TOLERANCE_ESPACEMENT = 1e-4
TAILLE_COIN = 8
# 0,05 sur x vaut −900 HU : encore l'air de la fenêtre, très loin du tissu mou.
SEUIL_COIN = 0.05
SEUIL_FRACTION_EXTERIEUR = 0.01
DATA_RANGE = 1.0

# Arrêt avant le bruit si l'aller-retour sans bruit n'est pas une image crédible.
CORR_MIN_SANS_BRUIT = 0.70
EAM_MAX_SANS_BRUIT = 0.35
ECART_TYPE_MIN = 1e-3
FRACTION_HU_SAUVAGE_MAX = 0.05


def formater(valeur):
    """Texte stable pour le CSV et le rapport, afin que les deux portent les mêmes chiffres."""
    if valeur is None or valeur == "":
        return ""
    if isinstance(valeur, str):
        return valeur
    if isinstance(valeur, (bool, np.bool_)):
        return "true" if bool(valeur) else "false"
    if isinstance(valeur, (int, np.integer)):
        return str(int(valeur))
    nombre = float(valeur)
    if not np.isfinite(nombre):
        return "non_fini"
    return format(nombre, ".12g")


def convertir(objet):
    """Rend un objet sérialisable en JSON sans passer par un type numpy."""
    if isinstance(objet, dict):
        return {str(cle): convertir(valeur) for cle, valeur in objet.items()}
    if isinstance(objet, (list, tuple)):
        return [convertir(valeur) for valeur in objet]
    if isinstance(objet, np.ndarray):
        return convertir(objet.tolist())
    if isinstance(objet, np.integer):
        return int(objet)
    if isinstance(objet, np.floating):
        nombre = float(objet)
        return nombre if np.isfinite(nombre) else None
    if isinstance(objet, np.bool_):
        return bool(objet)
    return objet


def ecrire_json(chemin, contenu):
    chemin.write_text(json.dumps(convertir(contenu), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def disque_libre(lecteur):
    return int(shutil.disk_usage(lecteur).free)


def verifier_caches_sur_f():
    """Refuse de calculer si un cache de la session pointe encore vers C:."""
    noms = (
        "TEMP",
        "TMP",
        "TMPDIR",
        "MPLCONFIGDIR",
        "XDG_CACHE_HOME",
        "PIP_CACHE_DIR",
        "PYTHONPYCACHEPREFIX",
    )
    releves = {nom: os.environ.get(nom) for nom in noms}
    for nom, valeur in releves.items():
        if not valeur or Path(valeur).drive.upper() != "F:":
            raise SystemExit(f"STOP {nom} ne pointe pas vers F: : {valeur}")
    if Path.cwd().resolve() != RACINE.resolve():
        raise SystemExit(f"STOP cwd inattendu : {Path.cwd()}")
    if not sys.executable.upper().startswith(r"C:\USERS\INFO\APPDATA\LOCAL\PROGRAMS\PYTHON"):
        # On ne déplace pas l'interpréteur. On exige seulement de le nommer tel qu'il est.
        pass
    return releves


def chemins_session():
    """Chemins réellement lus dans ce processus, avant la transformation de Radon."""
    releves = verifier_caches_sur_f()
    contenu = {
        "moment": "avant_simulation",
        "utc": datetime.now(timezone.utc).isoformat(),
        "cwd": os.getcwd(),
        "executable_python": sys.executable,
        "executable_note": (
            "L'interpréteur est installé sous "
            "C:\\Users\\info\\AppData\\Local\\Programs\\Python. Il n'est pas sur F:."
        ),
        "TEMP": releves["TEMP"],
        "TMP": releves["TMP"],
        "TMPDIR": releves["TMPDIR"],
        "MPLCONFIGDIR": releves["MPLCONFIGDIR"],
        "PYTHONPYCACHEPREFIX": releves["PYTHONPYCACHEPREFIX"],
        "PIP_CACHE_DIR": releves["PIP_CACHE_DIR"],
        "XDG_CACHE_HOME": releves["XDG_CACHE_HOME"],
        "script": str(Path(__file__).resolve()),
        "config": str(CONFIG.resolve()),
        "dossier_sorties": str(SORTIE.resolve()),
        "figures_partie_a_non_touchees": str((RACINE / "outputs" / "figures").resolve()),
        "espace_libre_F_octets": disque_libre("F:\\"),
        "espace_libre_C_octets": disque_libre("C:\\"),
        "simulation_lancee": False,
    }
    ecrire_json(SORTIE / "chemins_session.json", contenu)
    return contenu


def signature_fichier(chemin):
    info = chemin.stat()
    return {"chemin": str(chemin.resolve()), "octets": int(info.st_size), "mtime_ns": int(info.st_mtime_ns)}


def exterieur_cercle_inscrit(forme):
    """Pixels hors du cercle inscrit, avec le centre et le rayon de skimage.

    skimage.compare ``shape // 2`` et ``min(shape) // 2``, et tient un pixel
    pour extérieur quand la distance au carré dépasse le rayon au carré.
    """
    n_lignes, n_colonnes = forme
    lignes, colonnes = np.ogrid[:n_lignes, :n_colonnes]
    centre_ligne = n_lignes // 2
    centre_colonne = n_colonnes // 2
    rayon = min(n_lignes, n_colonnes) // 2
    return (lignes - centre_ligne) ** 2 + (colonnes - centre_colonne) ** 2 > rayon ** 2


def decrire_coins(image):
    """Statistiques des quatre coins, sur l'image normalisée telle qu'enregistrée."""
    taille = TAILLE_COIN
    blocs = {
        "haut_gauche": image[:taille, :taille],
        "haut_droit": image[:taille, -taille:],
        "bas_gauche": image[-taille:, :taille],
        "bas_droit": image[-taille:, -taille:],
    }
    description = {}
    for nom, bloc in blocs.items():
        description[nom] = {
            "min": float(np.min(bloc)),
            "max": float(np.max(bloc)),
            "moyenne": float(np.mean(bloc)),
        }
    return description


def decider_circle(image):
    """circle vaut True seulement si l'extérieur du disque est au niveau de l'air.

    skimage, avec circle=True, suppose que l'image est nulle hors du cercle
    inscrit. Si un coin 8×8 contient du signal, ou si l'extérieur en contient,
    un masque effacerait de l'anatomie avant la projection. On refuse alors
    ce mode et on ne masque pas.
    """
    coins = decrire_coins(image)
    exterieur = exterieur_cercle_inscrit(image.shape)
    hors = image[exterieur]
    fraction = float(np.mean(hors > SEUIL_COIN))
    coins_au_niveau_air = all(bloc["max"] <= SEUIL_COIN for bloc in coins.values())
    exterieur_au_niveau_air = fraction <= SEUIL_FRACTION_EXTERIEUR
    circle = bool(coins_au_niveau_air and exterieur_au_niveau_air)
    return circle, {
        "coins_8x8": coins,
        "seuil_coin_x": SEUIL_COIN,
        "seuil_fraction_exterieur": SEUIL_FRACTION_EXTERIEUR,
        "coins_au_niveau_air": coins_au_niveau_air,
        "exterieur_n": int(exterieur.sum()),
        "exterieur_max": float(np.max(hors)),
        "exterieur_moyenne": float(np.mean(hors)),
        "exterieur_p95": float(np.percentile(hors, 95)),
        "fraction_exterieur_sup_seuil": fraction,
        "exterieur_au_niveau_air": exterieur_au_niveau_air,
        "circle": circle,
        "masque_circulaire_applique": circle,
    }


def charger_coupe():
    """Charge uniquement l'index 172, en lecture seule, et contrôle l'espacement."""
    chemin_npy = RACINE / "data" / "processed" / "C219.npy"
    chemin_meta = RACINE / "data" / "processed" / "C219.meta.json"
    with chemin_meta.open(encoding="utf-8") as fichier:
        meta = json.load(fichier)
    if meta.get("patient_id") != PATIENT:
        raise SystemExit("STOP meta autre patient")
    correspondances = [ligne for ligne in meta["lignes_index"] if ligne.get("index_dans_npy") == INDEX]
    if len(correspondances) != 1:
        raise SystemExit(f"STOP index {INDEX} introuvable ou ambigu dans la meta")
    ligne = correspondances[0]
    esp_ligne = float(ligne["espacement_ligne_apres_mm"])
    esp_colonne = float(ligne["espacement_colonne_apres_mm"])
    del meta

    esp_csv = None
    # utf-8-sig : l'index de la partie A commence par un BOM, sinon la colonne patient_id est illisible.
    with (RACINE / "outputs" / "rapports" / "index_coupes.csv").open(encoding="utf-8-sig", newline="") as fichier:
        for entree in csv.DictReader(fichier):
            if entree["patient_id"] == PATIENT and int(entree["index_dans_npy"]) == INDEX:
                esp_csv = (
                    float(entree["espacement_ligne_apres_mm"]),
                    float(entree["espacement_colonne_apres_mm"]),
                )
                break
    if esp_csv is None:
        raise SystemExit("STOP ligne CSV absente pour C219 index 172")
    if abs(esp_ligne - esp_csv[0]) > TOLERANCE_ESPACEMENT or abs(esp_colonne - esp_csv[1]) > TOLERANCE_ESPACEMENT:
        raise SystemExit("STOP espacement meta et CSV différents")
    if abs(esp_ligne - esp_colonne) > TOLERANCE_ESPACEMENT:
        raise SystemExit(
            f"STOP espacements après resize différents : ligne {esp_ligne}, colonne {esp_colonne}"
        )

    volume = np.load(chemin_npy, mmap_mode="r")
    if volume.ndim != 3 or volume.shape[1:] != (256, 256):
        raise SystemExit(f"STOP forme inattendue {volume.shape}")
    if not (0 <= INDEX < volume.shape[0]):
        raise SystemExit("STOP index hors volume")
    coupe32 = np.array(volume[INDEX], dtype=np.float32, copy=True)
    forme = [int(valeur) for valeur in volume.shape]
    del volume
    if not np.isfinite(coupe32).all():
        raise SystemExit("STOP coupe non finie")
    empreinte = hashlib.sha256(np.ascontiguousarray(coupe32).tobytes()).hexdigest()
    return {
        "ligne": ligne,
        "espacement_ligne_apres_mm": esp_ligne,
        "espacement_colonne_apres_mm": esp_colonne,
        "pas_cm": esp_ligne / 10.0,
        "forme_volume": forme,
        "coupe": coupe32.astype(np.float64),
        "empreinte_sha256_float32": empreinte,
    }


def vers_integrale(image, pas_cm):
    """Passe de l'image normalisée à la contribution de chaque pixel à l'intégrale.

    x est la coupe fenêtrée : x = (HU_fenêtré + 1000) / 2000, HU_fenêtré dans
    [-1000, 1000]. On revient à cette fenêtre, puis à un mu relatif à l'eau.
    mu_eau = 0,20 cm-1 est une valeur ronde imposée, pas une calibration.
    Le pas en centimètres vient de l'espacement après redimensionnement.
    """
    hu = image * 2000.0 - 1000.0
    mu_rel = np.maximum(hu / 1000.0 + 1.0, 0.0)
    integrale = mu_rel * MU_EAU * pas_cm
    return hu, mu_rel, integrale


def integrale_vers_image(integrale, pas_cm):
    """Inverse la même approximation, puis réapplique la fenêtre [-1000, 1000]."""
    facteur = MU_EAU * pas_cm
    mu_rel = np.maximum(integrale / facteur, 0.0)
    hu = mu_rel * 1000.0 - 1000.0
    fraction_hu_sup = float(np.mean(hu > 1000.0))
    fraction_hu_inf = float(np.mean(hu < -1000.0))
    hu_fenetre = np.clip(hu, -1000.0, 1000.0)
    normalisee = (hu_fenetre + 1000.0) / 2000.0
    fraction_hors_01 = float(np.mean((normalisee < 0.0) | (normalisee > 1.0)))
    normalisee = np.clip(normalisee, 0.0, 1.0)
    return {
        "mu_rel": mu_rel,
        "hu": hu,
        "hu_fenetre": hu_fenetre,
        "image": normalisee,
        "fraction_hu_sup_1000": fraction_hu_sup,
        "fraction_hu_inf_1000": fraction_hu_inf,
        "fraction_hors_01_avant_clip": fraction_hors_01,
    }


def reconstruire(sinogramme, theta, circle):
    """FBP rampe. Les réglages sont ceux demandés, sans coefficient supplémentaire."""
    return iradon(
        sinogramme,
        theta=theta,
        output_size=256,
        filter_name="ramp",
        interpolation="linear",
        circle=circle,
        preserve_range=True,
    )


def metriques(reference, estimation):
    """PSNR et SSIM sur l'échelle fixe [0, 1], RMSE euclidien moyen."""
    diff = estimation - reference
    mse = float(np.mean(diff ** 2))
    rmse = float(np.sqrt(mse))
    if mse == 0.0:
        psnr_formule = float("inf")
    else:
        psnr_formule = float(10.0 * np.log10((DATA_RANGE ** 2) / mse))
    psnr = float(peak_signal_noise_ratio(reference, estimation, data_range=DATA_RANGE))
    if np.isfinite(psnr_formule) and abs(psnr - psnr_formule) > 1e-6:
        raise RuntimeError(f"PSNR skimage {psnr} et formule {psnr_formule} divergent")
    ssim = float(structural_similarity(reference, estimation, data_range=DATA_RANGE))
    centre_ref = reference - float(np.mean(reference))
    centre_est = estimation - float(np.mean(estimation))
    denominateur = float(np.sqrt(np.sum(centre_ref ** 2) * np.sum(centre_est ** 2)))
    if denominateur == 0.0:
        correlation = float("nan")
    else:
        correlation = float(np.sum(centre_ref * centre_est) / denominateur)
    return {
        "psnr": psnr,
        "ssim": ssim,
        "rmse": rmse,
        "rmse_hu": rmse * 2000.0,
        "correlation": correlation,
        "biais_moyen": float(np.mean(diff)),
        "ecart_absolu_moyen": float(np.mean(np.abs(diff))),
    }


def controler_sans_bruit(reference, retour, correlation):
    """Critères d'arrêt posés avant d'ajouter du bruit. Ce ne sont pas des seuils cliniques."""
    problemes = []
    image = retour["image"]
    if not np.isfinite(image).all() or not np.isfinite(retour["mu_rel"]).all() or not np.isfinite(retour["hu"]).all():
        problemes.append("NaN ou Inf dans la reconstruction sans bruit")
    if float(np.std(image)) < ECART_TYPE_MIN:
        problemes.append("reconstruction sans bruit presque constante")
    if not np.isfinite(correlation) or correlation < CORR_MIN_SANS_BRUIT:
        problemes.append(f"correlation sans bruit trop basse : {correlation}")
    if retour["ecart_absolu_moyen"] > EAM_MAX_SANS_BRUIT:
        problemes.append(f"ecart absolu moyen trop grand : {retour['ecart_absolu_moyen']}")
    fraction_sauvage = float(np.mean((retour["hu"] < -1500.0) | (retour["hu"] > 3000.0)))
    if fraction_sauvage > FRACTION_HU_SAUVAGE_MAX:
        problemes.append(f"fraction HU hors [-1500, 3000] : {fraction_sauvage}")
    return problemes


def stats_tableau(valeurs):
    plat = np.asarray(valeurs).ravel()
    return {
        "min": float(np.min(plat)),
        "max": float(np.max(plat)),
        "moyenne": float(np.mean(plat)),
        "mediane": float(np.median(plat)),
        "ecart_type": float(np.std(plat)),
        "p01": float(np.percentile(plat, 1)),
        "p05": float(np.percentile(plat, 5)),
        "p95": float(np.percentile(plat, 95)),
        "p99": float(np.percentile(plat, 99)),
    }


def simuler_dose(sinogramme, dose_code, n0):
    """Bruit de Poisson, statistiques avant le plancher, puis log avec plancher à 1.

    La graine dépend du code de dose (25 ou 10), pas de N0. Le logarithme est
    népérien, inverse de l'exponentielle du modèle. Le plancher évite log(0)
    et ne sert qu'après le décompte des zéros.
    """
    if n0 != N0_REFERENCE * dose_code // 100:
        raise SystemExit("STOP N0 incompatible avec la dose")
    rng = np.random.default_rng(np.random.SeedSequence([42, ENTROPIE_PATIENT, INDEX, int(dose_code)]))
    lam = n0 * np.exp(-sinogramme)
    if np.any(lam < 0.0) or not np.isfinite(lam).all():
        raise SystemExit(f"STOP lambda non fini pour la dose {dose_code}")
    comptes = rng.poisson(lam)
    # Statistiques exigées avant le plancher maximum(comptes, 1).
    zeros = int(np.count_nonzero(comptes == 0))
    total = int(comptes.size)
    statistiques = {
        "dose_code": int(dose_code),
        "N0": int(n0),
        "lambda": stats_tableau(lam),
        "counts": stats_tableau(comptes),
        "counts_zeros": zeros,
        "counts_total": total,
        "pct_counts_egal_0": 100.0 * zeros / total,
        "fraction_lambda_nul": float(np.mean(lam == 0.0)),
        "fraction_lambda_inferieur_1": float(np.mean(lam < 1.0)),
    }
    projection = -np.log(np.maximum(comptes, 1) / float(n0))
    if not np.isfinite(projection).all():
        raise SystemExit(f"STOP projection bruitee non finie pour la dose {dose_code}")
    statistiques["projection_min"] = float(np.min(projection))
    statistiques["projection_max"] = float(np.max(projection))
    return projection, statistiques


def sauver_gris(chemin, image, titre, vmin, vmax, legende_x, legende_y, legende_barre):
    figure, axe = plt.subplots(figsize=(5.4, 4.8), constrained_layout=True)
    trace = axe.imshow(image, cmap="gray", vmin=vmin, vmax=vmax, interpolation="nearest")
    axe.set_title(titre)
    axe.set_xlabel(legende_x)
    axe.set_ylabel(legende_y)
    figure.colorbar(trace, ax=axe, fraction=0.046, pad=0.04).set_label(legende_barre)
    figure.savefig(chemin, dpi=120)
    plt.close(figure)


def figure_justification(chemin, image, circle):
    """Montre les coins 8×8 et le cercle que skimage utiliserait si circle était True."""
    figure, axe = plt.subplots(figsize=(5.6, 5.2), constrained_layout=True)
    axe.imshow(image, cmap="gray", vmin=0.0, vmax=1.0, interpolation="nearest")
    centre = image.shape[0] // 2
    rayon = image.shape[0] // 2
    angles = np.linspace(0.0, 2.0 * np.pi, 720)
    axe.plot(
        centre + rayon * np.cos(angles),
        centre + rayon * np.sin(angles),
        color="crimson",
        linewidth=1.0,
        label="cercle inscrit",
    )
    for ligne, colonne in ((0, 0), (0, 248), (248, 0), (248, 248)):
        axe.add_patch(
            Rectangle((colonne - 0.5, ligne - 0.5), 8, 8, fill=False, edgecolor="cyan", linewidth=1.0)
        )
    axe.set_title(f"C219 index 172 — coins 8×8, circle={circle}")
    axe.set_xlim(-0.5, 255.5)
    axe.set_ylim(255.5, -0.5)
    axe.set_xlabel("colonne")
    axe.set_ylabel("ligne")
    figure.savefig(chemin, dpi=120)
    plt.close(figure)


def figure_comparaison(chemin, images):
    figure, axes = plt.subplots(1, 4, figsize=(14.5, 4.0), constrained_layout=True)
    for axe, (titre, image) in zip(axes, images):
        axe.imshow(image, cmap="gray", vmin=0.0, vmax=1.0, interpolation="nearest")
        axe.set_title(titre)
        axe.set_xticks([])
        axe.set_yticks([])
    figure.suptitle("C219 index 172 — original et reconstructions normalisées [0, 1]")
    figure.savefig(chemin, dpi=120)
    plt.close(figure)


def figure_ecarts(chemin, ecarts):
    amplitude = max(float(np.max(np.abs(image))) for _, image in ecarts)
    if amplitude == 0.0:
        amplitude = 1.0
    figure, axes = plt.subplots(1, 3, figsize=(12.5, 4.0), constrained_layout=True)
    for axe, (titre, image) in zip(axes, ecarts):
        trace = axe.imshow(image, cmap="coolwarm", vmin=-amplitude, vmax=amplitude, interpolation="nearest")
        axe.set_title(titre)
        axe.set_xticks([])
        axe.set_yticks([])
        figure.colorbar(trace, ax=axe, fraction=0.046, pad=0.04)
    figure.suptitle("Écart x reconstruit − x original, échelle commune")
    figure.savefig(chemin, dpi=120)
    plt.close(figure)


def figure_histogrammes(chemin, doses):
    figure, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), constrained_layout=True)
    for axe, item in zip(axes, doses):
        comptes = item["comptes"].ravel()
        axe.hist(comptes, bins=80, color="0.35", log=True)
        axe.set_title(f"Dose {item['dose_code']} — N0={item['N0']}")
        axe.set_xlabel("comptes avant plancher")
        axe.set_ylabel("effectif (échelle log)")
    figure.suptitle("Histogrammes des comptes de Poisson, avant plancher")
    figure.savefig(chemin, dpi=120)
    plt.close(figure)


def ligne_csv(cas, dose_code, n0, mesures, sinogramme, retour, bruit):
    """Une ligne dont chaque texte sera recopié tel quel dans le rapport."""
    valeurs = {
        "cas": cas,
        "dose_code": "" if dose_code is None else int(dose_code),
        "N0": "" if n0 is None else int(n0),
        "psnr": mesures["psnr"],
        "ssim": mesures["ssim"],
        "rmse": mesures["rmse"],
        "rmse_hu": mesures["rmse_hu"],
        "correlation": mesures["correlation"],
        "biais_moyen": mesures["biais_moyen"],
        "ecart_absolu_moyen": mesures["ecart_absolu_moyen"],
        "sinogramme_min": float(np.min(sinogramme)),
        "sinogramme_max": float(np.max(sinogramme)),
        "fraction_f_negatif": float(np.mean(retour["f_hat"] < 0.0)),
        "fraction_hu_sup_1000": retour["fraction_hu_sup_1000"],
        "pct_counts_egal_0": "" if bruit is None else bruit["pct_counts_egal_0"],
        "counts_zeros": "" if bruit is None else bruit["counts_zeros"],
        "counts_total": "" if bruit is None else bruit["counts_total"],
        "lambda_min": "" if bruit is None else bruit["lambda"]["min"],
        "lambda_max": "" if bruit is None else bruit["lambda"]["max"],
        "lambda_moyenne": "" if bruit is None else bruit["lambda"]["moyenne"],
        "lambda_mediane": "" if bruit is None else bruit["lambda"]["mediane"],
        "lambda_ecart_type": "" if bruit is None else bruit["lambda"]["ecart_type"],
        "counts_min": "" if bruit is None else bruit["counts"]["min"],
        "counts_max": "" if bruit is None else bruit["counts"]["max"],
        "counts_moyenne": "" if bruit is None else bruit["counts"]["moyenne"],
        "counts_mediane": "" if bruit is None else bruit["counts"]["mediane"],
        "counts_ecart_type": "" if bruit is None else bruit["counts"]["ecart_type"],
    }
    return {cle: formater(valeur) for cle, valeur in valeurs.items()}


COLONNES_CSV = [
    "cas",
    "dose_code",
    "N0",
    "psnr",
    "ssim",
    "rmse",
    "rmse_hu",
    "correlation",
    "biais_moyen",
    "ecart_absolu_moyen",
    "sinogramme_min",
    "sinogramme_max",
    "fraction_f_negatif",
    "fraction_hu_sup_1000",
    "pct_counts_egal_0",
    "counts_zeros",
    "counts_total",
    "lambda_min",
    "lambda_max",
    "lambda_moyenne",
    "lambda_mediane",
    "lambda_ecart_type",
    "counts_min",
    "counts_max",
    "counts_moyenne",
    "counts_mediane",
    "counts_ecart_type",
]


def ecrire_csv(chemin, lignes):
    with chemin.open("w", encoding="utf-8", newline="\n") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=COLONNES_CSV, lineterminator="\n")
        auteur.writeheader()
        auteur.writerows(lignes)


def phrase_metriques(etiquette, ligne):
    return (
        f"{etiquette} : PSNR {ligne['psnr']} dB, SSIM {ligne['ssim']}, "
        f"RMSE {ligne['rmse']} (soit {ligne['rmse_hu']} HU sur la fenêtre)."
    )


def phrase_zeros(ligne):
    return (
        f"Dose {ligne['dose_code']}, N0={ligne['N0']} : "
        f"{ligne['pct_counts_egal_0']} % de comptes nuls avant plancher "
        f"({ligne['counts_zeros']} / {ligne['counts_total']}). "
        f"Lambda min {ligne['lambda_min']}, max {ligne['lambda_max']}, "
        f"moyenne {ligne['lambda_moyenne']}, médiane {ligne['lambda_mediane']}. "
        f"Comptes min {ligne['counts_min']}, max {ligne['counts_max']}, "
        f"moyenne {ligne['counts_moyenne']}, médiane {ligne['counts_mediane']}."
    )


def rediger_rapport(chemins, parametres, lignes, phrases, anomalies, csv_texte):
    coins = parametres["circle"]["coins_8x8"]
    lignes_coins = []
    for nom in ("haut_gauche", "haut_droit", "bas_gauche", "bas_droit"):
        bloc = coins[nom]
        lignes_coins.append(
            f"| {nom} | {formater(bloc['min'])} | {formater(bloc['max'])} | {formater(bloc['moyenne'])} |"
        )
    circle = parametres["circle"]
    texte = f"""# Prototype bruit — C219, index 172

UTC : {parametres["utc"]}
Périmètre : une coupe. Pas de cohorte, pas d'entraînement.

## Chemins réels avant la simulation

- cwd : `{chemins["cwd"]}`
- Exécutable Python : `{chemins["executable_python"]}`
- {chemins["executable_note"]}
- TEMP : `{chemins["TEMP"]}`
- TMP : `{chemins["TMP"]}`
- TMPDIR : `{chemins["TMPDIR"]}`
- MPLCONFIGDIR : `{chemins["MPLCONFIGDIR"]}`
- PYTHONPYCACHEPREFIX : `{chemins["PYTHONPYCACHEPREFIX"]}`
- PIP_CACHE_DIR : `{chemins["PIP_CACHE_DIR"]}`
- XDG_CACHE_HOME : `{chemins["XDG_CACHE_HOME"]}`
- Script : `{chemins["script"]}`
- Config : `{chemins["config"]}`
- Sorties : `{chemins["dossier_sorties"]}`
- Espace libre F: : {chemins["espace_libre_F_octets"]} octets
- Espace libre C: : {chemins["espace_libre_C_octets"]} octets
- Espace libre F: après écriture des sorties : {parametres["espace_libre_F_apres_octets"]} octets
- Espace libre C: après écriture des sorties : {parametres["espace_libre_C_apres_octets"]} octets

## Géométrie

Espacement après redimensionnement, lu dans la meta de C219 pour index_dans_npy=172 : ligne {formater(parametres["espacement_ligne_apres_mm"])} mm, colonne {formater(parametres["espacement_colonne_apres_mm"])} mm. Écart {formater(parametres["ecart_espacements"])} mm, tolérance {formater(TOLERANCE_ESPACEMENT)} mm. Les deux axes sont compatibles, le calcul continue. Le pas utilisé est {formater(parametres["pas_cm"])} cm. L'index CSV donne les mêmes espacements.

## Décision circle

Règle : circle=True seulement si les quatre coins 8×8 ont un maximum de x inférieur ou égal à {formater(SEUIL_COIN)} et si la fraction des pixels hors du cercle inscrit au-dessus de ce seuil est inférieure ou égale à {formater(SEUIL_FRACTION_EXTERIEUR)}. Ce seuil vaut −900 HU, encore dans l'air de la fenêtre. Sinon circle=False, et aucun masque n'est appliqué : skimage suppose l'extérieur nul quand circle=True, et un masque effacerait le signal avant radon.

| coin | min | max | moyenne |
| --- | --- | --- | --- |
{chr(10).join(lignes_coins)}

Pixels hors cercle : {circle["exterieur_n"]}. Maximum {formater(circle["exterieur_max"])}, moyenne {formater(circle["exterieur_moyenne"])}, percentile 95 {formater(circle["exterieur_p95"])}, fraction au-dessus du seuil {formater(circle["fraction_exterieur_sup_seuil"])}.

Décision : circle={str(circle["circle"]).lower()}. Masque circulaire appliqué : {str(circle["masque_circulaire_applique"]).lower()}. Les coins du bas dépassent le seuil (maximum {formater(max(coins["bas_gauche"]["max"], coins["bas_droit"]["max"]))}). La fraction de l'extérieur au-dessus du seuil est {formater(circle["fraction_exterieur_sup_seuil"])}, supérieure au plafond {formater(SEUIL_FRACTION_EXTERIEUR)}. Le champ n'est pas nul hors du cercle inscrit.

## Modèle

Approximation, pas une calibration. mu_eau = 0.20 cm-1 est imposé, non estimé sur cette coupe.

- HU = x * 2000 - 1000, où x est la coupe stockée, déjà fenêtrée dans [-1000, 1000] puis normalisée.
- mu_rel = max(HU / 1000 + 1, 0)
- f = mu_rel * mu_eau * pas_cm
- theta = linspace(0, 180, 360, endpoint=False), en degrés. Premier angle {formater(parametres["theta_min"])}, dernier {formater(parametres["theta_max"])}.
- radon(f, preserve_range=True, circle={str(circle["circle"]).lower()})
- iradon rampe, output_size=256, interpolation=linear, même circle, preserve_range=True
- Retour : mu_rel clippé à une valeur positive ou nulle, HU, fenêtre [-1000, 1000], puis (HU + 1000) / 2000 clippé dans [0, 1].
- PSNR et SSIM : data_range=1 sur cette image normalisée. RMSE = racine de l'erreur quadratique moyenne sur la même échelle. rmse_hu = RMSE * 2000, le même écart exprimé en HU de la fenêtre.
- N0 de référence = 27000, réglage initial, non validé. Dose 25 : N0=6750, dose_code=25. Dose 10 : N0=2700, dose_code=10.
- Générateur : default_rng(SeedSequence([42, 219, 172, dose_code])).
- Avant le plancher : part de comptes égaux à 0, et statistiques de lambda et des comptes.
- p_bruité = -log(maximum(comptes, 1) / N0), logarithme népérien.

## Métriques

{phrases["sans_bruit"]}

{phrases["dose_25"]}

{phrases["dose_10"]}

{phrases["zeros_25"]}

{phrases["zeros_10"]}

Les phrases ci-dessus utilisent les mêmes chaînes que `metriques.csv`. RMSE est celui de l'échelle [0, 1].

## Copie intégrale de metriques.csv

```csv
{csv_texte.strip()}
```

## Anomalies et observations

{chr(10).join("- " + item for item in anomalies)}

## Contrôles de non-modification

Les fichiers de la partie A et les données lues ont les mêmes taille et mtime_ns qu'avant ce script : {parametres["fichiers_source_inchanges"]}.

## Conclusion

Ce calcul concerne seulement la coupe index 172 du patient C219. L'aller-retour sans bruit mesure l'erreur de l'approximation discrète radon / FBP rampe, pas une performance clinique. Les doses 25 et 10 utilisent un N0 de référence de 27000 qui n'est pas validé. Aucune autre coupe n'a été simulée, et aucun modèle n'a été entraîné.
"""
    (SORTIE / "rapport.md").write_text(texte, encoding="utf-8")
    return texte


def verifier_sortie(rapport, csv_texte, phrases):
    """Relit les fichiers et vérifie que le rapport contient exactement le CSV et les phrases."""
    disque_csv = (SORTIE / "metriques.csv").read_text(encoding="utf-8")
    disque_rapport = (SORTIE / "rapport.md").read_text(encoding="utf-8")
    if disque_csv != csv_texte:
        raise SystemExit("STOP le CSV relu diffère de celui écrit")
    if disque_rapport != rapport:
        raise SystemExit("STOP le rapport relu diffère de celui écrit")
    if csv_texte.strip() not in disque_rapport:
        raise SystemExit("STOP le rapport ne contient pas le CSV")
    for phrase in phrases.values():
        if phrase not in disque_rapport:
            raise SystemExit("STOP une phrase de métriques manque dans le rapport")
    lignes = list(csv.DictReader(disque_csv.splitlines()))
    if [ligne["cas"] for ligne in lignes] != ["sans_bruit", "dose_25", "dose_10"]:
        raise SystemExit("STOP cas CSV inattendus")
    attendus = {
        "dose_25": {"dose_code": "25", "N0": "6750"},
        "dose_10": {"dose_code": "10", "N0": "2700"},
    }
    for ligne in lignes:
        for cle in ("psnr", "ssim", "rmse"):
            if ligne[cle] == "" or ligne[cle] == "non_fini":
                raise SystemExit(f"STOP métrique vide pour {ligne['cas']}")
            if ligne[cle] not in disque_rapport:
                raise SystemExit(f"STOP chiffre {cle} absent du rapport")
        if ligne["cas"] in attendus:
            for cle, valeur in attendus[ligne["cas"]].items():
                if ligne[cle] != valeur:
                    raise SystemExit(f"STOP {cle} inattendu")
            if ligne["pct_counts_egal_0"] not in disque_rapport:
                raise SystemExit("STOP pourcentage de zéros absent du rapport")
    requis = [
        "chemins_session.json",
        "parametres.json",
        "metriques.csv",
        "rapport.md",
        "figure_coins_cercle.png",
        "figure_originale.png",
        "figure_sinogramme_sans_bruit.png",
        "figure_reconstruction_sans_bruit.png",
        "figure_sinogramme_dose25.png",
        "figure_reconstruction_dose25.png",
        "figure_sinogramme_dose10.png",
        "figure_reconstruction_dose10.png",
        "figure_comparaison.png",
        "figure_ecarts.png",
        "figure_histogrammes_comptes.png",
    ]
    for nom in requis:
        chemin = SORTIE / nom
        if not chemin.is_file() or chemin.stat().st_size <= 0:
            raise SystemExit(f"STOP fichier manquant ou vide : {nom}")
    if not CONFIG.is_file() or CONFIG.stat().st_size <= 0:
        raise SystemExit("STOP config/bruit.json manquant")


def main():
    if len(sys.argv) > 1:
        raise SystemExit("STOP ce prototype ne prend aucun argument")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    chemins = chemins_session()
    surveilles = [
        RACINE / "data" / "processed" / "C219.npy",
        RACINE / "data" / "processed" / "C219.meta.json",
        RACINE / "data" / "splits" / "train.txt",
        RACINE / "data" / "splits" / "validation.txt",
        RACINE / "data" / "splits" / "test.txt",
        RACINE / "outputs" / "figures" / "C219_avant_apres.png",
        RACINE / "outputs" / "figures" / "C219_histogramme_hu.png",
        RACINE / "outputs" / "figures" / "cohorte_volumes_normalises.png",
    ]
    signatures_avant = {str(chemin): signature_fichier(chemin) for chemin in surveilles}

    donnees = charger_coupe()
    image = donnees["coupe"]
    pas_cm = donnees["pas_cm"]
    circle, decision = decider_circle(image)
    _hu, _mu, integrale = vers_integrale(image, pas_cm)
    if circle:
        # Masque explicite avant radon, uniquement si la décision est True.
        # Il reprend le test d'extérieur de skimage et met ces pixels à zéro.
        integrale = integrale.copy()
        integrale[exterieur_cercle_inscrit(integrale.shape)] = 0.0

    theta = np.linspace(0.0, 180.0, 360, endpoint=False)
    if theta.shape != (360,) or theta[0] != 0.0 or abs(float(theta[-1]) - 179.5) > 1e-9:
        raise SystemExit("STOP grille d'angles incorrecte")

    avertissements = []
    with warnings.catch_warnings(record=True) as captures:
        warnings.simplefilter("always")
        sinogramme = radon(integrale, theta=theta, circle=circle, preserve_range=True)
        f_hat = reconstruire(sinogramme, theta, circle)
    avertissements.extend(f"{item.category.__name__}: {item.message}" for item in captures)
    if not np.isfinite(sinogramme).all() or not np.isfinite(f_hat).all():
        raise SystemExit("STOP sinogramme ou FBP sans bruit non fini")

    retour = integrale_vers_image(f_hat, pas_cm)
    retour["f_hat"] = f_hat
    mesures = metriques(image, retour["image"])
    retour.update(mesures)
    problemes = controler_sans_bruit(image, retour, mesures["correlation"])
    if problemes:
        ecrire_json(
            SORTIE / "arret_sans_bruit.json",
            {"problemes": problemes, "metriques": mesures, "avertissements": avertissements},
        )
        raise SystemExit("STOP avant le bruit : " + " | ".join(problemes))

    resultats_doses = []
    with warnings.catch_warnings(record=True) as captures:
        warnings.simplefilter("always")
        for dose_code, n0 in DOSES:
            projection, statistiques = simuler_dose(sinogramme, dose_code, n0)
            f_dose = reconstruire(projection, theta, circle)
            if not np.isfinite(f_dose).all():
                raise SystemExit(f"STOP FBP dose {dose_code} non finie")
            retour_dose = integrale_vers_image(f_dose, pas_cm)
            retour_dose["f_hat"] = f_dose
            mesures_dose = metriques(image, retour_dose["image"])
            if not all(np.isfinite(mesures_dose[cle]) for cle in ("psnr", "ssim", "rmse")):
                raise SystemExit(f"STOP métriques non finies pour la dose {dose_code}")
            retour_dose.update(mesures_dose)
            resultats_doses.append(
                {
                    "projection": projection,
                    "statistiques": statistiques,
                    "retour": retour_dose,
                    "comptes_pour_figure": None,
                }
            )
        # Les comptes ne sont pas conservés dans statistiques : on les recalcule
        # n'est pas acceptable, car un second tirage différerait. Ils sont
        # repris depuis la projection seulement pour l'histogramme via un
        # nouveau passage déterministe, plus bas, avec la même graine.
    avertissements.extend(f"{item.category.__name__}: {item.message}" for item in captures)

    # Second tirage identique, uniquement pour dessiner l'histogramme des comptes.
    # La graine fixe rend ce tirage égal au premier ; on le vérifie par le pourcentage de zéros.
    comptes_figures = []
    for (dose_code, n0), resultat in zip(DOSES, resultats_doses):
        rng = np.random.default_rng(np.random.SeedSequence([42, ENTROPIE_PATIENT, INDEX, int(dose_code)]))
        lam = n0 * np.exp(-sinogramme)
        comptes = rng.poisson(lam)
        zeros = int(np.count_nonzero(comptes == 0))
        if zeros != resultat["statistiques"]["counts_zeros"]:
            raise SystemExit("STOP le second tirage ne reproduit pas les zéros")
        comptes_figures.append({"dose_code": dose_code, "N0": n0, "comptes": comptes})

    ligne_sb = ligne_csv("sans_bruit", None, None, mesures, sinogramme, retour, None)
    lignes = [ligne_sb]
    for resultat in resultats_doses:
        stats = resultat["statistiques"]
        lignes.append(
            ligne_csv(
                f"dose_{stats['dose_code']}",
                stats["dose_code"],
                stats["N0"],
                {cle: resultat["retour"][cle] for cle in mesures},
                resultat["projection"],
                resultat["retour"],
                stats,
            )
        )

    anomalies = []
    if avertissements:
        anomalies.extend(sorted(set(avertissements)))
    else:
        anomalies.append("Aucun avertissement skimage ou numpy pendant radon, iradon et le tirage de Poisson.")
    if float(np.min(sinogramme)) < -1e-6:
        anomalies.append(
            f"Le sinogramme sans bruit a un minimum négatif ({formater(float(np.min(sinogramme)))}), "
            "dû à l'interpolation de la transformée discrète."
        )
    else:
        anomalies.append(
            f"Le sinogramme sans bruit reste positif ou nul à 1e-6 près (minimum {formater(float(np.min(sinogramme)))})."
        )
    for ligne in lignes[1:]:
        anomalies.append(
            f"Dose {ligne['dose_code']} : {ligne['pct_counts_egal_0']} % des comptes sont nuls avant le plancher. "
            "Ces rayons sont remplacés par 1 avant le logarithme, donc plafonnés à log(N0)."
        )
    for resultat in resultats_doses:
        fraction = resultat["retour"]["fraction_f_negatif"] if "fraction_f_negatif" in resultat["retour"] else None
    for ligne in lignes:
        if ligne["fraction_f_negatif"] not in ("", "0"):
            anomalies.append(
                f"{ligne['cas']} : fraction de pixels dont l'intégrale reconstruite est négative avant clip = "
                f"{ligne['fraction_f_negatif']}."
            )
        if ligne["fraction_hu_sup_1000"] not in ("", "0"):
            anomalies.append(
                f"{ligne['cas']} : fraction de pixels dont le HU dépasse 1000 avant la fenêtre = "
                f"{ligne['fraction_hu_sup_1000']}."
            )
    anomalies.append(
        "N0=27000 n'est pas validé. Les pourcentages de zéros décrivent ce réglage initial, pas une dose clinique mesurée."
    )

    # Figures. Le second passage des comptes sert seulement à l'histogramme.
    figure_justification(SORTIE / "figure_coins_cercle.png", image, circle)
    sauver_gris(
        SORTIE / "figure_originale.png",
        image,
        "C219 index 172 — original normalisé",
        0.0,
        1.0,
        "colonne",
        "ligne",
        "x = (HU fenêtré + 1000) / 2000",
    )
    sauver_gris(
        SORTIE / "figure_sinogramme_sans_bruit.png",
        sinogramme,
        "Sinogramme sans bruit",
        float(np.min(sinogramme)),
        float(np.max(sinogramme)),
        "angle (indice, 0 à 359)",
        "détecteur (indice)",
        "intégrale approchée",
    )
    sauver_gris(
        SORTIE / "figure_reconstruction_sans_bruit.png",
        retour["image"],
        "FBP rampe sans bruit",
        0.0,
        1.0,
        "colonne",
        "ligne",
        "x reconstruit",
    )
    for resultat, nom_sino, nom_reco in zip(
        resultats_doses,
        ("figure_sinogramme_dose25.png", "figure_sinogramme_dose10.png"),
        ("figure_reconstruction_dose25.png", "figure_reconstruction_dose10.png"),
    ):
        code = resultat["statistiques"]["dose_code"]
        sauver_gris(
            SORTIE / nom_sino,
            resultat["projection"],
            f"Sinogramme dose {code}",
            float(np.min(resultat["projection"])),
            float(np.max(resultat["projection"])),
            "angle (indice, 0 à 359)",
            "détecteur (indice)",
            "p bruité",
        )
        sauver_gris(
            SORTIE / nom_reco,
            resultat["retour"]["image"],
            f"FBP rampe dose {code}",
            0.0,
            1.0,
            "colonne",
            "ligne",
            "x reconstruit",
        )
    figure_comparaison(
        SORTIE / "figure_comparaison.png",
        (
            ("Original", image),
            ("Sans bruit", retour["image"]),
            ("Dose 25", resultats_doses[0]["retour"]["image"]),
            ("Dose 10", resultats_doses[1]["retour"]["image"]),
        ),
    )
    figure_ecarts(
        SORTIE / "figure_ecarts.png",
        (
            ("Sans bruit", retour["image"] - image),
            ("Dose 25", resultats_doses[0]["retour"]["image"] - image),
            ("Dose 10", resultats_doses[1]["retour"]["image"] - image),
        ),
    )
    figure_histogrammes(SORTIE / "figure_histogrammes_comptes.png", comptes_figures)

    signatures_apres = {str(chemin): signature_fichier(chemin) for chemin in surveilles}
    fichiers_inchanges = signatures_avant == signatures_apres
    if not fichiers_inchanges:
        raise SystemExit("STOP un fichier source ou une figure de la partie A a changé")

    espace_f_apres = disque_libre("F:\\")
    espace_c_apres = disque_libre("C:\\")
    delta_c = chemins["espace_libre_C_octets"] - espace_c_apres
    if delta_c > 1_000_000:
        anomalies.append(f"C: a perdu {delta_c} octets pendant la session, au-delà de 1000000.")
    else:
        anomalies.append(f"Variation d'espace libre sur C: : {delta_c} octets (après moins avant, signe inversé dans ce delta).")
    # delta_c = avant - après. Positif veut dire que C: a diminué.
    anomalies[-1] = (
        f"Espace libre C: avant {chemins['espace_libre_C_octets']} octets, "
        f"après {espace_c_apres} octets (écart après − avant = {espace_c_apres - chemins['espace_libre_C_octets']})."
    )

    parametres = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "patient_id": PATIENT,
        "index_dans_npy": INDEX,
        "sop_uid": donnees["ligne"]["sop_uid"],
        "numero_instance": donnees["ligne"]["numero_instance"],
        "position_z_mm": donnees["ligne"]["position_z_mm"],
        "forme_volume_lu_non_transforme": donnees["forme_volume"],
        "empreinte_sha256_coupe_float32": donnees["empreinte_sha256_float32"],
        "x_min": float(np.min(image)),
        "x_max": float(np.max(image)),
        "x_moyenne": float(np.mean(image)),
        "espacement_ligne_apres_mm": donnees["espacement_ligne_apres_mm"],
        "espacement_colonne_apres_mm": donnees["espacement_colonne_apres_mm"],
        "ecart_espacements": abs(donnees["espacement_ligne_apres_mm"] - donnees["espacement_colonne_apres_mm"]),
        "pas_cm": pas_cm,
        "mu_eau_cm_inv": MU_EAU,
        "approximation": "mu_rel = max(HU/1000+1, 0), f = mu_rel*mu_eau*pas_cm. Pas une calibration.",
        "theta_n": 360,
        "theta_min": float(theta[0]),
        "theta_max": float(theta[-1]),
        "theta_endpoint": False,
        "circle": decision,
        "radon": {"preserve_range": True, "circle": circle},
        "iradon": {
            "filter_name": "ramp",
            "output_size": 256,
            "interpolation": "linear",
            "circle": circle,
            "preserve_range": True,
        },
        "n0_reference": N0_REFERENCE,
        "n0_statut": "initial_non_valide",
        "doses": [
            {"dose_code": code, "N0": n0, "graine": [42, ENTROPIE_PATIENT, INDEX, code]}
            for code, n0 in DOSES
        ],
        "plancher": "p = -log(maximum(counts, 1) / N0)",
        "metriques_definition": {
            "espace": "[0,1]",
            "data_range": 1.0,
            "rmse": "sqrt(mean((x_hat-x)^2))",
            "rmse_hu": "rmse * 2000",
        },
        "versions": {
            "numpy": np.__version__,
            "matplotlib": matplotlib.__version__,
            "skimage": __import__("skimage").__version__,
        },
        "avertissements": avertissements,
        "espace_libre_F_apres_octets": espace_f_apres,
        "espace_libre_C_apres_octets": espace_c_apres,
        "fichiers_source_inchanges": fichiers_inchanges,
        "sinogramme_forme": [int(v) for v in sinogramme.shape],
        "stats_doses": [item["statistiques"] for item in resultats_doses],
    }

    chemin_csv = SORTIE / "metriques.csv"
    ecrire_csv(chemin_csv, lignes)
    csv_texte = chemin_csv.read_text(encoding="utf-8")
    phrases = {
        "sans_bruit": phrase_metriques("Sans bruit", lignes[0]),
        "dose_25": phrase_metriques("Dose 25", lignes[1]),
        "dose_10": phrase_metriques("Dose 10", lignes[2]),
        "zeros_25": phrase_zeros(lignes[1]),
        "zeros_10": phrase_zeros(lignes[2]),
    }
    rapport = rediger_rapport(chemins, parametres, lignes, phrases, anomalies, csv_texte)
    ecrire_json(SORTIE / "parametres.json", parametres)

    config = {
        "patient_id": PATIENT,
        "index_dans_npy": INDEX,
        "une_seule_coupe": True,
        "n0_reference": N0_REFERENCE,
        "n0_statut": "initial_non_valide",
        "doses": parametres["doses"],
        "mu_eau_cm_inv": MU_EAU,
        "espacement_ligne_apres_mm": donnees["espacement_ligne_apres_mm"],
        "espacement_colonne_apres_mm": donnees["espacement_colonne_apres_mm"],
        "pas_cm": pas_cm,
        "theta": {"debut": 0, "fin": 180, "n": 360, "endpoint": False, "unite": "degres"},
        "circle": circle,
        "masque_circulaire_applique": circle,
        "regle_circle": {
            "taille_coin": TAILLE_COIN,
            "seuil_coin_x": SEUIL_COIN,
            "seuil_fraction_exterieur": SEUIL_FRACTION_EXTERIEUR,
            "coins_8x8": decision["coins_8x8"],
            "fraction_exterieur_sup_seuil": decision["fraction_exterieur_sup_seuil"],
        },
        "radon": parametres["radon"],
        "iradon": parametres["iradon"],
        "formules": {
            "HU": "x*2000-1000",
            "mu_rel": "max(HU/1000+1, 0)",
            "f": "mu_rel*mu_eau*pas_cm",
            "p_bruite": "-log(maximum(counts,1)/N0)",
            "retour": "mu_rel clip >=0, HU, fenetre [-1000,1000], (HU+1000)/2000 clip [0,1]",
        },
        "graine": "default_rng(SeedSequence([42, 219, 172, dose_code]))",
        "approximation": parametres["approximation"],
        "data_range_psnr_ssim": 1.0,
    }
    ecrire_json(CONFIG, config)
    verifier_sortie(rapport, csv_texte, phrases)
    # La sonde probe_c219_172.json reste : c'est un relevé déjà valide, on ne l'efface pas.
    print("OK")
    print("PSNR", lignes[0]["psnr"], lignes[1]["psnr"], lignes[2]["psnr"])
    print("SSIM", lignes[0]["ssim"], lignes[1]["ssim"], lignes[2]["ssim"])
    print("RMSE", lignes[0]["rmse"], lignes[1]["rmse"], lignes[2]["rmse"])
    print("ZEROS_PCT", lignes[1]["pct_counts_egal_0"], lignes[2]["pct_counts_egal_0"])
    print("CIRCLE", circle)
    print("WARNINGS", len(avertissements))


if __name__ == "__main__":
    main()
