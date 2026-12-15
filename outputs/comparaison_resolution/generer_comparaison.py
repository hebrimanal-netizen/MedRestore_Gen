# -*- coding: utf-8 -*-
"""Comparaison 512 d'origine contre 256 stocké, remonté en 512.

Lecture seule de data/raw et data/processed. Écrit uniquement dans ce dossier.
Ne réentraîne rien et ne modifie pas le prétraitement.

La fenêtre et le redimensionnement recopient medrestore/donnees_partition.py :
HU = valeur_stockée * RescaleSlope + RescaleIntercept,
fenêtre [-1000, 1000], x = (HU_fenêtré + 1000) / 2000,
Pillow mode F, Image.Resampling.BILINEAR.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
TEMP = RACINE / "temp"
TEMP.mkdir(parents=True, exist_ok=True)
os.environ["TEMP"] = str(TEMP)
os.environ["TMP"] = str(TEMP)
os.environ["MPLCONFIGDIR"] = str(TEMP)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pydicom
import PIL
from PIL import Image
from matplotlib.patches import Rectangle
from scipy import ndimage
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

SORTIE = Path(__file__).resolve().parent
INDEX = RACINE / "outputs" / "rapports" / "index_coupes.csv"
TRAITES = RACINE / "data" / "processed"
BRUTS = RACINE / "data" / "raw"

BORNE_HU_MIN = -1000.0
BORNE_HU_MAX = 1000.0
LARGEUR_FENETRE = 2000.0
COTE_ZOOM = 128
MARGE_ZOOM = 32
PAS_ZOOM = 8
PLAFOND_AIR = 0.02
SEUIL_TISSU = 0.12
RAYON_INDEX = 20

# Patients train et validation seulement. Fractions le long de la pile (0 = premier index).
CANDIDATS = (
    ("C219", 0.20),
    ("C180", 0.35),
    ("C145", 0.50),
    ("C002", 0.65),
    ("C098", 0.80),
    ("C246", 0.42),
    ("C280", 0.58),
    ("C001", 0.30),
    ("C218", 0.55),
    ("C295", 0.72),
)

COLONNES_CSV = (
    "patient_id",
    "partition",
    "index_dans_npy",
    "n_coupes",
    "fraction_index",
    "fraction_demandee",
    "numero_instance",
    "position_z_mm",
    "sop_uid",
    "fichier_dicom",
    "lignes_origine",
    "colonnes_origine",
    "espacement_ligne_mm",
    "espacement_colonne_mm",
    "espacement_ligne_apres_mm",
    "espacement_colonne_apres_mm",
    "epaisseur_mm",
    "rescale_slope",
    "rescale_intercept",
    "mae",
    "rmse",
    "psnr_db",
    "ssim",
    "mae_hu_fenetre",
    "rmse_hu_fenetre",
    "mae_hors_air",
    "rmse_hors_air",
    "abs_p50",
    "abs_p95",
    "abs_p99",
    "abs_max",
    "fraction_abs_gt_0_01",
    "fraction_abs_gt_0_025",
    "fraction_abs_gt_0_05",
    "mae_fort_gradient",
    "mae_faible_gradient",
    "seuil_gradient_p75",
    "mae_zoom",
    "rmse_zoom",
    "zoom_ligne",
    "zoom_colonne",
    "zoom_cote",
    "rederive_max_abs",
    "rederive_mae",
    "norm512_min",
    "norm512_max",
    "up512_min",
    "up512_max",
    "fraction_tissu_256",
)


def redimensionner(image, taille):
    """Même appel que redimensionner_256 : Pillow bilinéaire, mode F, float32."""
    resample = getattr(getattr(Image, "Resampling", Image), "BILINEAR")
    source = np.ascontiguousarray(image, dtype=np.float32)
    tableau = Image.fromarray(source, mode="F")
    redimensionne = tableau.resize((int(taille), int(taille)), resample=resample)
    return np.asarray(redimensionne, dtype=np.float32)


def normaliser_dicom(chemin):
    """Fenêtre projet sur la matrice native. Pas de redimensionnement."""
    jeu = pydicom.dcmread(str(chemin), force=False)
    if "RescaleSlope" not in jeu or "RescaleIntercept" not in jeu:
        raise RuntimeError(f"pente ou intercept absent : {chemin}")
    pente = float(jeu.RescaleSlope)
    intercept = float(jeu.RescaleIntercept)
    stockees = np.asarray(jeu.pixel_array)
    hu = stockees.astype(np.float32) * np.float32(pente) + np.float32(intercept)
    fenetre = np.clip(hu, np.float32(BORNE_HU_MIN), np.float32(BORNE_HU_MAX))
    normalise = (fenetre.astype(np.float32) - np.float32(BORNE_HU_MIN)) / np.float32(LARGEUR_FENETRE)
    normalise = np.asarray(normalise, dtype=np.float32)
    entete = {
        "sop_uid": str(jeu.SOPInstanceUID),
        "numero_instance": int(getattr(jeu, "InstanceNumber", -1)),
        "position_z_mm": float(jeu.ImagePositionPatient[2]),
        "lignes": int(jeu.Rows),
        "colonnes": int(jeu.Columns),
        "pente": pente,
        "intercept": intercept,
        "photometrie": str(getattr(jeu, "PhotometricInterpretation", "")),
        "espacement": [float(v) for v in jeu.PixelSpacing],
    }
    del jeu, stockees, hu, fenetre
    return normalise, entete


def lire_index():
    par_patient = {}
    with INDEX.open("r", encoding="utf-8-sig", newline="") as fichier:
        for ligne in csv.DictReader(fichier):
            par_patient.setdefault(ligne["patient_id"], []).append(ligne)
    for patient, lignes in par_patient.items():
        lignes.sort(key=lambda element: int(element["index_dans_npy"]))
        attendu = list(range(len(lignes)))
        lu = [int(element["index_dans_npy"]) for element in lignes]
        if lu != attendu:
            raise RuntimeError(f"index non contigu pour {patient}")
    return par_patient


def lire_partitions():
    partitions = {}
    for nom in ("train", "validation", "test"):
        chemin = RACINE / "data" / "splits" / f"{nom}.txt"
        for ligne in chemin.read_text(encoding="utf-8").splitlines():
            patient = ligne.strip()
            if patient:
                if patient in partitions:
                    raise RuntimeError(f"{patient} dans deux partitions")
                partitions[patient] = nom
    return partitions


def lignes_meta(patient):
    chemin = TRAITES / f"{patient}.meta.json"
    if not chemin.exists():
        return {}
    meta = json.loads(chemin.read_text(encoding="utf-8"))
    brut = meta.get("lignes_index")
    if brut is None:
        brut = meta.get("lignes") or []
    return {int(ligne["index_dans_npy"]): ligne for ligne in brut}


def trouver_dicom(patient, sop, chemin_meta):
    if chemin_meta:
        candidat = Path(str(chemin_meta))
        if candidat.is_file():
            return candidat
    dossier = BRUTS / patient
    if not dossier.is_dir():
        raise FileNotFoundError(f"dossier DICOM absent : {dossier}")
    for chemin in sorted(dossier.rglob("*.dcm")):
        entete = pydicom.dcmread(str(chemin), stop_before_pixels=True, force=False)
        if str(getattr(entete, "SOPInstanceUID", "")) == sop:
            return chemin
    raise FileNotFoundError(f"SOP introuvable pour {patient} : {sop}")


def choisir_index(volume, fraction):
    """Reste près de la fraction demandée, sur une coupe qui contient du tissu."""
    n = int(volume.shape[0])
    cible = int(round(float(fraction) * (n - 1)))
    lo = max(0, cible - RAYON_INDEX)
    hi = min(n - 1, cible + RAYON_INDEX)
    meilleur = None
    for indice in range(lo, hi + 1):
        coupe = volume[indice]
        tissu = float(np.mean((coupe > 0.05) & (coupe < 0.95)))
        if tissu < SEUIL_TISSU:
            continue
        cle = (abs(indice - cible), -tissu)
        if meilleur is None or cle < meilleur[0]:
            meilleur = (cle, indice, tissu, cible)
    if meilleur is None:
        raise RuntimeError(f"aucune coupe avec assez de tissu autour de la fraction {fraction}")
    _cle, indice, tissu, cible = meilleur
    return indice, tissu, cible


def choisir_zoom(image):
    """Fenêtre intérieure à fort gradient dans les intensités pulmonaires.

    Le masque « hors air extérieur » sert à ne pas viser le bord du champ.
    Ce n'est pas une segmentation clinique.
    """
    hauteur, largeur = image.shape
    air = image <= 0.08
    bord = np.zeros(image.shape, dtype=bool)
    bord[0, :] = bord[-1, :] = bord[:, 0] = bord[:, -1] = True
    graines = bord & air
    if np.any(graines):
        exterieur = ndimage.binary_propagation(graines, mask=air)
        corps = ~exterieur
    else:
        corps = np.ones(image.shape, dtype=bool)
    poumon = corps & (image >= 0.03) & (image <= 0.42)
    poumon = ndimage.binary_opening(poumon, iterations=1)
    poumon = ndimage.binary_dilation(poumon, iterations=2)
    gy, gx = np.gradient(image.astype(np.float64))
    gradient = np.hypot(gx, gy)
    distance = ndimage.distance_transform_edt(corps)
    meilleur = None
    y_max = hauteur - COTE_ZOOM - MARGE_ZOOM
    x_max = largeur - COTE_ZOOM - MARGE_ZOOM
    for y in range(MARGE_ZOOM, y_max + 1, PAS_ZOOM):
        for x in range(MARGE_ZOOM, x_max + 1, PAS_ZOOM):
            couverture = float(poumon[y : y + COTE_ZOOM, x : x + COTE_ZOOM].mean())
            if couverture < 0.40:
                continue
            patch = image[y : y + COTE_ZOOM, x : x + COTE_ZOOM]
            etendue = float(np.percentile(patch, 95) - np.percentile(patch, 5))
            if etendue < 0.04:
                continue
            grad_moyen = float(gradient[y : y + COTE_ZOOM, x : x + COTE_ZOOM].mean())
            dist_med = float(np.median(distance[y : y + COTE_ZOOM, x : x + COTE_ZOOM]))
            score = grad_moyen * couverture * etendue * min(dist_med, 60.0) / 60.0
            if meilleur is None or score > meilleur[0]:
                meilleur = (score, y, x)
    if meilleur is not None:
        return meilleur[1], meilleur[2], "poumon_gradient"
    # Repli : plus fort gradient dans le corps, loin du bord du champ.
    for y in range(MARGE_ZOOM, y_max + 1, PAS_ZOOM):
        for x in range(MARGE_ZOOM, x_max + 1, PAS_ZOOM):
            if float(corps[y : y + COTE_ZOOM, x : x + COTE_ZOOM].mean()) < 0.70:
                continue
            dist_med = float(np.median(distance[y : y + COTE_ZOOM, x : x + COTE_ZOOM]))
            if dist_med < 12.0:
                continue
            grad_moyen = float(gradient[y : y + COTE_ZOOM, x : x + COTE_ZOOM].mean())
            if meilleur is None or grad_moyen > meilleur[0]:
                meilleur = (grad_moyen, y, x)
    if meilleur is None:
        raise RuntimeError("fenêtre de zoom introuvable")
    return meilleur[1], meilleur[2], "repli_corps"


def mesures(origine, remontee, zoom):
    a = np.asarray(origine, dtype=np.float64)
    b = np.asarray(remontee, dtype=np.float64)
    ecart = np.abs(a - b)
    mse = float(np.mean((a - b) ** 2))
    rmse = float(np.sqrt(mse))
    mae = float(np.mean(ecart))
    psnr = float(peak_signal_noise_ratio(a, b, data_range=1.0))
    ssim = float(
        structural_similarity(
            a,
            b,
            data_range=1.0,
            win_size=7,
            gaussian_weights=False,
        )
    )
    hors_air = a > PLAFOND_AIR
    if not np.any(hors_air):
        raise RuntimeError("coupe sans pixel hors air")
    mae_hors = float(np.mean(ecart[hors_air]))
    rmse_hors = float(np.sqrt(np.mean((a - b)[hors_air] ** 2)))
    gy, gx = np.gradient(a)
    gradient = np.hypot(gx, gy)
    seuil = float(np.percentile(gradient[hors_air], 75))
    fort = hors_air & (gradient >= seuil)
    faible = hors_air & (gradient < seuil)
    y, x = zoom
    fenetre = ecart[y : y + COTE_ZOOM, x : x + COTE_ZOOM]
    return {
        "ecart": ecart.astype(np.float32),
        "mae": mae,
        "rmse": rmse,
        "mse": mse,
        "psnr_db": psnr,
        "ssim": ssim,
        "mae_hu_fenetre": mae * LARGEUR_FENETRE,
        "rmse_hu_fenetre": rmse * LARGEUR_FENETRE,
        "mae_hors_air": mae_hors,
        "rmse_hors_air": rmse_hors,
        "abs_p50": float(np.percentile(ecart, 50)),
        "abs_p95": float(np.percentile(ecart, 95)),
        "abs_p99": float(np.percentile(ecart, 99)),
        "abs_max": float(np.max(ecart)),
        "fraction_abs_gt_0_01": float(np.mean(ecart > 0.01)),
        "fraction_abs_gt_0_025": float(np.mean(ecart > 0.025)),
        "fraction_abs_gt_0_05": float(np.mean(ecart > 0.05)),
        "mae_fort_gradient": float(np.mean(ecart[fort])),
        "mae_faible_gradient": float(np.mean(ecart[faible])),
        "seuil_gradient_p75": seuil,
        "mae_zoom": float(np.mean(fenetre)),
        "rmse_zoom": float(np.sqrt(np.mean(fenetre ** 2))),
    }


def barre_echelle(ax, espacement_mm, largeur_image):
    if not np.isfinite(espacement_mm) or espacement_mm <= 0:
        return
    pixels = 50.0 / float(espacement_mm)
    if pixels >= largeur_image * 0.45:
        return
    x0 = 18.0
    y0 = largeur_image - 28.0
    ax.plot([x0, x0 + pixels], [y0, y0], color="black", linewidth=3.0, solid_capstyle="butt")
    ax.plot([x0, x0 + pixels], [y0, y0], color="white", linewidth=1.4, solid_capstyle="butt")
    ax.text(
        x0,
        y0 - 8,
        "50 mm",
        color="white",
        fontsize=8,
        va="bottom",
        ha="left",
        bbox={"facecolor": "black", "alpha": 0.55, "edgecolor": "none", "pad": 1.0},
    )


def cadre(ax, y, x, cote, couleur):
    ax.add_patch(
        Rectangle(
            (x - 0.5, y - 0.5),
            cote,
            cote,
            fill=False,
            edgecolor=couleur,
            linewidth=1.25,
        )
    )


def style_axe(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#bbbbbb")
        spine.set_linewidth(0.4)


def afficher_gris(ax, image, titre, interpolation):
    ax.imshow(image, cmap="gray", vmin=0.0, vmax=1.0, interpolation=interpolation)
    ax.set_title(titre, fontsize=10, pad=4)
    style_axe(ax)


def afficher_ecart(ax, ecart, titre, plafond):
    trace = ax.imshow(ecart, cmap="magma", vmin=0.0, vmax=plafond, interpolation="nearest")
    ax.set_title(titre, fontsize=10, pad=4)
    style_axe(ax)
    return trace


def dessiner_coupe(cas, plafond):
    origine = cas["origine"]
    stocke = cas["stocke"]
    remontee = cas["remontee"]
    ecart = cas["mesures"]["ecart"]
    y = cas["zoom_ligne"]
    x = cas["zoom_colonne"]
    fig, axes = plt.subplots(2, 4, figsize=(16.8, 9.15), dpi=140, constrained_layout=True)
    afficher_gris(axes[0, 0], origine, "512 d'origine", "nearest")
    afficher_gris(axes[0, 1], stocke, "256 stocké", "nearest")
    afficher_gris(axes[0, 2], remontee, "256 remonté en 512", "nearest")
    trace = afficher_ecart(axes[0, 3], ecart, "|écart|", plafond)
    cadre(axes[0, 0], y, x, COTE_ZOOM, "#e10600")
    cadre(axes[0, 1], y // 2, x // 2, COTE_ZOOM // 2, "#e10600")
    cadre(axes[0, 2], y, x, COTE_ZOOM, "#e10600")
    cadre(axes[0, 3], y, x, COTE_ZOOM, "#ffe14a")
    barre_echelle(axes[0, 0], cas["espacement_ligne_mm"], 512)
    barre_echelle(axes[0, 1], cas["espacement_ligne_apres_mm"], 256)
    barre_echelle(axes[0, 2], cas["espacement_ligne_mm"], 512)
    zoom_256_y = y // 2
    zoom_256_x = x // 2
    zoom_256_cote = COTE_ZOOM // 2
    afficher_gris(
        axes[1, 0],
        origine[y : y + COTE_ZOOM, x : x + COTE_ZOOM],
        "Zoom 512",
        "nearest",
    )
    afficher_gris(
        axes[1, 1],
        stocke[zoom_256_y : zoom_256_y + zoom_256_cote, zoom_256_x : zoom_256_x + zoom_256_cote],
        "Zoom 256 natif",
        "nearest",
    )
    afficher_gris(
        axes[1, 2],
        remontee[y : y + COTE_ZOOM, x : x + COTE_ZOOM],
        "Zoom 256 remonté",
        "nearest",
    )
    trace_zoom = afficher_ecart(
        axes[1, 3],
        ecart[y : y + COTE_ZOOM, x : x + COTE_ZOOM],
        "Zoom |écart|",
        plafond,
    )
    fig.colorbar(trace, ax=axes[0, 3], fraction=0.046, pad=0.02).set_label("|écart| sur [0, 1]")
    fig.colorbar(trace_zoom, ax=axes[1, 3], fraction=0.046, pad=0.02).set_label("même échelle")
    m = cas["mesures"]
    fig.suptitle(
        f"{cas['patient_id']}  {cas['partition']}  |  index {cas['index_dans_npy']} / {cas['n_coupes'] - 1}"
        f"  |  instance {cas['numero_instance']}  |  z {cas['position_z_mm']:.2f} mm\n"
        f"Fenêtre [-1000, 1000] HU → [0, 1].  "
        f"MAE {m['mae']:.4f} ({m['mae_hu_fenetre']:.1f} HU fenêtre)   "
        f"RMSE {m['rmse']:.4f}   PSNR {m['psnr_db']:.2f} dB   SSIM {m['ssim']:.4f}\n"
        "Le 256 stocké est affiché en plus proche voisin. "
        "La remontée est le bilinéaire Pillow vers 512. "
        "L'écart mesure ce redimensionnement.",
        fontsize=11,
    )
    chemin = SORTIE / f"comparaison_{cas['numero']:02d}.png"
    fig.savefig(chemin, dpi=140, facecolor="white")
    plt.close(fig)
    return chemin


def dessiner_planche(cas_liste, plafond):
    fig, axes = plt.subplots(
        len(cas_liste),
        4,
        figsize=(13.4, 2.55 * len(cas_liste) + 1.15),
        dpi=110,
        constrained_layout=True,
    )
    entetes = ("512 d'origine", "256 stocké", "256 remonté en 512", "|écart|")
    for rang, cas in enumerate(cas_liste):
        images = (cas["origine"], cas["stocke"], cas["remontee"])
        interpolations = ("nearest", "nearest", "nearest")
        for colonne in range(3):
            axes[rang, colonne].imshow(
                images[colonne],
                cmap="gray",
                vmin=0.0,
                vmax=1.0,
                interpolation=interpolations[colonne],
            )
            style_axe(axes[rang, colonne])
        trace = axes[rang, 3].imshow(
            cas["mesures"]["ecart"],
            cmap="magma",
            vmin=0.0,
            vmax=plafond,
            interpolation="nearest",
        )
        style_axe(axes[rang, 3])
        if rang == 0:
            for colonne, entete in enumerate(entetes):
                axes[0, colonne].set_title(entete, fontsize=11)
        m = cas["mesures"]
        axes[rang, 0].set_ylabel(
            f"{cas['patient_id']}\n{cas['partition']}\n"
            f"i {cas['index_dans_npy']}\n"
            f"MAE {m['mae']:.3f}\nSSIM {m['ssim']:.3f}",
            fontsize=7.5,
        )
    fig.colorbar(trace, ax=axes[:, 3], fraction=0.03, pad=0.02, label="|écart| , plafond P99 commun")
    maes = [cas["mesures"]["mae"] for cas in cas_liste]
    ssims = [cas["mesures"]["ssim"] for cas in cas_liste]
    psnrs = [cas["mesures"]["psnr_db"] for cas in cas_liste]
    fig.suptitle(
        "Planche 512 d'origine, 256 stocké, remontée bilinéaire et écart absolu\n"
        f"10 coupes, fenêtre [0, 1].  MAE moyenne {np.mean(maes):.4f}   "
        f"PSNR moyen {np.mean(psnrs):.2f} dB   SSIM moyenne {np.mean(ssims):.4f}",
        fontsize=13,
    )
    chemin = SORTIE / "planche_comparative.png"
    fig.savefig(chemin, dpi=110, facecolor="white")
    plt.close(fig)
    return chemin


def dessiner_carte(cas_liste, plafond):
    fig = plt.figure(figsize=(15.6, 8.8), dpi=120, constrained_layout=True)
    grille = fig.add_gridspec(3, 5, height_ratios=(1.0, 1.0, 0.72))
    trace = None
    for rang, cas in enumerate(cas_liste):
        ax = fig.add_subplot(grille[rang // 5, rang % 5])
        trace = ax.imshow(
            cas["mesures"]["ecart"],
            cmap="magma",
            vmin=0.0,
            vmax=plafond,
            interpolation="nearest",
        )
        m = cas["mesures"]
        ax.set_title(
            f"{cas['patient_id']}  i{cas['index_dans_npy']}\n"
            f"MAE {m['mae']:.3f}  max {m['abs_max']:.2f}",
            fontsize=8.5,
        )
        style_axe(ax)
    fig.colorbar(trace, ax=fig.axes, fraction=0.03, pad=0.015, label="|écart| sur [0, 1]")
    ax_hist = fig.add_subplot(grille[2, :])
    valeurs = np.concatenate([cas["mesures"]["ecart"].ravel() for cas in cas_liste])
    ax_hist.hist(valeurs, bins=80, range=(0.0, float(plafond)), color="#6a3d9a", log=True)
    ax_hist.set_xlabel("|écart| (échelle affichée jusqu'au P99 groupé)")
    ax_hist.set_ylabel("pixels (log)")
    ax_hist.set_title("Histogramme groupé des 10 cartes, limité au plafond d'affichage")
    chemin = SORTIE / "carte_erreur.png"
    fig.savefig(chemin, dpi=120, facecolor="white")
    plt.close(fig)
    return chemin


def nombre(valeur, decimales):
    return f"{float(valeur):.{decimales}f}"


def ecrire_csv(cas_liste):
    chemin = SORTIE / "metriques_comparaison.csv"
    with chemin.open("w", encoding="utf-8-sig", newline="") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=COLONNES_CSV)
        auteur.writeheader()
        for cas in cas_liste:
            m = cas["mesures"]
            ligne = {
                "patient_id": cas["patient_id"],
                "partition": cas["partition"],
                "index_dans_npy": cas["index_dans_npy"],
                "n_coupes": cas["n_coupes"],
                "fraction_index": nombre(cas["fraction_index"], 6),
                "fraction_demandee": nombre(cas["fraction_demandee"], 2),
                "numero_instance": cas["numero_instance"],
                "position_z_mm": nombre(cas["position_z_mm"], 4),
                "sop_uid": cas["sop_uid"],
                "fichier_dicom": cas["fichier_dicom"],
                "lignes_origine": cas["lignes_origine"],
                "colonnes_origine": cas["colonnes_origine"],
                "espacement_ligne_mm": nombre(cas["espacement_ligne_mm"], 6),
                "espacement_colonne_mm": nombre(cas["espacement_colonne_mm"], 6),
                "espacement_ligne_apres_mm": nombre(cas["espacement_ligne_apres_mm"], 6),
                "espacement_colonne_apres_mm": nombre(cas["espacement_colonne_apres_mm"], 6),
                "epaisseur_mm": cas["epaisseur_mm"],
                "rescale_slope": cas["rescale_slope"],
                "rescale_intercept": cas["rescale_intercept"],
                "mae": nombre(m["mae"], 8),
                "rmse": nombre(m["rmse"], 8),
                "psnr_db": nombre(m["psnr_db"], 6),
                "ssim": nombre(m["ssim"], 8),
                "mae_hu_fenetre": nombre(m["mae_hu_fenetre"], 6),
                "rmse_hu_fenetre": nombre(m["rmse_hu_fenetre"], 6),
                "mae_hors_air": nombre(m["mae_hors_air"], 8),
                "rmse_hors_air": nombre(m["rmse_hors_air"], 8),
                "abs_p50": nombre(m["abs_p50"], 8),
                "abs_p95": nombre(m["abs_p95"], 8),
                "abs_p99": nombre(m["abs_p99"], 8),
                "abs_max": nombre(m["abs_max"], 8),
                "fraction_abs_gt_0_01": nombre(m["fraction_abs_gt_0_01"], 8),
                "fraction_abs_gt_0_025": nombre(m["fraction_abs_gt_0_025"], 8),
                "fraction_abs_gt_0_05": nombre(m["fraction_abs_gt_0_05"], 8),
                "mae_fort_gradient": nombre(m["mae_fort_gradient"], 8),
                "mae_faible_gradient": nombre(m["mae_faible_gradient"], 8),
                "seuil_gradient_p75": nombre(m["seuil_gradient_p75"], 8),
                "mae_zoom": nombre(m["mae_zoom"], 8),
                "rmse_zoom": nombre(m["rmse_zoom"], 8),
                "zoom_ligne": cas["zoom_ligne"],
                "zoom_colonne": cas["zoom_colonne"],
                "zoom_cote": COTE_ZOOM,
                "rederive_max_abs": nombre(cas["rederive_max_abs"], 10),
                "rederive_mae": nombre(cas["rederive_mae"], 10),
                "norm512_min": nombre(cas["norm512_min"], 8),
                "norm512_max": nombre(cas["norm512_max"], 8),
                "up512_min": nombre(cas["up512_min"], 8),
                "up512_max": nombre(cas["up512_max"], 8),
                "fraction_tissu_256": nombre(cas["fraction_tissu_256"], 6),
            }
            auteur.writerow(ligne)
    return chemin


def preparer_cas(index_patients, partitions):
    cas_liste = []
    for numero, (patient, fraction) in enumerate(CANDIDATS, start=1):
        print(f"COUPE {numero} {patient} fraction {fraction}", flush=True)
        partition = partitions[patient]
        if partition == "test":
            raise RuntimeError(f"{patient} est dans le test scellé, hors sélection")
        lignes = index_patients[patient]
        volume = np.load(TRAITES / f"{patient}.npy", mmap_mode="r")
        if tuple(volume.shape[1:]) != (256, 256):
            raise RuntimeError(f"{patient} n'est pas 256×256 : {volume.shape}")
        if volume.shape[0] != len(lignes):
            raise RuntimeError(f"{patient} : NPY {volume.shape[0]} contre index {len(lignes)}")
        indice, tissu, cible = choisir_index(volume, fraction)
        stocke = np.empty((256, 256), dtype=np.float32)
        stocke[...] = volume[indice]
        del volume
        ligne = lignes[indice]
        if int(ligne["lignes_origine"]) != 512 or int(ligne["colonnes_origine"]) != 512:
            raise RuntimeError(f"{patient} index {indice} n'est pas 512×512 dans l'index")
        meta = lignes_meta(patient)
        chemin_meta = (meta.get(indice) or {}).get("fichier_dicom")
        chemin = trouver_dicom(patient, ligne["sop_uid"], chemin_meta)
        origine, entete = normaliser_dicom(chemin)
        if entete["lignes"] != 512 or entete["colonnes"] != 512:
            raise RuntimeError(f"{chemin.name} est {entete['lignes']}×{entete['colonnes']}, pas 512×512")
        if entete["sop_uid"] != ligne["sop_uid"]:
            raise RuntimeError(f"SOP différent pour {patient} index {indice}")
        if entete["numero_instance"] != int(ligne["numero_instance"]):
            raise RuntimeError(f"InstanceNumber différent pour {patient} index {indice}")
        if abs(entete["position_z_mm"] - float(ligne["position_z_mm"])) > 0.05:
            raise RuntimeError(f"position z différente pour {patient} index {indice}")
        if abs(entete["pente"] - float(ligne["rescale_slope"])) > 1e-4:
            raise RuntimeError(f"pente différente pour {patient} index {indice}")
        if abs(entete["intercept"] - float(ligne["rescale_intercept"])) > 1e-3:
            raise RuntimeError(f"intercept différent pour {patient} index {indice}")
        if abs(entete["espacement"][0] - float(ligne["espacement_ligne_mm"])) > 1e-3:
            raise RuntimeError(f"PixelSpacing différent pour {patient} index {indice}")
        rederive = np.clip(redimensionner(origine, 256), 0.0, 1.0).astype(np.float32)
        ecart_rederive = np.abs(rederive.astype(np.float64) - stocke.astype(np.float64))
        max_rederive = float(ecart_rederive.max())
        if max_rederive > 1e-5:
            raise RuntimeError(
                f"{patient} index {indice} : le 256 recalculé s'écarte du stocké de {max_rederive}"
            )
        remontee = redimensionner(stocke, 512)
        zoom_y, zoom_x, zoom_regle = choisir_zoom(origine)
        if zoom_y % 2 or zoom_x % 2:
            raise RuntimeError("le zoom doit tomber sur une coordonnée paire")
        metrique = mesures(origine, remontee, (zoom_y, zoom_x))
        cas_liste.append(
            {
                "numero": numero,
                "patient_id": patient,
                "partition": partition,
                "index_dans_npy": indice,
                "n_coupes": len(lignes),
                "fraction_index": indice / (len(lignes) - 1),
                "fraction_demandee": fraction,
                "index_cible": cible,
                "numero_instance": entete["numero_instance"],
                "position_z_mm": entete["position_z_mm"],
                "sop_uid": entete["sop_uid"],
                "fichier_dicom": str(chemin),
                "photometrie": entete["photometrie"],
                "lignes_origine": 512,
                "colonnes_origine": 512,
                "espacement_ligne_mm": float(ligne["espacement_ligne_mm"]),
                "espacement_colonne_mm": float(ligne["espacement_colonne_mm"]),
                "espacement_ligne_apres_mm": float(ligne["espacement_ligne_apres_mm"]),
                "espacement_colonne_apres_mm": float(ligne["espacement_colonne_apres_mm"]),
                "epaisseur_mm": ligne["epaisseur_mm"],
                "rescale_slope": float(ligne["rescale_slope"]),
                "rescale_intercept": float(ligne["rescale_intercept"]),
                "fraction_tissu_256": tissu,
                "rederive_max_abs": max_rederive,
                "rederive_mae": float(ecart_rederive.mean()),
                "norm512_min": float(origine.min()),
                "norm512_max": float(origine.max()),
                "up512_min": float(remontee.min()),
                "up512_max": float(remontee.max()),
                "zoom_ligne": int(zoom_y),
                "zoom_colonne": int(zoom_x),
                "zoom_regle": zoom_regle,
                "origine": origine,
                "stocke": stocke,
                "remontee": remontee,
                "mesures": metrique,
            }
        )
        print(
            f"  index {indice} MAE {metrique['mae']:.4f} PSNR {metrique['psnr_db']:.2f} "
            f"SSIM {metrique['ssim']:.4f} rederive {max_rederive:.3e} zoom {zoom_regle}",
            flush=True,
        )
    return cas_liste


def ecrire_json(cas_liste, plafond):
    resume_cles = (
        "mae",
        "rmse",
        "psnr_db",
        "ssim",
        "mae_hu_fenetre",
        "rmse_hu_fenetre",
        "mae_hors_air",
        "mae_fort_gradient",
        "mae_faible_gradient",
        "mae_zoom",
        "abs_max",
    )
    resume = {}
    for cle in resume_cles:
        valeurs = np.array([cas["mesures"][cle] for cas in cas_liste], dtype=np.float64)
        resume[cle] = {
            "moyenne": float(valeurs.mean()),
            "minimum": float(valeurs.min()),
            "maximum": float(valeurs.max()),
        }
    mse_groupe = float(np.mean([cas["mesures"]["mse"] for cas in cas_liste]))
    resume["psnr_groupe_db"] = float(10.0 * np.log10(1.0 / mse_groupe))
    resume["rmse_groupe"] = float(np.sqrt(mse_groupe))
    document = {
        "sources_512": "DICOM natifs data/raw, relus et fenêtrés, sans fichier 512 précalculé",
        "sources_256": "data/processed/{patient}.npy, coupe index_dans_npy, non recalculée pour la comparaison",
        "verification_appariement": "recalcul Pillow bilinéaire 512→256 identique au NPY stocké, seuil 1e-5",
        "remontee": "Pillow BILINEAR 256→512 appliqué au 256 stocké, sans clip supplémentaire",
        "fenetre": "[-1000, 1000] HU puis (HU + 1000) / 2000",
        "data_range_psnr_ssim": 1.0,
        "ssim": "skimage.metrics.structural_similarity data_range=1 win_size=7 gaussian_weights=False",
        "psnr": "skimage.metrics.peak_signal_noise_ratio data_range=1",
        "plafond_affichage_p99": plafond,
        "hors_air": "pixels du 512 normalisé strictement supérieurs à 0.02, soit HU fenêtré > -960",
        "gradient": "percentile 75 du module du gradient numpy sur les pixels hors air",
        "zoom": "128×128, pas 8, coordonnées paires, priorité au gradient dans les intensités 0.03 à 0.42 à l'intérieur du corps",
        "patients_test_exclus": True,
        "versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "pillow": PIL.__version__,
            "pydicom": pydicom.__version__,
            "skimage": __import__("skimage").__version__,
            "scipy": __import__("scipy").__version__,
        },
        "resume": resume,
        "coupes": [
            {
                cle: valeur
                for cle, valeur in cas.items()
                if cle not in {"origine", "stocke", "remontee", "mesures"}
            }
            | {
                cle: float(cas["mesures"][cle])
                for cle in cas["mesures"]
                if cle != "ecart"
            }
            for cas in cas_liste
        ],
    }
    chemin = SORTIE / "mesures_comparaison.json"
    chemin.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
    return chemin, resume


def main():
    if RACINE.drive.upper() != "F:":
        raise RuntimeError(f"racine inattendue : {RACINE}")
    SORTIE.mkdir(parents=True, exist_ok=True)
    partitions = lire_partitions()
    index_patients = lire_index()
    cas_liste = preparer_cas(index_patients, partitions)
    groupe = np.concatenate([cas["mesures"]["ecart"].ravel() for cas in cas_liste])
    plafond = float(np.percentile(groupe, 99))
    print(f"PLAFOND_P99 {plafond:.6f}", flush=True)
    for cas in cas_liste:
        dessiner_coupe(cas, plafond)
        print(f"  figure comparaison_{cas['numero']:02d}.png", flush=True)
    dessiner_planche(cas_liste, plafond)
    dessiner_carte(cas_liste, plafond)
    ecrire_csv(cas_liste)
    _chemin, resume = ecrire_json(cas_liste, plafond)
    print("RESUME", json.dumps(resume), flush=True)
    print("SORTIE", SORTIE, flush=True)


if __name__ == "__main__":
    main()
