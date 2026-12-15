# -*- coding: utf-8 -*-
"""Perte de prédiction du bruit sur la validation, par dose.

Cette étape ne charge pas le split test et ne choisit pas un checkpoint
à partir du test.
"""

from __future__ import annotations

from collections import defaultdict

import torch

from .metrics import psnr, rmse, ssim


@torch.no_grad()
def perte_bruit_validation(modele, diffusion, chargeur, appareil, lots_max: int) -> dict:
    modele.eval()
    sommes = defaultdict(float)
    comptes = defaultdict(int)
    for numero, lot in enumerate(chargeur):
        if numero >= lots_max:
            break
        x0 = diffusion.vers_diffusion(lot["x0"].to(appareil))
        y = diffusion.vers_diffusion(lot["y"].to(appareil))
        for position in range(x0.shape[0]):
            dose = lot["dose"][position]
            perte = diffusion.perte(modele, x0[position : position + 1], y[position : position + 1])
            sommes[dose] += float(perte)
            comptes[dose] += 1
            sommes["toutes"] += float(perte)
            comptes["toutes"] += 1
    return {dose: sommes[dose] / comptes[dose] for dose in sommes if comptes[dose]}


def metriques_image(reference, condition, restauree) -> dict:
    return {
        "psnr": psnr(reference, restauree),
        "ssim": ssim(reference, restauree),
        "rmse": rmse(reference, restauree),
        "psnr_condition": psnr(reference, condition),
    }
