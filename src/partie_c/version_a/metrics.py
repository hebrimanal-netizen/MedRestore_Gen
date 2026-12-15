# -*- coding: utf-8 -*-
"""Métriques de validation, calculées sur des images ramenées dans [0, 1]."""

from __future__ import annotations

import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


def _image(tenseur) -> np.ndarray:
    tableau = tenseur.detach().cpu().float().numpy()
    while tableau.ndim > 2:
        tableau = tableau[0]
    return np.clip(tableau, 0.0, 1.0)


def rmse(reference, restauree) -> float:
    a = _image(reference)
    b = _image(restauree)
    return float(np.sqrt(np.mean((a - b) ** 2)))


def psnr(reference, restauree) -> float:
    return float(peak_signal_noise_ratio(_image(reference), _image(restauree), data_range=1.0))


def ssim(reference, restauree) -> float:
    return float(structural_similarity(_image(reference), _image(restauree), data_range=1.0))
