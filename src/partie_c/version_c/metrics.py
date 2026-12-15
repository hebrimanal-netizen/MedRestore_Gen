# -*- coding: utf-8 -*-
"""Métriques Version C, autonomes, calculées sur des images dans [0, 1].

Ce module n'importe ni Version A ni Version B.
PSNR, SSIM et RMSE utilisent data_range = 1.
L'erreur de contours compare les magnitudes de Sobel de x_hat et de x,
après clamp de x_hat dans [0, 1].
Le taux de faux contours exige une tolérance d en pixels. Aucune valeur
par défaut n'est fournie : sans d, la fonction refuse.
La variance multi-échantillons est la variance pixel à pixel de plusieurs
reconstructions de la même coupe. Elle est distincte de la variance
postérieure DDPM d'un pas inverse.
"""

from __future__ import annotations

import time

import numpy as np
import torch
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

from .losses import magnitude_sobel


def _image(tenseur) -> np.ndarray:
    tableau = tenseur.detach().cpu().float().numpy() if torch.is_tensor(tenseur) else np.asarray(tenseur, dtype=np.float32)
    while tableau.ndim > 2:
        tableau = tableau[0]
    return np.clip(tableau, 0.0, 1.0)


def _tenseur_bchw(image) -> torch.Tensor:
    if torch.is_tensor(image):
        tenseur = image.detach().cpu().float()
    else:
        tenseur = torch.from_numpy(np.asarray(image, dtype=np.float32))
    if tenseur.ndim == 2:
        tenseur = tenseur.unsqueeze(0).unsqueeze(0)
    elif tenseur.ndim == 3:
        tenseur = tenseur.unsqueeze(0)
    if tenseur.ndim != 4 or tenseur.shape[1] != 1:
        raise ValueError(f"Image attendue (B, 1, H, W) ou 2D, reçu {tuple(tenseur.shape)}")
    return tenseur.clamp(0.0, 1.0)


def rmse(reference, restauree) -> float:
    a = _image(reference)
    b = _image(restauree)
    return float(np.sqrt(np.mean((a - b) ** 2)))


def psnr(reference, restauree) -> float:
    return float(peak_signal_noise_ratio(_image(reference), _image(restauree), data_range=1.0))


def ssim(reference, restauree) -> float:
    return float(structural_similarity(_image(reference), _image(restauree), data_range=1.0))


def erreur_contours(reference, restauree) -> float:
    """Moyenne |S(x_hat) - S(x)| après clamp de x_hat et de x dans [0, 1]."""
    a = _tenseur_bchw(reference)
    b = _tenseur_bchw(restauree)
    return float(torch.mean(torch.abs(magnitude_sobel(b) - magnitude_sobel(a))))


def _carte_contours(image: torch.Tensor, seuil: float) -> np.ndarray:
    magnitude = magnitude_sobel(image)[0, 0].detach().cpu().numpy()
    return magnitude > float(seuil)


def _distance_chebyshev(carte: np.ndarray) -> np.ndarray:
    """Distance de Chebyshev au plus proche pixel vrai. Inf si la carte est vide."""
    hauteur, largeur = carte.shape
    inf = hauteur + largeur + 1
    distance = np.full((hauteur, largeur), inf, dtype=np.int32)
    ys, xs = np.nonzero(carte)
    if ys.size == 0:
        return distance
    for y, x in zip(ys.tolist(), xs.tolist()):
        y0 = max(0, y - inf)
        y1 = min(hauteur, y + inf + 1)
        x0 = max(0, x - inf)
        x1 = min(largeur, x + inf + 1)
        yy = np.arange(y0, y1)[:, None]
        xx = np.arange(x0, x1)[None, :]
        local = np.maximum(np.abs(yy - y), np.abs(xx - x))
        distance[y0:y1, x0:x1] = np.minimum(distance[y0:y1, x0:x1], local)
    return distance


def taux_faux_contours(reference, restauree, d) -> float:
    """Fraction des contours de la restauration sans contour de référence à distance <= d.

    d est obligatoire, en pixels, entier >= 0. Sans d, la fonction refuse.
    Aucune valeur de d n'est inventée ici.
    Un pixel est un contour si sa magnitude Sobel dépasse la médiane de la
    magnitude de la référence clampée. Ce seuil n'est pas d.
    """
    if d is None:
        raise ValueError("Le taux de faux contours exige d. Aucune valeur par défaut n'est fournie.")
    try:
        tolerance = int(d)
    except (TypeError, ValueError) as erreur:
        raise ValueError("d doit être un entier de pixels.") from erreur
    if isinstance(d, bool) or tolerance != d or tolerance < 0:
        raise ValueError("d doit être un entier de pixels >= 0, sans valeur inventée.")
    a = _tenseur_bchw(reference)
    b = _tenseur_bchw(restauree)
    mag_ref = magnitude_sobel(a)
    seuil = float(torch.median(mag_ref))
    carte_ref = _carte_contours(a, seuil)
    carte_hat = _carte_contours(b, seuil)
    n_hat = int(carte_hat.sum())
    if n_hat == 0:
        return 0.0
    distance = _distance_chebyshev(carte_ref)
    faux = carte_hat & (distance > tolerance)
    return float(faux.sum() / n_hat)


def variance_multi_echantillons(echantillons) -> dict:
    """Variance pixel à pixel de plusieurs reconstructions de la même coupe."""
    if echantillons is None or len(echantillons) < 2:
        raise ValueError("La variance multi-échantillons exige au moins deux reconstructions.")
    piles = [_image(item) for item in echantillons]
    pile = np.stack(piles, axis=0)
    variance = np.var(pile, axis=0, ddof=0)
    return {
        "n": int(pile.shape[0]),
        "variance_moyenne": float(np.mean(variance)),
        "variance_max": float(np.max(variance)),
        "carte": variance,
    }


def mesurer_temps_inference(fonction, *args, **kwargs) -> dict:
    """Chronomètre un appel d'inférence. N'entraîne pas."""
    debut = time.perf_counter()
    sortie = fonction(*args, **kwargs)
    duree = time.perf_counter() - debut
    return {"secondes": float(duree), "sortie": sortie}


def metriques_restauration(reference, restauree) -> dict:
    """PSNR, SSIM, RMSE et erreur de contours sur x_hat clampé [0, 1]."""
    return {
        "psnr": psnr(reference, restauree),
        "ssim": ssim(reference, restauree),
        "rmse": rmse(reference, restauree),
        "erreur_contours": erreur_contours(reference, restauree),
    }
